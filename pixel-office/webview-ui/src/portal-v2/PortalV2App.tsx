/* eslint-disable react-refresh/only-export-components */
// typescript ~5.9 / src/portal-v2/PortalV2App.tsx / Main Enterprise AI CRM v2 Shell (shadcn-admin + paperclip + kaneo)
import './styles/portal-v2.css';

import {
  answerPendingQuestionApi,
  fetchBackupHubStatus,
  fetchFullRoster,
  fetchOverviewData,
  fetchSkillProposalsApi,
  fetchSkillsCatalogApi,
  fetchV4State,
  fetchWorkflowRetrospective,
  fetchWorkspacesApi,
  resolveWikiContentState,
  type SkillCatalogItem,
  type SkillOverlayProposalItem,
  switchWorkspaceApi,
} from '@v2/api/portalApi.js';
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { DesktopWaitBanner } from '@v2/components/decisions/DesktopWaitBanner.js';
import type { WorkspaceSummaryItem } from '@v2/components/layout/CompanySwitcher.js';
import { CreateCompanyModal } from '@v2/components/layout/CreateCompanyModal.js';
import { MobileBottomNav } from '@v2/components/layout/MobileBottomNav.js';
import { PortalHeader } from '@v2/components/layout/PortalHeader.js';
import { PortalSidebar } from '@v2/components/layout/PortalSidebar.js';
import { OnboardingModalV2 } from '@v2/components/onboarding/OnboardingModalV2.js';
import { TeamOpenBanner } from '@v2/components/org-chart/TeamOpenBanner.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { SidebarInset, SidebarProvider } from '@v2/components/ui/sidebar.js';
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import { cauHoiBatLen, hienKhoiTao } from '@v2/features/chu/cauHoiChu.js';
import { ChuHomePage } from '@v2/features/chu/ChuHomePage.js';
import { FinanceReportsPage } from '@v2/features/finance/FinanceReportsPage.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import { OverviewPage } from '@v2/features/overview/OverviewPage.js';
import { TasksPage } from '@v2/features/tasks/TasksPage.js';
import { WorkforcePage } from '@v2/features/workforce/WorkforcePage.js';
import {
  classifyViewportTier,
  resolveAutoSidebarOpen,
  useAdaptiveViewport,
  type ViewportTier,
} from '@v2/hooks/useAdaptiveViewport.js';
import { sectionForView, viewFromSection } from '@v2/lib/portalNav.js';
import { cn } from '@v2/lib/utils.js';
import { Copy, Network, X } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { mergeActivePendingQuestions } from '../crm/CrmAppShell.js';
import type {
  BackupHubStatusPayload,
  CrmSectionId,
  CrmThemeMode,
  CrmViewLayout,
  ExtendedV4State,
  OverviewApiPayload,
  RosterRoleItem,
  WorkflowRetrospectivePayload,
} from '../crm/crmTypes.js';
import type { VnPendingQuestionBatch } from '../hooks/useExtensionMessages.js';

export interface VnChoreographyPulse {
  seq: number;
  eventType?: string;
  fromSlug?: string | null;
  toSlug?: string | null;
}

export function resolveChoreographyPulseSlug(
  pulse: VnChoreographyPulse | null | undefined,
): string | null {
  if (!pulse) return null;
  const toCandidate = (pulse.toSlug ?? '').trim().toLowerCase();
  if (toCandidate && toCandidate !== 'ceo' && toCandidate !== 'chief-of-staff') {
    return toCandidate;
  }
  const fromCandidate = (pulse.fromSlug ?? '').trim().toLowerCase();
  if (fromCandidate && fromCandidate !== 'ceo' && fromCandidate !== 'chief-of-staff') {
    return fromCandidate;
  }
  return null;
}

export function resolvePortalVersion(search: string): 'v1' | 'v2' {
  const params = new URLSearchParams(search.startsWith('?') ? search : `?${search}`);
  return params.get('ui')?.trim().toLowerCase() === 'v1' ? 'v1' : 'v2';
}

