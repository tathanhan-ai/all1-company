/**
 * Vietnamese Living AI Office Bridge (`vnOfficeBridge.ts`)
 * ========================================================
 * Connects the `pixel-agents` Fastify server (`:3100`) to:
 * 1. The Singleton Python FastAPI Core (`127.0.0.1:8080`) via `/api/v4/*` & `/api/overview`
 *    reverse-proxy routes so the browser SPA communicates over a single origin & port.
 * 2. The `0-Token` Choreography Loopback Endpoint (`POST /api/internal/choreography`)
 *    broadcasting real-time handoff walks, reverse peer-reviews, memory-cabinet lookups,
 *    and CEO Red-Lane alerts over `/ws` to all 2D & 3D clients.
 * 3. Dynamic Active Roster Sync (`syncActiveRosterFromPython` + `POST /api/internal/roster-sync`)
 *    normalizing Python snake_case `visual_profile` -> camelCase `AgentVisualProfile`,
 *    preventing seat collisions (including #17+ overflow roles), preserving live PTY/external
 *    agents, and gracefully falling back to `NINE_ELITE_VN_STAFF_SEEDS` when standalone.
 */

import type { FastifyInstance, FastifyReply, FastifyRequest } from 'fastify';
import * as path from 'path';

import { agentCreatedMessage } from './agentMessages.js';
import { createAgentState } from './agentState.js';
import type { AgentStateStore } from './agentStateStore.js';
import { MAX_OWNER_PHOTOS_BODY_SIZE } from './constants.js';
import { KY_HEADER, kyYeuCauQuangCao } from './kyQuangCao.js';
import type { AgentState, AgentVisualProfile } from './types.js';
import {
  bearerTokenValid,
  cookieTokenValid,
  isAllowedWebSocketOrigin,
  isHostnameAllowed,
  isLoopbackHost,
  normalizeHostname,
  privilegedHostnames,
  standaloneTokenValid,
  timingSafeStringEqual,
} from './wsAuth.js';

export const VN_STAFF_SESSION_PREFIX = 'vn-staff-';

/** All 16 physical workstation seats present in `default-layout-2.json` (Rev 3). */
export const ALL_16_SEAT_UIDS: readonly string[] = [
  'seat-staff-01',
  'seat-staff-02',
  'seat-staff-03',
  'seat-staff-04',
  'seat-staff-05',
  'seat-staff-06',
  'seat-staff-07',
  'seat-staff-08',
  'seat-staff-09',
  'seat-module-10',
  'seat-module-11',
  'seat-module-12',
  'seat-module-13',
  'seat-module-14',
  'seat-module-15',
  'seat-module-16',
] as const;

const DEFAULT_GLB_POOL: readonly string[] = [
  'character-male-d.glb',
  'character-male-e.glb',
  'character-female-c.glb',
  'character-female-b.glb',
  'character-male-f.glb',
  'character-female-d.glb',
  'character-female-f.glb',
  'character-male-a.glb',
  'character-female-e.glb',
] as const;

const BUNDLED_GLB_SET = new Set<string>([...DEFAULT_GLB_POOL, 'character-robot.glb']);

const LEGACY_UNBUNDLED_GLB_FALLBACKS: Readonly<Record<string, string>> = {
  'character-female-a.glb': 'character-female-d.glb',
  'character-male-b.glb': 'character-male-f.glb',
  'character-male-c.glb': 'character-male-e.glb',
};

const DEFAULT_ACCESSORY_PRESETS: readonly string[] = [
  'ceo-lead',
  'researcher',
  'content-writer',
  'media-designer',
  'facebook-ads',
  'product-offer',
  'sales-cskh',
  'finance-roi',
  'tech-guardian',
  'leader-strategist',
  'social-channel',
  'seeding-community',
  'tiktok-ads',
  'google-ads',
  'web-seo',
  'video-producer',
] as const;

const DEFAULT_ACCENT_HEX_NUMBERS: readonly number[] = [
  0xeab308, 0x3b82f6, 0xe57c66, 0xc84b6b, 0x2563eb, 0xf97316, 0xef4444, 0x2b6cb0, 0x38bdf8,
  0xa855f7, 0x14b8a6, 0x84cc16, 0xec4899, 0x10b981, 0x06b6d4, 0xf59e0b,
] as const;

const OVERFLOW_TINT_PALETTE: readonly number[] = [
  0x8b5cf6, 0x0d9488, 0xf43f5e, 0x6366f1, 0x65a30d, 0xea580c, 0x0ea5e9, 0xd946ef, 0xca8a04,
  0x22c55e, 0xfb7185, 0x4f46e5,
] as const;

function formatHexColor(rgb: number): string {
  return `#${(rgb & 0xffffff).toString(16).padStart(6, '0')}`;
}

export interface CanonicalVnStaffSeed {
  readonly id: number;
  readonly slug: string;
  readonly roleSlug: string;
  readonly agentName: string;
  readonly directoryName: string;
  readonly palette: number;
  readonly repeat: number;
  readonly seatId: string;
  readonly isTeamLead?: boolean;
  readonly visualProfile: AgentVisualProfile;
}

