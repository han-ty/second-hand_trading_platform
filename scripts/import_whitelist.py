"""
批量导入学号白名单脚本
用法：python scripts/import_whitelist.py <csv文件路径>
CSV 格式：每行一个学号，第一列为学号
"""
import sys
import csv
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.whitelist import StudentWhitelist


def import_from_csv(filepath, imported_by=None):
    """从 CSV 文件导入学号白名单"""
    app = create_app()

    with app.app_context():
        count = 0
        skipped = 0

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if not row:
                    continue
                student_id = row[0].strip()
                if not student_id:
                    continue

                # 跳过已存在的学号
                if StudentWhitelist.query.filter_by(student_id=student_id).first():
                    skipped += 1
                    continue

                entry = StudentWhitelist(
                    student_id=student_id,
                    imported_by=imported_by,
                )
                db.session.add(entry)
                count += 1

        db.session.commit()
        print(f'导入完成：新增 {count} 条，跳过 {skipped} 条（已存在）')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法：python scripts/import_whitelist.py <csv文件路径>')
        sys.exit(1)

    import_from_csv(sys.argv[1])
