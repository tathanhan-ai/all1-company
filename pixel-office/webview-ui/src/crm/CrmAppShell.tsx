// typescript ~5.9 / pixel-office/webview-ui/src/crm/CrmAppShell.tsx / Main Enterprise AI CRM Shell
/* eslint-disable react-refresh/only-export-components */
import './crm-theme.css';

import type { ReactNode } from 'react';
import { useCallback, useEffect, useMemo, useState } from 'react';

import type { VnPendingQuestionBatch } from '../hooks/useExtensionMessages.js';
import {
  answerPendingQuestionApi,
  daXongCauHoi,
  fetchFullRoster,
  fetchOverviewData,
  fetchV4State,
} from './crmApi.js';
import type {
  CrmSectionId,
  CrmThemeMode,
  CrmViewLayout,
  ExtendedV4State,
  OverviewApiPayload,
  RosterRoleItem,
} from './crmTypes.js';
import { OnboardingWizard } from './questions/OnboardingWizard.js';
import { QuestionPickerModal } from './questions/QuestionPickerModal.js';
import { ApprovalsCenterView } from './views/ApprovalsCenterView.js';
import { DepartmentsRosterView } from './views/DepartmentsRosterView.js';
import { KnowledgeAndSalesView } from './views/KnowledgeAndSalesView.js';
import { OverviewDashboardView } from './views/OverviewDashboardView.js';
import { ReportsAndFinanceView } from './views/ReportsAndFinanceView.js';
import { TasksAndGoalsView } from './views/TasksAndGoalsView.js';

export interface CrmSectionRenderContext {
  v4State: ExtendedV4State | null;
  overview: OverviewApiPayload | null;
  fullRoster: RosterRoleItem[];
  pendingQuestions: VnPendingQuestionBatch[];
  onRefresh: () => Promise<void>;
  onOpenQuestionModal: () => void;
  onOpenOnboarding: () => void;
  onNotifyCeoCommand: (cmd: string, message?: string) => void;
  onNavigateSection: (section: CrmSectionId) => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
}

export interface CrmAppShellProps {
  activeSection?: CrmSectionId;
  onSectionChange?: (section: CrmSectionId) => void;
  viewLayout: CrmViewLayout;
  onViewLayoutChange: (layout: CrmViewLayout) => void;
  wsPendingQuestions?: VnPendingQuestionBatch[];
  wsResolvedQuestionIds?: ReadonlySet<string>;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
  renderSection?: (section: CrmSectionId, ctx: CrmSectionRenderContext) => ReactNode;
}

/** Mọi câu hỏi không còn chờ chủ: vừa bấm ở trang này, máy chủ báo qua kênh trực tiếp, hay đã trả lời trong chat với CEO. */
export function cauDaDong(
  taiTrang: ReadonlySet<string>,
  trucTiep: ReadonlySet<string> | undefined,
  mayChu: readonly string[] | undefined,
): ReadonlySet<string> {
  if (!trucTiep?.size && !mayChu?.length) return taiTrang;
  return new Set([...taiTrang, ...(trucTiep ?? []), ...(mayChu ?? [])]);
}

export function mergeActivePendingQuestions(
  polledQuestions: readonly VnPendingQuestionBatch[],
  wsQuestions: readonly VnPendingQuestionBatch[],
  resolvedIds: ReadonlySet<string>,
): VnPendingQuestionBatch[] {
  const map = new Map<string, VnPendingQuestionBatch>();
  for (const item of polledQuestions) {
    if (!resolvedIds.has(item.question_id)) {
      map.set(item.question_id, item);
    }
  }
  for (const item of wsQuestions) {
    if (!resolvedIds.has(item.question_id)) {
      map.set(item.question_id, item);
    }
  }
  return [...map.values()];
}

const NAV_ITEMS: ReadonlyArray<{ id: CrmSectionId; label: string; shortCode: string }> = [
  { id: 'overview', label: 'Tổng quan', shortCode: '01' },
  { id: 'departments', label: 'Phòng ban & Nhân sự AI', shortCode: '02' },
  { id: 'tasks', label: 'Giao việc & Bảng việc', shortCode: '03' },
  { id: 'approvals', label: 'Phê duyệt chi tiết', shortCode: '04' },
  { id: 'reports', label: 'Báo cáo & Tài chính/ROI', shortCode: '05' },
  { id: 'knowledge_sales', label: 'Kho Tri thức, Backup & Sale', shortCode: '06' },
];

