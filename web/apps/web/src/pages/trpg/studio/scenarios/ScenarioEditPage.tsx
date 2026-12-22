// web/apps/web/src/pages/trpg/studio/scenarios/ScenarioEditPage.tsx
// 시나리오 고치기(B9, /trpg/studio/scenarios/:scenarioId?tab=). 칸의 묶음마다 탭이 있고, 위의 저장 하나가 고친 탭만 차례로 저장한다(F6, WorkspaceSave).
// 탭은 모두 그려 두고 고르지 않은 것을 숨긴다. 다른 탭에 갔다 와도 저장하지 않은 입력이 남는다.
// 옆(좁은 화면에서는 위)에 게시 점검을 늘 둔다. 문제를 누르면 그 탭으로 간다.

import { Notice } from '@ai-trpg/ui';
import { useQuery } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import type { ScenarioDetail } from '../../../../api/types';
import { AssetLoad } from '../AssetLoad';
import { kindText, studioPath } from '../studioKinds';
import { useSavedNotice } from '../useSavedNotice';
import { AchievementsTab } from './AchievementsTab';
import { BasicsTab } from './BasicsTab';
import { ChaptersTab } from './ChaptersTab';
import { CharactersTab } from './CharactersTab';
import { CheckPanel } from './CheckPanel';
import { ItemsTab } from './ItemsTab';
import { ListingTab } from './ListingTab';
import { MapTab } from './MapTab';
import { MonstersTab } from './MonstersTab';
import { NpcsTab } from './NpcsTab';
import { MaterialsTab } from './MaterialsTab';
import { OpeningsTab } from './OpeningsTab';
import { PicturesTab } from './PicturesTab';
import { PublishTab } from './PublishTab';
import { QuestsTab } from './QuestsTab';
import { scenarioQuery } from './scenarioQueries';
import { SCENARIO_TABS, sectionLabel, tabOf, type ScenarioTab } from './scenarioTabs';
import { WorkspaceSaveBar, WorkspaceSaveProvider } from '../../../../components/workspace/WorkspaceSave';

export function ScenarioEditPage() {
  const { scenarioId = '' } = useParams();
  const query = useQuery(scenarioQuery(scenarioId));
  return (
    <main className="page">
      <p>
        <Link to={studioPath('scenarios')}>{kindText('scenarios').title}</Link>
      </p>
      <AssetLoad kind="scenarios" pending={query.isPending} error={query.error} retry={() => void query.refetch()} />
      {query.data ? <EditScenario scenario={query.data} /> : null}
    </main>
  );
}

function EditScenario({ scenario }: { scenario: ScenarioDetail }) {
  const [params, setParams] = useSearchParams();
  const tab = tabOf(params.get('tab'));
  const notice = useSavedNotice();
  const goTo = (next: ScenarioTab) => setParams({ tab: next }, { replace: true });

  return (
    <WorkspaceSaveProvider>
      <div className="workspace-head">
        <h1>{scenario.title}</h1>
        <WorkspaceSaveBar />
      </div>
      {notice.notice ? <Notice>{notice.notice}</Notice> : null}
      <div className="scenario-editor">
        <CheckPanel scenarioId={scenario.id} goTo={goTo} />
        <div className="scenario-editor__main">
          <TabList current={tab} onChange={goTo} />
          {SCENARIO_TABS.map((entry) => (
            <div
              key={entry}
              id={`scenario-panel-${entry}`}
              role="tabpanel"
              aria-labelledby={`scenario-tab-${entry}`}
              hidden={entry !== tab}
              className="scenario-editor__panel"
            >
              {panelOf(entry, scenario, goTo)}
            </div>
          ))}
        </div>
      </div>
    </WorkspaceSaveProvider>
  );
}

function panelOf(tab: ScenarioTab, scenario: ScenarioDetail, goTo: (tab: ScenarioTab) => void): ReactNode {
  if (tab === 'basics') return <BasicsTab scenario={scenario} />;
  if (tab === 'materials') return <MaterialsTab scenario={scenario} />;
  if (tab === 'openings') return <OpeningsTab scenario={scenario} />;
  if (tab === 'characters') return <CharactersTab scenario={scenario} goTo={goTo} />;
  if (tab === 'items') return <ItemsTab scenario={scenario} goTo={goTo} />;
  if (tab === 'npcs') return <NpcsTab scenario={scenario} goTo={goTo} />;
  if (tab === 'map') return <MapTab scenario={scenario} goTo={goTo} />;
  if (tab === 'monsters') return <MonstersTab scenario={scenario} goTo={goTo} />;
  if (tab === 'quests') return <QuestsTab scenario={scenario} goTo={goTo} />;
  if (tab === 'chapters') return <ChaptersTab scenario={scenario} />;
  if (tab === 'achievements') return <AchievementsTab scenario={scenario} />;
  if (tab === 'pictures') return <PicturesTab scenario={scenario} />;
  if (tab === 'listing') return <ListingTab scenario={scenario} />;
  return <PublishTab scenario={scenario} goTo={goTo} />;
}

function TabList({ current, onChange }: { current: ScenarioTab; onChange: (tab: ScenarioTab) => void }) {
  return (
    <div className="scenario-tabs" role="tablist" aria-label="시나리오의 칸">
      {SCENARIO_TABS.map((tab) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={`scenario-tab-${tab}`}
          aria-selected={tab === current}
          aria-controls={`scenario-panel-${tab}`}
          className="scenario-tab"
          onClick={() => onChange(tab)}
        >
          {sectionLabel(tab)}
        </button>
      ))}
    </div>
  );
}
