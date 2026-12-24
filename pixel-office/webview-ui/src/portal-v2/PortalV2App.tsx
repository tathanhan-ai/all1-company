/* eslint-disable react-refresh/only-export-components */
// typescript ~5.9 / src/portal-v2/PortalV2App.tsx / Main Enterprise AI CRM v2 Shell (shadcn-admin + paperclip)
import './styles/portal-v2.css';

import {
  type DanhSachCongTy,
  fetchCongTyApi,
  tamDungCongTyApi,
  vaoCongTy,
} from '@v2/api/congTyApi.js';
import {
  danhSach,
  type DuAn,
  layCanChu,
  layDuAn,
  layMucTieu,
  layNhanSu,
  type MucTieu,
  type NhanSu,
  type PhieuCanChu,
} from '@v2/api/phieuApi.js';
import {
  answerPendingQuestionApi,
  daXongCauHoi,
  fetchBackupHubStatus,
  fetchFullRoster,
  fetchOverviewData,
  fetchSkillProposalsApi,
  fetchSkillsCatalogApi,
  fetchV4State,
  fetchWorkflowRetrospective,
  fetchWorkspacesApi,
  type SkillCatalogItem,
  type SkillOverlayProposalItem,
  switchWorkspaceApi,
} from '@v2/api/portalApi.js';
import { lamMoiV6, useV6 } from '@v2/api/useV6.js';
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { DesktopWaitBanner } from '@v2/components/decisions/DesktopWaitBanner.js';
import { LanDoBatLen } from '@v2/components/decisions/LanDoBatLen.js';
import { BreadcrumbBar } from '@v2/components/layout/BreadcrumbBar.js';
import type { WorkspaceSummaryItem } from '@v2/components/layout/CompanySwitcher.js';
import { CreateCompanyModal } from '@v2/components/layout/CreateCompanyModal.js';
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { MobileBottomNav } from '@v2/components/layout/MobileBottomNav.js';
import { PortalSidebar } from '@v2/components/layout/PortalSidebar.js';
import { PropertiesPanel } from '@v2/components/layout/PropertiesPanel.js';
import { type InterviewProposal, useHoSoChoDuyet } from '@v2/components/onboarding/interviewApi.js';
import { OnboardingModalV2 } from '@v2/components/onboarding/OnboardingModalV2.js';
import { DaiNhacDuyetHoSo } from '@v2/components/onboarding/TheDeXuat.js';
import { TeamOpenBanner } from '@v2/components/org-chart/TeamOpenBanner.js';
import { laTrenMayChu } from '@v2/components/tu-xa/tuXaApi.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { SidebarInset, SidebarProvider } from '@v2/components/ui/sidebar.js';
import { ActivityPage } from '@v2/features/activity/ActivityPage.js';
import { AgentPageLive } from '@v2/features/agents/AgentPage.js';
import { AgentsPage } from '@v2/features/agents/AgentsPage.js';
import { dangChayVai, nhanSuHienCo } from '@v2/features/agents/nhanSu.js';
import { CuaSoKyNang } from '@v2/features/approvals/CuaSoKyNang.js';
import { CuaSoSoTay } from '@v2/features/approvals/CuaSoSoTay.js';
import {
  chonKyNangBatLen,
  KHOA_KY_NANG_DE_SAU,
  kyNangChoDuyet,
} from '@v2/features/approvals/kyNangBatLen.js';
import {
  chonDeXuatBatLen,
  deXuatChoDuyet,
  docLanDoThuGon,
  ghiLanDoThuGon,
  ghiPhanQuyet,
  type HanhDongPhanQuyet,
  moLanDoTuDauTrang,
} from '@v2/features/approvals/phanQuyet.js';
import {
  chonSoTayBatLen,
  KHOA_SO_TAY_DE_SAU,
  khoaSoTay,
  soTayChoXacNhan,
} from '@v2/features/approvals/soTayBatLen.js';
import { VideoGallery } from '@v2/features/approvals/VideoGallery.js';
import {
  chonCanChuBatLen,
  docCanChuDeSau,
  ghiCanChuDeSau,
  khoaDeSauCanChu,
} from '@v2/features/canChu/canChuLogic.js';
import { TheCanChu } from '@v2/features/canChu/TheCanChu.js';
import { useHanhDongCanChu } from '@v2/features/canChu/useHanhDongCanChu.js';
import {
  agentThreadKey,
  type ChatThread,
  fetchChatThreads,
  type IssueMeta,
} from '@v2/features/chat/chatApi.js';
import { moBaiTuDauTrang } from '@v2/features/chu/baiBatLenLogic.js';
import { cauHoiBatLen } from '@v2/features/chu/cauHoiChu.js';
import { goKhoiLich } from '@v2/features/chu/chuApi.js';
import { CuaSoDuyetBai } from '@v2/features/chu/CuaSoDuyetBai.js';
import { CuaSoQuangCao } from '@v2/features/chu/CuaSoQuangCao.js';
import { DenTrangThaiTuDong } from '@v2/features/chu/DenTrangThai.js';
import { type LichTuanCtx, TuanNayAdminPage } from '@v2/features/chu/TuanNayAdminPage.js';
import { useBaiBatLen } from '@v2/features/chu/useBaiBatLen.js';
import { useCuaSoQuangCao } from '@v2/features/chu/useCuaSoQuangCao.js';
import { NHIP_TUAN_MS, useDuyetBai } from '@v2/features/chu/useDuyetBai.js';
import { xoaTheTrenDiaChi } from '@v2/features/chu/useTheParam.js';
import { FinanceReportsPage } from '@v2/features/finance/FinanceReportsPage.js';
import type { MauGiaoViec, NutMoDoanChat } from '@v2/features/giao-viec/giaoViec.js';
import { GiaoViecDialog } from '@v2/features/giao-viec/GiaoViecDialog.js';
import { ThongBaoDaGiao } from '@v2/features/giao-viec/ThongBaoDaGiao.js';
import { GoalsPage } from '@v2/features/goals/GoalsPage.js';
import { GoalViewLive } from '@v2/features/goals/GoalView.js';
import { inboxCountOf, InboxPage } from '@v2/features/inbox/InboxPage.js';
import { IssueDetailLive } from '@v2/features/issues/IssueDetailView.js';
import { IssuesPageLive } from '@v2/features/issues/IssuesPage.js';
import { useIssueMeta } from '@v2/features/issues/useIssueMeta.js';
import { type KetQuaPhieu, usePhieu } from '@v2/features/issues/usePhieu.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import { SoDoToChucPage, type TheSoDo } from '@v2/features/org/SoDoToChucPage.js';
import { TongQuanLive } from '@v2/features/overview/TongQuanPage.js';
import { ProjectsPage } from '@v2/features/projects/ProjectsPage.js';
import { ProjectViewLive } from '@v2/features/projects/ProjectView.js';
import { type LoaiTaoNhanh, TaoNhanhDialog } from '@v2/features/projects/TaoNhanhDialog.js';
import { AgentProperties } from '@v2/features/properties/AgentProperties.js';
import { IssuePropertiesLive } from '@v2/features/properties/IssueProperties.js';
import { RoutinesPage } from '@v2/features/routines/RoutinesPage.js';
import { SkillsPage } from '@v2/features/skills/SkillsPage.js';
import { ThuVienPage } from '@v2/features/thu-vien/ThuVienPage.js';
import { CuaSoLenCap } from '@v2/features/workforce/CuaSoLenCap.js';
import {
  choLenCap,
  KHOA_LEN_CAP_DE_SAU,
  khoaLenCap,
  moCuaSoLenCap,
} from '@v2/features/workforce/lenCap.js';
import {
  classifyViewportTier,
  resolveAutoSidebarOpen,
  useAdaptiveViewport,
  type ViewportTier,
} from '@v2/hooks/useAdaptiveViewport.js';
import { usePhimTat } from '@v2/hooks/usePhimTat.js';
import { docDeSau, ghiDeSau } from '@v2/lib/nhoDeSau.js';
import { phimTatBat } from '@v2/lib/phimTat.js';
import {
  breadcrumbsFor,
  DESKTOP_MIN_WIDTH,
  laLinkBaoBai,
  type PortalView,
  readThemePref,
  resolveInitialSection,
  sectionForView,
  viewFromSection,
  viewTuThe,
  writeThemeChoice,
} from '@v2/lib/portalNav.js';
import {
  laySauKhiVao,
  lienKetTuMo,
  nhoSauKhiVao,
  type SauKhiVao,
} from '@v2/lib/sauKhiVaoCongTy.js';
import { soViecChoChu, tieuDeVoiSoCho } from '@v2/lib/tieuDeTab.js';
import { cn } from '@v2/lib/utils.js';
import { Copy, Network, X } from 'lucide-react';
import {
  type CSSProperties,
  type ReactNode,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';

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
  /** Mở Cài đặt ngay ở thẻ Sao lưu (dải nhắc gắn kho GitHub trên Tổng quan). */
  onOpenBackupSettings?: () => void;
  /** Thẻ mở sẵn của trang Cài đặt. */
  theCaiDat?: 'wiki_tree' | 'backup_hub' | 'memory_sales';
  onOpenSkillDoc?: (skillSlug: string) => void;
  onOpenWikiDoc?: (pageName: string) => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
  /** Mở phiếu ở cột giữa của khung 3 cột (có khi vỏ cung cấp). */
  onOpenIssue?: (taskCode: string) => void;
  /** Bật cửa sổ duyệt bài (đúng bài của phiếu nếu biết); không còn bài chờ thì mở trang Tuần này. */
  onOpenTuanNay?: (maPhieu?: string) => void;
  /** Lô bài của tuần và cửa sổ duyệt bài, cho trang Tuần này (máy tính). */
  lichTuan?: LichTuanCtx;
  /** Mở đoạn chat 1-1 với một nhân sự AI ở cột giữa (có khi vỏ cung cấp). */
  onOpenAgentChat?: (roleSlug: string) => void;
  /** Mở lại cửa sổ cho nhân sự lên cấp. */
  onMoLenCap?: () => void;
  /** Mở hộp Giao việc mới (có khi vỏ cung cấp). */
  onNewIssue?: (mau?: MauGiaoViec) => void;
  nhanSu?: readonly NhanSu[];
  /** Phiếu Kẹt cần chủ: mục "Cần anh/chị" của Hộp thư. */
  canChu?: readonly PhieuCanChu[];
  /** Phần hồ sơ doanh nghiệp chờ chủ duyệt. */
  hoSoCho?: readonly InterviewProposal[];
  duAn?: readonly DuAn[];
  mucTieu?: readonly MucTieu[];
  /** Mở hộp Khởi tạo công ty (có khi vỏ cung cấp). */
  onOpenOnboarding?: () => void;
  onOpenProject?: (id: number) => void;
  onOpenGoal?: (id: number) => void;
  /** Mở hộp tạo nhanh một dự án hoặc một mục tiêu. */
  onTaoNhanh?: (loai: LoaiTaoNhanh) => void;
  /** Mã câu hỏi vừa gửi trả lời mà không tới được máy chủ. */
  cauTraLoiHong?: string | null;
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

const SIDEBAR_STYLE = { '--sidebar-width': '14.5rem' } as CSSProperties;
/** Ngoài trang Tuần này, lô tuần hỏi thưa hơn: máy chủ phải đọc cả video để tính mã bản. */
const NHIP_LO_TUAN_NEN_MS = 60_000;
const NHIP_HOI_CONG_TY_MS = 20_000;

function browserStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' && typeof window.localStorage?.getItem === 'function'
      ? window.localStorage
      : null;
  } catch {
    return null;
  }
}

