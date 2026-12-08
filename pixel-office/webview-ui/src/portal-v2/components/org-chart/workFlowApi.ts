// Luồng việc sống của đội trên Claude Desktop (GET /api/v5/luong-viec): ai giao, nhắn, báo ai, ai đang làm.
// Bảng việc chỉ biết phiếu; việc thật của đội chạy qua tin nhắn giữa các đoạn chat, nên sơ đồ đọc thêm nguồn này.

export const FLOW_POLL_MS = 3000;
export const FLOW_FEED_KEEP = 60;
export const FLOW_HOP_MS = 850;
export const FLOW_STAGGER_MS = 700;
export const FLOW_LINGER_MS = 2600;
export const FLOW_REPLAY_COUNT = 6;
/** Longest route a packet takes on a 3-tier chart (member -> head -> CEO -> head -> member) plus the owner. */
export const FLOW_MAX_HOPS = 5;
export const OWNER_SLUG = 'chu';
/** Virtual parent of the chart's root (CEO): the owner gives the CEO work from above. */
export const OWNER_NODE_ID = '__chu__';

export type FlowKind = 'chu_giao' | 'bao_chu' | 'nhan_tin' | 'mo_phien' | 'giao_tac_vu' | 'xong_tac_vu';

export interface FlowEnd {
  vai: string;
  ten: string;
}

export interface FlowEvent {
  id: number;
  loai: FlowKind | string;
  tu: FlowEnd;
  den: FlowEnd;
  ma_phieu: string;
  noi_dung: string;
  luc: string;
}

export interface LiveRoleState {
  trang_thai: string;
  lan_cuoi: string | null;
  ten: string;
  local_id: string;
}

export interface FlowFeed {
  su_kien: FlowEvent[];
  con_tro: number;
  moi_nhat: number;
  trang_thai: Record<string, LiveRoleState>;
}

export type FlowTone = 'down' | 'up' | 'across';

export interface FlowHop {
  /** Node id whose incoming edge (parent -> child) the packet travels; `OWNER_NODE_ID` never appears here. */
  childId: string;
  dir: 'down' | 'up';
}

/**
 * One packet the chart animates. `startAt` is wall-clock (Date.now()) so a packet whose chart re-renders
 * mid-flight carries on from where it is instead of starting over.
 */
export interface FlowLaunch {
  key: string;
  event: FlowEvent;
  startAt: number;
}

export async function fetchFlowFeed(
  sau: number,
  fetchImpl: typeof fetch = fetch,
): Promise<FlowFeed | null> {
  try {
    const res = await fetchImpl(`/api/v5/luong-viec?sau=${Math.max(0, Math.floor(sau))}`);
    if (!res.ok) return null;
    const body = (await res.json()) as Partial<FlowFeed> & { ok?: boolean };
    if (!body || !Array.isArray(body.su_kien)) return null;
    return {
      su_kien: body.su_kien,
      con_tro: Number(body.con_tro ?? 0),
      moi_nhat: Number(body.moi_nhat ?? 0),
      trang_thai: body.trang_thai ?? {},
    };
  } catch {
    return null;
  }
}

/** Steps by id, oldest first, without duplicates, the newest `keep` only. */
export function mergeFlowEvents(
  prev: readonly FlowEvent[],
  incoming: readonly FlowEvent[],
  keep: number = FLOW_FEED_KEEP,
): FlowEvent[] {
  const byId = new Map<number, FlowEvent>();
  for (const ev of prev) byId.set(ev.id, ev);
  for (const ev of incoming) byId.set(ev.id, ev);
  return [...byId.values()].sort((a, b) => a.id - b.id).slice(-keep);
}

export interface FlowPollState {
  cursor: number;
  /** The first answer is history: listed, not animated. Steps that arrive after it are live. */
  primed: boolean;
  events: FlowEvent[];
}

export const EMPTY_FLOW_POLL: FlowPollState = { cursor: 0, primed: false, events: [] };

