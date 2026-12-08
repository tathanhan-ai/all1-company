// typescript ~5.9 / pixel-office/webview-ui/test/portalV2WorkFlow.test.tsx / vitest
// Live work flow on the org chart: steps between Claude Desktop chats travel the tree, working chats glow.
import { FlowEdge } from '@v2/components/org-chart/FlowEdges.js';
import {
  OrgChartCanvas,
  readOrgMotionPref,
  resolveOrgMotionOff,
} from '@v2/components/org-chart/OrgChartCanvas.js';
import {
  type ActiveTaskFlowEdge,
  buildOrgConnectorGraph,
  buildOrgTreeFromRoster,
  DEFAULT_ORG_GEOMETRY,
  edgeArrowAnchor,
  flattenLayout,
  layoutOrganization,
  type OrgFlowState,
} from '@v2/components/org-chart/orgChartLayout.js';
import type { WorkFlowState } from '@v2/components/org-chart/useWorkFlow.js';
import {
  applyFlowFeed,
  EMPTY_FLOW_POLL,
  FLOW_REPLAY_COUNT,
  FLOW_STAGGER_MS,
  type FlowChartIndex,
  type FlowEvent,
  type FlowFeed,
  flowRoute,
  flowTone,
  flowVerbBeforeReceiver,
  formatFlowTime,
  launchesFor,
  mergeFlowEvents,
  OWNER_NODE_ID,
  OWNER_STUB_PX,
  resolveFlowLaunch,
} from '@v2/components/org-chart/workFlowApi.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { OfficeTaskItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const ROSTER = [
  { slug: 'ceo', display_name: '01. CEO / Trợ Lý Điều Hành', department_name: 'Ban Điều Hành', is_department_head: true, tier: 'core', model: 'opus', active: true },
  { slug: 'leader', display_name: '02. Trưởng Phòng Chiến Lược', department_name: 'Chiến lược & Nội dung', is_department_head: true, tier: 'core', model: 'opus', active: true },
  { slug: 'nghien-cuu', display_name: '03. Nghiên Cứu Thị Trường', department_name: 'Chiến lược & Nội dung', is_department_head: false, tier: 'core', model: 'opus', active: true },
  { slug: 'content', display_name: '04. Content & Kịch Bản', department_name: 'Chiến lược & Nội dung', is_department_head: false, tier: 'core', model: 'sonnet', active: true },
  { slug: 'media', display_name: '05. Thiết Kế & Media', department_name: 'Hình ảnh & Video', is_department_head: true, tier: 'core', model: 'sonnet', active: true },
];

function ev(id: number, tu: string, den: string, partial: Partial<FlowEvent> = {}): FlowEvent {
  return {
    id,
    loai: 'nhan_tin',
    tu: { vai: tu, ten: '' },
    den: { vai: den, ten: '' },
    ma_phieu: '',
    noi_dung: '',
    luc: '2026-12-07T01:20:00Z',
    ...partial,
  };
}

function chartIndex(): { index: FlowChartIndex; idOf: (slug: string) => string } {
  const roots = layoutOrganization(
    buildOrgTreeFromRoster(ROSTER, [], [], false),
    { width: 1400, height: 800 },
    DEFAULT_ORG_GEOMETRY,
  ).roots;
  const graph = buildOrgConnectorGraph(roots, DEFAULT_ORG_GEOMETRY.rowGap);
  const nodes = flattenLayout(roots);
  const parentOf = new Map<string, string>();
  for (const n of nodes) for (const c of n.children) parentOf.set(c.id, n.id);
  const idBySlug = new Map(nodes.map((n) => [n.meta.slug.toLowerCase(), n.id]));
  const index: FlowChartIndex = {
    idBySlug,
    parentOf,
    knownIds: new Set(nodes.map((n) => n.id)),
    boxes: new Map(nodes.map((n) => [n.id, { id: n.id, x: n.x, y: n.y, width: n.width, height: n.height, name: n.name }])),
    edgePathByChildId: graph.edgePathByChildId,
  };
  return { index, idOf: (slug) => idBySlug.get(slug)! };
}

