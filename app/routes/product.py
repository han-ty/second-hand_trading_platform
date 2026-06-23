"""商品路由 — 发布、列表、详情、搜索、管理"""
import os
import uuid
import threading
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models.product import Product, ProductImage, Category
from app.models.favorite import Favorite
from app.services.content_check import ContentCheckService
from app.services.audit_service import AuditService
from app.services.local_filter import LocalWordFilter
from app.services.ocr_service import OCRService

product_bp = Blueprint('product', __name__, url_prefix='/product')


def save_upload(file):
    """保存上传文件，返回相对路径"""
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else 'jpg'
    if ext not in current_app.config.get('ALLOWED_IMAGE_EXTENSIONS', {'jpg', 'jpeg', 'png', 'gif', 'webp'}):
        raise ValueError('不支持的图片格式')
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    return f'/static/uploads/{filename}'


# ═══════════════════════════════════════════
# 商品列表（服务端渲染 + Vue 局部增强）
# ═══════════════════════════════════════════

@product_bp.route('/')
@login_required
def list():
    """商品列表 — 重定向到首页（首页即浏览页）"""
    qs = request.query_string.decode()
    return redirect(url_for('main.index') + ('?' + qs if qs else ''))


# ═══════════════════════════════════════════
# 发布商品
# ═══════════════════════════════════════════

@product_bp.route('/publish', methods=['GET', 'POST'])
@login_required
def publish():
    """发布商品"""
    if current_user.is_banned():
        flash('账号已被封禁，无法发布商品', 'error')
        return redirect(url_for('product.list'))

    active_count = Product.query.filter(
        Product.seller_id == current_user.id,
        Product.status.in_(['pending', 'approved'])
    ).count()
    if active_count >= current_app.config['MAX_PRODUCTS_PER_USER']:
        flash(f'同时最多上架 {current_app.config["MAX_PRODUCTS_PER_USER"]} 件商品', 'error')
        return redirect(url_for('product.list'))

    categories = Category.query.order_by(Category.sort_order).all()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category_id = request.form.get('category_id', type=int)
        condition = request.form.get('condition', '')
        original_price = request.form.get('original_price', '')
        price = request.form.get('price', type=float)
        contact = request.form.get('contact', '').strip()

        errors = {}
        if not title or len(title) > 60:
            errors['title'] = '标题为1~60字'
        if not description:
            errors['description'] = '请输入商品描述'
        if not category_id:
            errors['category_id'] = '请选择分类'
        if condition not in ('new', 'like_new', 'light_use', 'heavy_use'):
            errors['condition'] = '请选择成色'
        if not price or price <= 0:
            errors['price'] = '请输入有效价格'

        if errors:
            return render_template('product/publish.html', categories=categories,
                                   errors=errors, form=request.form)

        # 违禁词检测
        checker = ContentCheckService()
        local_filter = LocalWordFilter()
        combined_text = f"{title} {description}"

        local_result = local_filter.check(combined_text)
        if local_result['risk_level'] == 'block':
            flash(f'包含违规词：{", ".join(local_result["matched_words"])}', 'error')
            return render_template('product/publish.html', categories=categories,
                                   form=request.form, errors={})

        is_high_risk = local_result['risk_level'] == 'review'

        text_result = checker.check_text(combined_text)
        if text_result['risk_level'] == 'block':
            flash(f'内容包含违规信息，请修改后重试', 'error')
            return render_template('product/publish.html', categories=categories,
                                   form=request.form, errors={})
        if text_result['risk_level'] == 'review':
            is_high_risk = True

        # 处理图片
        files = request.files.getlist('images')
        if not files or not any(f.filename for f in files):
            return render_template('product/publish.html', categories=categories,
                                   form=request.form, errors={'images': '至少1张图片'})
        if len(files) > 10:
            flash('最多上传 10 张图片', 'error')
            return render_template('product/publish.html', categories=categories,
                                   form=request.form, errors={})

        product = Product(
            seller_id=current_user.id,
            title=title,
            description=description,
            category_id=category_id,
            condition=condition,
            original_price=float(original_price) if original_price else None,
            price=price,
            contact=contact or current_user.contact_info,
            status='high_risk' if is_high_risk else 'pending',
        )
        product.set_expiry(current_app.config['PRODUCT_EXPIRE_DAYS'])

        for i, f in enumerate(files):
            if f and f.filename:
                try:
                    url = save_upload(f)
                    product.images.append(ProductImage(url=url, sort_order=i))
                except ValueError as e:
                    flash(str(e), 'error')
                    return render_template('product/publish.html', categories=categories,
                                           form=request.form, errors={})

        db.session.add(product)
        db.session.commit()

        AuditService.log(current_user.id, 'user', '发布商品',
                         f'商品ID={product.id} 标题={title}',
                         target_id=product.id, ip_address=request.remote_addr)

        # 异步 OCR
        first_img = product.images.first()
        if first_img:
            from flask import copy_current_request_context
            @copy_current_request_context
            def ocr_task():
                _async_ocr_product(current_app._get_current_object(), product.id, first_img.url)
            threading.Thread(target=ocr_task, daemon=True).start()

        flash('商品发布成功，等待管理员审核', 'success')
        return redirect(url_for('product.my'))

    return render_template('product/publish.html', categories=categories, errors={}, form={})


