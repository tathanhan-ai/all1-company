// typescript ~5.9 / src/portal-v2/features/tasks/TasksPage.tsx / Guided 6-Line Goal Intake + Guarded AI Pipeline Kanban
import type { ColumnDef } from '@tanstack/react-table';
import { formatVnd, normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { EnterpriseDataTable } from '@v2/components/data-table/EnterpriseDataTable.js';
import {
  KanbanBoard,
  type KanbanDropIntent,
} from '@v2/components/kanban/KanbanBoard.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import {
  formatRoleDisplayName,
  formatTaskStatusMeta,
} from '@v2/lib/humanizeBusinessText.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileText,
  KanbanSquare,
  ListFilter,
  Plus,
  Radar,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  X,
} from 'lucide-react';
import { useState } from 'react';

import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { KhoiBaiChoDuyet } from '../chu/KhoiBaiChoDuyet.js';
import {
  coChamTay,
  duyetOTuanNay,
  moTuanNay,
  useChoDuyet,
  usePhieuCoBai,
} from '../chu/useMotChoDuyet.js';
import { useTaskFiles } from './taskFilesApi.js';
import { TaskFilesPanel } from './TaskFilesPanel.js';

const QUICK_REVISION_CHIPS = [
  'Bổ sung dẫn chứng & số liệu thật từ sổ giá công ty',
  'Viết lại 3 giây đầu đi thẳng vào vấn đề khách hàng, bỏ từ sáo rỗng',
  'Đối chiếu đúng bảng giá & quy chuẩn nhận diện thương hiệu',
] as const;

const GOAL_TEMPLATES = [
  {
    label: 'Chiến dịch Video ngắn TikTok/Reels',
    mucTieu:
      'Sản xuất 5 kịch bản video ngắn 45 giây thu hút khách mới và chuyển đổi tin nhắn tư vấn',
    han: '3 ngày',
    nganSach: '1000000',
    rangBuoc: 'Đúng bảng giá công ty, câu mở đầu tự nhiên, không dùng từ phóng đại',
    xongKhi: 'Đạt từ 8/10 điểm chấm chéo và có link bài đăng thực tế',
    canDuyet: 'Kịch bản chốt cuối và ngân sách chạy thử trước khi bật',
  },
  {
    label: 'Chuỗi bài mở bán & trang VietQR',
    mucTieu:
      'Lên chuỗi 4 bài giới thiệu sản phẩm chủ lực trên Fanpage kèm trang đặt hàng thanh toán VietQR',
    han: '5 ngày',
    nganSach: '2000000',
    rangBuoc: 'Bám sát ưu đãi thật của tháng này, kiểm tra kỹ mã QR trước khi lên bài',
    xongKhi: 'Trang bán hoạt động mượt và 4 bài viết đạt chuẩn kiểm duyệt',
    canDuyet: 'Mức ưu đãi, bài đăng công khai và ngân sách quảng cáo',
  },
  {
    label: 'Quét vấn đề khách & tối ưu Quảng cáo',
    mucTieu:
      'Tổng hợp 5 câu hỏi khách hay băn khoăn nhất để làm bộ câu trả lời mẫu và bài quảng cáo tin nhắn',
    han: 'Trong ngày',
    nganSach: '500000',
    rangBuoc: 'Chỉ trích dẫn phản hồi thực tế của khách, giọng tư vấn chân thành',
    xongKhi: 'Có bảng câu trả lời mẫu cho Sale và 1 mẫu quảng cáo đạt điểm duyệt',
    canDuyet: 'Ngân sách chạy thử 500.000đ và nội dung tin nhắn mẫu',
  },
] as const;

const DEADLINE_CHIPS = ['Trong ngày', '3 ngày', '5 ngày', '7 ngày', '14 ngày'] as const;
const BUDGET_CHIPS = [
  { label: '0đ (Nội bộ)', value: '0' },
  { label: '500k', value: '500000' },
  { label: '1 triệu', value: '1000000' },
  { label: '2 triệu', value: '2000000' },
  { label: '5 triệu', value: '5000000' },
] as const;

