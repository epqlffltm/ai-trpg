# auth-server/accounts/models.py

"""
인증 서버의 User 모델.

Django 기본 User 를 그대로 쓰지 않고 AbstractUser 를 상속해 필요한 부분만 바꾼다.
비밀번호 해싱, 권한, 관리자 화면 연동은 Django 가 제공하는 것을 그대로 쓴다.
"""

import uuid

from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from accounts.db_fields import CidrField
from accounts.validators import (
    NICKNAME_MAX_LENGTH,
    USERNAME_MAX_LENGTH,
    validate_nickname_format,
    validate_username_format,
    validate_username_not_reserved,
)


class Orientation(models.TextChoices):
    """목록을 거르는 성향(#987). 목록 서버가 작품의 태그 "남성향", "여성향"으로 거른다."""

    ALL = 'all', '전체'
    MALE = 'male', '남성향'
    FEMALE = 'female', '여성향'


class UserManager(DjangoUserManager):
    """User 를 만드는 방법을 모아 둔 매니저."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        """
        관리자 계정은 만들 때부터 이메일이 인증된 것으로 둔다.

        createsuperuser 는 서버에 직접 접근할 수 있는 사람만 실행한다.
        인증 메일을 거치게 하면 메일 설정이 없는 환경에서 첫 관리자를 만들 수 없다.
        """
        extra_fields.setdefault('email_verified_at', timezone.now())
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    # 로그인 ID. 이메일과 분리한다.
    # AbstractUser 의 username 은 @ 와 . 을 허용하므로 같은 이름으로 다시 정의해 규칙을 바꾼다
    username = models.CharField(
        '아이디',
        max_length=USERNAME_MAX_LENGTH,
        unique=True,
        validators=[validate_username_format, validate_username_not_reserved],
        error_messages={'unique': '이미 사용 중인 아이디입니다.'},
    )

    # 인증 코드를 받는 주소. 로그인 식별자로는 쓰지 않는다.
    # 중복 검사는 아래 Meta.constraints 에서 대소문자를 무시하고 한다
    email = models.EmailField('이메일')

    # 다른 사용자에게 보이는 이름
    # 다른 사용자에게 보이는 이름
    nickname = models.CharField(
        '닉네임',
        max_length=NICKNAME_MAX_LENGTH,
        unique=True,
        validators=[validate_nickname_format],
        error_messages={'unique': '이미 사용 중인 닉네임입니다.'},
    )
    # 외부에 내보내는 식별자. JWT 의 sub 와 API 응답에 쓴다.
    # 정수 PK 를 노출하면 가입자 수와 가입 순서를 추측할 수 있다.
    # 정수 PK 는 내부 조인용으로 그대로 둔다
    public_id = models.UUIDField(
        '공개 ID',
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    # 이메일 주소의 주인임을 확인한 시각. 비어 있으면 아직 인증하지 않은 계정이다.
    # 참/거짓 대신 시각을 저장한다. 언제 인증했는지도 함께 남는다
    email_verified_at = models.DateTimeField('이메일 인증 시각', null=True, blank=True)

    # 세션 버전. 토큰에 이 값을 넣어 발급하고, 검증할 때 현재 값과 비교한다.
    # 값을 올리면 그 전에 발급된 토큰이 전부 무효가 된다.
    # 비밀번호를 바꿨을 때나 토큰 탈취가 의심될 때 올린다
    token_version = models.PositiveIntegerField('세션 버전', default=0)

    # 세션 버전을 마지막으로 올린 시각. 비어 있으면 한 번도 끊은 적이 없다.
    # 다른 서버는 세션 버전을 모른다. 이 시각이 access 토큰의 수명 안이면
    # 끊긴 세션 목록에 싣는다(session_revocations.py)
    sessions_revoked_at = models.DateTimeField('세션을 끊은 시각', null=True, blank=True, db_index=True)

    # 민감한 작업(청약철회, 카드)의 본인 확인을 껐는지(accounts/step_up.py). 기본은 켜짐이다.
    # 끄면 결제 서버가 카드 작업은 확인 없이 하고, 청약철회는 화면에서 받지 않는다
    step_up_disabled = models.BooleanField('민감한 작업의 본인 확인 끔', default=False)

    # 탈퇴를 요청한 시각(#603, docs/architecture/withdrawal.md). 비어 있으면 요청하지 않았거나 취소했다.
    # 이 시각에서 유예(withdrawal.GRACE)가 지나면 정리 작업이 계정을 비운다. 그동안의 토큰은 인증 서버에만 통한다
    withdrawal_requested_at = models.DateTimeField('탈퇴를 요청한 시각', null=True, blank=True, db_index=True)
    # 탈퇴를 마친 시각. 계정을 비운 때다. 마친 계정은 되돌리지 않는다
    withdrawn_at = models.DateTimeField('탈퇴를 마친 시각', null=True, blank=True)
    # 마치기 하루 전의 알림 메일을 보낸 시각(#624). 요청마다 한 통만 보내려고 적는다.
    # 요청할 때 비운다. 취소하고 다시 요청하면 새 요청에 한 통을 더 보낸다
    withdrawal_reminded_at = models.DateTimeField('탈퇴 하루 전 알림을 보낸 시각', null=True, blank=True)

    # 목록을 거르는 내 설정(#986, #987, content_settings.py).
    # 여러 서비스의 화면이 /me 에서 읽어 공개 목록을 부를 때 싣는다.
    # 목록을 내는 서버는 이 값을 모른다(실행 중에 인증 서버를 부르지 않는다). 성인용을 볼 수 있는지는 본인인증이 정하고,
    # 이 값은 볼 수 있는 사람이 목록에서 성인용을 숨길지다. 처음에는 보인다
    show_adult_content = models.BooleanField('성인 작품 표시', default=True)
    # 성향(남성향, 여성향). 고르면 그 태그가 붙은 작품만 목록에 나온다. 처음에는 거르지 않는다
    orientation = models.CharField('성향', max_length=10, choices=Orientation.choices, default=Orientation.ALL)

    # 제작자의 소개(#992, creator_profiles.py). 제작자 페이지에서 누구나 본다. 표시 이름은 닉네임이다
    bio = models.CharField('소개', max_length=200, blank=True, default='')

    # 본인이 닉네임을 마지막으로 바꾼 시각(nicknames.py). 비어 있으면 가입한 뒤로 바꾼 적이 없다.
    # 이 시각에서 NICKNAME_CHANGE_INTERVAL 이 지나야 다시 바꾼다. 관리자 화면에서 고친 것은 적지 않는다
    nickname_changed_at = models.DateTimeField('닉네임을 바꾼 시각', null=True, blank=True)

    # AbstractUser 가 가진 실명 필드를 없앤다. 수집하지 않는 정보의 컬럼은 두지 않는다
    first_name = None
    last_name = None

    # createsuperuser 가 아이디와 비밀번호 외에 추가로 묻는 필드
    REQUIRED_FIELDS = ['email', 'nickname']

    objects = UserManager()

    class Meta:
        verbose_name = '회원'
        verbose_name_plural = '회원'
        constraints = [
            # A@x.com 과 a@x.com 을 같은 주소로 본다.
            # 코드가 아니라 DB 가 막으므로 어느 경로로 저장해도 중복이 생기지 않는다
            models.UniqueConstraint(
                Lower('email'),
                name='accounts_user_email_ci_unique',
                violation_error_message='이미 사용 중인 이메일입니다.',
            ),
        ]

    def __str__(self) -> str:
        return self.username

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None

    @classmethod
    def normalize_username(cls, username):
        """아이디를 소문자로 통일한다. create_user 와 createsuperuser 가 저장 전에 호출한다."""
        return super().normalize_username(username).lower()

    def get_full_name(self) -> str:
        """실명 필드가 없으므로 닉네임을 돌려준다. 관리자 화면이 이 메서드를 호출한다."""
        return self.nickname

    def get_short_name(self) -> str:
        return self.nickname


class EmailCodePurpose(models.TextChoices):
    """
    인증 코드의 용도.

    코드는 발급받은 용도로만 쓸 수 있다. 용도를 구분하지 않으면
    가입 인증용으로 받은 코드로 비밀번호를 바꿀 수 있게 된다.
    """

    # 옛 가입 흐름(미인증 계정에 코드를 붙이던 것)의 값이다. 새로 발급하지 않는다.
    # 가입 코드는 계정이 생기기 전이라 이메일에 붙는다(SignupCode). 값은 지난 행 때문에 남긴다
    SIGNUP = 'signup', '가입 인증'
    LOGIN = 'login', '로그인 인증'
    PASSWORD_RESET = 'password_reset', '비밀번호 재설정'
    # 민감한 작업(청약철회, 카드) 앞의 본인 확인(accounts/step_up.py)
    STEP_UP = 'step_up', '본인 확인'


class CodeRecord(models.Model):
    """
    메일로 보낸 코드 하나와 그 발급 이력. 표가 아니라 두 표(EmailCode, SignupCode)가 함께 쓰는 칸이다.

    자리마다 행이 하나뿐이다. 새 코드를 발급하면 행을 새로 만들지 않고 덮어쓴다.
    그래서 테이블이 계속 불어나지 않고, 만료된 코드를 따로 지울 필요가 없다.
    발급과 검증의 규칙은 email_codes.py 한 곳에 있다.
    """

    # 코드의 원문은 저장하지 않는다. 비교만 하면 되는 값이라 해시로 충분하다.
    # 빈 문자열이면 쓸 수 있는 코드가 없다는 뜻이다(이미 썼거나 폐기됐다)
    code_hash = models.CharField('코드 해시', max_length=64, blank=True)
    expires_at = models.DateTimeField('만료 시각')
    failed_attempts = models.PositiveSmallIntegerField('틀린 횟수', default=0)

    # 발급 횟수 제한에 쓴다
    last_issued_at = models.DateTimeField('마지막 발급 시각')
    window_started_at = models.DateTimeField('발급 횟수를 세기 시작한 시각')
    issued_in_window = models.PositiveSmallIntegerField('구간 안의 발급 횟수', default=0)

    class Meta:
        abstract = True


class EmailCode(CodeRecord):
    """회원에게 용도마다 보낸 인증 코드(로그인, 비밀번호 재설정)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='email_codes',
        verbose_name='회원',
    )
    purpose = models.CharField('용도', max_length=20, choices=EmailCodePurpose.choices)

    class Meta:
        verbose_name = '인증 코드'
        verbose_name_plural = '인증 코드'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'purpose'],
                name='accounts_emailcode_user_purpose_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.get_purpose_display()}'