export interface PortalV2Context {
  v4State: ExtendedV4State | null;
  overview: OverviewApiPayload | null;
  fullRoster: RosterRoleItem[];
  skillsCatalog: SkillCatalogItem[];
  skillProposals?: SkillOverlayProposalItem[];
  selectedKnowledgePath?: string | null;
  workspaces: WorkspaceSummaryItem[];
  activeCompanySlug: string;
  pendingQuestions: VnPendingQuestionBatch[];
  backupStatus: BackupHubStatusPayload | null;
  retrospective: WorkflowRetrospectivePayload | null;
  dispatchedSlugs?: ReadonlySet<string> | null;
  dispatchPulseSeq?: number;
  onRefresh: () => Promise<void>;
  onNotifyCeoCommand: (cmd: string, message?: string) => void;
  onNavigateSection: (section: CrmSectionId) => void;
  onOpenSkillDoc?: (skillSlug: string) => void;
  onOpenWikiDoc?: (pageName: string) => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
  onAnswerQuestion: (
    questionId: string,
    action: 'answer' | 'delegate_to_claude' | 'claude_tu_quyet' | 'skip',
    answers: Record<string, string>,
  ) => Promise<void>;
}

export interface PortalV2AppProps {
  activeSection?: CrmSectionId;
  onSectionChange?: (section: CrmSectionId) => void;
  theme?: CrmThemeMode;
  onThemeChange?: (next: CrmThemeMode) => void;
  viewLayout: CrmViewLayout;
  onViewLayoutChange: (layout: CrmViewLayout) => void;
  wsPendingQuestions?: VnPendingQuestionBatch[];
  wsResolvedQuestionIds?: ReadonlySet<string>;
  wsChoreographyPulse?: VnChoreographyPulse | null;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
}

const SECTION_TITLES: Record<CrmSectionId, string> = {
  chu: 'Trang chính',
  overview: 'Tổng quan Điều hành Doanh nghiệp AI',
  departments: 'Phòng ban, Sơ đồ Cây AI & Kho Module/Skill',
  tasks: 'Giao Mục tiêu 6 Dòng & Bảng Việc Kanban',
  approvals: 'Trung tâm Quyết định Claude Cowork & Phê duyệt Làn Đỏ',
  reports: 'Báo cáo 21:00, Đối soát SePay & Hiệu suất ROI',
  knowledge_sales: 'Kho 13 Wiki, Sao lưu Bộ não & Chốt Sale BANT',
};