describe('Live work flow on the org chart', () => {
  it('routes a step up to the closest common boss, then down to the receiver', () => {
    const parentOf = new Map([
      ['leader', 'ceo'],
      ['media', 'ceo'],
      ['nc', 'leader'],
      ['content', 'leader'],
    ]);
    const known = new Set(['ceo', 'leader', 'media', 'nc', 'content']);
    expect(flowRoute('ceo', 'nc', parentOf, known)).toEqual([
      { childId: 'leader', dir: 'down' },
      { childId: 'nc', dir: 'down' },
    ]);
    expect(flowRoute('nc', 'leader', parentOf, known)).toEqual([{ childId: 'nc', dir: 'up' }]);
    expect(flowRoute('nc', 'content', parentOf, known)).toEqual([
      { childId: 'nc', dir: 'up' },
      { childId: 'content', dir: 'down' },
    ]);
    expect(flowRoute('nc', 'media', parentOf, known)?.map((h) => `${h.dir}:${h.childId}`)).toEqual([
      'up:nc',
      'up:leader',
      'down:media',
    ]);
    // The owner sits above the CEO.
    expect(flowRoute(OWNER_NODE_ID, 'ceo', parentOf, known)).toEqual([{ childId: 'ceo', dir: 'down' }]);
    expect(flowRoute('ceo', OWNER_NODE_ID, parentOf, known)).toEqual([{ childId: 'ceo', dir: 'up' }]);
    expect(flowRoute('nc', 'unknown', parentOf, known)).toBeNull();
    expect(flowRoute(null, 'nc', parentOf, known)).toBeNull();
    expect(flowRoute('nc', 'nc', parentOf, known)).toEqual([]);

    expect(flowTone(flowRoute('ceo', 'nc', parentOf, known))).toBe('down');
    expect(flowTone(flowRoute('nc', 'leader', parentOf, known))).toBe('up');
    expect(flowTone(flowRoute('nc', 'content', parentOf, known))).toBe('across');
  });

  it('reads each step in plain Vietnamese', () => {
    expect(flowVerbBeforeReceiver(ev(1, 'ceo', 'leader'), 'down')).toBe('giao việc cho');
    expect(flowVerbBeforeReceiver(ev(1, 'nc', 'leader'), 'up')).toBe('báo cáo');
    expect(flowVerbBeforeReceiver(ev(1, 'nc', 'content'), 'across')).toBe('nhắn');
    expect(flowVerbBeforeReceiver(ev(1, 'leader', 'nc', { loai: 'giao_tac_vu' }), 'down')).toBe('giao tác vụ cho');
    expect(flowVerbBeforeReceiver(ev(1, 'chu', 'ceo', { loai: 'chu_giao' }), 'down')).toBe('giao việc cho');
    expect(formatFlowTime('2026-12-07T01:20:00Z', new Date('2026-12-07T01:30:00Z'))).toMatch(/^\d{2}:\d{2}$/);
    expect(formatFlowTime('2026-12-05T01:20:00Z', new Date('2026-12-07T01:30:00Z'))).toMatch(/^\d{2}\/12 \d{2}:\d{2}$/);
  });

  it('keeps the newest steps once each, and animates only what arrives after the first answer', () => {
    expect(mergeFlowEvents([ev(2, 'a', 'b'), ev(1, 'a', 'b')], [ev(3, 'a', 'b'), ev(2, 'a', 'b')], 2).map((e) => e.id)).toEqual([2, 3]);

    const feed = (su_kien: FlowEvent[], con_tro: number, moi_nhat = con_tro): FlowFeed => ({ su_kien, con_tro, moi_nhat, trang_thai: {} });
    const first = applyFlowFeed(EMPTY_FLOW_POLL, feed([ev(4, 'ceo', 'leader'), ev(5, 'leader', 'nc')], 5));
    expect(first.fresh).toEqual([]); // history is listed, not replayed at the owner
    expect(first.next).toMatchObject({ cursor: 5, primed: true });
    const quiet = applyFlowFeed(first.next, feed([], 5));
    expect(quiet.fresh).toEqual([]);
    expect(quiet.next.events).toBe(first.next.events);
    const live = applyFlowFeed(quiet.next, feed([ev(6, 'nc', 'leader')], 6));
    expect(live.fresh.map((e) => e.id)).toEqual([6]);
    expect(live.next.events.map((e) => e.id)).toEqual([4, 5, 6]);
    // Workspace switched: the other database is older than our cursor.
    const switched = applyFlowFeed(live.next, feed([], 2, 2));
    expect(switched.reset).toBe(true);
    expect(switched.next).toEqual(EMPTY_FLOW_POLL);
  });

  it('staggers a burst and moves only the newest few', () => {
    const batch = Array.from({ length: 9 }, (_, i) => ev(i + 1, 'ceo', 'leader'));
    const launches = launchesFor(batch, 3, 1000);
    expect(launches).toHaveLength(FLOW_REPLAY_COUNT);
    expect(launches[0]).toMatchObject({ key: '3-4', startAt: 1000 });
    expect(launches[1].startAt).toBe(1000 + FLOW_STAGGER_MS);
  });

  it('places packets on the drawn edges, with a stub above the CEO for the owner', () => {
    const { index, idOf } = chartIndex();
    const down = resolveFlowLaunch({ key: 'k1', startAt: 0, event: ev(1, 'ceo', 'nghien-cuu', { ma_phieu: '261207-02' }) }, index);
    expect(down?.hops.map((h) => h.reverse)).toEqual([false, false]);
    expect(down?.hops[1].d).toBe(index.edgePathByChildId[idOf('nghien-cuu')]);
    expect(down?.targetId).toBe(idOf('nghien-cuu'));
    expect(down?.label).toBe('CEO / Trợ Lý Điều Hành giao việc · 261207-02');

    const report = resolveFlowLaunch({ key: 'k2', startAt: 0, event: ev(2, 'nghien-cuu', 'leader', { tu: { vai: 'nghien-cuu', ten: 'Nghiên cứu' } }) }, index);
    expect(report?.tone).toBe('up');
    expect(report?.hops).toEqual([{ d: index.edgePathByChildId[idOf('nghien-cuu')], reverse: true }]);
    expect(report?.label).toBe('Nghiên cứu báo cáo');

    const owner = resolveFlowLaunch({ key: 'k3', startAt: 0, event: ev(3, 'chu', 'ceo', { loai: 'chu_giao' }) }, index);
    const ceo = index.boxes.get(idOf('ceo'))!;
    const cx = Math.round(ceo.x + ceo.width / 2);
    expect(owner?.hops).toEqual([{ d: `M ${cx} ${Math.max(2, ceo.y - OWNER_STUB_PX)} L ${cx} ${ceo.y}`, reverse: false }]);
    expect(owner?.label).toBe('Chủ giao việc');

    const reply = resolveFlowLaunch({ key: 'k4', startAt: 0, event: ev(4, 'ceo', 'chu', { loai: 'bao_chu' }) }, index);
    expect(reply?.toOwner).toBe(true);
    expect(reply?.targetId).toBe(idOf('ceo'));
    expect(reply?.label).toBe('CEO / Trợ Lý Điều Hành trả lời chủ');

    // A chat the register does not know, or a role not on the chart, has no packet.
    expect(resolveFlowLaunch({ key: 'k5', startAt: 0, event: ev(5, '', 'leader') }, index)).toBeNull();
    expect(resolveFlowLaunch({ key: 'k6', startAt: 0, event: ev(6, 'ceo', 'ads') }, index)).toBeNull();
  });

  it('shows working chats, the feed and the packets on the canvas', () => {
    const events = [
      ev(10, 'chu', 'ceo', { loai: 'chu_giao', noi_dung: 'Viết bài ra mắt' }),
      ev(11, 'ceo', 'leader', { den: { vai: 'leader', ten: 'Phòng Chiến lược và Nội dung' }, ma_phieu: '261207-02' }),
    ];
    const liveFlow: WorkFlowState = {
      events,
      states: {
        leader: { trang_thai: 'dang_lam', lan_cuoi: null, ten: 'Phòng Chiến lược và Nội dung', local_id: 'local_ld' },
        ceo: { trang_thai: 'cho_lenh', lan_cuoi: null, ten: 'CEO', local_id: 'local_ceo' },
        'nghien-cuu': { trang_thai: 'ranh', lan_cuoi: null, ten: 'Nghiên cứu', local_id: 'local_nc' },
      },
      launches: [{ key: '1-11', event: events[1], startAt: Date.now() }],
      replay: () => {},
    };
    const html = renderToStaticMarkup(
      <OrgChartCanvas roster={ROSTER} trustRoster={[]} tasks={[]} forceViewMode="canvas" liveFlow={liveFlow} />,
    );
    expect(html).toContain('data-testid="org-live-working-leader"');
    expect(html).toContain('Đang làm');
    expect(html).toContain('Đang trực');
    expect(html).toContain('data-live-state="dang_lam"');
    expect(html).toContain('Đoạn chat đang làm (1)');
    expect(html).toContain('data-testid="org-flow-feed"');
    expect(html).toContain('Phòng Chiến lược và Nội dung</span>');
    expect(html).toContain('giao việc cho');
    expect(html).toContain('data-testid="org-flow-packet-1-11"');
    expect(html).toContain('data-flow-tone="down"');
    // Live steps alone (no tasks on the board) are enough to offer the replay.
    expect(html).toContain('data-testid="org-replay-task-flow-btn"');

    const empty = renderToStaticMarkup(
      <OrgChartCanvas
        roster={ROSTER}
        trustRoster={[]}
        tasks={[]}
        forceViewMode="canvas"
        liveFlow={{ events: [], states: {}, launches: [], replay: () => {} }}
      />,
    );
    expect(empty).toContain('Chưa có bước nào');
    expect(empty).not.toContain('org-replay-task-flow-btn');
    expect(empty).toContain('Sẵn sàng');
  });

  it('lets the owner turn motion on where the system asks for less (Windows Server default)', () => {
    expect(resolveOrgMotionOff('auto', true)).toBe(false); // the VPS reports reduce-motion; the flow still runs
    expect(resolveOrgMotionOff('auto', false)).toBe(false);
    expect(resolveOrgMotionOff('on', true)).toBe(false);
    expect(resolveOrgMotionOff('off', false)).toBe(true);
    expect(readOrgMotionPref()).toBe('auto'); // no storage in this runner

    const html = renderToStaticMarkup(
      <OrgChartCanvas roster={ROSTER} trustRoster={[]} tasks={[]} forceViewMode="canvas" />,
    );
    expect(html).toContain('data-org-motion="on"');
    expect(html).toContain('data-testid="org-flow-motion-toggle"');
  });
});