class SignupCode(CodeRecord):
    """
    가입하려는 이메일로 보낸 코드(#271).

    가입은 이메일의 주인임을 먼저 확인하고, 그 뒤에 계정을 만든다. 그래서 코드가 계정이 아니라 이메일에 붙는다.
    이미 가입된 주소로 보내는 안내 메일도 같은 행으로 센다. 두 경우가 같은 발급 제한을 써야
    응답이나 메일의 수로 가입 여부가 드러나지 않는다.

    가입을 마쳐도 행을 지우지 않는다. 발급 이력이 남아야 제한을 지킨다. 오래된 행은 정리 명령이 지운다.
    """

    # 소문자로 적는다(services.py). 같은 주소의 대소문자 차이로 행이 둘 생기지 않는다
    email = models.EmailField('이메일', unique=True)

    class Meta:
        verbose_name = '가입 코드'
        verbose_name_plural = '가입 코드'

    def __str__(self) -> str:
        return self.email


class SecurityEventKind(models.TextChoices):
    LOGIN_IP_LIMITED = 'login_ip_limited', '로그인: IP 시도 제한'
    LOGIN_FAILURES_LIMITED = 'login_failures_limited', '로그인: 비밀번호 틀림 제한'
    RESERVED_USERNAME_LOGIN = 'reserved_username_login', '로그인: 예약어 아이디로 시도해 IP 차단'
    SIGNUP_IP_LIMITED = 'signup_ip_limited', '가입: IP 시도 제한'
    # 옛 signup/resend 의 것이다. 다시 보내기가 signup 으로 합쳐져(#271) 새로 생기지 않는다. 지난 기록 때문에 남긴다
    SIGNUP_RESEND_IP_LIMITED = 'signup_resend_ip_limited', '가입 코드 재전송: IP 시도 제한'
    PASSWORD_RESET_IP_LIMITED = 'password_reset_ip_limited', '비밀번호 재설정: IP 시도 제한'
    PASSWORD_CHANGE_FAILURES_LIMITED = 'password_change_failures_limited', '비밀번호 변경: 현재 비밀번호 틀림 제한'
    # 공격은 아니지만 운영자가 알아야 하는 사건이라 같은 곳에 남긴다
    MAIL_DISCARDED = 'mail_discarded', '메일: 보내지 못하고 버림'
    # 운영자가 한 일이다. 사유(note)를 함께 남긴다
    ACCOUNT_SUSPENDED = 'account_suspended', '계정: 정지'
    ACCOUNT_RESTORED = 'account_restored', '계정: 정지를 풂'
    # 본인인증(#336). 만 14세 미만이라 계정을 막고 개인정보를 지웠다
    IDENTITY_UNDER_AGE = 'identity_under_age', '본인인증: 만 14세 미만이라 계정을 막음'
    # 다른 계정이 이미 인증한 사람이다. 부모의 휴대폰이나 계정을 여럿 만드는 것을 운영자가 알아본다
    IDENTITY_IN_USE = 'identity_in_use', '본인인증: 다른 계정에서 인증한 사람'
    # 탈퇴(#603). 요청은 계정을 빼앗긴 신호일 수 있어 운영자가 본다. 마친 것은 계정을 비웠다는 기록이다
    WITHDRAWAL_REQUESTED = 'withdrawal_requested', '탈퇴: 요청'
    ACCOUNT_WITHDRAWN = 'account_withdrawn', '탈퇴: 계정을 비움'
    # 정지된 채 탈퇴한 사람이 돌아왔다(#634). 본인인증을 막았거나(계정이 있다),
    # 가입 1단계에서 코드를 주지 않았다(계정이 없다).
    # 사유(note)에 막은 곳과 정지의 사유의 종류를 적는다
    RETURN_BLOCKED = 'return_blocked', '재가입: 정지된 채 탈퇴한 사람을 막음'
    # 문의(support 앱). 로그인 없이 보내므로 같은 곳에서 쏟아붓는 것을 막는다
    INQUIRY_IP_LIMITED = 'inquiry_ip_limited', '문의: IP 시도 제한'


class SecurityEvent(models.Model):
    """
    운영자가 알아야 할 보안 사건의 기록. "누가 시도 제한에 걸렸는가" 가 남는다.

    시도 횟수는 Redis 에 있고 시간이 지나면 사라진다. 그것만으로는 공격이 있었는지 나중에 알 수 없다.
    남겨야 하는 사실은 여기(PostgreSQL)에 적는다.

    내용은 추가만 한다. 바뀌는 것은 "운영자에게 알렸는가"(reported_at) 뿐이다.
    보관 기간이 지난 기록은 지운다(security_digest.py).
    """

    kind = models.CharField('종류', max_length=40, choices=SecurityEventKind.choices)
    # 시도 횟수를 센 단위다. IPv4 는 주소, IPv6 는 앞 64비트의 묶음(예: 2001:db8:1:2::/64).
    # 로그인한 뒤의 API(비밀번호 변경)에서도 남긴다
    # 요청과 무관한 사건(메일 버림)에서는 비어 있다
    ip = models.CharField('IP', max_length=64, blank=True)
    # 대상이 된 계정. 없는 아이디로 시도했거나 계정과 무관한 제한(IP)이면 비어 있다.
    # 입력된 아이디 문자열은 남기지 않는다. 아이디 칸에 비밀번호를 잘못 넣는 일이 흔하다.
    # 계정이 지워져도 사건의 기록은 남긴다
    user = models.ForeignKey(
        'accounts.User',
        verbose_name='대상 계정',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='security_events',
    )
    # 운영자가 남긴 사유. 계정을 정지하거나 풀 때만 적는다. 다른 사건에서는 비어 있다.
    # 비밀번호, 코드, 이메일 주소 같은 것은 적지 않는다(명령이 길이만 막고 내용은 보지 못한다)
    note = models.CharField('사유', max_length=200, blank=True)
    created_at = models.DateTimeField('일어난 시각', auto_now_add=True)
    # 요약 메일에 실어 운영자에게 알린 시각. 아직 알리지 않았으면 비어 있다.
    # "지난 한 시간" 처럼 시간으로 자르지 않고 이 표시로 고른다.
    # 요약이 늦게 돌거나 두 번 돌아도 빠지거나 겹치는 사건이 없다
    reported_at = models.DateTimeField('알린 시각', null=True, blank=True)

    class Meta:
        verbose_name = '보안 이벤트'
        verbose_name_plural = '보안 이벤트'
        ordering = ['-created_at']
        indexes = [
            # "지난 한 시간의 사건" 처럼 시간으로 잘라 볼 때 쓴다
            models.Index(fields=['created_at'], name='accounts_secevent_time_idx'),
            # 요약이 "아직 알리지 않은 사건" 을 찾을 때 쓴다. 알린 사건은 색인에 넣지 않는다.
            # 대부분의 행은 알린 사건이라, 색인이 작게 유지된다
            models.Index(
                fields=['created_at'],
                name='accounts_secevent_unrep_idx',
                condition=models.Q(reported_at__isnull=True),
            ),
        ]

    def __str__(self) -> str:
        return f'{self.get_kind_display()} / {self.ip or "-"}'


