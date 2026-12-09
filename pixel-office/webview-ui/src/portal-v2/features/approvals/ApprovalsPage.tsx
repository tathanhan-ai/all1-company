// typescript ~5.9 / src/portal-v2/features/approvals/ApprovalsPage.tsx / Non-Tech Approval Center + Copy QA + Guided AI Coaching
import {
  fetchWikiPageContent,
  normalizeNfc,
  postJson,
  requestWikiDraftApi,
  resolveSkillProposalApi,
  resolveWikiContentState,
} from '@v2/api/portalApi.js';
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { RedLaneApprovalCard } from '@v2/components/decisions/RedLaneApprovalCard.js';
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import {
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import {
  formatDepartmentLabel,
  formatRoleDisplayName,
  formatSkillDisplayName,
  formatWikiDocMeta,
} from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  Film,
  GraduationCap,
  Search,
  ShieldCheck,
  Sparkles,
  Wand2,
} from 'lucide-react';
import { useMemo, useState } from 'react';

import { GoiYTuanNay } from '../chu/GoiYTuanNay.js';
import { KhoiBaiChoDuyet } from '../chu/KhoiBaiChoDuyet.js';
import { DieuKhienQuangCaoTuDong, KhoiQuangCao } from '../chu/KhoiQuangCao.js';
import { tongCanDuyet } from '../chu/quangCaoLogic.js';
import {
  deXuatCoBaiDang,
  moTuanNay,
  useChoDuyet,
  usePhieuCoBai,
} from '../chu/useMotChoDuyet.js';
import { TelegramPairCard } from './TelegramPairCard.js';
import { VideoGallery } from './VideoGallery.js';

const COACHING_DEPARTMENTS = [
  { slug: 'content', label: 'Đội Nội dung' },
  { slug: 'ads', label: 'Phòng Quảng cáo' },
  { slug: 'media', label: 'Thiết kế & Media' },
  { slug: 'sale-cskh', label: 'Tư vấn & Chốt đơn' },
  { slug: 'social', label: 'Chăm sóc MXH' },
] as const;

