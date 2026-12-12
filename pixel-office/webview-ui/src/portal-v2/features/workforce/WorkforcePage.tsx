/* eslint-disable react-refresh/only-export-components */
// typescript ~5.9 / src/portal-v2/features/workforce/WorkforcePage.tsx / AI Workforce CRM (Paperclip OrgChart + shadcn-admin Users/Apps)
import type { ColumnDef } from '@tanstack/react-table';
import {
  extractSeatUid,
  postJson,
  type SkillCatalogItem,
} from '@v2/api/portalApi.js';
import { EnterpriseDataTable } from '@v2/components/data-table/EnterpriseDataTable.js';
import { LemoOpuscarCard } from '@v2/components/ky-nang-ngoai/LemoOpuscarCard.js';
import {
  OrgChartCanvas,
  type OrgChartCanvasProps,
} from '@v2/components/org-chart/OrgChartCanvas.js';
import { SessionTreePanel } from '@v2/components/org-chart/SessionTreePanel.js';
import { useWorkFlow } from '@v2/components/org-chart/useWorkFlow.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import {
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { Switch } from '@v2/components/ui/switch.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import {
  formatRoleDisplayName,
  formatSkillDisplayName,
} from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  ArrowUpCircle,
  BookOpen,
  Bot,
  Compass,
  Flame,
  MessagesSquare,
  Network,
  Puzzle,
  Search,
  ShieldCheck,
  Users,
} from 'lucide-react';
import { useMemo, useState } from 'react';

import { CANONICAL_SIX_DEPARTMENTS } from '../../../crm/crmTypes.js';
import {
  getSkillChipName,
  resolveSkillTrustLevel,
  type RosterRoleItem,
  type TrustRosterItem,
} from '../../../vn/vnOfficeDrawerHelpers.js';
import { choLenCap, chuyenLenCap } from './lenCap.js';
import { RoleToggleConfirm, type RoleToggleRequest } from './RoleToggleConfirm.js';

interface StaffTableRow {
  slug: string;
  displayName: string;
  departmentName: string;
  tier: string;
  model: string;
  active: boolean;
  trustLevel: number;
  trustLabel: string;
  passStreak: number;
  peerReviewerLabel: string;
  skillChips: Array<{ slug: string; label: string; level: number }>;
  seatUid?: string;
}

export type SkillHealthFilterMode = 'all' | 'overlay' | 'needs_attention';

export function filterSkillsCatalog(
  skills: readonly SkillCatalogItem[],
  query: string,
  mode: SkillHealthFilterMode = 'all',
): SkillCatalogItem[] {
  const q = query.trim().toLowerCase();
  return skills.filter((s) => {
    if (mode === 'overlay' && !s.customized && !s.has_overlay) {
      return false;
    }
    if (mode === 'needs_attention') {
      const lowPass =
        typeof s.pass_rate_pct === 'number' && (s.reviews_count ?? 0) > 0 && s.pass_rate_pct < 80;
      if (!lowPass && !s.is_stale_30d) {
        return false;
      }
    }
    if (!q) return true;
    const readable = formatSkillDisplayName(s.slug, s.name).toLowerCase();
    return (
      readable.includes(q) ||
      s.slug.toLowerCase().includes(q) ||
      s.name.toLowerCase().includes(q) ||
      s.description.toLowerCase().includes(q)
    );
  });
}

/** The org chart with the team's live work flow; it polls only while the chart's tab is open. */
function LiveOrgChart(props: OrgChartCanvasProps) {
  const liveFlow = useWorkFlow(true);
  return <OrgChartCanvas {...props} liveFlow={liveFlow} />;
}