# ═══════════════════════════════════════════
# 我的发布
# ═══════════════════════════════════════════

@product_bp.route('/my')
@login_required
def my():
    status_filter = request.args.get('status', '')
    query = Product.query.filter_by(seller_id=current_user.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    products = query.order_by(Product.created_at.desc()).all()
    return render_template('product/my.html', products=products, status_filter=status_filter)


# ═══════════════════════════════════════════
# 商品详情
# ═══════════════════════════════════════════

@product_bp.route('/<int:product_id>')
@login_required
def detail(product_id):
    product = Product.query.get_or_404(product_id)
    product.view_count += 1

    action = request.args.get('action', '')
    if action == 'contact':
        AuditService.log(current_user.id, 'user', '联系卖家',
                         f'商品ID={product_id} 卖家={product.seller.student_id}',
                         target_id=product_id, ip_address=request.remote_addr)

    db.session.commit()

    is_favorited = Favorite.query.filter_by(
        user_id=current_user.id, product_id=product_id).first() is not None

    # 这个商品当前用户的交易
    from app.models.transaction import Transaction
    from sqlalchemy import or_ as sql_or2
    my_tx = Transaction.query.filter_by(
        product_id=product_id
    ).filter(
        sql_or2(Transaction.buyer_id == current_user.id, Transaction.seller_id == current_user.id)
    ).first()

    return render_template('product/detail.html', product=product,
                           is_favorited=is_favorited, my_tx=my_tx)


# ═══════════════════════════════════════════
# 编辑、下架、标记已售
# ═══════════════════════════════════════════

@product_bp.route('/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(product_id):
    product = Product.query.get_or_404(product_id)
    if product.seller_id != current_user.id:
        flash('无权操作', 'error')
        return redirect(url_for('product.list'))
    if product.status not in ('pending', 'approved', 'rejected'):
        flash('当前状态不允许编辑', 'error')
        return redirect(url_for('product.my'))

    categories = Category.query.order_by(Category.sort_order).all()

    if request.method == 'POST':
        product.title = request.form.get('title', '').strip()
        product.description = request.form.get('description', '').strip()
        product.category_id = request.form.get('category_id', type=int)
        product.condition = request.form.get('condition', '')
        price = request.form.get('price', type=float)
        if price and price > 0:
            product.price = price
        op = request.form.get('original_price', '')
        product.original_price = float(op) if op else None
        product.contact = request.form.get('contact', '').strip()
        if product.status == 'rejected':
            product.status = 'pending'
            product.reject_reason = ''
        db.session.commit()
        AuditService.log(current_user.id, 'user', '编辑商品',
                         f'商品ID={product_id}', target_id=product_id, ip_address=request.remote_addr)
        flash('商品已更新', 'success')
        return redirect(url_for('product.my'))

    return render_template('product/edit.html', product=product, categories=categories)


@product_bp.route('/<int:product_id>/offline', methods=['POST'])
@login_required
def offline(product_id):
    product = Product.query.get_or_404(product_id)
    if product.seller_id != current_user.id:
        flash('无权操作', 'error')
    elif product.status in ('approved', 'pending'):
        product.status = 'offline'
        db.session.commit()
        AuditService.log(current_user.id, 'user', '下架商品',
                         f'商品ID={product_id}', target_id=product_id, ip_address=request.remote_addr)
        flash('商品已下架', 'success')
    return redirect(url_for('product.my'))


@product_bp.route('/<int:product_id>/mark-sold', methods=['POST'])
@login_required
def mark_sold(product_id):
    product = Product.query.get_or_404(product_id)
    if product.seller_id != current_user.id:
        flash('无权操作', 'error')
    elif product.status == 'approved':
        product.status = 'sold'
        db.session.commit()
        AuditService.log(current_user.id, 'user', '标记已售',
                         f'商品ID={product_id}', target_id=product_id, ip_address=request.remote_addr)
        flash('已标记为售出', 'success')
    return redirect(url_for('product.my'))


# ═══════════════════════════════════════════
# 搜索
# ═══════════════════════════════════════════

@product_bp.route('/search')
@login_required
def search():
    keyword = request.args.get('q', '').strip()
    categories = Category.query.order_by(Category.sort_order).all()
    products = []
    if keyword:
        from sqlalchemy import or_ as sql_or
        products = Product.query.filter(
            Product.status == 'approved',
            sql_or(Product.title.contains(keyword), Product.description.contains(keyword))
        ).order_by(Product.created_at.desc()).limit(20).all()
    return render_template('product/search.html', keyword=keyword,
                           categories=categories, products=products)


# ═══════════════════════════════════════════
# Vue 增强 API（筛选翻页）
# ═══════════════════════════════════════════

@product_bp.route('/api/list')
@login_required
def api_list():
    """Vue 组件调用的 JSON 接口"""
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'hot')
    category = request.args.get('category', '')
    condition = request.args.get('condition', '')
    min_price = request.args.get('minPrice', '')
    max_price = request.args.get('maxPrice', '')
    keyword = request.args.get('keyword', '')

    from sqlalchemy import or_ as sql_or
    per_page = current_app.config['PRODUCTS_PER_PAGE']
    query = Product.query.filter(Product.status == 'approved')

    if keyword:
        query = query.filter(sql_or(Product.title.contains(keyword), Product.description.contains(keyword)))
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

    sort_map = {
        'hot': Product.view_count.desc(), 'newest': Product.created_at.desc(),
        'oldest': Product.created_at.asc(), 'price_asc': Product.price.asc(),
        'price_desc': Product.price.desc(),
    }
    query = query.order_by(sort_map.get(sort, Product.view_count.desc()))
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    items = [{
        'id': p.id, 'title': p.title, 'price': p.price,
        'original_price': p.original_price,
        'condition': p.condition,
        'category': p.category.name if p.category else '',
        'thumbnail': p.images.first().url if p.images.first() else '',
        'view_count': p.view_count, 'favorite_count': p.favorite_count,
        'created_at': p.created_at.strftime('%m-%d %H:%M'),
    } for p in pagination.items]

    return jsonify({'items': items, 'total_pages': pagination.pages,
                    'current_page': page, 'total_items': pagination.total})


# ═══════════════════════════════════════════
# 异步 OCR
# ═══════════════════════════════════════════

def _async_ocr_product(app, product_id, image_url):
    with app.app_context():
        try:
            ocr = OCRService()
            result = ocr.recognize_text(image_url)
            if result['text']:
                from app.models.ocr_result import OcrResult
                db.session.add(OcrResult(
                    product_id=product_id, image_url=image_url,
                    text=result['text'], confidence=result['confidence'],
                    phone_numbers=','.join(result['phone_numbers']),
                    social_accounts=','.join(result['social_accounts']),
                ))
                if result['phone_numbers'] or result['social_accounts']:
                    p = Product.query.get(product_id)
                    if p and p.status == 'pending':
                        p.status = 'high_risk'
                db.session.commit()
        except Exception:
            pass
