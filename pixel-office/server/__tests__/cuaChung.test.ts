// Cửa vào chung: một địa chỉ, nhiều công ty; mỗi lời gọi tới đúng web của công ty đang chọn.
import * as fs from 'fs';
import * as http from 'http';
import * as os from 'os';
import * as path from 'path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { WebSocket, WebSocketServer } from 'ws';

import { AgentStateStore } from '../src/agentStateStore.js';
import {
  congTyCanChuyen,
  docCookie,
  SoCongTy,
  tuyChonCuaChungTuMoiTruong,
} from '../src/cuaChung.js';
import { createHttpServer } from '../src/httpServer.js';

const MA = 'ma-may-chu-0123456789';
let goc: string;
let dong: Array<() => Promise<void> | void>;

function ghiSo(webB: number | null, trangThaiB = 'active'): void {
  fs.writeFileSync(
    path.join(goc, 'workspaces.json'),
    JSON.stringify({
      active_company: 'cty-a',
      companies: {
        'cty-a': { display_name: 'Công ty A', status: 'active' },
        'cty-b': {
          display_name: 'Công ty <B>',
          status: trangThaiB,
          ...(webB ? { cong: { core: 1, web: webB } } : {}),
        },
      },
    }),
  );
}

/** Web giả của công ty B: trả lại những gì nó nhận được. */
async function webB(): Promise<number> {
  const may = http.createServer((req, res) => {
    let than = '';
    req.on('data', (d) => (than += d));
    req.on('end', () => {
      res.writeHead(200, { 'Content-Type': 'application/json', 'X-Tu': 'B' });
      res.end(
        JSON.stringify({
          ai: 'B',
          url: req.url,
          method: req.method,
          than,
          cookie: req.headers.cookie,
          host: req.headers.host,
          ray: req.headers['cf-ray'],
        }),
      );
    });
  });
  const wss = new WebSocketServer({ server: may, path: '/ws' });
  wss.on('connection', (s) => {
    s.send('chao tu B');
    s.on('message', (m) => s.send(`B nghe: ${String(m)}`));
  });
  await new Promise<void>((ok) => may.listen(0, '127.0.0.1', ok));
  dong.push(
    () =>
      new Promise<void>((ok) => {
        wss.close();
        may.closeAllConnections();
        may.close(() => ok());
      }),
  );
  return (may.address() as { port: number }).port;
}

async function webA(cuaChung = true): Promise<string> {
  const { app, port } = await createHttpServer({
    embedded: false,
    token: MA,
    store: new AgentStateStore(),
    thuMucDangNhap: goc,
    cuaChung: cuaChung ? { maMinh: 'cty-a', goc } : null,
  });
  dong.push(() => app.close());
  return `http://127.0.0.1:${port}`;
}

beforeEach(() => {
  goc = fs.mkdtempSync(path.join(os.tmpdir(), 'cua-chung-'));
  dong = [];
});
afterEach(async () => {
  for (const d of dong.reverse()) await d();
  fs.rmSync(goc, { recursive: true, force: true });
});

