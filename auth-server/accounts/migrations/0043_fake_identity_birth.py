# auth-server/accounts/migrations/0043_fake_identity_birth.py

"""
가짜 본인확인 업체가 돌려줄 생일의 표(F2). 시험용 창이 생일을 고르지 못하게 하고, 다른 나이는 관리 명령으로만 적는다.
새 표만 더한다. 있던 행은 그대로다.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0042_step_up"),
    ]

    operations = [
        migrations.CreateModel(
            name="FakeIdentityBirth",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "di",
                    models.CharField(
                        max_length=128, unique=True, verbose_name="사람 식별값"
                    ),
                ),
                ("birth_date", models.DateField(verbose_name="생일")),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="바꾼 시각"),
                ),
            ],
            options={
                "verbose_name": "시험용 본인확인의 생일",
                "verbose_name_plural": "시험용 본인확인의 생일",
            },
        ),
    ]
