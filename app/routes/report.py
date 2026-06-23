"""举报路由"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.extensions import db
from app.models.product import Product
from app.models.report import Report
from app.services.audit_service import AuditService

report_bp = Blueprint('report', __name__, url_prefix='/report')


@report_bp.route('/file/<int:product_id>', methods=['GET', 'POST'])
@login_required
def file(product_id):
    """举报商品"""
    product = Product.query.get_or_404(product_id)

    if product.seller_id == current_user.id:
        flash('不能举报自己的商品', 'error')
        return redirect(url_for('product.detail', product_id=product_id))

    # 检查是否已举报过
    existing = Report.query.filter_by(
        product_id=product_id, reporter_id=current_user.id, status='pending'
    ).first()
    if existing:
        flash('您已举报过该商品，等待管理员处理', 'info')
        return redirect(url_for('product.detail', product_id=product_id))

    if request.method == 'POST':
        reason = request.form.get('reason', '')
        detail = request.form.get('detail', '').strip()

        reasons = ['虚假信息', '违禁品', '欺诈行为', '重复发布', '其他']
        if reason not in reasons:
            flash('请选择举报原因', 'error')
            return render_template('report/file.html', product=product, reasons=reasons)

        report = Report(
            product_id=product_id,
            reporter_id=current_user.id,
            reason=reason,
            detail=detail,
        )
        db.session.add(report)
        db.session.commit()

        AuditService.log(current_user.id, 'user', '举报商品',
                         f'商品ID={product_id} 原因={reason}',
                         target_id=product_id, ip_address=request.remote_addr)

        flash('举报已提交，管理员将尽快处理', 'success')
        return redirect(url_for('product.detail', product_id=product_id))

    reasons = ['虚假信息', '违禁品', '欺诈行为', '重复发布', '其他']
    return render_template('report/file.html', product=product, reasons=reasons)