export const NINE_ELITE_VN_STAFF_SEEDS: readonly CanonicalVnStaffSeed[] = [
  {
    id: 1,
    slug: 'chief-of-staff',
    roleSlug: 'chief-of-staff',
    agentName: '01. Trợ Lý Điều Hành',
    directoryName: 'Ban Điều Hành & Bàn CEO',
    palette: 0,
    repeat: 0,
    seatId: 'seat-staff-01',
    isTeamLead: true,
    visualProfile: {
      avatar2dId: 0,
      glbFile: 'character-male-d.glb',
      outfitTintHex: null,
      accessoryPreset: 'ceo-lead',
      accentColor: formatHexColor(0xeab308),
      seatUid: 'seat-staff-01',
    },
  },
  {
    id: 2,
    slug: 'market-researcher',
    roleSlug: 'market-researcher',
    agentName: '02. Nghiên Cứu',
    directoryName: 'Khối Tăng Trưởng',
    palette: 1,
    repeat: 0,
    seatId: 'seat-staff-02',
    visualProfile: {
      avatar2dId: 1,
      glbFile: 'character-male-e.glb',
      outfitTintHex: null,
      accessoryPreset: 'researcher',
      accentColor: formatHexColor(0x3b82f6),
      seatUid: 'seat-staff-02',
    },
  },
  {
    id: 3,
    slug: 'content-studio-writer',
    roleSlug: 'content-studio-writer',
    agentName: '03. Content & Đa Kênh',
    directoryName: 'Khối Tăng Trưởng',
    palette: 2,
    repeat: 0,
    seatId: 'seat-staff-03',
    visualProfile: {
      avatar2dId: 2,
      glbFile: 'character-female-c.glb',
      outfitTintHex: null,
      accessoryPreset: 'content-writer',
      accentColor: formatHexColor(0xe57c66),
      seatUid: 'seat-staff-03',
    },
  },
  {
    id: 4,
    slug: 'creative-media-producer',
    roleSlug: 'creative-media-producer',
    agentName: '04. Thiết Kế & Media',
    directoryName: 'Khối Tăng Trưởng',
    palette: 3,
    repeat: 0,
    seatId: 'seat-staff-04',
    visualProfile: {
      avatar2dId: 3,
      glbFile: 'character-female-b.glb',
      outfitTintHex: null,
      accessoryPreset: 'media-designer',
      accentColor: formatHexColor(0xc84b6b),
      seatUid: 'seat-staff-04',
    },
  },
  {
    id: 5,
    slug: 'ads-growth-optimizer',
    roleSlug: 'ads-growth-optimizer',
    agentName: '05. Quảng Cáo',
    directoryName: 'Khối Tăng Trưởng',
    palette: 4,
    repeat: 0,
    seatId: 'seat-staff-05',
    visualProfile: {
      avatar2dId: 4,
      glbFile: 'character-male-f.glb',
      outfitTintHex: null,
      accessoryPreset: 'facebook-ads',
      accentColor: formatHexColor(0x2563eb),
      seatUid: 'seat-staff-05',
    },
  },
  {
    id: 6,
    slug: 'offer-sales-copywriter',
    roleSlug: 'offer-sales-copywriter',
    agentName: '06. SP & Copywriter',
    directoryName: 'Khối Doanh Thu',
    palette: 5,
    repeat: 0,
    seatId: 'seat-staff-06',
    visualProfile: {
      avatar2dId: 5,
      glbFile: 'character-female-d.glb',
      outfitTintHex: null,
      accessoryPreset: 'product-offer',
      accentColor: formatHexColor(0xf97316),
      seatUid: 'seat-staff-06',
    },
  },
  {
    id: 7,
    slug: 'sales-cskh-specialist',
    roleSlug: 'sales-cskh-specialist',
    agentName: '07. Chốt Sale',
    directoryName: 'Khối Doanh Thu',
    palette: 0,
    repeat: 1,
    seatId: 'seat-staff-07',
    visualProfile: {
      avatar2dId: 6,
      glbFile: 'character-female-f.glb',
      outfitTintHex: null,
      accessoryPreset: 'sales-cskh',
      accentColor: formatHexColor(0xef4444),
      seatUid: 'seat-staff-07',
    },
  },
  {
    id: 8,
    slug: 'finance-roi-auditor',
    roleSlug: 'finance-roi-auditor',
    agentName: '08. Kế Toán & ROI',
    directoryName: 'Khối Vận Hành & Tech',
    palette: 1,
    repeat: 1,
    seatId: 'seat-staff-08',
    visualProfile: {
      avatar2dId: 7,
      glbFile: 'character-male-a.glb',
      outfitTintHex: null,
      accessoryPreset: 'finance-roi',
      accentColor: formatHexColor(0x2b6cb0),
      seatUid: 'seat-staff-08',
    },
  },
  {
    id: 9,
    slug: 'tech-payment-guardian',
    roleSlug: 'tech-payment-guardian',
    agentName: '09. Kỹ Thuật (Tech)',
    directoryName: 'Khối Vận Hành & Tech',
    palette: 2,
    repeat: 1,
    seatId: 'seat-staff-09',
    visualProfile: {
      avatar2dId: 8,
      glbFile: 'character-female-e.glb',
      outfitTintHex: null,
      accessoryPreset: 'tech-guardian',
      accentColor: formatHexColor(0x38bdf8),
      seatUid: 'seat-staff-09',
    },
  },
] as const;

export interface PythonVisualProfileInput {
  avatar_2d_id?: unknown;
  avatar2dId?: unknown;
  glb_file?: unknown;
  glbFile?: unknown;
  outfit_tint_hex?: unknown;
  outfitTintHex?: unknown;
  accessory_preset?: unknown;
  accessoryPreset?: unknown;
  accent_color?: unknown;
  accentColor?: unknown;
  seat_uid?: unknown;
  seatUid?: unknown;
}

export interface PythonRosterEntry {
  id?: number;
  slug: string;
  legacy_alias?: string | null;
  legacyAlias?: string | null;
  display_name?: string;
  displayName?: string;
  short_name?: string;
  shortName?: string;
  tier?: string;
  department_name?: string;
  departmentName?: string;
  is_department_head?: boolean;
  isDepartmentHead?: boolean;
  model?: string;
  default_model?: string;
  reviewer_slug?: string;
  active?: boolean;
  visual_profile?: PythonVisualProfileInput | null;
  visualProfile?: PythonVisualProfileInput | null;
}

export interface RosterSyncMetadata {
  rosterPreset?: string;
  action?: string;
  slug?: string | null;
  replaceAll?: boolean;
}

export interface RosterSyncResult {
  count: number;
  activeSlugs: string[];
  seatAssignments: Record<string, string>;
  removedIds: number[];
  addedIds: number[];
}

export interface VnOfficeBridgeOptions {
  workspaceRoot?: string;
  pythonBaseUrl?: string;
  allowedHostnames?: ReadonlySet<string>;
}

const VALID_ROLE_SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const SAFE_GLB_FILE_RE = /^[a-zA-Z0-9._-]+\.glb$/;
const PROXY_FORWARD_HEADERS = [
  'x-forwarded-for',
  'forwarded',
  'x-real-ip',
  'cf-connecting-ip',
  'x-forwarded-host',
] as const;

function parseNonNegativeInt(value: unknown): number | null {
  if (typeof value === 'number' && Number.isSafeInteger(value) && value >= 0) {
    return value;
  }
  if (typeof value === 'string' && /^\d+$/.test(value.trim())) {
    const parsed = Number.parseInt(value.trim(), 10);
    if (Number.isSafeInteger(parsed) && parsed >= 0) {
      return parsed;
    }
  }
  return null;
}

function parseOutfitTintHex(value: unknown): number | null {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === 'number') {
    if (Number.isInteger(value) && value >= 0 && value <= 0xffffff) {
      return value;
    }
    return null;
  }
  if (typeof value === 'string') {
    const trimmed = value.trim();
    if (!trimmed) {
      return null;
    }
    const match0x = /^0x([0-9a-fA-F]{1,6})$/i.exec(trimmed);
    if (match0x) {
      return Number.parseInt(match0x[1], 16);
    }
    const match6 = /^#?([0-9a-fA-F]{6})$/.exec(trimmed);
    if (match6) {
      return Number.parseInt(match6[1], 16);
    }
    const match3 = /^#([0-9a-fA-F]{3})$/.exec(trimmed);
    if (match3) {
      const [r, g, b] = match3[1].split('');
      return Number.parseInt(`${r}${r}${g}${g}${b}${b}`, 16);
    }
  }
  return null;
}

function parseAccentColor(value: unknown): string | null {
  if (typeof value !== 'string') {
    return null;
  }
  const trimmed = value.trim();
  if (/^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/.test(trimmed)) {
    return trimmed;
  }
  if (/^[0-9a-fA-F]{6}$/.test(trimmed)) {
    return `#${trimmed}`;
  }
  return null;
}

function sanitizeGlbFile(rawGlb: unknown, fallbackIndex: number): string {
  const fallback = DEFAULT_GLB_POOL[fallbackIndex % DEFAULT_GLB_POOL.length];
  if (typeof rawGlb !== 'string') {
    return fallback;
  }
  const trimmed = rawGlb.trim();
  if (
    trimmed.length === 0 ||
    trimmed.includes('..') ||
    trimmed.includes('/') ||
    trimmed.includes('\\') ||
    !SAFE_GLB_FILE_RE.test(trimmed)
  ) {
    return fallback;
  }
  if (BUNDLED_GLB_SET.has(trimmed)) {
    return trimmed;
  }
  if (Object.prototype.hasOwnProperty.call(LEGACY_UNBUNDLED_GLB_FALLBACKS, trimmed)) {
    return LEGACY_UNBUNDLED_GLB_FALLBACKS[trimmed];
  }
  return fallback;
}

