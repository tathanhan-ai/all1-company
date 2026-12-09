// typescript ~5.9 / pixel-office/server/__tests__/kyQuangCao.test.ts / vitest
// Task 14: the proxy signs the owner's POST /api/v5/qc/* (X-VanPhong-Ky) exactly like khoa._hex_ky in Python.
import * as http from 'node:http';

import * as crypto from 'crypto';
import Fastify from 'fastify';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import { KY_HEADER, kyQuangCao } from '../src/kyQuangCao.js';
import { registerVnOfficeBridgeRoutes } from '../src/vnOfficeBridge.js';

const TOKEN = 'owner-token-0123456789abcdef';
const KHOA = Buffer.from(Array.from({ length: 32 }, (_, i) => i));

// Same fixed inputs and expected value as tests/test_73_qc_chot_an_toan.py::test_chu_ky_khop_giua_ts_va_python
// (khoa.ky in Python gives exactly this header, and khoa.kiem_ky accepts it).
const CO_DINH = {
  method: 'POST',
  path: '/api/v5/qc/de-nghi/QC-20261209-001',
  body: '{"hanh_dong":"dong_y","ma_bam":"abc","nguon":"web"}',
  ts: 1765250000,
  header: '1765250000.4e65b12878949e4bfeeacc795d6fd3712218a311d4dca9bcc2991a2550f218a5',
};

function hexKy(key: Buffer, method: string, p: string, body: Buffer, ts: number): string {
  const bodyHash = crypto.createHash('sha256').update(body).digest('hex');
  return crypto
    .createHmac('sha256', key)
    .update(`${method}\n${p}\n${ts}\n${bodyHash}`, 'utf8')
    .digest('hex');
}

describe('kyQuangCao (signer)', () => {
  it('matches the Python signer on fixed inputs', () => {
    expect(KY_HEADER).toBe('x-vanphong-ky');
    expect(
      kyQuangCao(KHOA, CO_DINH.method, CO_DINH.path, Buffer.from(CO_DINH.body), CO_DINH.ts),
    ).toBe(CO_DINH.header);
  });

  it('changes with method, path, body and time', () => {
    const base = kyQuangCao(KHOA, 'POST', '/api/v5/qc/dung', Buffer.from('{}'), 1000);
    expect(kyQuangCao(KHOA, 'PUT', '/api/v5/qc/dung', Buffer.from('{}'), 1000)).not.toBe(base);
    expect(kyQuangCao(KHOA, 'POST', '/api/v5/qc/tran', Buffer.from('{}'), 1000)).not.toBe(base);
    expect(kyQuangCao(KHOA, 'POST', '/api/v5/qc/dung', Buffer.from('{ }'), 1000)).not.toBe(base);
    expect(kyQuangCao(KHOA, 'POST', '/api/v5/qc/dung', Buffer.from('{}'), 1001)).not.toBe(base);
  });
});