export function WorkforcePage({
  ctx,
  defaultTab = 'org_chart',
}: {
  ctx: PortalV2Context;
  defaultTab?: 'org_chart' | 'desktop_sessions' | 'roster_table' | 'modules_skills';
}) {
  const [busySlug, setBusySlug] = useState<string | null>(null);
  const [skillFilter, setSkillFilter] = useState('');
  const [skillHealthMode, setSkillHealthMode] = useState<SkillHealthFilterMode>('all');

  const trustMap = useMemo(() => {
    const map = new Map<string, TrustRosterItem>();
    for (const item of ctx.v4State?.trust_roster ?? []) {
      map.set(item.agent_slug.toLowerCase(), item);
    }
    return map;
  }, [ctx.v4State?.trust_roster]);

  const tableRows: StaffTableRow[] = useMemo(() => {
    return ctx.fullRoster.map((r: RosterRoleItem) => {
      const tr = trustMap.get(r.slug.toLowerCase());
      const rawSkills = (tr?.skills && tr.skills.length > 0 ? tr.skills : r.default_skills) ?? [];
      const skillChips = rawSkills.slice(0, 4).map((sk) => {
        const sName = getSkillChipName(sk);
        return {
          slug: sName,
          label: formatSkillDisplayName(sName),
          level: resolveSkillTrustLevel(tr, sk),
        };
      });
      return {
        slug: r.slug,
        displayName: formatRoleDisplayName(r.slug, r.display_name),
        departmentName: r.department_name || 'Chuyên môn',
        tier: r.tier || 'core',
        model: (r.model || 'sonnet').toLowerCase(),
        active: r.active !== false,
        trustLevel: tr?.trust_level ?? 1,
        trustLabel: tr?.trust_label ?? 'Lv.1 · Giám sát',
        passStreak: tr?.consecutive_pass_streak ?? 0,
        peerReviewerLabel: formatRoleDisplayName(tr?.peer_reviewer || r.reviewer_slug || 'ceo'),
        skillChips,
        seatUid: extractSeatUid(r.visual_profile),
      };
    });
  }, [ctx.fullRoster, trustMap]);

  // Every on/off goes through a confirm dialog first: changing the team is a red-lane change.
  const [toggleRequest, setToggleRequest] = useState<RoleToggleRequest | null>(null);
  const handleToggleModuleRole = (role: RosterRoleItem, nextActive: boolean) => {
    setToggleRequest({
      slug: role.slug,
      name: formatRoleDisplayName(role.slug, role.display_name),
      nextActive,
    });
  };
  const applyRoleToggle = async (request: RoleToggleRequest) => {
    setBusySlug(request.slug);
    try {
      const endpoint = request.nextActive ? '/api/v4/roster/enable' : '/api/v4/roster/disable';
      await postJson(endpoint, { slug: request.slug });
      await ctx.onRefresh();
    } finally {
      setBusySlug(null);
      setToggleRequest(null);
    }
  };

  const [loiCap, setLoiCap] = useState('');
  const duLenCap = new Set(choLenCap(ctx.v4State?.trust_roster).map((t) => t.agent_slug));
  const handlePromoteTrust = async (slug: string, currentLevel: number) => {
    setBusySlug(slug);
    try {
      const loi = await chuyenLenCap(slug, Math.min(5, currentLevel + 1));
      setLoiCap(loi);
      if (!loi) await ctx.onRefresh();
    } finally {
      setBusySlug(null);
    }
  };

  const handleTriggerIncident = async (slug: string) => {
    setBusySlug(slug);
    try {
      await postJson('/api/v4/trust/incident', {
        agent_slug: slug,
        incident_summary: 'Chủ hạ cấp từ trang Nhân sự',
      });
      await ctx.onRefresh();
    } finally {
      setBusySlug(null);
    }
  };

  const columns: ColumnDef<StaffTableRow>[] = [
    {
      accessorKey: 'displayName',
      header: 'Nhân sự AI & Kỹ năng',
      cell: ({ row }) => (
        <div className="flex items-start gap-2 py-0.5">
          <Bot className="mt-0.5 size-4 shrink-0 text-primary" />
          <div className="space-y-1">
            <div className="font-medium text-foreground">{row.original.displayName}</div>
            <div className="text-[11px] text-muted-foreground">
              Chấm chéo: {row.original.peerReviewerLabel}
            </div>
            {row.original.skillChips.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {row.original.skillChips.map((chip) => (
                  <span
                    key={chip.slug}
                    className="rounded-md border bg-muted/45 px-1.5 py-0.5 text-[11px] text-foreground"
                  >
                    {chip.label} · Lv.{chip.level}
                  </span>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      ),
    },
    {
      accessorKey: 'departmentName',
      header: 'Phòng ban',
      filterFn: (row, id, val: string[]) => val.includes(String(row.getValue(id))),
      cell: ({ row }) => <Badge variant="outline">{row.original.departmentName}</Badge>,
    },
    {
      accessorKey: 'tier',
      header: 'Phân nhóm',
      filterFn: (row, id, val: string[]) => val.includes(String(row.getValue(id))),
      cell: ({ row }) => (
        <Badge variant={row.original.tier === 'core' ? 'default' : 'secondary'}>
          {row.original.tier === 'core' ? 'Lõi 6 vai' : 'Module mở rộng'}
        </Badge>
      ),
    },
    {
      accessorKey: 'model',
      header: 'Model AI',
      filterFn: (row, id, val: string[]) => val.includes(String(row.getValue(id))),
      cell: ({ row }) => (
        <span className="rounded bg-muted px-2 py-0.5 font-mono text-xs uppercase">
          {row.original.model}
        </span>
      ),
    },
    {
      accessorKey: 'trustLevel',
      header: 'Thang Tin Cậy (Lv.1–5)',
      cell: ({ row }) => (
        <div className="flex items-center gap-1.5">
          <Badge variant="outline" className="gap-1">
            <ShieldCheck className="size-3 text-primary" />
            Lv.{row.original.trustLevel}
          </Badge>
          <span className="text-xs text-muted-foreground">
            Chuỗi đạt: {row.original.passStreak}/10
          </span>
        </div>
      ),
    },
    {
      id: 'actions',
      header: 'Điều hành & Bàn 2D/3D',
      cell: ({ row }) => {
        const r = row.original;
        const disabled = busySlug === r.slug;
        return (
          <div className="flex flex-wrap items-center gap-1.5">
            {duLenCap.has(r.slug) ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-7 gap-1 px-2 text-xs"
                disabled={disabled}
                onClick={() => void handlePromoteTrust(r.slug, r.trustLevel)}
              >
                <ArrowUpCircle className="size-3" />
                Lên Lv.{r.trustLevel + 1}
              </Button>
            ) : null}
            {r.trustLevel >= 4 ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-7 gap-1 px-2 text-xs text-destructive"
              disabled={disabled}
              onClick={() => void handleTriggerIncident(r.slug)}
              title="Hạ về Lv.3: anh/chị duyệt lại mọi việc của nhân sự này"
            >
              <Flame className="size-3" />
              Hạ về Lv.3
            </Button>
            ) : null}
            {r.active ? (
              <Button
                type="button"
                variant="secondary"
                size="sm"
                className="h-7 gap-1 px-2 text-xs"
                onClick={() => ctx.onJumpToAgentDesk(r.slug, r.seatUid)}
              >
                <Compass className="size-3" />
                Bàn 2D/3D
              </Button>
            ) : null}
          </div>
        );
      },
    },
  ];

  const moduleRoles = ctx.fullRoster.filter((r) => r.tier === 'module');
  const filteredSkills = useMemo(
    () => filterSkillsCatalog(ctx.skillsCatalog, skillFilter, skillHealthMode),
    [ctx.skillsCatalog, skillFilter, skillHealthMode],
  );

  const skillsPage = useClientPagination(filteredSkills, 12);

  return (
    <div className="space-y-3" data-testid="v2-workforce-page">
      <RoleToggleConfirm
        request={toggleRequest}
        busy={toggleRequest !== null && busySlug === toggleRequest.slug}
        onConfirm={(request) => void applyRoleToggle(request)}
        onCancel={() => setToggleRequest(null)}
      />
      <Tabs defaultValue={defaultTab} className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TabsList>
            <TabsTrigger value="org_chart" className="gap-1.5 text-xs">
              <Network className="size-3.5" />
              Luồng giao việc
            </TabsTrigger>
            <TabsTrigger value="desktop_sessions" className="gap-1.5 text-xs">
              <MessagesSquare className="size-3.5" />
              Đoạn chat
            </TabsTrigger>
            <TabsTrigger value="roster_table" className="gap-1.5 text-xs">
              <Users className="size-3.5" />
              <span>
                Danh bạ<span className="max-sm:hidden"> và mức tin cậy</span> ({tableRows.length})
              </span>
            </TabsTrigger>
            <TabsTrigger value="modules_skills" className="gap-1.5 text-xs">
              <Puzzle className="size-3.5" />
              <span>
                <span className="max-sm:hidden">Vai mở rộng và kỹ năng</span>
                <span className="sm:hidden">Kỹ năng</span> ({ctx.skillsCatalog.length})
              </span>
            </TabsTrigger>
          </TabsList>

        </div>

        <TabsContent value="org_chart">
          <LiveOrgChart
            roster={ctx.fullRoster}
            trustRoster={ctx.v4State?.trust_roster ?? []}
            tasks={ctx.v4State?.tasks ?? []}
            busySlug={busySlug}
            dispatchedSlugs={ctx.dispatchedSlugs}
            dispatchPulseSeq={ctx.dispatchPulseSeq}
            onJumpToDesk={ctx.onJumpToAgentDesk}
            onOpenChat={ctx.onOpenAgentChat}
            onMoLenCap={ctx.onMoLenCap}
            onToggleRole={(slug, nextActive) => {
              const found = ctx.fullRoster.find((r) => r.slug === slug);
              if (found) handleToggleModuleRole(found, nextActive);
            }}
          />
        </TabsContent>

        <TabsContent value="desktop_sessions">
          <SessionTreePanel />
        </TabsContent>

        <TabsContent value="roster_table">
          {loiCap ? (
            <p role="alert" className="mb-2 text-sm text-destructive">
              {loiCap}
            </p>
          ) : null}
          <EnterpriseDataTable
            data={tableRows}
            columns={columns}
            searchPlaceholder="Tìm theo tên hoặc mã vai AI..."
            renderCompactRow={(r) => {
              const disabled = busySlug === r.slug;
              return (
                <div className="space-y-2.5" data-testid={`staff-compact-row-${r.slug}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 flex-1 items-start gap-2">
                      <Bot className="mt-0.5 size-4 shrink-0 text-primary" />
                      <div className="min-w-0 flex-1">
                        <div className="text-sm font-semibold leading-snug text-foreground break-words">
                          {r.displayName}
                        </div>
                        <div className="mt-0.5 text-xs text-muted-foreground">
                          {r.departmentName} · Chấm chéo: {r.peerReviewerLabel}
                        </div>
                        {r.skillChips.length > 0 ? (
                          <div className="mt-1.5 flex flex-wrap gap-1">
                            {r.skillChips.map((chip) => (
                              <span
                                key={chip.slug}
                                className="rounded-md border bg-muted/45 px-1.5 py-0.5 text-[11px] text-foreground"
                              >
                                {chip.label} · Lv.{chip.level}
                              </span>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    </div>
                    <Badge variant={r.tier === 'core' ? 'default' : 'secondary'} className="shrink-0 text-[10px]">
                      {r.tier === 'core' ? 'Lõi' : 'Module'}
                    </Badge>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] uppercase">
                        {r.model}
                      </span>
                      <Badge variant="outline" className="gap-1 text-[11px]">
                        <ShieldCheck className="size-3 text-primary" />
                        Lv.{r.trustLevel} ({r.passStreak}/10)
                      </Badge>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      {duLenCap.has(r.slug) ? (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="h-8 gap-1 px-2 text-xs"
                          disabled={disabled}
                          onClick={() => void handlePromoteTrust(r.slug, r.trustLevel)}
                        >
                          <ArrowUpCircle className="size-3" />
                          Lên Lv.{r.trustLevel + 1}
                        </Button>
                      ) : null}
                      {r.trustLevel >= 4 ? (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="h-8 px-2 text-xs text-destructive"
                        disabled={disabled}
                        onClick={() => void handleTriggerIncident(r.slug)}
                      >
                        <Flame className="size-3" />
                        Hạ về Lv.3
                      </Button>
                      ) : null}
                      {r.active ? (
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          className="h-8 gap-1 px-2.5 text-xs"
                          onClick={() => ctx.onJumpToAgentDesk(r.slug, r.seatUid)}
                        >
                          <Compass className="size-3" />
                          Bàn 2D/3D
                        </Button>
                      ) : null}
                    </div>
                  </div>
                </div>
              );
            }}
            facets={[
              {
                columnId: 'departmentName',
                title: 'Phòng ban',
                options: CANONICAL_SIX_DEPARTMENTS.map((d) => ({ label: d, value: d })),
              },
              {
                columnId: 'tier',
                title: 'Phân nhóm',
                options: [
                  { label: 'Lõi 6 vai', value: 'core' },
                  { label: 'Module mở rộng', value: 'module' },
                ],
              },
              {
                columnId: 'model',
                title: 'Model',
                options: [
                  { label: 'Opus', value: 'opus' },
                  { label: 'Sonnet', value: 'sonnet' },
                  { label: 'Haiku', value: 'haiku' },
                ],
              },
            ]}
          />
        </TabsContent>

        <TabsContent value="modules_skills" className="space-y-5">
          <Card className="py-4">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-semibold">
                Bật / Tắt Chuyên Viên Mở Rộng (#7..#16+ · Đồng bộ ghế ngồi 2D/3D tức thì)
              </CardTitle>
              <CardDescription className="text-xs">
                6 vai lõi luôn bật cố định; bật thêm các vai chuyên biệt khi doanh nghiệp mở kênh
                mới.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {moduleRoles.map((mod) => {
                const isOn = mod.active !== false;
                return (
                  <div
                    key={mod.slug}
                    className="flex items-start justify-between gap-3 rounded-xl border bg-muted/20 p-3.5"
                  >
                    <div className="space-y-1">
                      <div className="text-sm font-semibold">
                        {formatRoleDisplayName(mod.slug, mod.display_name)}
                      </div>
                      <div className="text-xs text-muted-foreground">{mod.department_name}</div>
                      <Badge variant="outline" className="font-mono text-[10px] uppercase">
                        {mod.model || 'sonnet'}
                      </Badge>
                    </div>
                    <Switch
                      checked={isOn}
                      disabled={busySlug === mod.slug}
                      onCheckedChange={(checked) => handleToggleModuleRole(mod, checked)}
                      aria-label={`Bật tắt ${mod.display_name}`}
                    />
                  </div>
                );
              })}
            </CardContent>
          </Card>

          <LemoOpuscarCard />

          <Card className="py-4">
            <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 pb-3">
              <div>
                <CardTitle className="text-sm font-semibold">
                  Thư viện Kỹ năng Nghiệp vụ của Đội AI
                </CardTitle>
                <CardDescription className="text-xs">
                  Các kỹ năng đã tùy biến riêng cho doanh nghiệp được tự động đưa vào gói Sao lưu
                  an toàn.
                </CardDescription>
              </div>
              <div className="relative w-64">
                <Search className="pointer-events-none absolute top-2.5 left-2.5 size-3.5 text-muted-foreground" />
                <Input
                  value={skillFilter}
                  onChange={(e) => setSkillFilter(e.target.value)}
                  placeholder="Tìm tên kỹ năng hoặc mô tả..."
                  className="h-8 pl-8 text-xs"
                />
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap items-center gap-1.5">
                {(
                  [
                    { id: 'all', label: `Tất cả (${ctx.skillsCatalog.length})` },
                    {
                      id: 'overlay',
                      label: `Đã tối ưu riêng (${filterSkillsCatalog(ctx.skillsCatalog, '', 'overlay').length})`,
                    },
                    {
                      id: 'needs_attention',
                      label: `Cần rà soát (${filterSkillsCatalog(ctx.skillsCatalog, '', 'needs_attention').length})`,
                    },
                  ] as const
                ).map((chip) => (
                  <button
                    key={chip.id}
                    type="button"
                    onClick={() => setSkillHealthMode(chip.id)}
                    className={cn(
                      'rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                      skillHealthMode === chip.id
                        ? 'border-primary bg-primary text-primary-foreground'
                        : 'bg-muted/30 text-foreground hover:border-primary/40',
                    )}
                  >
                    {chip.label}
                  </button>
                ))}
              </div>

              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {skillsPage.pageItems.map((skill) => (
                  <div
                    key={skill.slug}
                    className="flex flex-col justify-between gap-2 rounded-lg border bg-card p-3 text-xs"
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-semibold wrap-break-word text-foreground">
                          {formatSkillDisplayName(skill.slug, skill.name)}
                        </span>
                        {skill.has_overlay ? (
                          <Badge variant="default" className="shrink-0 text-[10px]">
                            Chuẩn riêng công ty (v{skill.overlay_version || 1})
                          </Badge>
                        ) : skill.customized ? (
                          <Badge variant="default" className="shrink-0 text-[10px]">
                            Đã tùy biến
                          </Badge>
                        ) : (
                          <Badge variant="secondary" className="shrink-0 text-[10px]">
                            Bản chuẩn gốc
                          </Badge>
                        )}
                      </div>
                      <p className="mt-1.5 line-clamp-2 text-muted-foreground">
                        {skill.description}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-1.5 border-t pt-2">
                      <div className="flex flex-wrap items-center gap-1">
                        {(skill.reviews_count ?? 0) > 0 && typeof skill.pass_rate_pct === 'number' ? (
                          <Badge
                            variant={skill.pass_rate_pct >= 80 ? 'outline' : 'destructive'}
                            className="text-[10px]"
                          >
                            Đạt {skill.pass_rate_pct}% · {skill.reviews_count} phiếu
                          </Badge>
                        ) : null}
                        {(skill.golden_count ?? 0) > 0 ? (
                          <Badge variant="secondary" className="text-[10px]">
                            Ví dụ Vàng {skill.golden_count}/2
                          </Badge>
                        ) : null}
                        {skill.is_stale_30d ? (
                          <Badge variant="outline" className="border-amber-500/40 text-[10px] text-amber-700 dark:text-amber-300">
                            30 ngày chưa dùng
                          </Badge>
                        ) : null}
                      </div>

                      {ctx.onOpenSkillDoc ? (
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          className="h-7 gap-1 px-2 text-[11px]"
                          onClick={() => ctx.onOpenSkillDoc?.(skill.slug)}
                        >
                          <BookOpen className="size-3" aria-hidden="true" />
                          <span>Xem &amp; Tinh chỉnh</span>
                        </Button>
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>

              <PaginationBar
                page={skillsPage.page}
                totalPages={skillsPage.totalPages}
                totalItems={skillsPage.totalItems}
                rangeStart={skillsPage.rangeStart}
                rangeEnd={skillsPage.rangeEnd}
                pageSize={skillsPage.pageSize}
                pageSizeOptions={[12, 24, 48]}
                unitLabel="kỹ năng"
                testId="skills-catalog-pagination"
                onPageChange={skillsPage.setPage}
                onPageSizeChange={skillsPage.setPageSize}
              />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
