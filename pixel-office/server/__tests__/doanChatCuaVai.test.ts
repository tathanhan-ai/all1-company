import { describe, expect, it } from 'vitest';

import { createAgentState } from '../src/agentState.js';
import { AgentStateStore } from '../src/agentStateStore.js';
import { DoanChatCuaVai, docBangPhienVai } from '../src/doanChatCuaVai.js';
import { applyRosterSnapshotToStore } from '../src/vnOfficeBridge.js';

const DOI = ['ceo', 'leader', 'nghien-cuu', 'content', 'media', 'social', 'san-xuat', 'dang-bai'];
const CHO_GOI = [
  'seeding',
  'so-lieu',
  'facebook-ads',
  'tiktok-ads',
  'google-ads',
  'tech',
  'web-seo',
  'sale-cskh',
  'san-pham-dao-tao',
];

/** Như công ty All1 ngày 16/12/2026: 8 vai đang bật, 17 đoạn chat mở sẵn. */
function vanPhong() {
  const store = new AgentStateStore();
  applyRosterSnapshotToStore(
    store,
    '/tmp/vp',
    DOI.map((slug) => ({ slug, display_name: slug })),
  );
  const phien: Record<string, number> = {};
  [...DOI, ...CHO_GOI].forEach((vai, i) => {
    const id = 100 + i;
    phien[vai] = id;
    store.set(
      id,
      createAgentState({
        id,
        sessionId: `phien-${vai}`,
        projectDir: '/p',
        jsonlFile: `/p/${vai}.jsonl`,
        isExternal: true,
      }),
    );
  });
  const bo = new DoanChatCuaVai(store);
  bo.datBang(new Map(DOI.map((v) => [`phien-${v}`, v])));
  const idVai = (vai: string) => [...store.values()].find((a) => a.roleSlug === vai)!.id;
  return { store, bo, phien, idVai };
}

describe('mỗi nhân sự một nhân vật', () => {
  it('danh sách lúc mở web chỉ có 8 người của đội, không có 17 đoạn chat', () => {
    const { store, bo } = vanPhong();
    const tatCa = [...store.keys()];
    expect(tatCa).toHaveLength(25);
    const theoId = Object.fromEntries(tatCa.map((id) => [id, {}]));
    const tin = bo.chieu({
      type: 'existingAgents',
      agents: tatCa,
      agentMeta: theoId,
      directoryNames: theoId,
      externalAgents: theoId,
    })!;
    expect(tin.agents).toHaveLength(8);
    expect(Object.keys(tin.agentMeta as object)).toHaveLength(8);
    expect(tin.externalAgents).toSatisfy((o: object) => Object.keys(o).length === 8);
  });

  it('đoạn chat mới mở không đẻ thêm người', () => {
    const { bo, phien } = vanPhong();
    expect(bo.chieu({ type: 'agentCreated', id: phien['content'] })).toBeNull();
    expect(bo.chieu({ type: 'agentTeamInfo', id: phien['content'], agentName: 'x' })).toBeNull();
  });

  it('đoạn chat của vai nào làm việc thì nhân vật của vai đó làm việc', () => {
    const { bo, phien, idVai } = vanPhong();
    expect(bo.chieu({ type: 'agentStatus', id: phien['content'], status: 'active' })).toEqual({
      type: 'agentStatus',
      id: idVai('content'),
      status: 'active',
    });
    expect(
      bo.chieu({
        type: 'agentToolStart',
        id: phien['ceo'],
        toolId: 't',
        toolName: 'Task',
        status: 'Subtask: x',
      }),
    ).toMatchObject({
      id: idVai('ceo'),
      isTeammateSpawn: true,
    });
    expect(
      bo.chieu({ type: 'subagentToolPermission', id: phien['ceo'], parentToolId: 't' }),
    ).toEqual({
      type: 'agentToolPermission',
      id: idVai('ceo'),
    });
  });

  it('đoạn chat của vai chưa bật thì im lặng', () => {
    const { bo, phien } = vanPhong();
    expect(bo.chieu({ type: 'agentStatus', id: phien['seeding'], status: 'active' })).toBeNull();
  });

  it('đoạn chat đóng giữa chừng thì nhân vật của vai thôi làm, không biến mất', () => {
    const { store, bo, phien, idVai } = vanPhong();
    bo.chieu({ type: 'agentStatus', id: phien['social'], status: 'active' });
    store.delete(phien['social']);
    expect(bo.chieu({ type: 'agentClosed', id: phien['social'] })).toEqual({
      type: 'agentStatus',
      id: idVai('social'),
      status: 'waiting',
    });
    expect(store.has(idVai('social'))).toBe(true);
  });

  it('đang làm dở lúc mới đọc được sổ phiên thì báo lại ngay', () => {
    const { store, phien } = vanPhong();
    store.get(phien['media'])!.turnActive = true;
    const tin: unknown[] = [];
    store.on('broadcast', (m) => tin.push(m));
    const bo = new DoanChatCuaVai(store);
    bo.datBang(new Map([['phien-media', 'media']]));
    expect(tin).toEqual([{ type: 'agentStatus', id: phien['media'], status: 'active' }]);
    bo.datBang(new Map([['phien-media', 'media']]));
    expect(tin).toHaveLength(1);
  });

  it('chưa có đội hình thì giữ nguyên cách cũ', () => {
    const store = new AgentStateStore();
    store.set(
      1,
      createAgentState({
        id: 1,
        sessionId: 's',
        projectDir: '/p',
        jsonlFile: '/p/s.jsonl',
        isExternal: true,
      }),
    );
    const bo = new DoanChatCuaVai(store);
    const tin = { type: 'agentCreated', id: 1 };
    expect(bo.chieu(tin)).toBe(tin);
    const ds = { type: 'existingAgents', agents: [1] };
    expect(bo.chieu(ds)).toBe(ds);
  });

  it('đọc bảng vai từ cây lồng nhau', () => {
    const bang = docBangPhienVai([
      {
        vai: 'ceo',
        ma_phien: 'a',
        children: [{ vai: 'leader', ma_phien: 'b', children: [{ vai: 'content', ma_phien: '' }] }],
      },
    ]);
    expect([...bang]).toEqual([
      ['a', 'ceo'],
      ['b', 'leader'],
    ]);
  });
});
