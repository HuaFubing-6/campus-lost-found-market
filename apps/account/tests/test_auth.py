"""账号身份与权限测试（FR-AU-01 / 02 / 03，AC-GEN-01/02/03）。"""
from django.test import Client, TestCase
from django.urls import reverse

from apps.account.models import User


class RegisterLoginTests(TestCase):
    """FR-AU-01 注册、登录与登录拦截。"""

    def setUp(self):
        self.client = Client()

    def _post_login(self, client, nickname, password, code=None):
        """先取验证码写入 session，再提交登录；code 可显式覆盖（错误验证码用例）。"""
        client.get("/image/code/")
        code = code if code is not None else client.session.get("image_code")
        return client.post("/login/", {"nickname": nickname, "password": password, "code": code})

    def test_register_success(self):
        """AC-AU-01 正常注册：创建用户并自动登录。"""
        resp = self.client.post("/register/", {
            "nickname": "alice", "password": "secret123", "confirm": "secret123",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(nickname="alice").exists())
        resp = self.client.get("/me/")
        self.assertEqual(resp.status_code, 200)

    def test_register_duplicate_nickname(self):
        """AC-LF 类异常：昵称重复被拦截，不重复创建。"""
        User.objects.create_user("bob", "secret123")
        resp = self.client.post("/register/", {
            "nickname": "bob", "password": "secret123", "confirm": "secret123",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(nickname="bob").count(), 1)

    def test_register_password_mismatch(self):
        """两次密码不一致不可提交。"""
        resp = self.client.post("/register/", {
            "nickname": "carol", "password": "secret123", "confirm": "other456",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(nickname="carol").exists())

    def test_login_success(self):
        User.objects.create_user("dave", "secret123")
        resp = self._post_login(self.client, "dave", "secret123")
        self.assertEqual(resp.status_code, 302)
        resp = self.client.get("/me/")
        self.assertEqual(resp.status_code, 200)

    def test_login_wrong_captcha_rejected(self):
        """验证码错误时拦截，不可登录。"""
        User.objects.create_user("grace", "secret123")
        resp = self._post_login(self.client, "grace", "secret123", code="WRONG")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context["form"].is_valid())
        self.assertIn("验证码错误", resp.context["form"].non_field_errors()[0])

    def test_login_wrong_password(self):
        User.objects.create_user("erin", "secret123")
        resp = self._post_login(self.client, "erin", "wrong000")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context["form"].is_valid())

    def test_blocked_user_login_rejected(self):
        """永久封禁账号登录被拦截（FR-AU-03，Q-10）。"""
        User.objects.create_user("fred", "secret123", penalty=User.PENALTY_PERM)
        resp = self._post_login(self.client, "fred", "secret123")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context["form"].is_valid())


class PermissionBoundaryTests(TestCase):
    """AC-GEN-01/02 游客 / 普通用户 / 管理员三态边界。"""

    def setUp(self):
        self.anon = Client()
        self.user = User.objects.create_user("normal", "secret123")
        self.admin = User.objects.create_user("admin01", "secret123", role=User.ROLE_ADMIN)
        self.user_client = Client()
        self.user_client.force_login(self.user)
        self.admin_client = Client()
        self.admin_client.force_login(self.admin)

    def test_anonymous_redirected_to_login(self):
        """AC-GEN-01 未登录访问受限页重定向登录。"""
        resp = self.anon.get("/me/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_normal_user_forbidden_admin(self):
        """AC-GEN-02 普通用户不可执行管理操作（403）。"""
        self.assertEqual(self.user_client.get("/admin/items/").status_code, 403)
        self.assertEqual(self.user_client.get("/admin/reports/").status_code, 403)

    def test_admin_can_access_backstage(self):
        self.assertEqual(self.admin_client.get("/admin/items/").status_code, 200)
        self.assertEqual(self.admin_client.get("/admin/reports/").status_code, 200)
        self.assertEqual(self.admin_client.get("/dashboard/").status_code, 200)

    def test_penalty_and_unblock_leave_trace(self):
        """FR-AU-03 处罚/解封写留痕（AC-GEN-03）。"""
        from common.models import AuditLog
        from apps.account.services import apply_penalty, unblock

        apply_penalty(self.user, self.admin, User.PENALTY_WARN, "发布不实信息")
        self.user.refresh_from_db()
        self.assertEqual(self.user.penalty, User.PENALTY_WARN)
        unblock(self.user, self.admin)
        self.user.refresh_from_db()
        self.assertEqual(self.user.penalty, User.PENALTY_NONE)
        self.assertGreaterEqual(AuditLog.objects.count(), 2)
