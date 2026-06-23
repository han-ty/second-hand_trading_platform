"""站内消息 / 聊天模型"""
from datetime import datetime
from app.extensions import db


class Conversation(db.Model):
    """会话：一个商品对应一个买卖双方对话"""
    __tablename__ = 'conversations'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    last_message = db.Column(db.String(200), default='')
    last_message_at = db.Column(db.DateTime, default=datetime.utcnow)
    buyer_unread = db.Column(db.Integer, default=0, comment='买家未读数')
    seller_unread = db.Column(db.Integer, default=0, comment='卖家未读数')
    is_pinned = db.Column(db.Boolean, default=False, comment='是否置顶（全局）')
    buyer_deleted = db.Column(db.Boolean, default=False, comment='买家已删除')
    seller_deleted = db.Column(db.Boolean, default=False, comment='卖家已删除')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship('Product', backref='conversations')
    buyer = db.relationship('User', foreign_keys=[buyer_id], backref='buyer_conversations')
    seller = db.relationship('User', foreign_keys=[seller_id], backref='seller_conversations')
    messages = db.relationship('Message', backref='conversation', lazy='dynamic',
                               order_by='Message.created_at.asc()',
                               cascade='all, delete-orphan')

    __table_args__ = (
        db.Index('idx_conv_product_buyer', 'product_id', 'buyer_id'),
        db.Index('idx_conv_buyer', 'buyer_id', 'last_message_at'),
        db.Index('idx_conv_seller', 'seller_id', 'last_message_at'),
    )

    def other_user(self, current_user_id):
        """获取对方用户"""
        return self.seller if current_user_id == self.buyer_id else self.buyer

    def __repr__(self):
        return f'<Conversation product={self.product_id}>'


class Message(db.Model):
    """聊天消息"""
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False, default='', comment='消息文本')
    image_url = db.Column(db.String(256), default='', comment='图片URL')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    sender = db.relationship('User', backref='messages')

    def __repr__(self):
        return f'<Message {self.id}: {self.content[:20]}>'
