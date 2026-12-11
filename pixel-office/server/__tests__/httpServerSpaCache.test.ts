/**
 * An update replaces the hashed JS/CSS and deletes the old ones. A browser that
 * kept the old index.html then asks for files that no longer exist and shows a
 * blank page until a hard reload. The entry must be revalidated on every load;
 * the hashed assets keep the default caching.
 */

import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';

import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import { createHttpServer, isSpaEntry, SPA_ENTRY_CACHE_CONTROL } from '../src/httpServer.js';

describe('SPA entry caching', () => {
  let tmpDir: string;

  beforeEach(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'spa-cache-'));
    fs.writeFileSync(path.join(tmpDir, 'index.html'), '<!doctype html><title>office</title>');
    fs.mkdirSync(path.join(tmpDir, 'assets'));
    fs.writeFileSync(path.join(tmpDir, 'assets', 'index-abc123.js'), 'console.log(1)');
  });

  afterEach(() => {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  async function server() {
    const { app } = await createHttpServer({
      embedded: false,
      host: '127.0.0.1',
      port: 0,
      token: 'spa-cache-token',
      store: new AgentStateStore(),
      staticDir: tmpDir,
      packageRoot: path.join(tmpDir, 'pixel-office'),
    });
    return app;
  }

  it('recognizes only index.html as the entry', () => {
    expect(isSpaEntry('C:\\VanPhongAI\\dist\\webview\\index.html')).toBe(true);
    expect(isSpaEntry('/srv/webview/index.html')).toBe(true);
    expect(isSpaEntry('/srv/webview/assets/index-abc123.js')).toBe(false);
    expect(isSpaEntry('/srv/webview/not-index.html.map')).toBe(false);
  });

  it('marks the entry no-store on /, on /index.html and on the history fallback', async () => {
    const app = await server();
    try {
      for (const url of ['/', '/index.html', '/tuan-nay']) {
        const res = await app.inject({ method: 'GET', url, headers: { host: '127.0.0.1' } });
        expect(res.statusCode, url).toBe(200);
        expect(res.headers['cache-control'], url).toBe(SPA_ENTRY_CACHE_CONTROL);
      }
    } finally {
      await app.close();
    }
  });

  it('never answers 304 for the entry, even to a browser holding the old one', async () => {
    const app = await server();
    try {
      const first = await app.inject({ method: 'GET', url: '/', headers: { host: '127.0.0.1' } });
      const etag = String(first.headers.etag ?? 'W/"x"');
      const lastModified = String(first.headers['last-modified'] ?? new Date().toUTCString());
      for (const url of ['/', '/index.html', '/tuan-nay']) {
        const res = await app.inject({
          method: 'GET',
          url,
          headers: { host: '127.0.0.1', 'if-none-match': etag, 'if-modified-since': lastModified },
        });
        expect(res.statusCode, url).toBe(200);
        expect(res.body, url).toContain('<title>office</title>');
      }
    } finally {
      await app.close();
    }
  });

  it('leaves hashed assets cacheable', async () => {
    const app = await server();
    try {
      const res = await app.inject({
        method: 'GET',
        url: '/assets/index-abc123.js',
        headers: { host: '127.0.0.1' },
      });
      expect(res.statusCode).toBe(200);
      expect(res.headers['cache-control']).not.toBe(SPA_ENTRY_CACHE_CONTROL);
    } finally {
      await app.close();
    }
  });
});