export function ApprovalsPage({ ctx }: { ctx: PortalV2Context }) {
  const [busy, setBusy] = useState(false);
  const [verdictNotice, setVerdictNotice] = useState('');
  const choDuyet = useChoDuyet();
  const phieuBai = usePhieuCoBai();

  // Copy QA state
  const [copyDraft, setCopyDraft] = useState('');
  const [qaResult, setQaResult] = useState<{
    score?: number;
    passed?: boolean;
    violations?: string[];
  } | null>(null);

  // Guided Coaching state
  const [coachDept, setCoachDept] = useState<string>('content');
  const [coachSkillSlug, setCoachSkillSlug] = useState<string>('');
  const [ruleSummary, setRuleSummary] = useState('');
  const [wrongText, setWrongText] = useState('');
  const [rightText, setRightText] = useState('');
  const [forcePromote, setForcePromote] = useState(true);
  const [coachMsg, setCoachMsg] = useState('');
  const [coachWarnMsg, setCoachWarnMsg] = useState('');
  const [decisionSearch, setDecisionSearch] = useState('');
  const [previewWikiMap, setPreviewWikiMap] = useState<Record<string, string>>({});
  const [openWikiPreviewName, setOpenWikiPreviewName] = useState<string | null>(null);
  const [reviseWikiName, setReviseWikiName] = useState<string | null>(null);
  const [reviseWikiNote, setReviseWikiNote] = useState('');

  const pendingWikiReviews = useMemo(
    () =>
      (ctx.v4State?.wiki_status ?? []).filter(
        (w) => resolveWikiContentState(w) === 'pending_review',
      ),
    [ctx.v4State?.wiki_status],
  );

  const pendingSkillProposals = useMemo(
    () => (ctx.skillProposals ?? []).filter((p) => p.status === 'pending'),
    [ctx.skillProposals],
  );
  const coveredSkillDecisionIds = useMemo(
    () =>
      new Set(
        pendingSkillProposals
          .map((p) => p.decision_id?.trim().toUpperCase())
          .filter((id): id is string => Boolean(id)),
      ),
    [pendingSkillProposals],
  );

  const decisions = useMemo(() => ctx.v4State?.decisions ?? [], [ctx.v4State?.decisions]);
  // Đề xuất của phiếu có bài đăng vẫn duyệt hay bác bỏ ở đây như mọi đề xuất; chỉ kèm lời nhắc xem bài ở Tuần này.
  const deXuatBaiDang = useMemo(
    () => deXuatCoBaiDang(ctx.v4State?.tasks ?? [], phieuBai),
    [ctx.v4State?.tasks, phieuBai],
  );
  const pendingDecisions = useMemo(
    () =>
      decisions.filter(
        (d) =>
          (d.state || 'pending') === 'pending' &&
          !coveredSkillDecisionIds.has(d.id.trim().toUpperCase()),
      ),
    [decisions, coveredSkillDecisionIds],
  );
  const historyDecisions = useMemo(
    () => decisions.filter((d) => (d.state || 'pending') !== 'pending'),
    [decisions],
  );

  const normDecisionQuery = decisionSearch.trim().toLowerCase();
  const filteredPendingDecisions = useMemo(() => {
    if (!normDecisionQuery) return pendingDecisions;
    return pendingDecisions.filter((d) =>
      `${d.id} ${d.proposal} ${d.department ?? ''}`.toLowerCase().includes(normDecisionQuery),
    );
  }, [pendingDecisions, normDecisionQuery]);

  const filteredHistoryDecisions = useMemo(() => {
    if (!normDecisionQuery) return historyDecisions;
    return historyDecisions.filter((d) =>
      `${d.id} ${d.proposal} ${d.department ?? ''} ${d.state ?? ''}`
        .toLowerCase()
        .includes(normDecisionQuery),
    );
  }, [historyDecisions, normDecisionQuery]);

  const questionsPage = useClientPagination(ctx.pendingQuestions, 5);
  const skillProposalsPage = useClientPagination(pendingSkillProposals, 4);
  const pendingPage = useClientPagination(filteredPendingDecisions, 6);
  const historyPage = useClientPagination(filteredHistoryDecisions, 8);

  const handleSkillProposalVerdict = async (
    proposalCode: string,
    action: 'approve' | 'reject',
  ) => {
    setBusy(true);
    try {
      await resolveSkillProposalApi(proposalCode, action);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleToggleWikiPreview = async (pageName: string) => {
    if (openWikiPreviewName === pageName) {
      setOpenWikiPreviewName(null);
      return;
    }
    setOpenWikiPreviewName(pageName);
    if (!previewWikiMap[pageName]) {
      const res = await fetchWikiPageContent(pageName);
      if (res?.content) {
        setPreviewWikiMap((prev) => ({ ...prev, [pageName]: res.content }));
      }
    }
  };

  const handleApproveWikiFromCenter = async (pageName: string) => {
    setBusy(true);
    try {
      const res = await postJson<{ ceo_copy_command?: string }>('/api/v4/wiki/approve', {
        page_name: pageName,
        approver: 'CEO',
      });
      if (res.ok && res.data.ceo_copy_command) {
        ctx.onNotifyCeoCommand(
          res.data.ceo_copy_command,
          `Đã xác nhận chuẩn trang ${formatWikiDocMeta(pageName).title}`,
        );
      }
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleReviseWikiFromCenter = async (pageName: string) => {
    setBusy(true);
    try {
      await requestWikiDraftApi({
        page_name: pageName,
        instruction_note: reviseWikiNote,
      });
      setReviseWikiName(null);
      setReviseWikiNote('');
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleVerdict = async (
    decisionId: string,
    action: 'approve' | 'revise' | 'reject',
    note: string,
  ) => {
    setBusy(true);
    try {
      const res = await postJson<{
        ok?: boolean;
        ceo_command?: string;
        verdict_label?: string;
        bao_truc_ban?: { inbox_id: number | null; online: boolean } | null;
        idempotent_noop?: boolean;
        detail?: unknown;
      }>(
        '/api/decisions/verdict',
        {
          decision_id: decisionId,
          action,
          actor_name: 'CEO',
          note: normalizeNfc(note),
          nguon: 'web',
        },
      );
      const report = res.data.bao_truc_ban;
      if (!res.ok) {
        // Never say "Đã phê duyệt" for a verdict the server did not write (2026-12-08, DEC-261207-14I).
        const detail = typeof res.data.detail === 'string' ? res.data.detail : '';
        setVerdictNotice(
          `Chưa ghi được phán quyết cho ${decisionId}` +
            (detail ? `: ${detail}` : res.status ? ` (máy chủ trả mã ${res.status}).` : ': máy chủ không trả lời.'),
        );
      } else if (res.data.idempotent_noop) {
        setVerdictNotice(`${decisionId} đã có phán quyết từ trước; không ghi lại.`);
      } else if (report?.inbox_id) {
        // Giai đoạn 5: the server already queued the verdict for the Trực ban — nothing to paste.
        setVerdictNotice(
          `Đã ghi ${res.data.verdict_label ?? action} cho ${decisionId}. ` +
            (report.online
              ? `Đã báo Trực ban (#${report.inbox_id}) làm bước tiếp.`
              : `Trực ban chưa online: lệnh #${report.inbox_id} đã xếp hàng, sẽ chạy khi Claude Desktop sẵn sàng.`),
        );
      } else if (action === 'approve') {
        ctx.onNotifyCeoCommand(
          res.data.ceo_command || `＠[CEO] Đã phê duyệt đề xuất ${decisionId} ${note}`.trim(),
          `Đã phê duyệt đề xuất ${decisionId}`,
        );
      } else if (action === 'revise') {
        ctx.onNotifyCeoCommand(
          res.data.ceo_command || `＠[CEO] Yêu cầu chỉnh sửa đề xuất ${decisionId}: ${note}`.trim(),
          `Đã gửi yêu cầu chỉnh sửa cho ${decisionId}`,
        );
      }
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyCopy = async () => {
    if (!copyDraft.trim()) return;
    setBusy(true);
    try {
      const res = await postJson<{
        score?: number;
        passed?: boolean;
        violations?: string[];
      }>('/api/qa/verify-copy', {
        text: normalizeNfc(copyDraft),
      });
      setQaResult(res.data);
    } finally {
      setBusy(false);
    }
  };

  const handleLearnCoaching = async () => {
    if (!wrongText.trim() || !rightText.trim()) return;
    setBusy(true);
    try {
      const derivedRule =
        normalizeNfc(ruleSummary.trim()) ||
        `Tránh viết kiểu "${normalizeNfc(wrongText.trim()).slice(0, 45)}...", ưu tiên viết cụ thể như "${normalizeNfc(rightText.trim()).slice(0, 55)}..."`;

      const res = await postJson<{
        promoted?: boolean;
        rule_summary?: string;
        route?: string;
        suggested_wiki_page?: string | null;
        message?: string;
      }>('/api/coaching/learn', {
        department: coachDept,
        skill_slug: coachSkillSlug || undefined,
        rule_summary: derivedRule,
        wrong_pattern: normalizeNfc(wrongText.trim()),
        right_pattern: normalizeNfc(rightText.trim()),
        ai_draft: normalizeNfc(wrongText.trim()),
        ceo_final: normalizeNfc(rightText.trim()),
        force_promote: forcePromote,
      });
      if (res.data.route === 'wiki_fact_redirect' || res.data.route === 'blocked_secret') {
        setCoachMsg('');
        setCoachWarnMsg(
          res.data.message ||
            `Giá bán và thời hạn khuyến mãi nên cập nhật tại ${res.data.suggested_wiki_page ?? 'wiki/san-pham.md'}.`,
        );
        return;
      }
      setCoachWarnMsg('');
      const deptLabel = formatDepartmentLabel(coachDept);
      setCoachMsg(
        res.data.promoted || forcePromote
          ? `Đã lưu thành Quy tắc bắt buộc cho ${deptLabel}: "${res.data.rule_summary ?? derivedRule}"`
          : `Đã ghi nhận bài sửa cho ${deptLabel} (lặp lại lần 2 sẽ tự động thành Quy tắc bắt buộc).`,
      );
      setRuleSummary('');
      setWrongText('');
      setRightText('');
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4" data-testid="v2-approvals-page">
      <Tabs defaultValue="needs_you" className="space-y-4">
        <TabsList className="flex-wrap h-auto">
          <TabsTrigger value="needs_you" className="gap-1.5 text-xs">
            <Sparkles className="size-3.5" aria-hidden="true" />
            Cần Bạn Quyết Định (
            {ctx.pendingQuestions.length +
              pendingSkillProposals.length +
              pendingDecisions.length +
              pendingWikiReviews.length +
              tongCanDuyet(choDuyet)}
            )
          </TabsTrigger>
          <TabsTrigger value="copy_qa" className="gap-1.5 text-xs">
            <ShieldCheck className="size-3.5" aria-hidden="true" />
            Kiểm Tra Bài Viết &amp; Dạy AI Sửa Bài
          </TabsTrigger>
          <TabsTrigger value="history" className="gap-1.5 text-xs">
            <CheckCircle2 className="size-3.5" aria-hidden="true" />
            Lịch sử Đã Duyệt ({historyDecisions.length})
          </TabsTrigger>
          <TabsTrigger value="videos" className="gap-1.5 text-xs" data-testid="v2-approvals-videos-tab">
            <Film className="size-3.5" aria-hidden="true" />
            Video
          </TabsTrigger>
        </TabsList>

        <TabsContent value="videos">
          <VideoGallery />
        </TabsContent>

        <TabsContent value="needs_you" className="space-y-3.5">
          {choDuyet ? (
            <KhoiBaiChoDuyet
              soBai={choDuyet.bai}
              onMo={() => moTuanNay(ctx.onNavigateSection)}
            />
          ) : null}
          <KhoiQuangCao />
          <DieuKhienQuangCaoTuDong />
          <TelegramPairCard />
          {/* 1. Claude Cowork AskUserQuestion Queue */}
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-foreground">
                1. Câu hỏi Nhân sự AI đang chờ bạn chọn hướng ({ctx.pendingQuestions.length})
              </h2>
              <Badge variant="secondary" className="text-xs">
                Chọn 1 phương án để AI làm tiếp ngay
              </Badge>
            </div>

            {ctx.pendingQuestions.length === 0 ? (
              <Card className="border-dashed py-3 text-center text-xs text-muted-foreground">
                Hiện không có câu hỏi nào đang chờ bạn trả lời.
              </Card>
            ) : (
              <>
                {questionsPage.pageItems.map((batch) => (
                  <DecisionResolverCard
                    key={batch.question_id}
                    batch={batch}
                    busy={busy}
                    onSubmit={(qid, ans) => void ctx.onAnswerQuestion(qid, 'answer', ans)}
                    onDelegateToClaude={(qid) =>
                      void ctx.onAnswerQuestion(qid, 'claude_tu_quyet', {})
                    }
                    onAnswerInDesktop={(qid) =>
                      void ctx.onAnswerQuestion(qid, 'delegate_to_claude', {})
                    }
                  />
                ))}
                <PaginationBar
                  page={questionsPage.page}
                  totalPages={questionsPage.totalPages}
                  totalItems={questionsPage.totalItems}
                  rangeStart={questionsPage.rangeStart}
                  rangeEnd={questionsPage.rangeEnd}
                  pageSize={questionsPage.pageSize}
                  pageSizeOptions={[5, 10, 20]}
                  unitLabel="câu hỏi"
                  testId="approvals-questions-pagination"
                  onPageChange={questionsPage.setPage}
                  onPageSizeChange={questionsPage.setPageSize}
                />
              </>
            )}
          </div>

          {/* 2. Red-Lane Proposals */}
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-0.5">
                <h2 className="text-sm font-semibold text-foreground">
                  2. Đề Xuất Chi Tiêu &amp; Đăng Bài Cần Chủ Duyệt ({pendingDecisions.length})
                </h2>
                <p className="text-xs text-muted-foreground">
                  AI không bao giờ tự chi tiền hoặc tự đăng công khai khi chưa có lệnh duyệt của bạn
                </p>
                {verdictNotice ? (
                  <p
                    className="rounded-md border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs text-foreground"
                    data-testid="verdict-duty-notice"
                  >
                    {verdictNotice}
                  </p>
                ) : null}
              </div>
              {pendingDecisions.length > 3 ? (
                <div className="relative min-w-48 sm:w-64">
                  <Search className="pointer-events-none absolute top-2 left-2.5 size-3.5 text-muted-foreground" />
                  <Input
                    value={decisionSearch}
                    onChange={(e) => setDecisionSearch(e.target.value)}
                    placeholder="Lọc mã DEC, nội dung, bộ phận..."
                    className="h-7 pl-8 text-xs"
                  />
                </div>
              ) : null}
            </div>

            {filteredPendingDecisions.length === 0 ? (
              <Card className="border-dashed py-3 text-center text-xs text-muted-foreground">
                {normDecisionQuery
                  ? 'Không có đề xuất chờ duyệt nào khớp từ khóa.'
                  : 'Không có đề xuất chi tiêu hay đăng bài nào đang chờ duyệt.'}
              </Card>
            ) : (
              <div className="space-y-3">
                {pendingPage.pageItems.map((dec) => (
                  <div key={dec.id} className="space-y-1.5">
                    {deXuatBaiDang.has(dec.id.trim().toUpperCase()) ? (
                      <GoiYTuanNay
                        testId={`goi-y-tuan-nay-${dec.id}`}
                        onMo={() => moTuanNay(ctx.onNavigateSection)}
                      />
                    ) : null}
                    <RedLaneApprovalCard
                      decision={dec}
                      busy={busy}
                      onApprove={(id, note) => void handleVerdict(id, 'approve', note)}
                      onRevise={(id, note) => void handleVerdict(id, 'revise', note)}
                      onReject={(id, note) => void handleVerdict(id, 'reject', note)}
                    />
                  </div>
                ))}

                <PaginationBar
                  page={pendingPage.page}
                  totalPages={pendingPage.totalPages}
                  totalItems={pendingPage.totalItems}
                  rangeStart={pendingPage.rangeStart}
                  rangeEnd={pendingPage.rangeEnd}
                  pageSize={pendingPage.pageSize}
                  pageSizeOptions={[6, 12, 24]}
                  unitLabel="đề xuất"
                  testId="approvals-pending-pagination"
                  onPageChange={pendingPage.setPage}
                  onPageSizeChange={pendingPage.setPageSize}
                />
              </div>
            )}
          </div>

          {/* 3. Company Skill Overlay Evolution Proposals */}
          <div className="space-y-2" data-testid="skill-evolution-proposals-section">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-0.5">
                <h2 className="text-sm font-semibold text-foreground">
                  3. Đề Xuất Tinh Chỉnh Kỹ Năng Từ Vận Hành Thực Tế ({pendingSkillProposals.length})
                </h2>
                <p className="text-xs text-muted-foreground">
                  Giữ nguyên 100% quy trình gốc để nâng cấp mượt, chỉ bổ sung lưu ý riêng của công
                  ty khi bạn bấm duyệt.
                </p>
              </div>
              <Badge variant="outline" className="text-xs">
                Bảo toàn khuôn gốc · Có thể khôi phục 1 chạm
              </Badge>
            </div>

            {pendingSkillProposals.length === 0 ? (
              <Card className="border-dashed py-3 text-center text-xs text-muted-foreground">
                Chưa có đề xuất tinh chỉnh kỹ năng nào đang chờ bạn duyệt.
              </Card>
            ) : (
              <div className="space-y-3">
                {skillProposalsPage.pageItems.map((prop) => {
                  const readableSkill = formatSkillDisplayName(prop.skill_slug);
                  return (
                    <Card key={prop.proposal_code} className="py-4">
                      <CardHeader className="pb-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge variant="default" className="text-[11px]">
                              {readableSkill}
                            </Badge>
                            <Badge variant="secondary" className="font-mono text-[10px]">
                              {prop.proposal_code}
                            </Badge>
                            <Badge variant="outline" className="text-[10px]">
                              {prop.target_section === 'workflow_notes'
                                ? 'Lưu ý bước làm'
                                : `Tiêu chí kiểm · ${prop.axis_label}`}
                            </Badge>
                          </div>
                          {ctx.onOpenSkillDoc ? (
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              className="h-7 gap-1 text-xs"
                              onClick={() => ctx.onOpenSkillDoc?.(prop.skill_slug)}
                            >
                              <span>Mở tài liệu kỹ năng</span>
                              <ArrowRight className="size-3" aria-hidden="true" />
                            </Button>
                          ) : null}
                        </div>
                        <CardDescription className="text-xs">
                          Căn cứ: {prop.reason_evidence}
                          {prop.source_task_codes && prop.source_task_codes.length > 0
                            ? ` (Phiếu: ${prop.source_task_codes.join(', ')})`
                            : ''}
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-3 text-xs">
                        <div className="grid gap-2.5 sm:grid-cols-2">
                          <div className="rounded-lg border bg-muted/30 p-2.5">
                            <div className="mb-1 font-semibold text-muted-foreground">
                              Trước khi chỉnh
                            </div>
                            <p className="whitespace-pre-wrap text-foreground">
                              {prop.before_markdown
                                ? 'Đang dùng bản chuẩn riêng hiện tại của công ty.'
                                : 'Chưa có lưu ý riêng cho công ty (đang dùng bản chuẩn gốc).'}
                            </p>
                          </div>
                          <div className="rounded-lg border border-primary/30 bg-primary/8 p-2.5">
                            <div className="mb-1 font-semibold text-primary">
                              Sau khi thêm chuẩn riêng
                            </div>
                            <p className="font-medium whitespace-pre-wrap text-foreground">
                              {prop.proposed_bullet}
                            </p>
                          </div>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <Button
                            type="button"
                            size="sm"
                            disabled={busy}
                            onClick={() =>
                              void handleSkillProposalVerdict(prop.proposal_code, 'approve')
                            }
                          >
                            Duyệt áp dụng cho công ty
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={busy}
                            onClick={() =>
                              void handleSkillProposalVerdict(prop.proposal_code, 'reject')
                            }
                          >
                            Bỏ qua đề xuất này
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}

                <PaginationBar
                  page={skillProposalsPage.page}
                  totalPages={skillProposalsPage.totalPages}
                  totalItems={skillProposalsPage.totalItems}
                  rangeStart={skillProposalsPage.rangeStart}
                  rangeEnd={skillProposalsPage.rangeEnd}
                  pageSize={skillProposalsPage.pageSize}
                  pageSizeOptions={[4, 8, 16]}
                  unitLabel="đề xuất kỹ năng"
                  testId="approvals-skill-proposals-pagination"
                  onPageChange={skillProposalsPage.setPage}
                  onPageSizeChange={skillProposalsPage.setPageSize}
                />
              </div>
            )}
          </div>

          {/* 4. Enterprise Wiki Handbook Drafts Pending Owner Confirmation */}
          <div className="space-y-2" data-testid="wiki-pending-reviews-section">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-0.5">
                <h2 className="text-sm font-semibold text-foreground">
                  4. Sổ tay Doanh nghiệp chờ bạn xác nhận chuẩn ({pendingWikiReviews.length})
                </h2>
                <p className="text-xs text-muted-foreground">
                  Chỉ hiển thị những trang đã có dữ liệu nháp thực tế (tự động ẩn các trang mẫu còn trống).
                </p>
              </div>
            </div>

            {pendingWikiReviews.length === 0 ? (
              <Card className="border-dashed py-3 text-center text-xs text-muted-foreground">
                Hiện không có bản nháp Sổ tay nào đang chờ xác nhận.
              </Card>
            ) : (
              <div className="space-y-3">
                {pendingWikiReviews.map((wiki) => {
                  const meta = formatWikiDocMeta(wiki.page_name);
                  const roleLabel = formatRoleDisplayName(
                    wiki.effective_assignee || wiki.owner_role,
                  );
                  const isPreviewOpen = openWikiPreviewName === wiki.page_name;
                  const isRevising = reviseWikiName === wiki.page_name;
                  return (
                    <Card key={wiki.page_name} className="py-3.5">
                      <CardHeader className="pb-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <BookOpenCheck className="size-4 text-primary" aria-hidden="true" />
                            <span className="text-sm font-semibold text-foreground">
                              {meta.title}
                            </span>
                            <Badge
                              variant="outline"
                              className="border-amber-500/40 bg-amber-500/10 text-[11px] text-amber-700 dark:text-amber-300"
                            >
                              Chờ duyệt
                            </Badge>
                            <Badge variant="secondary" className="text-[11px]">
                              Phụ trách: {roleLabel}
                            </Badge>
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              className="h-7 text-xs"
                              onClick={() => void handleToggleWikiPreview(wiki.page_name)}
                            >
                              {isPreviewOpen ? 'Thu gọn bản nháp' : 'Xem nhanh nội dung'}
                            </Button>
                            {ctx.onOpenWikiDoc ? (
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="h-7 gap-1 text-xs"
                                onClick={() => ctx.onOpenWikiDoc?.(wiki.page_name)}
                              >
                                <span>Mở trang tài liệu</span>
                                <ArrowRight className="size-3" aria-hidden="true" />
                              </Button>
                            ) : null}
                          </div>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-2.5 text-xs">
                        {isPreviewOpen ? (
                          <ExecutiveMarkdownReader
                            markdown={
                              previewWikiMap[wiki.page_name] || '# Đang tải nội dung bản nháp...'
                            }
                            documentPath={`wiki/${wiki.page_name}`}
                            className="max-h-72"
                          />
                        ) : null}
                        {isRevising ? (
                          <div className="flex flex-wrap items-center gap-2 rounded-lg border bg-muted/30 p-2">
                            <Input
                              value={reviseWikiNote}
                              onChange={(e) => setReviseWikiNote(e.target.value)}
                              placeholder={`Ghi điểm cần sửa cho ${roleLabel}...`}
                              className="h-8 min-w-52 flex-1 text-xs"
                            />
                            <Button
                              type="button"
                              size="sm"
                              disabled={busy}
                              onClick={() => void handleReviseWikiFromCenter(wiki.page_name)}
                              className="h-8 text-xs"
                            >
                              Gửi yêu cầu sửa lại
                            </Button>
                          </div>
                        ) : null}
                        <div className="flex flex-wrap items-center gap-2">
                          <Button
                            type="button"
                            size="sm"
                            disabled={busy}
                            onClick={() => void handleApproveWikiFromCenter(wiki.page_name)}
                            className="gap-1.5"
                          >
                            <CheckCircle2 className="size-3.5" aria-hidden="true" />
                            Xác nhận chuẩn
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={busy}
                            onClick={() =>
                              setReviseWikiName(isRevising ? null : wiki.page_name)
                            }
                          >
                            Yêu cầu AI viết lại
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            )}
          </div>
        </TabsContent>

        <TabsContent value="copy_qa" className="grid gap-4 lg:grid-cols-2">
          <Card className="py-4">
            <CardHeader className="pb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="text-sm font-semibold">
                  Kiểm Tra Độ Tự Nhiên Bài Viết (Ngưỡng đạt ≥ 85/100)
                </CardTitle>
                <button
                  type="button"
                  onClick={() =>
                    setCopyDraft(
                      'Hộp 250g Trà Ô Long Cầu Đất pha được 45 ấm đậm vị, giá niêm yết 390.000đ [FACT-001], đổi trả miễn phí trong 7 ngày nếu không hợp khẩu vị.',
                    )
                  }
                  className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  <Wand2 className="size-3" aria-hidden="true" />
                  <span>Điền bài mẫu đạt chuẩn</span>
                </button>
              </div>
              <CardDescription className="text-xs">
                Phát hiện tự động câu mở đầu sáo rỗng kiểu AI, thiếu số liệu thực tế hoặc từ ngữ
                phóng đại dễ vi phạm chính sách quảng cáo.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <Textarea
                value={copyDraft}
                onChange={(e) => setCopyDraft(e.target.value)}
                placeholder="Dán nội dung bài đăng hoặc kịch bản vào đây để chấm điểm..."
                className="min-h-32 text-sm"
              />
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  disabled={busy || !copyDraft.trim()}
                  onClick={() => void handleVerifyCopy()}
                >
                  Chấm điểm bài viết
                </Button>
                {copyDraft ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setCopyDraft('');
                      setQaResult(null);
                    }}
                  >
                    Xóa trắng
                  </Button>
                ) : null}
              </div>

              {qaResult ? (
                <div className="rounded-lg border bg-muted/30 p-3 text-xs">
                  <div className="flex items-center justify-between gap-2 font-semibold">
                    <span>Điểm chất lượng: {qaResult.score ?? 0}/100</span>
                    <Badge variant={qaResult.passed ? 'default' : 'destructive'}>
                      {qaResult.passed ? 'ĐẠT CHUẨN ĐĂNG' : 'CẦN CHỈNH LẠI'}
                    </Badge>
                  </div>
                  {(qaResult.violations ?? []).length > 0 ? (
                    <ul className="mt-2 list-disc space-y-1 ps-4 text-muted-foreground">
                      {qaResult.violations?.map((v, i) => (
                        <li key={i}>{v}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1.5 text-emerald-700 dark:text-emerald-300">
                      Câu chữ đi thẳng vào giá trị thật, không dính văn mẫu AI.
                    </p>
                  )}
                </div>
              ) : null}
            </CardContent>
          </Card>

          <Card className="py-4">
            <CardHeader className="pb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                  <GraduationCap className="size-4 text-primary" aria-hidden="true" />
                  <span>Dạy AI Viết Đúng Giọng Của Bạn</span>
                </CardTitle>
                <button
                  type="button"
                  onClick={() => {
                    setCoachDept('content');
                    setWrongText('Trong bối cảnh thị trường hiện nay, sản phẩm mang lại giải pháp đột phá tối ưu.');
                    setRightText('Gói Khởi Động 4.500.000đ/tháng giúp cửa hàng trả lời khách trong 30 giây, không sót tin nhắn tối.');
                    setRuleSummary('Luôn mở đầu bằng con số lợi ích cụ thể, cấm dùng từ "giải pháp đột phá tối ưu"');
                  }}
                  className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  <Wand2 className="size-3" aria-hidden="true" />
                  <span>Điền ví dụ mẫu</span>
                </button>
              </div>
              <CardDescription className="text-xs">
                Chỉ cần dán câu AI viết chưa ưng và câu bạn sửa lại — hệ thống tự lưu thành quy tắc
                để lần sau cả đội AI không lặp lại lỗi cũ.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="space-y-1.5">
                <Label className="text-xs">1. Chọn bộ phận cần rút kinh nghiệm</Label>
                <div className="flex flex-wrap gap-1.5">
                  {COACHING_DEPARTMENTS.map((dept) => {
                    const active = coachDept === dept.slug;
                    return (
                      <button
                        key={dept.slug}
                        type="button"
                        onClick={() => setCoachDept(dept.slug)}
                        className={cn(
                          'rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                          active
                            ? 'border-primary bg-primary text-primary-foreground'
                            : 'bg-muted/30 text-foreground hover:border-primary/40',
                        )}
                      >
                        {dept.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-1">
                <Label className="text-xs">2. Câu AI viết chưa ưng</Label>
                <Textarea
                  value={wrongText}
                  onChange={(e) => setWrongText(e.target.value)}
                  placeholder="VD: Trong bối cảnh hiện nay, sản phẩm của chúng tôi là giải pháp hàng đầu..."
                  className="min-h-15 text-xs"
                />
              </div>

              <div className="space-y-1">
                <Label className="text-xs">3. Câu chuẩn theo ý của bạn</Label>
                <Textarea
                  value={rightText}
                  onChange={(e) => setRightText(e.target.value)}
                  placeholder="VD: Hộp 250g Ô Long Cầu Đất pha được 45 ấm, giá 390.000đ..."
                  className="min-h-15 text-xs"
                />
              </div>

              <div className="space-y-1">
                <Label className="text-xs">
                  4. Tóm tắt quy tắc muốn AI nhớ (để trống hệ thống tự rút ra)
                </Label>
                <Input
                  value={ruleSummary}
                  onChange={(e) => setRuleSummary(e.target.value)}
                  placeholder="VD: Mở bài đi thẳng vào giá và số lần dùng, bỏ từ hoa mỹ"
                  className="h-8 text-xs"
                />
              </div>

              <div className="space-y-1">
                <Label className="text-xs">
                  5. Gắn thêm vào một kỹ năng cụ thể (không bắt buộc)
                </Label>
                <select
                  value={coachSkillSlug}
                  onChange={(e) => setCoachSkillSlug(e.target.value)}
                  className="h-8 w-full rounded-md border bg-background px-2.5 text-xs text-foreground"
                >
                  <option value="">Chỉ lưu quy tắc chung cho cả bộ phận</option>
                  {ctx.skillsCatalog.map((sk) => (
                    <option key={sk.slug} value={sk.slug}>
                      {formatSkillDisplayName(sk.slug, sk.name)}
                    </option>
                  ))}
                </select>
              </div>

              <label className="flex cursor-pointer items-center gap-2 rounded-lg border bg-muted/25 px-2.5 py-2 text-xs">
                <Checkbox
                  checked={forcePromote}
                  onCheckedChange={(v) => setForcePromote(v === true)}
                />
                <span>Áp dụng ngay thành quy tắc bắt buộc cho bộ phận này</span>
              </label>

              <Button
                type="button"
                size="sm"
                disabled={busy || !wrongText.trim() || !rightText.trim()}
                onClick={() => void handleLearnCoaching()}
              >
                Lưu quy tắc cho Nhân sự AI
              </Button>
              {coachWarnMsg ? (
                <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-2.5 text-xs font-medium text-amber-800 dark:text-amber-300">
                  {coachWarnMsg}
                </div>
              ) : null}
              {coachMsg ? <p className="text-xs font-medium text-emerald-600">{coachMsg}</p> : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="history" className="space-y-3">
          {historyDecisions.length > 0 ? (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs text-muted-foreground">
                Lưu trữ toàn bộ quyết định phê duyệt, yêu cầu chỉnh sửa và từ chối của Chủ doanh nghiệp.
              </span>
              <div className="relative min-w-48 sm:w-64">
                <Search className="pointer-events-none absolute top-2 left-2.5 size-3.5 text-muted-foreground" />
                <Input
                  value={decisionSearch}
                  onChange={(e) => setDecisionSearch(e.target.value)}
                  placeholder="Tìm lịch sử phê duyệt..."
                  className="h-7 pl-8 text-xs"
                />
              </div>
            </div>
          ) : null}

          {filteredHistoryDecisions.length === 0 ? (
            <Card className="border-dashed py-6 text-center text-xs text-muted-foreground">
              {normDecisionQuery
                ? 'Không có đề xuất lịch sử nào khớp từ khóa.'
                : 'Chưa có đề xuất nào trong lịch sử phê duyệt.'}
            </Card>
          ) : (
            <div className="space-y-2.5">
              {historyPage.pageItems.map((dec) => (
                <RedLaneApprovalCard
                  key={dec.id}
                  decision={dec}
                  onApprove={() => undefined}
                  onReject={() => undefined}
                />
              ))}

              <PaginationBar
                page={historyPage.page}
                totalPages={historyPage.totalPages}
                totalItems={historyPage.totalItems}
                rangeStart={historyPage.rangeStart}
                rangeEnd={historyPage.rangeEnd}
                pageSize={historyPage.pageSize}
                pageSizeOptions={[8, 16, 32]}
                unitLabel="đề xuất"
                testId="approvals-history-pagination"
                onPageChange={historyPage.setPage}
                onPageSizeChange={historyPage.setPageSize}
              />
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
