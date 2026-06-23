"""
API 蓝图 — 为 Vue 3 组件提供 JSON 接口
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensions import db
from app.models.product import Product, ProductImage, Category
from app.models.favorite import Favorite

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/products')
@login_required
def get_products():
    """商品列表 JSON（Vue 商品列表组件调用）"""
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config['PRODUCTS_PER_PAGE']
    sort = request.args.get('sort', 'hot')
    category = request.args.get('category', '', type=str)
    condition = request.args.get('condition', '', type=str)
    min_price = request.args.get('minPrice', '', type=str)
    max_price = request.args.get('maxPrice', '', type=str)
    keyword = request.args.get('keyword', '', type=str)

    query = Product.query.filter(Product.status == 'approved')

    if keyword:
        query = query.filter(
            or_(Product.title.contains(keyword), Product.description.contains(keyword))
        )
    if category:
        cat = Category.query.filter_by(name=category).first()
        if cat:
            query = query.filter(Product.category_id == cat.id)
    if condition:
        query = query.filter(Product.condition == condition)
    if min_price:
        query = query.filter(Product.price >= float(min_price))
    if max_price:
        query = query.filter(Product.price <= float(max_price))

    # 排序
    sort_map = {
        'hot': Product.view_count.desc(),
        'newest': Product.created_at.desc(),
        'oldest': Product.created_at.asc(),
        'price_asc': Product.price.asc(),
        'price_desc': Product.price.desc(),
    }
    query = query.order_by(sort_map.get(sort, Product.view_count.desc()))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    items = []
    for p in pagination.items:
        items.append({
            'id': p.id,
            'title': p.title,
            'price': p.price,
            'original_price': p.original_price,
            'condition': p.condition,
            'category': p.category.name if p.category else '其他',
            'thumbnail': p.images.first().url if p.images.first() else '',
            'view_count': p.view_count,
            'favorite_count': p.favorite_count,
            'created_at': p.created_at.strftime('%m-%d %H:%M'),
        })

    return jsonify({
        'items': items,
        'total_pages': pagination.pages,
        'current_page': page,
        'total_items': pagination.total,
    })


@api_bp.route('/categories')
@login_required
def get_categories():
    """分类列表"""
    cats = Category.query.order_by(Category.sort_order).all()
    return jsonify([{
        'id': c.id,
        'name': c.name,
        'icon': c.icon,
    } for c in cats])


@api_bp.route('/nlp/recommend-category', methods=['POST'])
@login_required
def recommend_category():
    """NLP 分类推荐"""
    data = request.get_json()
    title = data.get('title', '')
    if len(title) < 2:
        return jsonify({'category_name': '', 'confidence': 0})

    from app.services.nlp_service import NLPService
    nlp = NLPService()
    result = nlp.recommend_category(title)
    return jsonify(result)


@api_bp.route('/favorites', methods=['POST'])
@login_required
def toggle_favorite():
    """收藏/取消收藏"""
    data = request.get_json()
    product_id = data.get('product_id')

    product = Product.query.get_or_404(product_id)
    fav = Favorite.query.filter_by(user_id=current_user.id, product_id=product_id).first()

    if fav:
        db.session.delete(fav)
        product.favorite_count = max(0, product.favorite_count - 1)
        db.session.commit()
        return jsonify({'favorited': False, 'count': product.favorite_count})
    else:
        fav = Favorite(user_id=current_user.id, product_id=product_id)
        db.session.add(fav)
        product.favorite_count += 1
        db.session.commit()
        return jsonify({'favorited': True, 'count': product.favorite_count})


@api_bp.route('/products/check-status/<int:product_id>')
@login_required
def check_favorite_status(product_id):
    """检查当前用户是否收藏了某商品"""
    fav = Favorite.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    return jsonify({'favorited': fav is not None})
