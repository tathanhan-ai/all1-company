/**
 * Cửa vào chung cho nhiều công ty trên một máy.
 *
 * Mỗi công ty đang chạy có máy chủ và web riêng (xem `src/ai_office/nhieu_cong_ty.py`). Chủ chỉ mở một địa chỉ: web của
 * công ty chính. Trình duyệt chọn công ty nào thì cookie `vp_cong_ty` ghi mã công ty đó, và web công ty chính chuyển
 * nguyên lời gọi (HTTP lẫn WebSocket) sang web của công ty được chọn. Đổi công ty đang xem không dừng công ty nào.
 *
 * Web phía sau tự kiểm mã đăng nhập và mật khẩu từ xa như khi được mở thẳng: tiêu đề gốc (cookie, Host, dấu của tunnel)
 * đi qua nguyên vẹn, nên cửa này không cấp thêm quyền gì.
 */
import type { FastifyInstance } from 'fastify';
import * as fs from 'fs';
import * as http from 'http';
import * as net from 'net';
import * as path from 'path';
import type { Duplex } from 'stream';

import { thuMucAiOffice } from './dangNhapTuXa.js';
import { isAllowedWebSocketOrigin } from './wsAuth.js';

export const COOKIE_CONG_TY = 'vp_cong_ty';
/** Đường của chính cửa này: không bao giờ chuyển đi, để luôn đổi lại được dù công ty đang chọn đã tắt. */
export const DUONG_CUA_CHUNG = '/api/cong-ty/';
const MA_HOP_LE = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const CHO_KET_NOI_MS = 800;

export interface CongTyTrenMay {
  ma: string;
  ten: string;
  /** Cổng web riêng; null khi công ty đang tạm dừng hoặc chưa có cổng. */
  cong: number | null;
}

/** Đọc `workspaces.json`, nhớ theo thời điểm sửa tệp: web gọi hàng chục lần mỗi giây. */
export class SoCongTy {
  private dau = '';
  private ds = new Map<string, CongTyTrenMay>();
  private chinh = '';

  constructor(private readonly tep: string) {}

  doc(): { chinh: string; ds: Map<string, CongTyTrenMay> } {
    try {
      const st = fs.statSync(this.tep);
      const dau = `${st.mtimeMs}:${st.size}`;
      if (dau !== this.dau) {
        const so = JSON.parse(fs.readFileSync(this.tep, 'utf-8').replace(/^\uFEFF/, '')) as {
          active_company?: unknown;
          companies?: Record<string, Record<string, unknown>>;
        };
        const chinh = typeof so.active_company === 'string' ? so.active_company : '';
        const ds = new Map<string, CongTyTrenMay>();
        for (const [ma, e] of Object.entries(so.companies ?? {})) {
          if (!MA_HOP_LE.test(ma) || typeof e !== 'object' || e === null) continue;
          const web = (e['cong'] as { web?: unknown } | undefined)?.web;
          const chay = e['status'] === 'active' && ma !== chinh && Number.isInteger(web);
          ds.set(ma, {
            ma,
            ten: typeof e['display_name'] === 'string' ? e['display_name'] : ma,
            cong: chay && (web as number) > 0 && (web as number) < 65536 ? (web as number) : null,
          });
        }
        this.dau = dau;
        this.ds = ds;
        this.chinh = chinh;
      }
    } catch {
      // Sổ đang được ghi lại hay chưa có: giữ bản đọc trước.
    }
    return { chinh: this.chinh, ds: this.ds };
  }
}

export function docCookie(cookie: string | undefined, ten: string): string {
  for (const phan of (cookie ?? '').split(';')) {
    const i = phan.indexOf('=');
    if (i > 0 && phan.slice(0, i).trim() === ten) return phan.slice(i + 1).trim();
  }
  return '';
}

/** Công ty mà lời gọi này cần được chuyển sang, hoặc null khi web này tự trả lời. */
export function congTyCanChuyen(
  so: SoCongTy,
  maMinh: string,
  url: string | undefined,
  cookie: string | undefined,
): CongTyTrenMay | null {
  if ((url ?? '').startsWith(DUONG_CUA_CHUNG)) return null;
  const ma = docCookie(cookie, COOKIE_CONG_TY);
  if (!ma || ma === maMinh || !MA_HOP_LE.test(ma)) return null;
  const { chinh, ds } = so.doc();
  if (ma === chinh) return null;
  return ds.get(ma) ?? null;
}

function cookieChon(ma: string, https: boolean): string {
  const chung = ['Path=/', 'HttpOnly', 'SameSite=Lax', ...(https ? ['Secure'] : [])];
  return ma
    ? [`${COOKIE_CONG_TY}=${ma}`, 'Max-Age=31536000', ...chung].join('; ')
    : [`${COOKIE_CONG_TY}=`, 'Max-Age=0', ...chung].join('; ');
}

