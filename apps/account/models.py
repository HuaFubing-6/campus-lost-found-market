"""账号与封禁模型（FR-AU-01 / 02 / 03）。

测试阶段不强制实名/学号，账号以昵称标识（Q-02）。
"""
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, nickname, password=None, **extra):
        if not nickname:
            raise ValueError("昵称不能为空")
        user = self.model(nickname=nickname, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, nickname, password=None, **extra):
        extra.setdefault("role", 2)
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(nickname, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_USER = 1
    ROLE_ADMIN = 2
    ROLE_CHOICES = ((ROLE_USER, "普通用户"), (ROLE_ADMIN, "管理员"))

    PENALTY_NONE = 0
    PENALTY_WARN = 1
    PENALTY_TEMP = 2
    PENALTY_PERM = 3
    PENALTY_CHOICES = (
        (PENALTY_NONE, "无处罚"),
        (PENALTY_WARN, "警告"),
        (PENALTY_TEMP, "临时封禁"),
        (PENALTY_PERM, "永久封禁"),
    )

    nickname = models.CharField("昵称", max_length=20, unique=True)
    role = models.SmallIntegerField("角色", choices=ROLE_CHOICES, default=ROLE_USER)
    penalty = models.SmallIntegerField("封禁级别", choices=PENALTY_CHOICES, default=PENALTY_NONE)
    penalty_reason = models.CharField("处罚原因", max_length=200, blank=True, default="")
    expire_at = models.DateTimeField("临时封禁解封时间", null=True, blank=True)
    is_active = models.BooleanField("可用", default=True)
    is_staff = models.BooleanField("后台 staff", default=False)
    contact = models.CharField("联系方式", max_length=50, blank=True, default="")
    create_time = models.DateTimeField("注册时间", auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "nickname"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "用户"
        verbose_name_plural = "用户"
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["penalty"]),
        ]

    def __str__(self):
        return self.nickname

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_blocked(self):
        """临时封禁是否在解封期内；永久封禁始终受限。"""
        if self.penalty == self.PENALTY_PERM:
            return True
        if self.penalty == self.PENALTY_TEMP:
            from django.utils import timezone
            return self.expire_at is None or self.expire_at > timezone.now()
        return False
