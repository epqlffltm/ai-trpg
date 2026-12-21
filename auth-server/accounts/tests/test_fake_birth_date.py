# auth-server/accounts/tests/test_fake_birth_date.py

"""
가짜 본인확인 업체의 생일을 적는 관리 명령(set_fake_birth_date, F2)을 검증한다.

보는 것.
  - --user 는 시험용 창의 식별값(dev-<public_id>)에, --di 는 그대로 적는다
  - --age 는 오늘 그 나이가 되는 날, --birth-date 는 그날. 다시 적으면 바꾼다. --clear 는 지운다
  - 적은 생일로 인증하면 그 나이가 된다(미성년 시험)
  - 없는 계정, 틀린 식별값·날짜·나이, 가짜 업체가 아닐 때는 막는다
"""

from datetime import date
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.age import korean_today
from accounts.identity import verify_identity
from accounts.identity_providers import birthday_for_age
from accounts.models import FakeIdentityBirth, User


def run(*args: str) -> str:
    out = StringIO()
    call_command('set_fake_birth_date', *args, stdout=out)
    return out.getvalue()


class SetFakeBirthDateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='minor',
            email='minor@example.com',
            nickname='미성년',
            password='pw-ok-1234567890',
            email_verified_at=timezone.now(),
        )
        self.di = f'dev-{self.user.public_id}'

    def test_an_age_for_a_user_is_written_under_the_window_di(self):
        run('--user', 'minor', '--age', '17')

        self.assertEqual(FakeIdentityBirth.objects.get(di=self.di).birth_date, birthday_for_age(korean_today(), 17))

    def test_a_birth_date_for_a_di_is_written_and_rewritten(self):
        run('--di', 'guardian-1', '--birth-date', '2010-03-01')
        run('--di', 'guardian-1', '--birth-date', '2009-03-01')

        self.assertEqual(
            list(FakeIdentityBirth.objects.values_list('di', 'birth_date')), [('guardian-1', date(2009, 3, 1))]
        )

    def test_clearing_makes_the_person_an_adult_again(self):
        run('--di', 'guardian-1', '--age', '15')

        self.assertIn('지웠습니다', run('--di', 'guardian-1', '--clear'))
        self.assertIn('없습니다', run('--di', 'guardian-1', '--clear'))
        self.assertFalse(FakeIdentityBirth.objects.exists())

    def test_the_written_age_is_what_verifying_gives(self):
        run('--user', 'minor', '--age', '17')

        verification = verify_identity(user=self.user, token=f'fake:{self.di}')

        self.assertIsNotNone(verification.legal_adult_from)

    def test_bad_input_is_refused(self):
        refused = [
            ('--user', 'nobody', '--age', '17'),
            ('--di', 'a b', '--age', '17'),
            ('--di', 'x', '--birth-date', '2001-02-30'),
            ('--di', 'x', '--birth-date', '2999-01-01'),
            ('--di', 'x', '--age', '-1'),
        ]
        for args in refused:
            with self.subTest(args), self.assertRaises(CommandError):
                run(*args)
        self.assertFalse(FakeIdentityBirth.objects.exists())

    @override_settings(IDENTITY_PROVIDER='disabled')
    def test_nothing_is_written_without_the_fake_provider(self):
        with self.assertRaises(CommandError):
            run('--di', 'x', '--age', '17')
