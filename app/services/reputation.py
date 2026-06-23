"""
卖家信誉服务
将好评率计算结果缓存到 Redis，避免每次展示卖家信息都 COUNT 查询
"""
import logging
from app.extensions import redis_client

logger = logging.getLogger(__name__)

REPUTATION_KEY_PREFIX = 'reputation:'
REPUTATION_TTL = 3600  # 缓存 1 小时


def _make_key(user_id):
    return f'{REPUTATION_KEY_PREFIX}{user_id}'


def get_reputation(user_id):
    """
    获取用户信誉数据（优先从 Redis 读取）
    返回: {'good': int, 'neutral': int, 'bad': int, 'total': int, 'good_rate': float}
    """
    if not redis_client:
        return _compute_reputation(user_id)

    key = _make_key(user_id)
    try:
        cached = redis_client.hgetall(key)
        if cached:
            return {
                'good': int(cached.get(b'good', 0)),
                'neutral': int(cached.get(b'neutral', 0)),
                'bad': int(cached.get(b'bad', 0)),
                'total': int(cached.get(b'total', 0)),
                'good_rate': float(cached.get(b'good_rate', 0)),
            }
    except Exception as e:
        logger.warning(f'Redis 读取信誉缓存失败 (user={user_id}): {e}')

    # 缓存未命中，从数据库计算并回写
    data = _compute_reputation(user_id)
    _set_cache(user_id, data)
    return data


def _compute_reputation(user_id):
    """从数据库计算好评率"""
    from app.models.review import Review
    from app.extensions import db

    try:
        counts = db.session.query(
            Review.rating,
            db.func.count(Review.id),
        ).filter(
            Review.reviewee_id == user_id,
        ).group_by(Review.rating).all()

        result = {'good': 0, 'neutral': 0, 'bad': 0}
        for rating, count in counts:
            result[rating] = count

        total = result['good'] + result['neutral'] + result['bad']
        good_rate = round(result['good'] / total, 2) if total > 0 else 0.0

        return {
            'good': result['good'],
            'neutral': result['neutral'],
            'bad': result['bad'],
            'total': total,
            'good_rate': good_rate,
        }
    except Exception as e:
        logger.error(f'计算好评率失败 (user={user_id}): {e}')
        return {'good': 0, 'neutral': 0, 'bad': 0, 'total': 0, 'good_rate': 0.0}


def _set_cache(user_id, data):
    """写入 Redis 缓存"""
    if not redis_client:
        return
    key = _make_key(user_id)
    try:
        redis_client.hset(key, mapping={
            'good': data['good'],
            'neutral': data['neutral'],
            'bad': data['bad'],
            'total': data['total'],
            'good_rate': data['good_rate'],
        })
        redis_client.expire(key, REPUTATION_TTL)
    except Exception as e:
        logger.warning(f'Redis 写入信誉缓存失败 (user={user_id}): {e}')


def invalidate_reputation(user_id):
    """评价变更后使缓存失效，下次查询时自动重建"""
    if not redis_client:
        return
    key = _make_key(user_id)
    try:
        redis_client.delete(key)
    except Exception as e:
        logger.warning(f'Redis 删除信誉缓存失败 (user={user_id}): {e}')