/** One poll answer applied: the next state, the steps to animate, and whether the feed started over. */
export function applyFlowFeed(
  state: FlowPollState,
  feed: FlowFeed,
): { next: FlowPollState; fresh: FlowEvent[]; reset: boolean } {
  if (feed.moi_nhat < state.cursor) {
    // Another company's database (workspace switched): start over from its newest steps.
    return { next: EMPTY_FLOW_POLL, fresh: [], reset: true };
  }
  const events =
    feed.su_kien.length > 0 ? mergeFlowEvents(state.events, feed.su_kien) : state.events;
  return {
    next: { cursor: feed.con_tro, primed: true, events },
    fresh: state.primed ? feed.su_kien : [],
    reset: false,
  };
}

export function isBusy(state: LiveRoleState | undefined): boolean {
  return state?.trang_thai === 'dang_lam';
}

function chainToTop(id: string, parentOf: ReadonlyMap<string, string>): string[] {
  const chain = [id];
  let cur = id;
  for (let guard = 0; guard < 64; guard += 1) {
    const parent = parentOf.get(cur);
    if (!parent) break;
    chain.push(parent);
    cur = parent;
  }
  chain.push(OWNER_NODE_ID);
  return chain;
}

/**
 * The edges a step travels on the tree: up from the sender to the closest common boss, then down to the
 * receiver. `parentOf` maps node id -> parent node id (roots have none; the owner sits above every root).
 * Returns null when an end is not on the chart.
 */
export function flowRoute(
  fromId: string | null,
  toId: string | null,
  parentOf: ReadonlyMap<string, string>,
  knownIds: ReadonlySet<string>,
): FlowHop[] | null {
  if (!fromId || !toId) return null;
  const known = (id: string) => id === OWNER_NODE_ID || knownIds.has(id);
  if (!known(fromId) || !known(toId)) return null;
  if (fromId === toId) return [];
  const up = fromId === OWNER_NODE_ID ? [OWNER_NODE_ID] : chainToTop(fromId, parentOf);
  const down = toId === OWNER_NODE_ID ? [OWNER_NODE_ID] : chainToTop(toId, parentOf);
  const downSet = new Set(down);
  const meetAt = up.findIndex((id) => downSet.has(id));
  if (meetAt < 0) return null;
  const meet = up[meetAt];
  const hops: FlowHop[] = [];
  for (const id of up.slice(0, meetAt)) hops.push({ childId: id, dir: 'up' });
  const downPart = down.slice(0, down.indexOf(meet)).reverse();
  for (const id of downPart) hops.push({ childId: id, dir: 'down' });
  return hops;
}

export function flowTone(hops: readonly FlowHop[] | null): FlowTone {
  if (!hops || hops.length === 0) return 'across';
  if (hops.every((h) => h.dir === 'down')) return 'down';
  if (hops.every((h) => h.dir === 'up')) return 'up';
  return 'across';
}

/** The verb of a step in plain Vietnamese, for the feed and the chip on the receiving card. */
export function flowVerb(ev: FlowEvent, tone: FlowTone): string {
  switch (ev.loai) {
    case 'chu_giao':
      return 'giao việc';
    case 'bao_chu':
      return 'trả lời';
    case 'mo_phien':
      return 'mở đoạn chat';
    case 'giao_tac_vu':
      return 'giao tác vụ';
    case 'xong_tac_vu':
      return 'làm xong, báo';
    default:
      return tone === 'down' ? 'giao việc' : tone === 'up' ? 'báo cáo' : 'nhắn';
  }
}

/** The verb as it reads before the receiver's name ("giao việc cho Phòng …", "báo cáo Phòng …"). */
export function flowVerbBeforeReceiver(ev: FlowEvent, tone: FlowTone): string {
  const verb = flowVerb(ev, tone);
  return verb.startsWith('giao ') ? `${verb} cho` : verb;
}

export function flowToneColor(tone: FlowTone): string {
  if (tone === 'down') return 'var(--org-flow-dispatch)';
  if (tone === 'up') return 'var(--org-flow-working)';
  return 'var(--primary)';
}

/** Short local time ("09:21"; "06/12 09:21" when not today). */
export function formatFlowTime(luc: string, now: Date = new Date()): string {
  const d = new Date(luc);
  if (Number.isNaN(d.getTime())) return '';
  const hm = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate();
  return sameDay
    ? hm
    : `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')} ${hm}`;
}

// --- Placing steps on the drawn chart --------------------------------------------------------------------

export const OWNER_STUB_PX = 24;

export interface FlowNodeBox {
  id: string;
  x: number;
  y: number;
  width: number;
  height: number;
  name: string;
}

