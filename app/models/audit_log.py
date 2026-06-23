from datetime import datetime
from app.extensions import db


class AuditLog(db.Model):
    """操作日志"""
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, nullable=True, comment='操作者ID（未登录为NULL）')
    role_type = db.Column(db.String(20), nullable=False, comment='角色: user/admin')
    action_type = db.Column(db.String(50), nullable=False, index=True, comment='操作类型')
    target_id = db.Column(db.Integer, nullable=True, comment='操作对象ID')
    description = db.Column(db.String(500), default='', comment='操作描述')
    ip_address = db.Column(db.String(45), default='', comment='IP地址')
    user_agent = db.Column(db.String(256), default='', comment='User-Agent')
    request_duration = db.Column(db.Float, default=0.0, comment='请求耗时(秒)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True, comment='操作时间')

    # 按月分区优化（在数据库层面手动设置）
    __table_args__ = (
        db.Index('idx_audit_role_action', 'role_type', 'action_type'),
        db.Index('idx_audit_created', 'created_at'),
    )

    def __repr__(self):
        return f'<AuditLog {self.action_type} by {self.role_type}>'
