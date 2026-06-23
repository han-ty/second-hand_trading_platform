from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
import redis as redis_lib

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
redis_client = None


def init_redis(app):
    """初始化 Redis 连接"""
    global redis_client
    redis_client = redis_lib.from_url(app.config['REDIS_URL'])
    return redis_client
