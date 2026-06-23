import os
from datetime import timedelta
from dotenv import load_dotenv

# 加载 .env 文件（项目根目录）
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基础配置"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # 数据库
    DB_USER = os.environ.get('DB_USER') or 'root'
    DB_PASSWORD = os.environ.get('DB_PASSWORD') or ''
    DB_HOST = os.environ.get('DB_HOST') or 'localhost'
    DB_PORT = os.environ.get('DB_PORT') or '3306'
    DB_NAME = os.environ.get('DB_NAME') or 'shixun_db'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f'mysql+mysqldb://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # 设为 True 可查看 SQL 日志

    # Redis
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'

    # 会话
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)

    # 文件上传（basedir 就是 app/ 目录，不要再嵌套 app）
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # 阿里云 API
    ALIBABA_ACCESS_KEY_ID = os.environ.get('ALIBABA_CLOUD_ACCESS_KEY_ID') or ''
    ALIBABA_ACCESS_SECRET = os.environ.get('ALIBABA_CLOUD_ACCESS_KEY_SECRET') or ''
    ALIBABA_GREEN_ENDPOINT = os.environ.get('ALIBABA_GREEN_ENDPOINT') or 'green-cip.cn-shanghai.aliyuncs.com'
    ALIBABA_OCR_ENDPOINT = os.environ.get('ALIBABA_OCR_ENDPOINT') or 'ocr.cn-shanghai.aliyuncs.com'

    # 业务参数
    MAX_PRODUCTS_PER_USER = 20
    PRODUCT_EXPIRE_DAYS = 30
    PRODUCTS_PER_PAGE = 20
    LOG_RETENTION_DAYS = 90
    MAX_LOGIN_ATTEMPTS = 5
    LOCKOUT_MINUTES = 30

    # 日志
    AUDIT_LOG_ENABLED = True


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    SQLALCHEMY_ECHO = True
    SECRET_KEY = 'dev-secret-key-abc123'


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False


class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
