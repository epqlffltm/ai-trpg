// web/apps/web/src/App.tsx
// 경로와 화면을 잇는다. 서비스마다 /trpg, /chat, /story 아래에 둔다(앱은 하나, docs/product/screens.md 의 "프런트 구조").
// 처음 들어오는 화면(첫 화면, 로그인, 가입, 비밀번호)은 바로 가져오고, 나머지는 처음 갈 때 받는다(routing/pages.ts).
// 크레딧을 사는 길(충전, 결제창·카드 등록의 돌아오는 주소)은 앱에서 열지 않는다(payments/WebOnlyPurchase.tsx).

import { Outlet, Route, Routes } from 'react-router';
import { RequireOperator } from './auth/RequireOperator';
import { RequireSession } from './auth/RequireSession';
import { AppLayout } from './layout/AppLayout';
import { HomePage } from './pages/home/HomePage';
import { LoginPage } from './pages/login/LoginPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { ForgotPasswordPage } from './pages/password/ForgotPasswordPage';
import { ResetPasswordPage } from './pages/password/ResetPasswordPage';
import { PlaceholderPage } from './pages/PlaceholderPage';
import { WebOnlyPurchase } from './payments/WebOnlyPurchase';
import { SignupPage } from './pages/signup/SignupPage';
import {
  AttendancePage,
  BestiariesPage,
  BestiaryEditPage,
  BestiaryNewPage,
  CampaignEditPage,
  CampaignNewPage,
  CampaignsPage,
  BoardIndexPage,
  BoardListPage,
  BannersPage,
  BoardSearchPage,
  CardReturnPage,
  CharacterBrowsePage,
  CharacterEditPage,
  CharacterNewPage,
  CharacterPage,
  CharactersPage,
  ChargePage,
  ChargeReturnPage,
  ChatLorebookEditPage,
  ChatLorebookNewPage,
  ChatLorebooksPage,
  ConversationPage,
  ConversationsPage,
  CreatePage,
  CreatorPage,
  GalleryPage,
  GuardianConsentPage,
  GuardianRequestPage,
  GuardianRevokePage,
  GuidePage,
  IdentityPage,
  InquiriesPage,
  LobbyPage,
  LorebookEditPage,
  LorebookNewPage,
  LorebooksPage,
  MessageReportPage,
  MyHeartsPage,
  MyPage,
  MyShortcutsPage,
  NotificationsPage,
  OrderPage,
  OrdersPage,
  PastTablePage,
  PersonaEditPage,
  PersonaNewPage,
  PersonasPage,
  PastTablesPage,
  PostEditPage,
  PostNewPage,
  PostPage,
  ReportsPage,
  RulebookEditPage,
  RulebookNewPage,
  RulebooksPage,
  ScenarioBrowsePage,
  SearchPage,
  ScenarioEditPage,
  ScenarioNewPage,
  ScenarioPage,
  ScenariosPage,
  SettingsPage,
  StoryHomePage,
  StorySessionPage,
  StoryWorldEditPage,
  StoryWorldNewPage,
  StoryWorldPage,
  StoryWorldsStudioPage,
  StudioPage,
  SupportPage,
  TableCreatePage,
  TableRoomPage,
  WalletPage,
  WorldEditPage,
  WorldImportPage,
  WorldNewPage,
  WorldsPage,
} from './routing/pages';

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<HomePage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="signup" element={<SignupPage />} />
        <Route path="password/forgot" element={<ForgotPasswordPage />} />
        {/* 인증 서버의 PASSWORD_RESET_URL 이 가리키는 곳. 바꾸면 그 설정도 바꾼다 */}
        <Route path="reset-password" element={<ResetPasswordPage />} />
        <Route
          path="me"
          element={
            <RequireSession>
              <MyPage />
            </RequireSession>
          }
        />
        {/* 내 페르소나(C4). 주인만 보고 고친다 */}
        <Route
          path="me/personas"
          element={
            <RequireSession>
              <Outlet />
            </RequireSession>
          }
        >
          <Route index element={<PersonasPage />} />
          <Route path="new" element={<PersonaNewPage />} />
          <Route path=":personaId" element={<PersonaEditPage />} />
        </Route>
        {/* 내 단축어(#981). 주인만 보고 고친다 */}
        <Route
          path="me/shortcuts"
          element={
            <RequireSession>
              <MyShortcutsPage />
            </RequireSession>
          }
        />
        {/* 내 관심 작품(#989). 로그인해야 열린다 */}
        <Route
          path="me/hearts"
          element={
            <RequireSession>
              <MyHeartsPage />
            </RequireSession>
          }
        />
        <Route
          path="gallery"
          element={
            <RequireSession>
              <GalleryPage />
            </RequireSession>
          }
        />
        {/* 만들기의 입구. 왼쪽 메뉴 열과 아래 탭 바의 "만들기" */}
        <Route
          path="create"
          element={
            <RequireSession>
              <CreatePage />
            </RequireSession>
          }
        />
        {/* 화면 쪽 설정(A12). 로그인하지 않아도 연다 */}
        <Route path="settings" element={<SettingsPage />} />
        <Route
          path="me/identity"
          element={
            <RequireSession>
              <IdentityPage />
            </RequireSession>
          }
        />
        <Route
          path="me/guardian"
          element={
            <RequireSession>
              <GuardianRequestPage />
            </RequireSession>
          }
        />
        {/* 인증 서버의 GUARDIAN_CONSENT_URL, GUARDIAN_REVOKE_URL 이 가리키는 곳. 보호자는 로그인하지 않는다. 바꾸면 그 설정도 바꾼다 */}
        <Route path="guardian/consent" element={<GuardianConsentPage />} />
        <Route path="guardian/revoke" element={<GuardianRevokePage />} />
        {/* 고객센터. 로그인하지 않아도 연다(로그인이 안 되는 문의가 있다) */}
        <Route path="support" element={<SupportPage />} />
        {/* 이용 가이드. 로그인하지 않아도 연다 */}
        <Route path="guide" element={<GuidePage />} />
        <Route
          path="conversations"
          element={
            <RequireSession>
              <ConversationsPage />
            </RequireSession>
          }
        />
        <Route
          path="notifications"
          element={
            <RequireSession>
              <NotificationsPage />
            </RequireSession>
          }
        />
        <Route
          path="wallet"
          element={
            <RequireSession>
              <WalletPage />
            </RequireSession>
          }
        />
        <Route
          path="wallet/charge"
          element={
            <RequireSession>
              <WebOnlyPurchase>
                <ChargePage />
              </WebOnlyPurchase>
            </RequireSession>
          }
        />
        <Route
          path="wallet/card/return"
          element={
            <RequireSession>
              <WebOnlyPurchase>
                <CardReturnPage />
              </WebOnlyPurchase>
            </RequireSession>
          }
        />
        <Route
          path="wallet/charge/return"
          element={
            <RequireSession>
              <WebOnlyPurchase>
                <ChargeReturnPage />
              </WebOnlyPurchase>
            </RequireSession>
          }
        />
        <Route
          path="wallet/attendance"
          element={
            <RequireSession>
              <AttendancePage />
            </RequireSession>
          }
        />
        <Route
          path="wallet/orders"
          element={
            <RequireSession>
              <OrdersPage />
            </RequireSession>
          }
        />
        <Route
          path="wallet/orders/:orderId"
          element={
            <RequireSession>
              <OrderPage />
            </RequireSession>
          }
        />
        <Route path="trpg">
          <Route index element={<ScenarioBrowsePage />} />
          <Route path="scenarios/:scenarioId" element={<ScenarioPage />} />
          <Route
            path="lobby"
            element={
              <RequireSession>
                <LobbyPage />
              </RequireSession>
            }
          />
          <Route
            path="tables/new"
            element={
              <RequireSession>
                <TableCreatePage />
              </RequireSession>
            }
          />
          <Route
            path="tables/past"
            element={
              <RequireSession>
                <PastTablesPage />
              </RequireSession>
            }
          />
          <Route
            path="tables/past/:tableId"
            element={
              <RequireSession>
                <PastTablePage />
              </RequireSession>
            }
          />
          <Route
            path="tables/:tableId"
            element={
              <RequireSession>
                <TableRoomPage />
              </RequireSession>
            }
          />
          {/* 제작 도구(B9). 모두 만든 사람 자신의 것이라 묶음째 로그인해야 열린다 */}
          <Route
            path="studio"
            element={
              <RequireSession>
                <Outlet />
              </RequireSession>
            }
          >
            <Route index element={<StudioPage />} />
            <Route path="rulebooks" element={<RulebooksPage />} />
            <Route path="rulebooks/new" element={<RulebookNewPage />} />
            <Route path="rulebooks/:rulebookId" element={<RulebookEditPage />} />
            <Route path="worlds" element={<WorldsPage />} />
            <Route path="worlds/new" element={<WorldNewPage />} />
            <Route path="worlds/:worldId" element={<WorldEditPage />} />
            <Route path="lorebooks" element={<LorebooksPage />} />
            <Route path="lorebooks/new" element={<LorebookNewPage />} />
            <Route path="lorebooks/:lorebookId" element={<LorebookEditPage />} />
            <Route path="bestiaries" element={<BestiariesPage />} />
            <Route path="bestiaries/new" element={<BestiaryNewPage />} />
            <Route path="bestiaries/:bestiaryId" element={<BestiaryEditPage />} />
            <Route path="scenarios" element={<ScenariosPage />} />
            <Route path="scenarios/new" element={<ScenarioNewPage />} />
            <Route path="scenarios/:scenarioId" element={<ScenarioEditPage />} />
            <Route path="campaigns" element={<CampaignsPage />} />
            <Route path="campaigns/new" element={<CampaignNewPage />} />
            <Route path="campaigns/:campaignId" element={<CampaignEditPage />} />
          </Route>
          <Route path="*" element={<PlaceholderPage service="TRPG" />} />
        </Route>
        {/* 운영자의 화면(E). 운영자가 아니면 없는 화면이다. /admin/ 은 프록시가 막으므로(인증 서버의 관리 화면) 쓰지 않는다 */}
        <Route
          path="operator"
          element={
            <RequireSession>
              <RequireOperator>
                <Outlet />
              </RequireOperator>
            </RequireSession>
          }
        >
          <Route path="reports" element={<ReportsPage />} />
          <Route path="banners" element={<BannersPage />} />
          <Route path="inquiries" element={<InquiriesPage />} />
          <Route path="reports/messages/:reportId" element={<MessageReportPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
        <Route path="chat">
          {/* 캐릭터 만들기(C6). 모두 만든 사람 자신의 것이라 묶음째 로그인해야 열린다 */}
          <Route
            path="studio/characters"
            element={
              <RequireSession>
                <Outlet />
              </RequireSession>
            }
          >
            <Route index element={<CharactersPage />} />
            <Route path="new" element={<CharacterNewPage />} />
            <Route path=":characterId" element={<CharacterEditPage />} />
          </Route>
          {/* chat 의 로어북. 캐릭터의 로어북 탭이 붙인다. 모두 만든 사람 자신의 것이다 */}
          <Route
            path="studio/lorebooks"
            element={
              <RequireSession>
                <Outlet />
              </RequireSession>
            }
          >
            <Route index element={<ChatLorebooksPage />} />
            <Route path="new" element={<ChatLorebookNewPage />} />
            <Route path=":lorebookId" element={<ChatLorebookEditPage />} />
          </Route>
          {/* 캐릭터 탐색(C1)과 소개(C2). 로그인하지 않아도 열린다(전체이용가만) */}
          <Route index element={<CharacterBrowsePage />} />
          <Route path="characters/:characterId" element={<CharacterPage />} />
          {/* 대화(C3). 내 대화라 로그인해야 열린다 */}
          <Route
            path="conversations/:conversationId"
            element={
              <RequireSession>
                <ConversationPage />
              </RequireSession>
            }
          />
          <Route path="*" element={<PlaceholderPage service="chat" />} />
        </Route>
        {/* story(D). 공개 세계관과 소개(D1)는 로그인하지 않아도 열린다. 세션은 모두 내 것이라 로그인해야 열린다 */}
        <Route path="story">
          <Route index element={<StoryHomePage />} />
          <Route
            path="worlds/import"
            element={
              <RequireSession>
                <RequireOperator>
                  <WorldImportPage />
                </RequireOperator>
              </RequireSession>
            }
          />
          <Route path="worlds/:worldId" element={<StoryWorldPage />} />
          {/* 세계관 만들기(D7). 모두 만든 사람 자신의 것이라 묶음째 로그인해야 열린다. 만들기는 지금 운영자만이다(서버가 막는다) */}
          <Route
            path="studio/worlds"
            element={
              <RequireSession>
                <Outlet />
              </RequireSession>
            }
          >
            <Route index element={<StoryWorldsStudioPage />} />
            <Route path="new" element={<StoryWorldNewPage />} />
            <Route path=":worldId" element={<StoryWorldEditPage />} />
          </Route>
          <Route
            path="sessions/:sessionId"
            element={
              <RequireSession>
                <StorySessionPage />
              </RequireSession>
            }
          />
          <Route path="*" element={<PlaceholderPage service="story" />} />
        </Route>
        {/* 작품 검색 결과(#984). 로그인하지 않아도 열린다(전체이용가만 나온다) */}
        <Route path="search" element={<SearchPage />} />
        {/* 제작자 페이지(#992). 로그인하지 않아도 열린다(전체이용가만 나온다) */}
        <Route path="creators/:publicId" element={<CreatorPage />} />
        {/* 공지·게시판(A11). 읽기는 로그인하지 않아도 열린다. 쓰기와 고치기는 로그인해야 한다 */}
        <Route path="board">
          <Route index element={<BoardIndexPage />} />
          <Route path="search" element={<BoardSearchPage />} />
          <Route path="posts/:postId" element={<PostPage />} />
          <Route
            path="posts/:postId/edit"
            element={
              <RequireSession>
                <PostEditPage />
              </RequireSession>
            }
          />
          <Route path=":slug" element={<BoardListPage />} />
          <Route
            path=":slug/new"
            element={
              <RequireSession>
                <PostNewPage />
              </RequireSession>
            }
          />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
