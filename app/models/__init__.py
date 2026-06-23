from app.models.user import User
from app.models.whitelist import StudentWhitelist
from app.models.product import Category, Product, ProductImage, ProductTradeMethod
from app.models.favorite import Favorite
from app.models.transaction import Transaction
from app.models.review import Review
from app.models.report import Report
from app.models.announcement import Announcement
from app.models.audit_log import AuditLog
from app.models.api_log import ApiAuditLog, ImageAuditLog
from app.models.forbidden_word import ForbiddenWordCustom
from app.models.ocr_result import OcrResult
from app.models.message import Conversation, Message

# 注册 ORM 事件监听（磁盘文件清理等副作用）
from app.models.events import register_events
register_events()

__all__ = [
    'User',
    'StudentWhitelist',
    'Category',
    'Product',
    'ProductImage',
    'ProductTradeMethod',
    'Favorite',
    'Transaction',
    'Review',
    'Report',
    'Announcement',
    'AuditLog',
    'ApiAuditLog',
    'ImageAuditLog',
    'ForbiddenWordCustom',
    'OcrResult',
    'Conversation',
    'Message',
]
