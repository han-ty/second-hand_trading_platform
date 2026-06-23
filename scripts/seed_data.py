"""
测试数据生成脚本
用法：python scripts/seed_data.py
前置：已运行 python scripts/init_db.py 创建数据表
功能：创建测试白名单 + 测试用户账号
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.whitelist import StudentWhitelist


def seed():
    """生成测试数据"""
    app = create_app()

    with app.app_context():
        # ── 白名单 ──
        test_student_ids = ['2023030642006', '2023030642007']
        whitelist_count = 0
        for sid in test_student_ids:
            if not StudentWhitelist.query.filter_by(student_id=sid).first():
                db.session.add(StudentWhitelist(student_id=sid, imported_by=None))
                whitelist_count += 1
        db.session.commit()
        print(f'✓ 白名单已创建 (新增 {whitelist_count} 个)')

        # ── 测试用户 ──
        test_users = [
            {'student_id': '2023030642006', 'password': '0', 'role': 'admin', 'nickname': '测试管理员'},
            {'student_id': '2023030642007', 'password': '0', 'role': 'user', 'nickname': '测试用户'},
        ]
        user_count = 0
        for u in test_users:
            if not User.query.filter_by(student_id=u['student_id']).first():
                user = User(
                    student_id=u['student_id'],
                    role=u['role'],
                    nickname=u['nickname'],
                    must_change_password=True,
                )
                user.set_password(u['password'])
                db.session.add(user)
                user_count += 1
        db.session.commit()
        print(f'✓ 测试用户已创建 (新增 {user_count} 个)')

        print('\n────────────── 测试账号 ──────────────')
        print('  管理员：  2023030642006 / 0')
        print('  普通用户：2023030642007 / 0')
        print('  （首次登录需修改密码）')
        print('──────────────────────────────────────')


if __name__ == '__main__':
    seed()