interface ChatSnapshot {
  threads: Readonly<Record<string, ChatThread>>;
  desktopOnline: boolean;
}

const EMPTY_CHAT: ChatSnapshot = { threads: {}, desktopOnline: false };

/** Nội dung cột giữa theo view. Trang cũ dùng lại component cũ. */
function renderPortalView(
  view: PortalView,
  ctx: PortalV2Context,
  onNavigate: (view: PortalView) => void,
  chatThreads: Readonly<Record<string, ChatThread>>,
  issueMeta: IssueMeta | null,
  phieuKq: KetQuaPhieu,
  orgThe: TheSoDo | null,
): ReactNode {
  if (view.kind === 'agent') {
    return (
      <AgentPageLive
        key={view.roleSlug}
        slug={view.roleSlug}
        the={view.the}
        ctx={ctx}
        thread={chatThreads[agentThreadKey(view.roleSlug)] ?? null}
      />
    );
  }
  if (view.kind === 'issue') {
    return (
      <IssueDetailLive
        key={view.taskCode}
        ma={view.taskCode}
        ctx={ctx}
        phieu={phieuKq.phieu}
        viecCon={phieuKq.viecCon}
        issueMeta={issueMeta}
      />
    );
  }
  if (view.kind === 'project') {
    return <ProjectViewLive key={view.duAnId} duAnId={view.duAnId} ctx={ctx} />;
  }
  if (view.kind === 'goal') {
    return <GoalViewLive key={view.mucTieuId} mucTieuId={view.mucTieuId} ctx={ctx} />;
  }
  if (view.kind === 'page') {
    switch (view.page) {
      case 'overview':
        return <TongQuanLive ctx={ctx} />;
      case 'agents':
        return (
          <AgentsPage
            nhanSu={ctx.nhanSu ?? []}
            onOpenAgent={(slug) => onNavigate({ kind: 'agent', roleSlug: slug })}
            onNewIssue={() => ctx.onNewIssue?.()}
          />
        );
      case 'org':
        return <SoDoToChucPage key={orgThe ?? 'mac-dinh'} ctx={ctx} theMacDinh={orgThe} />;
      case 'issues':
        return <IssuesPageLive ctx={ctx} />;
      case 'inbox':
        return <InboxPage ctx={ctx} />;
      case 'tuan-nay':
        return <TuanNayAdminPage ctx={ctx} />;
      case 'routines':
        return <RoutinesPage ctx={ctx} />;
      case 'videos':
        return (
          <KhungTrang
            tieuDe="Video sắp đăng"
            moTa="Video của bài chờ duyệt, chờ hẹn giờ và đã hẹn giờ"
          >
            <VideoGallery onXemBai={ctx.lichTuan?.onXemBai} />
          </KhungTrang>
        );
      case 'thu-vien':
        return <ThuVienPage />;
      case 'goals':
        return (
          <GoalsPage
            mucTieu={ctx.mucTieu ?? []}
            onOpenGoal={(id) => onNavigate({ kind: 'goal', mucTieuId: id })}
            onTaoMucTieu={() => ctx.onTaoNhanh?.('muc_tieu')}
            onGiaoCeo={() => ctx.onNewIssue?.({ nguoiNhan: 'ceo', moSauDong: true })}
          />
        );
      case 'projects':
        return (
          <ProjectsPage
            duAn={ctx.duAn ?? []}
            soBuocKhoiTao={
              (ctx.v4State?.onboarding ?? []).filter((s) => s.status === 'done').length
            }
            onOpenProject={(id) => onNavigate({ kind: 'project', duAnId: id })}
            onOpenOnboarding={() => ctx.onOpenOnboarding?.()}
            onTaoDuAn={() => ctx.onTaoNhanh?.('du_an')}
          />
        );
      case 'activity':
        return <ActivityPage ctx={ctx} />;
      case 'skills':
        return <SkillsPage ctx={ctx} />;
      case 'costs':
        return (
          <KhungTrang tieuDe="Chi phí" moTa="Chi tiêu, doanh thu và đối soát SePay">
            <FinanceReportsPage ctx={ctx} />
          </KhungTrang>
        );
      case 'settings':
        return (
          <KhungTrang tieuDe="Cài đặt" moTa="Bộ não công ty, sao lưu và kết nối">
            <KnowledgeBackupPage
              key={ctx.theCaiDat ?? 'wiki_tree'}
              ctx={ctx}
              defaultTab={ctx.theCaiDat ?? 'wiki_tree'}
            />
          </KhungTrang>
        );
      default:
        break;
    }
  }
  return null;
}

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
  const [internalSection, setInternalSection] = useState<CrmSectionId>(() =>
    typeof window === 'undefined' ? 'overview' : resolveInitialSection(window.location.search),
  );
  const activeSection = controlledSection ?? internalSection;
  const mainScrollRef = useRef<HTMLElement | null>(null);
  const setActiveSection = useCallback(
    (next: CrmSectionId) => {
      setInternalSection(next);
      onSectionChange?.(next);
    },
    [onSectionChange],
  );

  // Màn đang xem trong khung 3 cột. Mục cũ (CrmSectionId) vẫn là nguồn cho App/CrmAppShell.
  const [view, setView] = useState<PortalView>(() => {
    const tuLink = typeof window === 'undefined' ? null : viewTuThe(window.location.search);
    return tuLink && sectionForView(tuLink) === activeSection
      ? tuLink
      : viewFromSection(activeSection);
  });
  // Thẻ mở sẵn của trang Sơ đồ tổ chức (nút + của NHÂN SỰ AI); mọi lần điều hướng khác đặt lại null.
  const [orgThe, setOrgThe] = useState<TheSoDo | null>(null);
  const [propertiesOpen, setPropertiesOpen] = useState(true);
  const [propertiesSheetOpen, setPropertiesSheetOpen] = useState(false);
  // Mục đổi từ ngoài (App): kéo view về trang chính của mục khi view đang xem không thuộc mục đó.
  // Chỉnh ngay trong lượt vẽ (mẫu "giá trị của lượt trước") để không nháy màn cũ.
  const [syncedSection, setSyncedSection] = useState<CrmSectionId>(activeSection);
  if (syncedSection !== activeSection) {
    setSyncedSection(activeSection);
    if (sectionForView(view) !== activeSection) {
      setView(viewFromSection(activeSection));
      setPropertiesSheetOpen(false);
      setOrgThe(null);
    }
  }
  const navigate = useCallback(
    (next: PortalView) => {
      xoaTheTrenDiaChi();
      setView(next);
      setOrgThe(null);
      setPropertiesSheetOpen(false);
      const nextSection = sectionForView(next);
      if (nextSection !== activeSection) setActiveSection(nextSection);
    },
    [activeSection, setActiveSection],
  );
  // Đi tới một mục cũ (thanh dưới điện thoại, Ctrl+K, ctx.onNavigateSection): luôn mở trang chính của mục.
  const navigateSection = useCallback(
    (section: CrmSectionId) => {
      xoaTheTrenDiaChi();
      setView(viewFromSection(section));
      setOrgThe(null);
      setPropertiesSheetOpen(false);
      setActiveSection(section);
    },
    [setActiveSection],
  );

  useEffect(() => {
    if (mainScrollRef.current) {
      mainScrollRef.current.scrollTop = 0;
    }
  }, [activeSection, view]);

  const [internalTheme, setInternalTheme] = useState<CrmThemeMode>(
    () => readThemePref(browserStorage()).theme,
  );
  const theme = controlledTheme ?? internalTheme;
  const isDark = theme === 'dark';
  const effectiveTheme: CrmThemeMode = isDark ? 'dark' : 'light';
  const toggleTheme = useCallback(() => {
    const next: CrmThemeMode = theme === 'light' ? 'dark' : 'light';
    writeThemeChoice(browserStorage(), next);
    setInternalTheme(next);
    onThemeChange?.(next);
  }, [theme, onThemeChange]);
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
  // Thẻ mở sẵn của Cài đặt; dải nhắc sao lưu đổi sang 'backup_hub'.
  const [theCaiDat, setTheCaiDat] = useState<'wiki_tree' | 'backup_hub' | 'memory_sales'>(
    'wiki_tree',
  );
  const [retrospective, setRetrospective] = useState<WorkflowRetrospectivePayload | null>(null);
  const [chat, setChat] = useState<ChatSnapshot>(EMPTY_CHAT);
  const issueCode = view.kind === 'issue' ? view.taskCode : null;
  const phieuKq = usePhieu(issueCode);
  const issueMeta = useIssueMeta(
    issueCode,
    (v4State?.tasks ?? []).find((t) => t.task_code === issueCode)?.status,
  );

  const [loading, setLoading] = useState(false);
  const [switchingCompany, setSwitchingCompany] = useState(false);
  const [dangBatCongTy, setDangBatCongTy] = useState(false);
  const [congTyTrenMay, setCongTyTrenMay] = useState<DanhSachCongTy | null>(null);
  const [loiCongTy, setLoiCongTy] = useState('');
  const [submittingQuestion, setSubmittingQuestion] = useState(false);
  const [traLoiHong, setTraLoiHong] = useState<string | null>(null);
  const [questionModalMinimized, setQuestionModalMinimized] = useState(false);
  // Cửa sổ bật lên Làn Đỏ: đề xuất chủ đã Thu gọn (nhớ trong phiên tab), đang ghi, câu báo của lần ghi lỗi.
  const [lanDoThuGon, setLanDoThuGon] = useState<ReadonlySet<string>>(() => docLanDoThuGon());
  const [lanDoBan, setLanDoBan] = useState(false);
  const [lanDoThongBao, setLanDoThongBao] = useState<{ id: string; chu: string } | null>(null);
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
    document.body.setAttribute('data-vn-v2-theme', effectiveTheme);
    return () => {
      document.documentElement.removeAttribute('data-vn-v2');
      document.body.removeAttribute('data-vn-v2');
      document.body.removeAttribute('data-vn-v2-theme');
    };
  }, [effectiveTheme]);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    try {
      const [
        nextV4,
        nextOv,
        nextRoster,
        nextSkills,
        nextSkillProps,
        nextWs,
        nextBackup,
        nextRetro,
        nextChats,
      ] = await Promise.all([
        fetchV4State(),
        fetchOverviewData(),
        fetchFullRoster(),
        fetchSkillsCatalogApi(),
        fetchSkillProposalsApi('pending'),
        fetchWorkspacesApi(),
        fetchBackupHubStatus(),
        fetchWorkflowRetrospective(),
        fetchChatThreads(),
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
      if (nextChats && Array.isArray(nextChats.threads)) {
        setChat({
          threads: Object.fromEntries(nextChats.threads.map((t) => [t.thread_key, t])),
          desktopOnline: Boolean(nextChats.desktop_online),
        });
      }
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
      setTraLoiHong(null);
      try {
        if (daXongCauHoi(await answerPendingQuestionApi(questionId, action, answers))) {
          setLocalResolvedIds((prev) =>
            prev.has(questionId) ? prev : new Set(prev).add(questionId),
          );
        } else {
          setTraLoiHong(questionId);
        }
      } finally {
        setSubmittingQuestion(false);
        await refreshAll();
      }
    },
    [refreshAll],
  );

  // Mỗi công ty chạy riêng: hỏi định kỳ công ty nào đang chạy, còn bao nhiêu việc chờ chủ.
  useEffect(() => {
    let con = true;
    const hoi = async () => {
      const ds = await fetchCongTyApi();
      if (con && ds?.ok && ds.chay_rieng) setCongTyTrenMay(ds);
    };
    void hoi();
    const hen = setInterval(() => void hoi(), NHIP_HOI_CONG_TY_MS);
    return () => {
      con = false;
      clearInterval(hen);
    };
  }, []);

  const handlePauseCompany = useCallback(async (slug: string) => {
    const res = await tamDungCongTyApi(slug);
    setLoiCongTy(res.ok ? '' : res.data.detail || 'Chưa tạm dừng được công ty này.');
    const ds = await fetchCongTyApi();
    if (ds?.ok && ds.chay_rieng) setCongTyTrenMay(ds);
  }, []);

  const handleSwitchCompany = useCallback(
    async (slug: string): Promise<boolean> => {
      setSwitchingCompany(true);
      setLoiCongTy('');
      try {
        const vao = await vaoCongTy(slug, { khiDangBat: () => setDangBatCongTy(true) });
        if (vao.kq === 'da_vao') {
          // Trang mới nói chuyện với máy chủ của công ty kia từ đầu, không giữ lại dữ liệu của công ty này.
          window.location.assign(window.location.pathname);
          return true;
        }
        if (vao.kq === 'loi') {
          setLoiCongTy(vao.loi);
          return false;
        }
        const res = await switchWorkspaceApi(slug);
        if (res.ok) {
          seenTaskCodesRef.current = null;
          lastDispatchedSlugsRef.current = new Set();
          setDispatchedSlugs(null);
          setActiveCompanySlug(slug);
          await refreshAll();
        }
        return false;
      } finally {
        setSwitchingCompany(false);
        setDangBatCongTy(false);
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

  const baoMoDoanChatCeo = useCallback(
    (viec: SauKhiVao) => {
      // Chủ ngồi ở máy chủ: tự mở Claude Desktop ở thư mục mới, /truc-ban điền sẵn, chủ nhấn Enter. Ở máy khác thì
      // CEO đang trực hỏi "Mở ngay" trên Claude Desktop, hoặc chủ bấm liên kết kèm theo.
      if (!viec.thuMuc) return;
      const tuMo = lienKetTuMo(viec);
      notifyCeoCommand(
        viec.thuMuc,
        tuMo
          ? `Đã dựng xong "${viec.ten}". Claude Desktop đang mở đoạn chat mới: nhấn Enter ở dòng /truc-ban để CEO nhận ca. Trình duyệt hỏi thì bấm "Open Claude"`
          : viec.cach === 'truc_ban'
            ? `Đã dựng xong "${viec.ten}" — bấm "Mở ngay" trong đoạn chat CEO trên Claude Desktop, hoặc bấm "Mở Claude Desktop" rồi nhấn Enter`
            : `Đã dựng xong "${viec.ten}" — bấm "Mở Claude Desktop" rồi nhấn Enter để CEO nhận ca`,
      );
      const href = viec.deeplink;
      if (href) {
        setCeoCommandNotice((prev) =>
          prev ? { ...prev, link: { href, label: 'Mở Claude Desktop' } } : prev,
        );
      }
      if (tuMo) window.location.assign(tuMo); // giao cho Windows mở app, trang này đứng yên
    },
    [notifyCeoCommand],
  );

  // Vừa vào web của công ty mới tạo: nhắc mở đoạn chat CEO và mời điền hồ sơ thương hiệu.
  useEffect(() => {
    const viec = laySauKhiVao();
    if (!viec) return;
    baoMoDoanChatCeo(viec);
    // Đang mời nhấn Enter bên Claude Desktop thì không bật hộp hồ sơ che lời nhắn; hồ sơ còn mở được từ trang này.
    if (!lienKetTuMo(viec)) setShowOnboarding(true);
  }, [baoMoDoanChatCeo]);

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
      navigateSection('knowledge_sales');
    },
    [navigateSection],
  );

  const handleOpenWikiDoc = useCallback(
    (pageName: string) => {
      const clean = pageName.startsWith('wiki/') ? pageName : `wiki/${pageName}`;
      setSelectedKnowledgePath(clean);
      navigateSection('knowledge_sales');
    },
    [navigateSection],
  );

  const effectiveRoster = fullRoster.length > 0 ? fullRoster : (v4State?.roster ?? []);
  const openTasksCount = (v4State?.tasks ?? []).filter((t) => t.status !== 'done').length;
  const pendingDecisionsCount = v4State?.pending_decisions_count ?? 0;
  const soTayCho = useMemo(() => soTayChoXacNhan(v4State?.wiki_status), [v4State?.wiki_status]);
  const kyNangCho = useMemo(() => kyNangChoDuyet(skillProposals), [skillProposals]);

  // Hộp Giao việc mới: mở từ thanh bên, phím C, trang Phiếu việc và Mục tiêu.
  const [giaoViec, setGiaoViec] = useState<MauGiaoViec | null>(null);
  const [thongBaoGiao, setThongBaoGiao] = useState<{
    dong: string[];
    ma: string | null;
    moDoanChat: NutMoDoanChat | null;
  } | null>(null);
  const refreshSauGhi = useCallback(async () => {
    lamMoiV6();
    await refreshAll();
  }, [refreshAll]);
  const nhanSuKq = useV6('giao-viec-nhan-su', (f) => layNhanSu(f));
  const duAnV6 = danhSach(useV6('giao-viec-du-an', (f) => layDuAn(f)));
  const mucTieuV6 = danhSach(useV6('giao-viec-muc-tieu', (f) => layMucTieu(f)));
  const nhanSuV6 = nhanSuHienCo(nhanSuKq, effectiveRoster, chat.threads);
  const [taoNhanh, setTaoNhanh] = useState<LoaiTaoNhanh | null>(null);
  const moGiaoViec = (mau?: MauGiaoViec): void => setGiaoViec(mau ?? {});
  usePhimTat({ bat: phimTatBat(viewLayout), onGiaoViec: () => moGiaoViec() });

  const activeHeadQuestion = cauHoiBatLen(
    showOnboarding,
    questionModalMinimized,
    mergedPendingQuestions,
  );

  const deXuatLanDo = useMemo(
    () => deXuatChoDuyet(v4State?.decisions ?? [], skillProposals),
    [v4State?.decisions, skillProposals],
  );
  const deXuatBatLen = chonDeXuatBatLen(
    showOnboarding,
    Boolean(activeHeadQuestion),
    lanDoThuGon,
    deXuatLanDo,
  );

  // Bài Fanpage chờ duyệt: một lô tuần cho cửa sổ bật lên, nút trên thanh đầu trang và trang Tuần này (máy tính).
  const dangXemTuanNay = view.kind === 'page' && view.page === 'tuan-nay';
  const boDuyetBai = useDuyetBai({
    nhip: dangXemTuanNay ? NHIP_TUAN_MS : NHIP_LO_TUAN_NEN_MS,
    onThayDoi: () => void refreshSauGhi(),
  });
  const cuaSoBai = useBaiBatLen({
    bo: boDuyetBai,
    dangKhoiTao: showOnboarding,
    coCauHoiDangBat: Boolean(activeHeadQuestion),
    coLanDoDangBat: Boolean(deXuatBatLen),
    tuLinkBao: typeof window !== 'undefined' && laLinkBaoBai(window.location.search),
  });
  /** Có bài chờ thì bật cửa sổ duyệt ngay tại chỗ (đúng bài của phiếu nếu biết); không còn bài chờ thì mở trang Tuần này. */
  const moDuyetBai = (maPhieu?: string): void => {
    const cuaPhieu = maPhieu
      ? boDuyetBai.duLieu?.bai.find((b) => b.ma_phieu === maPhieu)
      : undefined;
    if (cuaPhieu) cuaSoBai.moBai(cuaPhieu.ma_bai);
    else if (moBaiTuDauTrang(cuaSoBai.soCho) === 'bat-len') cuaSoBai.moLaiTuDau();
    else navigate({ kind: 'page', page: 'tuan-nay' });
  };
  const [dienSanTuanNay, setDienSanTuanNay] = useState('');

  // Đề nghị quảng cáo chờ chủ: sau bài Fanpage, trước "Cần anh/chị" (đề nghị tự hết hạn sau 24 giờ).
  const cuaSoQc = useCuaSoQuangCao(
    showOnboarding || Boolean(activeHeadQuestion || deXuatBatLen || cuaSoBai.bai),
  );

  // Phiếu Kẹt cần chủ: mục "Cần anh/chị" ở Hộp thư và cửa sổ bật lên sau câu hỏi của AI, Làn Đỏ và bài chờ duyệt.
  const canChuDs = danhSach(useV6('can-chu', (f) => layCanChu(f)));
  const hoSoCho = useHoSoChoDuyet();
  const [canChuDeSau, setCanChuDeSau] = useState<ReadonlySet<string>>(() => docCanChuDeSau());
  const canChuBatLen = chonCanChuBatLen(
    {
      dangKhoiTao: showOnboarding,
      coCauHoiDangBat: Boolean(activeHeadQuestion),
      coLanDoDangBat: Boolean(deXuatBatLen),
      coBaiDangBat: Boolean(cuaSoBai.bai) || cuaSoQc.mo,
      daDeSau: canChuDeSau,
    },
    canChuDs,
  );
  // Đề xuất chỉnh kỹ năng rồi tới trang Sổ tay: hai loại không gấp, bật lên sau mọi cửa sổ khác.
  const [kyNangDeSau, setKyNangDeSau] = useState<ReadonlySet<string>>(() =>
    docDeSau(KHOA_KY_NANG_DE_SAU),
  );
  const datKyNangDeSau = (ds: ReadonlySet<string>): void => {
    setKyNangDeSau(ds);
    ghiDeSau(KHOA_KY_NANG_DE_SAU, ds);
  };
  const coCuaSoGap =
    showOnboarding ||
    Boolean(activeHeadQuestion || deXuatBatLen || cuaSoBai.bai || cuaSoQc.mo || canChuBatLen);
  const kyNangBatLen = chonKyNangBatLen(coCuaSoGap, kyNangDeSau, kyNangCho);
  // Trang Sổ tay chờ xác nhận: bật lên sau mọi cửa sổ khác; Để sau thì vẫn chờ ở Hộp thư.
  const [soTayDeSau, setSoTayDeSau] = useState<ReadonlySet<string>>(() =>
    docDeSau(KHOA_SO_TAY_DE_SAU),
  );
  const datSoTayDeSau = (ds: ReadonlySet<string>): void => {
    setSoTayDeSau(ds);
    ghiDeSau(KHOA_SO_TAY_DE_SAU, ds);
  };
  const soTayBatLen = chonSoTayBatLen(coCuaSoGap || Boolean(kyNangBatLen), soTayDeSau, soTayCho);
  // Nhân sự đủ điều kiện lên Lv.4, Lv.5: không gấp nhất nên bật sau cùng; mở lại bằng ô Lv. màu vàng trên sơ đồ.
  const lenCapCho = useMemo(() => choLenCap(v4State?.trust_roster), [v4State?.trust_roster]);
  const [lenCapDeSau, setLenCapDeSau] = useState<ReadonlySet<string>>(() =>
    docDeSau(KHOA_LEN_CAP_DE_SAU),
  );
  const datLenCapDeSau = (ds: ReadonlySet<string>): void => {
    setLenCapDeSau(ds);
    ghiDeSau(KHOA_LEN_CAP_DE_SAU, ds);
  };
  // Tab trình duyệt báo số việc đang chờ chủ ("(3) …"), để chủ thấy cả khi đang ở tab khác.
  const tieuDeGoc = useRef(typeof document !== 'undefined' ? document.title : '');
  const tongChoChu = soViecChoChu({
    baiCho: cuaSoBai.soCho,
    lanDo: deXuatLanDo.length,
    cauHoi: mergedPendingQuestions.length,
    canChu: canChuDs.length + hoSoCho.length,
    soTay: soTayCho.length + kyNangCho.length + cuaSoQc.soCho,
  });
  useEffect(() => {
    if (typeof document === 'undefined') return;
    document.title = tieuDeVoiSoCho(tieuDeGoc.current, tongChoChu);
  }, [tongChoChu]);
  const deSauCanChu = (p: PhieuCanChu): void => {
    const next = new Set(canChuDeSau).add(khoaDeSauCanChu(p));
    setCanChuDeSau(next);
    ghiCanChuDeSau(next);
  };
  const hanhDongCanChu = useHanhDongCanChu({
    onDaGhi: () => void refreshSauGhi(),
    onMoChatCeo: (slug) => {
      if (canChuBatLen) deSauCanChu(canChuBatLen);
      navigate({ kind: 'agent', roleSlug: slug, the: 'tro_chuyen' });
    },
  });

  const ctx: PortalV2Context = {
    v4State,
    overview,
    fullRoster: effectiveRoster,
    skillsCatalog,
    skillProposals,
    onMoLenCap: () => datLenCapDeSau(new Set()),
    selectedKnowledgePath,
    workspaces,
    activeCompanySlug,
    pendingQuestions: mergedPendingQuestions,
    backupStatus,
    retrospective,
    dispatchedSlugs,
    dispatchPulseSeq,
    onRefresh: refreshSauGhi,
    onNotifyCeoCommand: notifyCeoCommand,
    onNavigateSection: navigateSection,
    theCaiDat,
    onOpenBackupSettings: () => {
      setTheCaiDat('backup_hub');
      navigateSection('knowledge_sales');
    },
    onOpenSkillDoc: handleOpenSkillDoc,
    onOpenWikiDoc: handleOpenWikiDoc,
    onJumpToAgentDesk,
    onOpenIssue: (code) => navigate({ kind: 'issue', taskCode: code }),
    onOpenTuanNay: moDuyetBai,
    lichTuan: {
      duLieu: boDuyetBai.duLieu,
      loiTai: boDuyetBai.loiTai,
      now: cuaSoBai.now,
      soCho: cuaSoBai.soCho,
      onXemBai: cuaSoBai.moBai,
      onDuyetLanLuot: cuaSoBai.moLaiTuDau,
      onDaDoiTamDung: async () => {
        await boDuyetBai.taiLai();
        await refreshSauGhi();
      },
      onGoKhoiLich: async (maBai) => {
        const res = await goKhoiLich(maBai);
        await boDuyetBai.taiLai();
        await refreshSauGhi();
        return res.ok ? '' : res.data.detail || 'Chưa gỡ được, anh/chị bấm lại giúp em.';
      },
      dienSan: dienSanTuanNay,
      onDongNhanAi: () => setDienSanTuanNay(''),
    },
    onOpenAgentChat: (slug) => navigate({ kind: 'agent', roleSlug: slug, the: 'tro_chuyen' }),
    onAnswerQuestion: handleAnswerQuestion,
    cauTraLoiHong: traLoiHong,
    onNewIssue: moGiaoViec,
    nhanSu: nhanSuV6,
    canChu: canChuDs,
    hoSoCho,
    duAn: duAnV6,
    mucTieu: mucTieuV6,
    onOpenOnboarding: () => setShowOnboarding(true),
    onOpenProject: (id) => navigate({ kind: 'project', duAnId: id }),
    onOpenGoal: (id) => navigate({ kind: 'goal', mucTieuId: id }),
    onTaoNhanh: setTaoNhanh,
  };

  const crumbs = breadcrumbsFor(view, {
    taskTitle: (code) => (v4State?.tasks ?? []).find((t) => t.task_code === code)?.title,
    roleName: (slug) => effectiveRoster.find((r) => r.slug === slug)?.display_name,
    projectName: (id) => duAnV6.find((d) => d.id === id)?.ten,
    goalName: (id) => mucTieuV6.find((m) => m.id === id)?.ten,
  });

  // Cột Thuộc tính: cố định 320px trên máy tính, ngăn trượt Sheet trên màn hẹp (mặc định đóng để không che bài).
  const propertiesDocked = effectiveCrmWidth >= DESKTOP_MIN_WIDTH;
  const propertiesAvailable = view.kind === 'issue' || view.kind === 'agent';
  const propertiesShown = propertiesDocked ? propertiesOpen : propertiesSheetOpen;
  const setPropertiesShown = propertiesDocked ? setPropertiesOpen : setPropertiesSheetOpen;
  // Chỗ cắm nội dung: Task 10 (view agent → AgentProperties), Task 11 (view issue → IssueProperties).
  const propertiesContent: ReactNode =
    view.kind === 'agent' ? (
      <AgentProperties
        roleSlug={view.roleSlug}
        role={effectiveRoster.find((r) => r.slug === view.roleSlug)}
        trust={(v4State?.trust_roster ?? []).find((t) => t.agent_slug === view.roleSlug)}
        thread={chat.threads[agentThreadKey(view.roleSlug)] ?? null}
        desktopOnline={chat.desktopOnline}
        onJumpToAgentDesk={onJumpToAgentDesk}
      />
    ) : view.kind === 'issue' ? (
      <IssuePropertiesLive
        key={view.taskCode}
        ma={view.taskCode}
        phieu={phieuKq.phieu}
        issue={issueMeta}
        roster={effectiveRoster}
        duAn={duAnV6}
        mucTieu={mucTieuV6}
        role={effectiveRoster.find((r) => r.slug === phieuKq.phieu?.nguoi_nhan)}
        desktopOnline={chat.desktopOnline}
        onOpenTuanNay={() => moDuyetBai(view.taskCode)}
        onJumpToAgentDesk={onJumpToAgentDesk}
        onOpenAgent={(slug) => navigate({ kind: 'agent', roleSlug: slug })}
        onOpenIssue={(code) => navigate({ kind: 'issue', taskCode: code })}
        onDone={() => void refreshSauGhi()}
      />
    ) : null;

  const thuGonLanDo = (id: string): void => {
    const next = new Set(lanDoThuGon);
    next.add(id.trim().toUpperCase());
    setLanDoThuGon(next);
    ghiLanDoThuGon(next);
  };
  const phanQuyetBatLen = async (
    id: string,
    action: HanhDongPhanQuyet,
    note: string,
  ): Promise<void> => {
    setLanDoBan(true);
    try {
      const chu = await ghiPhanQuyet(ctx, id, action, note);
      setLanDoThongBao(chu ? { id, chu } : null);
    } finally {
      setLanDoBan(false);
    }
  };

  return (
    <div
      className={cn(
        'vn-v2-portal relative flex h-full w-full transform-[translateZ(0)] overflow-hidden bg-background text-foreground',
        isDark && 'dark',
      )}
      data-testid="crm-app-shell"
    >
      <SidebarProvider
        open={sidebarOpen}
        onOpenChange={(nextOpen) => setSidebarManualOverride(nextOpen)}
        className="h-full min-h-0 w-full"
        style={SIDEBAR_STYLE}
      >
        <PortalSidebar
          activeView={view}
          onNavigate={navigate}
          onNewIssue={() => moGiaoViec()}
          onOpenCommand={() => setCommandOpen(true)}
          viewLayout={viewLayout}
          onViewLayoutChange={onViewLayoutChange}
          onOpenOnboarding={() => setShowOnboarding(true)}
          onOpenCreateCompany={() => setShowCreateCompany(true)}
          workspaces={workspaces}
          activeCompanySlug={activeCompanySlug}
          switchingCompany={switchingCompany}
          switchingLabel={dangBatCongTy ? 'Đang bật công ty, khoảng một phút...' : undefined}
          tinhTrangCongTy={congTyTrenMay?.cong_ty}
          onPauseCompany={(slug) => void handlePauseCompany(slug)}
          onSwitchCompany={(slug) => void handleSwitchCompany(slug)}
          roster={effectiveRoster}
          chatThreads={chat.threads}
          onAddAgent={() => {
            navigate({ kind: 'page', page: 'org' });
            setOrgThe('them_vai');
          }}
          nhanSu={nhanSuV6}
          badges={{
            inboxCount: inboxCountOf(ctx),
            openTasksCount,
            baiCho: cuaSoBai.soCho,
            dangChay: nhanSuV6.filter((n) =>
              dangChayVai(n.slug, nhanSuV6, chat.threads[agentThreadKey(n.slug)]),
            ).length,
          }}
        />

        {/* Cột giữa: thanh breadcrumb mảnh + vùng đọc cuộn riêng */}
        <SidebarInset className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
          <BreadcrumbBar
            crumbs={crumbs}
            onNavigate={navigate}
            propertiesAvailable={propertiesAvailable}
            propertiesOpen={propertiesShown}
            onToggleProperties={() => setPropertiesShown(!propertiesShown)}
            viewLayout={viewLayout}
            onViewLayoutChange={onViewLayoutChange}
            theme={theme}
            onToggleTheme={toggleTheme}
            loading={loading}
            onRefresh={() => void refreshAll()}
            pendingQuestionsCount={mergedPendingQuestions.length}
            onOpenQuestionModal={() => setQuestionModalMinimized(false)}
            pendingDecisionsCount={pendingDecisionsCount + soTayCho.length + cuaSoQc.soCho}
            onOpenApprovals={() => {
              datSoTayDeSau(new Set());
              datKyNangDeSau(new Set());
              cuaSoQc.moLai();
              const soKhac = soTayCho.length + kyNangCho.length + cuaSoQc.soCho;
              if (moLanDoTuDauTrang(deXuatLanDo, soKhac) === 'hop-thu') {
                navigateSection('approvals');
                return;
              }
              const conLai = new Set<string>();
              setLanDoThuGon(conLai);
              ghiLanDoThuGon(conLai);
            }}
            pendingPostsCount={cuaSoBai.soCho}
            onOpenPosts={() => moDuyetBai()}
            commandOpen={commandOpen}
            onCommandOpenChange={setCommandOpen}
            roster={effectiveRoster}
            tasks={v4State?.tasks ?? []}
            wikiPages={v4State?.wiki_status ?? []}
            onNavigateSection={navigateSection}
            onJumpToAgentDesk={onJumpToAgentDesk}
          />

          <main
            ref={mainScrollRef}
            className="@container/main min-h-0 flex-1 overflow-y-auto p-3.5 pb-20 sm:px-5 sm:py-3.5 md:pb-3.5"
          >
            <div className="mx-auto w-full max-w-380">
              <TeamOpenBanner />
              {/* Sự cố đăng bài phải thấy ngay ở bất kỳ trang nào, kèm nút xử lý. */}
              <DenTrangThaiTuDong onDaDoi={ctx.lichTuan?.onDaDoiTamDung} />
              <DesktopWaitBanner />
              {/* Hộp thư và khung nhắn CEO đã có sẵn thẻ duyệt, không nhắc lại. */}
              {(view.kind === 'page' && view.page === 'inbox') ||
              (view.kind === 'agent' && view.roleSlug === 'ceo') ? null : (
                <DaiNhacDuyetHoSo
                  soCho={hoSoCho.length}
                  onMo={() => {
                    navigateSection('approvals');
                    mainScrollRef.current?.scrollTo({ top: 0 });
                  }}
                />
              )}
              {thongBaoGiao ? (
                <ThongBaoDaGiao
                  dong={thongBaoGiao.dong}
                  ma={thongBaoGiao.ma}
                  moDoanChat={thongBaoGiao.moDoanChat}
                  onMoPhieu={(ma) => {
                    setThongBaoGiao(null);
                    navigate({ kind: 'issue', taskCode: ma });
                  }}
                  onDong={() => setThongBaoGiao(null)}
                />
              ) : null}
              {loiCongTy ? (
                <div
                  role="alert"
                  className="mb-3.5 flex items-center justify-between gap-3 rounded-xl border border-destructive/40 bg-destructive/8 px-4 py-2.5 text-sm"
                  data-testid="v2-loi-cong-ty"
                >
                  <span>{loiCongTy}</span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-8 text-xs"
                    onClick={() => setLoiCongTy('')}
                  >
                    Đóng
                  </Button>
                </div>
              ) : null}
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
                        navigateSection('departments');
                        setOrgThe('luong');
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

              {renderPortalView(view, ctx, navigate, chat.threads, issueMeta, phieuKq, orgThe)}
            </div>
          </main>

          <MobileBottomNav
            activeView={view}
            activeSection={activeSection}
            onNavigate={navigate}
            onSelectSection={navigateSection}
            onNewIssue={() => moGiaoViec()}
            badges={{ inboxCount: inboxCountOf(ctx), openTasksCount }}
          />
        </SidebarInset>

        {/* Cột phải: Thuộc tính của phiếu / nhân sự đang xem */}
        <PropertiesPanel
          open={propertiesAvailable && propertiesShown}
          onOpenChange={setPropertiesShown}
          title="Thuộc tính"
          docked={propertiesDocked}
        >
          {propertiesContent}
        </PropertiesPanel>
        <GiaoViecDialog
          mau={giaoViec}
          roster={effectiveRoster}
          duAn={duAnV6}
          nhanSu={nhanSuV6}
          onClose={() => setGiaoViec(null)}
          onDaGiao={(dong, ma, moDoanChat) => {
            setThongBaoGiao({ dong, ma, moDoanChat });
            void refreshSauGhi();
          }}
        />
      </SidebarProvider>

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
              guiHong={traLoiHong === activeHeadQuestion.question_id}
              onSubmit={(qid, ans) => void handleAnswerQuestion(qid, 'answer', ans)}
              onDelegateToClaude={(qid) => void handleAnswerQuestion(qid, 'claude_tu_quyet', {})}
              onAnswerInDesktop={(qid) => void handleAnswerQuestion(qid, 'delegate_to_claude', {})}
              onMinimize={() => setQuestionModalMinimized(true)}
            />
          ) : null}
        </CredenzaContent>
      </Credenza>

      {/* Làn Đỏ chờ chủ duyệt: bật lên như câu hỏi, nhường câu hỏi của nhân sự AI; Thu gọn thì vẫn chờ ở Hộp thư. */}
      <Credenza
        open={Boolean(deXuatBatLen)}
        onOpenChange={(open) => {
          if (!open && deXuatBatLen) thuGonLanDo(deXuatBatLen.id);
        }}
      >
        <CredenzaContent className="overflow-hidden p-0 sm:max-w-xl" showCloseButton={false}>
          <CredenzaHeader className="sr-only">
            <CredenzaTitle>Đề xuất chờ anh/chị duyệt</CredenzaTitle>
            <CredenzaDescription>
              Duyệt, yêu cầu sửa hoặc bác bỏ đề xuất này; Thu gọn thì đề xuất vẫn chờ ở Hộp thư.
            </CredenzaDescription>
          </CredenzaHeader>
          {deXuatBatLen ? (
            <LanDoBatLen
              key={deXuatBatLen.id}
              className="rounded-none sm:rounded-xl"
              deXuat={deXuatBatLen}
              thuTu={deXuatLanDo.indexOf(deXuatBatLen) + 1}
              tong={deXuatLanDo.length}
              busy={lanDoBan}
              thongBao={lanDoThongBao?.id === deXuatBatLen.id ? lanDoThongBao.chu : undefined}
              onDuyet={(id, note) => void phanQuyetBatLen(id, 'approve', note)}
              onSua={(id, note) => void phanQuyetBatLen(id, 'revise', note)}
              onBacBo={(id, note) => void phanQuyetBatLen(id, 'reject', note)}
              onThuGon={() => thuGonLanDo(deXuatBatLen.id)}
              onMoHopThu={() => {
                thuGonLanDo(deXuatBatLen.id);
                navigateSection('approvals');
              }}
            />
          ) : null}
        </CredenzaContent>
      </Credenza>

      {/* Bài Fanpage chờ duyệt: sau câu hỏi của AI và Làn Đỏ, mỗi lúc một bài; Để sau thì bài vẫn chờ ở trang Tuần này. */}
      <CuaSoDuyetBai
        bo={boDuyetBai}
        cuaSo={cuaSoBai}
        onNhanAiSua={(prefill) => {
          setDienSanTuanNay(prefill);
          navigate({ kind: 'page', page: 'tuan-nay' });
        }}
      />

      {/* Việc cần chủ (phiếu Kẹt chỉ chủ gỡ, hay CHO_CHU): sau câu hỏi của AI, Làn Đỏ và bài chờ duyệt; Để sau thì vẫn ở Hộp thư. */}
      <Credenza
        open={Boolean(canChuBatLen)}
        onOpenChange={(open) => {
          if (!open && canChuBatLen) deSauCanChu(canChuBatLen);
        }}
      >
        <CredenzaContent className="overflow-hidden p-0 sm:max-w-lg" showCloseButton={false}>
          <CredenzaHeader className="sr-only">
            <CredenzaTitle>Cần anh/chị</CredenzaTitle>
            <CredenzaDescription>
              Một việc đang dừng chờ anh/chị: cho chạy lại, huỷ, hoặc nhắn CEO.
            </CredenzaDescription>
          </CredenzaHeader>
          {canChuBatLen ? (
            <TheCanChu
              key={canChuBatLen.ma}
              className="rounded-none border-0 px-5 py-4 sm:rounded-xl"
              phieu={canChuBatLen}
              viTri={{ thuTu: canChuDs.indexOf(canChuBatLen) + 1, tong: canChuDs.length }}
              busy={hanhDongCanChu.dangGui === canChuBatLen.ma}
              thongBao={
                hanhDongCanChu.thongBao?.ma === canChuBatLen.ma
                  ? hanhDongCanChu.thongBao.cau
                  : undefined
              }
              onChoChayLai={(ma) => void hanhDongCanChu.choChayLai(ma)}
              onHuy={(ma) => void hanhDongCanChu.huy(ma)}
              onNhanCeo={hanhDongCanChu.nhanCeo}
              onMoPhieu={(ma) => {
                deSauCanChu(canChuBatLen);
                navigate({ kind: 'issue', taskCode: ma });
              }}
              onDeSau={() => deSauCanChu(canChuBatLen)}
            />
          ) : null}
        </CredenzaContent>
      </Credenza>

      <CuaSoQuangCao bo={cuaSoQc} />

      <CuaSoKyNang
        deXuat={kyNangBatLen}
        thuTu={kyNangBatLen ? kyNangCho.indexOf(kyNangBatLen) + 1 : 0}
        tong={kyNangCho.length}
        onXong={refreshSauGhi}
        onDeSau={() => {
          if (kyNangBatLen) datKyNangDeSau(new Set(kyNangDeSau).add(kyNangBatLen.proposal_code));
        }}
        onMoTaiLieu={() => {
          if (!kyNangBatLen) return;
          datKyNangDeSau(new Set(kyNangDeSau).add(kyNangBatLen.proposal_code));
          handleOpenSkillDoc(kyNangBatLen.skill_slug);
        }}
      />

      <CuaSoLenCap
        mo={moCuaSoLenCap(
          coCuaSoGap || Boolean(kyNangBatLen || soTayBatLen),
          lenCapDeSau,
          lenCapCho,
        )}
        ds={lenCapCho}
        onXong={refreshSauGhi}
        onDeSau={() => datLenCapDeSau(new Set(lenCapCho.map(khoaLenCap)))}
      />

      <CuaSoSoTay
        trang={soTayBatLen}
        thuTu={soTayBatLen ? soTayCho.indexOf(soTayBatLen) + 1 : 0}
        tong={soTayCho.length}
        onXong={refreshSauGhi}
        onDeSau={() => {
          if (soTayBatLen) datSoTayDeSau(new Set(soTayDeSau).add(khoaSoTay(soTayBatLen)));
        }}
        onMoTrang={() => {
          if (!soTayBatLen) return;
          datSoTayDeSau(new Set(soTayDeSau).add(khoaSoTay(soTayBatLen)));
          handleOpenWikiDoc(soTayBatLen.page_name);
        }}
      />

      <TaoNhanhDialog
        loai={taoNhanh}
        onClose={() => setTaoNhanh(null)}
        onRefresh={refreshSauGhi}
        onDaTao={(id) => {
          const loai = taoNhanh;
          setTaoNhanh(null);
          navigate(
            loai === 'muc_tieu' ? { kind: 'goal', mucTieuId: id } : { kind: 'project', duAnId: id },
          );
        }}
      />

      <OnboardingModalV2
        open={showOnboarding}
        nganhMacDinh={workspaces.find((w) => w.slug === activeCompanySlug)?.industry_template}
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
        onCreated={({ activeSlug, workspacePath, displayName, ceoSession, chayRieng }) => {
          setShowCreateCompany(false);
          const viec: SauKhiVao = {
            thuMuc: ceoSession?.thu_muc || workspacePath,
            ten: displayName,
            cach: ceoSession?.cach ?? 'thu_cong',
            deeplink: ceoSession?.deeplink,
            tuMo: laTrenMayChu(window.location.hostname),
          };
          if (chayRieng) {
            // Công ty mới có máy chủ riêng: nhớ lời nhắn, bật nó lên rồi mở trang của nó. Công ty này chạy tiếp.
            // Mở Claude Desktop ở trang mới: hộp hỏi của trình duyệt sẽ tắt mất nếu trang tải lại giữa chừng.
            nhoSauKhiVao(viec);
            void handleSwitchCompany(activeSlug).then((daSang) => {
              const con = daSang ? null : laySauKhiVao();
              if (con) baoMoDoanChatCeo(con);
            });
            return;
          }
          seenTaskCodesRef.current = null;
          lastDispatchedSlugsRef.current = new Set();
          setDispatchedSlugs(null);
          setActiveCompanySlug(activeSlug);
          baoMoDoanChatCeo(viec);
          setShowOnboarding(true);
          void refreshAll();
        }}
      />
    </div>
  );
}
