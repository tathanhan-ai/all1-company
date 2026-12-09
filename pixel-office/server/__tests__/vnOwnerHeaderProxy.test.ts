// typescript ~5.9 / pixel-office/server/__tests__/vnOwnerHeaderProxy.test.ts / vitest
// Task 7b: the proxy adds X-VanPhong-Chu only for a request that itself proves the owner's token.
import * as http from 'node:http';

import Fastify from 'fastify';
import { afterEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import { registerVnOfficeBridgeRoutes } from '../src/vnOfficeBridge.js';

const TOKEN = 'owner-token-0123456789abcdef';

describe('vnOfficeBridge owner header (X-VanPhong-Chu)', () => {
  const closers: Array<() => Promise<void>> = [];
  afterEach(async () => {
    while (closers.length > 0) await closers.pop()?.();
  });

  async function setup(): Promise<{
    app: ReturnType<typeof Fastify>;
    seen: Array<string | string[] | undefined>;
    urls: string[];
    methods: string[];
    bodies: string[];
  }> {
    const seen: Array<string | string[] | undefined> = [];
    const urls: string[] = [];
    const methods: string[] = [];
    const bodies: string[] = [];
    const upstream = http.createServer((req, res) => {
      seen.push(req.headers['x-vanphong-chu']);
      urls.push(req.url ?? '');
      methods.push(req.method ?? '');
      const chunks: Buffer[] = [];
      req.on('data', (c: Buffer) => chunks.push(c));
      req.on('end', () => {
        bodies.push(Buffer.concat(chunks).toString('utf8'));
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
    return { app, seen, urls, methods, bodies };
  }

  const url = '/api/v5/chu/bai/b1';

  it('adds the header when the pa_session cookie proves the owner token', async () => {
    const { app, seen } = await setup();
    const res = await app.inject({
      method: 'POST',
      url,
      remoteAddress: '127.0.0.1',
      headers: { cookie: `pa_session=${TOKEN}`, 'content-type': 'application/json' },
      payload: '{}',
    });
    expect(res.statusCode).toBe(200);
    expect(seen).toEqual([TOKEN]);
  });

  it('adds the header for a bearer token and for ?token=', async () => {
    const { app, seen } = await setup();
    await app.inject({
      method: 'POST',
      url,
      remoteAddress: '127.0.0.1',
      headers: { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' },
      payload: '{}',
    });
    await app.inject({
      method: 'POST',
      url: `${url}?token=${TOKEN}`,
      remoteAddress: '127.0.0.1',
      headers: { 'content-type': 'application/json' },
      payload: '{}',
    });
    expect(seen).toEqual([TOKEN, TOKEN]);
  });

  it('does NOT add the header for a bare loopback request, and strips a client-supplied one', async () => {
    const { app, seen } = await setup();
    const res = await app.inject({
      method: 'POST',
      url,
      remoteAddress: '127.0.0.1',
      headers: { 'content-type': 'application/json', 'x-vanphong-chu': TOKEN },
      payload: '{}',
    });
    expect(res.statusCode).toBe(200); // loopback still reaches the core (reads stay open)
    expect(seen).toEqual([undefined]);
  });

  it('does NOT add the header for a wrong cookie', async () => {
    const { app, seen } = await setup();
    await app.inject({
      method: 'POST',
      url,
      remoteAddress: '127.0.0.1',
      headers: { cookie: 'pa_session=wrong', 'content-type': 'application/json' },
      payload: '{}',
    });
    expect(seen).toEqual([undefined]);
  });

  it('never forwards ?token= to the core (its access log is readable by AI sessions)', async () => {
    const { app, seen, urls } = await setup();
    await app.inject({
      method: 'POST',
      url: `${url}?a=1&token=${TOKEN}&b=2`,
      remoteAddress: '127.0.0.1',
      headers: { 'content-type': 'application/json' },
      payload: '{}',
    });
    await app.inject({
      method: 'GET',
      url: `/api/v5/chu/tuan-nay?token=${TOKEN}`,
      remoteAddress: '127.0.0.1',
    });
    expect(seen[0]).toBe(TOKEN); // ?token= still proves the owner
    expect(urls).toEqual([`${url}?a=1&b=2`, '/api/v5/chu/tuan-nay']);
    expect(urls.join(' ')).not.toContain(TOKEN);
  });

  it('never forwards ?token= on the asset proxy either (/media/*, /fonts/BeVietnamPro*)', async () => {
    const { app, urls } = await setup();
    const media = await app.inject({
      method: 'GET',
      url: `/media/anh.png?v=3&token=${TOKEN}`,
      remoteAddress: '127.0.0.1',
    });
    expect(media.statusCode).toBe(200);
    await app.inject({
      method: 'GET',
      url: `/fonts/BeVietnamPro-Regular.ttf?token=${TOKEN}`,
      remoteAddress: '127.0.0.1',
    });
    expect(urls).toEqual(['/media/anh.png?v=3', '/fonts/BeVietnamPro-Regular.ttf']);
    expect(urls.join(' ')).not.toContain(TOKEN);
  });

  it('forwards PATCH /api/v6 with the owner header', async () => {
    const { app, seen, urls, methods, bodies } = await setup();
    const res = await app.inject({
      method: 'PATCH',
      url: '/api/v6/phieu/261209-01',
      remoteAddress: '127.0.0.1',
      headers: { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' },
      payload: '{"trang_thai":"cancelled"}',
    });
    expect(res.statusCode).toBe(200);
    expect(methods).toEqual(['PATCH']);
    expect(urls).toEqual(['/api/v6/phieu/261209-01']);
    expect(seen).toEqual([TOKEN]);
    expect(bodies).toEqual(['{"trang_thai":"cancelled"}']);
  });

  it('forwards GET /api/v6 reads', async () => {
    const { app, urls, methods } = await setup();
    const res = await app.inject({
      method: 'GET',
      url: '/api/v6/phieu?trang_thai=todo',
      remoteAddress: '127.0.0.1',
      headers: { cookie: `pa_session=${TOKEN}` },
    });
    expect(res.statusCode).toBe(200);
    expect(methods).toEqual(['GET']);
    expect(urls).toEqual(['/api/v6/phieu?trang_thai=todo']);
  });

  it('PATCH /api/v6 from bare loopback carries no owner header', async () => {
    const { app, seen } = await setup();
    await app.inject({
      method: 'PATCH',
      url: '/api/v6/phieu/261209-01',
      remoteAddress: '127.0.0.1',
      headers: { 'content-type': 'application/json' },
      payload: '{"trang_thai":"cancelled"}',
    });
    expect(seen).toEqual([undefined]);
  });

  describe('on the SSE path (text/event-stream)', () => {
    const ssePath = '/api/v5/chats/agent%3Aseo/stream';

    async function setupSse(): Promise<{
      base: string;
      seen: Array<string | string[] | undefined>;
      urls: string[];
    }> {
      const seen: Array<string | string[] | undefined> = [];
      const urls: string[] = [];
      const upstream = http.createServer((req, res) => {
        seen.push(req.headers['x-vanphong-chu']);
        urls.push(req.url ?? '');
        res.writeHead(200, { 'Content-Type': 'text/event-stream' });
        res.write(`id: 1${'\n'}event: tin${'\n'}data: {}${'\n'}${'\n'}`); // never ends
      });
      await new Promise<void>((r) => upstream.listen(0, '127.0.0.1', () => r()));
      const port = (upstream.address() as { port: number }).port;
      closers.push(
        () =>
          new Promise<void>((r) => {
            upstream.closeAllConnections();
            upstream.close(() => r());
          }),
      );
      const app = Fastify();
      registerVnOfficeBridgeRoutes(app, new AgentStateStore(), TOKEN, {
        pythonBaseUrl: `http://127.0.0.1:${port}`,
        workspaceRoot: '/tmp/co',
      });
      await app.ready();
      await app.listen({ port: 0, host: '127.0.0.1' });
      closers.push(() => app.close());
      return {
        base: `http://127.0.0.1:${(app.server.address() as { port: number }).port}`,
        seen,
        urls,
      };
    }

    async function openStream(
      base: string,
      path: string,
      headers: Record<string, string>,
    ): Promise<void> {
      const ctrl = new AbortController();
      const res = await fetch(`${base}${path}`, { headers, signal: ctrl.signal });
      await res.body!.getReader().read();
      ctrl.abort();
    }

    it('does not forward a client-sent owner header without token proof', async () => {
      const { base, seen } = await setupSse();
      await openStream(base, ssePath, { 'x-vanphong-chu': TOKEN });
      expect(seen).toEqual([undefined]);
    });

    it('adds the owner header for ?token= and strips the token from the upstream URL', async () => {
      const { base, seen, urls } = await setupSse();
      await openStream(base, `${ssePath}?after_id=2&token=${TOKEN}`, {});
      expect(seen).toEqual([TOKEN]);
      expect(urls).toEqual([`${ssePath}?after_id=2`]);
    });

    it('gives a bare loopback request no owner header', async () => {
      const { base, seen } = await setupSse();
      await openStream(base, ssePath, {});
      expect(seen).toEqual([undefined]);
    });
  });
});
