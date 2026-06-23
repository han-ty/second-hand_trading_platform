from datetime import datetime
from app.extensions import db


class Transaction(db.Model):
    """交易记录"""
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='买家ID')
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='卖家ID')
    status = db.Column(db.String(20), default='pending',
                       comment='状态: pending/in_progress/completed/cancelled')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    completed_at = db.Column(db.DateTime, nullable=True, comment='完成时间')
    cancelled_at = db.Column(db.DateTime, nullable=True, comment='取消时间')

    # 索引：按买家/卖家查询交易列表
    __table_args__ = (
        db.Index('idx_transaction_buyer_status', 'buyer_id', 'status'),
        db.Index('idx_transaction_seller_status', 'seller_id', 'status'),
    )

    product = db.relationship('Product', backref='transactions')
    buyer = db.relationship('User', foreign_keys=[buyer_id], backref='bought_transactions')
    seller = db.relationship('User', foreign_keys=[seller_id], backref='sold_transactions')
    reviews = db.relationship('Review', backref='transaction', lazy='dynamic')

    def complete(self):
        """完成交易"""
        self.status = 'completed'
        self.completed_at = datetime.utcnow()
        # 自动标记商品为已售
        self.product.status = 'sold'

    def cancel(self):
        """取消交易"""
        self.status = 'cancelled'
        self.cancelled_at = datetime.utcnow()

    def __repr__(self):
        return f'<Transaction {self.id}: {self.status}>'
