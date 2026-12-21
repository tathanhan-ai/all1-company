// typescript ~5.9 / src/portal-v2/features/knowledge-backup/KnowledgeBackupPage.tsx / Humanized Company Handbook + Safe Backup + Guided Lead Scorer
import {
  createSkillProposalApi,
  fetchSkillDetailApi,
  fetchWikiPageContent,
  postJson,
  recallMemoriesApi,
  requestWikiDraftApi,
  resolveWikiContentState,
  rollbackSkillOverlayApi,
  saveBackupConfigApi,
  saveWikiPageApi,
  type SkillDetailPayload,
  testGithubBackupConnectionApi,
} from '@v2/api/portalApi.js';
import {
  buildFileTree,
  type FileTreeBadge,
  WorkspaceFileTree,
} from '@v2/components/file-tree/WorkspaceFileTree.js';
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { QuangCaoCaiDatCard } from '@v2/components/quang-cao/QuangCaoCaiDatCard.js';
import { TelegramCard } from '@v2/components/telegram/TelegramCard.js';
import { TuXaCard } from '@v2/components/tu-xa/TuXaCard.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import {
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import {
  formatRoleDisplayName,
  formatSkillDisplayName,
  formatWikiDocMeta,
} from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  AlertTriangle,
  Archive,
  BookOpenCheck,
  CheckCircle2,
  CloudUpload,
  Download,
  ExternalLink,
  FileSearch,
  FolderTree,
  Globe,
  Megaphone,
  MessageSquareQuote,
  Pencil,
  RotateCcw,
  ShieldCheck,
  Smartphone,
  Sparkles,
} from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

import type { MemoryRecallItem } from '../../../crm/crmTypes.js';

const URGENCY_OPTIONS = [
  { label: 'Cần triển khai gấp (≤ 7 ngày)', days: 5 },
  { label: 'Trong tháng này (≤ 30 ngày)', days: 20 },
  { label: 'Đang tìm hiểu trước', days: 45 },
] as const;

const BUYER_ROLE_OPTIONS = [
  { label: 'Chủ doanh nghiệp / Người quyết', role: 'owner' },
  { label: 'Quản lý phòng ban', role: 'manager' },
  { label: 'Nhân viên hỏi thông tin', role: 'staff' },
] as const;

