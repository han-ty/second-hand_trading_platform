"""
阿里云内容安全 API — 文本审核 + 图片审核
基于 alibabacloud-green20220302 SDK
"""
import json
import time
from flask import current_app
from app.models.api_log import ApiAuditLog
from app.extensions import db


class ContentCheckService:
    """阿里云内容安全服务"""

    def __init__(self, app=None):
        self._client = None
        if app:
            self.init_app(app)

    def init_app(self, app):
        """延迟初始化（兼容 Flask 应用工厂）"""
        from alibabacloud_green20220302.client import Client
        from alibabacloud_tea_openapi import models as open_api_models

        access_key = app.config.get('ALIBABA_ACCESS_KEY_ID')
        access_secret = app.config.get('ALIBABA_ACCESS_SECRET')

        if not access_key or not access_secret:
            app.logger.warning('阿里云 API 密钥未配置，内容安全服务不可用')
            return

        config = open_api_models.Config(
            access_key_id=access_key,
            access_key_secret=access_secret,
            endpoint=app.config.get('ALIBABA_GREEN_ENDPOINT', 'green-cip.cn-shanghai.aliyuncs.com'),
        )
        self._client = Client(config)

    def _ensure_client(self):
        """确保客户端已初始化"""
        if self._client is None:
            self.init_app(current_app)
        return self._client is not None

    def check_text(self, text: str) -> dict:
        """
        文本内容审核
        返回: {
            'passed': bool,       # 是否通过
            'risk_level': str,    # 'pass' / 'review' / 'block'
            'details': list,      # [{label: 'porn', value: '色情内容', risk: 'high'}]
            'confidence': float,  # 置信度
        }
        """
        start_time = time.time()
        default_result = {'passed': True, 'risk_level': 'pass', 'details': [], 'confidence': 1.0}

        if not self._ensure_client():
            return default_result

        try:
            from alibabacloud_green20220302 import models as green_models

            # 构建请求
            request = green_models.TextModerationRequest(
                service='keyword_text_moderation',  # 关键词+语义检测
                service_parameters=json.dumps({
                    'content': text,
                }),
            )

            response = self._client.text_moderation(request)

            # 解析结果
            if response.status_code == 200:
                data = response.body.to_map()
                return self._parse_text_result(data, text, time.time() - start_time)
            else:
                current_app.logger.error(f'文本审核 API 错误: status={response.status_code}')
                return default_result

        except Exception as e:
            current_app.logger.error(f'文本审核调用失败: {e}')
            return default_result

    def _parse_text_result(self, data: dict, text: str, duration: float) -> dict:
        """解析 API 返回结果"""
        details = []
        risk_level = 'pass'

        # 解析阿里云返回的 labels
        raw_data = json.loads(data.get('data', '{}')) if isinstance(data.get('data'), str) else data.get('data', {})
        labels = raw_data.get('labels', data.get('labels', []))

        for label in labels:
            risk = label.get('riskLevel', 'normal')
            label_name = label.get('label', '')
            if risk != 'normal':
                details.append({
                    'label': label_name,
                    'value': label.get('subLabels', label_name),
                    'risk': risk,
                })
                if risk == 'high':
                    risk_level = 'block'
                elif risk == 'medium' and risk_level != 'block':
                    risk_level = 'review'

        # 记录 API 调用日志
        self._log_api_call('text_check', text[:50], data, risk_level, 1.0, duration)

        return {
            'passed': risk_level == 'pass',
            'risk_level': risk_level,
            'details': details,
            'confidence': 1.0 if risk_level == 'pass' else 0.6,
        }

    def check_image(self, image_url: str) -> dict:
        """
        图片内容审核
        返回格式同 check_text
        """
        start_time = time.time()
        default_result = {'passed': True, 'risk_level': 'pass', 'details': [], 'confidence': 1.0}

        if not self._ensure_client():
            return default_result

        try:
            from alibabacloud_green20220302 import models as green_models

            request = green_models.ImageModerationRequest(
                service='baselineCheck',  # 色情/暴恐/违禁品通用检测
                service_parameters=json.dumps({
                    'imageUrl': image_url,
                }),
            )

            response = self._client.image_moderation(request)

            if response.status_code == 200:
                data = response.body.to_map()
                return self._parse_image_result(data, image_url, time.time() - start_time)
            else:
                return default_result

        except Exception as e:
            current_app.logger.error(f'    图片审核调用失败: {e}')
            return default_result

    def _parse_image_result(self, data: dict, image_url: str, duration: float) -> dict:
        """解析图片审核结果"""
        details = []
        risk_level = 'pass'

        raw_data = json.loads(data.get('data', '{}')) if isinstance(data.get('data'), str) else data.get('data', {})
        labels = raw_data.get('labels', data.get('labels', []))

        for label in labels:
            risk = label.get('riskLevel', 'normal')
            if risk != 'normal':
                details.append({
                    'label': label.get('label', ''),
                    'value': label.get('subLabels', ''),
                    'risk': risk,
                })
                if risk == 'high':
                    risk_level = 'block'
                elif risk == 'medium':
                    risk_level = 'review'

        self._log_api_call('image_check', image_url[:50], data, risk_level, 0.8, duration)

        return {
            'passed': risk_level == 'pass',
            'risk_level': risk_level,
            'details': details,
            'confidence': 1.0 if risk_level == 'pass' else 0.7,
        }

    def _log_api_call(self, call_type, summary, response, risk_level, confidence, duration_ms):
        """记录 API 调用到数据库（不阻塞主流程）"""
        try:
            log = ApiAuditLog(
                call_type=call_type,
                request_summary=summary,
                api_response=response if isinstance(response, dict) else {},
                is_violation=(risk_level != 'pass'),
                confidence=confidence,
                duration_ms=round(duration_ms * 1000, 2),
            )
            db.session.add(log)
            db.session.commit()
        except Exception:
            pass