"""交易路由"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.extensions import db
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.message import Conversation, Message
from app.services.audit_service import AuditService

tx_bp = Blueprint('transaction', __name__, url_prefix='/transaction')


@tx_bp.route('/create/<int:product_id>', methods=['POST'])
@login_required
def create(product_id):
    """买家发起交易意向"""
    product = Product.query.get_or_404(product_id)

    if product.seller_id == current_user.id:
        flash('不能购买自己的商品', 'error')
        return redirect(url_for('product.detail', product_id=product_id))

    if product.status != 'approved':
        flash('该商品当前不可购买', 'error')
        return redirect(url_for('product.detail', product_id=product_id))

    # 检查是否已有进行中的交易
    existing = Transaction.query.filter_by(
        product_id=product_id,
        buyer_id=current_user.id,
    ).filter(Transaction.status.in_(['pending', 'in_progress'])).first()

    if existing:
        flash('您已对该商品发起过交易意向，请查看我的交易', 'info')
        return redirect(url_for('transaction.my'))

    tx = Transaction(
        product_id=product_id,
        buyer_id=current_user.id,
        seller_id=product.seller_id,
        status='pending',
    )
    db.session.add(tx)
    db.session.commit()

    # 自动创建会话
    conv = Conversation.query.filter_by(
        product_id=product_id, buyer_id=current_user.id, seller_id=product.seller_id
    ).first()
    if not conv:
        conv = Conversation(
            product_id=product_id,
            buyer_id=current_user.id,
            seller_id=product.seller_id,
        )
        db.session.add(conv)
        db.session.flush()
        # 发送开场消息
        greeting = f'你好，我对你的商品「{product.title}」很感兴趣，想了解更多信息。'
        msg = Message(conversation_id=conv.id, sender_id=current_user.id, content=greeting)
        db.session.add(msg)
        conv.last_message = greeting[:200]
        conv.seller_unread = 1
        db.session.commit()

    AuditService.log(current_user.id, 'user', '发起交易',
                     f'交易ID={tx.id} 商品ID={product_id}',
                     target_id=tx.id, ip_address=request.remote_addr)

    flash('交易意向已发送，请在消息中与对方沟通', 'success')
    return redirect(url_for('message.chat', conv_id=conv.id))


@tx_bp.route('/my')
@login_required
def my():
    """我的交易"""
    status_filter = request.args.get('status', '')

    bought = Transaction.query.filter_by(buyer_id=current_user.id)
    sold = Transaction.query.filter_by(seller_id=current_user.id)

    if status_filter:
        bought = bought.filter_by(status=status_filter)
        sold = sold.filter_by(status=status_filter)

    bought = bought.order_by(Transaction.created_at.desc()).all()
    sold = sold.order_by(Transaction.created_at.desc()).all()

    return render_template('transaction/my.html', bought=bought, sold=sold, status_filter=status_filter)


@tx_bp.route('/<int:tx_id>/confirm', methods=['POST'])
@login_required
def confirm(tx_id):
    """确认交易完成"""
    tx = Transaction.query.get_or_404(tx_id)

    if current_user.id not in (tx.buyer_id, tx.seller_id):
        flash('无权操作', 'error')
        return redirect(url_for('transaction.my'))

    if tx.status in ('pending', 'in_progress'):
        tx.complete()
        db.session.commit()
        AuditService.log(current_user.id, 'user', '确认交易完成',
                         f'交易ID={tx_id}', target_id=tx_id, ip_address=request.remote_addr)
        flash('交易已确认完成，请给对方评价', 'success')
    else:
        flash('当前状态无法确认', 'error')

    return redirect(url_for('transaction.my'))


@tx_bp.route('/<int:tx_id>/cancel', methods=['POST'])
@login_required
def cancel(tx_id):
    """取消交易"""
    tx = Transaction.query.get_or_404(tx_id)

    if current_user.id not in (tx.buyer_id, tx.seller_id):
        flash('无权操作', 'error')
        return redirect(url_for('transaction.my'))

    if tx.status in ('pending', 'in_progress'):
        tx.cancel()
        db.session.commit()
        AuditService.log(current_user.id, 'user', '取消交易',
                         f'交易ID={tx_id}', target_id=tx_id, ip_address=request.remote_addr)
        flash('交易已取消', 'info')

    return redirect(url_for('transaction.my'))