export function KnowledgeBackupPage({
  ctx,
  defaultTab = 'wiki_tree',
  initialSkillDetail = null,
}: {
  ctx: PortalV2Context;
  defaultTab?: 'wiki_tree' | 'backup_hub' | 'memory_sales' | 'tu_xa' | 'telegram' | 'quang_cao';
  initialSkillDetail?: SkillDetailPayload | null;
}) {
  const wikiPages = useMemo(
    () => ctx.v4State?.wiki_status ?? [],
    [ctx.v4State?.wiki_status],
  );
  const [selectedPath, setSelectedPath] = useState<string>(() => {
    if (ctx.selectedKnowledgePath) return ctx.selectedKnowledgePath;
    return wikiPages[0] ? `wiki/${wikiPages[0].page_name}` : 'HO-SO-CAI-TIEN-LUONG.md';
  });
  const [expandedDirs, setExpandedDirs] = useState<Set<string>>(() => {
    if (ctx.selectedKnowledgePath?.startsWith('.claude/skills/')) {
      const parts = ctx.selectedKnowledgePath.split('/');
      return new Set(['wiki', '.claude', '.claude/skills', `.claude/skills/${parts[2] ?? ''}`]);
    }
    return new Set(['wiki']);
  });
  const [wikiContent, setWikiContent] = useState<string>('');
  const [docViewMode, setDocViewMode] = useState<'reader' | 'raw'>('reader');
  const [isEditingWiki, setIsEditingWiki] = useState(false);
  const [wikiDraftText, setWikiDraftText] = useState('');
  const [showAiDraftBar, setShowAiDraftBar] = useState(false);
  const [aiDraftInstruction, setAiDraftInstruction] = useState('');
  const [wikiNotice, setWikiNotice] = useState('');
  const [wikiWarn, setWikiWarn] = useState('');
  const [skillDetail, setSkillDetail] = useState<SkillDetailPayload | null>(initialSkillDetail);
  const [skillViewTab, setSkillViewTab] = useState<'overlay' | 'base' | 'history'>('overlay');
  const [newSkillNote, setNewSkillNote] = useState('');
  const [newSkillSection, setNewSkillSection] = useState<'workflow_notes' | 'extra_checks'>(
    'workflow_notes',
  );
  const [skillActionNotice, setSkillActionNotice] = useState('');
  const [skillActionWarn, setSkillActionWarn] = useState('');
  const [filePickerOpen, setFilePickerOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  // Company memory search
  const [recallQuery, setRecallQuery] = useState('');
  const [recallAsOf, setRecallAsOf] = useState('');
  const [recallResults, setRecallResults] = useState<MemoryRecallItem[]>([]);

  // GitHub & Backup Hub config
  const [githubRepo, setGithubRepo] = useState(ctx.backupStatus?.github?.repo ?? '');
  const [githubToken, setGithubToken] = useState('');
  const [githubBranch, setGithubBranch] = useState(ctx.backupStatus?.github?.branch ?? 'main');
  const [hubUrl, setHubUrl] = useState(ctx.backupStatus?.hub_url ?? '');
  const [hubToken, setHubToken] = useState('');
  const [backupNotice, setBackupNotice] = useState('');
  const [backupWarn, setBackupWarn] = useState('');

  // Guided Non-Tech Lead Scorecard (exact FastAPI LeadScoreRequest schema)
  const [hasSpecificPain, setHasSpecificPain] = useState(true);
  const [urgencyDays, setUrgencyDays] = useState<number>(5);
  const [buyerRole, setBuyerRole] = useState<string>('owner');
  const [budgetConfirmed, setBudgetConfirmed] = useState(true);
  const [vatRequired, setVatRequired] = useState(false);
  const [leadNote, setLeadNote] = useState('');
  const [leadResult, setLeadResult] = useState<{
    tier?: string;
    total_score?: number;
    recommended_action?: string;
    next_action?: string;
  } | null>(null);

  useEffect(() => {
    if (ctx.backupStatus?.hub_url && !hubUrl) {
      setHubUrl(ctx.backupStatus.hub_url);
    }
  }, [ctx.backupStatus?.hub_url, hubUrl]);

  useEffect(() => {
    if (ctx.selectedKnowledgePath) {
      setSelectedPath(ctx.selectedKnowledgePath);
      if (ctx.selectedKnowledgePath.startsWith('.claude/skills/')) {
        const slug = ctx.selectedKnowledgePath.split('/')[2] ?? '';
        setExpandedDirs((prev) => {
          const next = new Set(prev);
          next.add('.claude');
          next.add('.claude/skills');
          if (slug) next.add(`.claude/skills/${slug}`);
          return next;
        });
      }
    }
  }, [ctx.selectedKnowledgePath]);

  useEffect(() => {
    setIsEditingWiki(false);
    setShowAiDraftBar(false);
    setWikiNotice('');
    setWikiWarn('');
    if (!selectedPath.startsWith('wiki/')) return;
    const pageName = selectedPath.slice('wiki/'.length);
    void fetchWikiPageContent(pageName).then((res) => {
      if (res?.content) setWikiContent(res.content);
    });
  }, [selectedPath]);

  useEffect(() => {
    if (!selectedPath.startsWith('.claude/skills/')) return;
    const slug = selectedPath.split('/')[2] ?? '';
    if (!slug) return;
    setSkillActionNotice('');
    setSkillActionWarn('');
    void fetchSkillDetailApi(slug).then((detail) => {
      if (detail) setSkillDetail(detail);
    });
  }, [selectedPath]);

  const { treeNodes, treeBadges, treeLabels } = useMemo(() => {
    const files: Record<string, boolean> = {
      'HO-SO-CAI-TIEN-LUONG.md': true,
    };
    const badges: Record<string, FileTreeBadge> = {
      'HO-SO-CAI-TIEN-LUONG.md': { label: 'Tổng kết', status: 'info' },
    };
    const labels: Record<string, string> = {
      'HO-SO-CAI-TIEN-LUONG.md': 'Báo cáo Cải tiến & Bài học Vận hành',
      wiki: 'Sổ tay Doanh nghiệp (13 trang)',
      '.claude': 'Thư viện Quy trình AI',
      '.claude/skills': `Kỹ năng Nghiệp vụ (${ctx.skillsCatalog.length})`,
    };
    for (const w of wikiPages) {
      const p = `wiki/${w.page_name}`;
      files[p] = true;
      labels[p] = formatWikiDocMeta(w.page_name).title;
      const state = resolveWikiContentState(w);
      if (state === 'approved') {
        badges[p] = { label: 'Đã duyệt', status: 'ok' };
      } else if (state === 'drafting') {
        badges[p] = { label: 'Đang soạn', status: 'info' };
      } else if (state === 'pending_review') {
        badges[p] = { label: 'Chờ duyệt', status: 'warning' };
      } else if (state === 'living_empty') {
        badges[p] = { label: 'Tự tích lũy', status: 'info' };
      } else {
        badges[p] = { label: 'Chưa soạn', status: 'pending' };
      }
    }
    for (const s of ctx.skillsCatalog) {
      const dirPath = `.claude/skills/${s.slug}`;
      const p = `${dirPath}/SKILL.md`;
      const humanSkill = formatSkillDisplayName(s.slug, s.name);
      files[p] = true;
      labels[dirPath] = humanSkill;
      labels[p] = `Hướng dẫn: ${humanSkill}`;
      if (s.customized) {
        badges[p] = { label: 'Riêng công ty', status: 'info' };
      }
    }
    return { treeNodes: buildFileTree(files), treeBadges: badges, treeLabels: labels };
  }, [wikiPages, ctx.skillsCatalog]);

  const toggleDir = (dirPath: string) => {
    setExpandedDirs((prev) => {
      const next = new Set(prev);
      if (next.has(dirPath)) next.delete(dirPath);
      else next.add(dirPath);
      return next;
    });
  };

  const handleNavigateDocPath = (targetPath: string) => {
    setSelectedPath(targetPath);
    if (targetPath.startsWith('wiki/')) {
      setExpandedDirs((prev) => new Set(prev).add('wiki'));
    } else if (targetPath.startsWith('.claude/skills/')) {
      const slug = targetPath.split('/')[2] ?? '';
      setExpandedDirs((prev) => {
        const next = new Set(prev);
        next.add('.claude');
        next.add('.claude/skills');
        if (slug) next.add(`.claude/skills/${slug}`);
        return next;
      });
    }
  };

  const selectedWikiItem = useMemo(() => {
    if (!selectedPath.startsWith('wiki/')) return null;
    const pageName = selectedPath.slice('wiki/'.length);
    return wikiPages.find((w) => w.page_name === pageName) ?? null;
  }, [selectedPath, wikiPages]);

  const selectedWikiState = useMemo(
    () => (selectedWikiItem ? resolveWikiContentState(selectedWikiItem) : null),
    [selectedWikiItem],
  );

  const emptyCoreCount = useMemo(
    () => wikiPages.filter((w) => resolveWikiContentState(w) === 'empty_template').length,
    [wikiPages],
  );

  const selectedWikiAssigneeLabel = useMemo(() => {
    if (!selectedWikiItem) return 'nhân sự AI';
    const slug = selectedWikiItem.effective_assignee || selectedWikiItem.owner_role;
    return formatRoleDisplayName(slug);
  }, [selectedWikiItem]);

  const handleApproveWiki = async () => {
    if (!selectedPath.startsWith('wiki/')) return;
    const pageName = selectedPath.slice('wiki/'.length);
    setBusy(true);
    setWikiWarn('');
    try {
      const res = await postJson<{ detail?: string; ceo_copy_command?: string }>(
        '/api/v4/wiki/approve',
        { page_name: pageName, approver: 'CEO' },
      );
      if (!res.ok) {
        setWikiWarn(res.data.detail || 'Trang chưa đủ dữ liệu để xác nhận chuẩn.');
        return;
      }
      setWikiNotice('Đã xác nhận thông tin chuẩn và đồng bộ vào bộ nhớ chung của đội AI.');
      const refreshed = await fetchWikiPageContent(pageName);
      if (refreshed?.content) setWikiContent(refreshed.content);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleStartEditWiki = () => {
    setWikiDraftText(wikiContent || `# ${docMeta.title}\n\n`);
    setIsEditingWiki(true);
    setShowAiDraftBar(false);
    setWikiWarn('');
    setWikiNotice('');
  };

  const handleSaveWikiEdit = async (approveImmediately: boolean) => {
    if (!selectedPath.startsWith('wiki/')) return;
    const pageName = selectedPath.slice('wiki/'.length);
    setBusy(true);
    setWikiWarn('');
    try {
      const res = await saveWikiPageApi({
        page_name: pageName,
        content: wikiDraftText,
        approve_immediately: approveImmediately,
      });
      if (!res.ok) {
        setWikiWarn(res.data.detail || 'Không thể lưu trang Sổ tay.');
        return;
      }
      setWikiContent(wikiDraftText);
      setIsEditingWiki(false);
      setWikiNotice(
        approveImmediately
          ? 'Đã lưu và xác nhận thông tin chuẩn.'
          : 'Đã lưu bản nháp (trạng thái Chờ duyệt).',
      );
      const refreshed = await fetchWikiPageContent(pageName);
      if (refreshed?.content) setWikiContent(refreshed.content);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleRequestAiDraft = async (opts?: { batchEmptyCore?: boolean; note?: string }) => {
    setBusy(true);
    setWikiWarn('');
    try {
      const pageName =
        !opts?.batchEmptyCore && selectedPath.startsWith('wiki/')
          ? selectedPath.slice('wiki/'.length)
          : undefined;
      const res = await requestWikiDraftApi({
        page_name: pageName,
        batch_empty_core: opts?.batchEmptyCore,
        instruction_note: opts?.note ?? aiDraftInstruction,
      });
      if (!res.ok) {
        setWikiWarn(res.data.detail || 'Chưa thể gửi yêu cầu soạn Sổ tay.');
        return;
      }
      setShowAiDraftBar(false);
      setAiDraftInstruction('');
      const count = res.data.tasks?.length ?? 0;
      const activeDesktop = res.data.desktop_sessions?.active_count ?? 0;
      setWikiNotice(
        activeDesktop > 0
          ? `Đã giao ${count} phiếu soạn Sổ tay sang phiên Claude Desktop (${activeDesktop} khung chat đang mở). Bản nháp xong sẽ tự hiện ở mục Phê duyệt.`
          : `Đã tạo ${count} phiếu và xếp vào hàng chờ cho ＠[CEO] trên Claude Desktop. Ngay khi Claude Desktop mở thư mục công ty, nhân sự sẽ tự nhận soạn.`,
      );
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleRecallMemory = async () => {
    if (!recallQuery.trim()) return;
    setBusy(true);
    try {
      const items = await recallMemoriesApi({
        query: recallQuery,
        as_of: recallAsOf || undefined,
        verified_only: false,
      });
      setRecallResults(items);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (ctx.backupStatus?.github?.repo !== undefined) {
      setGithubRepo(ctx.backupStatus.github.repo);
    }
    if (ctx.backupStatus?.github?.branch) {
      setGithubBranch(ctx.backupStatus.github.branch);
    }
    if (ctx.backupStatus?.hub_url !== undefined) {
      setHubUrl(ctx.backupStatus.hub_url);
    }
  }, [
    ctx.backupStatus?.github?.repo,
    ctx.backupStatus?.github?.branch,
    ctx.backupStatus?.hub_url,
  ]);

  const handleTestGithubConnection = async () => {
    setBusy(true);
    setBackupWarn('');
    setBackupNotice('');
    try {
      const res = await testGithubBackupConnectionApi({
        github_repo: githubRepo,
        github_token: githubToken || undefined,
        github_branch: githubBranch,
      });
      if (!res.ok) {
        setBackupWarn(res.data.detail || 'Không thể kết nối tới kho GitHub đã nhập.');
        return;
      }
      const rem = res.data.token_days_remaining;
      const expNote =
        typeof rem === 'number'
          ? ` (mã còn hiệu lực ${rem} ngày)`
          : ' (mã không giới hạn thời hạn)';
      setBackupNotice(`Kết nối thành công tới kho ${res.data.repo}${expNote}!`);
    } finally {
      setBusy(false);
    }
  };

  const handleSaveBackupConfig = async () => {
    setBusy(true);
    setBackupWarn('');
    setBackupNotice('');
    try {
      const res = await saveBackupConfigApi({
        github_repo: githubRepo,
        github_token: githubToken || null,
        github_branch: githubBranch,
        hub_url: hubUrl,
        hub_token: hubToken || null,
      });
      if (!res.ok) {
        setBackupWarn(res.data.detail || 'Cấu hình sao lưu chưa hợp lệ.');
        return;
      }
      setGithubToken('');
      setHubToken('');
      setBackupNotice('Đã lưu cấu hình kho GitHub riêng của doanh nghiệp an toàn.');
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleDisconnectGithub = async () => {
    setBusy(true);
    setBackupWarn('');
    setBackupNotice('');
    try {
      const res = await saveBackupConfigApi({
        github_repo: '',
        github_branch: githubBranch,
        clear_github_token: true,
        hub_url: hubUrl,
      });
      if (!res.ok) {
        setBackupWarn(res.data.detail || 'Không thể gỡ mã kết nối GitHub.');
        return;
      }
      setGithubRepo('');
      setGithubToken('');
      setBackupNotice('Đã gỡ mã kết nối và ngắt liên kết kho GitHub.');
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleCreateSnapshot = async (syncNow: boolean) => {
    setBusy(true);
    setBackupWarn('');
    setBackupNotice('');
    try {
      const res = await postJson<{
        snapshot?: { bundle_filename?: string };
        github_sync?: {
          ok?: boolean;
          configured?: boolean;
          status?: string;
          commit_url?: string;
          error?: string;
        };
      }>('/api/v4/backup/create', { sync_now: syncNow });
      const gh = res.data.github_sync;
      if (gh?.configured && gh.ok === false) {
        setBackupWarn(
          `Đã tạo gói .zip trên máy nhưng đồng bộ GitHub gặp lỗi: ${gh.error || 'Kiểm tra lại quyền Token'}.`,
        );
      } else if (gh?.configured && gh.ok) {
        setBackupNotice(
          gh.status === 'up_to_date'
            ? 'Đã chụp gói .zip mới; kho GitHub đã ở phiên bản mới nhất.'
            : 'Đã sao lưu thành công lên kho GitHub riêng (cập nhật nhánh main + gói chuyển VPS latest-backup)!',
        );
      } else {
        setBackupNotice(
          `Đã đóng gói thành công ${res.data.snapshot?.bundle_filename ?? 'gói sao lưu .zip'}!`,
        );
      }
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleScoreLead = async () => {
    setBusy(true);
    try {
      const res = await postJson<{
        tier?: string;
        total_score?: number;
        recommended_action?: string;
        next_action?: string;
      }>('/api/sales/score-lead', {
        has_specific_operational_pain: hasSpecificPain,
        urgency_days: urgencyDays,
        buyer_role: buyerRole,
        budget_fit_confirmed: budgetConfirmed,
        vat_invoice_required: vatRequired,
      });
      setLeadResult(res.data);
    } finally {
      setBusy(false);
    }
  };

  const snapshots = useMemo(
    () => ctx.backupStatus?.snapshots ?? [],
    [ctx.backupStatus?.snapshots],
  );
  const snapshotsPage = useClientPagination(snapshots, 6);
  const recallPage = useClientPagination(recallResults, 6);
  const selectedSkill = selectedPath.startsWith('.claude/skills/')
    ? ctx.skillsCatalog.find((s) => `.claude/skills/${s.slug}/SKILL.md` === selectedPath)
    : undefined;
  const activeSkillDetail =
    selectedSkill && skillDetail?.slug === selectedSkill.slug ? skillDetail : null;
  const selectedSkillTitle = selectedSkill
    ? formatSkillDisplayName(selectedSkill.slug, selectedSkill.name)
    : null;
  const knownSkillSlugs = useMemo(
    () => new Set(ctx.skillsCatalog.map((s) => s.slug)),
    [ctx.skillsCatalog],
  );
  const docMeta = formatWikiDocMeta(selectedPath);

  const handleProposeSkillOverlay = async () => {
    if (!selectedSkill || !newSkillNote.trim()) return;
    setBusy(true);
    try {
      const res = await createSkillProposalApi({
        skill_slug: selectedSkill.slug,
        proposed_bullet: newSkillNote,
        target_section: newSkillSection,
        reason_evidence: 'Chủ doanh nghiệp thêm trực tiếp từ Tủ Tài Liệu',
      });
      if (res.data.route === 'wiki_fact_redirect' || res.data.route === 'blocked_secret') {
        setSkillActionNotice('');
        setSkillActionWarn(
          res.data.message ||
            `Vui lòng cập nhật dữ kiện này tại ${res.data.suggested_wiki_page ?? 'wiki/san-pham.md'}.`,
        );
        return;
      }
      setSkillActionWarn('');
      setNewSkillNote('');
      setSkillActionNotice(
        `Đã tạo đề xuất ${res.data.proposal_code ?? ''} — sang mục Cần Chủ Duyệt để xác nhận áp dụng.`,
      );
      const refreshed = await fetchSkillDetailApi(selectedSkill.slug);
      if (refreshed) setSkillDetail(refreshed);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleRollbackSkillOverlay = async () => {
    if (!selectedSkill) return;
    setBusy(true);
    try {
      await rollbackSkillOverlayApi(selectedSkill.slug);
      setSkillActionWarn('');
      setSkillActionNotice('Đã khôi phục thành công chuẩn riêng về phiên bản liền trước.');
      const refreshed = await fetchSkillDetailApi(selectedSkill.slug);
      if (refreshed) setSkillDetail(refreshed);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-3" data-testid="v2-knowledge-backup-page">
      <Tabs defaultValue={defaultTab} className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TabsList>
            <TabsTrigger value="wiki_tree" className="gap-1.5 text-xs">
              <FolderTree className="size-3.5" aria-hidden="true" />
              Sổ tay doanh nghiệp ({wikiPages.length})
            </TabsTrigger>
            <TabsTrigger value="backup_hub" className="gap-1.5 text-xs">
              <Archive className="size-3.5" aria-hidden="true" />
              Sao lưu ({snapshots.length})
            </TabsTrigger>
            <TabsTrigger value="memory_sales" className="gap-1.5 text-xs">
              <MessageSquareQuote className="size-3.5" aria-hidden="true" />
              Tra cứu và chấm điểm khách
            </TabsTrigger>
            <TabsTrigger value="tu_xa" className="gap-1.5 text-xs">
              <Globe className="size-3.5" aria-hidden="true" />
              Truy cập từ xa
            </TabsTrigger>
            <TabsTrigger value="telegram" className="gap-1.5 text-xs">
              <Smartphone className="size-3.5" aria-hidden="true" />
              Bot Telegram
            </TabsTrigger>
            <TabsTrigger value="quang_cao" className="gap-1.5 text-xs">
              <Megaphone className="size-3.5" aria-hidden="true" />
              Quảng cáo Facebook
            </TabsTrigger>
          </TabsList>

          <div className="hidden items-center gap-2 text-xs xl:flex">
            {snapshots[0] ? (
              <Badge variant={snapshots[0].sync_status === 'synced' ? 'default' : 'secondary'}>
                Bản sao lưu gần nhất: {snapshots[0].bundle_filename}
              </Badge>
            ) : (
              <span className="text-muted-foreground">Chưa tạo bản sao lưu đầu tiên</span>
            )}
          </div>
        </div>

        {/* Tab 1: Company Handbook + Markdown Inspector */}
        <TabsContent value="wiki_tree" className="space-y-3 @3xl/main:space-y-0">
          <div className="flex items-center justify-between gap-2 rounded-xl border bg-card p-2.5 @3xl/main:hidden">
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                <BookOpenCheck className="size-4 shrink-0 text-primary" aria-hidden="true" />
                <span className="truncate">{selectedSkillTitle || docMeta.title}</span>
              </div>
              <div className="ps-5.5 text-[11px] text-muted-foreground">
                {docMeta.subtitle}
              </div>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-8 shrink-0 gap-1.5 text-xs"
              data-testid="wiki-mobile-picker-btn"
              onClick={() => setFilePickerOpen(true)}
            >
              <FolderTree className="size-3.5" aria-hidden="true" />
              <span>Đổi tài liệu</span>
            </Button>
          </div>

          <div className="grid gap-4 @3xl/main:grid-cols-12">
            <Card className="hidden py-3.5 @3xl/main:col-span-4 @3xl/main:flex @3xl/main:h-[calc(100dvh-9.75rem)] @3xl/main:overflow-hidden">
              <CardHeader className="shrink-0 space-y-2 px-4 pb-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                      <BookOpenCheck className="size-4 text-primary" aria-hidden="true" />
                      Tài liệu doanh nghiệp
                    </CardTitle>
                    <CardDescription className="mt-0.5 text-xs">
                      Chọn một tài liệu bên dưới để đọc nội dung và xác nhận thông tin chuẩn cho đội AI.
                    </CardDescription>
                  </div>
                </div>
                {emptyCoreCount > 0 ? (
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    disabled={busy}
                    onClick={() => void handleRequestAiDraft({ batchEmptyCore: true })}
                    className="h-7 w-full justify-center gap-1.5 text-xs"
                    data-testid="batch-draft-empty-wiki-btn"
                  >
                    <Sparkles className="size-3.5 text-primary" aria-hidden="true" />
                    Giao AI soạn trang trống ({emptyCoreCount})
                  </Button>
                ) : null}
              </CardHeader>
              <CardContent className="min-h-0 flex-1 overflow-y-auto px-2">
                <WorkspaceFileTree
                  nodes={treeNodes}
                  selectedFile={selectedPath}
                  expandedDirs={expandedDirs}
                  onToggleDir={toggleDir}
                  onSelectFile={setSelectedPath}
                  fileBadges={treeBadges}
                  nodeLabels={treeLabels}
                />
              </CardContent>
            </Card>

            <Card className="py-3.5 @3xl/main:col-span-8 @3xl/main:h-[calc(100dvh-9.75rem)] @3xl/main:overflow-hidden">
              <CardHeader className="flex shrink-0 flex-row flex-wrap items-center justify-between gap-2 pb-1.5">
                <div>
                  <CardTitle className="text-base font-semibold text-foreground">
                    {selectedSkillTitle ?? docMeta.title}
                  </CardTitle>
                  <CardDescription className="mt-0.5 text-xs">
                    {selectedSkill
                      ? `Quy trình nghiệp vụ · ${selectedSkill.customized ? 'Đã chỉnh riêng cho công ty' : 'Bản chuẩn'}`
                      : docMeta.subtitle}
                    {docViewMode === 'raw' ? (
                      <>
                        {' '}
                        · <span className="font-mono text-[11px] opacity-75">{selectedPath}</span>
                      </>
                    ) : null}
                  </CardDescription>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <div
                    className="inline-flex rounded-lg border bg-muted/30 p-0.5 text-xs"
                    role="group"
                    aria-label="Chế độ hiển thị tài liệu"
                  >
                    <button
                      type="button"
                      data-testid="doc-mode-reader"
                      onClick={() => setDocViewMode('reader')}
                      className={cn(
                        'rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors',
                        docViewMode === 'reader'
                          ? 'bg-background text-foreground shadow-xs'
                          : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      Bản dễ đọc
                    </button>
                    <button
                      type="button"
                      data-testid="doc-mode-raw"
                      onClick={() => setDocViewMode('raw')}
                      className={cn(
                        'rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors',
                        docViewMode === 'raw'
                          ? 'bg-background text-foreground shadow-xs'
                          : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      Xem mã gốc
                    </button>
                  </div>

                  {selectedPath.startsWith('wiki/') ? (
                    selectedWikiState === 'approved' ? (
                      <>
                        <Badge
                          variant="outline"
                          className="h-8 gap-1.5 border-emerald-500/40 bg-emerald-500/10 px-3 text-xs font-medium text-emerald-700 dark:text-emerald-300"
                        >
                          <CheckCircle2 className="size-3.5" aria-hidden="true" />
                          Đã xác nhận chuẩn
                        </Badge>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={busy}
                          onClick={handleStartEditWiki}
                          className="gap-1.5 text-xs"
                        >
                          <Pencil className="size-3.5" aria-hidden="true" />
                          Sửa nội dung
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          disabled={busy}
                          onClick={() => setShowAiDraftBar((v) => !v)}
                          className="gap-1.5 text-xs"
                        >
                          <Sparkles className="size-3.5" aria-hidden="true" />
                          Nhờ AI cập nhật
                        </Button>
                      </>
                    ) : selectedWikiState === 'pending_review' ? (
                      <>
                        <Button
                          type="button"
                          size="sm"
                          disabled={busy}
                          onClick={() => void handleApproveWiki()}
                          className="gap-1.5"
                        >
                          <CheckCircle2 className="size-3.5" aria-hidden="true" />
                          Xác nhận thông tin chuẩn
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={busy}
                          onClick={handleStartEditWiki}
                          className="gap-1.5 text-xs"
                        >
                          <Pencil className="size-3.5" aria-hidden="true" />
                          Sửa trực tiếp
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          disabled={busy}
                          onClick={() => setShowAiDraftBar((v) => !v)}
                          className="gap-1.5 text-xs"
                        >
                          <Sparkles className="size-3.5" aria-hidden="true" />
                          Nhờ AI viết lại
                        </Button>
                      </>
                    ) : selectedWikiState === 'drafting' ? (
                      <>
                        <Badge
                          variant="outline"
                          className="h-8 gap-1.5 border-primary/40 bg-primary/10 px-3 text-xs font-medium text-primary"
                        >
                          <Sparkles className="size-3.5" aria-hidden="true" />
                          Đang chờ nhân sự AI soạn
                          {selectedWikiItem?.active_task_code
                            ? ` (${selectedWikiItem.active_task_code})`
                            : ''}
                        </Badge>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={busy}
                          onClick={handleStartEditWiki}
                          className="gap-1.5 text-xs"
                        >
                          <Pencil className="size-3.5" aria-hidden="true" />
                          Tự điền trực tiếp
                        </Button>
                      </>
                    ) : (
                      <>
                        <Button
                          type="button"
                          size="sm"
                          disabled={busy}
                          onClick={() => void handleRequestAiDraft()}
                          className="gap-1.5 text-xs"
                        >
                          <Sparkles className="size-3.5" aria-hidden="true" />
                          Giao {selectedWikiAssigneeLabel} soạn trang này
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={busy}
                          onClick={handleStartEditWiki}
                          className="gap-1.5 text-xs"
                        >
                          <Pencil className="size-3.5" aria-hidden="true" />
                          Tự điền trực tiếp
                        </Button>
                      </>
                    )
                  ) : selectedSkill && activeSkillDetail?.can_rollback ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={busy}
                      onClick={() => void handleRollbackSkillOverlay()}
                      className="gap-1.5 text-xs"
                    >
                      <RotateCcw className="size-3.5" aria-hidden="true" />
                      Khôi phục bản trước
                    </Button>
                  ) : null}
                </div>
              </CardHeader>
              <CardContent className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
                {selectedSkill ? (
                  <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden" data-testid="skill-full-inspector">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(
                        [
                          {
                            id: 'overlay',
                            label: activeSkillDetail?.has_overlay
                              ? `Chuẩn riêng công ty (v${activeSkillDetail.overlay_version || 1})`
                              : 'Chuẩn riêng công ty (chưa thêm)',
                          },
                          { id: 'base', label: 'Quy trình chuẩn gốc (SKILL.md)' },
                          {
                            id: 'history',
                            label: `Lịch sử tinh chỉnh (${activeSkillDetail?.ledger_history.length ?? 0})`,
                          },
                        ] as const
                      ).map((t) => (
                        <button
                          key={t.id}
                          type="button"
                          onClick={() => setSkillViewTab(t.id)}
                          className={cn(
                            'rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                            skillViewTab === t.id
                              ? 'border-primary bg-primary text-primary-foreground'
                              : 'bg-muted/30 text-foreground hover:border-primary/40',
                          )}
                        >
                          {t.label}
                        </button>
                      ))}
                    </div>

                    {skillViewTab === 'overlay' ? (
                      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
                        {docViewMode === 'reader' ? (
                          <ExecutiveMarkdownReader
                            markdown={
                              activeSkillDetail?.overlay_markdown ||
                              `# ${selectedSkillTitle}\n\nChưa có lưu ý riêng cho công ty. Đội AI đang thực hiện theo bản chuẩn gốc (bấm sang thẻ **Quy trình chuẩn gốc** để đọc đầy đủ 10 mục).`
                            }
                            documentPath={selectedPath}
                            onNavigatePath={handleNavigateDocPath}
                            knownSkillSlugs={knownSkillSlugs}
                            className="min-h-0 flex-1"
                          />
                        ) : (
                          <pre className="min-h-0 flex-1 overflow-auto rounded-lg border bg-muted/30 p-3.5 text-xs leading-relaxed whitespace-pre-wrap text-foreground">
                            {activeSkillDetail?.overlay_markdown ||
                              `# ${selectedSkillTitle}\n\nChưa có lưu ý riêng cho công ty. Đội AI đang thực hiện theo bản chuẩn gốc (bấm sang thẻ "Quy trình chuẩn gốc" để đọc đầy đủ 10 mục).`}
                          </pre>
                        )}

                        <div className="shrink-0 space-y-2 rounded-lg border bg-muted/20 p-3 text-xs">
                          <div className="font-semibold text-foreground">
                            Thêm lưu ý riêng cho kỹ năng này
                          </div>
                          <div className="flex flex-wrap gap-2">
                            <select
                              value={newSkillSection}
                              onChange={(e) =>
                                setNewSkillSection(
                                  e.target.value as 'workflow_notes' | 'extra_checks',
                                )
                              }
                              className="h-8 rounded-md border bg-background px-2 text-xs text-foreground"
                            >
                              <option value="workflow_notes">Lưu ý bước làm riêng</option>
                              <option value="extra_checks">Tiêu chí kiểm bổ sung</option>
                            </select>
                            <Input
                              value={newSkillNote}
                              onChange={(e) => setNewSkillNote(e.target.value)}
                              placeholder="VD: Luôn xưng Tụi mình và nhắc rõ phạm vi giao nội thành..."
                              className="h-8 min-w-52 flex-1 text-xs"
                            />
                            <Button
                              type="button"
                              size="sm"
                              className="h-8 text-xs"
                              disabled={busy || !newSkillNote.trim()}
                              onClick={() => void handleProposeSkillOverlay()}
                            >
                              Tạo đề xuất áp dụng
                            </Button>
                          </div>
                          {skillActionWarn ? (
                            <p className="font-medium text-amber-800 dark:text-amber-300">
                              {skillActionWarn}
                            </p>
                          ) : null}
                          {skillActionNotice ? (
                            <p className="font-medium text-emerald-700 dark:text-emerald-300">
                              {skillActionNotice}
                            </p>
                          ) : null}
                        </div>
                      </div>
                    ) : skillViewTab === 'base' ? (
                      docViewMode === 'reader' ? (
                        <ExecutiveMarkdownReader
                          markdown={
                            activeSkillDetail?.skill_markdown ||
                            `# ${selectedSkillTitle}\n\n${selectedSkill.description}`
                          }
                          documentPath={selectedPath}
                          onNavigatePath={handleNavigateDocPath}
                          knownSkillSlugs={knownSkillSlugs}
                          className="min-h-0 flex-1"
                        />
                      ) : (
                        <pre className="min-h-0 flex-1 overflow-auto rounded-lg border bg-muted/30 p-3.5 text-xs leading-relaxed whitespace-pre-wrap text-foreground">
                          {activeSkillDetail?.skill_markdown ||
                            `# ${selectedSkillTitle}\n\n${selectedSkill.description}`}
                        </pre>
                      )
                    ) : (
                      <div className="min-h-0 flex-1 space-y-2 overflow-y-auto text-xs">
                        {(activeSkillDetail?.ledger_history ?? []).length === 0 ? (
                          <div className="rounded-lg border border-dashed p-4 text-center text-muted-foreground">
                            Kỹ năng này chưa có lịch sử chỉnh sửa nào.
                          </div>
                        ) : (
                          activeSkillDetail?.ledger_history.map((entry) => (
                            <div
                              key={entry.id}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-muted/20 p-2.5"
                            >
                              <div>
                                <span className="font-semibold text-foreground">
                                  Phiên bản v{entry.version_no}
                                </span>{' '}
                                · {entry.summary_note}
                              </div>
                              <div className="text-[11px] text-muted-foreground">
                                {entry.actor_name} · {entry.created_at.slice(0, 16).replace('T', ' ')}
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                ) : (
                  <>
                    {wikiWarn ? (
                      <div className="shrink-0 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs font-medium text-amber-800 dark:text-amber-300">
                        {wikiWarn}
                      </div>
                    ) : null}
                    {wikiNotice ? (
                      <div className="shrink-0 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-700 dark:text-emerald-300">
                        {wikiNotice}
                      </div>
                    ) : null}
                    {showAiDraftBar && selectedPath.startsWith('wiki/') ? (
                      <div className="flex shrink-0 flex-wrap items-center gap-2 rounded-lg border bg-muted/30 p-2.5">
                        <Input
                          value={aiDraftInstruction}
                          onChange={(e) => setAiDraftInstruction(e.target.value)}
                          placeholder={`Ghi chú cho ${selectedWikiAssigneeLabel} (tùy chọn, VD: Tập trung vào gói du lịch Nhật & Hàn)...`}
                          className="h-8 min-w-56 flex-1 text-xs"
                        />
                        <Button
                          type="button"
                          size="sm"
                          disabled={busy}
                          onClick={() => void handleRequestAiDraft()}
                          className="h-8 gap-1.5 text-xs"
                        >
                          <Sparkles className="size-3.5" aria-hidden="true" />
                          Gửi yêu cầu sang Claude Desktop
                        </Button>
                      </div>
                    ) : null}
                    {isEditingWiki && selectedPath.startsWith('wiki/') ? (
                      <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-hidden">
                        <Textarea
                          value={wikiDraftText}
                          onChange={(e) => setWikiDraftText(e.target.value)}
                          className="min-h-0 flex-1 resize-none font-mono text-xs leading-relaxed"
                          data-testid="wiki-inline-editor"
                        />
                        <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            disabled={busy}
                            onClick={() => setIsEditingWiki(false)}
                            className="text-xs"
                          >
                            Hủy
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={busy}
                            onClick={() => void handleSaveWikiEdit(false)}
                            className="text-xs"
                          >
                            Lưu bản nháp (Chờ duyệt)
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            disabled={busy}
                            onClick={() => void handleSaveWikiEdit(true)}
                            className="gap-1.5 text-xs"
                          >
                            <CheckCircle2 className="size-3.5" aria-hidden="true" />
                            Lưu &amp; Xác nhận chuẩn
                          </Button>
                        </div>
                      </div>
                    ) : docViewMode === 'reader' ? (
                      <ExecutiveMarkdownReader
                        markdown={
                          selectedPath === 'HO-SO-CAI-TIEN-LUONG.md'
                            ? ctx.retrospective?.report_markdown ||
                              '# Báo cáo cải tiến\n\nBáo cáo cải tiến sẽ tự tổng hợp khi đội AI vận hành.'
                            : wikiContent ||
                              '# Tài liệu\n\nChọn một tài liệu ở danh sách bên trái để xem nội dung.'
                        }
                        documentPath={selectedPath}
                        onNavigatePath={handleNavigateDocPath}
                        knownSkillSlugs={knownSkillSlugs}
                        className="min-h-0 flex-1"
                      />
                    ) : (
                      <pre className="min-h-0 flex-1 overflow-auto rounded-lg border bg-muted/30 p-3.5 text-xs leading-relaxed whitespace-pre-wrap text-foreground">
                        {selectedPath === 'HO-SO-CAI-TIEN-LUONG.md'
                          ? ctx.retrospective?.report_markdown ||
                            '# Báo cáo cải tiến sẽ tự tổng hợp khi đội AI vận hành.'
                          : wikiContent ||
                            'Chọn một tài liệu ở danh sách bên trái để xem nội dung.'}
                      </pre>
                    )}
                  </>
                )}
              </CardContent>
            </Card>
          </div>

          <Credenza open={filePickerOpen} onOpenChange={setFilePickerOpen}>
            <CredenzaContent className="sm:max-w-md">
              <CredenzaHeader>
                <CredenzaTitle>Chọn tài liệu công ty</CredenzaTitle>
                <CredenzaDescription>
                  Chạm vào tài liệu bất kỳ để mở đọc toàn màn hình.
                </CredenzaDescription>
              </CredenzaHeader>
              <CredenzaBody className="max-h-[65dvh] overflow-y-auto px-2">
                <WorkspaceFileTree
                  nodes={treeNodes}
                  selectedFile={selectedPath}
                  expandedDirs={expandedDirs}
                  onToggleDir={toggleDir}
                  onSelectFile={(path) => {
                    setSelectedPath(path);
                    setFilePickerOpen(false);
                  }}
                  fileBadges={treeBadges}
                  nodeLabels={treeLabels}
                />
              </CredenzaBody>
            </CredenzaContent>
          </Credenza>
        </TabsContent>

        {/* Tab 2: Per-Company Private GitHub Cloud Backup + Local .zip Snapshots */}
        <TabsContent value="backup_hub" className="grid gap-4 @3xl/main:grid-cols-12">
          <Card className="py-4 @3xl/main:col-span-6">
            <CardHeader className="pb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                  <ShieldCheck className="size-4 text-primary" aria-hidden="true" />
                  Kho GitHub riêng
                </CardTitle>
                <Badge
                  variant={ctx.backupStatus?.github?.configured ? 'default' : 'secondary'}
                  className="text-[11px]"
                >
                  {ctx.backupStatus?.github?.configured ? 'Đã kết nối GitHub' : 'Chưa gắn kho'}
                </Badge>
              </div>
              <CardDescription className="text-xs leading-relaxed">
                Lưu toàn bộ bộ nhớ AI, sổ tay, phiếu việc và gói dựng lại công ty lên kho GitHub
                riêng tư đứng tên doanh nghiệp, để dựng lại được khi máy hỏng hoặc chuyển máy. Tự
                sao lưu lúc 03:00 mỗi đêm; ảnh, video và nhạc không lên kho.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {ctx.backupStatus?.github?.token_expiring_soon ? (
                <div className="flex items-start gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 p-2.5 text-xs text-amber-800 dark:text-amber-200">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  <div>
                    <strong>
                      Mã kết nối GitHub sắp hết hạn (còn{' '}
                      {ctx.backupStatus.github.token_days_remaining ?? 0} ngày)
                    </strong>
                    : Vui lòng tạo mã mới trên GitHub và lưu lại bên dưới để sao lưu tự động 03:00
                    sáng không bị gián đoạn.
                  </div>
                </div>
              ) : null}

              {ctx.backupStatus?.github?.last_error ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-2.5 text-xs text-destructive">
                  Lỗi đồng bộ gần nhất: {ctx.backupStatus.github.last_error}
                </div>
              ) : null}

              {ctx.backupStatus?.github?.configured ? (
                <div className="space-y-1.5 rounded-lg border bg-muted/25 p-2.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-foreground">
                      Kho đang gắn: <code>{ctx.backupStatus.github.repo}</code> (nhánh{' '}
                      <code>{ctx.backupStatus.github.branch}</code>)
                    </span>
                    {ctx.backupStatus.github.last_synced_at ? (
                      <span className="text-muted-foreground">
                        Đồng bộ: {ctx.backupStatus.github.last_synced_at.slice(0, 16).replace('T', ' ')}
                      </span>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap items-center gap-3 pt-0.5">
                    {ctx.backupStatus.github.last_commit_url ? (
                      <a
                        href={ctx.backupStatus.github.last_commit_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                      >
                        <span>Xem lịch sử thay đổi</span>
                        <ExternalLink className="size-3" aria-hidden="true" />
                      </a>
                    ) : null}
                    {ctx.backupStatus.github.last_release_url ? (
                      <a
                        href={ctx.backupStatus.github.last_release_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                      >
                        <span>Gói dựng lại công ty (latest-backup)</span>
                        <ExternalLink className="size-3" aria-hidden="true" />
                      </a>
                    ) : null}
                  </div>
                </div>
              ) : null}

              <div className="space-y-1">
                <Label className="text-xs">Địa chỉ kho GitHub Private của doanh nghiệp</Label>
                <Input
                  value={githubRepo}
                  onChange={(e) => setGithubRepo(e.target.value)}
                  placeholder="https://github.com/ten-doanh-nghiep/bo-nho-ai"
                  className="h-8 text-xs"
                />
              </div>

              <div className="grid gap-2 sm:grid-cols-3">
                <div className="space-y-1 sm:col-span-2">
                  <Label className="text-xs">
                    Mã kết nối GitHub Token{' '}
                    {ctx.backupStatus?.github?.token_configured
                      ? `(Đang lưu: ${ctx.backupStatus.github.token_masked})`
                      : '(Chưa cài đặt)'}
                  </Label>
                  <Input
                    type="password"
                    value={githubToken}
                    onChange={(e) => setGithubToken(e.target.value)}
                    placeholder="github_pat_... hoặc ghp_..."
                    className="h-8 text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Nhánh lưu trữ</Label>
                  <Input
                    value={githubBranch}
                    onChange={(e) => setGithubBranch(e.target.value)}
                    placeholder="main"
                    className="h-8 text-xs"
                  />
                </div>
              </div>

              <details className="rounded-lg border bg-muted/15 px-3 py-2 text-xs text-muted-foreground">
                <summary className="cursor-pointer font-medium text-foreground">
                  Hướng dẫn 4 bước tạo kho và lấy mã kết nối GitHub
                </summary>
                <ol className="mt-2 list-decimal space-y-1 pl-4 leading-relaxed">
                  <li>
                    Đăng nhập GitHub của doanh nghiệp, tạo kho mới chế độ <strong>Private</strong>{' '}
                    (ví dụ: <code>bo-nho-cong-ty</code>).
                  </li>
                  <li>
                    Vào <strong>Settings → Developer settings → Fine-grained tokens</strong>, chọn{' '}
                    <em>Only select repositories</em> vào đúng kho vừa tạo và bật quyền{' '}
                    <strong>Contents: Read and write</strong>.
                  </li>
                  <li>
                    Trong kho vừa tạo, vào <strong>Settings → Collaborators</strong>, mời tài khoản
                    GitHub của bên cài đặt với quyền <strong>Read</strong> để bên cài đặt cứu hộ được
                    khi máy hỏng.
                  </li>
                  <li>
                    Dán địa chỉ kho và mã <code>github_pat_...</code> vào ô trên, bấm{' '}
                    <strong>Kiểm tra kết nối</strong>, <strong>Lưu cài đặt</strong> rồi{' '}
                    <strong>Sao lưu lên GitHub ngay</strong> để có bản đầu tiên.
                  </li>
                </ol>
              </details>

              <div className="flex flex-wrap gap-2 pt-1">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={busy || !githubRepo.trim()}
                  onClick={() => void handleTestGithubConnection()}
                >
                  Kiểm tra kết nối
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={busy}
                  onClick={() => void handleSaveBackupConfig()}
                >
                  Lưu cài đặt
                </Button>
                {ctx.backupStatus?.github?.token_configured ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    disabled={busy}
                    onClick={() => void handleDisconnectGithub()}
                  >
                    Gỡ mã kết nối
                  </Button>
                ) : null}
                <Button
                  type="button"
                  size="sm"
                  disabled={busy}
                  onClick={() => void handleCreateSnapshot(true)}
                  className="gap-1.5"
                >
                  <CloudUpload className="size-3.5" aria-hidden="true" />
                  Sao lưu lên GitHub ngay
                </Button>
              </div>

              {backupWarn ? <p className="text-xs text-destructive">{backupWarn}</p> : null}
              {backupNotice ? <p className="text-xs text-emerald-600">{backupNotice}</p> : null}

              <details className="pt-1 text-xs text-muted-foreground">
                <summary className="cursor-pointer hover:text-foreground">
                  Tùy chọn nâng cao: Máy chủ Backup Hub HTTP riêng
                </summary>
                <div className="mt-2 space-y-2 rounded-lg border p-2.5">
                  <Input
                    value={hubUrl}
                    onChange={(e) => setHubUrl(e.target.value)}
                    placeholder="https://backup.congtycuaban.vn/v1/company-backups/upload"
                    className="h-8 text-xs"
                  />
                  <Input
                    type="password"
                    value={hubToken}
                    onChange={(e) => setHubToken(e.target.value)}
                    placeholder={
                      ctx.backupStatus?.token_configured
                        ? `Đang lưu mã Hub (${ctx.backupStatus.token_masked})...`
                        : 'Mã bảo mật máy chủ Hub (nếu dùng)...'
                    }
                    className="h-8 text-xs"
                  />
                </div>
              </details>
            </CardContent>
          </Card>

          <Card className="py-4 @3xl/main:col-span-6">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold">
                Bản sao lưu đã tạo ({snapshots.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {snapshots.length === 0 ? (
                <p className="py-6 text-center text-xs text-muted-foreground">
                  Chưa có bản sao lưu nào. Bấm &quot;Đóng gói sao lưu ngay&quot; để lưu lại toàn bộ
                  dữ liệu hiện tại.
                </p>
              ) : (
                <>
                  {snapshotsPage.pageItems.map((snap) => (
                    <div
                      key={snap.snapshot_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-muted/20 p-3 text-xs"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="font-mono font-semibold wrap-break-word text-foreground">
                          {snap.bundle_filename}
                        </div>
                        <div className="text-muted-foreground">
                          Dung lượng {(snap.size_bytes / 1024).toFixed(1)} KB · Ngày tạo{' '}
                          {snap.created_at.slice(0, 10)}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={snap.sync_status === 'synced' ? 'default' : 'secondary'}>
                          {snap.sync_status === 'synced' ? 'Đã lưu đám mây' : 'Lưu trên máy'}
                        </Badge>
                        <a
                          href={`/api/v4/backup/download/${encodeURIComponent(snap.snapshot_id)}`}
                          className="inline-flex h-7 items-center gap-1 rounded-md border bg-background px-2.5 font-medium hover:bg-accent"
                        >
                          <Download className="size-3" aria-hidden="true" />
                          Tải về (.zip)
                        </a>
                      </div>
                    </div>
                  ))}

                  <PaginationBar
                    page={snapshotsPage.page}
                    totalPages={snapshotsPage.totalPages}
                    totalItems={snapshotsPage.totalItems}
                    rangeStart={snapshotsPage.rangeStart}
                    rangeEnd={snapshotsPage.rangeEnd}
                    pageSize={snapshotsPage.pageSize}
                    pageSizeOptions={[6, 12, 24]}
                    unitLabel="bản sao lưu"
                    testId="backup-snapshots-pagination"
                    onPageChange={snapshotsPage.setPage}
                    onPageSizeChange={snapshotsPage.setPageSize}
                  />
                </>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab 3: Smart Search + Guided Non-Tech Lead Scorecard */}
        <TabsContent value="memory_sales" className="grid gap-4 @3xl/main:grid-cols-2">
          <Card className="py-4">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                <FileSearch className="size-4 text-primary" aria-hidden="true" />
                Tìm nhanh bảng giá, chính sách và quy định
              </CardTitle>
              <CardDescription className="text-xs">
                Hỗ trợ tìm chính xác cả tiếng Việt có dấu và không dấu
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-2">
                <Input
                  value={recallQuery}
                  onChange={(e) => setRecallQuery(e.target.value)}
                  placeholder="Nhập từ khóa: bảng giá, bảo hành, ưu đãi..."
                  className="h-8 min-w-44 flex-1 text-xs"
                />
                <Input
                  type="date"
                  value={recallAsOf}
                  onChange={(e) => setRecallAsOf(e.target.value)}
                  className="h-8 w-36 text-xs"
                  title="Xem chính sách tại ngày (tùy chọn)"
                />
                <Button
                  type="button"
                  size="sm"
                  className="h-8"
                  disabled={busy || !recallQuery.trim()}
                  onClick={() => void handleRecallMemory()}
                >
                  Tìm kiếm
                </Button>
              </div>

              <div className="space-y-2 text-xs">
                {recallPage.pageItems.map((m) => (
                  <div key={m.id} className="rounded-lg border bg-muted/25 p-2.5">
                    <div className="flex items-center justify-between gap-2 font-semibold">
                      <span className="min-w-0 wrap-break-word">{m.title}</span>
                      <Badge variant="outline" className="shrink-0 text-[10px]">
                        {m.confidence_tier === 'VERIFIED' || !m.confidence_tier
                          ? 'Đã xác thực'
                          : m.confidence_tier}
                      </Badge>
                    </div>
                    <p className="mt-1 wrap-break-word text-muted-foreground">{m.content}</p>
                  </div>
                ))}

                <PaginationBar
                  page={recallPage.page}
                  totalPages={recallPage.totalPages}
                  totalItems={recallPage.totalItems}
                  rangeStart={recallPage.rangeStart}
                  rangeEnd={recallPage.rangeEnd}
                  pageSize={recallPage.pageSize}
                  pageSizeOptions={[6, 12, 24]}
                  unitLabel="kết quả"
                  testId="memory-recall-pagination"
                  onPageChange={recallPage.setPage}
                  onPageSizeChange={recallPage.setPageSize}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="py-4">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                <Sparkles className="size-4 text-primary" aria-hidden="true" />
                Chấm tiềm năng khách và mẫu câu trả lời
              </CardTitle>
              <CardDescription className="text-xs">
                Chạm chọn tình trạng khách hàng bên dưới để hệ thống gợi ý cách tư vấn chốt đơn phù
                hợp
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {/* Guided Non-Tech Pills instead of raw JSON/text guessing */}
              <div className="space-y-1.5">
                <Label className="text-xs">1. Mức độ cần gấp của khách</Label>
                <div className="flex flex-wrap gap-1.5">
                  {URGENCY_OPTIONS.map((opt) => (
                    <button
                      key={opt.days}
                      type="button"
                      onClick={() => setUrgencyDays(opt.days)}
                      className={cn(
                        'rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors',
                        urgencyDays === opt.days
                          ? 'border-primary bg-primary text-primary-foreground'
                          : 'border-border bg-muted/35 text-foreground hover:bg-muted',
                      )}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs">2. Người đang trao đổi với bạn</Label>
                <div className="flex flex-wrap gap-1.5">
                  {BUYER_ROLE_OPTIONS.map((opt) => (
                    <button
                      key={opt.role}
                      type="button"
                      onClick={() => setBuyerRole(opt.role)}
                      className={cn(
                        'rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors',
                        buyerRole === opt.role
                          ? 'border-primary bg-primary text-primary-foreground'
                          : 'border-border bg-muted/35 text-foreground hover:bg-muted',
                      )}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => setHasSpecificPain((v) => !v)}
                  className={cn(
                    'inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors',
                    hasSpecificPain
                      ? 'border-emerald-600/50 bg-emerald-500/12 text-emerald-800 dark:text-emerald-300'
                      : 'border-border bg-muted/30 text-muted-foreground',
                  )}
                >
                  {hasSpecificPain ? <CheckCircle2 className="size-3 shrink-0" aria-hidden="true" /> : null}
                  <span>{hasSpecificPain ? 'Khách nêu rõ nhu cầu' : 'Chưa rõ nhu cầu cụ thể'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setBudgetConfirmed((v) => !v)}
                  className={cn(
                    'inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors',
                    budgetConfirmed
                      ? 'border-emerald-600/50 bg-emerald-500/12 text-emerald-800 dark:text-emerald-300'
                      : 'border-border bg-muted/30 text-muted-foreground',
                  )}
                >
                  {budgetConfirmed ? <CheckCircle2 className="size-3 shrink-0" aria-hidden="true" /> : null}
                  <span>{budgetConfirmed ? 'Ngân sách phù hợp' : 'Đang cân nhắc giá'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setVatRequired((v) => !v)}
                  className={cn(
                    'inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors',
                    vatRequired
                      ? 'border-primary/50 bg-primary/12 text-primary'
                      : 'border-border bg-muted/30 text-muted-foreground',
                  )}
                >
                  {vatRequired ? <CheckCircle2 className="size-3 shrink-0" aria-hidden="true" /> : null}
                  <span>{vatRequired ? 'Cần xuất hóa đơn VAT' : 'Không cần VAT'}</span>
                </button>
              </div>

              <Input
                value={leadNote}
                onChange={(e) => setLeadNote(e.target.value)}
                placeholder="Ghi chú thêm về khách hàng (tùy chọn)..."
                className="h-8 text-xs"
              />

              <Button
                type="button"
                size="sm"
                disabled={busy}
                onClick={() => void handleScoreLead()}
              >
                Chấm điểm &amp; Xem hướng chốt đơn
              </Button>

              {leadResult ? (
                <div className="rounded-lg border border-primary/30 bg-primary/6 p-3 text-xs">
                  <div className="font-semibold text-foreground">
                    Mức độ tiềm năng: {leadResult.tier} ({leadResult.total_score ?? 0}/100 điểm)
                  </div>
                  <p className="mt-1 text-muted-foreground">
                    {leadResult.recommended_action || leadResult.next_action}
                  </p>
                </div>
              ) : null}

              <div className="space-y-2 pt-1 text-xs">
                {(ctx.v4State?.inbox_playbook ?? []).slice(0, 3).map((item) => (
                  <div key={item.code} className="rounded-lg border bg-muted/20 p-2.5">
                    <div className="font-medium text-foreground">
                      Khi khách băn khoăn: &ldquo;{item.customer_says}&rdquo;
                    </div>
                    <div className="mt-1 text-muted-foreground">
                      Gợi ý trả lời: {item.reply_template}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
        {/* Tab 4: Truy cập từ xa qua Cloudflare Tunnel (bật tắt + mật khẩu đăng nhập) */}
        <TabsContent value="tu_xa" className="max-w-3xl">
          <TuXaCard />
        </TabsContent>
        {/* Tab 5: Bot Telegram của chủ (dán mã @BotFather, quét QR để ghép) */}
        <TabsContent value="telegram" className="max-w-3xl">
          <TelegramCard />
        </TabsContent>
        {/* Tab 6: Cài phòng Quảng cáo Facebook (AI chuẩn bị Business, chủ dán mã, trần tiền, giao chiến dịch) */}
        <TabsContent value="quang_cao" className="max-w-3xl">
          <QuangCaoCaiDatCard />
        </TabsContent>
      </Tabs>
    </div>
  );
}
