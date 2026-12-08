// typescript ~5.9 / pixel-office/server/__tests__/vnChatSseProxy.test.ts / vitest
// Task 5: the /api/v5 proxy streams text/event-stream through instead of buffering it.
import * as http from 'node:http';

import Fastify from 'fastify';
import { afterEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import { registerVnOfficeBridgeRoutes } from '../src/vnOfficeBridge.js';

const TOKEN = 'owner-token-0123456789abcdef';
const SSE_PATH = '/api/v5/chats/agent%3Aseo/stream';

interface Seen {
  lastEventId: string | string[] | undefined;
  url: string;
}

describe('vnOfficeBridge SSE proxy', () => {
  const closers: Array<() => Promise<void>> = [];
  afterEach(async () => {
    while (closers.length > 0) await closers.pop()?.();
  });

  async function setup(): Promise<{
    base: string;
    seen: Seen[];
    upstreamClosed: Promise<void>;
  }> {
    const seen: Seen[] = [];
    let markClosed: () => void = () => {};
    const upstreamClosed = new Promise<void>((r) => {
      markClosed = r;
    });
    const upstream = http.createServer((req, res) => {
      seen.push({ lastEventId: req.headers['last-event-id'], url: req.url ?? '' });
      if ((req.url ?? '').startsWith('/api/v5/chats/agent%3Aseo/stream')) {
        res.on('close', markClosed);
        res.writeHead(200, { 'Content-Type': 'text/event-stream; charset=utf-8' });
        res.write('retry: 3000\nid: 1\nevent: tin\ndata: {"id":1}\n\n');
        return; // keep the connection open: never end()
      }
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end('{"ok":true,"threads":[1,2,3]}');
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
    const appPort = (app.server.address() as { port: number }).port;
    return { base: `http://127.0.0.1:${appPort}`, seen, upstreamClosed };
  }

  function within<T>(p: Promise<T>, ms: number, label: string): Promise<T> {
    return Promise.race([
      p,
      new Promise<never>((_, rej) => setTimeout(() => rej(new Error(`timeout: ${label}`)), ms)),
    ]);
  }

  it('streams text/event-stream chunks before upstream ends', async () => {
    const { base } = await setup();
    const ctrl = new AbortController();
    const res = await within(
      fetch(`${base}${SSE_PATH}`, {
        headers: { authorization: `Bearer ${TOKEN}` },
        signal: ctrl.signal,
      }),
      2000,
      'headers',
    );
    expect(res.status).toBe(200);
    expect(res.headers.get('content-type')).toContain('text/event-stream');
    expect(res.headers.get('cache-control')).toBe('no-cache');
    expect(res.headers.get('x-accel-buffering')).toBe('no');
    const reader = res.body!.getReader();
    const first = await within(reader.read(), 2000, 'first chunk');
    expect(new TextDecoder().decode(first.value)).toContain('event: tin\ndata: {"id":1}');
    ctrl.abort();
  });

  it('forwards Last-Event-ID and strips token', async () => {
    const { base, seen } = await setup();
    const ctrl = new AbortController();
    const res = await within(
      fetch(`${base}${SSE_PATH}?after_id=3&token=${TOKEN}`, {
        headers: { 'last-event-id': '7' },
        signal: ctrl.signal,
      }),
      2000,
      'headers',
    );
    await within(res.body!.getReader().read(), 2000, 'first chunk');
    ctrl.abort();
    expect(seen).toHaveLength(1);
    expect(seen[0].lastEventId).toBe('7');
    expect(seen[0].url).not.toContain('token=');
    expect(seen[0].url).not.toContain(TOKEN);
    expect(seen[0].url).toContain('after_id=3');
  });

  it('aborts upstream when the browser disconnects', async () => {
    const { base, upstreamClosed } = await setup();
    const ctrl = new AbortController();
    const res = await within(
      fetch(`${base}${SSE_PATH}`, {
        headers: { authorization: `Bearer ${TOKEN}` },
        signal: ctrl.signal,
      }),
      2000,
      'headers',
    );
    await within(res.body!.getReader().read(), 2000, 'first chunk');
    ctrl.abort();
    await within(upstreamClosed, 2000, 'upstream close');
  });

  it('keeps JSON responses buffered', async () => {
    const { base } = await setup();
    const res = await fetch(`${base}/api/v5/chats`, {
      headers: { authorization: `Bearer ${TOKEN}` },
    });
    expect(res.status).toBe(200);
    expect(res.headers.get('content-type')).toContain('application/json');
    expect(await res.json()).toEqual({ ok: true, threads: [1, 2, 3] });
  });

  it('does not abort a slow proxied POST once its body has been read', async () => {
    const aborted: boolean[] = [];
    const upstream = http.createServer((req, res) => {
      req.resume();
      req.on('end', () => {
        res.on('close', () => aborted.push(!res.writableFinished));
        setTimeout(() => {
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end('{"ok":true,"slow":true}');
        }, 300);
      });
    });
    await new Promise<void>((r) => upstream.listen(0, '127.0.0.1', () => r()));
    closers.push(
      () =>
        new Promise<void>((r) => {
          upstream.closeAllConnections();
          upstream.close(() => r());
        }),
    );
    const app = Fastify();
    registerVnOfficeBridgeRoutes(app, new AgentStateStore(), TOKEN, {
      pythonBaseUrl: `http://127.0.0.1:${(upstream.address() as { port: number }).port}`,
      workspaceRoot: '/tmp/co',
    });
    await app.ready();
    await app.listen({ port: 0, host: '127.0.0.1' });
    closers.push(() => app.close());
    const base = `http://127.0.0.1:${(app.server.address() as { port: number }).port}`;
    const res = await fetch(`${base}/api/v5/chats/agent%3Aseo/gui`, {
      method: 'POST',
      headers: { authorization: `Bearer ${TOKEN}`, 'content-type': 'application/json' },
      body: JSON.stringify({ noi_dung: 'xin chao' }),
    });
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ ok: true, slow: true });
    await new Promise((r) => setTimeout(r, 50));
    expect(aborted).toEqual([false]);
  });
});
