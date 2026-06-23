"""OCR 识别结果"""
from datetime import datetime
from app.extensions import db


class OcrResult(db.Model):
    """OCR 识别结果 — 存储异步 OCR 的文字识别结果"""
    __tablename__ = 'ocr_results'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    image_url = db.Column(db.String(256), nullable=False, comment='图片URL')
    text = db.Column(db.Text, default='', comment='识别文字')
    confidence = db.Column(db.Float, default=0.0, comment='置信度')
    phone_numbers = db.Column(db.String(200), default='', comment='识别到的手机号(逗号分隔)')
    social_accounts = db.Column(db.String(200), default='', comment='识别到的社交账号')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship('Product', backref=db.backref('ocr_results', lazy='dynamic'))

    def __repr__(self):
        return f'<OcrResult product={self.product_id}>'
