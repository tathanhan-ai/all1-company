// typescript ~5.9 / pixel-office/webview-ui/test/portalV2DualOrgAndContainers.test.tsx / vitest
import { computePinchZoom, OrgChartCanvas } from '@v2/components/org-chart/OrgChartCanvas.js';
import {
  buildOrgConnectorGraph,
  buildOrgTaskFlowOverlays,
  buildOrgTreeFromRoster,
  layoutOrganization,
} from '@v2/components/org-chart/orgChartLayout.js';
import {
  OrgOutlineTree,
  resolveDefaultOrgDisplayMode,
} from '@v2/components/org-chart/OrgOutlineTree.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import { OverviewPage } from '@v2/features/overview/OverviewPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const SAMPLE_ROSTER = [
  {
    slug: 'ceo',
    display_name: '01. CEO / Trợ Lý Điều Hành',
    department_name: 'Ban Điều Hành',
    is_department_head: true,
    tier: 'core',
    model: 'opus',
    active: true,
    visual_profile: { seat_uid: 'seat-staff-01' },
  },
  {
    slug: 'leader',
    display_name: '02. Trưởng Phòng Chiến Lược',
    department_name: 'Chiến lược & Nội dung',
    is_department_head: true,
    tier: 'core',
    model: 'opus',
    active: true,
    visual_profile: { seat_uid: 'seat-staff-02' },
  },
  {
    slug: 'facebook-ads',
    display_name: '09. Quảng Cáo Facebook',
    department_name: 'Quảng cáo & Số liệu',
    is_department_head: false,
    tier: 'module',
    model: 'sonnet',
    active: false,
    visual_profile: { seat_uid: 'seat-module-12' },
  },
];

const SAMPLE_TRUST = [
  {
    agent_slug: 'ceo',
    display_name: '01. CEO / Trợ Lý Điều Hành',
    block_name: 'Ban Điều Hành',
    trust_level: 5,
    trust_label: 'Lv.5 · Tự trị',
    consecutive_pass_streak: 12,
    clean_days_streak: 10,
    total_done_tasks: 20,
    total_demotions: 0,
    peer_reviewer: 'ceo',
  },
];

function createStubContext(): PortalV2Context {
  return {
    v4State: {
      roster_preset: 'modular_v5',
      roster: SAMPLE_ROSTER.filter((r) => r.active),
      trust_roster: SAMPLE_TRUST,
      tasks: [
        {
          task_code: 'TSK-301',
          goal_title: 'Chiến dịch Mùa Hè',
          title: 'Thiết kế trang đích ưu đãi combo',
          assignee_slug: 'leader',
          reviewer_slug: 'ceo',
          status: 'in_progress',
        },
      ],
      decisions: [],
      pending_decisions_count: 0,
      wiki_status: [
        {
          page_name: 'ho-so-doanh-nghiep.md',
          owner_role: 'ceo',
          exists: true,
          approval_status: 'VERIFIED',
          missing_data_count: 0,
        },
      ],
    },
    overview: { ok: true, stats: { active_memories: 5 }, handoffs: [] },
    fullRoster: SAMPLE_ROSTER,
    skillsCatalog: [],
    workspaces: [],
    activeCompanySlug: 'vanphong-ai',
    pendingQuestions: [],
    backupStatus: null,
    retrospective: null,
    onRefresh: async () => {},
    onNotifyCeoCommand: vi.fn(),
    onNavigateSection: vi.fn(),
    onJumpToAgentDesk: vi.fn(),
    onAnswerQuestion: async () => {},
  };
}

