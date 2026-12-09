import { describe, expect, it } from 'vitest';

import { startupUrlLines } from '../src/cli.js';

const TOKEN = '11111111-2222-4333-8444-555555555555';

describe('startupUrlLines', () => {
  it('keeps the tokened link in an interactive terminal', () => {
    const out = startupUrlLines({ host: '127.0.0.1', port: 3100, token: TOKEN, isTTY: true });
    expect(out).toContain(`http://127.0.0.1:3100/?token=${TOKEN}`);
  });

  it('prints no token when stdout is not a terminal (a log file the AI can read)', () => {
    const out = startupUrlLines({ host: '127.0.0.1', port: 3100, token: TOKEN, isTTY: false });
    expect(out).not.toContain(TOKEN);
    expect(out).not.toContain('token=');
    expect(out).toContain('http://127.0.0.1:3100/');
    expect(out).toContain('~/.pixel-agents/standalone-token');
  });

  it('treats an undefined isTTY as not a terminal', () => {
    const out = startupUrlLines({ host: '127.0.0.1', port: 3100, token: TOKEN, isTTY: undefined });
    expect(out).not.toContain(TOKEN);
  });

  it('shows a reachable host for a wildcard bind', () => {
    const out = startupUrlLines({ host: '0.0.0.0', port: 3100, token: TOKEN, isTTY: false });
    expect(out).toContain('http://127.0.0.1:3100/');
  });
});