/** What the chart knows of itself, for routing steps: built once per layout. */
export interface FlowChartIndex {
  idBySlug: ReadonlyMap<string, string>;
  parentOf: ReadonlyMap<string, string>;
  knownIds: ReadonlySet<string>;
  boxes: ReadonlyMap<string, FlowNodeBox>;
  edgePathByChildId: Readonly<Record<string, string>>;
}

export interface ResolvedFlowLaunch {
  key: string;
  startAt: number;
  tone: FlowTone;
  color: string;
  hops: { d: string; reverse: boolean }[];
  /** The card the step lands on (the CEO's card when the owner is the receiver). */
  targetId: string | null;
  toOwner: boolean;
  label: string;
}

export function shortRoleName(name: string): string {
  return name.replace(/^\d+\.\s*/, '').trim();
}

export function nodeIdOf(end: FlowEnd, index: FlowChartIndex): string | null {
  if (end.vai === OWNER_SLUG) return OWNER_NODE_ID;
  return index.idBySlug.get(end.vai.toLowerCase()) ?? null;
}

/** The name the owner knows: the chat's name in Claude Desktop, else the card's, else the role. */
export function endName(end: FlowEnd, index: FlowChartIndex): string {
  if (end.vai === OWNER_SLUG) return 'Chủ';
  if (end.ten) return end.ten;
  const id = nodeIdOf(end, index);
  const box = id ? index.boxes.get(id) : undefined;
  return box ? shortRoleName(box.name) : end.vai || 'Đoạn chat chưa có trong sổ phiên';
}

export function routeOf(ev: FlowEvent, index: FlowChartIndex): FlowHop[] | null {
  return flowRoute(nodeIdOf(ev.tu, index), nodeIdOf(ev.den, index), index.parentOf, index.knownIds);
}

export function resolveFlowLaunch(
  launch: FlowLaunch,
  index: FlowChartIndex,
): ResolvedFlowLaunch | null {
  const route = routeOf(launch.event, index);
  if (!route || route.length === 0) return null;
  const hops: ResolvedFlowLaunch['hops'] = [];
  for (const hop of route) {
    let d = index.edgePathByChildId[hop.childId];
    if (!d && !index.parentOf.has(hop.childId)) {
      // The root's edge to the owner: a short stub above the CEO card.
      const box = index.boxes.get(hop.childId);
      if (box) {
        const cx = Math.round(box.x + box.width / 2);
        d = `M ${cx} ${Math.max(2, box.y - OWNER_STUB_PX)} L ${cx} ${box.y}`;
      }
    }
    if (!d) return null;
    hops.push({ d, reverse: hop.dir === 'up' });
  }
  const tone = flowTone(route);
  const toOwner = launch.event.den.vai === OWNER_SLUG;
  const ev = launch.event;
  return {
    key: launch.key,
    startAt: launch.startAt,
    tone,
    color: flowToneColor(tone),
    hops,
    targetId: toOwner ? route[route.length - 1].childId : nodeIdOf(ev.den, index),
    toOwner,
    label: `${endName(ev.tu, index)} ${flowVerb(ev, tone)}${toOwner ? ' chủ' : ''}${ev.ma_phieu ? ` · ${ev.ma_phieu}` : ''}`,
  };
}

/**
 * Launches for a batch of steps, one after another so a burst reads as a sequence. Only the newest
 * `FLOW_REPLAY_COUNT` move: a backlog (a tab coming back after an hour) would otherwise flood the chart.
 */
export function launchesFor(
  events: readonly FlowEvent[],
  seq: number,
  now: number = Date.now(),
): FlowLaunch[] {
  return events.slice(-FLOW_REPLAY_COUNT).map((event, i) => ({
    key: `${seq}-${event.id}`,
    event,
    startAt: now + i * FLOW_STAGGER_MS,
  }));
}

/** How long a launch stays on the chart: its stagger, the longest route, and the fade at the end. */
export function launchLifetimeMs(launches: readonly FlowLaunch[], now: number = Date.now()): number {
  const lastStart = launches.reduce((max, l) => Math.max(max, l.startAt), now);
  return lastStart - now + FLOW_MAX_HOPS * FLOW_HOP_MS + FLOW_LINGER_MS;
}