class SuspensionReason(models.TextChoices):
    """
    정지의 사유(#634). 운영자가 정지할 때 하나를 고른다(suspend_account --kind).

    정지된 채 탈퇴한 사람이 다시 가입할 때 무엇을 막고 얼마 동안 막을지가 사유마다 다르다(#634 의 사유 표).
    """

    SPAM = 'spam', '도배, 광고'
    ABUSE = 'abuse', '욕설, 괴롭힘, 혐오'
    FRAUD = 'fraud', '결제 사기, 청약철회 악용, 계정 거래'
    ILLEGAL = 'illegal', '해킹, 서비스 공격 같은 불법 행위'
    OTHER = 'other', '그 밖(운영자 판단)'


class Suspension(models.Model):
    """
    계정 정지의 기록(#634). 정지할 때 한 줄을 적고, 풀 때 그 줄에 푼 시각을 적는다(suspension.py).

    보안 이벤트에도 남지만 그것은 30일 뒤에 지워진다. 정지는 그보다 오래가고, 탈퇴를 마칠 때
    정지 중인지와 그 사유를 알아야 한다. 그래서 따로 둔다. 풀리지 않은 정지는 계정마다 하나다.
    """

    user = models.ForeignKey('accounts.User', verbose_name='계정', on_delete=models.CASCADE, related_name='suspensions')
    reason = models.CharField('사유의 종류', max_length=20, choices=SuspensionReason.choices)
    # 운영자가 남긴 사유. 보안 이벤트의 사유(SecurityEvent.note)와 같은 글이다
    note = models.CharField('사유', max_length=200)
    suspended_at = models.DateTimeField('정지한 시각')
    # 비어 있으면 아직 정지 중이다
    restored_at = models.DateTimeField('푼 시각', null=True, blank=True)
    restore_note = models.CharField('푼 사유', max_length=200, blank=True)

    class Meta:
        verbose_name = '정지'
        verbose_name_plural = '정지'
        ordering = ['-suspended_at']
        constraints = [
            # 풀리지 않은 정지는 계정마다 하나다. 정지와 풀기는 계정의 줄을 잠그고 한다(suspension.py)
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(restored_at__isnull=True),
                name='accounts_one_open_suspension',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.get_reason_display()} / {"풀림" if self.restored_at else "정지 중"}'


class ReturnBlockKind(models.TextChoices):
    """재가입을 막는 값의 종류(#634)."""

    # 본인인증의 사람 열쇠(IdentityVerification.person_key 와 같은 값)
    IDENTITY = 'identity', '본인인증'
    # 이메일 주소를 서버의 비밀키로 서명한 값(return_blocks.email_key)
    EMAIL = 'email', '이메일'