/**
 * Link trong tin Telegram có `?cong_ty=<mã>`: mở trang là vào đúng công ty của tin đó. Trả địa chỉ đã bỏ tham số này cùng
 * mã công ty, hoặc null khi lời gọi không phải lượt mở trang có ghi công ty.
 */
export function linkVaoCongTy(
  so: SoCongTy,
  req: Pick<http.IncomingMessage, 'method' | 'url' | 'headers'>,
): { ma: string; duong: string } | null {
  const url = req.url ?? '';
  if (req.method !== 'GET' || !url.startsWith('/?') || !url.includes('cong_ty=')) return null;
  const thamSo = new URLSearchParams(url.slice(2));
  const ma = thamSo.get('cong_ty') ?? '';
  const { chinh, ds } = so.doc();
  if (!MA_HOP_LE.test(ma) || !ds.has(ma)) return null;
  thamSo.delete('cong_ty');
  const con = thamSo.toString();
  return { ma: ma === chinh ? '' : ma, duong: con ? `/?${con}` : '/' };
}

/** Trang báo khi công ty đang chọn không trả lời: có lối về công ty chính, không để chủ kẹt ở trang trắng. */
function trangChuaChay(ten: string): string {
  const an = ten.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  return (
    '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width">' +
    `<title>${an} chưa chạy</title><body style="font-family:system-ui;max-width:32rem;margin:15vh auto;padding:0 1rem">` +
    `<h1 style="font-size:1.25rem">${an} chưa chạy</h1>` +
    '<p>Máy chủ của công ty này chưa trả lời. Bộ gác tự bật lại trong vài phút. Các công ty khác vẫn chạy.</p>' +
    '<button style="padding:.6rem 1rem" onclick="fetch(\'/api/cong-ty/ve-chinh\',{method:\'POST\'})' +
    '.then(()=>location.reload())">Về công ty chính</button> ' +
    '<button style="padding:.6rem 1rem" onclick="location.reload()">Thử lại</button></body></html>'
  );
}

