from datetime import datetime
from app.extensions import db


class StudentWhitelist(db.Model):
    """学号白名单"""
    __tablename__ = 'student_whitelist'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(13), unique=True, nullable=False, index=True, comment='学号')
    imported_at = db.Column(db.DateTime, default=datetime.utcnow, comment='导入时间')
    imported_by = db.Column(db.Integer, nullable=True, comment='导入者ID')

    def __repr__(self):
        return f'<Whitelist {self.student_id}>'