export function PortalV2App({
  activeSection: controlledSection,
  onSectionChange,
  theme: controlledTheme,
  onThemeChange,
  viewLayout,
  onViewLayoutChange,
  wsPendingQuestions = [],
  wsResolvedQuestionIds,
  wsChoreographyPulse = null,
  onJumpToAgentDesk,
}: PortalV2AppProps) {
  const [internalSection, setInternalSection] = useState<CrmSectionId>('chu');
  const activeSection = controlledSection ?? internalSection;
  const mainScrollRef = useRef<HTMLElement | null>(null);
  const setActiveSection = useCallback(
    (next: CrmSectionId) => {
      setInternalSection(next);
      onSectionChange?.(next);
    },
    [onSectionChange],
  );

  useEffect(() => {
    if (mainScrollRef.current) {
      mainScrollRef.current.scrollTop = 0;
    }
  }, [activeSection]);

  const [internalTheme, setInternalTheme] = useState<CrmThemeMode>(() => {
    try {
      const saved =
        typeof window !== 'undefined' && typeof window.localStorage?.getItem === 'function'
          ? window.localStorage.getItem('vn_v2_theme')
          : null;
      return saved === 'dark' ? 'dark' : 'light';
    } catch {
      return 'light';
    }
  });
  const theme = controlledTheme ?? internalTheme;
  const setTheme = useCallback(
    (next: CrmThemeMode) => {
      setInternalTheme(next);
      onThemeChange?.(next);
    },
    [onThemeChange],
  );
  const [commandOpen, setCommandOpen] = useState(false);

  const viewport = useAdaptiveViewport();
  const effectiveCrmWidth =
    viewLayout === 'crm_pip' && viewport.width >= 1024
      ? Math.round(viewport.width * 0.62)
      : viewport.width;
  const effectiveCrmTier = classifyViewportTier(effectiveCrmWidth);
  const [sidebarManualOverride, setSidebarManualOverride] = useState<boolean | null>(null);
  const prevTierRef = useRef<ViewportTier>(effectiveCrmTier);
  useEffect(() => {
    if (prevTierRef.current !== effectiveCrmTier) {
      prevTierRef.current = effectiveCrmTier;
      setSidebarManualOverride(null);
    }
  }, [effectiveCrmTier]);
  const sidebarOpen = resolveAutoSidebarOpen(effectiveCrmTier, sidebarManualOverride);

  const [v4State, setV4State] = useState<ExtendedV4State | null>(null);
  const [overview, setOverview] = useState<OverviewApiPayload | null>(null);
  const [fullRoster, setFullRoster] = useState<RosterRoleItem[]>([]);
  const [skillsCatalog, setSkillsCatalog] = useState<SkillCatalogItem[]>([]);
  const [skillProposals, setSkillProposals] = useState<SkillOverlayProposalItem[]>([]);
  const [selectedKnowledgePath, setSelectedKnowledgePath] = useState<string | null>(null);
  const [workspaces, setWorkspaces] = useState<WorkspaceSummaryItem[]>([]);
  const [activeCompanySlug, setActiveCompanySlug] = useState('vanphong-ai');
  const [backupStatus, setBackupStatus] = useState<BackupHubStatusPayload | null>(null);
  const [retrospective, setRetrospective] = useState<WorkflowRetrospectivePayload | null>(null);

  const [loading, setLoading] = useState(false);
  const [switchingCompany, setSwitchingCompany] = useState(false);
  const [submittingQuestion, setSubmittingQuestion] = useState(false);
  const [questionModalMinimized, setQuestionModalMinimized] = useState(false);
  const [localResolvedIds, setLocalResolvedIds] = useState<ReadonlySet<string>>(new Set());
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [showCreateCompany, setShowCreateCompany] = useState(false);
  const [onboardingAutoChecked, setOnboardingAutoChecked] = useState(() => {
    try {
      return (
        typeof sessionStorage !== 'undefined' &&
        sessionStorage.getItem('vn_crm_onboarding_checked') === '1'
      );
    } catch {
      return false;
    }
  });

  const [ceoCommandNotice, setCeoCommandNotice] = useState<{
    cmd: string;
    message: string;
    copied: boolean;
    link?: { href: string; label: string };
  } | null>(null);

  const seenTaskCodesRef = useRef<Set<string> | null>(null);
  const lastDispatchedSlugsRef = useRef<Set<string>>(new Set());
  const dispatchTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [dispatchedSlugs, setDispatchedSlugs] = useState<ReadonlySet<string> | null>(null);
  const [dispatchPulseSeq, setDispatchPulseSeq] = useState(0);

  const triggerDispatchBurst = useCallback((explicitSlugs?: ReadonlySet<string>) => {
    const candidate =
      explicitSlugs && explicitSlugs.size > 0 ? explicitSlugs : lastDispatchedSlugsRef.current;
    if (candidate.size === 0) return;
    if (dispatchTimerRef.current) clearTimeout(dispatchTimerRef.current);
    setDispatchedSlugs(new Set(candidate));
    setDispatchPulseSeq((n) => n + 1);
    dispatchTimerRef.current = setTimeout(() => {
      setDispatchedSlugs(null);
    }, 4800);
  }, []);

  useEffect(() => {
    return () => {
      if (dispatchTimerRef.current) clearTimeout(dispatchTimerRef.current);
    };
  }, []);

  // Sync html & body attributes so desktop high-density root scale & Radix Portals inherit v2 tokens
  useEffect(() => {
    if (typeof document === 'undefined') return;
    document.documentElement.setAttribute('data-vn-v2', 'true');
    document.body.setAttribute('data-vn-v2', 'true');
    document.body.setAttribute('data-vn-v2-theme', theme);
    try {
      if (typeof window !== 'undefined' && typeof window.localStorage?.setItem === 'function') {
        window.localStorage.setItem('vn_v2_theme', theme);
      }
    } catch {
      // ignore storage errors
    }
    return () => {
      document.documentElement.removeAttribute('data-vn-v2');
      document.body.removeAttribute('data-vn-v2');
      document.body.removeAttribute('data-vn-v2-theme');
    };
  }, [theme]);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    try {
      const [nextV4, nextOv, nextRoster, nextSkills, nextSkillProps, nextWs, nextBackup, nextRetro] =
        await Promise.all([
          fetchV4State(),
          fetchOverviewData(),
          fetchFullRoster(),
          fetchSkillsCatalogApi(),
          fetchSkillProposalsApi('pending'),
          fetchWorkspacesApi(),
          fetchBackupHubStatus(),
          fetchWorkflowRetrospective(),
        ]);
      if (nextV4) {
        if (seenTaskCodesRef.current === null) {
          seenTaskCodesRef.current = new Set(nextV4.tasks.map((t) => t.task_code));
        } else {
          const freshSlugs = new Set<string>();
          for (const t of nextV4.tasks) {
            if (!seenTaskCodesRef.current.has(t.task_code)) {
              seenTaskCodesRef.current.add(t.task_code);
              const slug = (t.assignee_slug ?? '').trim().toLowerCase();
              if (
                slug &&
                slug !== 'ceo' &&
                slug !== 'chief-of-staff' &&
                t.status !== 'done' &&
                t.status !== 'cancelled'
              ) {
                freshSlugs.add(slug);
              }
            }
          }
          if (freshSlugs.size > 0) {
            lastDispatchedSlugsRef.current = freshSlugs;
            triggerDispatchBurst(freshSlugs);
          }
        }
        setV4State(nextV4);
      }
      if (nextOv) setOverview(nextOv);
      if (nextRoster.length > 0) setFullRoster(nextRoster);
      if (nextSkills.length > 0) setSkillsCatalog(nextSkills);
      setSkillProposals(nextSkillProps);
      if (nextWs) {
        setWorkspaces(nextWs.workspaces);
        setActiveCompanySlug(nextWs.active_company);
      }
      if (nextBackup) setBackupStatus(nextBackup);
      if (nextRetro) setRetrospective(nextRetro);
    } finally {
      setLoading(false);
    }
  }, [triggerDispatchBurst]);

  useEffect(() => {
    void refreshAll();
    const timer = setInterval(() => {
      void refreshAll();
    }, 8000);
    return () => clearInterval(timer);
  }, [refreshAll]);

  const lastChoreoSeqRef = useRef<number>(0);
  useEffect(() => {
    if (!wsChoreographyPulse || wsChoreographyPulse.seq === lastChoreoSeqRef.current) {
      return;
    }
    lastChoreoSeqRef.current = wsChoreographyPulse.seq;
    const pulseSlug = resolveChoreographyPulseSlug(wsChoreographyPulse);
    if (pulseSlug) {
      lastDispatchedSlugsRef.current = new Set([pulseSlug]);
      triggerDispatchBurst(new Set([pulseSlug]));
    }
    void refreshAll();
  }, [wsChoreographyPulse, triggerDispatchBurst, refreshAll]);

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

  const combinedResolvedIds = useMemo(() => {
    if (!wsResolvedQuestionIds || wsResolvedQuestionIds.size === 0) {
      return localResolvedIds;
    }
    const next = new Set(localResolvedIds);
    for (const id of wsResolvedQuestionIds) {
      next.add(id);
    }
    return next;
  }, [localResolvedIds, wsResolvedQuestionIds]);

  const mergedPendingQuestions = useMemo(
    () =>
      mergeActivePendingQuestions(
        v4State?.pending_questions ?? [],
        wsPendingQuestions,
        combinedResolvedIds,
      ),
    [v4State?.pending_questions, wsPendingQuestions, combinedResolvedIds],
  );

  const headQuestionId = mergedPendingQuestions[0]?.question_id ?? null;
  useEffect(() => {
    if (headQuestionId) {
      setQuestionModalMinimized(false);
    }
  }, [headQuestionId]);

  const handleAnswerQuestion = useCallback(
    async (
      questionId: string,
      action: 'answer' | 'delegate_to_claude' | 'claude_tu_quyet' | 'skip',
      answers: Record<string, string>,
    ) => {
      setSubmittingQuestion(true);
      try {
        await answerPendingQuestionApi(questionId, action, answers);
      } finally {
        setLocalResolvedIds((prev) =>
          prev.has(questionId) ? prev : new Set(prev).add(questionId),
        );
        setSubmittingQuestion(false);
        await refreshAll();
      }
    },
    [refreshAll],
  );

  const handleSwitchCompany = useCallback(
    async (slug: string) => {
      setSwitchingCompany(true);
      try {
        const res = await switchWorkspaceApi(slug);
        if (res.ok) {
          seenTaskCodesRef.current = null;
          lastDispatchedSlugsRef.current = new Set();
          setDispatchedSlugs(null);
          setActiveCompanySlug(slug);
          await refreshAll();
        }
      } finally {
        setSwitchingCompany(false);
      }
    },
    [refreshAll],
  );

  const notifyCeoCommand = useCallback(
    (cmd: string, message = 'Đã gửi thông báo qua kênh Claude Channel') => {
      if (!cmd) return;
      setCeoCommandNotice({ cmd, message, copied: false });
    },
    [],
  );

  const copyCeoCommand = async () => {
    if (!ceoCommandNotice) return;
    try {
      await navigator.clipboard.writeText(ceoCommandNotice.cmd);
      setCeoCommandNotice({ ...ceoCommandNotice, copied: true });
    } catch {
      // ignore clipboard errors
    }
  };

  const handleOpenSkillDoc = useCallback(
    (skillSlug: string) => {
      setSelectedKnowledgePath(`.claude/skills/${skillSlug}/SKILL.md`);
      setActiveSection('knowledge_sales');
    },
    [setActiveSection],
  );

  const handleOpenWikiDoc = useCallback(
    (pageName: string) => {
      const clean = pageName.startsWith('wiki/') ? pageName : `wiki/${pageName}`;
      setSelectedKnowledgePath(clean);
      setActiveSection('knowledge_sales');
    },
    [setActiveSection],
  );

  const effectiveRoster = fullRoster.length > 0 ? fullRoster : (v4State?.roster ?? []);
  const activeRolesCount = effectiveRoster.filter((r) => r.active !== false).length;
  const openTasksCount = (v4State?.tasks ?? []).filter((t) => t.status !== 'done').length;
  const pendingDecisionsCount = v4State?.pending_decisions_count ?? 0;
  const pendingWikiReviewCount = useMemo(
    () =>
      (v4State?.wiki_status ?? []).filter((w) => resolveWikiContentState(w) === 'pending_review')
        .length,
    [v4State?.wiki_status],
  );

  const ctx: PortalV2Context = {
    v4State,
    overview,
    fullRoster: effectiveRoster,
    skillsCatalog,
    skillProposals,
    selectedKnowledgePath,
    workspaces,
    activeCompanySlug,
    pendingQuestions: mergedPendingQuestions,
    backupStatus,
    retrospective,
    dispatchedSlugs,
    dispatchPulseSeq,
    onRefresh: refreshAll,
    onNotifyCeoCommand: notifyCeoCommand,
    onNavigateSection: setActiveSection,
    onOpenSkillDoc: handleOpenSkillDoc,
    onOpenWikiDoc: handleOpenWikiDoc,
    onJumpToAgentDesk,
    onAnswerQuestion: handleAnswerQuestion,
  };

  const activeHeadQuestion = cauHoiBatLen(
    activeSection,
    showOnboarding,
    questionModalMinimized,
    mergedPendingQuestions,
  );

  return (
    <div
      className={cn(
        'vn-v2-portal relative flex h-full w-full transform-[translateZ(0)] overflow-hidden bg-background text-foreground',
        theme === 'dark' && 'dark',
      )}
      data-testid="crm-app-shell"
    >
      {activeSection === 'chu' ? (
        // Trang chủ shop đứng một mình: không đầu trang, thanh bên hay dải thông báo của cổng điều hành.
        <main ref={mainScrollRef} className="@container/main h-full min-h-0 w-full flex-1 overflow-y-auto">
          <ChuHomePage ctx={ctx} />
        </main>
      ) : (
        <SidebarProvider
          open={sidebarOpen}
          onOpenChange={(nextOpen) => setSidebarManualOverride(nextOpen)}
          className="h-full min-h-0 w-full"
        >
          <PortalSidebar
            activeView={viewFromSection(activeSection)}
            onNavigate={(view) => setActiveSection(sectionForView(view))}
            onNewIssue={() => setActiveSection('tasks')}
            onOpenCommand={() => setCommandOpen(true)}
            viewLayout={viewLayout}
            onViewLayoutChange={onViewLayoutChange}
            onOpenOnboarding={() => setShowOnboarding(true)}
            onOpenCreateCompany={() => setShowCreateCompany(true)}
            workspaces={workspaces}
            activeCompanySlug={activeCompanySlug}
            switchingCompany={switchingCompany}
            onSwitchCompany={(slug) => void handleSwitchCompany(slug)}
            roster={fullRoster}
            projects={(v4State?.tasks ?? []).filter((t) => t.ticket_type === 'phong')}
            onboarding={v4State?.onboarding}
            chatThreads={{}}
            onAddAgent={() => setActiveSection('departments')}
            onAddProject={() => setActiveSection('tasks')}
            badges={{
              inboxCount:
                pendingDecisionsCount + pendingWikiReviewCount + mergedPendingQuestions.length,
              openTasksCount,
            }}
          />

          <SidebarInset className="flex h-full min-h-0 flex-1 flex-col overflow-hidden">
            <PortalHeader
              sectionTitle={SECTION_TITLES[activeSection]}
              viewLayout={viewLayout}
              onViewLayoutChange={onViewLayoutChange}
              theme={theme}
              onToggleTheme={() => setTheme(theme === 'light' ? 'dark' : 'light')}
              loading={loading}
              onRefresh={() => void refreshAll()}
              pendingQuestionsCount={mergedPendingQuestions.length}
              onOpenQuestionModal={() => setQuestionModalMinimized(false)}
              pendingDecisionsCount={pendingDecisionsCount + pendingWikiReviewCount}
              onOpenApprovals={() => setActiveSection('approvals')}
              commandOpen={commandOpen}
              onCommandOpenChange={setCommandOpen}
              roster={effectiveRoster}
              tasks={v4State?.tasks ?? []}
              wikiPages={v4State?.wiki_status ?? []}
              onNavigateSection={setActiveSection}
              onJumpToAgentDesk={onJumpToAgentDesk}
            />

            <main
              ref={mainScrollRef}
              className="@container/main flex-1 overflow-y-auto p-3.5 pb-20 sm:px-5 sm:py-3.5 md:pb-3.5"
            >
              <div className="mx-auto w-full max-w-380">
                <TeamOpenBanner />
                <DesktopWaitBanner />
                {ceoCommandNotice ? (
                  <div
                    className="mb-3.5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary/30 bg-primary/8 px-4 py-2.5 text-sm"
                    data-testid="crm-ceo-channel-banner"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="font-semibold text-foreground">{ceoCommandNotice.message}</div>
                      <div className="truncate font-mono text-xs text-muted-foreground">
                        {ceoCommandNotice.cmd}
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="h-8 gap-1.5 text-xs"
                        data-testid="crm-jump-org-flow-btn"
                        onClick={() => {
                          setActiveSection('departments');
                          if (lastDispatchedSlugsRef.current.size > 0) {
                            triggerDispatchBurst(lastDispatchedSlugsRef.current);
                          } else {
                            const activeSlugs = new Set<string>();
                            for (const t of v4State?.tasks ?? []) {
                              if (t.status === 'done' || t.status === 'cancelled') continue;
                              const s = (t.assignee_slug ?? '').trim().toLowerCase();
                              if (s && s !== 'ceo' && s !== 'chief-of-staff') activeSlugs.add(s);
                            }
                            triggerDispatchBurst(activeSlugs);
                          }
                        }}
                      >
                        <Network className="size-3.5" />
                        Xem luồng giao việc (Sơ đồ 2D)
                      </Button>
                      {ceoCommandNotice.link ? (
                        <Button asChild size="sm" variant="outline" className="h-8 gap-1.5 text-xs">
                          <a href={ceoCommandNotice.link.href} data-testid="crm-open-desktop-link">
                            {ceoCommandNotice.link.label}
                          </a>
                        </Button>
                      ) : null}
                      <Button
                        type="button"
                        size="sm"
                        className="h-8 gap-1.5 text-xs"
                        onClick={() => void copyCeoCommand()}
                      >
                        <Copy className="size-3.5" />
                        {ceoCommandNotice.copied ? 'Đã sao chép!' : 'Sao chép lệnh ＠[CEO]'}
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="size-8"
                        onClick={() => setCeoCommandNotice(null)}
                      >
                        <X className="size-3.5" />
                      </Button>
                    </div>
                  </div>
                ) : null}

                {activeSection === 'overview' ? (
                  <OverviewPage ctx={ctx} />
                ) : activeSection === 'departments' ? (
                  <WorkforcePage ctx={ctx} />
                ) : activeSection === 'tasks' ? (
                  <TasksPage ctx={ctx} />
                ) : activeSection === 'approvals' ? (
                  <ApprovalsPage ctx={ctx} />
                ) : activeSection === 'reports' ? (
                  <FinanceReportsPage ctx={ctx} />
                ) : (
                  <KnowledgeBackupPage ctx={ctx} />
                )}
              </div>
            </main>

            <MobileBottomNav
              activeSection={activeSection}
              onSelectSection={setActiveSection}
              onOpenSpatialFull={() => onViewLayoutChange('spatial')}
              badges={{
                activeRolesCount,
                openTasksCount,
                attentionCount: pendingDecisionsCount + mergedPendingQuestions.length,
              }}
            />
          </SidebarInset>
        </SidebarProvider>
      )}

      {/* Auto-popup Claude Cowork Question Modal (Dialog on Desktop <-> Vaul Drawer on Mobile/Compact) */}
      <Credenza
        open={Boolean(activeHeadQuestion)}
        onOpenChange={(open) => {
          if (!open) setQuestionModalMinimized(true);
        }}
      >
        <CredenzaContent className="overflow-y-auto p-0 sm:max-w-xl" showCloseButton={false}>
          <CredenzaHeader className="sr-only">
            <CredenzaTitle>Câu hỏi từ Nhân sự AI trên Claude Cowork</CredenzaTitle>
            <CredenzaDescription>
              Chọn phương án trả lời để nhân sự AI tiếp tục thực thi công việc.
            </CredenzaDescription>
          </CredenzaHeader>
          {activeHeadQuestion ? (
            <DecisionResolverCard
              key={activeHeadQuestion.question_id}
              className="max-h-[84dvh] rounded-none border-0 sm:rounded-xl"
              batch={activeHeadQuestion}
              busy={submittingQuestion}
              onSubmit={(qid, ans) => void handleAnswerQuestion(qid, 'answer', ans)}
              onDelegateToClaude={(qid) =>
                void handleAnswerQuestion(qid, 'claude_tu_quyet', {})
              }
              onAnswerInDesktop={(qid) => void handleAnswerQuestion(qid, 'delegate_to_claude', {})}
              onMinimize={() => setQuestionModalMinimized(true)}
            />
          ) : null}
        </CredenzaContent>
      </Credenza>

      <OnboardingModalV2
        open={hienKhoiTao(showOnboarding, activeSection)}
        onComplete={(cmd) => {
          setShowOnboarding(false);
          if (cmd) {
            notifyCeoCommand(cmd, 'Đã lưu Hồ sơ Thương hiệu & Khởi tạo Đội hình AI');
          }
          void refreshAll();
        }}
        onSkip={() => setShowOnboarding(false)}
      />

      <CreateCompanyModal
        open={showCreateCompany}
        onClose={() => setShowCreateCompany(false)}
        onCreated={({ activeSlug, workspacePath, displayName, ceoSession }) => {
          setShowCreateCompany(false);
          seenTaskCodesRef.current = null;
          lastDispatchedSlugsRef.current = new Set();
          setDispatchedSlugs(null);
          setActiveCompanySlug(activeSlug);
          // App Claude Desktop chỉ mở phiên mới khi chủ bấm: hoặc "Mở ngay" trong đoạn chat CEO đang trực,
          // hoặc liên kết dưới đây (mở Desktop ở thư mục mới, /truc-ban điền sẵn, chủ nhấn Enter).
          const folder = ceoSession?.thu_muc || workspacePath;
          if (folder) {
            notifyCeoCommand(
              folder,
              ceoSession?.cach === 'truc_ban'
                ? `Đã dựng xong "${displayName}" — bấm "Mở ngay" trong đoạn chat CEO trên Claude Desktop, hoặc bấm "Mở Claude Desktop" rồi nhấn Enter`
                : `Đã dựng xong "${displayName}" — bấm "Mở Claude Desktop" rồi nhấn Enter để CEO nhận ca`,
            );
            if (ceoSession?.deeplink) {
              const href = ceoSession.deeplink;
              setCeoCommandNotice((prev) =>
                prev ? { ...prev, link: { href, label: 'Mở Claude Desktop' } } : prev,
              );
            }
          }
          setShowOnboarding(true);
          void refreshAll();
        }}
      />
    </div>
  );
}
