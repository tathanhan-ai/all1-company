/**
 * Owner signature for the ads department's write routes (`POST /api/v5/qc/*` on the Python core :8080).
 *
 * The core accepts such a POST only with `X-VanPhong-Ky: <ts>.<hex>`, where hex is HMAC-SHA256 with the owner's
 * signing key over `${METHOD}\n${path without query}\n${ts}\n${sha256hex(body)}` — byte for byte what
 * `ai_office.quang_cao.khoa._hex_ky` computes. The proxy adds it only for a request that itself proves the owner's
 * token, so an AI shell on the same machine cannot forge an owner approval through :3100.
 *
 * The key file is read at request time from `AI_OFFICE_KY_CHU_PATH` (set by start-office.ps1; the core creates the
 * key at startup). No path, no file or a short key: no signature, and the core answers 401 — never a crash.
 */

import * as crypto from 'crypto';
import * as fs from 'fs';

/** Header name (lower case, as Node sends it). Also the release packager's build marker for dist/cli.js. */
export const KY_HEADER = 'x-vanphong-ky';
const KY_PATH_ENV = 'AI_OFFICE_KY_CHU_PATH';
const SIGNED_PREFIX = '/api/v5/qc/';
/** khoa.khoa_ky refuses a key shorter than this; so do we. */
const MIN_KEY_BYTES = 32;

/** `${ts}.${hex}` over method, path, ts and the exact body bytes (same as khoa.ky). */
export function kyQuangCao(
  key: Buffer,
  method: string,
  path: string,
  body: Buffer,
  ts: number,
): string {
  const bodyHash = crypto.createHash('sha256').update(body).digest('hex');
  const hex = crypto
    .createHmac('sha256', key)
    .update(`${method}\n${path}\n${ts}\n${bodyHash}`, 'utf8')
    .digest('hex');
  return `${ts}.${hex}`;
}

/** The path the core verifies: Starlette's `request.url.path`, i.e. the percent-decoded path without the query. */
function signedPath(rawUrl: string): string {
  const pathname = rawUrl.split('?', 1)[0] ?? '';
  try {
    return decodeURIComponent(pathname);
  } catch {
    return pathname;
  }
}

/** Is this a request the proxy signs (once the owner is proven)? Only `POST /api/v5/qc/*`. */
export function canKyQuangCao(method: string, rawUrl: string): boolean {
  return (
    method.toUpperCase() === 'POST' && (rawUrl.split('?', 1)[0] ?? '').startsWith(SIGNED_PREFIX)
  );
}

function readKey(env: NodeJS.ProcessEnv): Buffer | null {
  const keyPath = env[KY_PATH_ENV];
  if (!keyPath) return null;
  try {
    const key = fs.readFileSync(keyPath);
    return key.length >= MIN_KEY_BYTES ? key : null;
  } catch {
    return null;
  }
}

/** The header value for this request, or null when it is not signed or no usable key is there. */
export function kyYeuCauQuangCao(
  method: string,
  rawUrl: string,
  body: Buffer,
  env: NodeJS.ProcessEnv = process.env,
  now: () => number = Date.now,
): string | null {
  if (!canKyQuangCao(method, rawUrl)) return null;
  const key = readKey(env);
  if (!key) return null;
  return kyQuangCao(key, method.toUpperCase(), signedPath(rawUrl), body, Math.floor(now() / 1000));
}
