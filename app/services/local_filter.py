"""
本地违禁词过滤 — API 不可用时的降级方案
基于 AC 自动机多模式匹配（jieba + 本地词表）
"""
import os
import json


class LocalWordFilter:
    """本地敏感词过滤器"""

    # 默认敏感词（校园场景）
    DEFAULT_WORDS = {
        'block': [  # 直接拦截
            '管制刀具', '枪支', '弹药', '毒品', '大麻', '冰毒',
            '赌博', '赌场', '高利贷', '裸贷', '校园贷',
            '办证', '假证', '代考', '替考', '作弊器',
            '迷药', '催情', '春药',
        ],
        'review': [  # 标记高风险
            '加微信', '加VX', '加vx', '扫码', '二维码',
            '校外交易', '淘宝链接', '闲鱼', '转转',
            '兼职', '刷单', '代理', '招代理', '微商',
            '烟', '酒', '电子烟',
        ],
    }

    def __init__(self):
        self._words_loaded = False
        self._block_words = set()
        self._review_words = set()

    def _load_words(self):
        """加载词表（默认词 + 数据库自定义词）"""
        if self._words_loaded:
            return

        self._block_words = set(self.DEFAULT_WORDS['block'])
        self._review_words = set(self.DEFAULT_WORDS['review'])

        # 尝试从数据库加载自定义词
        try:
            from app.extensions import db
            result = db.session.execute(
                db.text("SELECT word, level FROM forbidden_words_custom WHERE is_active = 1")
            ).fetchall()
            for word, level in result:
                if level == 'block':
                    self._block_words.add(word)
                else:
                    self._review_words.add(word)
        except Exception:
            pass

        self._words_loaded = True

    def check(self, text: str) -> dict:
        """
        检查文本是否包含敏感词
        返回: {'passed': bool, 'risk_level': str, 'matched_words': list}
        """
        self._load_words()

        matched_block = []
        matched_review = []

        text_lower = text.lower()

        for word in self._block_words:
            if word in text or word.lower() in text_lower:
                matched_block.append(word)

        for word in self._review_words:
            if word in text or word.lower() in text_lower:
                matched_review.append(word)

        if matched_block:
            return {
                'passed': False,
                'risk_level': 'block',
                'matched_words': matched_block,
            }

        if matched_review:
            return {
                'passed': True,
                'risk_level': 'review',
                'matched_words': matched_review,
            }

        return {
            'passed': True,
            'risk_level': 'pass',
            'matched_words': [],
        }

    def add_word(self, word: str, level: str = 'review'):
        """添加自定义敏感词"""
        try:
            from app.extensions import db
            db.session.execute(
                db.text(
                    "INSERT INTO forbidden_words_custom (word, level, is_active) "
                    "VALUES (:word, :level, 1) "
                    "ON DUPLICATE KEY UPDATE level = :level2, is_active = 1"
                ),
                {'word': word, 'level': level, 'level2': level}
            )
            db.session.commit()
        except Exception:
            pass

    def remove_word(self, word: str):
        """禁用自定义敏感词"""
        try:
            from app.extensions import db
            db.session.execute(
                db.text(
                    "UPDATE forbidden_words_custom SET is_active = 0 WHERE word = :word"
                ),
                {'word': word}
            )
            db.session.commit()
        except Exception:
            pass
