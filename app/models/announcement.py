from datetime import datetime
from app.extensions import db


class Announcement(db.Model):
    """平台公告"""
    __tablename__ = 'announcements'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False, comment='标题')
    content = db.Column(db.Text, nullable=False, comment='内容')
    publisher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='发布者ID')
    is_active = db.Column(db.Boolean, default=True, comment='是否显示')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='发布时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    publisher = db.relationship('User', backref='announcements')

    def __repr__(self):
        return f'<Announcement {self.title}>'
