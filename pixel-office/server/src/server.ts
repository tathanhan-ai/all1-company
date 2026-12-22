import * as crypto from 'crypto';
import type { FastifyInstance } from 'fastify';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';

import type { AgentRuntime } from './agentRuntime.js';
import type { AgentStateStore } from './agentStateStore.js';
import type {
  AssetCache,
  ReloadAssetsSideEffect,
  SetHooksEnabledSideEffect,
} from './clientMessageHandler.js';
import {
  SERVER_JSON_DIR,
  SERVER_JSON_NAME,
  SERVER_PROBE_TIMEOUT_MS,
  SERVER_REGISTRY_PROTOCOL_VERSION,
  SERVERS_DIR,
} from './constants.js';
import { tuyChonCuaChungTuMoiTruong } from './cuaChung.js';
import type { DoanChatCuaVai } from './doanChatCuaVai.js';
import { createHttpServer } from './httpServer.js';
import type { ServerConfig, StandaloneAccess } from './serverConfig.js';
import { isServerConfig, isServerTarget, sameStandaloneAccess } from './serverConfig.js';
import { loadOrCreateStandaloneToken } from './serverToken.js';
import type { TerminalSessions } from './terminal/terminalSessions.js';
import { normalizeAllowedHostPattern } from './wsAuth.js';

export type { ServerConfig } from './serverConfig.js';

/** Callback invoked when a hook event is received from a provider's hook script. */
type HookEventCallback = (providerId: string, event: Record<string, unknown>) => void;

/**
 * Pixel Agents server: receives hook events, broadcasts state via WebSocket,
 * and optionally serves the SPA in standalone mode.
 *
 * Routes (via Fastify in httpServer.ts):
 * - `POST /api/hooks/:providerId` -- hook event (auth required, 64KB body limit)
 * - `GET /api/health` -- health check (no auth)
 * - `GET /ws` -- WebSocket for real-time agent state (auth required)
 *
 * Discovery: writes `~/.pixel-agents/server.json` (legacy single-target pointer)
 * and `~/.pixel-agents/servers/<pid>-<port>.json` (multi-server registry entry)
 * with port, PID, auth token, and capability flags.
 * Multi-window / multi-surface: a second instance detects running servers via
 * the registry and reuses one only when it offers the same capability
 * (embedded reuses embedded, standalone reuses standalone) -- an embedded
 * VS Code server and a standalone `npx pixel-agents` server can run at once,
 * each owning its own registry entry, both reachable by hook fan-out.
 */
export class PixelAgentsServer {
  private app: FastifyInstance | null = null;
  private config: ServerConfig | null = null;
  private ownsServer = false;
  private callback: HookEventCallback | null = null;

  /** Register a callback for incoming hook events from any provider. */
  onHookEvent(callback: HookEventCallback): void {
    this.callback = callback;
  }

