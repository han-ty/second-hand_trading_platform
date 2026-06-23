"""
SQLAlchemy 事件监听器
处理 ORM 无法自动完成的副作用：磁盘文件清理等
"""
import os
from flask import current_app
from sqlalchemy import event


def _delete_image_files(product):
    """删除商品关联的磁盘图片文件"""
    try:
        upload_folder = current_app.config.get('UPLOAD_FOLDER')
        if not upload_folder:
            return
        for image in product.images:
            file_path = os.path.join(upload_folder, image.url.lstrip('/'))
            if os.path.isfile(file_path):
                os.remove(file_path)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f'Failed to delete image files for product {product.id}: {e}')


def register_events():
    """注册所有 SQLAlchemy 事件"""
    from app.models.product import Product
    from app.models.review import Review

    @event.listens_for(Product, 'before_delete')
    def before_product_delete(mapper, connection, target):
        """商品删除前：清理磁盘图片文件"""
        _delete_image_files(target)

    @event.listens_for(Review, 'after_insert')
    def after_review_insert(mapper, connection, target):
        """评价创建后：使被评价者的信誉缓存失效"""
        from app.services.reputation import invalidate_reputation
        invalidate_reputation(target.reviewee_id)
