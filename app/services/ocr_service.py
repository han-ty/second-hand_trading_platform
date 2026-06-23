"""
阿里云 OCR API — 通用文字识别
"""
import re
import json
import time
from flask import current_app


class OCRService:
    """阿里云 OCR 服务"""

    def __init__(self, app=None):
        self._client = None
        if app:
            self.init_app(app)

    def init_app(self, app):
        """延迟初始化"""
        access_key = app.config.get('ALIBABA_ACCESS_KEY_ID')
        access_secret = app.config.get('ALIBABA_ACCESS_SECRET')

        if not access_key or not access_secret:
            return

        from alibabacloud_tea_openapi import models as open_api_models
        from alibabacloud_ocr_api20210707.client import Client

        config = open_api_models.Config(
            access_key_id=access_key,
            access_key_secret=access_secret,
            endpoint=app.config.get('ALIBABA_OCR_ENDPOINT', 'ocr-api.cn-shanghai.aliyuncs.com'),
        )
        self._client = Client(config)

    def _ensure_client(self):
        if self._client is None:
            self.init_app(current_app)
        return self._client is not None

    def recognize_text(self, image_url: str) -> dict:
        """
        通用文字识别
        返回: {
            'text': str,           # 全文
            'confidence': float,   # 置信度
            'phone_numbers': list, # 识别到的手机号
            'social_accounts': list, # 识别到的微信/QQ
        }
        """
        default_result = {
            'text': '',
            'confidence': 0.0,
            'phone_numbers': [],
            'social_accounts': [],
        }

        if not self._ensure_client():
            return default_result

        try:
            from alibabacloud_ocr_api20210707 import models as ocr_models

            request = ocr_models.RecognizeGeneralRequest(
                url=image_url,
            )

            start_time = time.time()
            response = self._client.recognize_general(request)

            if response.status_code != 200:
                return default_result

            data = response.body.to_map()
            duration = time.time() - start_time

            # 解析识别结果
            content = ''
            lines = data.get('data', {}).get('content', '')
            if not lines and isinstance(data.get('data'), str):
                import json as j
                parsed = j.loads(data['data'])
                lines = parsed.get('content', '')

            content = lines

            # 提取手机号和社交账号
            phone_pattern = r'1[3-9]\d{9}'
            phone_numbers = re.findall(phone_pattern, content)

            social_pattern = r'(?:微信|QQ|qq|wechat|WeChat)\s*[:：]?\s*([\w\-]+)'
            social_accounts = re.findall(social_pattern, content)

            # 记录日志
            self._log_ocr(image_url, content, duration)

            return {
                'text': content,
                'confidence': 0.9,
                'phone_numbers': phone_numbers,
                'social_accounts': social_accounts,
            }

        except Exception as e:
            current_app.logger.error(f'OCR 调用失败: {e}')
            return default_result

    def _log_ocr(self, image_url, text, duration):
        """记录 OCR 调用到数据库"""
        try:
            from app.models.api_log import ApiAuditLog
            from app.extensions import db
            log = ApiAuditLog(
                call_type='ocr',
                request_summary=image_url[:50],
                api_response={'text': text[:200]},
                is_violation=False,
                confidence=0.9,
                duration_ms=round(duration * 1000, 2),
            )
            db.session.add(log)
            db.session.commit()
        except Exception:
            pass