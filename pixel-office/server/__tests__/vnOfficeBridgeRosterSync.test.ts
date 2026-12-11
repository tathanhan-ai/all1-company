import * as fs from 'node:fs';
import * as http from 'node:http';
import * as os from 'node:os';
import * as path from 'node:path';

import Fastify from 'fastify';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { WebSocket } from 'ws';

import { agentCreatedMessage } from '../src/agentMessages.js';
import { createAgentState } from '../src/agentState.js';
import { AgentStateStore } from '../src/agentStateStore.js';
import { handleClientMessage } from '../src/clientMessageHandler.js';
import { FileStateAdapter } from '../src/fileStateAdapter.js';
import { createHttpServer } from '../src/httpServer.js';
import {
  ALL_16_SEAT_UIDS,
  applyRosterSnapshotToStore,
  normalizePythonVisualProfile,
  type PythonRosterEntry,
  registerVnOfficeBridgeRoutes,
  syncActiveRosterFromPython,
} from '../src/vnOfficeBridge.js';

/* eslint-disable pixel-agents/no-inline-colors -- Python roster test fixtures carry hex accent color strings */
const SIX_CORE_PY_PAYLOAD: PythonRosterEntry[] = [
  {
    slug: 'ceo',
    legacy_alias: 'chief-of-staff',
    display_name: '01. CEO / Trợ Lý Điều Hành',
    tier: 'core',
    department_name: 'Ban Điều Hành',
    is_department_head: true,
    active: true,
    visual_profile: {
      avatar_2d_id: 0,
      glb_file: 'character-male-d.glb',
      outfit_tint_hex: null,
      accessory_preset: 'ceo-lead',
      accent_color: '#eab308',
      seat_uid: 'seat-staff-01',
    },
  },
  {
    slug: 'leader',
    legacy_alias: null,
    display_name: '02. Trưởng Phòng Chiến Lược',
    tier: 'core',
    department_name: 'Chiến lược & Nội dung',
    is_department_head: true,
    active: true,
    visual_profile: {
      avatar_2d_id: 9,
      glb_file: 'character-female-a.glb',
      outfit_tint_hex: null,
      accessory_preset: 'leader-strategist',
      accent_color: '#a855f7',
      seat_uid: 'seat-module-10',
    },
  },
  {
    slug: 'nghien-cuu',
    legacy_alias: 'market-researcher',
    display_name: '03. Nghiên Cứu Thị Trường',
    tier: 'core',
    department_name: 'Chiến lược & Nội dung',
    is_department_head: false,
    active: true,
    visual_profile: {
      avatar_2d_id: 1,
      glb_file: 'character-male-e.glb',
      outfit_tint_hex: null,
      accessory_preset: 'researcher',
      accent_color: '#3b82f6',
      seat_uid: 'seat-staff-02',
    },
  },
  {
    slug: 'content',
    legacy_alias: 'content-studio-writer',
    display_name: '04. Content & Kịch Bản',
    tier: 'core',
    department_name: 'Chiến lược & Nội dung',
    is_department_head: false,
    active: true,
    visual_profile: {
      avatar_2d_id: 2,
      glb_file: 'character-female-c.glb',
      outfit_tint_hex: null,
      accessory_preset: 'content-writer',
      accent_color: '#e57c66',
      seat_uid: 'seat-staff-03',
    },
  },
  {
    slug: 'media',
    legacy_alias: 'creative-media-producer',
    display_name: '05. Thiết Kế & Media',
    tier: 'core',
    department_name: 'Hình ảnh & Video',
    is_department_head: true,
    active: true,
    visual_profile: {
      avatar_2d_id: 3,
      glb_file: 'character-female-b.glb',
      outfit_tint_hex: null,
      accessory_preset: 'media-designer',
      accent_color: '#c84b6b',
      seat_uid: 'seat-staff-04',
    },
  },
  {
    slug: 'social',
    legacy_alias: null,
    display_name: '06. Chăm Sóc Mạng Xã Hội',
    tier: 'core',
    department_name: 'Chiến lược & Nội dung',
    is_department_head: false,
    active: true,
    visual_profile: {
      avatar_2d_id: 10,
      glb_file: 'character-male-b.glb',
      outfit_tint_hex: null,
      accessory_preset: 'social-channel',
      accent_color: '#14b8a6',
      seat_uid: 'seat-module-11',
    },
  },
];

const WEB_SEO_PY_PAYLOAD: PythonRosterEntry = {
  slug: 'web-seo',
  legacy_alias: null,
  display_name: '15. Web & SEO Địa Phương',
  tier: 'module',
  department_name: 'Kỹ thuật',
  is_department_head: false,
  active: true,
  visual_profile: {
    avatar_2d_id: 14,
    glb_file: 'character-male-e.glb',
    outfit_tint_hex: '#06B6D4',
    accessory_preset: 'web-seo',
    accent_color: '#06b6d4',
    seat_uid: 'seat-module-15',
  },
};

