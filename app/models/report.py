from datetime import datetime
from app.extensions import db


class Report(db.Model):
    """举报记录"""
    __tablename__ = 'reports'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='被举报商品ID')
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='举报人ID')
    reason = db.Column(db.String(50), nullable=False, comment='举报原因预设')
    detail = db.Column(db.Text, default='', comment='补充说明')
    status = db.Column(db.String(20), default='pending',
                       comment='状态: pending/ignored/resolved')
    result = db.Column(db.String(50), default='', comment='处理结果')
    result_detail = db.Column(db.Text, default='', comment='处理意见')
    handler_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, comment='处理人ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='举报时间')
    handled_at = db.Column(db.DateTime, nullable=True, comment='处理时间')

    __table_args__ = (
        db.Index('idx_report_status_created', 'status', 'created_at'),
    )

    product = db.relationship('Product', backref='reports')
    reporter = db.relationship('User', foreign_keys=[reporter_id], backref='filed_reports')
    handler = db.relationship('User', foreign_keys=[handler_id], backref='handled_reports')

    def __repr__(self):
        return f'<Report product={self.product_id}: {self.status}>'
