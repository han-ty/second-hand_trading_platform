"""自定义敏感词表"""
from datetime import datetime
from app.extensions import db


class ForbiddenWordCustom(db.Model):
    """管理员自定义敏感词"""
    __tablename__ = 'forbidden_words_custom'

    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), unique=True, nullable=False, comment='敏感词')
    level = db.Column(db.String(20), default='review', comment='级别: block/review')
    is_active = db.Column(db.Boolean, default=True, comment='是否启用')
    created_by = db.Column(db.Integer, nullable=True, comment='添加者ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ForbiddenWord {self.word}>'