export function TasksPage({ ctx }: { ctx: PortalV2Context }) {
  const [goalDrawerOpen, setGoalDrawerOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<OfficeTaskItem | null>(null);
  const [gateFocus, setGateFocus] = useState<'inspect' | 'ops_url' | 'ceo_verdict' | 'ceo_override'>(
    'inspect',
  );
  const [revisionTarget, setRevisionTarget] = useState<OfficeTaskItem | null>(null);
  const [revisionNote, setRevisionNote] = useState('');
  const [guardBanner, setGuardBanner] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // 6-line Goal Intake state
  const [mucTieu, setMucTieu] = useState('');
  const [han, setHan] = useState('3 ngày');
  const [nganSach, setNganSach] = useState('1000000');
  const [rangBuoc, setRangBuoc] = useState(
    'Đúng sự thật bảng giá công ty, không dùng từ sáo rỗng',
  );
  const [xongKhi, setXongKhi] = useState('Đạt từ 8/10 điểm chấm chéo và có link nghiệm thu thật');
  const [canDuyet, setCanDuyet] = useState('Bài chốt cuối và ngân sách chạy thử');

  // Task inspection & gate state
  const [liveUrl, setLiveUrl] = useState('');
  const [ceoNote, setCeoNote] = useState('');
  const [peerNote, setPeerNote] = useState('');

  const tasks = ctx.v4State?.tasks ?? [];

  // Phiếu của bài đăng trong tuần chỉ duyệt ở trang Tuần này, không có nút duyệt riêng ở đây.
  const choDuyet = useChoDuyet();
  const phieuBai = usePhieuCoBai();
  const phieuTuanNay = new Set(
    tasks.filter((t) => duyetOTuanNay(t, phieuBai)).map((t) => t.task_code),
  );
  const moTuan = () => moTuanNay(ctx.onNavigateSection);

  const openTaskInspection = (
    task: OfficeTaskItem,
    focus: 'inspect' | 'ops_url' | 'ceo_verdict' | 'ceo_override' = 'inspect',
  ) => {
    setSelectedTask(task);
    setGateFocus(focus);
    setLiveUrl(task.ops_evidence_url || '');
    setCeoNote('');
  };

  const applyGoalTemplate = (tpl: (typeof GOAL_TEMPLATES)[number]) => {
    setMucTieu(tpl.mucTieu);
    setHan(tpl.han);
    setNganSach(tpl.nganSach);
    setRangBuoc(tpl.rangBuoc);
    setXongKhi(tpl.xongKhi);
    setCanDuyet(tpl.canDuyet);
  };

  const handleSubmitSixLineGoal = async () => {
    if (!mucTieu.trim()) return;
    setSubmitting(true);
    try {
      const res = await postJson<{ ok?: boolean; ceo_copy_command?: string }>(
        '/api/v4/goals/submit',
        {
          muc_tieu: normalizeNfc(mucTieu),
          han: normalizeNfc(han),
          ngan_sach_vnd: Number(nganSach) || 0,
          rang_buoc: normalizeNfc(rangBuoc),
          xong_khi: normalizeNfc(xongKhi),
          can_toi_duyet: normalizeNfc(canDuyet),
        },
      );
      setGoalDrawerOpen(false);
      setMucTieu('');
      ctx.onNotifyCeoCommand(
        res.data.ceo_copy_command || `＠[CEO] Triển khai mục tiêu 6 dòng: ${mucTieu}`,
        '01. CEO đã tự động chia việc cho các phòng ban & gửi thông báo thực thi',
      );
      await ctx.onRefresh();
    } finally {
      setSubmitting(false);
    }
  };

  const handleCeoVerdict = async (
    task: OfficeTaskItem,
    verdict: 'DUYỆT' | 'SỬA',
    noteText: string,
  ) => {
    setSubmitting(true);
    try {
      const res = await postJson<{
        ok?: boolean;
        unlocked_next_tasks?: number;
        ceo_copy_command?: string;
        detail?: string;
      }>(`/api/v4/tasks/${encodeURIComponent(task.task_code)}/ceo-verdict`, {
        verdict,
        note: normalizeNfc(noteText.trim()),
      });
      if (!res.ok) {
        setGuardBanner(res.data.detail || 'Không thể cập nhật phán quyết cho phiếu này.');
        return;
      }
      setSelectedTask(null);
      setRevisionTarget(null);
      setRevisionNote('');
      setCeoNote('');
      if (res.data.ceo_copy_command) {
        const unlockedCount = res.data.unlocked_next_tasks ?? 0;
        ctx.onNotifyCeoCommand(
          res.data.ceo_copy_command,
          verdict === 'DUYỆT'
            ? unlockedCount > 0
              ? `Đã duyệt phiếu ${task.task_code} & tự động mở khóa ${unlockedCount} bước kế tiếp`
              : `Đã duyệt hoàn tất phiếu ${task.task_code}`
            : `Đã trả phiếu ${task.task_code} về cột Đang làm để Nhân sự AI sửa lại`,
        );
      }
      await ctx.onRefresh();
    } finally {
      setSubmitting(false);
    }
  };

  const handlePeerReviewPass = async (task: OfficeTaskItem) => {
    setSubmitting(true);
    try {
      await postJson('/api/v4/tasks/peer-review', {
        task_code: task.task_code,
        yeu_cau: 2,
        du_kien: 2,
        thuong_hieu: 2,
        dung_duoc_ngay: 2,
        trong_quyen_han: 1,
        three_fixes: peerNote.trim() ? [normalizeNfc(peerNote.trim())] : [],
      });
      setSelectedTask(null);
      setPeerNote('');
      await ctx.onRefresh();
    } finally {
      setSubmitting(false);
    }
  };

  const handleCompleteOpsUrl = async (task: OfficeTaskItem) => {
    if (!liveUrl.trim()) return;
    setSubmitting(true);
    try {
      if (task.status !== 'awaiting_ops') {
        await postJson(`/api/v4/tasks/${encodeURIComponent(task.task_code)}/ceo-verdict`, {
          verdict: 'DUYỆT',
          note: normalizeNfc(ceoNote || 'Chủ xác nhận chuyển sang nghiệm thu link thật'),
        });
      }
      const res = await postJson<{ detail?: string; ceo_copy_command?: string }>(
        `/api/v4/tasks/${encodeURIComponent(task.task_code)}/complete-ops`,
        {
          evidence_url: liveUrl.trim(),
          operator_note: normalizeNfc(ceoNote || 'Đã nghiệm thu link thật'),
        },
      );
      if (!res.ok) {
        setGuardBanner(
          res.data.detail ||
            'Phiếu cần được duyệt nội dung trước khi xác nhận link đăng thực tế.',
        );
        return;
      }
      setSelectedTask(null);
      setLiveUrl('');
      setCeoNote('');
      if (res.data.ceo_copy_command) {
        ctx.onNotifyCeoCommand(
          res.data.ceo_copy_command,
          `Đã lưu link nghiệm thu thật & đóng phiếu ${task.task_code}`,
        );
      }
      await ctx.onRefresh();
    } finally {
      setSubmitting(false);
    }
  };

  const handleScanStuck3h = async () => {
    setSubmitting(true);
    try {
      await postJson('/api/v4/tasks/scan-3h', {});
      await ctx.onRefresh();
    } finally {
      setSubmitting(false);
    }
  };

  const handleGuardedKanbanAction = async (intent: KanbanDropIntent) => {
    if (intent.kind === 'noop') return;

    if (intent.kind === 'blocked') {
      setGuardBanner(intent.reason);
      return;
    }

    if (intent.kind === 'direct_move') {
      await handleDirectQueueMove(intent.taskCode, intent.targetColumn);
      return;
    }

    if (intent.kind === 'request_revision') {
      setGuardBanner(null);
      setRevisionTarget(intent.task);
      setRevisionNote('');
      return;
    }

    if (intent.kind === 'open_gate_modal') {
      setGuardBanner(null);
      openTaskInspection(intent.task, intent.gateMode);
    }
  };

  const handleDirectQueueMove = async (taskCode: string, targetColumn: 'pending' | 'in_progress') => {
    const res = await postJson<{ ok?: boolean; detail?: string }>(
      `/api/v4/tasks/${encodeURIComponent(taskCode)}/move-status`,
      { target_column: targetColumn },
    );
    if (!res.ok) {
      setGuardBanner(res.data.detail || 'Không thể chuyển trạng thái hàng đợi cho phiếu này.');
    } else {
      setGuardBanner(null);
    }
    await ctx.onRefresh();
  };

  const columns: ColumnDef<OfficeTaskItem>[] = [
    {
      accessorKey: 'task_code',
      header: 'Mã phiếu',
      cell: ({ row }) => (
        <span className="font-mono text-xs font-semibold text-primary">
          {row.original.task_code}
        </span>
      ),
    },
    {
      accessorKey: 'title',
      header: 'Đầu việc',
      cell: ({ row }) => (
        <button
          type="button"
          className="text-start font-medium hover:text-primary"
          onClick={() => openTaskInspection(row.original)}
        >
          {row.original.title}
        </button>
      ),
    },
    {
      accessorKey: 'assignee_slug',
      header: 'Người làm → Người duyệt',
      cell: ({ row }) => (
        <span className="text-xs text-muted-foreground">
          {formatRoleDisplayName(row.original.assignee_slug, row.original.assignee_name)} →{' '}
          {formatRoleDisplayName(row.original.reviewer_slug || 'leader')}
        </span>
      ),
    },
    {
      accessorKey: 'status',
      header: 'Trạng thái',
      filterFn: (row, id, val: string[]) => val.includes(String(row.getValue(id))),
      cell: ({ row }) => {
        const meta = formatTaskStatusMeta(row.original.status);
        return <Badge variant={meta.variant}>{meta.label}</Badge>;
      },
    },
    {
      accessorKey: 'review_score',
      header: 'Điểm chất lượng',
      cell: ({ row }) =>
        typeof row.original.review_score === 'number' ? (
          <Badge variant={row.original.review_score >= 8 ? 'default' : 'secondary'}>
            {row.original.review_score}/10
          </Badge>
        ) : (
          <span className="text-xs text-muted-foreground">—</span>
        ),
    },
    {
      id: 'open',
      header: 'Thao tác',
      cell: ({ row }) => (
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-7 px-2 text-xs"
          onClick={() => openTaskInspection(row.original)}
        >
          Xem chi tiết
        </Button>
      ),
    },
  ];

  const selectedHasDraft = Boolean(
    selectedTask?.draft_output && selectedTask.draft_output.trim().length > 0,
  );
  // What the ticket produced (files + the ticket's own text): the team writes results into files, not the draft box.
  const selectedFiles = useTaskFiles(selectedTask?.task_code);
  const selectedIsOverride =
    gateFocus === 'ceo_override' ||
    (selectedTask &&
      !selectedHasDraft &&
      selectedTask.status !== 'awaiting_ceo' &&
      selectedTask.status !== 'review');
  const selectedStatusMeta = selectedTask ? formatTaskStatusMeta(selectedTask.status) : null;
  const selectedOTuanNay = Boolean(selectedTask && phieuTuanNay.has(selectedTask.task_code));

  return (
    <div className="space-y-3" data-testid="v2-tasks-page">
      {choDuyet ? <KhoiBaiChoDuyet soBai={choDuyet.bai} onMo={moTuan} /> : null}
      {guardBanner ? (
        <div
          role="status"
          data-testid="kanban-guard-banner"
          className="flex items-start justify-between gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-950 dark:text-amber-200"
        >
          <div className="flex items-start gap-2">
            <ShieldAlert
              className="mt-0.5 size-4 shrink-0 text-amber-600 dark:text-amber-400"
              aria-hidden="true"
            />
            <span className="leading-relaxed">{guardBanner}</span>
          </div>
          <button
            type="button"
            aria-label="Đóng thông báo"
            onClick={() => setGuardBanner(null)}
            className="rounded p-0.5 text-amber-800 hover:bg-amber-500/20 dark:text-amber-300"
          >
            <X className="size-3.5" aria-hidden="true" />
          </button>
        </div>
      ) : null}

      <Tabs defaultValue="kanban" className="space-y-3">
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
          <TabsList className="min-w-0">
            <TabsTrigger value="kanban" className="gap-1.5 text-xs">
              <KanbanSquare className="size-3.5" aria-hidden="true" />
              Bảng Tiến Độ 5 Bước
            </TabsTrigger>
            <TabsTrigger value="table" className="gap-1.5 text-xs">
              <ListFilter className="size-3.5" aria-hidden="true" />
              Danh Sách Chi Tiết ({tasks.length})
            </TabsTrigger>
          </TabsList>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 text-xs"
              disabled={submitting}
              onClick={() => void handleScanStuck3h()}
            >
              <Radar className="size-3.5" aria-hidden="true" />
              Quét việc chậm &gt; 3h
            </Button>

            <Button
              type="button"
              size="sm"
              className="h-8 gap-1.5 text-xs"
              data-testid="btn-open-6line-goal"
              onClick={() => setGoalDrawerOpen(true)}
            >
              <Plus className="size-3.5" aria-hidden="true" />
              Giao mục tiêu 6 dòng cho 01. CEO
            </Button>
          </div>
        </div>

        <TabsContent value="kanban">
          <KanbanBoard
            tasks={tasks}
            onSelectTask={(task) => openTaskInspection(task, 'inspect')}
            onGuardedAction={(intent) => void handleGuardedKanbanAction(intent)}
            phieuTuanNay={phieuTuanNay}
            onMoTuanNay={moTuan}
          />
        </TabsContent>

        <TabsContent value="table">
          <EnterpriseDataTable
            data={tasks}
            columns={columns}
            searchPlaceholder="Tìm theo tên công việc..."
            renderCompactRow={(t) => {
              const stMeta = formatTaskStatusMeta(t.status);
              return (
                <div className="space-y-2" data-testid={`task-compact-row-${t.task_code}`}>
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      className="min-w-0 flex-1 text-start"
                      onClick={() => openTaskInspection(t)}
                    >
                      <div className="text-sm font-medium leading-snug wrap-break-word text-foreground">
                        {t.title}
                      </div>
                      <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                        Mã phiếu: {t.task_code}
                      </div>
                    </button>
                    <Badge variant={stMeta.variant} className="shrink-0 text-[10px]">
                      {stMeta.label}
                    </Badge>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-2 text-xs">
                    <div className="flex flex-wrap items-center gap-1.5 text-muted-foreground">
                      <span>
                        {formatRoleDisplayName(t.assignee_slug, t.assignee_name)} →{' '}
                        {formatRoleDisplayName(t.reviewer_slug || 'leader')}
                      </span>
                      {typeof t.review_score === 'number' ? (
                        <Badge
                          variant={t.review_score >= 8 ? 'default' : 'secondary'}
                          className="text-[10px]"
                        >
                          {t.review_score}/10
                        </Badge>
                      ) : null}
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="h-8 px-2.5 text-xs"
                      onClick={() => openTaskInspection(t)}
                    >
                      Xem chi tiết
                    </Button>
                  </div>
                </div>
              );
            }}
          />
        </TabsContent>
      </Tabs>

      {/* 1. Guided 6-Line Goal Intake -> 01. CEO Auto-Delegation */}
      <Credenza desktopVariant="sheet" open={goalDrawerOpen} onOpenChange={setGoalDrawerOpen}>
        <CredenzaContent className="sm:max-w-lg" data-testid="six-line-goal-drawer">
          <CredenzaHeader>
            <CredenzaTitle>Giao Việc Mới (01. CEO Tự Động Phân Phòng Ban)</CredenzaTitle>
            <CredenzaDescription>
              Chọn nhanh 1 mẫu gợi ý bên dưới hoặc nhập yêu cầu của bạn — 01. CEO sẽ tự tách thành
              các đầu việc cụ thể cho từng nhân sự AI.
            </CredenzaDescription>
          </CredenzaHeader>

          <CredenzaBody className="space-y-3.5 px-4">
            {/* 1-Tap Non-Tech Templates */}
            <div className="space-y-1.5 rounded-lg border bg-muted/25 p-2.5">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-foreground">
                <Sparkles className="size-3.5 text-primary" aria-hidden="true" />
                <span>Điền nhanh bằng mẫu có sẵn (1 chạm):</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {GOAL_TEMPLATES.map((tpl) => (
                  <button
                    key={tpl.label}
                    type="button"
                    onClick={() => applyGoalTemplate(tpl)}
                    className="rounded-full border bg-background px-2.5 py-1 text-[11px] font-medium text-foreground transition-colors hover:border-primary/50 hover:bg-primary/8"
                  >
                    + {tpl.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1">
              <Label className="text-xs font-medium">1. Bạn muốn đội AI làm gì?</Label>
              <Textarea
                value={mucTieu}
                onChange={(e) => setMucTieu(e.target.value)}
                placeholder="VD: Làm 5 bài giới thiệu Hộp Quà Tết Doanh Nghiệp trên Fanpage kèm trang đặt hàng VietQR"
                className="min-h-18 text-sm"
              />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label className="text-xs font-medium">2. Thời hạn mong muốn</Label>
                <Input value={han} onChange={(e) => setHan(e.target.value)} className="h-9 text-sm" />
                <div className="flex flex-wrap gap-1">
                  {DEADLINE_CHIPS.map((d) => (
                    <button
                      key={d}
                      type="button"
                      onClick={() => setHan(d)}
                      className="rounded border bg-muted/40 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                    >
                      {d}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-1">
                  <Label className="text-xs font-medium">3. Ngân sách tối đa</Label>
                  <span className="text-[11px] font-semibold text-primary">
                    {formatVnd(Number(nganSach) || 0)}
                  </span>
                </div>
                <Input
                  type="number"
                  value={nganSach}
                  onChange={(e) => setNganSach(e.target.value)}
                  className="h-9 text-sm"
                />
                <div className="flex flex-wrap gap-1">
                  {BUDGET_CHIPS.map((b) => (
                    <button
                      key={b.value}
                      type="button"
                      onClick={() => setNganSach(b.value)}
                      className="rounded border bg-muted/40 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                    >
                      {b.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="space-y-1">
              <Label className="text-xs font-medium">4. Lưu ý bắt buộc (Giá bán &amp; Thương hiệu)</Label>
              <Input
                value={rangBuoc}
                onChange={(e) => setRangBuoc(e.target.value)}
                className="h-9 text-sm"
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs font-medium">5. Kết quả bàn giao cần đạt</Label>
              <Input
                value={xongKhi}
                onChange={(e) => setXongKhi(e.target.value)}
                className="h-9 text-sm"
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs font-medium">6. Khoản nào cần hỏi ý kiến bạn trước?</Label>
              <Input
                value={canDuyet}
                onChange={(e) => setCanDuyet(e.target.value)}
                className="h-9 text-sm"
              />
            </div>
          </CredenzaBody>

          <CredenzaFooter>
            <Button
              type="button"
              className="min-h-10 w-full text-xs sm:w-auto sm:text-sm"
              disabled={submitting || !mucTieu.trim()}
              onClick={() => void handleSubmitSixLineGoal()}
            >
              Giao 01. CEO chia việc &amp; Bắt đầu
            </Button>
          </CredenzaFooter>
        </CredenzaContent>
      </Credenza>

      {/* 2. Controlled CEO Pullback Modal ("Trả bài bắt AI sửa lại") */}
      <Credenza
        open={Boolean(revisionTarget)}
        onOpenChange={(open) => {
          if (!open) setRevisionTarget(null);
        }}
      >
        <CredenzaContent className="sm:max-w-md" data-testid="ceo-revision-modal">
          {revisionTarget ? (
            <>
              <CredenzaHeader>
                <CredenzaTitle className="flex items-center gap-2 text-amber-700 dark:text-amber-300">
                  <RotateCcw className="size-4" aria-hidden="true" />
                  Yêu cầu sửa lại công việc
                </CredenzaTitle>
                <CredenzaDescription>
                  Phiếu <strong>{revisionTarget.task_code}</strong> sẽ chuyển về cột{' '}
                  <strong>Đang làm</strong> kèm hướng dẫn của bạn để{' '}
                  <strong>
                    {formatRoleDisplayName(
                      revisionTarget.assignee_slug,
                      revisionTarget.assignee_name,
                    )}
                  </strong>{' '}
                  chỉnh sửa lại.
                </CredenzaDescription>
              </CredenzaHeader>

              <CredenzaBody className="space-y-3 px-4 text-xs">
                <div className="space-y-1.5">
                  <div className="font-medium text-muted-foreground">Chọn nhanh điểm cần sửa:</div>
                  <div className="flex flex-wrap gap-1.5">
                    {QUICK_REVISION_CHIPS.map((chip) => (
                      <button
                        key={chip}
                        type="button"
                        onClick={() => setRevisionNote(chip)}
                        className="rounded-md border bg-muted/40 px-2 py-1 text-start text-[11px] text-foreground transition-colors hover:border-amber-500/50 hover:bg-amber-500/10"
                      >
                        + {chip}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="space-y-1">
                  <Label className="text-xs">Hướng dẫn chỉnh sửa của bạn (bắt buộc)</Label>
                  <Textarea
                    data-testid="ceo-revision-note-input"
                    value={revisionNote}
                    onChange={(e) => setRevisionNote(e.target.value)}
                    placeholder="Ghi rõ điểm chưa ưng để nhân sự AI sửa trúng ý..."
                    className="min-h-20 text-xs"
                  />
                </div>
              </CredenzaBody>

              <CredenzaFooter className="gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setRevisionTarget(null)}
                >
                  Huỷ
                </Button>
                <Button
                  type="button"
                  data-testid="ceo-revision-submit-btn"
                  disabled={submitting || !revisionNote.trim()}
                  onClick={() => void handleCeoVerdict(revisionTarget, 'SỬA', revisionNote)}
                >
                  Gửi yêu cầu sửa lại
                </Button>
              </CredenzaFooter>
            </>
          ) : null}
        </CredenzaContent>
      </Credenza>

      {/* 3. Guarded Task Inspection, CEO Approval & Ops URL Proof Drawer */}
      <Credenza
        desktopVariant="sheet"
        open={Boolean(selectedTask)}
        onOpenChange={(open) => !open && setSelectedTask(null)}
      >
        <CredenzaContent className="sm:max-w-md" data-testid="task-gate-drawer">
          {selectedTask && selectedStatusMeta ? (
            <>
              <CredenzaHeader>
                <div className="flex items-center justify-between gap-2">
                  <Badge variant={selectedStatusMeta.variant}>{selectedStatusMeta.label}</Badge>
                  <span className="font-mono text-xs text-muted-foreground">
                    Mã phiếu: {selectedTask.task_code}
                  </span>
                </div>
                <CredenzaTitle className="mt-1 text-base leading-snug">
                  {selectedTask.title}
                </CredenzaTitle>
                <CredenzaDescription className="text-xs">
                  Phụ trách:{' '}
                  {formatRoleDisplayName(selectedTask.assignee_slug, selectedTask.assignee_name)} ·
                  Kiểm tra chéo: {formatRoleDisplayName(selectedTask.reviewer_slug || 'leader')}
                </CredenzaDescription>
              </CredenzaHeader>

              <CredenzaBody className="space-y-3.5 px-4 text-xs">
                {selectedTask.depends_on_code ? (
                  <div className="rounded-lg border bg-muted/30 px-3 py-2 text-[11px] text-muted-foreground">
                    Thực hiện sau khi hoàn tất phiếu:{' '}
                    <strong className="font-mono text-foreground">
                      {selectedTask.depends_on_code}
                    </strong>
                  </div>
                ) : null}

                {/* AI Draft Preview */}
                <div className="space-y-1.5 rounded-lg border bg-card p-3">
                  <div className="flex items-center justify-between font-semibold text-foreground">
                    <span className="inline-flex items-center gap-1.5">
                      <FileText className="size-3.5 text-primary" aria-hidden="true" />
                      Nội dung Nhân sự AI đã soạn
                    </span>
                    {typeof selectedTask.review_score === 'number' ? (
                      <Badge variant={selectedTask.review_score >= 8 ? 'default' : 'secondary'}>
                        Điểm kiểm tra {selectedTask.review_score}/10
                      </Badge>
                    ) : null}
                  </div>
                  {selectedHasDraft ? (
                    <div className="max-h-36 overflow-y-auto rounded bg-muted/40 p-2.5 text-xs leading-relaxed whitespace-pre-wrap text-foreground">
                      {selectedTask.draft_output}
                    </div>
                  ) : selectedFiles?.noi_dung ? (
                    <div
                      className="max-h-64 overflow-y-auto rounded bg-muted/40 p-2.5 text-xs leading-relaxed whitespace-pre-wrap text-foreground"
                      data-testid="task-ticket-text"
                    >
                      {selectedFiles.noi_dung}
                    </div>
                  ) : (
                    <div className="rounded border border-dashed p-2.5 text-muted-foreground">
                      Nhân sự AI đang thực hiện và chưa nộp bản nháp lên phiếu này.
                    </div>
                  )}
                </div>

                <TaskFilesPanel files={selectedFiles} />

                {selectedOTuanNay ? (
                  <div
                    className="space-y-2 rounded-lg border border-primary/30 bg-primary/5 p-3"
                    data-testid="task-gate-tuan-nay"
                  >
                    <p className="text-[16px] text-foreground">
                      Đây là một bài đăng trong tuần. Anh/chị đồng ý, sửa hoặc bỏ bài ở trang Tuần
                      này.
                    </p>
                    <Button type="button" className="min-h-12 w-full" onClick={moTuan}>
                      Mở Tuần này
                    </Button>
                  </div>
                ) : null}

                {/* Gate A: CEO Verdict (Approve or Special Override) */}
                {!selectedOTuanNay &&
                selectedTask.status !== 'done' &&
                (!selectedTask.requires_ops_handoff || Boolean(selectedTask.ops_evidence_url)) ? (
                  <div
                    className={
                      selectedIsOverride
                        ? 'space-y-2 rounded-lg border border-amber-500/40 bg-amber-500/8 p-3'
                        : 'space-y-2 rounded-lg border border-primary/30 bg-primary/5 p-3'
                    }
                  >
                    <div className="flex items-center gap-1.5 font-semibold text-foreground">
                      {selectedIsOverride ? (
                        <>
                          <AlertTriangle className="size-3.5 text-amber-600" aria-hidden="true" />
                          <span>Duyệt đặc cách của Chủ doanh nghiệp</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 className="size-3.5 text-primary" aria-hidden="true" />
                          <span>Xác nhận hoàn tất công việc</span>
                        </>
                      )}
                    </div>
                    {selectedIsOverride ? (
                      <p className="text-[11px] leading-relaxed text-muted-foreground">
                        Công việc này chưa có bản nháp trên hệ thống. Nếu bạn đã xử lý trực tiếp bên
                        ngoài, hãy ghi ngắn gọn lý do để lưu sổ và mở khóa bước kế tiếp.
                      </p>
                    ) : null}
                    <Input
                      data-testid="ceo-approve-note-input"
                      value={ceoNote}
                      onChange={(e) => setCeoNote(e.target.value)}
                      placeholder={
                        selectedIsOverride
                          ? 'Lý do duyệt đặc cách (bắt buộc)...'
                          : 'Ghi chú thêm của bạn (không bắt buộc)...'
                      }
                      className="h-9 text-xs"
                    />
                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        size="sm"
                        data-testid="ceo-approve-submit-btn"
                        className="min-h-9 flex-1"
                        disabled={submitting || Boolean(selectedIsOverride && !ceoNote.trim())}
                        onClick={() =>
                          void handleCeoVerdict(
                            selectedTask,
                            'DUYỆT',
                            selectedIsOverride ? `[ĐẶC CÁCH CHỦ] ${ceoNote}` : ceoNote,
                          )
                        }
                      >
                        {selectedIsOverride
                          ? 'Xác nhận Duyệt đặc cách'
                          : 'Duyệt & Hoàn tất công việc'}
                      </Button>
                      {selectedHasDraft ? (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="min-h-9"
                          onClick={() => {
                            const target = selectedTask;
                            setSelectedTask(null);
                            setRevisionTarget(target);
                          }}
                        >
                          Yêu cầu sửa
                        </Button>
                      ) : null}
                    </div>
                  </div>
                ) : null}

                {/* Gate B: Verified Live URL (Ops Proof) */}
                {!selectedOTuanNay &&
                (selectedTask.status === 'awaiting_ops' ||
                  Boolean(selectedTask.requires_ops_handoff)) ? (
                  <div className="space-y-2 rounded-lg border border-indigo-500/35 bg-indigo-500/6 p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-foreground">
                      <Clock className="size-3.5 text-indigo-600" aria-hidden="true" />
                      Dán đường link bài/trang đã đăng thực tế
                    </div>
                    <Input
                      data-testid="ops-live-url-input"
                      value={liveUrl}
                      onChange={(e) => setLiveUrl(e.target.value)}
                      placeholder="https://facebook.com/... hoặc link trang đã đăng"
                      className="h-9 text-xs"
                    />
                    <Button
                      type="button"
                      size="sm"
                      data-testid="ops-live-url-submit-btn"
                      className="min-h-9 w-full"
                      disabled={submitting || !liveUrl.trim()}
                      onClick={() => void handleCompleteOpsUrl(selectedTask)}
                    >
                      Lưu đường link &amp; Hoàn tất
                    </Button>
                  </div>
                ) : null}

                {/* Secondary Manual Peer Review Simulator */}
                {coChamTay(selectedTask, selectedOTuanNay) ? (
                  <div className="space-y-2 rounded-lg border p-3">
                    <div className="font-semibold text-foreground">
                      Chấm điểm thay Trưởng phòng AI (từ 8/10 điểm sẽ đạt)
                    </div>
                    <Textarea
                      value={peerNote}
                      onChange={(e) => setPeerNote(e.target.value)}
                      placeholder="Nhận xét chất lượng (tùy chọn)..."
                      className="min-h-14 text-xs"
                    />
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      className="min-h-9 w-full sm:w-auto"
                      disabled={submitting}
                      onClick={() => void handlePeerReviewPass(selectedTask)}
                    >
                      Xác nhận Đạt Kiểm Tra (9/10)
                    </Button>
                  </div>
                ) : null}
              </CredenzaBody>
            </>
          ) : null}
        </CredenzaContent>
      </Credenza>
    </div>
  );
}
