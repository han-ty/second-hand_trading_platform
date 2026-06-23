from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models.user import User
from app.models.whitelist import StudentWhitelist
from app.extensions import db
from app.services.audit_service import AuditService

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """用户登录"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        student_id = request.form.get('student_id', '').strip()
        password = request.form.get('password', '')

        # 1. 检查白名单
        if not StudentWhitelist.query.filter_by(student_id=student_id).first():
            flash('该学号未在系统允许范围内，如有疑问请联系管理员', 'error')
            AuditService.log(
                operator_id=None,
                role_type='user',
                action_type='登录失败',
                description=f'学号不在白名单: {student_id}',
                ip_address=request.remote_addr,
            )
            return render_template('auth/login.html')

        # 2. 查找用户
        user = User.query.filter_by(student_id=student_id).first()
        if not user:
            flash('该学号未注册，请联系管理员创建账号', 'error')
            return render_template('auth/login.html')

        # 3. 检查封禁
        if user.is_banned():
            flash('该账号已被封禁，如有疑问请联系管理员', 'error')
            return render_template('auth/login.html')

        # 4. 检查锁定
        if user.is_locked():
            remaining = (user.locked_until - __import__('datetime').datetime.utcnow()).seconds // 60
            flash(f'账号已锁定，请 {remaining} 分钟后重试', 'error')
            return render_template('auth/login.html')

        # 5. 验证密码
        if not user.check_password(password):
            user.record_failed_attempt()
            db.session.commit()
            remaining = 5 - user.login_attempts
            flash(f'密码错误，剩余尝试次数 {remaining}', 'error')
            AuditService.log(
                operator_id=user.id,
                role_type='user',
                action_type='登录失败',
                description=f'密码错误: {student_id}',
                ip_address=request.remote_addr,
            )
            return render_template('auth/login.html')

        # 6. 登录成功
        user.reset_login_attempts()
        db.session.commit()
        login_user(user, remember=True)
        AuditService.log(
            operator_id=user.id,
            role_type='user',
            action_type='登录成功',
            description=f'学号: {student_id}',
            ip_address=request.remote_addr,
        )

        if user.must_change_password:
            flash('请先修改默认密码', 'info')
            return redirect(url_for('auth.change_password'))

        flash('登录成功', 'success')
        return redirect(url_for('main.index'))

    return render_template('auth/login.html')


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """修改密码"""
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if len(new_password) < 6:
            flash('密码不能少于 6 位', 'error')
            return render_template('auth/change_password.html')

        if new_password != confirm_password:
            flash('两次密码输入不一致', 'error')
            return render_template('auth/change_password.html')

        current_user.set_password(new_password)
        current_user.must_change_password = False
        db.session.commit()

        AuditService.log(
            operator_id=current_user.id,
            role_type='user',
            action_type='修改密码',
            description=f'学号: {current_user.student_id}',
            ip_address=request.remote_addr,
        )

        flash('密码修改成功', 'success')
        return redirect(url_for('main.index'))

    return render_template('auth/change_password.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """退出登录"""
    AuditService.log(
        operator_id=current_user.id,
        role_type='user',
        action_type='退出登录',
        description=f'学号: {current_user.student_id}',
        ip_address=request.remote_addr,
    )
    logout_user()
    flash('已退出登录', 'info')
    return redirect(url_for('auth.login'))