/**
 * Normalize a Python snake_case (`visual_profile`) or camelCase (`visualProfile`)
 * payload into a guaranteed-valid `AgentVisualProfile`.
 */
export function normalizePythonVisualProfile(
  raw: unknown,
  fallbackIndex: number,
): AgentVisualProfile {
  const safeIdx = Number.isInteger(fallbackIndex) && fallbackIndex >= 0 ? fallbackIndex : 0;
  const obj =
    raw !== null && typeof raw === 'object' && !Array.isArray(raw)
      ? (raw as Record<string, unknown>)
      : {};

  const avatar2dId = parseNonNegativeInt(obj['avatar2dId'] ?? obj['avatar_2d_id']) ?? safeIdx;

  const glbFile = sanitizeGlbFile(obj['glbFile'] ?? obj['glb_file'], safeIdx);

  const hasCamelTint = obj['outfitTintHex'] !== undefined;
  const hasSnakeTint = obj['outfit_tint_hex'] !== undefined;
  const hasTintKey = hasCamelTint || hasSnakeTint;
  const rawTint = hasCamelTint ? obj['outfitTintHex'] : obj['outfit_tint_hex'];
  let outfitTintHex: number | null;
  if (hasTintKey) {
    outfitTintHex = parseOutfitTintHex(rawTint);
  } else if (safeIdx >= ALL_16_SEAT_UIDS.length) {
    outfitTintHex =
      OVERFLOW_TINT_PALETTE[(safeIdx - ALL_16_SEAT_UIDS.length) % OVERFLOW_TINT_PALETTE.length];
  } else {
    outfitTintHex = null;
  }

  const rawAccessory = obj['accessoryPreset'] ?? obj['accessory_preset'];
  const accessoryPreset =
    typeof rawAccessory === 'string' && rawAccessory.trim().length > 0
      ? rawAccessory.trim()
      : (DEFAULT_ACCESSORY_PRESETS[safeIdx] ?? 'custom-role');

  const parsedAccent = parseAccentColor(obj['accentColor'] ?? obj['accent_color']);
  const accentColor =
    parsedAccent ??
    (outfitTintHex !== null
      ? formatHexColor(outfitTintHex)
      : formatHexColor(DEFAULT_ACCENT_HEX_NUMBERS[safeIdx % DEFAULT_ACCENT_HEX_NUMBERS.length]));

  const rawSeat = obj['seatUid'] ?? obj['seat_uid'];
  const seatUid =
    typeof rawSeat === 'string' && rawSeat.trim().length > 0
      ? rawSeat.trim()
      : (ALL_16_SEAT_UIDS[safeIdx] ?? `seat-overflow-${safeIdx + 1}`);

  return {
    avatar2dId,
    glbFile,
    outfitTintHex,
    accessoryPreset,
    accentColor,
    seatUid,
  };
}

/**
 * True only for virtual VN AI Office staff agents seeded/synced by `vnOfficeBridge`.
 * Live PTY-attached terminal agents and external watched Claude sessions return false
 * and are never evicted or modified by roster synchronization.
 */
export function isVirtualVnStaffAgent(agent: AgentState): boolean {
  return (
    agent.sessionId.startsWith(VN_STAFF_SESSION_PREFIX) &&
    agent.terminalRef === undefined &&
    agent.hooksOnly === true
  );
}

function allocateNextAgentId(store: AgentStateStore): number {
  let candidate = Math.max(1, store.nextAgentId.current);
  while (store.has(candidate)) {
    candidate++;
  }
  store.nextAgentId.current = candidate + 1;
  return candidate;
}

function allocateFallbackSeat(usedSeats: Set<string>): string {
  for (const canonicalSeat of ALL_16_SEAT_UIDS) {
    if (!usedSeats.has(canonicalSeat)) {
      usedSeats.add(canonicalSeat);
      return canonicalSeat;
    }
  }
  let overflowIndex = ALL_16_SEAT_UIDS.length + 1;
  while (usedSeats.has(`seat-overflow-${overflowIndex}`)) {
    overflowIndex++;
  }
  const overflowSeat = `seat-overflow-${overflowIndex}`;
  usedSeats.add(overflowSeat);
  return overflowSeat;
}

function visualProfilesEqual(
  a: AgentVisualProfile | undefined,
  b: AgentVisualProfile | undefined,
): boolean {
  if (a === b) {
    return true;
  }
  if (!a || !b) {
    return false;
  }
  return (
    a.avatar2dId === b.avatar2dId &&
    a.glbFile === b.glbFile &&
    (a.outfitTintHex ?? null) === (b.outfitTintHex ?? null) &&
    a.accessoryPreset === b.accessoryPreset &&
    a.accentColor === b.accentColor &&
    a.seatUid === b.seatUid
  );
}

/**
 * Enforce direct loopback origin for internal Python Core -> Fastify control routes.
 * Rejects non-loopback peers, reverse-proxy forwarding headers, non-loopback Host headers,
 * and cross-origin browser requests.
 */
export function isDirectLoopbackRequest(request: FastifyRequest): boolean {
  const remoteIp = request.ip ?? request.socket?.remoteAddress;
  if (!remoteIp) {
    return false;
  }
  const cleanIp = remoteIp.replace(/^::ffff:/i, '');
  if (cleanIp !== '127.0.0.1' && cleanIp !== '::1' && !isLoopbackHost(cleanIp)) {
    return false;
  }

  for (const headerName of PROXY_FORWARD_HEADERS) {
    if (request.headers[headerName] !== undefined) {
      return false;
    }
  }

  const hostHeader = request.headers.host;
  if (hostHeader !== undefined && !isLoopbackHost(hostHeader)) {
    return false;
  }

  const originHeader = request.headers.origin;
  if (originHeader !== undefined) {
    const originValue = Array.isArray(originHeader) ? originHeader[0] : originHeader;
    if (typeof originValue !== 'string' || originValue.length === 0) {
      return false;
    }
    try {
      const parsedOrigin = new URL(originValue);
      if (!isLoopbackHost(parsedOrigin.hostname)) {
        return false;
      }
    } catch {
      return false;
    }
  }

  return true;
}

export function seedNineEliteStaffIfEmpty(store: AgentStateStore, workspaceRoot: string): number {
  if (store.size > 0) {
    return 0;
  }
  if (process.env['AI_OFFICE_SEED_ROSTER'] === '0') {
    return 0;
  }

  const demoActive = process.env['AI_OFFICE_DEMO_ACTIVE'] === '1';
  let seeded = 0;
  for (const s of NINE_ELITE_VN_STAFF_SEEDS) {
    const deptDir = path.join(workspaceRoot, 'agents', s.slug);
    const agent = createAgentState({
      id: s.id,
      sessionId: `${VN_STAFF_SESSION_PREFIX}${s.slug}`,
      projectDir: deptDir,
      jsonlFile: path.join(deptDir, `${s.slug}.jsonl`),
      isExternal: false,
      hooksOnly: true,
      turnActive: demoActive ? s.id <= 4 || s.id === 6 || s.id === 9 : false,
      directoryName: s.directoryName,
      teamName: s.isTeamLead ? 'VN AI Office' : undefined,
      agentName: s.agentName,
      isTeamLead: s.isTeamLead ?? false,
      leadAgentId: undefined,
      palette: s.palette,
      repeat: s.repeat,
      seatId: s.seatId,
      roleSlug: s.roleSlug,
      visualProfile: { ...s.visualProfile },
      contextTokens: demoActive ? 18_500 + s.id * 3_200 : 0,
      maxContextTokens: 200_000,
      contextReported: demoActive,
    });
    store.set(s.id, agent);
    seeded++;
  }
  store.nextAgentId.current = Math.max(store.nextAgentId.current, 10);
  return seeded;
}

