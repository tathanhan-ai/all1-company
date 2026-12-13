// typescript ~5.9 / pixel-office/server/__tests__/vnAnhChuProxy.test.ts / vitest
// Task 11: ảnh sản phẩm của chủ shop phải đi qua được cổng trung chuyển (mặc định chỉ nhận 64 KB).
import * as http from 'node:http';

import Fastify from 'fastify';
import { afterEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import { MAX_HOOK_BODY_SIZE } from '../src/constants.js';
import { registerVnOfficeBridgeRoutes } from '../src/vnOfficeBridge.js';

const TOKEN = 'owner-token-0123456789abcdef';

describe('vnOfficeBridge: tải ảnh của chủ shop', () => {
  const closers: Array<() => Promise<void>> = [];
  afterEach(async () => {
    while (closers.length > 0) await closers.pop()?.();
  });

  async function setup() {
    const seen: Array<{ bytes: number; chu: string | string[] | undefined; url: string }> = [];
    const upstream = http.createServer((req, res) => {
      let bytes = 0;
      req.on('data', (chunk: Buffer) => {
        bytes += chunk.length;
      });
      req.on('end', () => {
        seen.push({ bytes, chu: req.headers['x-vanphong-chu'], url: req.url ?? '' });
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end('{"ok":true}');
      });
    });
    await new Promise<void>((r) => upstream.listen(0, '127.0.0.1', () => r()));
    const port = (upstream.address() as { port: number }).port;
    closers.push(() => new Promise<void>((r) => upstream.close(() => r())));
    // Giống máy chủ thật (httpServer.ts): giới hạn thân chung là 64 KB.
    const app = Fastify({ bodyLimit: MAX_HOOK_BODY_SIZE });
    registerVnOfficeBridgeRoutes(app, new AgentStateStore(), TOKEN, {
      pythonBaseUrl: `http://127.0.0.1:${port}`,
      workspaceRoot: '/tmp/co',
    });
    await app.ready();
    closers.push(() => app.close());
    return { app, seen };
  }

  const gui = (url: string, kichThuoc: number) => ({
    method: 'POST' as const,
    url,
    remoteAddress: '127.0.0.1',
    headers: { cookie: `pa_session=${TOKEN}`, 'content-type': 'application/json' },
    payload: Buffer.alloc(kichThuoc, 'a'),
  });

  it('chuyển ảnh vài MB tới lõi, kèm dấu chủ shop', async () => {
    const { app, seen } = await setup();
    const res = await app.inject(gui('/api/v5/chu/anh', 8 * 1024 * 1024));
    expect(res.statusCode).toBe(200);
    expect(seen).toEqual([{ bytes: 8 * 1024 * 1024, chu: TOKEN, url: '/api/v5/chu/anh' }]);
  });

  it('ảnh thư viện nhân vật, sản phẩm cũng qua được', async () => {
    const { app, seen } = await setup();
    const res = await app.inject(gui('/api/v6/thu-vien/anh', 8 * 1024 * 1024));
    expect(res.statusCode).toBe(200);
    expect(seen).toEqual([{ bytes: 8 * 1024 * 1024, chu: TOKEN, url: '/api/v6/thu-vien/anh' }]);
  });

  it('đường khác vẫn giữ giới hạn nhỏ', async () => {
    const { app, seen } = await setup();
    const res = await app.inject(gui('/api/v5/chu/tam-dung', 8 * 1024 * 1024));
    expect(res.statusCode).toBe(413);
    expect(seen).toEqual([]);
  });
});