  /**
   * Start the server. If a compatible instance is already running (detected via
   * the multi-server registry), reuses its config without starting a new one.
   */
  async start(options?: {
    store?: AgentStateStore;
    runtime?: AgentRuntime;
    embedded?: boolean;
    host?: string;
    port?: number;
    staticDir?: string;
    assetCache?: AssetCache;
    onSetHooksEnabled?: SetHooksEnabledSideEffect;
    onReloadAssets?: ReloadAssetsSideEffect;
    ptyManager?: TerminalSessions;
    /** Package root holding dist/hooks/ (standalone; see HttpServerOptions). */
    packageRoot?: string;
    /** Extra privileged Host names (standalone; see wsAuth.privilegedHostnames). */
    allowedHosts?: readonly string[];
    /** Replace the persisted standalone token, revoking every URL that carried
     *  the old one. Refused while another standalone server is running: it
     *  would keep honouring the old token until it restarts. */
    rotateToken?: boolean;
    /** Khoá đăng nhập cho yêu cầu từ xa (dangNhapTuXa). Mặc định bật ở standalone; chỉ bài kiểm của lớp bên dưới tắt. */
    khoaTuXa?: boolean;
    /** Bảng đoạn chat nào của vai nào (standalone; xem doanChatCuaVai). */
    doanChatCuaVai?: DoanChatCuaVai;
  }): Promise<ServerConfig> {
    const embedded = options?.embedded ?? true;
    const wantsSpa = !embedded;
    const host = options?.host ?? '127.0.0.1';
    const standalone: StandaloneAccess | undefined = embedded
      ? undefined
      : {
          terminal: options?.ptyManager?.enabled ?? false,
          host,
          allowedHosts: normalizedAllowedHosts(options?.allowedHosts ?? []),
        };

    // Capability-based reuse: an embedded (VS Code) caller only reuses another
    // embedded server (today's multi-window sharing); a standalone caller only
    // reuses another standalone -- never across the boundary, which is what
    // used to leave a standalone attached to VS Code's SPA-less embedded
    // server (blank page). A standalone caller additionally requires the SAME
    // access (terminal on/off, bind host, allowed hosts): reusing a server with
    // a shell for a `--no-terminal` launch would make the opt-out a lie. Prune
    // dead entries first so a crashed server's stale file never blocks
    // discovery of a live one.
    const registry = await this.pruneImpostors(this.readAndPruneRegistry());
    if (options?.rotateToken && !embedded) {
      const running = registry.find((e) => e.servesSpa);
      if (running) {
        throw new Error(
          `A standalone server is already running (PID ${running.pid}, port ${running.port}) and would keep accepting the old token. Stop it, then run --rotate-token again.`,
        );
      }
    }
    // Máy có nhiều công ty (start-office.ps1 đặt AI_OFFICE_CONG_TY): web đang chạy là của công ty khác, không dùng chung.
    const webRieng = !embedded && Boolean(process.env['AI_OFFICE_CONG_TY']);
    const candidate = webRieng
      ? undefined
      : registry.find(
          (e) => e.servesSpa === wantsSpa && sameStandaloneAccess(e.standalone, standalone),
        );
    if (candidate) {
      this.config = candidate;
      this.ownsServer = false;
      console.log(
        `[Pixel Agents] Reusing existing ${wantsSpa ? 'standalone' : 'embedded'} server on port ${candidate.port} (PID ${candidate.pid})`,
      );
      return candidate;
    }

    // Start our own server
    // Standalone keeps one token across restarts so the tokened URL the CLI
    // prints stays valid; embedded hands its token to the webview in-process and
    // gains nothing from persistence.
    const token = embedded
      ? crypto.randomUUID()
      : loadOrCreateStandaloneToken({ rotate: options?.rotateToken ?? false });
    const store = options?.store;

    const { app, port } = await createHttpServer({
      embedded,
      host,
      port: options?.port,
      token,
      store: store!,
      runtime: options?.runtime,
      staticDir: options?.staticDir,
      assetCache: options?.assetCache,
      onHookEvent: (providerId, event) => this.callback?.(providerId, event),
      onSetHooksEnabled: options?.onSetHooksEnabled,
      onReloadAssets: options?.onReloadAssets,
      ptyManager: options?.ptyManager,
      packageRoot: options?.packageRoot,
      allowedHosts: standalone?.allowedHosts,
      khoaTuXa: options?.khoaTuXa,
      doanChatCuaVai: options?.doanChatCuaVai,
      cuaChung: embedded ? null : tuyChonCuaChungTuMoiTruong(),
    });

    this.app = app;
    this.config = {
      port,
      pid: process.pid,
      token,
      startedAt: Date.now(),
      servesSpa: wantsSpa,
      protocol: SERVER_REGISTRY_PROTOCOL_VERSION,
      ...(standalone ? { standalone } : {}),
      // Diagnostic-only: forward the debug-log path to the hook script via
      // server.json (env vars don't reach the spawned hook reliably).
      ...(process.env['PIXEL_AGENTS_DEBUG_LOG']
        ? { debugLog: process.env['PIXEL_AGENTS_DEBUG_LOG'] }
        : {}),
    };
    this.ownsServer = true;
    // Dual-write: legacy single-target pointer (old hook scripts) + registry
    // entry (new hook scripts fan out to every entry here).
    // Con trỏ cũ chỉ có một: để cho công ty chính. Công ty song song chỉ ghi vào sổ servers/.
    if (process.env['AI_OFFICE_CUA_CHUNG'] !== '0') this.writeServerJson(this.config);
    this.writeRegistryEntry(this.config);
    console.log(`[Pixel Agents] Server: listening on 127.0.0.1:${port}`);

    return this.config;
  }