/**
 * Reconcile virtual VN AI Office staff in `store` against an authoritative active roster
 * snapshot from Python Core.
 *
 * Guarantees:
 * - Live non-virtual terminal & external Claude agents are never evicted or altered.
 * - Zero seat collisions across all active agents (virtual + live), including #17+ overflow.
 * - Distinct `avatar2dId` & overflow tint fallback when custom #17+ roles omit or collide on visuals.
 * - Clean `agentClosed` / `agentCreated` / `agentTeamInfo` / `vnRosterSynced` events without WS duplication.
 */
export function applyRosterSnapshotToStore(
  store: AgentStateStore,
  workspaceRoot: string,
  roster: readonly PythonRosterEntry[],
  broadcastFn?: (message: Record<string, unknown>) => void,
  meta?: RosterSyncMetadata,
): RosterSyncResult {
  const emit = broadcastFn ?? ((message: Record<string, unknown>) => store.broadcast(message));
  const replaceAll =
    meta?.replaceAll === true ||
    meta?.action === 'company_switch' ||
    meta?.action === 'switch_company';

  // 1. Deduplicate active entries by validated slug
  const activeEntries: Array<{ slug: string; entry: PythonRosterEntry }> = [];
  const seenSlugs = new Set<string>();
  for (const entry of roster) {
    if (!entry || typeof entry.slug !== 'string') {
      continue;
    }
    if (entry.active === false) {
      continue;
    }
    const slug = entry.slug.trim().toLowerCase();
    if (!VALID_ROLE_SLUG_RE.test(slug) || seenSlugs.has(slug)) {
      continue;
    }
    seenSlugs.add(slug);
    activeEntries.push({ slug, entry });
  }

  // 2. Partition existing agents: protect all live non-virtual agents
  const usedSeats = new Set<string>();
  const existingVirtualBySlug = new Map<string, AgentState>();
  const allExistingVirtual: AgentState[] = [];

  for (const agent of store.values()) {
    if (isVirtualVnStaffAgent(agent)) {
      allExistingVirtual.push(agent);
      const slugKey = (
        agent.roleSlug ?? agent.sessionId.slice(VN_STAFF_SESSION_PREFIX.length)
      ).toLowerCase();
      existingVirtualBySlug.set(slugKey, agent);
    } else if (agent.seatId) {
      usedSeats.add(agent.seatId);
    }
  }

  // 3. Resolve normalized visual profiles + two-pass collision-free seats for every incoming role
  const usedAvatarIds = new Set<number>();
  const draftPlans = activeEntries.map(({ slug, entry }, idx) => {
    let visualProfile = normalizePythonVisualProfile(
      entry.visual_profile ?? entry.visualProfile,
      idx,
    );

    if (usedAvatarIds.has(visualProfile.avatar2dId)) {
      let nextAvatarId = Math.max(ALL_16_SEAT_UIDS.length, idx);
      while (usedAvatarIds.has(nextAvatarId)) {
        nextAvatarId++;
      }
      visualProfile = { ...visualProfile, avatar2dId: nextAvatarId };
    }
    usedAvatarIds.add(visualProfile.avatar2dId);

    return { slug, entry, idx, visualProfile };
  });

  // Pass 1: grant every valid requested seatUid that is not already occupied
  const assignedSeats = new Array<string>(draftPlans.length);
  for (let i = 0; i < draftPlans.length; i++) {
    const requestedSeat = draftPlans[i].visualProfile.seatUid.trim();
    if (requestedSeat.length > 0 && !usedSeats.has(requestedSeat)) {
      assignedSeats[i] = requestedSeat;
      usedSeats.add(requestedSeat);
    }
  }

  // Pass 2: allocate remaining colliding/missing entries to free canonical or overflow seats
  for (let i = 0; i < draftPlans.length; i++) {
    if (!assignedSeats[i]) {
      assignedSeats[i] = allocateFallbackSeat(usedSeats);
    }
  }

  const usedTints = new Set<number>();
  const resolvedPlans = draftPlans.map(({ slug, entry, idx, visualProfile: baseProfile }) => {
    const assignedSeat = assignedSeats[idx];
    const isOverflow = idx >= ALL_16_SEAT_UIDS.length || assignedSeat.startsWith('seat-overflow-');
    let visualProfile = baseProfile;

    if (
      isOverflow &&
      (visualProfile.outfitTintHex === null || visualProfile.outfitTintHex === undefined)
    ) {
      let pickedTint =
        OVERFLOW_TINT_PALETTE[
          Math.max(0, idx - ALL_16_SEAT_UIDS.length) % OVERFLOW_TINT_PALETTE.length
        ];
      for (const candidate of OVERFLOW_TINT_PALETTE) {
        if (!usedTints.has(candidate)) {
          pickedTint = candidate;
          break;
        }
      }
      visualProfile = {
        ...visualProfile,
        outfitTintHex: pickedTint,
        accentColor: formatHexColor(pickedTint),
      };
    }

    if (typeof visualProfile.outfitTintHex === 'number') {
      usedTints.add(visualProfile.outfitTintHex);
    }

    visualProfile = { ...visualProfile, seatUid: assignedSeat };

    const rawName = entry.display_name ?? entry.displayName ?? entry.short_name ?? entry.shortName;
    const displayName =
      typeof rawName === 'string' && rawName.trim().length > 0 ? rawName.trim() : slug;

    const rawDept = entry.department_name ?? entry.departmentName;
    const departmentName =
      typeof rawDept === 'string' && rawDept.trim().length > 0 ? rawDept.trim() : 'VN AI Office';

    const isTeamLead =
      slug === 'ceo' ||
      slug === 'chief-of-staff' ||
      Boolean(entry.is_department_head ?? entry.isDepartmentHead);

    const palette = visualProfile.avatar2dId % 6;
    const repeat = Math.floor(visualProfile.avatar2dId / 6);

    return {
      slug,
      displayName,
      departmentName,
      isTeamLead,
      palette,
      repeat,
      seatId: assignedSeat,
      visualProfile,
      orderIndex: idx,
    };
  });

  // 4. Determine removals vs unchanged keeps
  const incomingSlugs = new Set(resolvedPlans.map((p) => p.slug));
  const idsToRemove: number[] = [];
  const keptSlugs = new Set<string>();

  if (replaceAll) {
    for (const existing of allExistingVirtual) {
      idsToRemove.push(existing.id);
    }
  } else {
    for (const existing of allExistingVirtual) {
      const slugKey = (
        existing.roleSlug ?? existing.sessionId.slice(VN_STAFF_SESSION_PREFIX.length)
      ).toLowerCase();
      if (!incomingSlugs.has(slugKey)) {
        idsToRemove.push(existing.id);
        continue;
      }
      const plan = resolvedPlans.find((p) => p.slug === slugKey);
      if (!plan) {
        idsToRemove.push(existing.id);
        continue;
      }
      const unchanged =
        existing.agentName === plan.displayName &&
        existing.directoryName === plan.departmentName &&
        Boolean(existing.isTeamLead) === plan.isTeamLead &&
        existing.seatId === plan.seatId &&
        existing.palette === plan.palette &&
        existing.repeat === plan.repeat &&
        existing.roleSlug === plan.slug &&
        visualProfilesEqual(existing.visualProfile, plan.visualProfile);

      if (unchanged) {
        keptSlugs.add(slugKey);
      } else {
        idsToRemove.push(existing.id);
      }
    }
  }

  // 5. Execute removals first so freed IDs/seats never overlap additions
  const removedIds: number[] = [];
  for (const id of idsToRemove) {
    if (store.delete(id)) {
      removedIds.push(id);
      // When no custom broadcastFn is supplied, store.delete() already emitted
      // `agentRemoved`, which httpServer.ts forwards as `{ type: 'agentClosed', id }`.
      if (broadcastFn) {
        broadcastFn({ type: 'agentClosed', id });
      }
    }
  }

  // 6. Create added/replaced virtual agents
  const addedIds: number[] = [];
  const seatAssignments: Record<string, string> = {};
  const activeSlugs: string[] = [];
  const syncedRosterSummary: Array<Record<string, unknown>> = [];

  const demoActive = process.env['AI_OFFICE_DEMO_ACTIVE'] === '1';
  for (const plan of resolvedPlans) {
    activeSlugs.push(plan.slug);
    seatAssignments[plan.slug] = plan.seatId;

    if (keptSlugs.has(plan.slug)) {
      const existing = existingVirtualBySlug.get(plan.slug)!;
      syncedRosterSummary.push({
        id: existing.id,
        roleSlug: existing.roleSlug,
        agentName: existing.agentName,
        directoryName: existing.directoryName,
        isTeamLead: existing.isTeamLead,
        seatId: existing.seatId,
        palette: existing.palette,
        repeat: existing.repeat,
        visualProfile: existing.visualProfile,
      });
      continue;
    }

    const id = allocateNextAgentId(store);
    const agentsRoot = path.resolve(workspaceRoot, 'agents');
    const deptDir = path.resolve(agentsRoot, plan.slug);
    const rel = path.relative(agentsRoot, deptDir);
    if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) {
      throw new Error(`Invalid agent slug path resolution: ${plan.slug}`);
    }
    const agent = createAgentState({
      id,
      sessionId: `${VN_STAFF_SESSION_PREFIX}${plan.slug}`,
      projectDir: deptDir,
      jsonlFile: path.join(deptDir, `${plan.slug}.jsonl`),
      isExternal: false,
      hooksOnly: true,
      turnActive: demoActive ? plan.orderIndex < 4 || plan.isTeamLead : false,
      directoryName: plan.departmentName,
      teamName: plan.isTeamLead ? 'VN AI Office' : undefined,
      agentName: plan.displayName,
      isTeamLead: plan.isTeamLead,
      leadAgentId: undefined,
      palette: plan.palette,
      repeat: plan.repeat,
      seatId: plan.seatId,
      roleSlug: plan.slug,
      visualProfile: plan.visualProfile,
      contextTokens: demoActive ? 18_500 + id * 3_200 : 0,
      maxContextTokens: 200_000,
      contextReported: demoActive,
    });

    store.set(id, agent);
    addedIds.push(id);

    // When no custom broadcastFn is supplied, store.set() already emitted `agentAdded`,
    // which httpServer.ts forwards as `agentCreatedMessage(id, agent)`.
    if (broadcastFn) {
      broadcastFn(agentCreatedMessage(id, agent));
    }
    emit({
      type: 'agentTeamInfo',
      id,
      teamName: agent.teamName,
      agentName: agent.agentName,
      isTeamLead: agent.isTeamLead,
    });

    syncedRosterSummary.push({
      id: agent.id,
      roleSlug: agent.roleSlug,
      agentName: agent.agentName,
      directoryName: agent.directoryName,
      isTeamLead: agent.isTeamLead,
      seatId: agent.seatId,
      palette: agent.palette,
      repeat: agent.repeat,
      visualProfile: agent.visualProfile,
    });
  }

  emit({
    type: 'vnRosterSynced',
    count: activeSlugs.length,
    rosterPreset: meta?.rosterPreset,
    action: meta?.action ?? 'sync',
    slug: meta?.slug ?? null,
    activeSlugs,
    seatAssignments,
    roster: syncedRosterSummary,
  });

  return {
    count: activeSlugs.length,
    activeSlugs,
    seatAssignments,
    removedIds,
    addedIds,
  };
}

