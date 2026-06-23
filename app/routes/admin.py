"""管理后台路由"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime
from sqlalchemy import or_, func
from app.extensions import db
from app.models.product import Product
from app.models.report import Report
from app.models.user import User
from app.models.transaction import Transaction
from app.services.audit_service import AuditService

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not current_user.is_admin():
            from flask import abort
            abort(403)
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@admin_required
def dashboard():
    """管理后台首页"""
    pending_products = Product.query.filter_by(status='pending').count()
    high_risk_products = Product.query.filter_by(status='high_risk').count()
    pending_reports = Report.query.filter_by(status='pending').count()
    total_users = User.query.count()
    banned_users = User.query.filter_by(status='banned').count()
    total_products = Product.query.count()
    total_transactions = Transaction.query.filter_by(status='completed').count()

    return render_template('admin/dashboard.html',
                           pending_products=pending_products,
                           high_risk_products=high_risk_products,
                           pending_reports=pending_reports,
                           total_users=total_users,
                           banned_users=banned_users,
                           total_products=total_products,
                           total_transactions=total_transactions)


# ── 商品审核 ──

@admin_bp.route('/products')
@admin_required
def review_products():
    """商品审核列表"""
    status_filter = request.args.get('status', 'pending')
    query = Product.query

    if status_filter == 'pending':
        query = query.filter_by(status='pending')
    elif status_filter == 'high_risk':
        query = query.filter_by(status='high_risk')
    elif status_filter == 'all':
        query = query.filter(Product.status.in_(['pending', 'high_risk', 'approved', 'rejected']))
    else:
        query = query.filter_by(status=status_filter)

    products = query.order_by(
        Product.status == 'high_risk').order_by(Product.created_at.asc()
    ).all()

    return render_template('admin/review_products.html',
                           products=products, status_filter=status_filter)


@admin_bp.route('/products/<int:product_id>/approve', methods=['POST'])
@admin_required
def approve_product(product_id):
    """审核通过"""
    product = Product.query.get_or_404(product_id)
    if product.status in ('pending', 'high_risk'):
        product.status = 'approved'
        db.session.commit()
        AuditService.log(current_user.id, 'admin', '审核商品通过',
                         f'商品ID={product_id} 标题={product.title}',
                         target_id=product_id, ip_address=request.remote_addr)
        flash(f'"{product.title[:20]}" 审核通过', 'success')
    return redirect(url_for('admin.review_products', status=request.args.get('from', 'pending')))


@admin_bp.route('/products/<int:product_id>/reject', methods=['POST'])
@admin_required
def reject_product(product_id):
    """审核驳回"""
    product = Product.query.get_or_404(product_id)
    reason = request.form.get('reason', '').strip()
    if product.status in ('pending', 'high_risk'):
        product.status = 'rejected'
        product.reject_reason = reason or '不符合平台发布规范'
        db.session.commit()
        AuditService.log(current_user.id, 'admin', '审核商品驳回',
                         f'商品ID={product_id} 原因={reason}',
                         target_id=product_id, ip_address=request.remote_addr)
        flash(f'"{product.title[:20]}" 已驳回', 'info')
    return redirect(url_for('admin.review_products', status=request.args.get('from', 'pending')))


@admin_bp.route('/products/<int:product_id>/force-offline', methods=['POST'])
@admin_required
def force_offline(product_id):
    """强制下架"""
    product = Product.query.get_or_404(product_id)
    reason = request.form.get('reason', '').strip()
    if product.status in ('approved',):
        product.status = 'offline'
        product.reject_reason = f'管理员强制下架：{reason}' if reason else '管理员强制下架'
        db.session.commit()
        AuditService.log(current_user.id, 'admin', '强制下架商品',
                         f'商品ID={product_id} 原因={reason}',
                         target_id=product_id, ip_address=request.remote_addr)
        flash('商品已强制下架', 'success')
    return redirect(url_for('admin.review_products', status='all'))


# ── 举报处理 ──

@admin_bp.route('/reports')
@admin_required
def reports():
    """举报列表"""
    status_filter = request.args.get('status', 'pending')
    query = Report.query
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    reports = query.order_by(Report.status == 'pending').order_by(Report.created_at.desc()).all()
    return render_template('admin/reports.html', reports=reports, status_filter=status_filter)


@admin_bp.route('/reports/<int:report_id>/handle', methods=['POST'])
@admin_required
def handle_report(report_id):
    """处理举报"""
    report = Report.query.get_or_404(report_id)
    action = request.form.get('action', '')
    opinion = request.form.get('opinion', '').strip()

    if report.status != 'pending':
        flash('该举报已处理', 'info')
        return redirect(url_for('admin.reports'))

    if action == 'ignore':
        report.status = 'ignored'
        report.result = '举报无效，已忽略'
    elif action == 'offline':
        report.status = 'resolved'
        report.result = '商品已下架'
        report.product.status = 'offline'
        report.product.reject_reason = f'因举报下架：{report.reason}'
    elif action == 'warn':
        report.status = 'resolved'
        report.result = '已警告卖家'
    elif action == 'ban':
        report.status = 'resolved'
        report.result = '已封禁卖家账号'
        report.product.seller.status = 'banned'
    else:
        flash('请选择处理方式', 'error')
        return redirect(url_for('admin.reports'))

    report.result_detail = opinion
    report.handler_id = current_user.id
    report.handled_at = datetime.utcnow()
    db.session.commit()

    AuditService.log(current_user.id, 'admin', '处理举报',
                     f'举报ID={report_id} 处理方式={action}',
                     target_id=report_id, ip_address=request.remote_addr)
    flash('举报处理完成', 'success')
    return redirect(url_for('admin.reports'))


# ── 用户管理 ──

@admin_bp.route('/users')
@admin_required
def users():
    """用户列表"""
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '')

    query = User.query
    if search:
        query = query.filter(
            or_(User.student_id.contains(search), User.nickname.contains(search))
        )
    if status_filter == 'banned':
        query = query.filter_by(status='banned')
    elif status_filter == 'active':
        query = query.filter_by(status='active')

    users = query.order_by(User.created_at.desc()).limit(100).all()

    # 每个用户的统计
    user_stats = {}
    for u in users:
        user_stats[u.id] = {
            'product_count': Product.query.filter_by(seller_id=u.id).count(),
            'report_count': 0,  # 简化为不从子查询统计
        }

    return render_template('admin/users.html', users=users,
                           user_stats=user_stats, search=search,
                           status_filter=status_filter)


@admin_bp.route('/users/<int:user_id>/ban', methods=['POST'])
@admin_required
def ban_user(user_id):
    """封禁用户"""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能封禁自己', 'error')
        return redirect(url_for('admin.users'))

    reason = request.form.get('reason', '').strip()
    user.status = 'banned'
    # 同时下架该用户所有在售商品
    Product.query.filter_by(seller_id=user_id, status='approved').update({'status': 'offline'})
    db.session.commit()

    AuditService.log(current_user.id, 'admin', '封禁用户',
                     f'学号={user.student_id} 原因={reason}',
                     target_id=user_id, ip_address=request.remote_addr)
    flash(f'用户 {user.student_id} 已封禁', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/unban', methods=['POST'])
@admin_required
def unban_user(user_id):
    """解封用户"""
    user = User.query.get_or_404(user_id)
    user.status = 'active'
    db.session.commit()

    AuditService.log(current_user.id, 'admin', '解封用户',
                     f'学号={user.student_id}',
                     target_id=user_id, ip_address=request.remote_addr)
    flash(f'用户 {user.student_id} 已解封', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@admin_required
def reset_user_password(user_id):
    """重置用户密码为默认值 0"""
    user = User.query.get_or_404(user_id)
    user.set_password('0')
    user.must_change_password = True
    db.session.commit()

    AuditService.log(current_user.id, 'admin', '重置用户密码',
                     f'学号={user.student_id}',
                     target_id=user_id, ip_address=request.remote_addr)
    flash(f'用户 {user.student_id} 的密码已重置为 0，下次登录需修改', 'success')
    return redirect(url_for('admin.users'))


# ── API 用量统计 ──

@admin_bp.route('/api-stats')
@admin_required
def api_stats():
    """阿里云 API 调用统计"""
    from app.models.api_log import ApiAuditLog

    # 总调用次数
    total_calls = ApiAuditLog.query.count()
    text_calls = ApiAuditLog.query.filter_by(call_type='text_check').count()
    image_calls = ApiAuditLog.query.filter_by(call_type='image_check').count()
    ocr_calls = ApiAuditLog.query.filter_by(call_type='ocr').count()

    # 违规检测次数
    violations = ApiAuditLog.query.filter_by(is_violation=True).count()

    # 平均耗时
    avg_duration = db.session.query(
        func.avg(ApiAuditLog.duration_ms)
    ).scalar() or 0

    # 最近调用记录
    recent = ApiAuditLog.query.order_by(
        ApiAuditLog.created_at.desc()
    ).limit(20).all()

    # 估算费用（阿里云定价约 0.0015 元/次文本，0.003 元/次图片，0.01 元/次 OCR）
    estimated_cost = round(
        text_calls * 0.0015 + image_calls * 0.003 + ocr_calls * 0.01, 2
    )

    return render_template('admin/api_stats.html',
                           total_calls=total_calls,
                           text_calls=text_calls,
                           image_calls=image_calls,
                           ocr_calls=ocr_calls,
                           violations=violations,
                           avg_duration=round(avg_duration, 1),
                           recent=recent,
                           estimated_cost=estimated_cost)


# ── 敏感词管理 ──

@admin_bp.route('/forbidden-words')
@admin_required
def forbidden_words():
    """敏感词管理"""
    from app.models.forbidden_word import ForbiddenWordCustom
    words = ForbiddenWordCustom.query.filter_by(is_active=True).order_by(
        ForbiddenWordCustom.created_at.desc()).all()
    return render_template('admin/forbidden_words.html', words=words)


@admin_bp.route('/forbidden-words/add', methods=['POST'])
@admin_required
def add_forbidden_word():
    """添加敏感词"""
    from app.models.forbidden_word import ForbiddenWordCustom
    word = request.form.get('word', '').strip()
    level = request.form.get('level', 'review')
    if word:
        existing = ForbiddenWordCustom.query.filter_by(word=word).first()
        if existing:
            existing.is_active = True
            existing.level = level
        else:
            db.session.add(ForbiddenWordCustom(
                word=word, level=level, created_by=current_user.id))
        db.session.commit()
        flash(f'敏感词 "{word}" 已添加', 'success')
    return redirect(url_for('admin.forbidden_words'))


@admin_bp.route('/forbidden-words/<int:word_id>/remove', methods=['POST'])
@admin_required
def remove_forbidden_word(word_id):
    """移除敏感词"""
    from app.models.forbidden_word import ForbiddenWordCustom
    word = ForbiddenWordCustom.query.get_or_404(word_id)
    word.is_active = False
    db.session.commit()
    flash(f'敏感词 "{word.word}" 已移除', 'info')
    return redirect(url_for('admin.forbidden_words'))


# ── NLP 模型管理 ──

@admin_bp.route('/nlp-train', methods=['POST'])
@admin_required
def train_nlp_model():
    """训练分类推荐模型"""
    from app.services.nlp_service import NLPService
    nlp = NLPService()
    data = nlp.collect_feedback()
    if len(data) < 50:
        flash(f'训练数据不足（当前 {len(data)} 条，需要 ≥ 50 条）', 'error')
    else:
        success = nlp.train_from_feedback(data)
        if success:
            flash(f'模型训练完成，样本数：{len(data)}', 'success')
        else:
            flash('模型训练失败，请查看日志', 'error')
    return redirect(url_for('admin.api_stats'))