  /** Stop the server and clean up its discovery records (only if we own them). */
  stop(): void {
    if (this.app) {
      this.app.close();
      this.app = null;
    }
    if (this.ownsServer) {
      this.deleteServerJson();
      this.deleteRegistryEntry();
    }
    this.config = null;
    this.ownsServer = false;
  }

  /** Returns the current server config, or null if not started. */
  getConfig(): ServerConfig | null {
    return this.config;
  }

  /** Returns the absolute path to ~/.pixel-agents/server.json. */
  private getServerJsonPath(): string {
    return path.join(os.homedir(), SERVER_JSON_DIR, SERVER_JSON_NAME);
  }

  /** Write server.json atomically (tmp + rename) with mode 0o600. */
  private writeServerJson(config: ServerConfig): void {
    const filePath = this.getServerJsonPath();
    const dir = path.dirname(filePath);
    try {
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
      }
      const tmpPath = filePath + '.tmp';
      fs.writeFileSync(tmpPath, JSON.stringify(config, null, 2), { mode: 0o600 });
      fs.renameSync(tmpPath, filePath);
    } catch (e) {
      console.error(`[Pixel Agents] Failed to write server.json: ${e}`);
    }
  }

  /**
   * Delete the legacy server.json only if the PID inside matches our process
   * (safe for multi-window / multi-server: never removes another server's
   * pointer). Known gap during mixed-version skew (A2): because this file is
   * a single pointer, whichever server most recently (re)claimed it "owns"
   * it -- if that server later stops while a DIFFERENT, still-live server
   * coexists, this deletes the only pointer an old (pre-registry) hook
   * script can find, even though a compatible server is still running. The
   * registry (servers/) doesn't have this problem -- each entry is deleted
   * strictly self-only (D6) and a new hook script always prefers it over
   * this legacy file. Accepted: A2 already treats "an old script reaches at
   * most one server" as the baseline degradation for this skew window.
   */
  private deleteServerJson(): void {
    try {
      const filePath = this.getServerJsonPath();
      if (!fs.existsSync(filePath)) return;
      const existing = JSON.parse(fs.readFileSync(filePath, 'utf-8')) as unknown;
      if (isServerTarget(existing) && existing.pid === process.pid) {
        fs.unlinkSync(filePath);
      }
    } catch {
      // File may already be gone
    }
  }

  /** Returns the absolute path to ~/.pixel-agents/servers/. */
  private getRegistryDir(): string {
    return path.join(os.homedir(), SERVER_JSON_DIR, SERVERS_DIR);
  }

  /** Returns the absolute path to this config's registry entry file. Keyed on
   *  pid+port (not pid alone) so two servers started in the same process --
   *  which happens in tests, never in production where pids are unique per
   *  process -- still get distinct, non-colliding registry files. */
  private getRegistryFilePath(config: Pick<ServerConfig, 'pid' | 'port'>): string {
    return path.join(this.getRegistryDir(), `${config.pid}-${config.port}.json`);
  }

  /**
   * Read every registry entry, pruning (deleting) any whose owning PID is no
   * longer alive -- so a crashed server's stale file never blocks discovery
   * or gets fanned out to by the hook script. Malformed/mid-write files are
   * treated the same as dead entries and removed. Returns only live entries.
   */
  private readAndPruneRegistry(): ServerConfig[] {
    const dir = this.getRegistryDir();
    let files: string[];
    try {
      files = fs.readdirSync(dir).filter((f) => f.endsWith('.json'));
    } catch {
      return []; // Directory doesn't exist yet -- no live servers registered.
    }

    const live: ServerConfig[] = [];
    for (const file of files) {
      const filePath = path.join(dir, file);
      try {
        const entry = JSON.parse(fs.readFileSync(filePath, 'utf-8')) as unknown;
        if (!isServerConfig(entry)) {
          fs.unlinkSync(filePath);
          continue;
        }
        if (isProcessRunning(entry.pid)) {
          live.push(entry);
        } else {
          fs.unlinkSync(filePath);
        }
      } catch {
        try {
          fs.unlinkSync(filePath);
        } catch {
          /* already gone */
        }
      }
    }
    return live;
  }

  /**
   * Drop entries whose PID is alive but no longer theirs. Windows hands out freed PIDs quickly, so after a killed
   * server its PID can belong to any program: "alive" alone made a restart attach to a server that was not there and
   * never open its port (all1, 12/12/2026). The entry must answer its own health check with its own PID. Only a refused
   * connection or another PID proves it gone; a timeout is a busy server and stays.
   */
  private async pruneImpostors(entries: ServerConfig[]): Promise<ServerConfig[]> {
    const checked = await Promise.all(
      entries.map(async (entry) => ((await isServerGone(entry)) ? null : entry)),
    );
    entries.forEach((entry, i) => {
      if (checked[i]) return;
      console.log(
        `[Pixel Agents] Server: entry for port ${entry.port} (PID ${entry.pid}) is stale, the PID belongs to another program`,
      );
      try {
        fs.unlinkSync(this.getRegistryFilePath(entry));
      } catch {
        // File may already be gone
      }
    });
    return checked.filter((entry): entry is ServerConfig => entry !== null);
  }

  /** Write this server's registry entry atomically (tmp + rename) with mode 0o600. */
  private writeRegistryEntry(config: ServerConfig): void {
    const dir = this.getRegistryDir();
    try {
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
      }
      const filePath = this.getRegistryFilePath(config);
      const tmpPath = `${filePath}.tmp`;
      fs.writeFileSync(tmpPath, JSON.stringify(config, null, 2), { mode: 0o600 });
      fs.renameSync(tmpPath, filePath);
    } catch (e) {
      console.error(`[Pixel Agents] Failed to write registry entry: ${e}`);
    }
  }

  /** Delete this server's own registry entry (self-only cleanup, mirrors deleteServerJson). */
  private deleteRegistryEntry(): void {
    if (!this.config) return;
    try {
      const filePath = this.getRegistryFilePath(this.config);
      if (fs.existsSync(filePath)) fs.unlinkSync(filePath);
    } catch {
      // File may already be gone
    }
  }
}

