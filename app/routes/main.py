"""首页路由 — 商品浏览 + 筛选"""
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request
from sqlalchemy import or_ as sql_or
from app.models.announcement import Announcement
from app.models.product import Product, Category

main_bp = Blueprint('main', __name__)


@main_bp.app_template_global()
def _relative_time(dt):
    """相对时间显示：'刚刚' / '3分钟前' / '2小时前' / '3天前' / '1月5日'"""
    if not dt:
        return ''
    now = datetime.utcnow()
    diff = now - dt
    if diff < timedelta(minutes=1):
        return '刚刚'
    elif diff < timedelta(hours=1):
        return f'{diff.seconds // 60}分钟前'
    elif diff < timedelta(days=1):
        return f'{diff.seconds // 3600}小时前'
    elif diff < timedelta(days=7):
        return f'{diff.days}天前'
    else:
        return dt.strftime('%m月%d日')


@main_bp.route('/')
def index():
    """首页 — 商品浏览 + 分类筛选 + 排序"""
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', '').strip()
    condition = request.args.get('condition', '').strip()
    sort = request.args.get('sort', 'hot')
    keyword = request.args.get('keyword', '').strip()
    per_page = 12

    # 商品查询
    query = Product.query.filter(Product.status == 'approved')

    if keyword:
        query = query.filter(sql_or(
            Product.title.contains(keyword),
            Product.description.contains(keyword),
        ))
    if category:
        cat = Category.query.filter_by(name=category).first()
        if cat:
            query = query.filter(Product.category_id == cat.id)
    if condition:
        query = query.filter(Product.condition == condition)

    sort_map = {
        'hot': Product.view_count.desc(),
        'newest': Product.created_at.desc(),
    }
    query = query.order_by(sort_map.get(sort, Product.view_count.desc()))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # 其他数据
    announcements = Announcement.query.filter_by(is_active=True).order_by(
        Announcement.created_at.desc()).limit(3).all()
    categories = Category.query.order_by(Category.sort_order).all()

    # 卖家信息预加载
    products = pagination.items

    return render_template('main/index.html',
                           products=products,
                           pagination=pagination,
                           categories=categories,
                           announcements=announcements,
                           sort=sort,
                           category=category,
                           condition=condition,
                           keyword=keyword)