interface PythonRosterFetchResult {
  ok: boolean;
  roster?: PythonRosterEntry[];
  rosterPreset?: string;
  error?: string;
}

async function fetchActiveRosterFromPython(
  pythonBaseUrl: string,
): Promise<PythonRosterFetchResult> {
  const normalizedBase = pythonBaseUrl.replace(/\/+$/, '');
  try {
    const response = await fetch(`${normalizedBase}/api/v4/roster?active_only=true`, {
      signal: AbortSignal.timeout(1500),
    });
    if (!response.ok) {
      return { ok: false, error: `Python Core responded with HTTP ${response.status}` };
    }
    const payload = (await response.json()) as {
      ok?: unknown;
      roster_preset?: unknown;
      roster?: unknown;
    };
    if (
      !payload ||
      payload.ok === false ||
      !Array.isArray(payload.roster) ||
      payload.roster.length === 0
    ) {
      return { ok: false, error: 'Python Core returned an empty or invalid roster payload' };
    }
    return {
      ok: true,
      roster: payload.roster as PythonRosterEntry[],
      rosterPreset: typeof payload.roster_preset === 'string' ? payload.roster_preset : undefined,
    };
  } catch (err) {
    return {
      ok: false,
      error: err instanceof Error ? err.message : String(err),
    };
  }
}

/**
 * Fetch the active modular roster from Python Core (`GET /api/v4/roster?active_only=true`)
 * with a short 1500ms timeout so standalone startup never hangs. Falls back cleanly to
 * `seedNineEliteStaffIfEmpty` when Python Core is unreachable or returns an empty roster.
 */
export async function syncActiveRosterFromPython(
  store: AgentStateStore,
  workspaceRoot: string,
  pythonBaseUrl = process.env['AI_OFFICE_PYTHON_URL'] ?? 'http://127.0.0.1:8080',
  broadcastFn?: (message: Record<string, unknown>) => void,
  meta?: RosterSyncMetadata,
): Promise<number> {
  if (process.env['AI_OFFICE_SEED_ROSTER'] === '0') {
    return 0;
  }

  const fetched = await fetchActiveRosterFromPython(pythonBaseUrl);
  if (fetched.ok && fetched.roster) {
    const result = applyRosterSnapshotToStore(store, workspaceRoot, fetched.roster, broadcastFn, {
      rosterPreset: meta?.rosterPreset ?? fetched.rosterPreset,
      action: meta?.action ?? 'boot_sync',
      slug: meta?.slug ?? null,
      replaceAll: meta?.replaceAll,
    });
    return result.count;
  }

  return seedNineEliteStaffIfEmpty(store, workspaceRoot);
}

const LEGACY_TO_CANONICAL_ROLE_SLUG: Readonly<Record<string, string>> = {
  'chief-of-staff': 'ceo',
  'market-researcher': 'nghien-cuu',
  'content-studio-writer': 'content',
  'creative-media-producer': 'media',
  'ads-growth-optimizer': 'facebook-ads',
  'offer-sales-copywriter': 'san-pham-dao-tao',
  'sales-cskh-specialist': 'sale-cskh',
  'finance-roi-auditor': 'so-lieu',
  'tech-payment-guardian': 'tech',
};

