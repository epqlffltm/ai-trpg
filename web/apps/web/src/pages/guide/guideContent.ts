// web/apps/web/src/pages/guide/guideContent.ts
// 이용 가이드의 글(묶음마다 물음과 답). 화면(GuidePage)은 이 목록을 그리기만 한다. 글을 고칠 때는 여기만 고친다.
// 규칙의 숫자(30일, 7일, 만 14세, 만 19세, 1년)는 서버의 규칙과 같다. 서버의 규칙이 바뀌면 함께 고친다.

export type GuideItem = { question: string; answer: string[] };
export type GuideSection = { id: string; title: string; items: GuideItem[] };

export const GUIDE: GuideSection[] = [
  {
    id: 'start',
    title: '시작하기',
    items: [
      {
        question: '이매망량의 서재에서는 무엇을 하나요?',
        answer: [
          'TRPG: 시나리오를 골라 테이블을 열고, 앉은 사람들이 라운드마다 행동을 적으면 AI 가 진행자(GM)가 되어 이야기를 씁니다.',
          'chat: 캐릭터를 골라 시작 상황을 정하고 1:1 로 대화합니다.',
          'story: 세계관에 들어가 그곳의 인물들과 이야기를 이어 가고 엔딩을 봅니다.',
        ],
      },
      {
        question: '주사위와 HP, 소지품은 AI 가 정하나요?',
        answer: [
          '아니요. 판정, HP, 소지품, 퀘스트는 서버의 규칙이 정합니다. AI 는 그 결과를 이야기로 씁니다. AI 가 이야기 속에서 잘못 말해도 게임의 상태는 바뀌지 않습니다.',
        ],
      },
      {
        question: '직접 만들 수 있나요?',
        answer: ['왼쪽 메뉴의 "만들기"에서 시나리오, 캐릭터, 세계관을 만들고 공개합니다. 공개하기 전에는 나만 봅니다.'],
      },
    ],
  },
  {
    id: 'credits',
    title: '골드와 실버',
    items: [
      {
        question: '골드와 실버는 무엇인가요?',
        answer: [
          '골드는 산 크레딧, 실버는 무료로 받은 크레딧입니다. AI 가 서술하는 값을 냅니다. 게임 안의 돈과는 다릅니다.',
          '받은 실버는 30일 뒤에 사라지고, 프리미엄 서술 모델에는 쓰지 못합니다(프리미엄 모델은 골드로만 냅니다).',
        ],
      },
      {
        question: '충전하려면 무엇이 필요한가요?',
        answer: ['본인인증을 마친 계정만 충전할 수 있습니다. 만 19세 미만은 보호자의 동의를 받은 뒤에 충전합니다.'],
      },
      {
        question: '환불할 수 있나요?',
        answer: ['결제한 지 7일 안이고 그 주문의 골드를 쓰지 않았으면 청약철회(전액 환불)할 수 있습니다. 지갑의 주문 내역에서 합니다.'],
      },
    ],
  },
  {
    id: 'attendance',
    title: '출석',
    items: [
      {
        question: '출석은 어떻게 하나요?',
        answer: [
          '본인인증을 마친 계정이 하루에 한 번 실버를 받습니다. 날짜는 한국 시각 자정에 바뀝니다.',
          '하루라도 빠지면 1일째부터 다시 셉니다. 주기의 마지막 날에는 보물 상자를 엽니다. 상자의 확률은 출석 화면에 공개합니다.',
        ],
      },
    ],
  },
  {
    id: 'account',
    title: '계정',
    items: [
      {
        question: '누가 가입할 수 있나요?',
        answer: ['만 14세 이상이면 가입할 수 있습니다. 본인인증에서 만 14세 미만으로 확인되면 계정을 막습니다.'],
      },
      {
        question: '탈퇴하면 어떻게 되나요?',
        answer: ['탈퇴를 요청하면 7일 뒤에 계정을 지웁니다. 그 안에 다시 로그인하면 취소할 수 있습니다. 남은 골드와 실버는 사라집니다.'],
      },
    ],
  },
  {
    id: 'support',
    title: '문의',
    items: [
      {
        question: '문의는 어디로 하나요?',
        answer: [
          '고객센터에서 보냅니다. 로그인하지 않아도 보낼 수 있습니다(그때는 답 받을 이메일을 적습니다). 운영자가 확인하고 메일로 답합니다.',
          '보낸 문의는 1년 동안 두고, 그 뒤에는 지웁니다.',
        ],
      },
    ],
  },
  {
    id: 'licenses',
    title: '출처와 라이선스',
    items: [
      {
        question: '사이트의 글꼴과 아이콘은 어디서 왔나요?',
        answer: [
          '글꼴: Hanken Grotesk(SIL Open Font License 1.1). 한글은 기기에 깔린 고딕 글꼴로 보입니다.',
          '아이콘: 이 사이트에서 직접 그린 선 그림입니다.',
        ],
      },
      {
        question: '서술에 섞이는 참고 자료는 어디서 왔나요?',
        answer: [
          '참고 자료를 켠 판과 대화에는 미리 넣어 둔 바깥 자료에서 고른 글이 서술에 섞입니다. 게임 중에 웹을 찾지는 않습니다.',
          'D&D SRD 5.1(Wizards of the Coast): CC BY 4.0. 위키백과(한국어판, 영어판) 문서의 도입부: CC BY-SA 4.0.',
          '자료마다의 출처 표시와 위키백과 문서마다의 원문 링크는 이 화면 아래의 "참고 자료의 출처"에 있습니다.',
        ],
      },
      {
        question: '어떤 공개 소프트웨어를 쓰나요?',
        answer: [
          'React, React DOM, React Router, TanStack Query, react-markdown, remark-gfm, 토스페이먼츠 SDK: MIT License.',
          'DOMPurify: Mozilla Public License 2.0 또는 Apache License 2.0.',
        ],
      },
    ],
  },
];