describe('Edges read as a flow (2026-12-07: "nhìn hơi xấu và chưa trực quan")', () => {
  const edge = (state: OrgFlowState): ActiveTaskFlowEdge => ({
    childId: 'role:san-xuat',
    parentId: 'role:media',
    d: 'M 400 300 L 400 340 L 520 340 L 520 400',
    state,
    hopIndex: 1,
  });
  const svg = (state: OrgFlowState, motionOff = false) =>
    renderToStaticMarkup(
      <svg>
        <FlowEdge edge={edge(state)} motionOff={motionOff} />
      </svg>,
    );

  it('work goes down, handed-in work goes up, stuck work is marked', () => {
    const working = svg('working');
    expect(working).toContain('data-flow-state="working"');
    expect(working.match(/data-flow-dot/g)).toHaveLength(3);
    expect(working).not.toContain('keyPoints');
    expect(working).toContain('M 515 379 L 520 385 L 525 379'); // chevron pointing down above the card
    const review = svg('review');
    expect(review).toContain('keyPoints="1;0"'); // dots travel back up to the reviewer
    expect(review).toContain('M 515 385 L 520 379 L 525 385');
    const blocked = svg('blocked');
    expect(blocked).not.toContain('data-flow-dot');
    expect(blocked).toContain('data-flow-blocked-mark');
  });

  it('without motion the direction still shows', () => {
    const still = svg('dispatch', true);
    expect(still).not.toContain('data-flow-dot');
    expect(still).toContain('M 515 379 L 520 385 L 525 379');
    expect(edgeArrowAnchor('M 10 0 L 10 12')).toEqual({ x: 10, y: 4 }); // a short drop keeps the mark on it
  });

  it('the canvas carries a legend, and review tickets light the edge violet', () => {
    const html = renderToStaticMarkup(
      <OrgChartCanvas
        roster={ROSTER}
        trustRoster={[]}
        tasks={[
          {
            task_code: 'R1',
            goal_title: 'g',
            title: 'Bài nộp',
            assignee_slug: ROSTER[ROSTER.length - 1]!.slug,
            reviewer_slug: 'ceo',
            status: 'review',
          } as OfficeTaskItem,
        ]}
        forceViewMode="canvas"
      />,
    );
    expect(html).toContain('data-testid="org-flow-legend"');
    expect(html).toContain('Nộp chấm');
    expect(html).toContain('data-flow-state="review"');
  });
});
