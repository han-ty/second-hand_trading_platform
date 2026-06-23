"""
定时任务调度模块
基于 APScheduler 实现：
- 商品过期自动下架（每天执行）
- 操作日志定期清理（每天执行，保留 90 天）
"""
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from app.extensions import db

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def expire_products():
    """将过期的在售商品自动下架"""
    from app.models.product import Product

    try:
        now = datetime.utcnow()
        expired = Product.query.filter(
            Product.status == 'approved',
            Product.expires_at.isnot(None),
            Product.expires_at < now,
        ).all()

        for product in expired:
            product.status = 'offline'

        db.session.commit()
        logger.info(f'[定时任务] 过期商品下架: {len(expired)} 件')
    except Exception as e:
        logger.error(f'[定时任务] 过期商品下架失败: {e}')
        db.session.rollback()


def clean_audit_logs(retention_days=90):
    """清理超过保留期限的操作日志"""
    from app.models.audit_log import AuditLog

    try:
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        deleted = AuditLog.query.filter(
            AuditLog.created_at < cutoff,
        ).delete(synchronize_session='fetch')

        db.session.commit()
        logger.info(f'[定时任务] 清理操作日志: {deleted} 条')
    except Exception as e:
        logger.error(f'[定时任务] 清理操作日志失败: {e}')
        db.session.rollback()


def clean_api_audit_logs(retention_days=90):
    """清理超过保留期限的 API 调用记录"""
    from app.models.api_log import ApiAuditLog

    try:
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        deleted = ApiAuditLog.query.filter(
            ApiAuditLog.created_at < cutoff,
        ).delete(synchronize_session='fetch')

        db.session.commit()
        logger.info(f'[定时任务] 清理 API 调用记录: {deleted} 条')
    except Exception as e:
        logger.error(f'[定时任务] 清理 API 调用记录失败: {e}')
        db.session.rollback()


def init_scheduler(app):
    """初始化并启动定时任务调度器"""
    retention_days = app.config.get('LOG_RETENTION_DAYS', 90)

    # ── 每天凌晨 3 点执行 ──
    scheduler.add_job(
        func=expire_products,
        trigger='cron',
        hour=3,
        minute=0,
        id='expire_products',
        name='过期商品下架',
        replace_existing=True,
    )

    scheduler.add_job(
        func=clean_audit_logs,
        trigger='cron',
        hour=3,
        minute=10,
        kwargs={'retention_days': retention_days},
        id='clean_audit_logs',
        name='清理操作日志',
        replace_existing=True,
    )

    scheduler.add_job(
        func=clean_api_audit_logs,
        trigger='cron',
        hour=3,
        minute=20,
        kwargs={'retention_days': retention_days},
        id='clean_api_audit_logs',
        name='清理 API 调用记录',
        replace_existing=True,
    )

    scheduler.start()
    logger.info('[定时任务] 调度器已启动 (APScheduler)')
    return scheduler