const CANONICAL_TO_LEGACY_ROLE_SLUG: Readonly<Record<string, string>> = Object.fromEntries(
  Object.entries(LEGACY_TO_CANONICAL_ROLE_SLUG).map(([legacy, canonical]) => [canonical, legacy]),
);

/**
 * Resolve a choreography `from_slug` / `to_slug` (canonical v5 slug or legacy v4.1 alias)
 * to the live monotonic agent ID currently registered in `store`.
 */
export function resolveLiveAgentIdBySlug(store: AgentStateStore, rawSlug: unknown): number | null {
  if (typeof rawSlug !== 'string') {
    return null;
  }
  const clean = rawSlug.trim().toLowerCase();
  if (!clean) {
    return null;
  }
  const alias = LEGACY_TO_CANONICAL_ROLE_SLUG[clean] ?? CANONICAL_TO_LEGACY_ROLE_SLUG[clean];

  let aliasMatch: number | null = null;
  for (const agent of store.values()) {
    const agentSlug = (
      agent.roleSlug ??
      (agent.sessionId.startsWith(VN_STAFF_SESSION_PREFIX)
        ? agent.sessionId.slice(VN_STAFF_SESSION_PREFIX.length)
        : '')
    )
      .trim()
      .toLowerCase();
    if (!agentSlug) {
      continue;
    }
    if (agentSlug === clean) {
      return agent.id;
    }
    if (alias && agentSlug === alias && aliasMatch === null) {
      aliasMatch = agent.id;
    }
  }
  return aliasMatch;
}

const PROXIED_PREFIXES = [
  '/api/v4/',
  // v5: web ↔ Claude Desktop Trực ban bridge + Claude-led onboarding interview (docs/21).
  '/api/v5/',
  // v6: phiếu việc kiểu Paperclip (GET/POST/PATCH).
  '/api/v6/',
  '/api/overview',
  '/api/decisions',
  '/api/memory/',
  '/api/qa/',
  '/api/coaching/',
  '/api/security/',
  '/api/sales/',
] as const;

function isProxiedPath(url: string): boolean {
  return PROXIED_PREFIXES.some((prefix) => url === prefix || url.startsWith(prefix));
}

