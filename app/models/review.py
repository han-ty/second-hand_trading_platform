from datetime import datetime
from app.extensions import db


class Review(db.Model):
    """交易评价"""
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False, comment='交易ID')
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='评价者ID')
    reviewee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='被评价者ID')
    rating = db.Column(db.String(10), nullable=False, comment='评级: good/neutral/bad')
    content = db.Column(db.Text, default='', comment='评价内容')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='评价时间')

    # 联合唯一约束：一条交易每人只能评价一次
    __table_args__ = (
        db.UniqueConstraint('transaction_id', 'reviewer_id', name='uq_transaction_reviewer'),
    )

    reviewer = db.relationship('User', foreign_keys=[reviewer_id], backref='given_reviews')
    reviewee = db.relationship('User', foreign_keys=[reviewee_id], backref='received_reviews')

    def __repr__(self):
        return f'<Review {self.rating}>'