export function CrmAppShell({
  activeSection: controlledSection,
  onSectionChange,
  viewLayout,
  onViewLayoutChange,
  wsPendingQuestions = [],
  wsResolvedQuestionIds,
  onJumpToAgentDesk,
  renderSection,
}: CrmAppShellProps) {
  const [internalSection, setInternalSection] = useState<CrmSectionId>('overview');
  const activeSection = controlledSection ?? internalSection;
  const setActiveSection = useCallback(
    (next: CrmSectionId) => {
      setInternalSection(next);
      onSectionChange?.(next);
    },
    [onSectionChange],
  );

  const [theme, setTheme] = useState<CrmThemeMode>('light');
  const [v4State, setV4State] = useState<ExtendedV4State | null>(null);
  const [overview, setOverview] = useState<OverviewApiPayload | null>(null);
  const [fullRoster, setFullRoster] = useState<RosterRoleItem[]>([]);
  const [loading, setLoading] = useState(false);

  const [questionModalMinimized, setQuestionModalMinimized] = useState(false);
  const [submittingQuestion, setSubmittingQuestion] = useState(false);
  const [localResolvedIds, setLocalResolvedIds] = useState<ReadonlySet<string>>(new Set());
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [onboardingAutoChecked, setOnboardingAutoChecked] = useState(() => {
    try {
      return typeof sessionStorage !== 'undefined' && sessionStorage.getItem('vn_crm_onboarding_checked') === '1';
    } catch {
      return false;
    }
  });

  const [ceoCommandNotice, setCeoCommandNotice] = useState<{
    cmd: string;
    message: string;
    copied: boolean;
  } | null>(null);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    const [nextV4, nextOverview, nextRoster] = await Promise.all([
      fetchV4State(),
      fetchOverviewData(),
      fetchFullRoster(),
    ]);
    if (nextV4) setV4State(nextV4);
    if (nextOverview) setOverview(nextOverview);
    if (nextRoster.length > 0) setFullRoster(nextRoster);
    setLoading(false);
  }, []);

  useEffect(() => {
    void refreshAll();
    const timer = setInterval(() => {
      void refreshAll();
    }, 8000);
    return () => clearInterval(timer);
  }, [refreshAll]);

  // Auto-open OnboardingWizard on very first visit if step 1 is still pending
  useEffect(() => {
    if (onboardingAutoChecked || !v4State?.onboarding) return;
    setOnboardingAutoChecked(true);
    try {
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.setItem('vn_crm_onboarding_checked', '1');
      }
    } catch {
      // ignore storage errors
    }
    const step1 = v4State.onboarding.find((s) => s.step_number === 1);
    if (step1 && step1.status === 'pending') {
      setShowOnboarding(true);
    }
  }, [onboardingAutoChecked, v4State]);

  const combinedResolvedIds = useMemo(
    () => cauDaDong(localResolvedIds, wsResolvedQuestionIds, v4State?.closed_question_ids),
    [localResolvedIds, wsResolvedQuestionIds, v4State?.closed_question_ids],
  );

  const mergedPendingQuestions = useMemo(
    () =>
      mergeActivePendingQuestions(
        v4State?.pending_questions ?? [],
        wsPendingQuestions,
        combinedResolvedIds,
      ),
    [v4State?.pending_questions, wsPendingQuestions, combinedResolvedIds],
  );

  // Un-minimize modal automatically when a brand-new question arrives
  const headQuestionId = mergedPendingQuestions[0]?.question_id ?? null;
  useEffect(() => {
    if (headQuestionId) {
      setQuestionModalMinimized(false);
    }
  }, [headQuestionId]);

  const handleAnswerQuestion = async (
    questionId: string,
    action: 'answer' | 'delegate_to_claude' | 'claude_tu_quyet' | 'skip',
    answers: Record<string, string>,
  ) => {
    setSubmittingQuestion(true);
    try {
      if (daXongCauHoi(await answerPendingQuestionApi(questionId, action, answers))) {
        setLocalResolvedIds((prev) => (prev.has(questionId) ? prev : new Set(prev).add(questionId)));
      }
    } finally {
      setSubmittingQuestion(false);
      await refreshAll();
    }
  };

  const notifyCeoCommand = useCallback((cmd: string, message = 'Đã gửi thông báo qua kênh Claude Channel') => {
    if (!cmd) return;
    setCeoCommandNotice({ cmd, message, copied: false });
  }, []);

  const copyCeoCommand = async () => {
    if (!ceoCommandNotice) return;
    try {
      await navigator.clipboard.writeText(ceoCommandNotice.cmd);
      setCeoCommandNotice({ ...ceoCommandNotice, copied: true });
    } catch {
      // Ignore clipboard permission errors in non-secure test contexts
    }
  };

  const pendingDecisionsCount = v4State?.pending_decisions_count ?? 0;
  const openTasksCount = (v4State?.tasks ?? []).filter((t) => t.status !== 'done').length;
  const activeRolesCount =
    fullRoster.filter((r) => r.active).length || (v4State?.roster ?? []).length;

  const ctx: CrmSectionRenderContext = {
    v4State,
    overview,
    fullRoster: fullRoster.length > 0 ? fullRoster : (v4State?.roster ?? []),
    pendingQuestions: mergedPendingQuestions,
    onRefresh: refreshAll,
    onOpenQuestionModal: () => setQuestionModalMinimized(false),
    onOpenOnboarding: () => setShowOnboarding(true),
    onNotifyCeoCommand: notifyCeoCommand,
    onNavigateSection: setActiveSection,
    onJumpToAgentDesk,
  };

  const activeHeadQuestion =
    !showOnboarding && !questionModalMinimized && mergedPendingQuestions.length > 0
      ? mergedPendingQuestions[0]
      : null;

  return (
    <div className="vn-crm-root" data-crm-theme={theme} data-testid="crm-app-shell">
      <aside className="crm-sidebar">
        <div className="crm-brand-box">
          <div className="crm-brand-title">VanPhongAI CRM</div>
          <div className="crm-brand-sub">Điều hành Doanh nghiệp Nhân sự AI</div>
        </div>

        {NAV_ITEMS.map((item) => {
          let badgeCount = 0;
          let badgeTone: 'primary' | 'warning' | 'danger' = 'primary';
          if (item.id === 'departments') badgeCount = activeRolesCount;
          if (item.id === 'tasks') badgeCount = openTasksCount;
          if (item.id === 'approvals') {
            badgeCount = pendingDecisionsCount;
            badgeTone = 'danger';
          }
          return (
            <button
              key={item.id}
              type="button"
              className="crm-nav-item"
              data-active={activeSection === item.id ? 'true' : 'false'}
              data-testid={`crm-nav-${item.id}`}
              onClick={() => setActiveSection(item.id)}
            >
              <span className="crm-nav-label">
                <span className="crm-badge">{item.shortCode}</span>
                <span>{item.label}</span>
              </span>
              {badgeCount > 0 ? (
                <span className="crm-badge" data-tone={badgeTone}>
                  {badgeCount}
                </span>
              ) : null}
            </button>
          );
        })}

        <div style={{ marginTop: 'auto', paddingTop: 14, borderTop: '1px solid var(--crm-border)' }}>
          <button
            type="button"
            className="crm-btn"
            style={{ width: '100%' }}
            onClick={() => setShowOnboarding(true)}
          >
            Bộ câu hỏi Khởi tạo
          </button>
        </div>
      </aside>

      <div className="crm-workspace">
        <header className="crm-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, whiteSpace: 'nowrap' }}>
            <strong>Quản trị Doanh nghiệp AI</strong>
            <span className="crm-badge" data-tone="success">
              Claude Cowork
            </span>
            {loading ? <span className="crm-badge">Đang đồng bộ...</span> : null}
          </div>

          <div className="crm-header-actions">
            {mergedPendingQuestions.length > 0 ? (
              <button
                type="button"
                className="crm-btn crm-btn-sm"
                data-variant="primary"
                data-testid="crm-pending-questions-btn"
                onClick={() => setQuestionModalMinimized(false)}
              >
                Câu hỏi AI chờ trả lời ({mergedPendingQuestions.length})
              </button>
            ) : null}

            {pendingDecisionsCount > 0 ? (
              <button
                type="button"
                className="crm-btn crm-btn-sm"
                data-variant="danger"
                onClick={() => setActiveSection('approvals')}
              >
                Làn Đỏ chờ duyệt ({pendingDecisionsCount})
              </button>
            ) : null}

            <div className="crm-segmented" role="group" aria-label="Chế độ hiển thị không gian">
              <button
                type="button"
                className="crm-segmented-btn"
                data-active={viewLayout === 'crm' ? 'true' : 'false'}
                data-testid="crm-layout-pure-btn"
                onClick={() => onViewLayoutChange('crm')}
              >
                CRM thuần
              </button>
              <button
                type="button"
                className="crm-segmented-btn"
                data-active={viewLayout === 'crm_pip' ? 'true' : 'false'}
                data-testid="crm-layout-pip-btn"
                onClick={() => onViewLayoutChange('crm_pip')}
              >
                Mini PiP 2D/3D
              </button>
              <button
                type="button"
                className="crm-segmented-btn"
                data-active={viewLayout === 'spatial' ? 'true' : 'false'}
                data-testid="crm-layout-spatial-btn"
                onClick={() => onViewLayoutChange('spatial')}
              >
                Văn phòng 2D/3D
              </button>
            </div>

            <button
              type="button"
              className="crm-btn crm-btn-sm"
              onClick={() => setTheme((t) => (t === 'light' ? 'dark' : 'light'))}
            >
              {theme === 'light' ? 'Giao diện Tối' : 'Giao diện Sáng'}
            </button>

            <button type="button" className="crm-btn crm-btn-sm" onClick={() => void refreshAll()}>
              Làm mới
            </button>
          </div>
        </header>

        <main className="crm-main">
          {ceoCommandNotice ? (
            <div className="crm-banner" data-testid="crm-ceo-channel-banner">
              <div>
                <strong>{ceoCommandNotice.message}</strong>
                <div style={{ fontSize: 12.5, opacity: 0.85 }}>{ceoCommandNotice.cmd}</div>
              </div>
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  type="button"
                  className="crm-btn crm-btn-sm"
                  data-variant="primary"
                  onClick={() => void copyCeoCommand()}
                >
                  {ceoCommandNotice.copied ? 'Đã sao chép!' : 'Sao chép lệnh báo ＠[CEO]'}
                </button>
                <button
                  type="button"
                  className="crm-btn crm-btn-sm"
                  onClick={() => setCeoCommandNotice(null)}
                >
                  Đóng
                </button>
              </div>
            </div>
          ) : null}

          {renderSection ? (
            renderSection(activeSection, ctx)
          ) : activeSection === 'overview' ? (
            <OverviewDashboardView ctx={ctx} />
          ) : activeSection === 'departments' ? (
            <DepartmentsRosterView ctx={ctx} />
          ) : activeSection === 'tasks' ? (
            <TasksAndGoalsView ctx={ctx} />
          ) : activeSection === 'approvals' ? (
            <ApprovalsCenterView ctx={ctx} />
          ) : activeSection === 'reports' ? (
            <ReportsAndFinanceView ctx={ctx} />
          ) : (
            <KnowledgeAndSalesView ctx={ctx} />
          )}
        </main>
      </div>

      {activeHeadQuestion ? (
        <QuestionPickerModal
          questionBatch={activeHeadQuestion}
          submitting={submittingQuestion}
          onSubmitAnswer={(qid, act, ans) => void handleAnswerQuestion(qid, act, ans)}
          onDelegateToClaude={(qid) => void handleAnswerQuestion(qid, 'delegate_to_claude', {})}
          onClose={() => setQuestionModalMinimized(true)}
        />
      ) : null}

      {showOnboarding ? (
        <OnboardingWizard
          onComplete={(cmd) => {
            setShowOnboarding(false);
            if (cmd) {
              notifyCeoCommand(cmd, 'Đã lưu Hồ sơ Thương hiệu & Đội hình AI');
            }
            void refreshAll();
          }}
          onSkip={() => setShowOnboarding(false)}
        />
      ) : null}
    </div>
  );
}