describe('Stage 4 — Dual-Mode OrgChart (Outline <-> 2D Canvas + MiniMap + Pinch) & @container Pages', () => {
  it('switches OrgChart default mode at 720px container width and clamps 2-finger pinch zoom', () => {
    expect(resolveDefaultOrgDisplayMode(360, null)).toBe('outline');
    expect(resolveDefaultOrgDisplayMode(680, null)).toBe('outline');
    expect(resolveDefaultOrgDisplayMode(720, null)).toBe('canvas');
    expect(resolveDefaultOrgDisplayMode(1280, null)).toBe('canvas');
    expect(resolveDefaultOrgDisplayMode(390, 'canvas')).toBe('canvas');
    expect(resolveDefaultOrgDisplayMode(1280, 'outline')).toBe('outline');

    expect(computePinchZoom(0.8, 100, 150)).toBe(1.2);
    expect(computePinchZoom(1.2, 100, 200)).toBe(1.4);
    expect(computePinchZoom(0.5, 200, 50)).toBe(0.35);
  });

  it('renders 1-thumb collapsible OrgOutlineTree with zero text truncation and renders MiniMap on 2D OrgChartCanvas', () => {
    const outlineHtml = renderToStaticMarkup(
      <OrgOutlineTree
        roster={SAMPLE_ROSTER}
        trustRoster={SAMPLE_TRUST}
        tasks={[]}
        defaultShowStandby
        onJumpToDesk={vi.fn()}
        onToggleRole={vi.fn()}
      />,
    );
    expect(outlineHtml).toContain('data-testid="v2-org-outline-tree"');
    expect(outlineHtml).toContain('01. CEO / Trợ Lý Điều Hành');
    expect(outlineHtml).toContain('02. Trưởng Phòng Chiến Lược');
    expect(outlineHtml).toContain('09. Quảng Cáo Facebook');
    expect(outlineHtml).not.toContain('truncate');

    const canvasHtml = renderToStaticMarkup(
      <OrgChartCanvas
        roster={SAMPLE_ROSTER}
        trustRoster={SAMPLE_TRUST}
        tasks={[]}
        onJumpToDesk={vi.fn()}
      />,
    );
    expect(canvasHtml).toContain('data-testid="org-chart-minimap"');
  });

  it('renders @container grids on OverviewPage and compact Wiki file-picker trigger', () => {
    const ctx = createStubContext();
    const overviewHtml = renderToStaticMarkup(<OverviewPage ctx={ctx} />);
    expect(overviewHtml).toContain('@3xl/main:grid-cols-4');

    const wikiHtml = renderToStaticMarkup(<KnowledgeBackupPage ctx={ctx} />);
    expect(wikiHtml).toContain('data-testid="wiki-mobile-picker-btn"');
    expect(wikiHtml).toContain('@3xl/main:grid-cols-12');
  });

  it('builds Option A 3-tier OrgChart (CEO -> Dept Head -> Specialist) with zero duplicate boxes, headless fallback, and WIP guard', () => {
    const roster = [
      {
        slug: 'ceo',
        display_name: '01. CEO / Trợ Lý Điều Hành',
        department_name: 'Ban Điều Hành',
        is_department_head: true,
        tier: 'core',
        model: 'opus',
        active: true,
      },
      {
        slug: 'leader',
        display_name: '02. Trưởng Phòng Chiến Lược',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: true,
        tier: 'core',
        model: 'opus',
        active: true,
      },
      {
        slug: 'nghien-cuu',
        display_name: '03. Nghiên Cứu Thị Trường',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: false,
        tier: 'core',
        model: 'opus',
        active: true,
      },
      {
        slug: 'content',
        display_name: '04. Content & Kịch Bản',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: false,
        tier: 'core',
        model: 'sonnet',
        active: true,
      },
      {
        slug: 'media',
        display_name: '05. Thiết Kế & Media',
        department_name: 'Hình ảnh & Video',
        is_department_head: true,
        tier: 'core',
        model: 'sonnet',
        active: true,
      },
      {
        slug: 'san-pham-dao-tao',
        display_name: '11. Sản Phẩm & Đào Tạo',
        department_name: 'Kinh doanh',
        is_department_head: true,
        tier: 'module',
        model: 'opus',
        active: false,
      },
      {
        slug: 'sale-cskh',
        display_name: '12. Chốt Sale & CSKH',
        department_name: 'Kinh doanh',
        is_department_head: false,
        tier: 'module',
        model: 'sonnet',
        active: true,
      },
      {
        slug: 'ads',
        display_name: 'ads',
        department_name: 'Kinh doanh',
        is_department_head: false,
        tier: 'module',
        model: 'sonnet',
        active: true,
      },
    ];

    const tasks = [
      {
        task_code: 'T100-P1',
        goal_title: 'Mục tiêu Tết',
        title: '[Điều phối Chiến lược & Nội dung] Phân việc',
        assignee_slug: 'leader',
        reviewer_slug: 'ceo',
        status: 'in_progress',
        ticket_type: 'phong',
      },
      {
        task_code: 'T100-1',
        goal_title: 'Mục tiêu Tết',
        title: 'Quét nỗi đau khách hàng',
        assignee_slug: 'nghien-cuu',
        reviewer_slug: 'leader',
        status: 'in_progress',
        ticket_type: 'con',
        parent_task_code: 'T100-P1',
      },
      {
        task_code: 'T201',
        goal_title: 'Bài 1',
        title: 'Bài 1',
        assignee_slug: 'content',
        reviewer_slug: 'leader',
        status: 'in_progress',
      },
      {
        task_code: 'T202',
        goal_title: 'Bài 2',
        title: 'Bài 2',
        assignee_slug: 'content',
        reviewer_slug: 'leader',
        status: 'in_progress',
      },
      {
        task_code: 'T203',
        goal_title: 'Bài 3',
        title: 'Bài 3',
        assignee_slug: 'content',
        reviewer_slug: 'leader',
        status: 'in_progress',
      },
    ];

    const roots = buildOrgTreeFromRoster(roster, [], tasks, false);
    expect(roots).toHaveLength(1);
    const tier2 = roots[0]!.reports;
    expect(tier2).toHaveLength(3);

    // 1. Chiến lược & Nội dung: `leader` promoted directly to Tier 2, NOT duplicated in reports!
    const strategyNode = tier2.find((n) => n.meta.departmentName === 'Chiến lược & Nội dung')!;
    expect(strategyNode.id).toBe('role:leader');
    expect(strategyNode.meta.tierType).toBe('department_head');
    expect(strategyNode.meta.activeTaskCount).toBe(0); // Umbrella phong T100-P1 counted as coordination, not personal WIP!
    expect(strategyNode.meta.coordTaskCount).toBe(1);
    expect(strategyNode.reports.map((r) => r.meta.slug)).toEqual(['nghien-cuu', 'content']);
    expect(strategyNode.reports.find((r) => r.meta.slug === 'content')?.meta.wipOverloaded).toBe(
      true,
    );

    // 2. Hình ảnh & Video: 1-person head `media` sits at Tier 2 with ZERO duplicate child box!
    const mediaNode = tier2.find((n) => n.meta.departmentName === 'Hình ảnh & Video')!;
    expect(mediaNode.id).toBe('role:media');
    expect(mediaNode.reports).toHaveLength(0);

    // 3. Kinh doanh (head standby): renders Acting-Supervisor Hub with standbyHeadSlug + humanized `ads`!
    const salesNode = tier2.find((n) => n.meta.departmentName === 'Kinh doanh')!;
    expect(salesNode.meta.tierType).toBe('acting_department');
    expect(salesNode.meta.standbyHeadSlug).toBe('san-pham-dao-tao');
    expect(salesNode.reports.map((r) => r.name)).toEqual([
      '12. Chốt Sale & CSKH',
      'Chuyên viên Quảng cáo (Ads)',
    ]);

    // 4. Deduplicated Bus-Bar Connector Graph: CEO emits 1 trunk + 1 bracket + 1 center drop (zero duplicate overlapping trunks!)
    const layout = layoutOrganization(roots, { width: 1440, height: 900 });
    const conn = buildOrgConnectorGraph(layout.roots);
    const ceoTrunks = conn.segments.filter((s) => s.id === 'trunk:role:ceo');
    const ceoBrackets = conn.segments.filter((s) => s.id === 'bracket:role:ceo:r0');
    expect(ceoTrunks).toHaveLength(1);
    expect(ceoBrackets).toHaveLength(1);
    expect(conn.ports.some((p) => p.id === 'out:role:ceo' && p.kind === 'output')).toBe(true);
    expect(conn.ports.some((p) => p.id === 'junc:role:ceo:r0' && p.kind === 'junction')).toBe(true);

    // 5. Event-Driven Task Flow Overlays: deduplicates CEO->leader trunk across `nghien-cuu` + `content`, leaves idle `Kinh doanh` untouched, and promotes `dispatch` burst cleanly
    const steadyFlow = buildOrgTaskFlowOverlays(layout.roots, conn, tasks, null);
    expect(steadyFlow.activeAgentCount).toBe(2); // `nghien-cuu` + `content` (umbrella `leader` T100-P1 skipped)
    expect(
      steadyFlow.edges.filter((e) => e.childId === 'role:leader' && e.hopIndex === 0),
    ).toHaveLength(1);
    expect(
      steadyFlow.edges.some(
        (e) => e.childId === 'role:nghien-cuu' && e.hopIndex === 1 && e.state === 'working',
      ),
    ).toBe(true);
    expect(steadyFlow.edges.some((e) => e.childId === 'dept:Kinh doanh')).toBe(false);

    const dispatchFlow = buildOrgTaskFlowOverlays(
      layout.roots,
      conn,
      [
        ...tasks,
        {
          task_code: 'T300',
          goal_title: 'Quảng cáo Tết',
          title: 'Xin duyệt ngân sách',
          assignee_slug: 'media',
          reviewer_slug: 'ceo',
          status: 'blocked',
        },
      ],
      new Set(['ads']),
    );
    expect(dispatchFlow.nodeStates['role:ads']).toBe('dispatch');
    expect(dispatchFlow.nodeStates['role:media']).toBe('blocked');
    expect(dispatchFlow.edges.find((e) => e.childId === 'dept:Kinh doanh')?.state).toBe('dispatch');

    const flowCanvasHtml = renderToStaticMarkup(
      <OrgChartCanvas
        roster={roster}
        trustRoster={[]}
        tasks={tasks}
        dispatchedSlugs={new Set(['nghien-cuu'])}
        dispatchPulseSeq={1}
        forceViewMode="canvas"
      />,
    );
    expect(flowCanvasHtml).toContain('data-testid="org-replay-task-flow-btn"');
    expect(flowCanvasHtml).toContain('data-flow-state="dispatch"');
    expect(flowCanvasHtml).toContain('data-flow-state="working"');
  });

  it('keeps 2D OrgChart calm with zero continuous working flows when tasks are empty or queued (not_started / todo)', () => {
    const queuedTasks = [
      {
        task_code: 'Q-101',
        goal_title: 'Chiến dịch thật trên VPS',
        title: 'Chờ đến lượt nghiên cứu',
        assignee_slug: 'leader',
        reviewer_slug: 'ceo',
        status: 'not_started',
      },
      {
        task_code: 'Q-102',
        goal_title: 'Chiến dịch thật trên VPS',
        title: 'Hàng đợi kịch bản',
        assignee_slug: 'leader',
        reviewer_slug: 'ceo',
        status: 'todo',
      },
    ];

    const roots = buildOrgTreeFromRoster(SAMPLE_ROSTER, SAMPLE_TRUST, queuedTasks, false);
    const layout = layoutOrganization(roots, { width: 1280, height: 760 });
    const conn = buildOrgConnectorGraph(layout.roots);
    const flow = buildOrgTaskFlowOverlays(layout.roots, conn, queuedTasks, null);

    expect(flow.edges).toHaveLength(0);
    expect(flow.activeAgentCount).toBe(0);
    expect(flow.blockedAgentCount).toBe(0);

    const canvasHtml = renderToStaticMarkup(
      <OrgChartCanvas
        roster={SAMPLE_ROSTER}
        trustRoster={SAMPLE_TRUST}
        tasks={queuedTasks}
        forceViewMode="canvas"
      />,
    );
    expect(canvasHtml).toContain('Chờ lượt (2)');
    expect(canvasHtml).not.toContain('data-flow-state="working"');
  });
});
