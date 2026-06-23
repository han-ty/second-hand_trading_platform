"""用户路由"""
import os
import uuid
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app.extensions import db
from app.models.user import User
from app.models.favorite import Favorite
from app.models.product import Product
from app.services.audit_service import AuditService

user_bp = Blueprint('user', __name__)


def save_avatar(file):
    """保存头像文件"""
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else 'jpg'
    if ext not in ('jpg', 'jpeg', 'png', 'gif', 'webp'):
        raise ValueError('不支持的图片格式')
    filename = f"avatar_{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    return f'/static/uploads/{filename}'


@user_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """个人信息管理"""
    if request.method == 'POST':
        nickname = request.form.get('nickname', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        contact_info = request.form.get('contact_info', '').strip()
        avatar_file = request.files.get('avatar')

        changes = []

        # 头像上传
        if avatar_file and avatar_file.filename:
            try:
                url = save_avatar(avatar_file)
                changes.append(f'头像已更新')
                current_user.avatar = url
            except ValueError as e:
                flash(str(e), 'error')
                return redirect(url_for('user.profile'))

        if nickname != current_user.nickname:
            changes.append(f'昵称: {current_user.nickname} → {nickname}')
            current_user.nickname = nickname
        if phone != current_user.phone:
            changes.append(f'手机号: {current_user.phone} → {phone}')
            current_user.phone = phone
        if email != current_user.email:
            changes.append(f'邮箱: {current_user.email} → {email}')
            current_user.email = email
        if contact_info != current_user.contact_info:
            changes.append(f'联系方式: {current_user.contact_info} → {contact_info}')
            current_user.contact_info = contact_info

        if changes:
            db.session.commit()
            AuditService.log(current_user.id, 'user', '修改个人信息',
                             '; '.join(changes), ip_address=request.remote_addr)
            flash('个人信息已更新', 'success')
        else:
            flash('未检测到更改', 'info')

        return redirect(url_for('user.profile'))

    return render_template('user/profile.html')


@user_bp.route('/<int:user_id>')
@login_required
def public_profile(user_id):
    """查看他人公开主页"""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        return redirect(url_for('user.profile'))

    # 在售 + 已售商品
    selling = Product.query.filter_by(seller_id=user_id, status='approved').order_by(
        Product.created_at.desc()).limit(8).all()
    sold = Product.query.filter_by(seller_id=user_id, status='sold').order_by(
        Product.created_at.desc()).limit(8).all()

    # 好评率
    from app.models.review import Review
    good = Review.query.filter_by(reviewee_id=user_id, rating='good').count()
    total = Review.query.filter_by(reviewee_id=user_id).count()
    rate = round(good / total * 100, 1) if total > 0 else 0

    return render_template('user/public_profile.html', user=user,
                           selling=selling, sold=sold,
                           good_rate=rate, review_count=total)


@user_bp.route('/favorites')
@login_required
def favorites():
    """我的收藏"""
    favs = Favorite.query.filter_by(user_id=current_user.id).order_by(
        Favorite.created_at.desc()).all()
    return render_template('user/favorites.html', favs=favs)