describe('vnOfficeBridge signs owner POST /api/v5/qc/* (X-VanPhong-Ky)', () => {
  const closers: Array<() => Promise<void>> = [];
  let dir = '';
  let keyPath = '';
  const prevEnv = process.env['AI_OFFICE_KY_CHU_PATH'];

  beforeEach(() => {
    dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ky-qc-'));
    keyPath = path.join(dir, 'ky-chu.key');
    fs.writeFileSync(keyPath, KHOA);
    process.env['AI_OFFICE_KY_CHU_PATH'] = keyPath;
  });

  afterEach(async () => {
    while (closers.length > 0) await closers.pop()?.();
    if (prevEnv === undefined) delete process.env['AI_OFFICE_KY_CHU_PATH'];
    else process.env['AI_OFFICE_KY_CHU_PATH'] = prevEnv;
    fs.rmSync(dir, { recursive: true, force: true });
  });

  type Seen = { ky: string | string[] | undefined; url: string; body: Buffer; method: string };

  async function setup(): Promise<{ app: ReturnType<typeof Fastify>; seen: Seen[] }> {
    const seen: Seen[] = [];
    const upstream = http.createServer((req, res) => {
      const chunks: Buffer[] = [];
      req.on('data', (c: Buffer) => chunks.push(c));
      req.on('end', () => {
        seen.push({
          ky: req.headers['x-vanphong-ky'],
          url: req.url ?? '',
          body: Buffer.concat(chunks),
          method: req.method ?? '',
        });
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end('{"ok":true}');
      });
    });
    await new Promise<void>((r) => upstream.listen(0, '127.0.0.1', () => r()));
    const port = (upstream.address() as { port: number }).port;
    closers.push(() => new Promise<void>((r) => upstream.close(() => r())));
    const app = Fastify();
    registerVnOfficeBridgeRoutes(app, new AgentStateStore(), TOKEN, {
      pythonBaseUrl: `http://127.0.0.1:${port}`,
      workspaceRoot: '/tmp/co',
    });
    await app.ready();
    closers.push(() => app.close());
    return { app, seen };
  }

  const BODY = '{"hanh_dong":"dong_y","ma_bam":"h1","nguon":"web"}';

  it('adds a signature the core accepts: over method, path without query, ts and the exact body bytes', async () => {
    const { app, seen } = await setup();
    const truoc = Math.floor(Date.now() / 1000);
    const res = await app.inject({
      method: 'POST',
      url: `/api/v5/qc/de-nghi/QC-20261209-001?a=1&token=${TOKEN}`,
      remoteAddress: '127.0.0.1',
      headers: { 'content-type': 'application/json' },
      payload: BODY,
    });
    const sau = Math.floor(Date.now() / 1000);
    expect(res.statusCode).toBe(200);
    expect(seen).toHaveLength(1);
    const header = String(seen[0]!.ky);
    const [tsXau, hex] = header.split('.');
    const ts = Number(tsXau);
    expect(ts).toBeGreaterThanOrEqual(truoc);
    expect(ts).toBeLessThanOrEqual(sau);
    expect(seen[0]!.url).toBe('/api/v5/qc/de-nghi/QC-20261209-001?a=1');
    expect(seen[0]!.body.toString('utf8')).toBe(BODY);
    // independent re-computation, exactly what khoa.kiem_ky does on the core
    expect(hex).toBe(hexKy(KHOA, 'POST', '/api/v5/qc/de-nghi/QC-20261209-001', seen[0]!.body, ts));
  });

  it('signs for a cookie or bearer owner too, including an empty body', async () => {
    const { app, seen } = await setup();
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: { cookie: `pa_session=${TOKEN}`, 'content-type': 'application/json' },
      payload: '{"bat":true,"ly_do":"x"}',
    });
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/tat-het',
      remoteAddress: '127.0.0.1',
      headers: { authorization: `Bearer ${TOKEN}` },
    });
    expect(seen).toHaveLength(2);
    const [ts0, hex0] = String(seen[0]!.ky).split('.');
    expect(hex0).toBe(hexKy(KHOA, 'POST', '/api/v5/qc/dung', seen[0]!.body, Number(ts0)));
    const [ts1, hex1] = String(seen[1]!.ky).split('.');
    expect(seen[1]!.body.length).toBe(0);
    expect(hex1).toBe(hexKy(KHOA, 'POST', '/api/v5/qc/tat-het', Buffer.alloc(0), Number(ts1)));
  });

  it('never signs without owner proof, and strips a client-sent signature', async () => {
    const { app, seen } = await setup();
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/de-nghi/QC-1',
      remoteAddress: '127.0.0.1', // an AI shell's curl is loopback too
      headers: { 'content-type': 'application/json', 'x-vanphong-ky': '1.abc' },
      payload: BODY,
    });
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/de-nghi/QC-1',
      remoteAddress: '127.0.0.1',
      headers: { cookie: 'pa_session=wrong', 'content-type': 'application/json' },
      payload: BODY,
    });
    expect(seen.map((s) => s.ky)).toEqual([undefined, undefined]);
  });

  it('signs only POST /api/v5/qc/* (not GET, not /api/v4/trust/*, not other owner routes)', async () => {
    const { app, seen } = await setup();
    const own = { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' };
    await app.inject({
      method: 'GET',
      url: '/api/v5/qc/cho-duyet',
      remoteAddress: '127.0.0.1',
      headers: own,
    });
    await app.inject({
      method: 'POST',
      url: '/api/v4/trust/promote',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    await app.inject({
      method: 'POST',
      url: '/api/v5/chu/bai/b1',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    await app.inject({
      method: 'POST',
      url: '/api/v5/qcx/a',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    expect(seen.map((s) => s.ky)).toEqual([undefined, undefined, undefined, undefined]);
  });

  it('forwards without a signature (no crash) when the key path is unset, missing or too short', async () => {
    const { app, seen } = await setup();
    const own = { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' };
    delete process.env['AI_OFFICE_KY_CHU_PATH'];
    const r1 = await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    process.env['AI_OFFICE_KY_CHU_PATH'] = path.join(dir, 'khong-co.key');
    const r2 = await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    fs.writeFileSync(keyPath, Buffer.from('ngan'));
    process.env['AI_OFFICE_KY_CHU_PATH'] = keyPath;
    const r3 = await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    expect([r1.statusCode, r2.statusCode, r3.statusCode]).toEqual([200, 200, 200]);
    expect(seen.map((s) => s.ky)).toEqual([undefined, undefined, undefined]);
  });

  it('reads the key at request time (a rotated key is used at once)', async () => {
    const { app, seen } = await setup();
    const own = { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' };
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    const moi = Buffer.alloc(32, 7);
    fs.writeFileSync(keyPath, moi);
    await app.inject({
      method: 'POST',
      url: '/api/v5/qc/dung',
      remoteAddress: '127.0.0.1',
      headers: own,
      payload: '{}',
    });
    const [ts1, hex1] = String(seen[1]!.ky).split('.');
    expect(hex1).toBe(hexKy(moi, 'POST', '/api/v5/qc/dung', Buffer.from('{}'), Number(ts1)));
    const [, hex0] = String(seen[0]!.ky).split('.');
    expect(hex0).not.toBe(hex1);
  });
});
