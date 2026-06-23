from datetime import datetime
from app.extensions import db


class ApiAuditLog(db.Model):
    """阿里云 API 调用记录"""
    __tablename__ = 'api_audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    call_type = db.Column(db.String(30), nullable=False, comment='调用类型: text_check/image_check/ocr')
    request_summary = db.Column(db.String(200), default='', comment='请求内容摘要')
    api_response = db.Column(db.JSON, nullable=True, comment='API返回原始结果')
    is_violation = db.Column(db.Boolean, default=False, comment='是否违规')
    confidence = db.Column(db.Float, default=0.0, comment='置信度')
    duration_ms = db.Column(db.Float, default=0.0, comment='API调用耗时(毫秒)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True, comment='调用时间')

    def __repr__(self):
        return f'<ApiAuditLog {self.call_type}: violation={self.is_violation}>'


class ImageAuditLog(db.Model):
    """CV 图片审核结果"""
    __tablename__ = 'image_audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True, comment='商品ID')
    image_url = db.Column(db.String(256), nullable=False, comment='图片URL')
    check_type = db.Column(db.String(30), nullable=False, comment='检测类型: content_safety/ocr')
    result = db.Column(db.String(30), nullable=False, comment='检测结果: pass/review/block')
    confidence = db.Column(db.Float, default=0.0, comment='置信度')
    api_response = db.Column(db.JSON, nullable=True, comment='API返回原始结果')
    duration_ms = db.Column(db.Float, default=0.0, comment='API调用耗时(毫秒)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='审核时间')

    product = db.relationship('Product', backref='image_audit_logs')

    def __repr__(self):
        return f'ImageAuditLog {self.image_url}: {self.result}>'