function traKhongChay(req: http.IncomingMessage, res: http.ServerResponse, ct: CongTyTrenMay): void {
  if (res.headersSent) {
    res.destroy();
    return;
  }
  const canTrang = req.method === 'GET' && String(req.headers.accept ?? '').includes('text/html');
  const than = canTrang
    ? trangChuaChay(ct.ten)
    : JSON.stringify({ ok: false, error: `${ct.ten} chưa chạy`, cong_ty: ct.ma });
  res.writeHead(503, {
    'Content-Type': canTrang ? 'text/html; charset=utf-8' : 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(than);
}

function chuyenHttp(req: http.IncomingMessage, res: http.ServerResponse, ct: CongTyTrenMay): void {
  if (ct.cong === null) {
    traKhongChay(req, res, ct);
    return;
  }
  const di = http.request(
    { host: '127.0.0.1', port: ct.cong, method: req.method, path: req.url, headers: req.headers },
    (ve) => {
      res.writeHead(ve.statusCode ?? 502, ve.headers);
      ve.pipe(res);
      ve.on('error', () => res.destroy());
    },
  );
  di.on('error', () => traKhongChay(req, res, ct));
  // Trình duyệt đóng trang: ngắt luồng sự kiện phía sau, không để treo.
  res.on('close', () => di.destroy());
  req.pipe(di);
}

function chuyenWebSocket(
  req: http.IncomingMessage,
  socket: Duplex,
  head: Buffer,
  ct: CongTyTrenMay,
): void {
  const ngat = (): void => {
    socket.destroy();
  };
  if (ct.cong === null) {
    socket.end('HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n');
    return;
  }
  const di = http.request({
    host: '127.0.0.1',
    port: ct.cong,
    method: req.method,
    path: req.url,
    headers: req.headers,
  });
  di.on('upgrade', (ve, sau, headSau) => {
    const dong = [`HTTP/1.1 ${ve.statusCode} ${ve.statusMessage}`];
    for (let i = 0; i < ve.rawHeaders.length; i += 2) {
      dong.push(`${ve.rawHeaders[i]}: ${ve.rawHeaders[i + 1]}`);
    }
    socket.write(`${dong.join('\r\n')}\r\n\r\n`);
    if (headSau.length > 0) socket.write(headSau);
    if (head.length > 0) sau.write(head);
    sau.pipe(socket);
    socket.pipe(sau);
    sau.on('error', ngat);
    sau.on('close', ngat);
    socket.on('close', () => sau.destroy());
  });
  di.on('response', (ve) => {
    socket.end(`HTTP/1.1 ${ve.statusCode} ${ve.statusMessage}\r\nConnection: close\r\n\r\n`);
    ve.resume();
  });
  di.on('error', ngat);
  socket.on('error', () => di.destroy());
  di.end();
}

function dangNghe(cong: number): Promise<boolean> {
  return new Promise((xong) => {
    const s = net.connect({ host: '127.0.0.1', port: cong });
    const ket = (ok: boolean): void => {
      s.destroy();
      xong(ok);
    };
    s.setTimeout(CHO_KET_NOI_MS, () => ket(false));
    s.once('connect', () => ket(true));
    s.once('error', () => ket(false));
  });
}

export interface TuyChonCuaChung {
  /** Mã công ty của web này (công ty chính). */
  maMinh: string;
  /** Thư mục `<AI_OFFICE_HOME>` chứa `workspaces.json`. */
  goc?: string;
}

/** Bật cửa chung theo môi trường `start-office.ps1` đặt; các web khác (phát triển, công ty song song) trả null. */
export function tuyChonCuaChungTuMoiTruong(
  env: NodeJS.ProcessEnv = process.env,
): TuyChonCuaChung | null {
  const ma = (env['AI_OFFICE_CONG_TY'] ?? '').trim();
  return env['AI_OFFICE_CUA_CHUNG'] === '1' && MA_HOP_LE.test(ma)
    ? { maMinh: ma, goc: thuMucAiOffice(env) }
    : null;
}

/** Đăng ký đường chọn công ty. Gọi trước `listen`; `ganChuyenTiep` gọi sau `listen`. */
export function dangKyCuaChung(app: FastifyInstance, tuy: TuyChonCuaChung): SoCongTy {
  const so = new SoCongTy(path.join(tuy.goc ?? thuMucAiOffice(), 'workspaces.json'));

  app.post<{ Params: { ma: string } }>('/api/cong-ty/chon/:ma', async (request, reply) => {
    if (!isAllowedWebSocketOrigin(request.headers.origin, request.headers.host)) {
      return reply.code(403).send({ ok: false, error: 'Chỉ đổi công ty từ chính trang web này.' });
    }
    const { ma } = request.params;
    const { chinh, ds } = so.doc();
    const https = request.headers['x-forwarded-proto'] === 'https';
    if (ma === tuy.maMinh || ma === chinh) {
      reply.header('Set-Cookie', cookieChon('', https));
      return reply.send({ ok: true, active_company: ma });
    }
    const ct = ds.get(ma);
    if (!ct) return reply.code(404).send({ ok: false, error: 'Không có công ty này trên máy.' });
    if (ct.cong === null || !(await dangNghe(ct.cong))) {
      return reply.code(409).send({ ok: false, chua_chay: true, error: `${ct.ten} chưa chạy.` });
    }
    reply.header('Set-Cookie', cookieChon(ma, https));
    return reply.send({ ok: true, active_company: ma });
  });

  app.post('/api/cong-ty/ve-chinh', async (request, reply) => {
    reply.header('Set-Cookie', cookieChon('', request.headers['x-forwarded-proto'] === 'https'));
    return reply.send({ ok: true, active_company: tuy.maMinh });
  });
  return so;
}

/** Đứng trước mọi đường của web này: lời gọi của công ty khác thì chuyển đi, còn lại để web này trả lời như cũ. */
export function ganChuyenTiep(may: http.Server, so: SoCongTy, maMinh: string): void {
  type NgheYeuCau = (req: http.IncomingMessage, res: http.ServerResponse) => void;
  type NgheNangCap = (req: http.IncomingMessage, socket: Duplex, head: Buffer) => void;
  const yeuCau = may.listeners('request') as NgheYeuCau[];
  const nangCap = may.listeners('upgrade') as NgheNangCap[];
  may.removeAllListeners('request');
  may.removeAllListeners('upgrade');
  may.on('request', (req, res) => {
    const vao = linkVaoCongTy(so, req);
    if (vao) {
      const https = req.headers['x-forwarded-proto'] === 'https';
      res.writeHead(302, { Location: vao.duong, 'Set-Cookie': cookieChon(vao.ma, https) });
      res.end();
      return;
    }
    const ct = congTyCanChuyen(so, maMinh, req.url, req.headers.cookie);
    if (ct) chuyenHttp(req, res, ct);
    else for (const nghe of yeuCau) nghe.call(may, req, res);
  });
  may.on('upgrade', (req, socket, head) => {
    const ct = congTyCanChuyen(so, maMinh, req.url, req.headers.cookie);
    if (ct) chuyenWebSocket(req, socket, head, ct);
    else for (const nghe of nangCap) nghe.call(may, req, socket, head);
  });
}