function buildSixteenCanonicalPayload(): PythonRosterEntry[] {
  const extraTen: PythonRosterEntry[] = [
    {
      slug: 'seeding',
      display_name: '07. Seeding & Cộng Đồng',
      department_name: 'Chiến lược & Nội dung',
      visual_profile: {
        avatar_2d_id: 11,
        glb_file: 'character-male-c.glb',
        outfit_tint_hex: null,
        accessory_preset: 'seeding-community',
        accent_color: '#84cc16',
        seat_uid: 'seat-module-12',
      },
    },
    {
      slug: 'facebook-ads',
      display_name: '08. Quảng Cáo Facebook',
      department_name: 'Quảng cáo & Số liệu',
      visual_profile: {
        avatar_2d_id: 4,
        glb_file: 'character-male-f.glb',
        outfit_tint_hex: null,
        accessory_preset: 'facebook-ads',
        accent_color: '#2563eb',
        seat_uid: 'seat-staff-05',
      },
    },
    {
      slug: 'tiktok-ads',
      display_name: '09. Quảng Cáo TikTok',
      department_name: 'Quảng cáo & Số liệu',
      visual_profile: {
        avatar_2d_id: 12,
        glb_file: 'character-female-b.glb',
        outfit_tint_hex: 0xec4899,
        accessory_preset: 'tiktok-ads',
        accent_color: '#ec4899',
        seat_uid: 'seat-module-13',
      },
    },
    {
      slug: 'google-ads',
      display_name: '10. Quảng Cáo Google',
      department_name: 'Quảng cáo & Số liệu',
      visual_profile: {
        avatar_2d_id: 13,
        glb_file: 'character-male-a.glb',
        outfit_tint_hex: 0x10b981,
        accessory_preset: 'google-ads',
        accent_color: '#10b981',
        seat_uid: 'seat-module-14',
      },
    },
    {
      slug: 'san-pham-dao-tao',
      display_name: '11. Sản Phẩm & Đào Tạo',
      department_name: 'Kinh doanh',
      is_department_head: true,
      visual_profile: {
        avatar_2d_id: 5,
        glb_file: 'character-female-d.glb',
        outfit_tint_hex: null,
        accessory_preset: 'product-offer',
        accent_color: '#f97316',
        seat_uid: 'seat-staff-06',
      },
    },
    {
      slug: 'sale-cskh',
      display_name: '12. Chốt Sale & CSKH',
      department_name: 'Kinh doanh',
      visual_profile: {
        avatar_2d_id: 6,
        glb_file: 'character-female-f.glb',
        outfit_tint_hex: null,
        accessory_preset: 'sales-cskh',
        accent_color: '#ef4444',
        seat_uid: 'seat-staff-07',
      },
    },
    {
      slug: 'so-lieu',
      display_name: '13. Kế Toán & Số Liệu ROI',
      department_name: 'Quảng cáo & Số liệu',
      is_department_head: true,
      visual_profile: {
        avatar_2d_id: 7,
        glb_file: 'character-male-a.glb',
        outfit_tint_hex: null,
        accessory_preset: 'finance-roi',
        accent_color: '#2b6cb0',
        seat_uid: 'seat-staff-08',
      },
    },
    {
      slug: 'tech',
      display_name: '14. Kỹ Thuật & Thanh Toán',
      department_name: 'Kỹ thuật',
      is_department_head: true,
      visual_profile: {
        avatar_2d_id: 8,
        glb_file: 'character-female-e.glb',
        outfit_tint_hex: null,
        accessory_preset: 'tech-guardian',
        accent_color: '#38bdf8',
        seat_uid: 'seat-staff-09',
      },
    },
    WEB_SEO_PY_PAYLOAD,
    {
      slug: 'san-xuat',
      display_name: '16. Sản Xuất Video (MP4)',
      department_name: 'Hình ảnh & Video',
      visual_profile: {
        avatar_2d_id: 15,
        glb_file: 'character-male-d.glb',
        outfit_tint_hex: 0xf59e0b,
        accessory_preset: 'video-producer',
        accent_color: '#f59e0b',
        seat_uid: 'seat-module-16',
      },
    },
  ];
  return [...SIX_CORE_PY_PAYLOAD, ...extraTen];
}
/* eslint-enable pixel-agents/no-inline-colors */