describe('cửa vào chung', () => {
  it('chưa chọn công ty thì web công ty chính tự trả lời', async () => {
    ghiSo(await webB());
    const a = await webA();
    expect((await (await fetch(`${a}/api/health`)).json()).status).toBe('ok');
  });

  it('chọn công ty B: mọi lời gọi sang B nguyên vẹn, chọn lại A thì về A', async () => {
    ghiSo(await webB());
    const a = await webA();
    const chon = await fetch(`${a}/api/cong-ty/chon/cty-b`, { method: 'POST' });
    expect(await chon.json()).toEqual({ ok: true, active_company: 'cty-b' });
    const cookie = (chon.headers.get('set-cookie') ?? '').split(';')[0] ?? '';
    expect(cookie).toBe('vp_cong_ty=cty-b');
    expect(chon.headers.get('set-cookie')).toContain('HttpOnly');

    const ve = await fetch(`${a}/api/v4/roster?x=1`, {
      method: 'POST',
      body: 'Xin chào',
      headers: { cookie: `${cookie}; pa_session=abc`, 'cf-ray': 'r1' },
    });
    expect(ve.headers.get('x-tu')).toBe('B');
    expect(await ve.json()).toMatchObject({
      ai: 'B',
      url: '/api/v4/roster?x=1',
      method: 'POST',
      than: 'Xin chào',
      cookie: 'vp_cong_ty=cty-b; pa_session=abc',
      host: a.replace('http://', ''),
      ray: 'r1',
    });

    const veA = await fetch(`${a}/api/cong-ty/chon/cty-a`, { method: 'POST', headers: { cookie } });
    expect(veA.headers.get('set-cookie')).toContain('Max-Age=0');
  });

  it('WebSocket cũng đi tới công ty đang chọn', async () => {
    ghiSo(await webB());
    const a = await webA();
    const ws = new WebSocket(`${a.replace('http', 'ws')}/ws`, {
      headers: { cookie: 'vp_cong_ty=cty-b' },
    });
    const tin: string[] = [];
    await new Promise<void>((ok, hong) => {
      ws.on('message', (m) => {
        tin.push(String(m));
        if (tin.length === 1) ws.send('alo');
        else ok();
      });
      ws.on('error', hong);
    });
    ws.close();
    expect(tin).toEqual(['chao tu B', 'B nghe: alo']);
  });

  it('công ty đang chọn bị tắt: báo rõ và vẫn đổi lại được', async () => {
    const cong = await webB();
    ghiSo(cong);
    const a = await webA();
    await dong.shift()!(); // tắt B
    const cookie = 'vp_cong_ty=cty-b';
    const trang = await fetch(`${a}/`, { headers: { cookie, accept: 'text/html' } });
    expect(trang.status).toBe(503);
    const chu = await trang.text();
    expect(chu).toContain('chưa chạy');
    expect(chu).not.toContain('<B>'); // tên công ty không chèn được thẻ
    const api = await fetch(`${a}/api/overview`, { headers: { cookie } });
    expect([api.status, (await api.json()).cong_ty]).toEqual([503, 'cty-b']);
    const lai = await fetch(`${a}/api/cong-ty/chon/cty-b`, { method: 'POST', headers: { cookie } });
    expect([lai.status, (await lai.json()).chua_chay]).toEqual([409, true]);
    const ve = await fetch(`${a}/api/cong-ty/ve-chinh`, { method: 'POST', headers: { cookie } });
    expect(ve.headers.get('set-cookie')).toContain('Max-Age=0');
  });

  it('công ty tạm dừng, mã lạ, trang khác gọi vào: không đổi', async () => {
    ghiSo(await webB(), 'paused');
    const a = await webA();
    const chon = (ma: string, h: Record<string, string> = {}): Promise<Response> =>
      fetch(`${a}/api/cong-ty/chon/${ma}`, { method: 'POST', headers: h });
    expect((await chon('cty-b')).status).toBe(409);
    expect((await chon('khong-co')).status).toBe(404);
    expect((await chon('cty-a', { origin: 'https://trang-la.example' })).status).toBe(403);
    const la = await fetch(`${a}/api/health`, { headers: { cookie: 'vp_cong_ty=../x' } });
    expect(la.status).toBe(200);
  });

  it('link trong tin Telegram mở đúng công ty của tin, giữ các tham số khác', async () => {
    ghiSo(await webB());
    const a = await webA(true);
    const mo = (duong: string): Promise<Response> => fetch(`${a}${duong}`, { redirect: 'manual' });
    const b = await mo('/?the=hop-thu&cong_ty=cty-b');
    expect([b.status, b.headers.get('location')]).toEqual([302, '/?the=hop-thu']);
    expect(b.headers.get('set-cookie')).toContain('vp_cong_ty=cty-b');
    const chinh = await mo('/?cong_ty=cty-a');
    expect([chinh.status, chinh.headers.get('location')]).toEqual([302, '/']);
    expect(chinh.headers.get('set-cookie')).toContain('Max-Age=0');
    expect((await mo('/?cong_ty=khong-co')).status).not.toBe(302);
  });

  it('máy một công ty: không có cửa chung, cookie cũ không có tác dụng', async () => {
    ghiSo(await webB());
    const a = await webA(false);
    const ve = await fetch(`${a}/api/health`, { headers: { cookie: 'vp_cong_ty=cty-b' } });
    expect((await ve.json()).status).toBe('ok');
  });
});

describe('phần thuần', () => {
  it('đọc sổ, cookie, môi trường', () => {
    ghiSo(3101);
    const so = new SoCongTy(path.join(goc, 'workspaces.json'));
    expect(so.doc().ds.get('cty-b')?.cong).toBe(3101);
    expect(congTyCanChuyen(so, 'cty-a', '/x', 'vp_cong_ty=cty-b')?.ma).toBe('cty-b');
    expect(congTyCanChuyen(so, 'cty-a', '/api/cong-ty/chon/x', 'vp_cong_ty=cty-b')).toBeNull();
    expect(congTyCanChuyen(so, 'cty-a', '/x', 'vp_cong_ty=cty-a')).toBeNull();
    expect(docCookie('a=1; vp_cong_ty=b ; c=2', 'vp_cong_ty')).toBe('b');
    expect(tuyChonCuaChungTuMoiTruong({ AI_OFFICE_CONG_TY: 'a', AI_OFFICE_CUA_CHUNG: '0' })).toBe(
      null,
    );
    expect(
      tuyChonCuaChungTuMoiTruong({
        AI_OFFICE_CONG_TY: 'a',
        AI_OFFICE_CUA_CHUNG: '1',
        AI_OFFICE_HOME: goc,
      }),
    ).toEqual({ maMinh: 'a', goc });
  });
});