class ReturnBlock(models.Model):
    """
    정지된 채 탈퇴한 사람이 다시 가입하지 못하게 남기는 값(#634). 탈퇴를 마칠 때 적는다(return_blocks.py).

    값은 서버의 비밀키로 서명한 것이라 사람을 되돌려 알아볼 수 없다. 계정과 잇지 않는다(계정은 비웠다).
    무엇을 막고 언제까지 둘지는 정지의 사유의 종류가 정한다(return_blocks.POLICIES).
    기간이 지나면 정리(send_security_digest)가 지운다. 운영자는 관리 화면에서 지워 풀 수 있다.
    """

    kind = models.CharField('값의 종류', max_length=20, choices=ReturnBlockKind.choices)
    key = models.CharField('값', max_length=64)
    reason = models.CharField('정지의 사유의 종류', max_length=20, choices=SuspensionReason.choices)
    expires_at = models.DateTimeField('지우는 시각')
    created_at = models.DateTimeField('적은 시각', auto_now_add=True)

    class Meta:
        verbose_name = '재가입 막기'
        verbose_name_plural = '재가입 막기'
        ordering = ['-created_at']
        constraints = [
            # 같은 값은 한 줄이다. 같은 사람이 다시 정지된 채 탈퇴하면 그 줄을 늘린다(return_blocks.py)
            models.UniqueConstraint(fields=['kind', 'key'], name='accounts_return_block_once'),
        ]
        indexes = [
            # 정리가 기간이 지난 줄을 찾을 때 쓴다
            models.Index(fields=['expires_at'], name='accounts_return_block_exp_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.get_kind_display()} / {self.get_reason_display()} / {self.expires_at:%Y-%m-%d}까지'


class OutgoingMailStatus(models.TextChoices):
    PENDING = 'pending', '발송 대기'
    # 워커가 차지하고 메일 서버와 통신하는 중이다. 다음 시도 시각이 임대가 끝나는 시각이다
    SENDING = 'sending', '보내는 중'
    DISCARDED = 'discarded', '버림'


class NetworkBlock(models.Model):
    """
    가입, 로그인, 토큰 갱신을 막는 IP 주소나 대역(#638). 운영자가 관리 명령(block_network)으로 적는다.

    불법 행위로 정지한 사람이 새 계정과 새 이메일로 돌아오는 것을 막는다.
    본인인증과 이메일의 값으로 막는 것은 ReturnBlock 이다.
    IP 는 바뀌고 여럿이 함께 쓴다. 그래서 늘 푸는 시각이 있다(network_blocks.MAX_DAYS 까지).
    기간이 지나면 막지 않고, 정리(send_security_digest)가 지운다. 운영자는 unblock_network 나 관리 화면에서 지워 푼다.
    """

    network = CidrField('주소 또는 대역', unique=True)
    # 운영자가 남긴 사유. 정지의 사유와 같은 길이다. 사람의 이름이나 이메일 주소를 적지 않는다
    note = models.CharField('사유', max_length=200)
    expires_at = models.DateTimeField('푸는 시각')
    created_at = models.DateTimeField('막은 시각', auto_now_add=True)

    class Meta:
        verbose_name = 'IP 막기'
        verbose_name_plural = 'IP 막기'
        ordering = ['-created_at']
        indexes = [
            # 요청마다 아직 살아 있는 줄만 본다. 정리도 기간이 지난 줄을 이것으로 찾는다
            models.Index(fields=['expires_at'], name='accounts_network_block_exp_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.network} / {self.expires_at:%Y-%m-%d}까지'


class MailKind(models.TextChoices):
    """
    메일의 종류. 메트릭 emails_sent_total 의 kind 다(docs/observability.md).
    문구를 만드는 쪽(accounts/mail.py)이 정한다.

    종류를 더하면 이 목록과 문서의 표에 함께 더한다. 메트릭의 label 이라 값의 종류가 정해져 있어야 한다.
    """

    SIGNUP_CODE = 'signup_code', '가입 인증 코드'
    LOGIN_CODE = 'login_code', '로그인 인증 코드'
    STEP_UP_CODE = 'step_up_code', '본인 확인 코드'
    ALREADY_REGISTERED = 'already_registered', '이미 가입된 이메일'
    PASSWORD_RESET = 'password_reset', '비밀번호 재설정'
    PASSWORD_CHANGED = 'password_changed', '비밀번호 변경 알림'
    SECURITY_DIGEST = 'security_digest', '보안 이벤트 요약'
    GUARDIAN_CONSENT = 'guardian_consent', '보호자 동의 요청'
    GUARDIAN_CONSENTED = 'guardian_consented', '보호자 동의 확인'
    GUARDIAN_REVOKED = 'guardian_revoked', '보호자 동의 철회 확인'
    MINOR_GUARDIAN = 'minor_guardian', '미성년자에게 보호자 동의 알림'
    GUARDIAN_PAYMENT = 'guardian_payment', '보호자에게 결제 알림'
    PAYMENT_RECEIPT = 'payment_receipt', '결제한 본인에게 결제 확인'
    REFUND_RECEIPT = 'refund_receipt', '결제한 본인에게 청약철회 확인'
    WITHDRAWAL_REQUESTED = 'withdrawal_requested', '탈퇴 요청 확인'
    WITHDRAWAL_REMINDER = 'withdrawal_reminder', '탈퇴 하루 전 알림'
    WITHDRAWAL_COMPLETED = 'withdrawal_completed', '탈퇴를 마침'
    SIGNUP_REFUSED = 'signup_refused', '가입을 받지 않는 이메일'
    INQUIRY_REPLY = 'inquiry_reply', '문의의 답'
    # 종류를 적지 않은 메일. 이 칸이 생기기 전에 적힌 것도 이것이다
    OTHER = 'other', '그 밖'


class MailReceipt(models.Model):
    """
    보낸 메일의 기록(#352). 발송함의 줄은 보내면 지우므로(본문에 인증 코드가 있어서) 보냈다는 사실이 남지 않는다.
    보냈다는 것을 남겨야 하는 메일(보호자의 결제 알림)만 이 기록을 붙여 적는다.

    받는 사람, 제목, 본문은 적지 않는다. 메일 서버가 받았는지와 그 시각만 남긴다.
    "그 주소로 그날 보냈고 메일 서버가 받았다"를 보여 주는 데 쓴다. 받는 사람이 읽었는지는 알 수 없다.
    """

    # 무엇의 기록인지. guardian_payment_notice 같은 글자다
    purpose = models.CharField('용도', max_length=40)
    created_at = models.DateTimeField('적은 시각', auto_now_add=True)
    # 메일 서버가 받은 시각. 비어 있으면 아직 보내지 못했다
    sent_at = models.DateTimeField('보낸 시각', null=True, blank=True)
    # 끝내 보내지 못하고 버린 시각
    discarded_at = models.DateTimeField('버린 시각', null=True, blank=True)

    class Meta:
        verbose_name = '보낸 메일의 기록'
        verbose_name_plural = '보낸 메일의 기록'

    def __str__(self) -> str:
        return f'{self.purpose} / {self.sent_at or self.discarded_at or "보내기 전"}'


class OutgoingMail(models.Model):
    """
    보내야 할 메일. 발송함(outbox)이다.

    요청을 처리하는 쪽은 메일을 직접 보내지 않고 여기에 적기만 한다.
    따로 도는 워커가 꺼내 보낸다. 그래서 메일 서버가 느리거나 죽어도 요청은 영향을 받지 않고,
    응답 시간으로 메일을 보냈는지(= 가입된 주소인지)가 드러나지 않는다.

    보낸 메일의 행은 지운다. 본문에 인증 코드가 들어 있어 남겨 두면 안 된다.
    끝내 못 보낸 메일은 본문만 지우고 행을 남겨, 운영자가 관리자 화면에서 볼 수 있게 한다.
    """

    to_email = models.EmailField('받는 사람')
    subject = models.CharField('제목', max_length=200)
    # 메일의 종류. 보낸 결과를 종류마다 센다(메트릭 emails_sent_total)
    kind = models.CharField('종류', max_length=40, choices=MailKind.choices, default=MailKind.OTHER)
    # 암호화된 본문이다(mail_crypto.py). 버린 메일은 본문을 비운다
    body = models.TextField('본문', blank=True)

    status = models.CharField(
        '상태',
        max_length=20,
        choices=OutgoingMailStatus.choices,
        default=OutgoingMailStatus.PENDING,
    )
    # 워커가 차지한 횟수다. 차지할 때마다 하나 오른다
    attempts = models.PositiveSmallIntegerField('시도 횟수', default=0)
    # 마지막 실패의 이유. 메일 서버가 돌려준 오류 문구다
    last_error = models.CharField('마지막 오류', max_length=500, blank=True)

    created_at = models.DateTimeField('만든 시각', auto_now_add=True)
    # 이 시각부터 보낼 수 있다. 실패하면 뒤로 미룬다. 보내는 중이면 임대가 끝나는 시각이다
    next_attempt_at = models.DateTimeField('다음 시도 시각')
    # 이 시각이 지나면 보내지 않고 버린다. 늦게 도착한 인증 코드는 쓸모가 없다
    expires_at = models.DateTimeField('버리는 시각')
    discarded_at = models.DateTimeField('버린 시각', null=True, blank=True)
    # 보냈다는 것을 남길 메일이면 그 기록. 메일의 줄은 보내면 지워지고 기록은 남는다
    receipt = models.ForeignKey(
        MailReceipt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mails',
        verbose_name='보낸 메일의 기록',
    )

    class Meta:
        verbose_name = '보낼 메일'
        verbose_name_plural = '보낼 메일'
        indexes = [
            # 워커가 "지금 보낼 수 있는 메일"(대기 중이거나 임대가 끝난 것)을 찾을 때 쓴다
            models.Index(fields=['status', 'next_attempt_at'], name='accounts_mail_due_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.to_email} / {self.subject}'


class WelcomeCreditStatus(models.TextChoices):
    PENDING = 'pending', '맡기기 전'
    GRANTED = 'granted', '지급됨'
    ALREADY_GRANTED = 'already_granted', '이미 받은 사용자'
    DISABLED = 'disabled', '결제 서버가 꺼 둠'


class WelcomeCredit(models.Model):
    """
    환영 크레딧을 받을 사람 하나. 두 가지 일을 한다.

    하나는 "이 사람은 이미 받았다"는 기록이다. 사람마다 한 줄만 있을 수 있다.
    계정을 지우고 다시 가입해 본인인증을 해도 줄은 하나다.

    다른 하나는 결제 서버에 맡길 일의 목록(outbox)이다. 본인인증과 같은 트랜잭션에서 적고,
    따로 도는 워커(manage.py send_welcome_credits)가 꺼내 결제 서버에 맡긴다.
    그래서 결제 서버가 느리거나 죽어도 본인인증은 영향을 받지 않고, 살아나면 지급된다.

    끝난 줄도 지우지 않는다. 지우면 "이미 받았다"는 기록이 사라진다.
    """

    # 받는 사람의 열쇠. 본인인증의 사람 열쇠(IdentityVerification.person_key)와 같은 값이다(identity.py).
    # #336 전에 적힌 줄은 메일함(이메일 주소를 정리한 것)의 열쇠다. 섞는 비밀이 달라 두 열쇠가 겹치지 않는다.
    # 계정을 지운 뒤에도 이 줄은 남는다. 그래서 DI 나 주소를 그대로 적지 않고 서버의 비밀키로 서명한 값만 적는다
    recipient_key = models.CharField('받는 사람의 열쇠', max_length=64, unique=True)
    # 받을 사용자의 공개 ID. 결제 서버가 아는 사용자 번호다. 한 계정은 한 번만 받는다(welcome_credit.py).
    # 외래 키로 두지 않는다. 계정이 지워져도 이 줄은 남아야 한다
    user_public_id = models.UUIDField('받는 사용자의 공개 ID')

    status = models.CharField(
        '상태',
        max_length=20,
        choices=WelcomeCreditStatus.choices,
        default=WelcomeCreditStatus.PENDING,
    )
    attempts = models.PositiveIntegerField('시도 횟수', default=0)
    # 마지막 실패의 이유. 상태 코드나 오류의 종류다
    last_error = models.CharField('마지막 오류', max_length=200, blank=True)

    created_at = models.DateTimeField('만든 시각', auto_now_add=True)
    # 이 시각부터 맡길 수 있다. 실패하면 뒤로 미룬다
    next_attempt_at = models.DateTimeField('다음 시도 시각')
    finished_at = models.DateTimeField('끝난 시각', null=True, blank=True)

    class Meta:
        verbose_name = '환영 크레딧'
        verbose_name_plural = '환영 크레딧'
        indexes = [
            # 워커가 "지금 맡길 수 있는 줄" 을 찾을 때 쓴다
            models.Index(fields=['status', 'next_attempt_at'], name='accounts_welcome_due_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.user_public_id} / {self.get_status_display()}'


class IdentityVerification(models.Model):
    """
    휴대폰 본인인증을 마친 기록(#336). 계정마다 하나, 사람마다 하나다.

    한 사람은 한 계정에서만 인증한다. 계정을 지우면 이 기록도 지워져, 같은 사람이 새 계정에서 다시 인증할 수 있다.
    환영 크레딧은 사람에게 한 번이라 그때는 다시 받지 못한다(WelcomeCredit 은 지우지 않는다).

    업체가 준 것 가운데 남기는 것은 사람 열쇠와 두 날짜뿐이다. DI, 생일, 이름, 전화번호는 적지 않는다.
    날짜는 아직 오지 않았을 때만 적는다. 이미 지났으면 비운다. 성인의 날짜를 적어 두면 그것이 곧 생일이다.
    미성년자의 날짜는 그날 저절로 성인이 되게 하려고 적는다. 다시 인증하지 않아도 된다(age.has_reached).
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='identity_verification',
        verbose_name='회원',
    )
    # 업체가 준 DI 를 서버의 비밀키로 서명한 값이다(identity.py). DI 는 짐작할 수 없지만,
    # 다른 서비스와 함께 쓰는 값(CI)처럼 바깥에서 이어 붙이지 못하게 그대로 적지 않는다
    person_key = models.CharField('사람 열쇠', max_length=64, unique=True)
    # 민법의 성년이 되는 날(만 19세 생일). 결제가 본다. 비어 있으면 인증할 때 이미 성년이었다
    legal_adult_from = models.DateField('성년이 되는 날', null=True, blank=True)
    # 청소년 보호법의 청소년이 아니게 되는 날(만 19세가 되는 해의 1월 1일). 성인용 내용이 본다.
    # 비어 있으면 인증할 때 이미 지났다
    adult_content_from = models.DateField('성인용 내용을 볼 수 있게 되는 날', null=True, blank=True)
    # 확인해 준 업체(config/identity.py). 가짜 업체로 한 인증을 나중에 가려낼 수 있다
    provider = models.CharField('업체', max_length=20)
    verified_at = models.DateTimeField('인증한 시각')

    class Meta:
        verbose_name = '본인인증'
        verbose_name_plural = '본인인증'

    def __str__(self) -> str:
        return f'{self.user} / {self.provider}'


class FakeIdentityBirth(models.Model):
    """
    가짜 본인확인 업체(IDENTITY_PROVIDER=fake)가 돌려줄 생일(F2). 개발과 시험용이다. 운영은 가짜 업체를 쓰지 않는다.

    시험용 창은 "인증하기" 하나라 사용자가 생일을 고르지 못한다. 가짜 업체는 여기에 적힌 생일을 주고,
    없으면 성인(만 30세)을 준다. 다른 나이는 운영자가 관리 명령(set_fake_birth_date)으로만 적는다.
    실제 사람의 값이 아니다. DI 는 시험용 창이 계정마다 짓는 글자(dev-<public_id>)다.
    """

    di = models.CharField('사람 식별값', max_length=128, unique=True)
    birth_date = models.DateField('생일')
    updated_at = models.DateTimeField('바꾼 시각', auto_now=True)

    class Meta:
        verbose_name = '시험용 본인확인의 생일'
        verbose_name_plural = '시험용 본인확인의 생일'

    def __str__(self) -> str:
        return f'{self.di} / {self.birth_date}'


class GuardianConsentStatus(models.TextChoices):
    REQUESTED = 'requested', '동의를 기다림'
    CONSENTED = 'consented', '동의함'
    REVOKED = 'revoked', '철회함'


class GuardianConsent(models.Model):
    """
    미성년자(만 19세 미만)의 결제에 대한 보호자의 동의(#336). 미성년자마다 하나다. 보호자는 한 명이다.

    보호자는 계정을 만들지 않는다. 미성년자가 보호자의 이메일을 적으면 그 주소로 동의 링크가 가고,
    보호자가 링크에서 휴대폰 본인인증을 하고 동의한다. 철회는 동의를 알리는 메일과 결제 알림 메일의 링크로 한다.

    동의는 미성년자가 성년이 되는 날(IdentityVerification.legal_adult_from)이나 보호자가 철회할 때까지다.
    성년이 되는 날을 따로 적지 않는다. 결제 서버가 그 날짜를 함께 받아 스스로 센다(payment_eligibility.py).
    동의한 동안에는 미성년자가 보호자를 바꿀 수 없다.
    바꾸게 하면 아무 성인에게 다시 동의를 받아 보호자의 철회를 피할 수 있다.
    """

    minor = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='guardian_consent',
        verbose_name='미성년자',
    )
    # 동의 링크와 결제 알림을 보낼 곳. 철회하면 비운다. 더 보낼 일이 없다
    guardian_email = models.EmailField('보호자의 이메일', blank=True)
    status = models.CharField('상태', max_length=20, choices=GuardianConsentStatus.choices)
    # 링크에 서명해 넣는 값(guardian_links.py). 새로 요청하면 바뀌어 앞서 보낸 링크를 쓸 수 없게 된다
    link_nonce = models.CharField('링크의 일회 값', max_length=32)
    # 동의한 보호자의 사람 열쇠(identity.person_key). 미성년자 본인이 아닌지 보는 데 쓰고,
    # 다툼이 생기면 누가 동의했는지 맞춰 본다
    guardian_person_key = models.CharField('보호자의 사람 열쇠', max_length=64, blank=True)

    requested_at = models.DateTimeField('요청한 시각')
    consented_at = models.DateTimeField('동의한 시각', null=True, blank=True)
    revoked_at = models.DateTimeField('철회한 시각', null=True, blank=True)

    # 요청 메일의 발송 제한. 남의 메일함에 링크를 퍼붓지 못하게 한다(guardian.py)
    window_started_at = models.DateTimeField('요청 횟수를 세기 시작한 시각')
    requests_in_window = models.PositiveSmallIntegerField('구간 안의 요청 횟수', default=0)

    class Meta:
        verbose_name = '보호자 동의'
        verbose_name_plural = '보호자 동의'

    def __str__(self) -> str:
        return f'{self.minor} / {self.get_status_display()}'


class PaymentEligibility(models.Model):
    """
    결제 서버에 알릴 결제 자격(#336, 결제 서버의 #337). 본인인증을 마친 계정마다 하나다.

    알리는 것은 사건이 아니라 지금의 상태다(성년이 되는 날, 보호자 동의). 바뀔 때마다 버전을 올리고,
    워커가 그때의 상태를 버전과 함께 보낸다. 결제 서버는 가진 것보다 높은 버전만 받는다.
    그래서 늦게 도착하거나 두 번 도착해도, 사이의 변경을 몇 번 건너뛰어도 마지막 상태로 맞는다.
    결제 서버는 결제할 때 이 서버를 부르지 않는다. 자기 DB 에 받아 둔 것만 본다.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='payment_eligibility',
        verbose_name='회원',
    )
    # 상태가 바뀔 때마다 하나 오른다
    version = models.PositiveBigIntegerField('버전', default=0)
    # 결제 서버가 받았다고 답한 가장 높은 버전. version 보다 작으면 보낼 일이 있다
    delivered_version = models.PositiveBigIntegerField('알린 버전', default=0)

    attempts = models.PositiveIntegerField('시도 횟수', default=0)
    last_error = models.CharField('마지막 오류', max_length=200, blank=True)
    # 이 시각부터 보낼 수 있다. 실패하면 뒤로 미룬다. 워커가 보내는 동안은 임대가 끝나는 시각이다
    next_attempt_at = models.DateTimeField('다음 시도 시각')

    class Meta:
        verbose_name = '결제 자격 알림'
        verbose_name_plural = '결제 자격 알림'
        indexes = [
            # 워커가 "보낼 것이 있고 때가 된 줄" 을 찾을 때 쓴다. 다 알린 줄은 색인에 넣지 않는다
            models.Index(
                fields=['next_attempt_at'],
                name='accounts_eligibility_due_idx',
                condition=models.Q(version__gt=models.F('delivered_version')),
            ),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.delivered_version}/{self.version}'


class GuardianNoticeKind(models.TextChoices):
    PAID = 'paid', '결제'
    REFUNDED = 'refunded', '청약철회'


class GuardianNoticeOutcome(models.TextChoices):
    # 보호자에게 보낼 메일을 적었다
    QUEUED = 'queued', '메일을 적음'
    # 알릴 보호자가 없다(그새 동의를 철회했다, 계정이 지워졌다)
    SKIPPED = 'skipped', '알릴 보호자가 없음'


class GuardianNotice(models.Model):
    """
    결제 서버가 보낸 보호자 알림 하나(#352). 미성년자의 결제와 청약철회다.

    주문과 종류(결제, 청약철회)마다 한 줄이다. 결제 서버가 답을 못 받고 다시 보내도 메일은 한 번만 간다.
    메일을 보냈는지는 붙인 기록(MailReceipt)이 남긴다.
    """

    # 결제 서버의 주문 번호
    order_id = models.UUIDField('주문 번호')
    kind = models.CharField('종류', max_length=20, choices=GuardianNoticeKind.choices)
    # 결제한 미성년자. 계정이 지워져도 기록은 남긴다
    minor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='guardian_notices',
        verbose_name='미성년자',
    )
    minor_public_id = models.UUIDField('미성년자의 공개 ID')
    product_id = models.CharField('상품', max_length=100)
    # 원(KRW)이다
    price = models.PositiveBigIntegerField('값')
    credits = models.PositiveBigIntegerField('크레딧')
    occurred_at = models.DateTimeField('결제나 청약철회가 끝난 시각')
    outcome = models.CharField('결과', max_length=20, choices=GuardianNoticeOutcome.choices)
    receipt = models.OneToOneField(
        MailReceipt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='guardian_notice',
        verbose_name='보낸 메일의 기록',
    )
    created_at = models.DateTimeField('받은 시각', auto_now_add=True)

    class Meta:
        verbose_name = '보호자 결제 알림'
        verbose_name_plural = '보호자 결제 알림'
        constraints = [
            models.UniqueConstraint(fields=['order_id', 'kind'], name='accounts_guardiannotice_once'),
        ]

    def __str__(self) -> str:
        return f'{self.order_id} / {self.get_kind_display()} / {self.get_outcome_display()}'


class ReceiptNoticeOutcome(models.TextChoices):
    # 결제한 본인에게 보낼 메일을 적었다
    QUEUED = 'queued', '메일을 적음'
    # 알릴 계정이 없다(계정이 지워졌다, 탈퇴했다)
    SKIPPED = 'skipped', '알릴 계정이 없음'


class ReceiptNotice(models.Model):
    """
    결제 서버가 보낸 본인 결제 알림 하나(#553). 결제와 청약철회를 결제한 본인에게 메일로 알린다.

    결제 영수증은 결제 대행사가 보낸다. 이 메일은 거기에 없는 것(받은 크레딧, 청약철회의 기한과 하는 길)을 싣는다.
    주문과 종류(결제, 청약철회)마다 한 줄이다. 결제 서버가 답을 못 받고 다시 보내도 메일은 한 번만 간다.
    메일을 보냈는지는 붙인 기록(MailReceipt)이 남긴다. 종류는 보호자 알림과 같다(GuardianNoticeKind).
    """

    # 결제 서버의 주문 번호
    order_id = models.UUIDField('주문 번호')
    kind = models.CharField('종류', max_length=20, choices=GuardianNoticeKind.choices)
    # 결제한 사람. 계정이 지워져도 기록은 남긴다
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receipt_notices',
        verbose_name='결제한 사람',
    )
    user_public_id = models.UUIDField('결제한 사람의 공개 ID')
    product_id = models.CharField('상품', max_length=100)
    # 원(KRW)이다
    price = models.PositiveBigIntegerField('값')
    credits = models.PositiveBigIntegerField('크레딧')
    paid_at = models.DateTimeField('결제가 끝난 시각')
    occurred_at = models.DateTimeField('결제나 청약철회가 끝난 시각')
    # 청약철회를 받는 마지막 시각. 결제 서버가 정해 보낸다
    refundable_until = models.DateTimeField('청약철회 기한')
    outcome = models.CharField('결과', max_length=20, choices=ReceiptNoticeOutcome.choices)
    receipt = models.OneToOneField(
        MailReceipt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receipt_notice',
        verbose_name='보낸 메일의 기록',
    )
    created_at = models.DateTimeField('받은 시각', auto_now_add=True)

    class Meta:
        verbose_name = '본인 결제 알림'
        verbose_name_plural = '본인 결제 알림'
        constraints = [
            models.UniqueConstraint(fields=['order_id', 'kind'], name='accounts_receiptnotice_once'),
        ]

    def __str__(self) -> str:
        return f'{self.order_id} / {self.get_kind_display()} / {self.get_outcome_display()}'


class ConsentItem(models.TextChoices):
    """
    동의를 받는 항목(#450). 판과 필수 여부는 코드의 표(consents.py 의 POLICIES)에 있다.

    개인정보 처리방침은 동의를 받는 문서가 아니라 알리는 문서라 항목이 아니다. 수집·이용의 동의(privacy)를 따로 받는다.
    대화 기록의 AI 학습 이용(ai_training)은 2026-11-16 에 뺐다. 그 값으로 남은 옛 기록은 그대로 둔다.
    """

    TERMS = 'terms', '이용약관'
    PRIVACY = 'privacy', '개인정보 수집·이용'
    MARKETING = 'marketing', '마케팅 정보 수신'


class ConsentAction(models.TextChoices):
    AGREED = 'agreed', '동의함'
    WITHDRAWN = 'withdrawn', '철회함'


class ConsentRecord(models.Model):
    """
    동의와 철회 하나(#450). 덮어쓰지 않고 쌓는다. 항목마다 마지막 줄이 지금의 상태다.

    언제 어느 판에 동의했고 언제 철회했는지를 보일 수 있게 한다. 줄을 고치는 코드는 없다(consents.py 는 넣기만 한다).
    IP 와 기기는 적지 않는다. 동의를 보이는 데는 계정, 항목, 판, 시각으로 충분하고, 모으는 개인정보를 늘리지 않는다.
    계정의 줄을 지우면 함께 지워진다. 만 14세 미만으로 막은 계정의 것은 막을 때 지운다(identity.py).
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='consent_records',
        verbose_name='계정',
    )
    item = models.CharField('항목', max_length=32, choices=ConsentItem.choices)
    # 동의했으면 동의한 판, 철회했으면 철회한 그 동의의 판이다
    version = models.PositiveIntegerField('판')
    action = models.CharField('무엇을', max_length=16, choices=ConsentAction.choices)
    at = models.DateTimeField('시각')

    class Meta:
        verbose_name = '동의 기록'
        verbose_name_plural = '동의 기록'
        indexes = [
            # 한 사람의 동의를 읽는다. 사람마다 몇 줄뿐이다
            models.Index(fields=['user', 'item', 'at'], name='accounts_consent_user_item'),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.get_item_display()} {self.version}판 / {self.get_action_display()}'


class WithdrawalTarget(models.TextChoices):
    """
    탈퇴를 알릴 서버(#603). 탈퇴를 마칠 때 모든 서버에 줄을 적는다. 비밀을 적은 서버에만 보낸다(withdrawal_client.py).
    새 서버는 받는 주소를 만들 때 여기와 withdrawal_client.DESTINATIONS 에 더한다.
    """

    BILLING = 'billing', '결제 서버'
    NOTIFICATION = 'notification', '알림 서버'
    GAME = 'game', '게임 서버'
    BOARD = 'board', '게시판 서버'
    ASSET = 'asset', 'asset 서버'
    CHAT = 'chat', 'chat 서버'
    STORY = 'story', 'story 서버'


class WithdrawalNotice(models.Model):
    """
    탈퇴를 다른 서버에 알릴 일 하나(#603). 탈퇴를 마치는 트랜잭션에서 서버마다 한 줄을 적는다.

    워커가 서명해 보내고, 그 서버가 2xx 로 답할 때까지 다시 보낸다. 버리지 않는다. 늦게 알려도 정리는 해야 한다.
    받는 서버는 같은 알림을 두 번 받아도 결과가 같다. 그래서 워커가 보낸 뒤 죽어 다시 보내도 된다.
    계정의 줄은 탈퇴한 뒤에도 남으므로(비운다) 이 줄도 계정을 가리킨다. 보내는 것은 계정의 공개 ID 다.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawal_notices', verbose_name='계정')
    target = models.CharField('알릴 서버', max_length=32, choices=WithdrawalTarget.choices)
    # 탈퇴를 마친 시각. 받는 서버에 그대로 보낸다
    withdrawn_at = models.DateTimeField('탈퇴를 마친 시각')
    # 받는 서버가 2xx 로 답한 시각. 비어 있으면 아직 보낼 일이 있다
    delivered_at = models.DateTimeField('알린 시각', null=True, blank=True)

    attempts = models.PositiveIntegerField('시도 횟수', default=0)
    last_error = models.CharField('마지막 오류', max_length=200, blank=True)
    # 이 시각부터 보낼 수 있다. 실패하면 뒤로 미룬다. 워커가 보내는 동안은 임대가 끝나는 시각이다
    next_attempt_at = models.DateTimeField('다음 시도 시각')

    class Meta:
        verbose_name = '탈퇴 알림'
        verbose_name_plural = '탈퇴 알림'
        constraints = [
            # 한 계정의 탈퇴는 서버마다 한 번 알린다
            models.UniqueConstraint(fields=['user', 'target'], name='accounts_withdrawal_notice_once'),
        ]
        indexes = [
            # 워커가 "알릴 것이 있고 때가 된 줄" 을 찾을 때 쓴다. 다 알린 줄은 색인에 넣지 않는다
            models.Index(
                fields=['next_attempt_at'],
                name='accounts_withdrawal_due_idx',
                condition=models.Q(delivered_at__isnull=True),
            ),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.get_target_display()} / {"알림" if self.delivered_at else "보낼 것"}'


class InviteCode(models.Model):
    """
    계정마다 하나인 초대 코드(#990). 처음 물을 때 만든다(invites.py).
    남이 가입할 때 적으면 그 계정이 초대한 사람이 된다.

    막힌 계정(탈퇴, 정지, 만 14세 미만으로 막음)의 코드는 가입 때 받지 않는다. 줄은 계정과 함께만 지워진다.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='invite_code',
        verbose_name='계정',
    )
    # 헷갈리는 글자(0, O, 1, I, L)를 뺀 대문자와 숫자 8자(invites.py)
    code = models.CharField('초대 코드', max_length=8, unique=True)
    created_at = models.DateTimeField('만든 시각', auto_now_add=True)

    class Meta:
        verbose_name = '초대 코드'
        verbose_name_plural = '초대 코드'

    def __str__(self) -> str:
        return f'{self.user} / {self.code}'


class Invitation(models.Model):
    """
    가입할 때 적은 초대 코드의 주인(#990). 가입한 계정마다 많아야 하나다. 보상은 본인인증 때 정한다(invite_rewards.py).

    초대한 사람은 외래 키가 아니라 공개 ID 로 둔다. 초대한 계정이 지워져도 이 줄의 뜻은 남는다(그때는 보상이 없다).
    """

    invitee = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='invitation',
        verbose_name='초대받은 계정',
    )
    inviter_public_id = models.UUIDField('초대한 계정의 공개 ID', db_index=True)
    created_at = models.DateTimeField('가입한 시각', auto_now_add=True)

    class Meta:
        verbose_name = '초대'
        verbose_name_plural = '초대'

    def __str__(self) -> str:
        return f'{self.inviter_public_id} → {self.invitee}'


class InviteReward(models.Model):
    """
    초대 보상 한 번(#990). 초대받은 사람이 본인인증을 마쳤고 규칙에 맞아 두 사람이 실버를 받기로 한 기록이다.

    지우지 않는다(계정을 지워도 남는다). 두 규칙을 이 줄로 지킨다.
      - 초대받은 사람은 사람마다 한 번 보상을 받는다(invitee_key 가 유일하다). 계정을 지우고 다시 가입해도 같다
      - 초대한 사람은 사람마다 INVITE_REWARD_LIMIT 번까지 받는다(inviter_key 로 센다)
    사람의 열쇠는 본인인증의 사람 열쇠(IdentityVerification.person_key)와 같은 값이다. DI 를 그대로 적지 않는다.
    결제 서버에 맡길 일은 InviteGrant 두 줄이다.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invitee_key = models.CharField('초대받은 사람의 열쇠', max_length=64, unique=True)
    inviter_key = models.CharField('초대한 사람의 열쇠', max_length=64, db_index=True)
    # 받는 계정의 공개 ID. 외래 키로 두지 않는다. 계정이 지워져도 이 줄은 남아야 한다
    invitee_public_id = models.UUIDField('초대받은 계정의 공개 ID')
    inviter_public_id = models.UUIDField('초대한 계정의 공개 ID', db_index=True)
    created_at = models.DateTimeField('정한 시각', auto_now_add=True)

    class Meta:
        verbose_name = '초대 보상'
        verbose_name_plural = '초대 보상'

    def __str__(self) -> str:
        return f'{self.inviter_public_id} → {self.invitee_public_id}'


class InviteGrantRole(models.TextChoices):
    INVITER = 'inviter', '초대한 사람'
    INVITEE = 'invitee', '초대받은 사람'


class InviteGrant(models.Model):
    """
    초대 보상을 결제 서버에 맡길 일 하나(outbox, #990). 보상 하나에 받는 사람마다 한 줄, 두 줄이다.

    환영 크레딧(WelcomeCredit)과 같은 구조다. 본인인증과 같은 트랜잭션에서 적고, 워커가 꺼내 맡기고,
    실패하면 간격을 늘려 다시 맡긴다. 버리지 않는다. 끝난 줄도 지우지 않는다.
    같은 줄을 몇 번 맡겨도 한 번만 들어간다. 결제 서버가 (사용자, 지급의 이름)으로 지킨다.
    """

    reward = models.ForeignKey(InviteReward, on_delete=models.PROTECT, related_name='grants', verbose_name='초대 보상')
    role = models.CharField('받는 사람', max_length=10, choices=InviteGrantRole.choices)
    user_public_id = models.UUIDField('받는 계정의 공개 ID')

    status = models.CharField(
        '상태',
        max_length=20,
        choices=WelcomeCreditStatus.choices,
        default=WelcomeCreditStatus.PENDING,
    )
    attempts = models.PositiveIntegerField('시도 횟수', default=0)
    last_error = models.CharField('마지막 오류', max_length=200, blank=True)

    created_at = models.DateTimeField('만든 시각', auto_now_add=True)
    next_attempt_at = models.DateTimeField('다음 시도 시각')
    finished_at = models.DateTimeField('끝난 시각', null=True, blank=True)

    class Meta:
        verbose_name = '초대 보상 지급'
        verbose_name_plural = '초대 보상 지급'
        constraints = [
            models.UniqueConstraint(fields=['reward', 'role'], name='accounts_invite_grant_once'),
        ]
        indexes = [
            # 워커가 "지금 맡길 수 있는 줄" 을 찾을 때 쓴다
            models.Index(fields=['status', 'next_attempt_at'], name='accounts_invite_grant_due_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.user_public_id} / {self.get_role_display()} / {self.get_status_display()}'


class AttendanceClaim(models.Model):
    """
    출석한 날 하나(attendance.py). 출석은 결제 서버에서 옮겨 왔다(2026-11-08 결정).

    두 가지 일을 한다. 하나는 출석의 기록이다. 사용자와 날짜마다 한 줄이고, "며칠째"는 어제의 줄로 센다.
    연속 일수를 따로 적지 않는다. 따로 두면 기록과 어긋날 수 있다.
    다른 하나는 결제 서버에 실버를 맡길 일(outbox)이다. 환영 크레딧(WelcomeCredit)과 같다.
    출석과 같은 트랜잭션에서 적고, 워커(manage.py send_welcome_credits)가 꺼내 맡기고,
    실패하면 간격을 늘려 다시 맡긴다. 버리지 않는다.
    같은 줄을 몇 번 맡겨도 한 번만 들어간다. 결제 서버가 지급의 이름(attendance-날짜, chest-날짜)으로 지킨다.
    끝난 줄도 지우지 않는다. 탈퇴해도 남긴다(계정의 줄은 비울 뿐 지우지 않는다).
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='attendance_claims', verbose_name='출석한 사람'
    )
    # 출석한 한국 날짜
    day = models.DateField('출석한 날')
    # 주기의 며칠째였는지. 1 부터다
    cycle_day = models.PositiveSmallIntegerField('주기의 며칠째')
    # 그날의 하루 양(실버). 받을 때의 설정(ATTENDANCE_SILVER)으로 정했다
    silver = models.PositiveIntegerField('하루 양')
    # 연 보물 상자. 연 날이 아니면 비어 있다. 표의 버전과 결과의 이름이다(attendance_rules.py)
    chest_table = models.CharField('상자의 확률표', max_length=20, null=True, blank=True)
    chest_outcome = models.CharField('상자의 결과', max_length=40, null=True, blank=True)
    # 상자에서 나온 실버. 열지 않았거나 꽝이면 0 이다
    chest_silver = models.PositiveIntegerField('상자의 실버', default=0)

    status = models.CharField(
        '상태',
        max_length=20,
        choices=WelcomeCreditStatus.choices,
        default=WelcomeCreditStatus.PENDING,
    )
    attempts = models.PositiveIntegerField('시도 횟수', default=0)
    last_error = models.CharField('마지막 오류', max_length=200, blank=True)

    created_at = models.DateTimeField('출석한 시각', auto_now_add=True)
    next_attempt_at = models.DateTimeField('다음 시도 시각')
    finished_at = models.DateTimeField('끝난 시각', null=True, blank=True)

    class Meta:
        verbose_name = '출석'
        verbose_name_plural = '출석'
        constraints = [
            # 같은 날 두 번은 두 겹으로 막는다. 이 제약과 결제 서버의 지급의 이름이다
            models.UniqueConstraint(fields=['user', 'day'], name='accounts_attendance_once_a_day'),
            models.CheckConstraint(condition=models.Q(cycle_day__gte=1), name='accounts_attendance_cycle_day_positive'),
            models.CheckConstraint(
                condition=models.Q(chest_table__isnull=True, chest_outcome__isnull=True, chest_silver=0)
                | models.Q(chest_table__isnull=False, chest_outcome__isnull=False),
                name='accounts_attendance_chest_complete',
            ),
        ]
        indexes = [
            # 워커가 "지금 맡길 수 있는 줄" 을 찾을 때 쓴다
            models.Index(fields=['status', 'next_attempt_at'], name='accounts_attendance_due_idx'),
            # 그 사람의 가장 최근 출석을 찾을 때 쓴다
            models.Index(fields=['user', '-day'], name='accounts_attendance_last_idx'),
        ]

    def __str__(self) -> str:
        return f'{self.user_id} / {self.day} / {self.cycle_day}일째 / {self.get_status_display()}'


class UserBadge(models.Model):
    """
    받은 활동 배지 하나(#193, accounts/badges.py). 사용자와 배지마다 한 줄이다.

    배지는 일이 생기는 자리(출석, 본인인증, 초대 보상)의 트랜잭션에서 함께 적는다. 일이 되돌려지면 배지도 없다.
    같은 배지를 두 번 주는 것은 유일 제약이 막는다. 탈퇴해도 남긴다(계정의 줄은 비울 뿐 지우지 않는다).
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='badges', verbose_name='받은 사람')
    badge = models.CharField('배지', max_length=40)
    earned_at = models.DateTimeField('받은 시각')

    class Meta:
        verbose_name = '활동 배지'
        verbose_name_plural = '활동 배지'
        constraints = [
            models.UniqueConstraint(fields=['user', 'badge'], name='accounts_badge_once'),
        ]

    def __str__(self) -> str:
        return f'{self.user_id} / {self.badge}'


class CreatorBlock(models.Model):
    """
    한 사람이 막은 제작자 하나(#988). 막은 제작자의 작품은 그 사람의 공개 목록에서 빠진다.

    제작자는 공개 ID 로 적는다(목록 서버가 아는 값이다). 그런 계정이 있는지는 보지 않는다. 자기 자신은 막지 않는다.
    한 사람이 막는 수는 blocks.py 의 상한까지다. 막은 사람이 탈퇴하면 지우고, 막힌 제작자가 탈퇴해도 지운다.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='creator_blocks', verbose_name='막은 사람')
    creator_public_id = models.UUIDField('막은 제작자의 공개 ID', db_index=True)
    created_at = models.DateTimeField('막은 시각', auto_now_add=True)

    class Meta:
        verbose_name = '막은 제작자'
        verbose_name_plural = '막은 제작자'
        constraints = [models.UniqueConstraint(fields=['user', 'creator_public_id'], name='uq_creator_block')]

    def __str__(self) -> str:
        return f'{self.user} / {self.creator_public_id}'


class TagBlock(models.Model):
    """한 사람이 막은 태그 하나(#988). 그 태그가 붙은 작품은 그 사람의 공개 목록에서 빠진다. 태그는 글자 그대로다."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tag_blocks', verbose_name='막은 사람')
    tag = models.CharField('태그', max_length=20)
    created_at = models.DateTimeField('막은 시각', auto_now_add=True)

    class Meta:
        verbose_name = '막은 태그'
        verbose_name_plural = '막은 태그'
        constraints = [models.UniqueConstraint(fields=['user', 'tag'], name='uq_tag_block')]

    def __str__(self) -> str:
        return f'{self.user} / {self.tag}'


class TokenClient(models.TextChoices):
    """refresh 토큰을 어느 쪽에 어떻게 줬는가(#429)."""

    WEB = 'web', '웹(httpOnly 쿠키)'
    APP = 'app', '앱(응답 본문)'


class IssuedTokenClient(models.Model):
    """
    발급한 refresh 토큰 하나를 웹과 앱 가운데 어디에 줬는지(#429, docs/product/app-refresh.md).

    발급 기록(OutstandingToken)은 simplejwt 의 모델이라 칸을 더할 수 없어 옆에 둔다.
    갱신은 같은 쪽의 길로만 된다. 앱의 토큰을 웹의 쿠키 길로, 웹의 토큰을 앱의 길로 갱신하지 못한다.
    이 기록이 없는 토큰은 이 표를 만들기 전에 발급된 웹의 것이다.
    만료된 발급 기록을 지우면(flushexpiredtokens) 함께 지워진다.
    """

    token = models.OneToOneField(
        'token_blacklist.OutstandingToken',
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='client_record',
        verbose_name='발급한 refresh 토큰',
    )
    client = models.CharField('준 곳', max_length=8, choices=TokenClient.choices)

    class Meta:
        verbose_name = '토큰을 준 곳'
        verbose_name_plural = '토큰을 준 곳'

    def __str__(self) -> str:
        return f'{self.token_id} / {self.get_client_display()}'


class RefreshRotation(models.Model):
    """
    refresh 토큰 하나를 새것으로 바꾼 기록. 옛 토큰, 바꿔 준 토큰(다음 토큰), 처음 바꾼 시각이다.

    바꾼 답을 화면이 받지 못하면(다시 읽기, 탭 닫기, 망이 끊김) 다음 요청에 옛 토큰이 다시 온다.
    폐기된 토큰의 재사용은 탈취로 보아 모든 세션을 끊는데, 이 경우는 탈취가 아니다(accounts/tokens.py 의 lost_answer).
    다음 토큰이 아직 쓰이지 않았고 처음 바꾼 지 잠깐이면 답을 잃은 것으로 보고 새 쌍을 다시 준다.
    그것을 가리려고 둔다. 발급 기록(OutstandingToken)은 simplejwt 의 모델이라 칸을 더할 수 없어 옆에 둔다.

    다시 줄 때 다음 토큰만 바꾸고 처음 바꾼 시각은 그대로 둔다. 되풀이해 유예를 늘리지 못한다.
    만료된 발급 기록을 지우면(flushexpiredtokens) 함께 지워진다.
    """

    token = models.OneToOneField(
        'token_blacklist.OutstandingToken',
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='rotation',
        verbose_name='바꾼 refresh 토큰',
    )
    successor = models.ForeignKey(
        'token_blacklist.OutstandingToken',
        on_delete=models.CASCADE,
        related_name='+',
        verbose_name='바꿔 준 refresh 토큰',
    )
    rotated_at = models.DateTimeField('처음 바꾼 시각')

    class Meta:
        verbose_name = 'refresh 토큰을 바꾼 기록'
        verbose_name_plural = 'refresh 토큰을 바꾼 기록'

    def __str__(self) -> str:
        return f'{self.token_id} → {self.successor_id}'


class ReleasedNickname(models.Model):
    """
    본인이 바꾸면서 버린 닉네임 하나(nicknames.py). 계정을 비울 때(탈퇴, 만 14세 미만)의 이름도 여기 묶는다.
    held_until 까지 다른 사람이 가입하거나 바꾸며 가져가지 못한다.

    옛 이름을 남이 바로 가져가 그 사람인 척하지 못하게 한다. 버린 사람은 그 안에 다시 가져갈 수 있다.
    닉네임마다 한 줄이다. 같은 이름을 다시 버리면 그 줄을 새로 덮는다.
    기간이 지난 줄은 정리 명령(delete_released_nicknames)이 하루 한 번 지운다. 탈퇴한 사람의 옛 이름이 남지 않게 한다.
    """

    nickname = models.CharField('닉네임', max_length=NICKNAME_MAX_LENGTH, unique=True)
    released_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='released_nicknames', verbose_name='버린 사람'
    )
    held_until = models.DateTimeField('묶어 두는 끝', db_index=True)

    class Meta:
        verbose_name = '버린 닉네임'
        verbose_name_plural = '버린 닉네임'

    def __str__(self) -> str:
        return self.nickname


class StepUpWindow(models.Model):
    """
    세션 하나의 본인 확인 창(accounts/step_up.py). 메일 코드로 확인하면 열리고, 민감한 작업을 하면 늘어난다.

    세션은 로그인 한 번에서 이어지는 refresh 토큰의 묶음이다. 토큰의 sid 클레임이 그 이름이다(accounts/tokens.py).
    다른 기기의 확인은 이 기기에 들지 않는다. 세션마다 행이 하나다.
    늘어나도 마지막으로 실제로 확인한 때(verified_at)에서 STEP_UP_CAP 을 넘지 않는다.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='step_up_windows', verbose_name='회원')
    session_id = models.CharField('세션', max_length=64)
    verified_at = models.DateTimeField('마지막으로 확인한 시각')
    expires_at = models.DateTimeField('창이 닫히는 시각')

    class Meta:
        verbose_name = '본인 확인 창'
        verbose_name_plural = '본인 확인 창'
        constraints = [
            models.UniqueConstraint(fields=['user', 'session_id'], name='accounts_stepupwindow_user_session_unique'),
        ]

    def __str__(self) -> str:
        return f'{self.user} / {self.session_id} / {self.expires_at}'