describe('vnOfficeBridge: dynamic active roster sync & visualProfile plumbing', () => {
  let tmpDir: string;
  let store: AgentStateStore;
  let originalSeedEnv: string | undefined;

  beforeEach(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'pxl-roster-sync-'));
    store = new AgentStateStore();
    originalSeedEnv = process.env['AI_OFFICE_SEED_ROSTER'];
    delete process.env['AI_OFFICE_SEED_ROSTER'];
  });

  afterEach(() => {
    if (originalSeedEnv === undefined) {
      delete process.env['AI_OFFICE_SEED_ROSTER'];
    } else {
      process.env['AI_OFFICE_SEED_ROSTER'] = originalSeedEnv;
    }
    store.dispose();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  describe('normalizePythonVisualProfile', () => {
    it('normalizes snake_case and camelCase visual profiles including hex string tints', () => {
      /* eslint-disable pixel-agents/no-inline-colors -- hex fixture strings */
      const fromSnake = normalizePythonVisualProfile(
        {
          avatar_2d_id: 14,
          glb_file: 'character-male-e.glb',
          outfit_tint_hex: '#8B5CF6',
          accessory_preset: 'web-seo',
          accent_color: '#06b6d4',
          seat_uid: 'seat-module-15',
        },
        14,
      );
      expect(fromSnake).toEqual({
        avatar2dId: 14,
        glbFile: 'character-male-e.glb',
        outfitTintHex: 0x8b5cf6,
        accessoryPreset: 'web-seo',
        accentColor: '#06b6d4',
        seatUid: 'seat-module-15',
      });

      const fromPrefixedHex = normalizePythonVisualProfile(
        {
          avatar2dId: 12,
          glbFile: 'character-female-b.glb',
          outfitTintHex: '0xEC4899',
          accessoryPreset: 'tiktok-ads',
          accentColor: '#ec4899',
          seatUid: 'seat-module-13',
        },
        12,
      );
      expect(fromPrefixedHex.outfitTintHex).toBe(0xec4899);
      expect(fromPrefixedHex.seatUid).toBe('seat-module-13');

      const fromNullTint = normalizePythonVisualProfile(
        {
          avatar_2d_id: 0,
          glb_file: 'character-male-d.glb',
          outfit_tint_hex: null,
          accessory_preset: 'ceo-lead',
          accent_color: '#eab308',
          seat_uid: 'seat-staff-01',
        },
        0,
      );
      expect(fromNullTint.outfitTintHex).toBeNull();
      /* eslint-enable pixel-agents/no-inline-colors */

      // Partial/missing payload gets clean defaults and distinct overflow tint for index >= 16
      const partialOverflow = normalizePythonVisualProfile({}, 16);
      expect(partialOverflow.avatar2dId).toBe(16);
      expect(partialOverflow.glbFile).toMatch(/\.glb$/);
      expect(typeof partialOverflow.outfitTintHex).toBe('number');
      expect(partialOverflow.accessoryPreset).toBe('custom-role');
      expect(partialOverflow.accentColor).toMatch(/^#[0-9a-f]{6}$/i);
      expect(partialOverflow.seatUid).toBe('seat-overflow-17');
    });

    it('handles parseOutfitTintHex, glbFile sanitization, accentColor, and undefined-vs-null edge cases', () => {
      /* eslint-disable pixel-agents/no-inline-colors -- hex fixture strings */
      expect(normalizePythonVisualProfile({ outfit_tint_hex: 0 }, 0).outfitTintHex).toBe(0);
      expect(normalizePythonVisualProfile({ outfit_tint_hex: '0x0' }, 0).outfitTintHex).toBe(0);
      expect(normalizePythonVisualProfile({ outfit_tint_hex: '0x6b6d4' }, 0).outfitTintHex).toBe(
        0x6b6d4,
      );
      expect(normalizePythonVisualProfile({ outfit_tint_hex: '0X8B5CF6' }, 0).outfitTintHex).toBe(
        0x8b5cf6,
      );
      expect(normalizePythonVisualProfile({ outfit_tint_hex: '#abc' }, 0).outfitTintHex).toBe(
        0xaabbcc,
      );

      // Non-hex 3-letter English words, floats, and invalid hex lengths must be rejected (null)
      for (const badTint of ['bad', 'ace', 'cab', 'def', 'fee', 123.45, '#12345', -1, 0x1000000]) {
        expect(
          normalizePythonVisualProfile({ outfit_tint_hex: badTint }, 0).outfitTintHex,
        ).toBeNull();
      }

      // Undefined camelCase must fall back to snake_case; explicit null at index >= 16 must stay null
      const camelUndefinedFallback = normalizePythonVisualProfile(
        { outfitTintHex: undefined, outfit_tint_hex: '#06B6D4' },
        16,
      );
      expect(camelUndefinedFallback.outfitTintHex).toBe(0x06b6d4);

      const explicitNullOverflow = normalizePythonVisualProfile({ outfit_tint_hex: null }, 16);
      expect(explicitNullOverflow.outfitTintHex).toBeNull();

      // Path-traversal / non-.glb glb_file falls back cleanly to canonical default GLB
      for (const badGlb of [
        '../../evil.glb',
        'sub/character.glb',
        'sub\\character.glb',
        '..evil.glb',
        'not-a-model.txt',
      ]) {
        const sanitized = normalizePythonVisualProfile({ glb_file: badGlb }, 0);
        expect(sanitized.glbFile).toBe('character-male-d.glb');
      }

      // Invalid accent_color (e.g. 5-digit hex) falls back cleanly to default accent
      const badAccent = normalizePythonVisualProfile({ accent_color: '#12345' }, 0);
      expect(badAccent.accentColor).toBe('#eab308');
      const valid4And8Accent = normalizePythonVisualProfile({ accent_color: '#abcd' }, 0);
      expect(valid4And8Accent.accentColor).toBe('#abcd');
      /* eslint-enable pixel-agents/no-inline-colors */
    });

    it('remaps legacy unbundled GLB filenames and limits DEFAULT_GLB_POOL to verified on-disk bundled GLBs', () => {
      const modelsDir = path.resolve(__dirname, '../../webview-ui/public/assets/models/characters');

      expect(normalizePythonVisualProfile({ glb_file: 'character-female-a.glb' }, 0).glbFile).toBe(
        'character-female-d.glb',
      );
      expect(normalizePythonVisualProfile({ glb_file: 'character-male-b.glb' }, 0).glbFile).toBe(
        'character-male-f.glb',
      );
      expect(normalizePythonVisualProfile({ glb_file: 'character-male-c.glb' }, 0).glbFile).toBe(
        'character-male-e.glb',
      );

      // Unknown or unbundled GLB filenames fall back into DEFAULT_GLB_POOL (existing on disk)
      const unknownGlb = normalizePythonVisualProfile({ glb_file: 'character-unknown-z.glb' }, 3);
      expect(fs.existsSync(path.join(modelsDir, unknownGlb.glbFile))).toBe(true);

      // Subagent robot GLB is preserved
      expect(normalizePythonVisualProfile({ glb_file: 'character-robot.glb' }, 0).glbFile).toBe(
        'character-robot.glb',
      );

      // All fallback pool entries for indices 0..25 resolve to verified on-disk .glb files
      for (let i = 0; i < 26; i++) {
        const normalized = normalizePythonVisualProfile({}, i);
        expect(
          fs.existsSync(path.join(modelsDir, normalized.glbFile)),
          `Missing on-disk bundled GLB for fallback index ${i}: ${normalized.glbFile}`,
        ).toBe(true);
      }
    });
  });

  describe('POST /api/internal/roster-sync', () => {
    it('roster-sync replaces active agents cleanly on company switch and normalizes snake_case visual_profile', async () => {
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });
      const broadcasts: Array<Record<string, unknown>> = [];
      const added: number[] = [];
      const removed: number[] = [];
      store.on('broadcast', (m) => broadcasts.push(m));
      store.on('agentAdded', (id) => added.push(id));
      store.on('agentRemoved', (id) => removed.push(id));

      try {
        // 1. Sync initial 6 core roles (Company A)
        const res1 = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: { roster_preset: 'modular_v5', roster: SIX_CORE_PY_PAYLOAD },
        });
        expect(res1.statusCode).toBe(200);
        const body1 = res1.json() as {
          ok: boolean;
          count: number;
          activeSlugs: string[];
          seatAssignments: Record<string, string>;
        };
        expect(body1.ok).toBe(true);
        expect(body1.count).toBe(6);
        expect(store.size).toBe(6);
        expect(added).toHaveLength(6);
        expect(body1.seatAssignments['ceo']).toBe('seat-staff-01');
        expect(body1.seatAssignments['leader']).toBe('seat-module-10');

        // 2. Enable web-seo (6 -> 7 roles)
        const res2 = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: {
            roster_preset: 'modular_v5',
            action: 'enable',
            slug: 'web-seo',
            roster: [...SIX_CORE_PY_PAYLOAD, WEB_SEO_PY_PAYLOAD],
          },
        });
        expect(res2.statusCode).toBe(200);
        expect(store.size).toBe(7);
        const webSeo = [...store.values()].find((a) => a.roleSlug === 'web-seo');
        expect(webSeo).toBeDefined();
        expect(webSeo?.seatId).toBe('seat-module-15');
        expect(webSeo?.visualProfile).toMatchObject({
          avatar2dId: 14,
          glbFile: 'character-male-e.glb',
          outfitTintHex: 0x06b6d4,
          accessoryPreset: 'web-seo',
          seatUid: 'seat-module-15',
        });
        expect(webSeo?.palette).toBe(14 % 6);
        expect(webSeo?.repeat).toBe(Math.floor(14 / 6));

        // 3. Hot-swap to Company B (6 core roles only, web-seo removed, updated Company B names)
        const companyBRoster = SIX_CORE_PY_PAYLOAD.map((r) => ({
          ...r,
          display_name: `${r.display_name} (Công Ty B)`,
        }));
        const res3 = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: {
            roster_preset: 'modular_v5',
            action: 'company_switch',
            roster: companyBRoster,
          },
        });
        expect(res3.statusCode).toBe(200);
        expect(store.size).toBe(6);
        expect([...store.values()].find((a) => a.roleSlug === 'web-seo')).toBeUndefined();
        expect(removed.length).toBeGreaterThanOrEqual(1);
        expect([...store.values()].every((a) => (a.agentName ?? '').includes('(Công Ty B)'))).toBe(
          true,
        );
        const lastSyncBroadcast = [...broadcasts]
          .reverse()
          .find((m) => m.type === 'vnRosterSynced');
        expect(lastSyncBroadcast).toMatchObject({
          type: 'vnRosterSynced',
          count: 6,
          action: 'company_switch',
        });
      } finally {
        await app.close();
      }
    });

    it('test_overflow_role_17_gets_distinct_visual_profile_and_no_seat_collision', async () => {
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });

      try {
        // Role #17 deliberately collides on seat_uid ('seat-staff-01') and omits tint to test guard
        const collidingRole17: PythonRosterEntry = {
          slug: 'livestream-host',
          display_name: '17. Host Livestream',
          tier: 'custom',
          department_name: 'Kinh doanh',
          visual_profile: {
            avatar_2d_id: 0, // deliberate collision with ceo's 0
            glb_file: 'character-female-a.glb',
            accessory_preset: 'custom-role',
            seat_uid: 'seat-staff-01', // deliberate collision with ceo's seat
          },
        };
        const seventeenRoles = [...buildSixteenCanonicalPayload(), collidingRole17];

        const res = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: { roster: seventeenRoles },
        });
        expect(res.statusCode).toBe(200);
        expect(store.size).toBe(17);

        const agents = [...store.values()];
        const seats = agents.map((a) => a.seatId).filter((s): s is string => Boolean(s));
        expect(seats).toHaveLength(17);
        expect(new Set(seats).size).toBe(seats.length);

        const role17 = agents.find((a) => a.roleSlug === 'livestream-host');
        expect(role17).toBeDefined();
        expect(role17?.seatId).toBe('seat-overflow-17');
        expect(role17?.visualProfile?.seatUid).toBe('seat-overflow-17');
        expect(role17?.visualProfile?.avatar2dId).toBeGreaterThanOrEqual(16);
        expect(role17?.visualProfile?.outfitTintHex).not.toBeNull();

        // All 16 canonical seats still belong to the 16 canonical roles
        for (const seatUid of ALL_16_SEAT_UIDS) {
          expect(seats).toContain(seatUid);
        }

        // All 17 avatar2dIds are distinct
        const avatarIds = agents.map((a) => a.visualProfile?.avatar2dId);
        expect(new Set(avatarIds).size).toBe(17);
      } finally {
        await app.close();
      }
    });

    it('preserves live non-virtual terminal agents during roster-sync', async () => {
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });

      try {
        // Seed a live PTY terminal agent occupying seat-staff-01 AND an external watched agent occupying seat-staff-02
        const liveTerminalAgent = createAgentState({
          id: 1,
          sessionId: 'claude-terminal-live-1',
          projectDir: tmpDir,
          jsonlFile: path.join(tmpDir, 'live.jsonl'),
          isExternal: false,
          hooksOnly: false,
          seatId: 'seat-staff-01',
          agentName: 'Live Terminal Agent',
        });
        const externalAgent = createAgentState({
          id: 2,
          sessionId: 'claude-external-2',
          projectDir: tmpDir,
          jsonlFile: path.join(tmpDir, 'ext.jsonl'),
          isExternal: true,
          hooksOnly: false,
          seatId: 'seat-staff-02',
          agentName: 'External Watched Agent',
        });
        store.set(1, liveTerminalAgent);
        store.set(2, externalAgent);

        const res = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: { roster: SIX_CORE_PY_PAYLOAD, action: 'company_switch' },
        });
        expect(res.statusCode).toBe(200);

        // Both live non-virtual agents must survive untouched
        expect(store.get(1)?.sessionId).toBe('claude-terminal-live-1');
        expect(store.get(1)?.seatId).toBe('seat-staff-01');
        expect(store.get(2)?.sessionId).toBe('claude-external-2');
        expect(store.get(2)?.seatId).toBe('seat-staff-02');
        expect(store.size).toBe(8);

        // Zero seat collisions across live + virtual agents
        const allSeats = [...store.values()]
          .map((a) => a.seatId)
          .filter((s): s is string => Boolean(s));
        expect(new Set(allSeats).size).toBe(allSeats.length);
        const ceo = [...store.values()].find((a) => a.roleSlug === 'ceo');
        expect(ceo?.seatId).not.toBe('seat-staff-01');
        expect(ceo?.seatId).not.toBe('seat-staff-02');
      } finally {
        await app.close();
      }
    });

    it('uses two-pass seat allocation so colliding live seat-staff-01 causes zero domino displacement', () => {
      // Only seat-staff-01 is held by a live non-virtual agent
      const liveTerminalAgent = createAgentState({
        id: 1,
        sessionId: 'claude-terminal-live-1',
        projectDir: tmpDir,
        jsonlFile: path.join(tmpDir, 'live.jsonl'),
        isExternal: false,
        hooksOnly: false,
        seatId: 'seat-staff-01',
        agentName: 'Live Terminal Agent',
      });
      store.set(1, liveTerminalAgent);

      applyRosterSnapshotToStore(store, tmpDir, SIX_CORE_PY_PAYLOAD);

      const ceo = [...store.values()].find((a) => a.roleSlug === 'ceo');
      const nghienCuu = [...store.values()].find((a) => a.roleSlug === 'nghien-cuu');
      const content = [...store.values()].find((a) => a.roleSlug === 'content');
      const media = [...store.values()].find((a) => a.roleSlug === 'media');
      const leader = [...store.values()].find((a) => a.roleSlug === 'leader');
      const social = [...store.values()].find((a) => a.roleSlug === 'social');

      // nghien-cuu, content, media, leader, social ALL keep their canonical desks!
      expect(nghienCuu?.seatId).toBe('seat-staff-02');
      expect(content?.seatId).toBe('seat-staff-03');
      expect(media?.seatId).toBe('seat-staff-04');
      expect(leader?.seatId).toBe('seat-module-10');
      expect(social?.seatId).toBe('seat-module-11');

      // ceo moves cleanly to the next unused canonical seat (seat-staff-05)
      expect(ceo?.seatId).toBe('seat-staff-05');
      expect(ceo?.visualProfile?.seatUid).toBe('seat-staff-05');
    });

    it('rejects or skips path-traversal slugs cleanly and prevents escaping agents root', async () => {
      // Direct store sync skips invalid path-traversal slugs while accepting valid ones
      const result = applyRosterSnapshotToStore(store, tmpDir, [
        { slug: '../../.ssh', display_name: 'Bad 1' },
        { slug: '..\\..\\Windows', display_name: 'Bad 2' },
        { slug: '../etc', display_name: 'Bad 3' },
        SIX_CORE_PY_PAYLOAD[0],
      ]);
      expect(result.count).toBe(1);
      expect(result.activeSlugs).toEqual(['ceo']);
      const ceo = [...store.values()].find((a) => a.roleSlug === 'ceo');
      expect(path.resolve(ceo!.projectDir)).toBe(path.resolve(tmpDir, 'agents', 'ceo'));

      // HTTP endpoint rejects malformed path-traversal slugs with 400
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });
      try {
        for (const badSlug of ['../../.ssh', '..\\..\\Windows', '../etc']) {
          const res = await app.inject({
            method: 'POST',
            url: '/api/internal/roster-sync',
            payload: { roster: [{ slug: badSlug, display_name: 'Evil' }] },
          });
          expect(res.statusCode).toBe(400);
        }
      } finally {
        await app.close();
      }
    });

    it('enforces direct loopback guard on both /api/internal/roster-sync and /api/internal/choreography', async () => {
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });

      try {
        // Accepts 127.0.0.1, ::1, and ::FFFF:127.0.0.1 (case-insensitive IPv4-mapped)
        for (const validIp of ['127.0.0.1', '::1', '::FFFF:127.0.0.1']) {
          const choreoOk = await app.inject({
            method: 'POST',
            url: '/api/internal/choreography',
            remoteAddress: validIp,
            headers: { host: '127.0.0.1:3100' },
            payload: { type: 'handoff', from: 'ceo', to: 'leader' },
          });
          expect(choreoOk.statusCode).toBe(200);

          const syncOk = await app.inject({
            method: 'POST',
            url: '/api/internal/roster-sync',
            remoteAddress: validIp,
            headers: { host: 'localhost:3100' },
            payload: { roster: [SIX_CORE_PY_PAYLOAD[0]] },
          });
          expect(syncOk.statusCode).toBe(200);
        }

        // Rejects non-loopback IP, proxy forwarding headers, non-loopback Host, and foreign Origin
        const blockedCases: Array<{
          remoteAddress?: string;
          headers?: Record<string, string>;
        }> = [
          { remoteAddress: '198.51.100.42' },
          { remoteAddress: '127.0.0.1', headers: { 'x-forwarded-for': '203.0.113.5' } },
          { remoteAddress: '127.0.0.1', headers: { forwarded: 'for=203.0.113.5' } },
          { remoteAddress: '127.0.0.1', headers: { 'x-real-ip': '203.0.113.5' } },
          { remoteAddress: '127.0.0.1', headers: { 'cf-connecting-ip': '203.0.113.5' } },
          { remoteAddress: '127.0.0.1', headers: { 'x-forwarded-host': 'office.example.com' } },
          { remoteAddress: '127.0.0.1', headers: { host: 'office.example.com' } },
          { remoteAddress: '127.0.0.1', headers: { origin: 'https://evil.example.com' } },
          { remoteAddress: '127.0.0.1', headers: { origin: 'null' } },
        ];

        for (const testCase of blockedCases) {
          const resSync = await app.inject({
            method: 'POST',
            url: '/api/internal/roster-sync',
            remoteAddress: testCase.remoteAddress,
            headers: testCase.headers,
            payload: { roster: SIX_CORE_PY_PAYLOAD },
          });
          expect(resSync.statusCode).toBe(403);

          const resChoreo = await app.inject({
            method: 'POST',
            url: '/api/internal/choreography',
            remoteAddress: testCase.remoteAddress,
            headers: testCase.headers,
            payload: { type: 'alert' },
          });
          expect(resChoreo.statusCode).toBe(403);
        }
      } finally {
        await app.close();
      }
    });

    it('pulls active roster from Python Core when roster array is omitted and cleanly replaces legacy 9-staff seeds', async () => {
      const mockPy = http.createServer((req, res) => {
        if (req.url === '/api/v4/roster?active_only=true') {
          res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
          res.end(
            JSON.stringify({
              ok: true,
              roster_preset: 'modular_v5',
              roster: SIX_CORE_PY_PAYLOAD,
            }),
          );
          return;
        }
        res.writeHead(404).end();
      });

      await new Promise<void>((resolve) => mockPy.listen(0, '127.0.0.1', resolve));
      const addr = mockPy.address();
      if (!addr || typeof addr === 'string') {
        mockPy.close();
        throw new Error('Failed to bind mock Python server');
      }
      const pythonBaseUrl = `http://127.0.0.1:${addr.port}`;

      // Start with offline 9-staff fallback already seeded
      const fallbackCount = await syncActiveRosterFromPython(
        store,
        tmpDir,
        'http://127.0.0.1:59998',
      );
      expect(fallbackCount).toBe(9);
      expect(store.size).toBe(9);

      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', {
        workspaceRoot: tmpDir,
        pythonBaseUrl,
      });

      try {
        const res = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: {},
        });
        expect(res.statusCode).toBe(200);
        const body = res.json() as {
          ok: boolean;
          count: number;
          activeSlugs: string[];
          seatAssignments: Record<string, string>;
        };
        expect(body.ok).toBe(true);
        expect(body.count).toBe(6);
        expect(store.size).toBe(6);
        expect(body.activeSlugs).toEqual([
          'ceo',
          'leader',
          'nghien-cuu',
          'content',
          'media',
          'social',
        ]);
        expect(body.seatAssignments['leader']).toBe('seat-module-10');
      } finally {
        await app.close();
        await new Promise<void>((resolve) => mockPy.close(() => resolve()));
      }
    });

    it('pull-mode forwards action=company_switch metadata and returns 502 when Python Core is offline', async () => {
      const mockPy = http.createServer((req, res) => {
        if (req.url === '/api/v4/roster?active_only=true') {
          res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
          res.end(
            JSON.stringify({
              ok: true,
              roster_preset: 'modular_v5',
              roster: SIX_CORE_PY_PAYLOAD,
            }),
          );
          return;
        }
        res.writeHead(404).end();
      });

      await new Promise<void>((resolve) => mockPy.listen(0, '127.0.0.1', resolve));
      const addr = mockPy.address();
      if (!addr || typeof addr === 'string') {
        mockPy.close();
        throw new Error('Failed to bind mock Python server');
      }
      const onlinePythonUrl = `http://127.0.0.1:${addr.port}`;

      const broadcasts: Array<Record<string, unknown>> = [];
      store.on('broadcast', (m) => broadcasts.push(m));

      const appOnline = Fastify();
      registerVnOfficeBridgeRoutes(appOnline, store, 'test-token', {
        workspaceRoot: tmpDir,
        pythonBaseUrl: onlinePythonUrl,
      });

      const appOffline = Fastify();
      registerVnOfficeBridgeRoutes(appOffline, store, 'test-token', {
        workspaceRoot: tmpDir,
        pythonBaseUrl: 'http://127.0.0.1:59998',
      });

      try {
        // Seed initial 6 core roles first
        applyRosterSnapshotToStore(store, tmpDir, SIX_CORE_PY_PAYLOAD);
        const initialIds = [...store.values()].map((a) => a.id);
        broadcasts.length = 0;

        // Pull-mode company_switch must trigger replaceAll (new IDs) and broadcast action: 'company_switch'
        const resSwitch = await appOnline.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: { action: 'company_switch', roster_preset: 'company_b_v5', slug: 'ceo' },
        });
        expect(resSwitch.statusCode).toBe(200);
        const switchBody = resSwitch.json() as {
          ok: boolean;
          count: number;
          activeSlugs: string[];
        };
        expect(switchBody.ok).toBe(true);
        expect(switchBody.count).toBe(switchBody.activeSlugs.length);
        expect(switchBody.count).toBe(6);

        const nextIds = [...store.values()].map((a) => a.id);
        expect(nextIds.some((id) => initialIds.includes(id))).toBe(false);

        const syncBroadcast = broadcasts.find((m) => m.type === 'vnRosterSynced');
        expect(syncBroadcast).toMatchObject({
          type: 'vnRosterSynced',
          count: 6,
          action: 'company_switch',
          rosterPreset: 'company_b_v5',
          slug: 'ceo',
        });

        // Pull-mode against offline Python Core must return 502 (not ok: true, count: 0)
        const resOffline = await appOffline.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: { action: 'company_switch' },
        });
        expect(resOffline.statusCode).toBe(502);
        const offlineBody = resOffline.json() as { ok: boolean; error?: string };
        expect(offlineBody.ok).toBe(false);
        expect(typeof offlineBody.error).toBe('string');
      } finally {
        await appOnline.close();
        await appOffline.close();
        await new Promise<void>((resolve) => mockPy.close(() => resolve()));
      }
    });
  });

  describe('syncActiveRosterFromPython', () => {
    it('falls back to NINE_ELITE_VN_STAFF_SEEDS when Python Core is unavailable', async () => {
      const count = await syncActiveRosterFromPython(store, tmpDir, 'http://127.0.0.1:59998');
      expect(count).toBe(9);
      expect(store.size).toBe(9);

      const chief = store.get(1);
      expect(chief?.roleSlug).toBe('chief-of-staff');
      expect(chief?.seatId).toBe('seat-staff-01');
      expect(chief?.visualProfile?.seatUid).toBe('seat-staff-01');
      expect(chief?.visualProfile?.glbFile).toMatch(/\.glb$/);
    });

    it('respects AI_OFFICE_SEED_ROSTER=0 and skips seeding/syncing', async () => {
      process.env['AI_OFFICE_SEED_ROSTER'] = '0';
      const count = await syncActiveRosterFromPython(store, tmpDir, 'http://127.0.0.1:59998');
      expect(count).toBe(0);
      expect(store.size).toBe(0);
    });

    it('loads active modular roster from mock HTTP server', async () => {
      const server = http.createServer((req, res) => {
        if (req.url === '/api/v4/roster?active_only=true') {
          res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
          res.end(
            JSON.stringify({
              ok: true,
              roster_preset: 'modular_v5',
              roster: SIX_CORE_PY_PAYLOAD,
            }),
          );
          return;
        }
        res.writeHead(404).end();
      });

      await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
      const addr = server.address();
      if (!addr || typeof addr === 'string') {
        server.close();
        throw new Error('Failed to bind mock Python server');
      }
      const baseUrl = `http://127.0.0.1:${addr.port}`;

      try {
        const count = await syncActiveRosterFromPython(store, tmpDir, baseUrl);
        expect(count).toBe(6);
        expect(store.size).toBe(6);

        const leader = [...store.values()].find((a) => a.roleSlug === 'leader');
        expect(leader).toBeDefined();
        expect(leader?.seatId).toBe('seat-module-10');
        expect(leader?.visualProfile?.avatar2dId).toBe(9);
        expect(leader?.visualProfile?.glbFile).toBe('character-female-d.glb');
        expect(leader?.isTeamLead).toBe(true);
      } finally {
        await new Promise<void>((resolve) => server.close(() => resolve()));
      }
    });
  });

  describe('WebSocket serialization & live broadcast plumbing', () => {
    it('carries roleSlug and visualProfile in agentCreatedMessage and existingAgents handshake', () => {
      const tempHome = fs.mkdtempSync(path.join(os.tmpdir(), 'pxl-roster-home-'));
      const prevHome = process.env['HOME'];
      const prevUserProfile = process.env['USERPROFILE'];
      process.env['HOME'] = tempHome;
      process.env['USERPROFILE'] = tempHome;
      try {
        store.setAdapter(new FileStateAdapter({ namespace: 'standalone' }));
        // Persist a stale seat for agent id 1 to verify vn-staff-* ignores stale persisted seats
        store.getAdapter()?.saveSeats({ '1': { palette: 0, repeat: 0, seatId: 'seat-stale-99' } });

        const events: Array<Record<string, unknown>> = [];
        applyRosterSnapshotToStore(
          store,
          tmpDir,
          [SIX_CORE_PY_PAYLOAD[0], WEB_SEO_PY_PAYLOAD],
          (m) => events.push(m),
        );

        const webSeo = [...store.values()].find((a) => a.roleSlug === 'web-seo')!;
        const createdMsg = agentCreatedMessage(webSeo.id, webSeo);
        expect(createdMsg.type).toBe('agentCreated');
        expect(createdMsg.roleSlug).toBe('web-seo');
        expect(createdMsg.seatId).toBe('seat-module-15');
        expect(createdMsg.visualProfile).toMatchObject({
          avatar2dId: 14,
          glbFile: 'character-male-e.glb',
          outfitTintHex: 0x06b6d4,
          seatUid: 'seat-module-15',
        });

        // Verify broadcastFn received agentCreated + vnRosterSynced
        expect(events.some((e) => e.type === 'agentCreated' && e.roleSlug === 'web-seo')).toBe(
          true,
        );
        expect(events.some((e) => e.type === 'vnRosterSynced' && e.count === 2)).toBe(true);

        // Verify webviewReady -> existingAgents carries roleSlug & visualProfile & authoritative seatId
        const sent: Array<Record<string, unknown>> = [];
        handleClientMessage({ type: 'webviewReady' }, (m) => sent.push(m), {
          store,
          cache: null,
          privileged: true,
        });
        const existingMsg = sent.find((m) => m.type === 'existingAgents') as {
          agentMeta?: Record<
            number,
            { seatId?: string; roleSlug?: string; visualProfile?: { seatUid: string } }
          >;
        };
        expect(existingMsg).toBeDefined();
        const ceo = [...store.values()].find((a) => a.roleSlug === 'ceo')!;
        expect(existingMsg.agentMeta?.[ceo.id]?.seatId).toBe('seat-staff-01');
        expect(existingMsg.agentMeta?.[ceo.id]?.roleSlug).toBe('ceo');
        expect(existingMsg.agentMeta?.[webSeo.id]?.roleSlug).toBe('web-seo');
        expect(existingMsg.agentMeta?.[webSeo.id]?.visualProfile?.seatUid).toBe('seat-module-15');
      } finally {
        if (prevHome === undefined) {
          delete process.env['HOME'];
        } else {
          process.env['HOME'] = prevHome;
        }
        if (prevUserProfile === undefined) {
          delete process.env['USERPROFILE'];
        } else {
          process.env['USERPROFILE'] = prevUserProfile;
        }
        fs.rmSync(tempHome, { recursive: true, force: true });
      }
    });

    it('broadcasts agentCreated, agentClosed, and vnRosterSynced live over /ws without duplicates', async () => {
      const { app, port } = await createHttpServer({
        embedded: false,
        host: '127.0.0.1',
        port: 0,
        token: 'ws-test-token',
        store,
        packageRoot: path.join(tmpDir, 'pixel-office'),
      });

      const wsMessages: Array<Record<string, unknown>> = [];
      const socket = new WebSocket(`ws://127.0.0.1:${port}/ws?token=ws-test-token`, {
        headers: { Origin: `http://127.0.0.1:${port}` },
      });

      try {
        await new Promise<void>((resolve, reject) => {
          socket.once('open', resolve);
          socket.once('error', reject);
        });
        socket.on('message', (data: Buffer) => {
          wsMessages.push(JSON.parse(data.toString()) as Record<string, unknown>);
        });

        // 1. Add 2 roles via HTTP loopback endpoint
        const res1 = await fetch(`http://127.0.0.1:${port}/api/internal/roster-sync`, {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ roster: [SIX_CORE_PY_PAYLOAD[0], WEB_SEO_PY_PAYLOAD] }),
        });
        expect(res1.status).toBe(200);
        await new Promise((r) => setTimeout(r, 150));

        const createdMsgs = wsMessages.filter((m) => m.type === 'agentCreated');
        expect(createdMsgs).toHaveLength(2);
        const webSeoCreated = createdMsgs.find((m) => m.roleSlug === 'web-seo');
        expect(webSeoCreated?.visualProfile).toMatchObject({ seatUid: 'seat-module-15' });
        expect(wsMessages.some((m) => m.type === 'vnRosterSynced' && m.count === 2)).toBe(true);

        // 2. Remove web-seo via HTTP loopback endpoint -> exactly 1 agentClosed
        wsMessages.length = 0;
        const res2 = await fetch(`http://127.0.0.1:${port}/api/internal/roster-sync`, {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ roster: [SIX_CORE_PY_PAYLOAD[0]] }),
        });
        expect(res2.status).toBe(200);
        await new Promise((r) => setTimeout(r, 150));

        const closedMsgs = wsMessages.filter((m) => m.type === 'agentClosed');
        expect(closedMsgs).toHaveLength(1);
        expect(wsMessages.filter((m) => m.type === 'agentCreated')).toHaveLength(0);
        expect(wsMessages.some((m) => m.type === 'vnRosterSynced' && m.count === 1)).toBe(true);
      } finally {
        socket.terminate();
        await app.close();
      }
    });

    it('resolves from_slug and to_slug on POST /api/internal/choreography to live dynamic agent IDs (module enable + company swap)', async () => {
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, store, 'test-token', { workspaceRoot: tmpDir });
      const broadcasts: Array<Record<string, unknown>> = [];
      store.on('broadcast', (m) => broadcasts.push(m));

      try {
        // 1. Sync 6 core roles + enable web-seo module role
        const sync1 = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: {
            roster_preset: 'modular_v5',
            roster: [...SIX_CORE_PY_PAYLOAD, WEB_SEO_PY_PAYLOAD],
          },
        });
        expect(sync1.statusCode).toBe(200);

        const leaderAgent = [...store.values()].find((a) => a.roleSlug === 'leader');
        const webSeoAgent = [...store.values()].find((a) => a.roleSlug === 'web-seo');
        const nghienCuuAgent = [...store.values()].find((a) => a.roleSlug === 'nghien-cuu');
        expect(leaderAgent).toBeDefined();
        expect(webSeoAgent).toBeDefined();
        expect(nghienCuuAgent).toBeDefined();

        // Choreography using canonical slugs resolves live IDs even when incoming IDs are stale
        const ch1 = await app.inject({
          method: 'POST',
          url: '/api/internal/choreography',
          payload: {
            event_type: 'handoff_walk',
            from_slug: 'leader',
            to_slug: 'web-seo',
            from_agent_id: 999,
            to_agent_id: 888,
            bubble_text: 'Giao landing page cho Web & SEO!',
          },
        });
        expect(ch1.statusCode).toBe(200);
        const lastChoreo1 = [...broadcasts].reverse().find((m) => m.type === 'vnChoreography');
        expect(lastChoreo1?.event).toMatchObject({
          from_slug: 'leader',
          to_slug: 'web-seo',
          from_agent_id: leaderAgent!.id,
          to_agent_id: webSeoAgent!.id,
        });

        // Legacy alias slug ('market-researcher') resolves to live 'nghien-cuu' agent ID
        const chAlias = await app.inject({
          method: 'POST',
          url: '/api/internal/choreography',
          payload: {
            event_type: 'memory_cabinet_walk',
            from_slug: 'market-researcher',
            target_station: 'memory-cabinet',
            bubble_text: 'Tra cứu tủ hồ sơ!',
          },
        });
        expect(chAlias.statusCode).toBe(200);
        const lastChoreoAlias = [...broadcasts].reverse().find((m) => m.type === 'vnChoreography');
        expect(lastChoreoAlias?.event).toMatchObject({
          from_slug: 'market-researcher',
          from_agent_id: nghienCuuAgent!.id,
        });

        // 2. Hot-swap company -> all virtual agent IDs advance monotonically
        const syncSwap = await app.inject({
          method: 'POST',
          url: '/api/internal/roster-sync',
          payload: {
            roster_preset: 'modular_v5',
            action: 'company_switch',
            roster: SIX_CORE_PY_PAYLOAD,
          },
        });
        expect(syncSwap.statusCode).toBe(200);
        const newCeo = [...store.values()].find((a) => a.roleSlug === 'ceo');
        const newSocial = [...store.values()].find((a) => a.roleSlug === 'social');
        expect(newCeo).toBeDefined();
        expect(newSocial).toBeDefined();
        expect(newCeo!.id).toBeGreaterThan(7);
        expect(newCeo!.turnActive).toBe(false);
        expect(newCeo!.contextTokens).toBe(0);
        expect(newCeo!.contextReported).toBe(false);

        const chSwap = await app.inject({
          method: 'POST',
          url: '/api/internal/choreography',
          payload: {
            event_type: 'handoff_walk',
            from_slug: 'ceo',
            to_slug: 'social',
            from_agent_id: 1,
            to_agent_id: 6,
            bubble_text: 'Giao lịch đăng tuần Công Ty B!',
          },
        });
        expect(chSwap.statusCode).toBe(200);
        const lastChoreoSwap = [...broadcasts].reverse().find((m) => m.type === 'vnChoreography');
        expect(lastChoreoSwap?.event).toMatchObject({
          from_slug: 'ceo',
          to_slug: 'social',
          from_agent_id: newCeo!.id,
          to_agent_id: newSocial!.id,
        });
      } finally {
        await app.close();
      }
    });

    it('blocks unauthenticated Cloudflare Tunnel HTTP /api/* & /media/* requests while allowing cookie/Bearer auth and SePay webhook', async () => {
      let lastAuthHeader: string | undefined;
      let lastRawBody = '';
      const mockPy = http.createServer((req, res) => {
        lastAuthHeader = req.headers['authorization'];
        const chunks: Buffer[] = [];
        req.on('data', (chunk: Buffer) => chunks.push(chunk));
        req.on('end', () => {
          lastRawBody = Buffer.concat(chunks).toString('utf8');
          res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
          res.end(JSON.stringify({ ok: true, url: req.url }));
        });
      });
      await new Promise<void>((resolve) => mockPy.listen(0, '127.0.0.1', resolve));
      const addr = mockPy.address();
      if (!addr || typeof addr === 'string') {
        mockPy.close();
        throw new Error('Failed to bind mock Python server');
      }
      const prevPyUrl = process.env['AI_OFFICE_PYTHON_URL'];
      process.env['AI_OFFICE_PYTHON_URL'] = `http://127.0.0.1:${addr.port}`;

      const secretTok = 'cf-ceo-secret-token-2026';
      const { app } = await createHttpServer({
        embedded: false,
        host: '127.0.0.1',
        port: 0,
        token: secretTok,
        store,
        staticDir: tmpDir,
        packageRoot: path.join(tmpDir, 'pixel-office'),
        allowedHosts: ['.trycloudflare.com', 'office.congty.vn'],
        // Lớp cầu nối bên dưới. Từ 5.3.31 đi qua tunnel còn phải qua cửa đăng nhập bằng mật khẩu trước, cửa đó
        // từ chối cả cookie mã lẫn Bearer từ xa (dangNhapTuXa.test.ts).
        khoaTuXa: false,
      });

      fs.writeFileSync(path.join(tmpDir, 'index.html'), '<!doctype html><title>VN AI Office</title>');

      try {
        const cfHeaders = {
          host: 'lotus-saigon.trycloudflare.com',
          'x-forwarded-for': '203.0.113.88',
          'x-forwarded-proto': 'https',
        };

        // 1. Stranger hitting /api/v4/state or /api/decisions/verdict or /media/* without token -> 401
        const unauthState = await app.inject({
          method: 'GET',
          url: '/api/v4/state',
          headers: cfHeaders,
        });
        expect(unauthState.statusCode).toBe(401);

        const unauthVerdict = await app.inject({
          method: 'POST',
          url: '/api/decisions/verdict',
          headers: cfHeaders,
          payload: { decision_id: 'DEC-1', action: 'approve' },
        });
        expect(unauthVerdict.statusCode).toBe(401);

        const unauthMedia = await app.inject({
          method: 'GET',
          url: '/media/test.png',
          headers: cfHeaders,
        });
        expect(unauthMedia.statusCode).toBe(401);

        // 2. Untrusted Host is rejected with 403 even with valid Bearer token
        const badHost = await app.inject({
          method: 'GET',
          url: '/api/v4/state',
          headers: {
            host: 'evil.example.com',
            'x-forwarded-for': '203.0.113.88',
            authorization: `Bearer ${secretTok}`,
          },
        });
        expect(badHost.statusCode).toBe(403);

        // 3. Initial GET /?token=<UUID> over Cloudflare Tunnel automatically mints HttpOnly Secure pa_session cookie
        const htmlLoad = await app.inject({
          method: 'GET',
          url: `/?token=${secretTok}`,
          headers: cfHeaders,
        });
        expect(htmlLoad.statusCode).toBe(200);
        const setCookie = String(htmlLoad.headers['set-cookie'] ?? '');
        expect(setCookie).toContain(`pa_session=${secretTok}`);
        expect(setCookie).toContain('HttpOnly');
        expect(setCookie).toContain('SameSite=Lax');
        expect(setCookie).toContain('Secure');

        // 4. Subsequent API & CSV requests succeed with EITHER pa_session cookie OR Bearer header
        const authedCookie = await app.inject({
          method: 'GET',
          url: '/api/v4/finance/statement/export.csv',
          headers: { ...cfHeaders, cookie: `pa_session=${secretTok}` },
        });
        expect(authedCookie.statusCode).toBe(200);

        const authedBearer = await app.inject({
          method: 'POST',
          url: '/api/decisions/verdict',
          headers: {
            ...cfHeaders,
            origin: 'https://lotus-saigon.trycloudflare.com',
            authorization: `Bearer ${secretTok}`,
          },
          payload: { decision_id: 'DEC-1', action: 'approve' },
        });
        expect(authedBearer.statusCode).toBe(200);

        // 5. Cross-origin CSRF attempt is rejected with 403 even if cookie is present
        const csrfAttempt = await app.inject({
          method: 'POST',
          url: '/api/decisions/verdict',
          headers: {
            ...cfHeaders,
            origin: 'https://evil-attacker.example',
            cookie: `pa_session=${secretTok}`,
          },
          payload: { decision_id: 'DEC-1', action: 'approve' },
        });
        expect(csrfAttempt.statusCode).toBe(403);

        // 6. SePay webhook POST /api/v4/sepay/webhook preserves exact raw JSON bytes for HMAC
        const rawSepayPayload = '{\n  "id" : "TX-1",\n  "transferAmount" : 3900000\n}\n';
        const sepayRes = await app.inject({
          method: 'POST',
          url: '/api/v4/sepay/webhook',
          headers: {
            ...cfHeaders,
            'content-type': 'application/json',
            authorization: 'Apikey sepay-bank-key-999',
            'x-sepay-signature': 'deadbeef1234',
          },
          payload: rawSepayPayload,
        });
        expect(sepayRes.statusCode).toBe(200);
        expect(lastAuthHeader).toBe('Apikey sepay-bank-key-999');
        expect(lastRawBody).toBe(rawSepayPayload);
      } finally {
        if (prevPyUrl === undefined) {
          delete process.env['AI_OFFICE_PYTHON_URL'];
        } else {
          process.env['AI_OFFICE_PYTHON_URL'] = prevPyUrl;
        }
        await app.close();
        await new Promise<void>((resolve) => mockPy.close(() => resolve()));
      }
    });
  });
});
