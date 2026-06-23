"""
NLP 分类模型训练脚本
用法：python scripts/train_nlp_model.py
功能：从数据库中已审核商品的标题和分类数据训练 fastText 模型
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.services.nlp_service import NLPService


def train():
    app = create_app()
    with app.app_context():
        nlp = NLPService()
        print('正在收集训练数据...')
        data = nlp.collect_feedback()
        print(f'收集到 {len(data)} 条样本')

        if len(data) < 50:
            print(f'❌ 数据不足（需要 ≥ 50 条），请先积累更多已审核商品')
            return

        # 显示各类别分布
        from collections import Counter
        dist = Counter(d['category'] for d in data)
        print('\n类别分布：')
        for cat, count in dist.most_common():
            print(f'  {cat}: {count} 条')

        print('\n正在训练 fastText 模型...')
        success = nlp.train_from_feedback(data)

        if success:
            model_path = os.path.join(nlp._model_dir, 'category_classifier.bin')
            print(f'✅ 模型训练成功 → {model_path}')
            print(f'   样本数：{len(data)}')
        else:
            print('❌ 训练失败，请检查 fasttext 是否已安装：pip install fasttext')

        # 测试几个样本
        test_titles = [
            '高等数学第七版教材',
            'iPhone 14 128G 几乎全新',
            '九成新自行车',
            '考研英语真题',
            '机械键盘青轴',
        ]
        print('\n模型测试：')
        for title in test_titles:
            result = nlp.recommend_category(title)
            print(f'  "{title}" → {result["category_name"]} (置信度: {result["confidence"]})')


if __name__ == '__main__':
    train()
