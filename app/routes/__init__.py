from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.product import product_bp
from app.routes.user import user_bp
from app.routes.admin import admin_bp

__all__ = ['auth_bp', 'main_bp', 'product_bp', 'user_bp', 'admin_bp']