/** True only when the registered server is provably not there (see pruneImpostors). */
async function isServerGone(entry: ServerConfig): Promise<boolean> {
  const bound = entry.standalone?.host ?? '127.0.0.1';
  const host = bound === '0.0.0.0' || bound === '::' ? '127.0.0.1' : bound;
  const authority = host.includes(':') ? `[${host}]` : host;
  try {
    const res = await fetch(`http://${authority}:${entry.port}/api/health`, {
      signal: AbortSignal.timeout(SERVER_PROBE_TIMEOUT_MS),
    });
    const body = (await res.json()) as { pid?: unknown } | null;
    return body?.pid !== entry.pid;
  } catch (e) {
    return !(e instanceof Error && e.name === 'TimeoutError');
  }
}

/** Allowed hosts as compared and recorded: normalized, de-duplicated, sorted,
 *  so `--allowed-host A --allowed-host b` and `--allowed-host B --allowed-host a`
 *  describe the same server. */
function normalizedAllowedHosts(hosts: readonly string[]): string[] {
  const names = hosts
    .map((h) => normalizeAllowedHostPattern(h))
    .filter((h): h is string => h !== null);
  return [...new Set(names)].sort();
}

/** Check if a process is alive by sending signal 0 (no-op, just checks existence). */
function isProcessRunning(pid: number): boolean {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}
