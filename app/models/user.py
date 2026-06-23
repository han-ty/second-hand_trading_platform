from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    """用户模型"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(13), unique=True, nullable=False, index=True, comment='学号')
    password_hash = db.Column(db.String(256), nullable=False, comment='密码哈希')
    nickname = db.Column(db.String(50), default='', comment='昵称')
    avatar = db.Column(db.String(256), default='', comment='头像URL')
    phone = db.Column(db.String(20), default='', comment='手机号')
    email = db.Column(db.String(100), default='', comment='邮箱')
    contact_info = db.Column(db.String(100), default='', comment='默认联系方式')
    role = db.Column(db.String(20), default='user', comment='角色: user/admin')
    status = db.Column(db.String(20), default='active', comment='状态: active/banned')
    must_change_password = db.Column(db.Boolean, default=True, comment='是否需强制修改密码')
    login_attempts = db.Column(db.Integer, default=0, comment='连续登录失败次数')
    locked_until = db.Column(db.DateTime, nullable=True, comment='锁定截止时间')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='注册时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    # 联合索引：管理员查询被封禁用户列表
    __table_args__ = (
        db.Index('idx_user_status_role', 'status', 'role'),
    )

    def set_password(self, password):
        """设置密码（自动哈希）"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)

    def is_locked(self):
        """检查账号是否被锁定"""
        if self.locked_until and self.locked_until > datetime.utcnow():
            return True
        return False

    def record_failed_attempt(self, max_attempts=5, lockout_minutes=30):
        """记录登录失败，达到上限时锁定"""
        self.login_attempts += 1
        if self.login_attempts >= max_attempts:
            self.locked_until = datetime.utcnow() + timedelta(minutes=lockout_minutes)

    def reset_login_attempts(self):
        """重置登录尝试计数"""
        self.login_attempts = 0
        self.locked_until = None

    def is_admin(self):
        """是否管理员"""
        return self.role == 'admin'

    def is_banned(self):
        """是否被封禁"""
        return self.status == 'banned'

    @property
    def display_name(self):
        """显示名称（昵称或学号）"""
        return self.nickname or self.student_id

    def __repr__(self):
        return f'<User {self.student_id}>'


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login 用户加载回调"""
    return User.query.get(int(user_id))
