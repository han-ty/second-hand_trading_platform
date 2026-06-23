"""认证模块测试"""
import pytest
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.whitelist import StudentWhitelist


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        # 创建测试数据
        StudentWhitelist(student_id='2023030642006').save()
        user = User(student_id='2023030642006', role='user')
        user.set_password('test1234')
        user.must_change_password = False
        db.session.add(user)
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


class TestLogin:
    """登录功能测试"""

    def test_login_page(self, client):
        """登录页面正常加载"""
        resp = client.get('/auth/login')
        assert resp.status_code == 200

    def test_login_success(self, client, app):
        """正确学号+密码登录成功"""
        resp = client.post('/auth/login', data={
            'student_id': '2023030642006',
            'password': 'test1234',
        }, follow_redirects=True)
        assert resp.status_code == 200

    def test_login_not_in_whitelist(self, client):
        """不在白名单的学号被拒绝"""
        resp = client.post('/auth/login', data={
            'student_id': '9999999999999',
            'password': 'test',
        })
        assert resp.status_code == 200
        assert '不在系统允许范围内' in resp.data.decode()

    def test_login_wrong_password(self, client, app):
        """密码错误提示"""
        resp = client.post('/auth/login', data={
            'student_id': '2023030642006',
            'password': 'wrong',
        })
        assert resp.status_code == 200
        assert '密码错误' in resp.data.decode()


class TestChangePassword:
    """密码修改功能测试"""

    def test_change_password_page_requires_login(self, client):
        """未登录时跳转登录页"""
        resp = client.get('/auth/change-password', follow_redirects=True)
        assert '登录' in resp.data.decode()
