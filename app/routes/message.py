"""站内消息路由"""
from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_, and_
from app.extensions import db
from app.models.product import Product
from app.models.message import Conversation, Message
from app.models.transaction import Transaction

msg_bp = Blueprint('message', __name__, url_prefix='/message')


def _get_or_create_conversation(product_id, buyer_id, seller_id):
    """获取或创建会话"""
    conv = Conversation.query.filter_by(
        product_id=product_id, buyer_id=buyer_id, seller_id=seller_id
    ).first()
    if not conv:
        conv = Conversation(
            product_id=product_id, buyer_id=buyer_id, seller_id=seller_id
        )
        db.session.add(conv)
        db.session.flush()
    return conv


# ═══════════════════════════════════════════
# 消息主页（所有会话列表）
# ═══════════════════════════════════════════

@msg_bp.route('/')
@login_required
def inbox():
    """消息主页 — 所有会话（支持搜索）"""
    search = request.args.get('q', '').strip()
    try:
        convs = Conversation.query.filter(
            or_(
                and_(Conversation.buyer_id == current_user.id, Conversation.buyer_deleted == False),
                and_(Conversation.seller_id == current_user.id, Conversation.seller_deleted == False),
            )
        ).order_by(Conversation.is_pinned.desc(), Conversation.last_message_at.desc()).all()
    except Exception:
        convs = Conversation.query.filter(
            or_(
                Conversation.buyer_id == current_user.id,
                Conversation.seller_id == current_user.id,
            )
        ).order_by(Conversation.last_message_at.desc()).all()

    if search:
        filtered = []
        for c in convs:
            other = c.other_user(current_user.id)
            # 匹配用户名或最后消息
            if search.lower() in other.display_name.lower() or \
               search.lower() in (c.last_message or '').lower() or \
               search.lower() in (c.product.title or '').lower():
                filtered.append(c)
        convs = filtered

    return render_template('message/inbox.html', conversations=convs, search=search)


# ═══════════════════════════════════════════
# 聊天界面
# ═══════════════════════════════════════════

@msg_bp.route('/chat/<int:conv_id>')
@login_required
def chat(conv_id):
    """聊天界面"""
    conv = Conversation.query.get_or_404(conv_id)

    if current_user.id not in (conv.buyer_id, conv.seller_id):
        flash('无权访问', 'error')
        return redirect(url_for('message.inbox'))

    # 清除未读数
    if current_user.id == conv.buyer_id:
        conv.buyer_unread = 0
    else:
        conv.seller_unread = 0
    db.session.commit()

    messages = conv.messages.all()
    other = conv.other_user(current_user.id)

    return render_template('message/chat.html', conv=conv, messages=messages, other=other)


@msg_bp.route('/chat/<int:conv_id>/send', methods=['POST'])
@login_required
def send(conv_id):
    """发送消息（文字或图片）"""
    conv = Conversation.query.get_or_404(conv_id)

    if current_user.id not in (conv.buyer_id, conv.seller_id):
        return jsonify({'ok': False, 'error': '无权操作'}), 403

    content = request.form.get('content', '').strip()
    image_file = request.files.get('image')
    image_url = ''

    # 处理图片上传
    if image_file and image_file.filename:
        import uuid, os
        from flask import current_app
        ext = image_file.filename.rsplit('.', 1)[-1].lower() if '.' in image_file.filename else 'jpg'
        if ext in ('jpg', 'jpeg', 'png', 'gif', 'webp'):
            filename = f"msg_{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            image_file.save(filepath)
            image_url = f'/static/uploads/{filename}'

    if not content and not image_url:
        return jsonify({'ok': False, 'error': '消息不能为空'}), 400

    msg = Message(
        conversation_id=conv_id,
        sender_id=current_user.id,
        content=content or '[图片]',
        image_url=image_url,
    )
    db.session.add(msg)

    # 更新会话状态
    last = content or '[图片]'
    conv.last_message = last[:200]
    conv.last_message_at = datetime.utcnow()

    if current_user.id == conv.buyer_id:
        conv.seller_unread += 1
    else:
        conv.buyer_unread += 1

    db.session.commit()

    return jsonify({
        'ok': True,
        'message': {
            'id': msg.id,
            'content': msg.content,
            'image_url': msg.image_url,
            'sender_name': current_user.display_name,
            'is_mine': True,
            'created_at': msg.created_at.strftime('%H:%M'),
        }
    })


# ═══════════════════════════════════════════
# 从商品详情页发起聊天（创建会话并跳转）
# ═══════════════════════════════════════════

@msg_bp.route('/start/<int:product_id>')
@login_required
def start_chat(product_id):
    """从商品详情页发起聊天"""
    product = Product.query.get_or_404(product_id)

    if product.seller_id == current_user.id:
        flash('不能和自己聊天', 'error')
        return redirect(url_for('product.detail', product_id=product_id))

    # 获取或创建会话
    conv = _get_or_create_conversation(product_id, current_user.id, product.seller_id)

    # 自动发送一条开场消息
    greeting = f'你好，我对你的商品「{product.title}」感兴趣，请问还在吗？'
    msg = Message(conversation_id=conv.id, sender_id=current_user.id, content=greeting)
    db.session.add(msg)
    conv.last_message = greeting[:200]
    conv.last_message_at = datetime.utcnow()
    conv.seller_unread += 1
    db.session.commit()

    return redirect(url_for('message.chat', conv_id=conv.id))


# ═══════════════════════════════════════════
# 未读消息数（导航栏轮询）
# ═══════════════════════════════════════════

@msg_bp.route('/unread-count')
@login_required
def unread_count():
    """获取当前用户的未读消息总数"""
    convs = Conversation.query.filter(
        or_(
            Conversation.buyer_id == current_user.id,
            Conversation.seller_id == current_user.id,
        )
    ).all()
    total = 0
    for c in convs:
        total += c.buyer_unread if current_user.id == c.buyer_id else c.seller_unread
    return jsonify({'unread': total})


@msg_bp.route('/conversation/<int:conv_id>/pin', methods=['POST'])
@login_required
def pin_conversation(conv_id):
    """置顶/取消置顶会话"""
    conv = Conversation.query.get_or_404(conv_id)
    if current_user.id not in (conv.buyer_id, conv.seller_id):
        return jsonify({'ok': False}), 403
    conv.is_pinned = not conv.is_pinned
    db.session.commit()
    return jsonify({'ok': True, 'pinned': conv.is_pinned})


@msg_bp.route('/conversation/<int:conv_id>/delete', methods=['POST'])
@login_required
def delete_conversation(conv_id):
    """删除会话（仅对当前用户隐藏，不影响对方）"""
    conv = Conversation.query.get_or_404(conv_id)
    if current_user.id not in (conv.buyer_id, conv.seller_id):
        return jsonify({'ok': False}), 403
    if current_user.id == conv.buyer_id:
        conv.buyer_deleted = True
    else:
        conv.seller_deleted = True
    db.session.commit()
    return jsonify({'ok': True})
