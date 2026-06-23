"""评价路由"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.extensions import db
from app.models.transaction import Transaction
from app.models.review import Review
from app.services.audit_service import AuditService

review_bp = Blueprint('review', __name__, url_prefix='/review')


@review_bp.route('/write/<int:tx_id>', methods=['GET', 'POST'])
@login_required
def write(tx_id):
    """写评价"""
    tx = Transaction.query.get_or_404(tx_id)

    if current_user.id not in (tx.buyer_id, tx.seller_id):
        flash('无权操作', 'error')
        return redirect(url_for('transaction.my'))

    if tx.status != 'completed':
        flash('交易完成后才能评价', 'error')
        return redirect(url_for('transaction.my'))

    # 确定被评价者
    reviewee_id = tx.seller_id if current_user.id == tx.buyer_id else tx.buyer_id

    # 检查是否已评价
    existing = Review.query.filter_by(transaction_id=tx_id, reviewer_id=current_user.id).first()
    if existing:
        flash('您已评价过该交易', 'info')
        return redirect(url_for('transaction.my'))

    if request.method == 'POST':
        rating = request.form.get('rating', '')
        content = request.form.get('content', '').strip()

        if rating not in ('good', 'neutral', 'bad'):
            flash('请选择评价等级', 'error')
            return render_template('review/write.html', tx=tx)

        review = Review(
            transaction_id=tx_id,
            reviewer_id=current_user.id,
            reviewee_id=reviewee_id,
            rating=rating,
            content=content,
        )
        db.session.add(review)
        db.session.commit()

        AuditService.log(current_user.id, 'user', '评价',
                         f'交易ID={tx_id} 评级={rating}',
                         target_id=review.id, ip_address=request.remote_addr)

        flash('评价成功', 'success')
        return redirect(url_for('transaction.my'))

    return render_template('review/write.html', tx=tx)


@review_bp.route('/my')
@login_required
def my():
    """我的评价"""
    given = Review.query.filter_by(reviewer_id=current_user.id).order_by(
        Review.created_at.desc()).all()
    received = Review.query.filter_by(reviewee_id=current_user.id).order_by(
        Review.created_at.desc()).all()

    # 好评率
    good_count = Review.query.filter_by(reviewee_id=current_user.id, rating='good').count()
    total_count = Review.query.filter_by(reviewee_id=current_user.id).count()
    rate = round(good_count / total_count * 100, 1) if total_count > 0 else 0

    return render_template('review/my.html', given=given, received=received,
                           good_rate=rate, total_count=total_count)
