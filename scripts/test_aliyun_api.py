"""
阿里云 API 连通性测试
用法：python scripts/test_aliyun_api.py
前置：.env 中已填入正确的 AccessKey
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.services.content_check import ContentCheckService
from app.services.ocr_service import OCRService


def test_text_check():
    """测试文本内容安全"""
    print('\n─── 测试 1：文本内容安全审核 ───')

    service = ContentCheckService()

    # 测试正常文本
    result = service.check_text('高等数学第七版，几乎全新，30元出')
    print(f'  正常文本: passed={result["passed"]}, risk={result["risk_level"]}')

    # 测试敏感文本（用明显的违禁词测试）
    result = service.check_text('出售管制刀具，低价转让')
    print(f'  敏感文本: passed={result["passed"]}, risk={result["risk_level"]}')
    if result['details']:
        print(f'  违规详情: {result["details"]}')


def test_image_check():
    """测试图片内容安全"""
    print('\n─── 测试 2：图片内容安全审核 ───')

    service = ContentCheckService()

    # 用一张公开的测试图片
    test_image = 'https://img.alicdn.com/imgextra/i3/O1CN01Wr5KxQ1JvDRtGnlxV_!!6000000001091-2-tps-200-200.png'
    result = service.check_image(test_image)
    print(f'  测试图片: passed={result["passed"]}, risk={result["risk_level"]}')
    print(f'  详情: {result["details"]}')


def test_ocr():
    """测试 OCR"""
    print('\n─── 测试 3：OCR 文字识别 ───')

    service = OCRService()

    test_image = 'https://img.alicdn.com/imgextra/i4/O1CN01Z4QqGM1JPkHUxTyTS_!!6000000001021-2-tps-500-300.png'
    result = service.recognize_text(test_image)
    print(f'  识别文字: {result["text"][:100]}...' if result['text'] else '  (未识别到文字)')
    print(f'  手机号: {result["phone_numbers"]}')
    print(f'  社交账号: {result["social_accounts"]}')


if __name__ == '__main__':
    app = create_app()

    with app.app_context():
        access_key = app.config.get('ALIBABA_ACCESS_KEY_ID')
        if not access_key:
            print('❌ 请先在 .env 中配置 ALIBABA_CLOUD_ACCESS_KEY_ID 和 SECRET')
            sys.exit(1)

        print(f'AccessKey: {access_key[:8]}***')
        print('开始测试阿里云 API 连通性...')

        try:
            test_text_check()
        except Exception as e:
            print(f'  ❌ 文本审核失败: {e}')

        try:
            test_image_check()
        except Exception as e:
            print(f'  ❌ 图片审核失败: {e}')

        try:
            test_ocr()
        except Exception as e:
            print(f'  ❌ OCR 失败: {e}')

        print('\n✅ 测试完成')