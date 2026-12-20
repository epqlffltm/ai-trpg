// web/apps/web/src/pages/trpg/room/status/CharacterCards.tsx
// 앉은 사람마다의 캐릭터(C). 이름, 사람, HP, 레벨(#286), 부상, 능력치, 장비(쓰는 쪽이 gearOf 로 넘긴다), 떠난 캐릭터. 나를 맨 앞에 둔다.
// 앉은 사람은 서로의 시트를 본다(서버가 모두에게 준다). 이름 앞에 고른 프리젠의 캐릭터 그림(#983), 없으면 첫 글자.
// 선언을 연속으로 내지 않은 사람은 사람 줄에 그 수와 자리 비움을 붙인다(#1345).

import type { ReactNode } from 'react';
import type { Ruleset, TableMember } from '../../../../api/types';
import type { NameLookup } from '../../../../hooks/usePublicNames';
import { TableAvatar } from '../../portraits/CharacterAvatar';
import { SheetStats } from '../character/SheetStats';
import { HpBar } from './HpBar';
import { LevelBar } from './LevelBar';
import { ResourceBars } from './ResourceBars';
import { awayLabel, injuryName, injuryTiming, meFirst } from './statusView';

type Props = {
  tableId: string;
  members: TableMember[];
  rules: Ruleset;
  myId: string | undefined;
  nameOf: NameLookup;
  /** 카드 안 능력치 아래에 둘 장비(#276). 상태·장비는 내 것에 벗기를, 일행·기록은 모두의 것을 읽기만 한다 */
  gearOf?: (member: TableMember) => ReactNode;
};

export function CharacterCards({ tableId, members, rules, myId, nameOf, gearOf }: Props) {
  return (
    <ul className="plain-list status-cards">
      {meFirst(members, myId).map((member) => (
        <li key={member.user_id} className="status-card">
          <div className="status-card__head">
            <TableAvatar tableId={tableId} portraitId={member.portrait_id} name={member.character?.name ?? ''} enlarge />
            <p className="status-card__name">{member.character?.name ?? '캐릭터를 정하지 않음'}</p>
          </div>
          <p className="hint">
            {nameOf(member.user_id) ?? ''}
            {member.is_host ? ' · 방장' : ''}
            {member.user_id === myId ? ' · 나' : ''}
            <AwayMark member={member} />
          </p>
          {member.sheet ? <SheetDetails member={member} rules={rules} /> : null}
          {member.sheet && gearOf ? gearOf(member) : null}
          {member.fallen.length > 0 ? (
            <p className="hint">떠난 캐릭터: {member.fallen.map((fallen) => fallen.character_name).join(', ')}</p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}

function AwayMark({ member }: { member: TableMember }) {
  const label = awayLabel(member);
  return label ? <span className={member.away ? 'status-card__away' : undefined}> · {label}</span> : null;
}

function SheetDetails({ member, rules }: { member: TableMember; rules: Ruleset }) {
  const sheet = member.sheet;
  if (!sheet) return null;
  return (
    <>
      <HpBar sheet={sheet} rules={rules} />
      <ResourceBars sheet={sheet} />
      <LevelBar sheet={sheet} rules={rules} />
      {sheet.injuries.length > 0 ? (
        <ul className="injuries" aria-label="부상">
          {sheet.injuries.map((injury) => (
            <li key={`${injury.injury}-${injury.round}`}>
              {injuryName(rules, injury.injury)} <span className="hint">({injuryTiming(injury, rules)})</span>
            </li>
          ))}
        </ul>
      ) : null}
      <details className="status-card__abilities">
        <summary>능력치</summary>
        <SheetStats rules={rules} abilities={sheet.abilities} maxHp={null} />
      </details>
    </>
  );
}
