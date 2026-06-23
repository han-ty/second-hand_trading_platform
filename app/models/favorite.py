from datetime import datetime
from app.extensions import db


class Favorite(db.Model):
    """用户收藏"""
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='收藏时间')

    # 联合唯一约束 + product_id 单独索引（用于统计某商品被收藏数）
    __table_args__ = (
        db.UniqueConstraint('user_id', 'product_id', name='uq_user_product_favorite'),
        db.Index('idx_favorite_product', 'product_id'),
    )

    user = db.relationship('User', backref='favorites')
    product = db.relationship('Product', backref='favorited_by')

    def __repr__(self):
        return f'<Favorite user={self.user_id} product={self.product_id}>'
