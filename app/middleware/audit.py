import time
from flask import request, g, has_request_context
from flask_login import current_user
from app.services.audit_service import AuditService


def register_audit_middleware(app):
    """注册操作日志中间件"""

    @app.before_request
    def before_request():
        """请求前：记录开始时间"""
        g.start_time = time.time()
        g.request_ip = request.remote_addr or ''
        g.request_ua = request.headers.get('User-Agent', '')[:256]

    @app.after_request
    def after_request(response):
        """请求后：自动记录写操作日志"""
        if not has_request_context():
            return response

        # 仅记录写操作（POST/PUT/PATCH/DELETE）
        if request.method not in ('POST', 'PUT', 'PATCH', 'DELETE'):
            return response

        # 跳过静态资源和健康检查
        if request.path.startswith('/static'):
            return response

        try:
            duration = time.time() - getattr(g, 'start_time', time.time())

            user_id = None
            role_type = 'anonymous'

            if current_user and current_user.is_authenticated:
                user_id = current_user.id
                role_type = current_user.role

            AuditService.log(
                operator_id=user_id,
                role_type=role_type,
                action_type=f'{request.method} {request.path}',
                description=f'状态码: {response.status_code}',
                ip_address=getattr(g, 'request_ip', ''),
                user_agent=getattr(g, 'request_ua', ''),
                duration=duration,
            )
        except Exception:
            pass  # 日志记录失败不影响请求响应

        return response
