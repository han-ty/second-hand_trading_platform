from flask import Flask
from app.config import config_map
from app.extensions import db, migrate, login_manager, init_redis


def create_app(config_name=None):
    """应用工厂函数"""
    if config_name is None:
        config_name = 'development'

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # ── 初始化扩展 ──
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'
    login_manager.login_message_category = 'warning'

    try:
        init_redis(app)
    except Exception:
        pass  # Redis 不可用时不影响启动

    # ── 注册蓝图 ──
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.routes.main import main_bp
    app.register_blueprint(main_bp)

    from app.routes.product import product_bp
    app.register_blueprint(product_bp, url_prefix='/product')

    from app.routes.user import user_bp
    app.register_blueprint(user_bp, url_prefix='/user')

    from app.routes.admin import admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    from app.routes.api import api_bp
    app.register_blueprint(api_bp)

    from app.routes.transaction import tx_bp
    app.register_blueprint(tx_bp, url_prefix='/transaction')

    from app.routes.review import review_bp
    app.register_blueprint(review_bp, url_prefix='/review')

    from app.routes.report import report_bp
    app.register_blueprint(report_bp, url_prefix='/report')

    from app.routes.message import msg_bp
    app.register_blueprint(msg_bp, url_prefix='/message')

    # ── 注册中间件 ──
    from app.middleware.audit import register_audit_middleware
    register_audit_middleware(app)

    # ── 注册错误处理 ──
    register_error_handlers(app)

    # ── 确保上传目录存在 ──
    import os
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # ── 启动定时任务调度器 ──
    from app.services.scheduler import init_scheduler
    init_scheduler(app)

    return app


def register_error_handlers(app):
    """注册全局错误处理"""

    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        from flask import render_template
        db.session.rollback()
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden(e):
        from flask import render_template
        return render_template('errors/403.html'), 403
