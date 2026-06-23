from datetime import datetime, timedelta
from app.extensions import db


class Category(db.Model):
    """商品分类"""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False, comment='分类名称')
    icon = db.Column(db.String(10), default='', comment='图标')
    sort_order = db.Column(db.Integer, default=0, comment='排序')

    def __repr__(self):
        return f'<Category {self.name}>'


class Product(db.Model):
    """商品"""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='卖家ID')
    title = db.Column(db.String(60), nullable=False, comment='商品标题')
    description = db.Column(db.Text, nullable=False, comment='商品描述')
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), comment='分类ID')
    condition = db.Column(db.String(20), nullable=False, comment='成色: new/like_new/light_use/heavy_use')
    original_price = db.Column(db.Float, nullable=True, comment='原价')
    price = db.Column(db.Float, nullable=False, comment='售价')
    # ⚠️ DEPRECATED: 已迁移到 product_trade_methods 关联表，此字段保留用于数据兼容
    trade_method = db.Column(db.String(100), default='', comment='交易方式(逗号分隔)[已废弃]')
    contact = db.Column(db.String(100), default='', comment='联系方式')
    status = db.Column(db.String(20), default='pending', index=True,
                       comment='状态: pending/approved/rejected/sold/offline')
    view_count = db.Column(db.Integer, default=0, comment='浏览量')
    favorite_count = db.Column(db.Integer, default=0, comment='收藏量')
    reject_reason = db.Column(db.String(200), default='', comment='驳回原因')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    expires_at = db.Column(db.DateTime, nullable=True, comment='过期时间(30天后自动下架)')

    # 联合索引
    __table_args__ = (
        db.Index('idx_product_status_created', 'status', 'created_at'),
        db.Index('idx_product_seller_status', 'seller_id', 'status'),
        db.Index('idx_product_category_status', 'category_id', 'status'),
    )

    # 关系
    seller = db.relationship('User', backref='products')
    category = db.relationship('Category', backref='products')
    images = db.relationship('ProductImage', backref='product', lazy='dynamic',
                             cascade='all, delete-orphan')

    def set_expiry(self, days=30):
        """设置商品过期时间"""
        self.expires_at = datetime.utcnow() + timedelta(days=days)

    def is_available(self):
        """商品是否可购买"""
        return self.status == 'approved'

    @property
    def heat_score(self):
        """热度分数（用于排序）"""
        return self.view_count * 1 + self.favorite_count * 3

    def __repr__(self):
        return f'<Product {self.title}>'


class ProductTradeMethod(db.Model):
    """商品交易方式关联表"""
    __tablename__ = 'product_trade_methods'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    method = db.Column(db.String(20), nullable=False, comment='交易方式')

    product = db.relationship('Product', backref=db.backref('trade_methods', cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<ProductTradeMethod {self.method}>'


class ProductImage(db.Model):
    """商品图片"""
    __tablename__ = 'product_images'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    url = db.Column(db.String(256), nullable=False, comment='图片URL')
    sort_order = db.Column(db.Integer, default=0, comment='排序')

    def __repr__(self):
        return f'<ProductImage {self.url}>'