function resolveDefaultBridgeAllowedHosts(): ReadonlySet<string> {
  const extra: string[] = [];
  const rawList = process.env['AI_OFFICE_ALLOWED_HOSTS'];
  if (rawList) {
    for (const part of rawList.split(/[,\s]+/)) {
      const trimmed = part.trim();
      if (trimmed) extra.push(trimmed);
    }
  }
  const cfHost = process.env['CLOUDFLARE_TUNNEL_HOSTNAME']?.trim();
  if (cfHost) {
    const cleanCf = cfHost
      .replace(/^https?:\/\//i, '')
      .split('/')[0]
      ?.trim();
    if (cleanCf) extra.push(cleanCf);
  }
  return privilegedHostnames('127.0.0.1', extra);
}

function verifyBridgeHttpPrivilege(
  request: FastifyRequest,
  rawUrl: string,
  serverToken: string,
  allowedHostnames: ReadonlySet<string>,
): { ok: true } | { ok: false; status: number; error: string } {
  const pathname = rawUrl.split('?', 1)[0] ?? '';
  // SePay bank transfer webhook carries its own SEPAY_WEBHOOK_API_KEY / HMAC verified by Python Core
  if (
    request.method === 'POST' &&
    (pathname === '/api/v4/sepay/webhook' || pathname === '/api/v4/webhooks/sepay')
  ) {
    return { ok: true };
  }

  const strictAuth = process.env['AI_OFFICE_STRICT_AUTH'] === '1';
  const requiresPrivilege = strictAuth || !isDirectLoopbackRequest(request);
  if (!requiresPrivilege) {
    return { ok: true };
  }

  if (!isHostnameAllowed(normalizeHostname(request.headers.host), allowedHostnames)) {
    return {
      ok: false,
      status: 403,
      error: 'Untrusted Host header: add domain to --allowed-host or AI_OFFICE_ALLOWED_HOSTS',
    };
  }
  if (!isAllowedWebSocketOrigin(request.headers.origin, request.headers.host)) {
    return { ok: false, status: 403, error: 'Cross-origin API request forbidden' };
  }
  if (
    !bearerTokenValid(request.headers.authorization, serverToken) &&
    !cookieTokenValid(request.headers.cookie, serverToken) &&
    !standaloneTokenValid(rawUrl, serverToken)
  ) {
    return {
      ok: false,
      status: 401,
      error: 'Unauthorized: open the tokenized CEO URL (?token=...) first',
    };
  }
  return { ok: true };
}

/** Header the Python core demands on owner-action endpoints (approvals): only the owner's own click may carry it. */
const OWNER_HEADER = 'x-vanphong-chu';

function isTokenParam(part: string): boolean {
  const key = part.split('=', 1)[0] ?? '';
  try {
    return decodeURIComponent(key.replace(/\+/g, ' ')) === 'token';
  } catch {
    return key === 'token';
  }
}

/** `rawUrl` without any `token` query parameter (other parameters and their order are kept). */
function stripTokenQuery(rawUrl: string): string {
  const q = rawUrl.indexOf('?');
  if (q === -1) return rawUrl;
  const kept = rawUrl
    .slice(q + 1)
    .split('&')
    .filter((part) => part !== '' && !isTokenParam(part));
  return kept.length > 0 ? `${rawUrl.slice(0, q)}?${kept.join('&')}` : rawUrl.slice(0, q);
}

/**
 * Does THIS request prove the owner's token (bearer, `pa_session` cookie or `?token=`)? Being a loopback peer is
 * never enough: an AI shell's curl to 127.0.0.1:3100 is loopback too, so `verifyBridgeHttpPrivilege`'s bare-loopback
 * pass is deliberately NOT reused here.
 */
function requestProvesOwner(
  request: FastifyRequest,
  rawUrl: string,
  serverToken: string,
  allowedHostnames: ReadonlySet<string>,
): boolean {
  if (!serverToken) return false;
  if (!isHostnameAllowed(normalizeHostname(request.headers.host), allowedHostnames)) return false;
  if (!isAllowedWebSocketOrigin(request.headers.origin, request.headers.host)) return false;
  return (
    bearerTokenValid(request.headers.authorization, serverToken) ||
    cookieTokenValid(request.headers.cookie, serverToken) ||
    standaloneTokenValid(rawUrl, serverToken)
  );
}

export function registerVnOfficeBridgeRoutes(
  app: FastifyInstance,
  store: AgentStateStore,
  serverToken: string,
  options?: VnOfficeBridgeOptions,
): void {
  const pythonBaseUrl = (
    options?.pythonBaseUrl ??
    process.env['AI_OFFICE_PYTHON_URL'] ??
    'http://127.0.0.1:8080'
  ).replace(/\/+$/, '');
  const workspaceRoot = options?.workspaceRoot ?? process.cwd();
  const effectiveAllowedHosts = options?.allowedHostnames ?? resolveDefaultBridgeAllowedHosts();

  // 1. One-time URL token -> HttpOnly session cookie exchange for VPS browsers
  app.post('/api/auth/session-cookie', async (request: FastifyRequest, reply: FastifyReply) => {
    if (!isHostnameAllowed(normalizeHostname(request.headers.host), effectiveAllowedHosts)) {
      reply.code(403).send({ ok: false, error: 'Untrusted Host header' });
      return;
    }
    if (!isAllowedWebSocketOrigin(request.headers.origin, request.headers.host)) {
      reply.code(403).send({ ok: false, error: 'Cross-origin session exchange forbidden' });
      return;
    }
    const body = (request.body ?? {}) as { token?: string };
    const provided = typeof body.token === 'string' ? body.token : '';
    if (!provided || !serverToken || !timingSafeStringEqual(provided, serverToken)) {
      reply.code(401).send({ ok: false, error: 'Invalid server token' });
      return;
    }
    const isHttps = request.headers['x-forwarded-proto'] === 'https';
    const cookieAttrs = [
      `pa_session=${encodeURIComponent(serverToken)}`,
      'Path=/',
      'HttpOnly',
      'SameSite=Lax',
      'Max-Age=2592000',
      ...(isHttps ? ['Secure'] : []),
    ];
    reply.header('Set-Cookie', cookieAttrs.join('; '));
    reply.send({ ok: true });
  });

  // 2. Loopback-only 0-Token Choreography Receiver from Python FastAPI Core
  app.post('/api/internal/choreography', async (request: FastifyRequest, reply: FastifyReply) => {
    if (!isDirectLoopbackRequest(request)) {
      reply.code(403).send({ ok: false, error: 'Loopback only' });
      return;
    }
    const rawEvent = (request.body ?? {}) as Record<string, unknown>;
    const resolvedEvent: Record<string, unknown> = { ...rawEvent };
    const fromSlugCandidate = rawEvent['from_slug'] ?? rawEvent['from'];
    const toSlugCandidate = rawEvent['to_slug'] ?? rawEvent['to'];
    const liveFromId = resolveLiveAgentIdBySlug(store, fromSlugCandidate);
    const liveToId = resolveLiveAgentIdBySlug(store, toSlugCandidate);
    if (liveFromId !== null) {
      resolvedEvent['from_agent_id'] = liveFromId;
    }
    if (liveToId !== null) {
      resolvedEvent['to_agent_id'] = liveToId;
    }
    store.broadcast({
      type: 'vnChoreography',
      event: resolvedEvent,
    });
    reply.send({
      ok: true,
      from_agent_id: resolvedEvent['from_agent_id'] ?? null,
      to_agent_id: resolvedEvent['to_agent_id'] ?? null,
    });
  });

  // 3. Loopback-only Dynamic Active Roster Sync Receiver from Python FastAPI Core
  app.post('/api/internal/roster-sync', async (request: FastifyRequest, reply: FastifyReply) => {
    if (!isDirectLoopbackRequest(request)) {
      reply.code(403).send({ ok: false, error: 'Loopback only' });
      return;
    }
    const body = (request.body ?? {}) as {
      roster?: unknown;
      roster_preset?: unknown;
      rosterPreset?: unknown;
      action?: unknown;
      slug?: unknown;
      replace_all?: unknown;
      replaceAll?: unknown;
    };
    const rosterPreset =
      typeof body.roster_preset === 'string'
        ? body.roster_preset
        : typeof body.rosterPreset === 'string'
          ? body.rosterPreset
          : undefined;
    const action = typeof body.action === 'string' ? body.action : 'sync';
    const slug = typeof body.slug === 'string' ? body.slug : null;
    const replaceAll = body.replaceAll === true || body.replace_all === true;

    if (Array.isArray(body.roster)) {
      for (const entry of body.roster as unknown[]) {
        if (!entry || typeof entry !== 'object') {
          continue;
        }
        const candidate = entry as { slug?: unknown; active?: unknown };
        if (candidate.active === false) {
          continue;
        }
        if (typeof candidate.slug === 'string') {
          const normalizedSlug = candidate.slug.trim().toLowerCase();
          if (!VALID_ROLE_SLUG_RE.test(normalizedSlug)) {
            reply.code(400).send({
              ok: false,
              error: `Invalid role slug: ${candidate.slug}`,
            });
            return;
          }
        }
      }

      const result = applyRosterSnapshotToStore(
        store,
        workspaceRoot,
        body.roster as PythonRosterEntry[],
        undefined,
        { rosterPreset, action, slug, replaceAll },
      );
      reply.send({
        ok: true,
        count: result.count,
        activeSlugs: result.activeSlugs,
        seatAssignments: result.seatAssignments,
      });
      return;
    }

    if (process.env['AI_OFFICE_SEED_ROSTER'] === '0') {
      reply.send({
        ok: true,
        count: 0,
        activeSlugs: [],
        seatAssignments: {},
      });
      return;
    }

    const fetched = await fetchActiveRosterFromPython(pythonBaseUrl);
    if (!fetched.ok || !fetched.roster) {
      reply.code(502).send({
        ok: false,
        error: fetched.error ?? 'Failed to pull active roster from Python Core',
      });
      return;
    }

    const result = applyRosterSnapshotToStore(store, workspaceRoot, fetched.roster, undefined, {
      rosterPreset: rosterPreset ?? fetched.rosterPreset,
      action,
      slug,
      replaceAll,
    });
    reply.send({
      ok: true,
      count: result.count,
      activeSlugs: result.activeSlugs,
      seatAssignments: result.seatAssignments,
    });
  });

  // 3b. Loopback-only AskUserQuestion Sync Receiver (Claude Desktop App -> Web CRM)
  app.post('/api/internal/questions-sync', async (request: FastifyRequest, reply: FastifyReply) => {
    if (!isDirectLoopbackRequest(request)) {
      reply.code(403).send({ ok: false, error: 'Loopback only' });
      return;
    }
    const body = (request.body ?? {}) as {
      event?: unknown;
      question?: Record<string, unknown>;
    };
    const eventKind = body.event === 'resolved' ? 'resolved' : 'pending';
    const questionObj = body.question && typeof body.question === 'object' ? body.question : {};
    const liveAgentId = resolveLiveAgentIdBySlug(store, questionObj['role_slug']);
    store.broadcast({
      type: 'vnQuestionSync',
      event: eventKind,
      question: questionObj,
      agentId: liveAgentId,
    });
    reply.send({ ok: true, agentId: liveAgentId });
  });

  const proxyAssetGet = async (request: FastifyRequest, reply: FastifyReply): Promise<void> => {
    const rawUrl = request.raw.url ?? request.url;
    if (rawUrl.includes('..')) {
      reply.code(400).send({ ok: false, error: 'Invalid asset path' });
      return;
    }
    try {
      // Same rule as the API proxy: `?token=` (the owner's approval key) never reaches the core's access log.
      const upstream = await fetch(`${pythonBaseUrl}${stripTokenQuery(rawUrl)}`, { method: 'GET' });
      const rawBuf = Buffer.from(await upstream.arrayBuffer());
      const upstreamCt = upstream.headers.get('content-type') ?? 'application/octet-stream';
      reply.code(upstream.status).header('content-type', upstreamCt).send(rawBuf);
    } catch (err) {
      reply.code(502).send({
        ok: false,
        error: 'Python AI Office Core (:8080) asset unavailable',
        detail: err instanceof Error ? err.message : String(err),
      });
    }
  };

  // Proxy only BeVietnamPro-* from Python Core so @fastify/static serves FSPixelSansUnicode-Regular.ttf
  app.get('/fonts/BeVietnamPro*', proxyAssetGet);
  app.get('/media/*', async (request: FastifyRequest, reply: FastifyReply) => {
    const rawUrl = request.raw.url ?? request.url;
    const authCheck = verifyBridgeHttpPrivilege(
      request,
      rawUrl,
      serverToken,
      effectiveAllowedHosts,
    );
    if (!authCheck.ok) {
      reply.code(authCheck.status).send({ ok: false, error: authCheck.error });
      return;
    }
    await proxyAssetGet(request, reply);
  });

  // 4. Seamless Reverse Proxy for `/api/v4/*` and `/api/*` Python Core routes
  // Encapsulated with a raw Buffer parser so byte-exact payloads (e.g. SePay HMAC `x-sepay-signature`) are preserved.
  app.register(async (proxyScope) => {
    proxyScope.removeAllContentTypeParsers();
    proxyScope.addContentTypeParser(
      '*',
      { parseAs: 'buffer' },
      (_req: FastifyRequest, body: Buffer, done: (err: Error | null, value?: Buffer) => void) => {
        done(null, body);
      },
    );

    const chuyenTiep = async (request: FastifyRequest, reply: FastifyReply) => {
      const rawUrl = request.raw.url ?? request.url;
      if (!isProxiedPath(rawUrl)) {
        reply.code(404).send({ ok: false, error: 'Unknown API endpoint' });
        return;
      }
      const authCheck = verifyBridgeHttpPrivilege(
        request,
        rawUrl,
        serverToken,
        effectiveAllowedHosts,
      );
      if (!authCheck.ok) {
        reply.code(authCheck.status).send({ ok: false, error: authCheck.error });
        return;
      }
      // The owner token is now the approval key: never forward `?token=` (the core's access log is AI-readable).
      const targetUrl = `${pythonBaseUrl}${stripTokenQuery(rawUrl)}`;
      try {
        const headers: Record<string, string> = {};
        const ct = request.headers['content-type'];
        if (typeof ct === 'string') {
          headers['content-type'] = ct;
        }
        const auth = request.headers['authorization'];
        if (typeof auth === 'string') {
          headers['authorization'] = auth;
        }
        const sepaySig = request.headers['x-sepay-signature'];
        if (typeof sepaySig === 'string') {
          headers['x-sepay-signature'] = sepaySig;
        }
        // Owner header: never copied from the client (it is simply not in the allowlist above); added only
        // when this request itself proves the owner's token.
        const ownerProven = requestProvesOwner(request, rawUrl, serverToken, effectiveAllowedHosts);
        if (ownerProven) {
          headers[OWNER_HEADER] = serverToken;
        }
        // Video playback (/api/v5/video/tep): Safari on iPhone plays MP4 only through range requests.
        const range = request.headers['range'];
        if (typeof range === 'string') {
          headers['range'] = range;
        }

        // SSE resume: the browser's EventSource sends Last-Event-ID on reconnect.
        const lastEventId = request.headers['last-event-id'];
        if (typeof lastEventId === 'string') {
          headers['last-event-id'] = lastEventId;
        }

        const hasBody = request.method !== 'GET' && request.method !== 'HEAD';
        let bodyPayload: BodyInit | undefined;
        // The exact bytes `fetch` sends upstream (a string goes out as UTF-8): what the ads signature covers.
        let sentBytes: Buffer = Buffer.alloc(0);
        if (hasBody && request.body !== undefined && request.body !== null) {
          if (Buffer.isBuffer(request.body)) {
            bodyPayload = request.body.length > 0 ? new Uint8Array(request.body) : undefined;
            sentBytes = request.body;
          } else if (typeof request.body === 'string') {
            bodyPayload = request.body;
            sentBytes = Buffer.from(request.body, 'utf8');
          } else {
            const json = JSON.stringify(request.body);
            bodyPayload = json;
            sentBytes = Buffer.from(json, 'utf8');
          }
        }

        // Ads approvals (POST /api/v5/qc/*): the core also demands the owner's signature over the exact bytes sent
        // on (`X-VanPhong-Ky`, see kyQuangCao.ts). Only for a request that proved the owner's token above; a
        // client-sent signature never passes (not in the header allowlist). No key: forwarded unsigned, core 401s.
        if (ownerProven) {
          const ky = kyYeuCauQuangCao(request.method, rawUrl, sentBytes);
          if (ky) {
            headers[KY_HEADER] = ky;
          }
        }

        // Release the upstream only when the client is really gone: the response socket closed before the
        // response finished. (`request.raw` 'close' fires once a request body is read, so it is not used.)
        const upstreamAbort = new AbortController();
        reply.raw.on('close', () => {
          if (!reply.raw.writableFinished) upstreamAbort.abort();
        });
        const upstream = await fetch(targetUrl, {
          method: request.method,
          headers,
          body: bodyPayload,
          signal: upstreamAbort.signal,
        });
        const upstreamCt =
          upstream.headers.get('content-type') ?? 'application/json; charset=utf-8';
        if (upstreamCt.toLowerCase().startsWith('text/event-stream') && upstream.body) {
          reply.hijack();
          const raw = reply.raw;
          const reader = upstream.body.getReader();
          try {
            raw.writeHead(upstream.status, {
              'content-type': upstreamCt,
              'cache-control': 'no-cache',
              'x-accel-buffering': 'no',
              connection: 'keep-alive',
            });
            raw.flushHeaders();
            for (;;) {
              const { done, value } = await reader.read();
              if (done || raw.destroyed) break;
              if (!raw.write(value)) {
                await new Promise<void>((resolve) => {
                  const finish = (): void => {
                    raw.off('drain', finish);
                    raw.off('close', finish);
                    resolve();
                  };
                  raw.once('drain', finish);
                  raw.once('close', finish);
                });
              }
            }
          } catch {
            // upstream dropped or the browser left: just end below
          } finally {
            upstreamAbort.abort();
            if (!raw.writableEnded) raw.end();
          }
          return;
        }
        const respBuf = Buffer.from(await upstream.arrayBuffer());
        const disp = upstream.headers.get('content-disposition');
        let rep = reply.code(upstream.status).header('content-type', upstreamCt);
        if (disp) {
          rep = rep.header('content-disposition', disp);
        }
        for (const name of ['content-range', 'accept-ranges']) {
          const value = upstream.headers.get(name);
          if (value) {
            rep = rep.header(name, value);
          }
        }
        rep.send(respBuf);
      } catch (err) {
        reply.code(502).send({
          ok: false,
          error: 'Python AI Office Core (:8080) unavailable',
          detail: err instanceof Error ? err.message : String(err),
        });
      }
    };

    // Ảnh của chủ shop nặng hơn nhiều so với giới hạn chung (64 KB) nên đường này có giới hạn riêng.
    // Người lạ bị chặn trước khi máy chủ nhận cả thân yêu cầu.
    for (const url of ['/api/v5/chu/anh', '/api/v6/thu-vien/anh']) {
      proxyScope.route({
        method: 'POST',
        url,
        bodyLimit: MAX_OWNER_PHOTOS_BODY_SIZE,
        onRequest: async (request: FastifyRequest, reply: FastifyReply) => {
          const authCheck = verifyBridgeHttpPrivilege(
            request,
            request.raw.url ?? request.url,
            serverToken,
            effectiveAllowedHosts,
          );
          if (!authCheck.ok) {
            return reply.code(authCheck.status).send({ ok: false, error: authCheck.error });
          }
        },
        handler: chuyenTiep,
      });
    }
    proxyScope.route({
      method: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
      url: '/api/*',
      handler: chuyenTiep,
    });
  });
}
