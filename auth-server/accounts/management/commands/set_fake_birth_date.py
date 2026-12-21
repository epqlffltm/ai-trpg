# auth-server/accounts/management/commands/set_fake_birth_date.py

"""
가짜 본인확인 업체가 돌려줄 생일을 적는 관리 명령(F2). 개발과 시험용이다.

    uv run python manage.py set_fake_birth_date --user <아이디> --age 17
    uv run python manage.py set_fake_birth_date --di guardian-1 --birth-date 2010-03-01
    uv run python manage.py set_fake_birth_date --user <아이디> --clear

시험용 창은 "인증하기" 하나라 사용자가 나이를 고르지 못한다. 적지 않은 사람은 성인(만 30세)이다.
미성년, 만 14세 미만, 성년 전 보호자 같은 경우를 시험할 때만 운영자가 이 명령으로 적는다.
--user 는 시험용 창이 계정마다 짓는 식별값(dev-<public_id>)을 쓴다. 보호자처럼 계정이 없는 사람은 --di 로 적는다.
이미 인증한 계정에는 소용이 없다. 다음 인증부터 쓰인다.
운영(IDENTITY_PROVIDER=fake 가 아님)에서는 적지 않는다.
"""

from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.age import korean_today
from accounts.identity_providers import FAKE_TOKEN, birthday_for_age
from accounts.models import FakeIdentityBirth, User
from config.identity import FAKE

# 시험용 창의 계정마다 식별값의 앞머리(web 의 identityProvider.ts 의 defaultFakeDi 와 같다)
MEMBER_DI_PREFIX = 'dev-'


class Command(BaseCommand):
    help = '가짜 본인확인 업체가 돌려줄 생일을 적거나 지운다. 시험용이다.'

    def add_arguments(self, parser) -> None:
        who = parser.add_mutually_exclusive_group(required=True)
        who.add_argument('--user', help='계정의 아이디. 시험용 창의 식별값(dev-<public_id>)을 쓴다')
        who.add_argument('--di', help='사람 식별값을 그대로 쓴다(보호자처럼 계정이 없는 사람)')
        what = parser.add_mutually_exclusive_group(required=True)
        what.add_argument('--age', type=int, help='오늘(한국 날짜) 이 나이(만)가 되는 생일')
        what.add_argument('--birth-date', help='생일(YYYY-MM-DD)')
        what.add_argument('--clear', action='store_true', help='적은 생일을 지운다(다시 성인)')

    def handle(self, *args, **options) -> None:
        if settings.IDENTITY_PROVIDER != FAKE:
            raise CommandError('가짜 본인확인 업체(IDENTITY_PROVIDER=fake)를 쓸 때만 적습니다.')
        di = self.di_of(options)
        if options['clear']:
            removed, _ = FakeIdentityBirth.objects.filter(di=di).delete()
            self.stdout.write(f'{di} 의 생일을 지웠습니다.' if removed else f'{di} 에 적힌 생일이 없습니다.')
            return
        birth_date = self.birth_date_of(options)
        FakeIdentityBirth.objects.update_or_create(di=di, defaults={'birth_date': birth_date})
        self.stdout.write(f'{di} 의 생일을 {birth_date.isoformat()} 로 적었습니다. 다음 인증부터 쓰입니다.')

    def di_of(self, options: dict) -> str:
        """적을 사람의 식별값. 가짜 업체가 받는 글자여야 한다."""
        if options['user'] is not None:
            user = User.objects.filter(username=options['user']).only('public_id').first()
            if user is None:
                raise CommandError('그런 아이디의 계정이 없습니다.')
            di = f'{MEMBER_DI_PREFIX}{user.public_id}'
        else:
            di = options['di']
        if FAKE_TOKEN.fullmatch(f'fake:{di}') is None:
            raise CommandError('식별값은 영문, 숫자, + / = _ - 로 1~128 자입니다.')
        return di

    def birth_date_of(self, options: dict) -> date:
        """적을 생일. 나이로 받으면 오늘 그 나이가 되는 날이다."""
        if options['age'] is not None:
            if not 0 <= options['age'] <= 120:
                raise CommandError('나이는 0~120 입니다.')
            return birthday_for_age(korean_today(), options['age'])
        try:
            birth_date = date.fromisoformat(options['birth_date'])
        except ValueError as exc:
            raise CommandError('생일은 YYYY-MM-DD 로 적습니다.') from exc
        if birth_date > korean_today():
            raise CommandError('생일이 오늘보다 뒤입니다.')
        return birth_date
