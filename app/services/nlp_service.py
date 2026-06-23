"""
NLP 服务：jieba 分词 + fastText 分类 + 关键词规则
"""
import os
import json
from flask import current_app


class NLPService:
    """NLP 自然语言处理服务"""

    def __init__(self):
        self._model = None
        self._jieba_loaded = False
        self._model_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'models')
        os.makedirs(self._model_dir, exist_ok=True)

    def _ensure_jieba(self):
        """延迟加载 jieba"""
        if not self._jieba_loaded:
            try:
                import jieba
                jieba.initialize()
                self._jieba_loaded = True
            except ImportError:
                pass

    def _ensure_model(self):
        """延迟加载 fastText 模型"""
        if self._model is not None:
            return
        model_path = os.path.join(self._model_dir, 'category_classifier.bin')
        try:
            import fasttext
            if os.path.exists(model_path):
                self._model = fasttext.load_model(model_path)
        except ImportError:
            pass
        except Exception as e:
            current_app.logger.warning(f'fastText 模型加载失败: {e}')

    # ── 关键词规则表（jieba 增强） ──

    RULES = {
        '教材': ['教材', '课本', '书', '习题', '辅导', '考研', '四级', '六级',
                '真题', '试卷', '笔记', '教程', '教辅', '题库', '模拟', '语法',
                '词汇', '阅读', '听力', '写作', '翻译', '高数', '线代', '概率',
                '马克思', '毛概', '思修', '近代史', '大学英语', '计算机基础'],
        '电子产品': ['手机', '电脑', '平板', '耳机', '充电', '数据线', 'iPhone',
                   'iPad', 'Mac', '笔记本', '键盘', '鼠标', '显示器', 'u盘',
                   '硬盘', '内存', '显卡', '主板', '音箱', '蓝牙', '路由器',
                   '充电宝', '移动电源', '手环', '手表', '相机', '镜头'],
        '生活用品': ['台灯', '风扇', '杯子', '收纳', '衣架', '镜子', '床单',
                   '枕头', '水壶', '雨伞', '拖鞋', '拖把', '扫把', '垃圾桶',
                   '置物架', '挂钩', '毛巾', '浴巾', '洗漱', '脸盆', '水桶',
                   '电热毯', '暖水袋', '凉席', '蚊帐'],
        '服饰鞋包': ['衣服', '鞋', '包', '外套', 'T恤', '裙子', '裤子',
                   '帽子', '围巾', '书包', '背包', '卫衣', '衬衫', '毛衣',
                   '羽绒服', '牛仔裤', '运动鞋', '皮鞋', '帆布鞋', '拖鞋',
                   '皮带', '手套', '墨镜', '耳环', '项链'],
        '运动器材': ['球', '拍', '跑步', '健身', '哑铃', '瑜伽', '自行车',
                   '跳绳', '滑板', '泳镜', '泳衣', '篮球', '足球', '排球',
                   '羽毛球', '乒乓球', '网球', '轮滑', '护具', '运动服'],
    }

    # ── 公共方法 ──

    def recommend_category(self, title: str) -> dict:
        """
        根据商品标题推荐分类
        返回: {'category_name': str, 'confidence': float}
        """
        # 1. jieba 分词 + 规则匹配（快速路径）
        self._ensure_jieba()
        rule_result = self._rule_match_jieba(title)
        if rule_result['confidence'] >= 0.7:
            return rule_result

        # 2. 原始关键词匹配（回退）
        basic_result = self._rule_match_basic(title)
        if basic_result['confidence'] >= 0.8:
            return basic_result

        # 3. fastText 模型预测
        self._ensure_model()
        if self._model:
            try:
                words = ' '.join(self._tokenize(title))
                pred = self._model.predict(words, k=1)
                label = pred[0][0].replace('__label__', '')
                conf = float(pred[1][0])
                if conf > 0.4:
                    return {'category_name': label, 'confidence': round(conf, 2)}
            except Exception:
                pass

        # 4. 返回规则匹配中得分最高的
        if rule_result['category_name'] != '其他':
            return rule_result
        return {'category_name': '其他', 'confidence': 0.3}

    def tokenize_for_search(self, text: str) -> list:
        """分词用于搜索增强"""
        self._ensure_jieba()
        return self._tokenize(text)

    # ── 内部方法 ──

    def _tokenize(self, text: str) -> list:
        """jieba 分词"""
        try:
            import jieba
            return [w for w in jieba.cut(text) if len(w.strip()) > 1]
        except ImportError:
            return [text]

    def _rule_match_jieba(self, title: str) -> dict:
        """基于 jieba 分词的规则匹配"""
        tokens = set(self._tokenize(title))
        scores = {}
        for cat, keywords in self.RULES.items():
            score = 0
            matched = []
            for kw in keywords:
                if kw in title:  # 直接字符串匹配（更可靠）
                    score += 1
                    matched.append(kw)
            # jieba token 匹配（补充）
            for tok in tokens:
                for kw in keywords:
                    if tok == kw:
                        score += 0.5
            if score > 0:
                scores[cat] = score

        if not scores:
            return {'category_name': '其他', 'confidence': 0.3}

        best = max(scores, key=scores.get)
        conf = min(scores[best] / 3, 0.95)  # 归一化
        return {'category_name': best, 'confidence': round(conf, 2)}

    def _rule_match_basic(self, title: str) -> dict:
        """基础关键词匹配（无 jieba）"""
        for cat, keywords in self.RULES.items():
            for kw in keywords:
                if kw in title:
                    return {'category_name': cat, 'confidence': 0.9}
        return {'category_name': '其他', 'confidence': 0.3}

    # ── 模型训练 ──

    def train_from_feedback(self, training_data: list):
        """
        从用户反馈数据训练 fastText 模型
        training_data: [{'title': '...', 'category': '教材'}, ...]
        """
        if len(training_data) < 50:
            return False  # 数据太少不训练

        try:
            import fasttext

            train_path = os.path.join(self._model_dir, 'train_data.txt')
            with open(train_path, 'w', encoding='utf-8') as f:
                for item in training_data:
                    words = ' '.join(self._tokenize(item['title']))
                    f.write(f'__label__{item["category"]} {words}\n')

            model = fasttext.train_supervised(
                train_path,
                epoch=25,
                lr=0.5,
                wordNgrams=2,
                dim=50,
            )

            model_path = os.path.join(self._model_dir, 'category_classifier.bin')
            model.save_model(model_path)
            self._model = model

            current_app.logger.info(
                f'fastText 模型训练完成，样本数={len(training_data)}')
            return True
        except Exception as e:
            current_app.logger.error(f'fastText 训练失败: {e}')
            return False

    def collect_feedback(self):
        """
        从数据库收集用户最终选择的分类作为训练数据
        返回训练样本列表
        """
        try:
            from app.extensions import db
            from app.models.product import Product
            # 取最近 500 条有分类的已审核商品
            products = Product.query.filter(
                Product.status.in_(['approved', 'sold']),
                Product.category_id.isnot(None),
            ).order_by(Product.created_at.desc()).limit(500).all()

            data = []
            for p in products:
                if p.category:
                    data.append({
                        'title': p.title,
                        'category': p.category.name,
                    })
            return data
        except Exception:
            return []
