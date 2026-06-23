import threading
from datetime import datetime
from flask import current_app
from app.extensions import db


class AuditService:
    """操作日志服务"""

    @staticmethod
    def log(operator_id, role_type, action_type, description='',
            target_id=None, ip_address='', user_agent='', duration=0.0):
        """异步写入日志，不阻塞主请求"""
        thread = threading.Thread(
            target=AuditService._write_log,
            args=(operator_id, role_type, action_type, description,
                  target_id, ip_address, user_agent, duration),
            daemon=True,
        )
        thread.start()

    @staticmethod
    def _write_log(operator_id, role_type, action_type, description,
                   target_id, ip_address, user_agent, duration):
        """在独立线程中写入日志"""
        try:
            from app.models.audit_log import AuditLog
            log_entry = AuditLog(
                operator_id=operator_id,
                role_type=role_type,
                action_type=action_type,
                target_id=target_id,
                description=description[:500] if description else '',
                ip_address=ip_address[:45] if ip_address else '',
                user_agent=user_agent[:256] if user_agent else '',
                request_duration=duration,
                created_at=datetime.utcnow(),
            )
            db.session.add(log_entry)
            db.session.commit()
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f'AuditService._write_log failed: {e}')
            # 确保异常时回滚当前线程的 session
            try:
                db.session.rollback()
            except Exception:
                pass

    @staticmethod
    def log_async(operator_id, role_type, action_type, description='',
                  target_id=None, ip_address='', user_agent='', duration=0.0):
        """异步写入日志（与 log 行为一致，保留用于兼容）"""
        AuditService.log(
            operator_id=operator_id,
            role_type=role_type,
            action_type=action_type,
            description=description,
            target_id=target_id,
            ip_address=ip_address,
            user_agent=user_agent,
            duration=duration,
        )
