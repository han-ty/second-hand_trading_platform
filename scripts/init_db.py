"""
数据库初始化脚本
用法：python scripts/init_db.py
功能：根据 models 定义自动创建所有数据表 + 导入基础数据（分类）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models import Category


def init_database():
    """初始化数据库：创建所有表 + 基础数据"""
    app = create_app()

    with app.app_context():
        # 诊断：打印实际连接信息（密码脱敏）
        uri = app.config['SQLALCHEMY_DATABASE_URI']
        safe_uri = uri.replace(app.config.get('DB_PASSWORD', ''), '***') if app.config.get('DB_PASSWORD') else uri
        print(f'连接数据库: {safe_uri}')

        print('正在创建数据表...')
        db.create_all()
        print('✓ 数据表创建完成')

        # 导入基础分类数据
        categories = [
            ('教材', '📚', 1),
            ('电子产品', '📱', 2),
            ('生活用品', '🏠', 3),
            ('服饰鞋包', '👗', 4),
            ('运动器材', '⚽', 5),
            ('其他', '📦', 99),
        ]

        added = 0
        for name, icon, order in categories:
            if not Category.query.filter_by(name=name).first():
                db.session.add(Category(name=name, icon=icon, sort_order=order))
                added += 1

        if added > 0:
            db.session.commit()
            print(f'✓ 分类数据已导入 ({added} 个)')
        else:
            print('  分类数据已存在，跳过')

        # 列出所有已创建的表
        print('\n当前数据库表：')
        for table_name in db.metadata.tables:
            print(f'  - {table_name}')

        print('\n✅ 数据库初始化完成')
        print('接下来运行 python scripts/seed_data.py 创建测试账号')


if __name__ == '__main__':
    init_database()
