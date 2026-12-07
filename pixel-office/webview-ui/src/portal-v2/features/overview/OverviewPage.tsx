// typescript ~5.9 / src/portal-v2/features/overview/OverviewPage.tsx / Executive Overview & Structured 21:00 Digest
import { formatRoiPct, formatVnd } from '@v2/api/portalApi.js';
import { CeoChatPanel } from '@v2/components/ceo-chat/CeoChatPanel.js';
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
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { formatDepartmentLabel, parseDaily21hDigest } from '@v2/lib/humanizeBusinessText.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CalendarClock,
  CheckCircle2,
  Database,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import { useMemo } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { CANONICAL_SIX_DEPARTMENTS } from '../../../crm/crmTypes.js';

interface OverviewTooltipItem {
  name?: string;
  value?: number | string;
  color?: string;
}

function OverviewChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: OverviewTooltipItem[];
  label?: string;
}) {
  if (!active || !payload || payload.length === 0) return null;
  return (
    <div className="rounded-lg border border-border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-md">
      <div className="mb-1 font-semibold text-popover-foreground">{label}</div>
      <div className="space-y-0.5">
        {payload.map((entry, idx) => (
          <div key={idx} className="flex items-center justify-between gap-3">
            <span className="text-muted-foreground">{entry.name}:</span>
            <span className="font-semibold tabular-nums text-popover-foreground">
              {entry.value ?? 0}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function OverviewPage({ ctx }: { ctx: PortalV2Context }) {
  const activeRoles = useMemo(
    () => ctx.fullRoster.filter((r) => r.active !== false),
    [ctx.fullRoster],
  );
  const tasks = useMemo(() => ctx.v4State?.tasks ?? [], [ctx.v4State?.tasks]);
  const openTasks = tasks.filter((t) => t.status !== 'done');
  const doneTasks = tasks.filter((t) => t.status === 'done');
  const pendingDecisions = ctx.v4State?.pending_decisions_count ?? 0;
  const pendingQuestions = ctx.pendingQuestions.length;
  const attentionTotal = pendingDecisions + pendingQuestions;

  const roi = ctx.v4State?.finance_roi;
  const totalRevenue = roi?.net_revenue_vnd ?? 0;
  const totalCost = roi?.total_cost_vnd ?? 0;
  const roiPct = roi?.monthly_roi_pct ?? 0;

  const deptChartData = useMemo(() => {
    return CANONICAL_SIX_DEPARTMENTS.map((dept) => {
      const staffInDept = activeRoles.filter((r) => r.department_name === dept);
      const slugs = new Set(staffInDept.map((r) => r.slug.toLowerCase()));
      const taskCount = tasks.filter((t) =>
        slugs.has((t.assignee_slug ?? '').toLowerCase()),
      ).length;
      const shortName = dept
        .replace('Chiến lược & Nội dung', 'Chiến lược')
        .replace('Quảng cáo & Số liệu', 'Ads & Số');
      return {
        name: shortName,
        nhanSuAi: staffInDept.length,
        phieuViec: taskCount,
      };
    });
  }, [activeRoles, tasks]);

  const handoffs = useMemo(() => ctx.overview?.handoffs ?? [], [ctx.overview?.handoffs]);
  const assets = useMemo(
    () => ctx.overview?.rendered_assets ?? [],
    [ctx.overview?.rendered_assets],
  );
  const handoffsPage = useClientPagination(handoffs, 4);
  const assetsPage = useClientPagination(assets, 6);
  const digest = useMemo(
    () => parseDaily21hDigest(ctx.v4State?.daily_21h_report),
    [ctx.v4State?.daily_21h_report],
  );
  const hasDigestData =
    Boolean(ctx.v4State?.daily_21h_report) ||
    digest.doneToday.length > 0 ||
    digest.awaitingApproval.length > 0 ||
    digest.tomorrowPlan.length > 0;


  return (
    <div className="space-y-4" data-testid="v2-overview-page">
      {/* 4 Executive KPI Cards (@container/main responsive 2x2 <-> 4-col) */}
      <div className="grid grid-cols-2 gap-3.5 @3xl/main:grid-cols-4 @3xl/main:gap-4">
        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-4 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Đội hình Nhân sự AI Đang Trực
            </CardTitle>
            <Bot className="size-4 shrink-0 text-primary" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-4 @xl/main:px-6">
            <div className="text-lg font-bold @xl/main:text-2xl">{activeRoles.length} vai</div>
            <p className="mt-1 text-xs text-muted-foreground">
              6 phòng ban · {ctx.skillsCatalog.length} nghiệp vụ chuyên môn
            </p>
          </CardContent>
        </Card>

        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-4 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Tiến độ Công việc Trong Ngày
            </CardTitle>
            <CheckCircle2 className="size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-4 @xl/main:px-6">
            <div className="text-lg font-bold @xl/main:text-2xl">
              {openTasks.length} đang chạy / {doneTasks.length} xong
            </div>
            <p className="mt-1 text-xs text-muted-foreground">
              Trưởng phòng AI kiểm tra chéo trước khi trình Chủ
            </p>
          </CardContent>
        </Card>

        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-4 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Việc Cần Bạn Quyết Định Ngay
            </CardTitle>
            <ShieldAlert className="size-4 shrink-0 text-destructive" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-4 @xl/main:px-6">
            <div className="text-lg font-bold @xl/main:text-2xl">{attentionTotal} mục</div>
            <p className="mt-1 text-xs text-muted-foreground">
              {pendingQuestions} câu hỏi xin ý kiến · {pendingDecisions} đề xuất chi tiêu/đăng bài
            </p>
          </CardContent>
        </Card>

        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-4 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Doanh thu Thực Nhận &amp; Hiệu suất
            </CardTitle>
            <TrendingUp className="size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-4 @xl/main:px-6">
            <div className="text-lg font-bold @xl/main:text-2xl">{formatVnd(totalRevenue)}</div>
            <p className="mt-1 text-xs text-muted-foreground">
              Chi phí: {formatVnd(totalCost)} · Tỷ suất sinh lời: {formatRoiPct(roiPct)}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Owner ↔ CEO conversation: directives go to the Trực ban queue, history stays readable (docs/24) */}
      <CeoChatPanel onOpenApprovals={() => ctx.onNavigateSection('approvals')} />

      {/* Main Analytics + Handoff Grid */}
      <div className="grid gap-4 @4xl/main:grid-cols-7">
        <Card className="py-3.5 @4xl/main:col-span-4">
          <CardHeader className="pb-1.5">
            <CardTitle className="text-sm font-semibold">
              Khối lượng Công việc &amp; Nhân sự AI theo 6 Phòng ban
            </CardTitle>
            <CardDescription className="text-xs">
              Cập nhật tự động theo tiến độ thực tế của từng phòng ban
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-44 w-full">
              <ResponsiveContainer
                width="100%"
                height="100%"
                initialDimension={{ width: 520, height: 230 }}
              >
                <BarChart data={deptChartData}>
                  <CartesianGrid
                    stroke="var(--border)"
                    strokeDasharray="3 3"
                    vertical={false}
                  />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
                    axisLine={false}
                    tickLine={false}
                    width={28}
                  />
                  <Tooltip
                    cursor={{ fill: 'var(--muted)', fillOpacity: 0.16, stroke: 'none' }}
                    content={<OverviewChartTooltip />}
                  />
                  <Bar
                    dataKey="nhanSuAi"
                    name="Nhân sự AI"
                    fill="var(--chart-1)"
                    radius={[4, 4, 0, 0]}
                  />
                  <Bar
                    dataKey="phieuViec"
                    name="Phiếu việc"
                    fill="var(--chart-2)"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="py-4 @4xl/main:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-sm font-semibold">
                Bàn Giao Công Việc Giữa Các Phòng
              </CardTitle>
              <CardDescription className="text-xs">
                {ctx.overview?.stats?.active_memories ?? 0} thông tin chuẩn đã xác thực trong sổ chung
              </CardDescription>
            </div>
            <Database className="size-4 text-muted-foreground" aria-hidden="true" />
          </CardHeader>
          <CardContent className="space-y-2.5">
            {handoffs.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                Chưa có bản ghi bàn giao nào.
              </p>
            ) : (
              <>
                {handoffsPage.pageItems.map((h) => (
                  <div key={h.department} className="rounded-lg border bg-muted/25 p-2.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="outline" className="text-[11px] font-medium">
                        {formatDepartmentLabel(h.department)}
                      </Badge>
                      <span className="text-[11px] text-muted-foreground">
                        {h.updated_at?.slice(0, 10)}
                      </span>
                    </div>
                    <p className="mt-1.5 font-medium wrap-break-word text-foreground">
                      {h.working_on}
                    </p>
                    <p className="mt-0.5 wrap-break-word text-muted-foreground">
                      Bước tiếp: {h.next_steps}
                    </p>
                  </div>
                ))}

                <PaginationBar
                  compact
                  page={handoffsPage.page}
                  totalPages={handoffsPage.totalPages}
                  totalItems={handoffsPage.totalItems}
                  rangeStart={handoffsPage.rangeStart}
                  rangeEnd={handoffsPage.rangeEnd}
                  unitLabel="phòng"
                  testId="overview-handoffs-pagination"
                  onPageChange={handoffsPage.setPage}
                />
              </>
            )}

            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="w-full justify-between text-xs"
              onClick={() => ctx.onNavigateSection('departments')}
            >
              <span>Xem toàn bộ sơ đồ 6 phòng ban</span>
              <ArrowRight className="size-3.5" aria-hidden="true" />
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Structured 21:00 Executive Digest & Campaign Assets (Zero Emojis / Zero Raw IDs) */}
      {(hasDigestData || assets.length > 0) && (
        <div className="grid gap-4 @3xl/main:grid-cols-2">
          <Card className="py-4" data-testid="v2-daily-digest-card">
            <CardHeader className="flex flex-row items-center justify-between gap-2 pb-2.5">
              <div>
                <CardTitle className="text-sm font-semibold">Bản tin Điều hành 21:00</CardTitle>
                <CardDescription className="text-xs">
                  Tóm tắt gọn 4 mục cốt lõi trong ngày để Chủ doanh nghiệp nắm trong 10 giây
                </CardDescription>
              </div>
              <Badge variant="secondary" className="shrink-0 text-[11px]">
                Tóm tắt cuối ngày
              </Badge>
            </CardHeader>

            <CardContent className="space-y-2.5 text-xs">
              {/* 1. Completed Today */}
              <div className="rounded-lg border border-emerald-500/25 bg-emerald-500/6 p-3">
                <div className="flex items-center gap-1.5 font-semibold text-emerald-800 dark:text-emerald-300">
                  <CheckCircle2 className="size-3.5 shrink-0" aria-hidden="true" />
                  <span>Đã hoàn thành hôm nay</span>
                </div>
                {digest.doneToday.length === 0 ? (
                  <p className="mt-1 text-muted-foreground">
                    Các đầu việc trong ngày đang được đội AI thực hiện.
                  </p>
                ) : (
                  <ul className="mt-1.5 space-y-1 ps-5 list-disc text-foreground">
                    {digest.doneToday.map((item, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* 2. Blockers */}
              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-semibold text-foreground">
                    <AlertTriangle
                      className={
                        digest.blockers.length > 0
                          ? 'size-3.5 shrink-0 text-amber-600'
                          : 'size-3.5 shrink-0 text-emerald-600'
                      }
                      aria-hidden="true"
                    />
                    <span>Điểm nghẽn cần gỡ</span>
                  </div>
                  {digest.blockers.length === 0 ? (
                    <Badge variant="outline" className="text-[10px] text-emerald-700 dark:text-emerald-300">
                      Thông suốt
                    </Badge>
                  ) : null}
                </div>
                {digest.blockers.length === 0 ? (
                  <p className="mt-1 text-muted-foreground">Không có công việc nào đang bị kẹt.</p>
                ) : (
                  <ul className="mt-1.5 space-y-1 ps-5 list-disc text-foreground">
                    {digest.blockers.map((item, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* 3. Awaiting Owner Approval */}
              <div
                className={
                  digest.awaitingApproval.length > 0
                    ? 'rounded-lg border border-destructive/30 bg-destructive/6 p-3'
                    : 'rounded-lg border bg-muted/20 p-3'
                }
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-semibold text-foreground">
                    <ShieldAlert
                      className={
                        digest.awaitingApproval.length > 0
                          ? 'size-3.5 shrink-0 text-destructive'
                          : 'size-3.5 shrink-0 text-muted-foreground'
                      }
                      aria-hidden="true"
                    />
                    <span>Chờ bạn phê duyệt ({digest.awaitingApproval.length})</span>
                  </div>
                  {digest.awaitingApproval.length > 0 ? (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      className="h-7 gap-1 px-2.5 text-[11px]"
                      onClick={() => ctx.onNavigateSection('approvals')}
                    >
                      <span>Mở duyệt ngay</span>
                      <ArrowRight className="size-3" aria-hidden="true" />
                    </Button>
                  ) : null}
                </div>
                {digest.awaitingApproval.length === 0 ? (
                  <p className="mt-1 text-muted-foreground">
                    Không có tờ trình nào đang chờ bạn phê duyệt.
                  </p>
                ) : (
                  <ul className="mt-1.5 space-y-1.5 ps-5 list-disc text-foreground">
                    {digest.awaitingApproval.map((item, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* 4. Tomorrow Priorities */}
              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-semibold text-foreground">
                    <CalendarClock className="size-3.5 shrink-0 text-primary" aria-hidden="true" />
                    <span>Kế hoạch ưu tiên tiếp theo</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => ctx.onNavigateSection('tasks')}
                    className="text-[11px] font-medium text-primary hover:underline"
                  >
                    Xem bảng việc →
                  </button>
                </div>
                {digest.tomorrowPlan.length === 0 ? (
                  <p className="mt-1 text-muted-foreground">
                    Sẵn sàng nhận mục tiêu mới từ Chủ doanh nghiệp.
                  </p>
                ) : (
                  <ul className="mt-1.5 space-y-1 ps-5 list-disc text-foreground">
                    {digest.tomorrowPlan.map((item, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </CardContent>
          </Card>

          <Card className="py-4">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold">
                Ấn phẩm Chiến dịch Đã Xuất ({assets.length})
              </CardTitle>
              <CardDescription className="text-xs">
                Hình ảnh và ấn phẩm do đội Thiết kế &amp; Media tạo ra cho chiến dịch
              </CardDescription>
            </CardHeader>
            <CardContent>
              {assets.length === 0 ? (
                <p className="text-xs text-muted-foreground">
                  Khi đội Thiết kế &amp; Sản xuất hoàn thành hình ảnh hoặc banner chiến dịch, bản
                  xem trước sẽ hiển thị trực tiếp tại đây để bạn kiểm tra nhanh.
                </p>
              ) : (
                <div className="space-y-2.5">
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                    {assetsPage.pageItems.map((a) => (
                      <a
                        key={a.campaign_path}
                        href={a.url}
                        target="_blank"
                        rel="noreferrer"
                        className="group overflow-hidden rounded-lg border bg-muted/30 p-1.5 text-xs hover:border-primary"
                      >
                        <div className="truncate font-medium group-hover:text-primary">{a.name}</div>
                      </a>
                    ))}
                  </div>

                  <PaginationBar
                    compact
                    page={assetsPage.page}
                    totalPages={assetsPage.totalPages}
                    totalItems={assetsPage.totalItems}
                    rangeStart={assetsPage.rangeStart}
                    rangeEnd={assetsPage.rangeEnd}
                    unitLabel="ấn phẩm"
                    testId="overview-assets-pagination"
                    onPageChange={assetsPage.setPage}
                  />
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
