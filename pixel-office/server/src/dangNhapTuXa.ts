/**
 * Khoá đăng nhập cho truy cập từ xa (Cloudflare Tunnel), theo cách làm của 9router (decolua/9router, MIT):
 * mật khẩu lưu dạng băm, phiên ký HMAC trong cookie HttpOnly, chặn mặc định, khoá tăng dần khi đoán sai, yêu cầu qua
 * proxy không bao giờ được coi là "trên máy". Khác 9router: không có mật khẩu mặc định; phiên thu hồi được ("đăng xuất
 * mọi máy" và đổi mật khẩu đều thay khoá ký); bộ đếm đoán sai ghi xuống ổ nên khởi động lại không mất.
 *
 * Truy cập ngay trên máy (cổng 127.0.0.1, không có tiêu đề chuyển tiếp) giữ nguyên như trước: link có mã và cookie
 * `pa_session`. Mọi yêu cầu khác phải có phiên `vp_phien` hợp lệ; khi có, cửa này gắn `pa_session` (mã máy chủ) vào
 * tiêu đề của chính yêu cầu ở phía máy chủ, nên trình duyệt ngoài không bao giờ cầm mã máy chủ.
 *
 * Tệp (thư mục `<AI_OFFICE_HOME>`, mặc định `~/.ai-office`):
 * - `secrets/web-dang-nhap.json`: băm scrypt của mật khẩu (Python `ai-office web-tu-xa mat-khau` ghi cùng định dạng).
 * - `secrets/web-khoa-phien`: khoá ký phiên, 32 byte ngẫu nhiên; thay khoá là mọi phiên cũ hết hiệu lực.
 * - `state/web-dang-nhap-sai.json`: bộ đếm đoán sai theo IP.
 * - `web-truy-cap.json`: `{"ten_mien": [...]}` tên miền tunnel được nhận làm Host hợp lệ.
 */

import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';

import type { FastifyInstance, FastifyReply, FastifyRequest } from 'fastify';

import { DANG_NHAP_TRANG_KIEU as KIEU } from './constants.js';
import { cookieTokenValid } from './wsAuth.js';

export const COOKIE_PHIEN = 'vp_phien';
export const PHIEN_GIAY = 30 * 24 * 60 * 60;
export const SO_LAN_SAI_TOI_DA = 5;
export const CAC_BUOC_KHOA_MS = [30_000, 120_000, 600_000, 1_800_000] as const;
export const XOA_DEM_SAU_MS = 60 * 60 * 1000;
export const MAT_KHAU_TOI_THIEU = 8;
const SCRYPT = { N: 16384, r: 8, p: 1, dkLen: 32, maxmem: 64 * 1024 * 1024 };

const TIEU_DE_CHUYEN_TIEP = [
  'x-forwarded-for',
  'forwarded',
  'x-real-ip',
  'cf-connecting-ip',
  'cf-ray',
  'cdn-loop',
  'x-forwarded-host',
  'x-forwarded-proto',
] as const;

/** Đường không cần đăng nhập khi đi từ xa. */
const DUONG_CONG_KHAI = new Set(['GET /dang-nhap', 'POST /api/dang-nhap']);
/** Đường không bao giờ mở qua mạng ngoài, kể cả đã đăng nhập: cửa sổ dòng lệnh, hook, đường nội bộ. */
const TIEN_TO_CHI_TREN_MAY = [
  '/terminal',
  '/api/hooks',
  '/api/usage',
  '/api/internal/',
  '/api/auth/session-cookie',
  '/api/tu-xa/mat-khau',
];
/** Đường chỉ đọc được qua mạng ngoài; đổi (POST...) thì chỉ trên máy: tunnel (bật tắt, mã, cloudflared), bot Telegram, mã Google. */
const TIEN_TO_DOI_CHI_TREN_MAY = [
  '/api/v5/tu-xa',
  '/api/v5/telegram',
  '/api/v6/tao-nhan-vat/ma',
];

export function thuMucAiOffice(env: NodeJS.ProcessEnv = process.env): string {
  const raw = (env['AI_OFFICE_HOME'] ?? '').trim();
  return raw || path.join(os.homedir(), '.ai-office');
}

function tepMatKhau(goc: string): string {
  return path.join(goc, 'secrets', 'web-dang-nhap.json');
}
function tepKhoa(goc: string): string {
  return path.join(goc, 'secrets', 'web-khoa-phien');
}
function tepDemSai(goc: string): string {
  return path.join(goc, 'state', 'web-dang-nhap-sai.json');
}

// ── Tên miền tunnel ─────────────────────────────────────────────

export function docTenMienTunnel(goc: string): string[] {
  try {
    const data = JSON.parse(fs.readFileSync(path.join(goc, 'web-truy-cap.json'), 'utf8')) as {
      ten_mien?: unknown;
    };
    return Array.isArray(data.ten_mien)
      ? data.ten_mien.filter((x): x is string => typeof x === 'string' && x.trim() !== '')
      : [];
  } catch {
    return [];
  }
}

// ── Mật khẩu ─────────────────────────────────────────────────────

interface BanBam {
  thuat_toan: 'scrypt';
  n: number;
  r: number;
  p: number;
  muoi: string;
  bam: string;
  doi_luc?: string;
}

function bamMatKhau(
  matKhau: string,
  muoi: Buffer,
  n = SCRYPT.N,
  r = SCRYPT.r,
  p = SCRYPT.p,
): Buffer {
  return crypto.scryptSync(matKhau.normalize('NFC'), muoi, SCRYPT.dkLen, {
    N: n,
    r,
    p,
    maxmem: SCRYPT.maxmem,
  });
}

export function docBanBam(goc: string): BanBam | null {
  try {
    const d = JSON.parse(fs.readFileSync(tepMatKhau(goc), 'utf8')) as BanBam;
    if (
      d.thuat_toan !== 'scrypt' ||
      !/^[0-9a-f]{32,}$/.test(d.muoi) ||
      !/^[0-9a-f]{64}$/.test(d.bam)
    ) {
      return null;
    }
    return d;
  } catch {
    return null;
  }
}

export function daDatMatKhau(goc: string): boolean {
  return docBanBam(goc) !== null;
}

export function kiemMatKhau(goc: string, matKhau: string): boolean {
  const ban = docBanBam(goc);
  if (!ban || typeof matKhau !== 'string' || !matKhau) return false;
  const tinh = bamMatKhau(matKhau, Buffer.from(ban.muoi, 'hex'), ban.n, ban.r, ban.p);
  const luu = Buffer.from(ban.bam, 'hex');
  return tinh.length === luu.length && crypto.timingSafeEqual(tinh, luu);
}

export function ghiMatKhau(goc: string, matKhau: string): void {
  const muoi = crypto.randomBytes(16);
  const ban: BanBam = {
    thuat_toan: 'scrypt',
    n: SCRYPT.N,
    r: SCRYPT.r,
    p: SCRYPT.p,
    muoi: muoi.toString('hex'),
    bam: bamMatKhau(matKhau, muoi).toString('hex'),
    doi_luc: new Date().toISOString(),
  };
  fs.mkdirSync(path.dirname(tepMatKhau(goc)), { recursive: true });
  fs.writeFileSync(tepMatKhau(goc), JSON.stringify(ban), { encoding: 'utf8', mode: 0o600 });
}

// ── Phiên ────────────────────────────────────────────────────────

function docKhoa(goc: string): Buffer {
  try {
    const hex = fs.readFileSync(tepKhoa(goc), 'utf8').trim();
    if (/^[0-9a-f]{64}$/.test(hex)) return Buffer.from(hex, 'hex');
  } catch {
    // chưa có: tạo dưới đây
  }
  return doiKhoa(goc);
}

/** Thay khoá ký: mọi phiên đã cấp hết hiệu lực ngay. */
export function doiKhoa(goc: string): Buffer {
  const khoa = crypto.randomBytes(32);
  fs.mkdirSync(path.dirname(tepKhoa(goc)), { recursive: true });
  fs.writeFileSync(tepKhoa(goc), khoa.toString('hex'), { encoding: 'utf8', mode: 0o600 });
  return khoa;
}

function b64(buf: Buffer | string): string {
  return Buffer.from(buf).toString('base64url');
}

export function taoPhien(goc: string, bayGio = Date.now()): string {
  const than = b64(
    JSON.stringify({ iat: Math.floor(bayGio / 1000), exp: Math.floor(bayGio / 1000) + PHIEN_GIAY }),
  );
  const ky = b64(crypto.createHmac('sha256', docKhoa(goc)).update(than).digest());
  return `${than}.${ky}`;
}

export function phienHopLe(goc: string, giaTri: string | undefined, bayGio = Date.now()): boolean {
  if (!giaTri) return false;
  const [than, ky, du] = giaTri.split('.');
  if (!than || !ky || du !== undefined) return false;
  const dung = crypto.createHmac('sha256', docKhoa(goc)).update(than).digest();
  let gui: Buffer;
  try {
    gui = Buffer.from(ky, 'base64url');
  } catch {
    return false;
  }
  if (gui.length !== dung.length || !crypto.timingSafeEqual(gui, dung)) return false;
  try {
    const { exp } = JSON.parse(Buffer.from(than, 'base64url').toString('utf8')) as {
      exp?: unknown;
    };
    return typeof exp === 'number' && exp * 1000 > bayGio;
  } catch {
    return false;
  }
}

export function docCookie(header: string | undefined, ten: string): string | undefined {
  if (!header) return undefined;
  for (const phan of header.split(';')) {
    const i = phan.indexOf('=');
    if (i === -1) continue;
    if (phan.slice(0, i).trim() === ten) {
      try {
        return decodeURIComponent(phan.slice(i + 1).trim());
      } catch {
        return undefined;
      }
    }
  }
  return undefined;
}

function cookiePhien(giaTri: string, https: boolean, maxAge = PHIEN_GIAY): string {
  return [
    `${COOKIE_PHIEN}=${giaTri}`,
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    `Max-Age=${maxAge}`,
    ...(https ? ['Secure'] : []),
  ].join('; ');
}

// ── Chống đoán ───────────────────────────────────────────────────

interface DemSai {
  sai: number;
  khoaDen: number;
  bac: number;
  lanSaiCuoi: number;
}

function docDem(goc: string): Record<string, DemSai> {
  try {
    const d = JSON.parse(fs.readFileSync(tepDemSai(goc), 'utf8')) as Record<string, DemSai>;
    return d && typeof d === 'object' ? d : {};
  } catch {
    return {};
  }
}

function ghiDem(goc: string, dem: Record<string, DemSai>): void {
  try {
    fs.mkdirSync(path.dirname(tepDemSai(goc)), { recursive: true });
    fs.writeFileSync(tepDemSai(goc), JSON.stringify(dem), 'utf8');
  } catch {
    // ghi hỏng thì vẫn giữ trong lượt này; không chặn đăng nhập vì lỗi ổ
  }
}

function layDem(dem: Record<string, DemSai>, ip: string, bayGio: number): DemSai | null {
  const e = dem[ip];
  if (!e) return null;
  if (
    e.lanSaiCuoi &&
    bayGio - e.lanSaiCuoi > XOA_DEM_SAU_MS &&
    (!e.khoaDen || bayGio >= e.khoaDen)
  ) {
    delete dem[ip];
    return null;
  }
  return e;
}

export function kiemKhoa(
  goc: string,
  ip: string,
  bayGio = Date.now(),
): { khoa: boolean; conGiay: number } {
  const e = layDem(docDem(goc), ip, bayGio);
  if (!e || !e.khoaDen || e.khoaDen <= bayGio) return { khoa: false, conGiay: 0 };
  return { khoa: true, conGiay: Math.ceil((e.khoaDen - bayGio) / 1000) };
}

export function ghiSai(goc: string, ip: string, bayGio = Date.now()): { conLan: number } {
  const dem = docDem(goc);
  const e = layDem(dem, ip, bayGio) ?? { sai: 0, khoaDen: 0, bac: 0, lanSaiCuoi: 0 };
  e.sai += 1;
  e.lanSaiCuoi = bayGio;
  if (e.sai >= SO_LAN_SAI_TOI_DA) {
    e.khoaDen = bayGio + CAC_BUOC_KHOA_MS[Math.min(e.bac, CAC_BUOC_KHOA_MS.length - 1)];
    e.bac += 1;
    e.sai = 0;
  }
  dem[ip] = e;
  ghiDem(goc, dem);
  return { conLan: Math.max(0, SO_LAN_SAI_TOI_DA - e.sai) };
}

export function ghiDung(goc: string, ip: string): void {
  const dem = docDem(goc);
  if (dem[ip]) {
    delete dem[ip];
    ghiDem(goc, dem);
  }
}

// ── Nhận diện yêu cầu ────────────────────────────────────────────

function laLoopback(ip: string | undefined): boolean {
  if (!ip) return false;
  const s = ip.replace(/^::ffff:/i, '');
  return s === '127.0.0.1' || s === '::1' || s.startsWith('127.');
}

function laTenMayLoopback(host: string | undefined): boolean {
  if (!host) return true; // không có Host: chỉ có thể là trình khách trên máy
  let ten = host.trim().toLowerCase();
  if (ten.startsWith('[')) ten = ten.slice(1, ten.indexOf(']'));
  else if (ten.split(':').length === 2) ten = ten.split(':')[0] ?? '';
  return ten === 'localhost' || ten === '::1' || laLoopback(ten);
}

/** Yêu cầu đến từ xa: không phải từ chính máy, hoặc đi qua proxy/tunnel (có tiêu đề chuyển tiếp), hoặc Host lạ. */
export function laTuXa(request: FastifyRequest): boolean {
  if (!laLoopback(request.socket?.remoteAddress ?? request.ip)) return true;
  for (const ten of TIEU_DE_CHUYEN_TIEP) {
    if (request.headers[ten] !== undefined) return true;
  }
  return !laTenMayLoopback(request.headers.host);
}

/** IP thật của người gửi: qua cloudflared (đến từ chính máy) thì tin `CF-Connecting-IP`; không thì địa chỉ kết nối. */
export function ipNguoiGui(request: FastifyRequest): string {
  const ketNoi = request.socket?.remoteAddress ?? request.ip ?? 'khong-ro';
  if (laLoopback(ketNoi)) {
    const cf = request.headers['cf-connecting-ip'];
    if (typeof cf === 'string' && cf.trim()) return cf.trim();
    const xff = request.headers['x-forwarded-for'];
    if (typeof xff === 'string' && xff.trim()) return xff.split(',')[0]!.trim();
  }
  return ketNoi;
}

function laHttps(request: FastifyRequest): boolean {
  return request.headers['x-forwarded-proto'] === 'https';
}

function cungNguon(request: FastifyRequest): boolean {
  const origin = request.headers.origin;
  const host = request.headers['x-forwarded-host'] ?? request.headers.host;
  if (typeof origin !== 'string' || typeof host !== 'string') return false;
  try {
    return new URL(origin).host.toLowerCase() === host.split(',')[0]!.trim().toLowerCase();
  } catch {
    return false;
  }
}

function duongCua(url: string): string {
  return (url.split('?', 1)[0] ?? '/') || '/';
}

function coMaTrenUrl(url: string): boolean {
  const q = url.indexOf('?');
  if (q === -1) return false;
  return url
    .slice(q + 1)
    .split('&')
    .some((p) => {
      try {
        return decodeURIComponent((p.split('=', 1)[0] ?? '').replace(/\+/g, ' ')) === 'token';
      } catch {
        return true;
      }
    });
}

/** Bỏ mọi chứng cứ quyền do trình duyệt ngoài tự gửi (cookie mã máy chủ, Bearer); gắn mã máy chủ nếu đã đăng nhập. */
function ganLaiQuyen(request: FastifyRequest, maMayChu: string | null): void {
  const giu = (request.headers.cookie ?? '')
    .split(';')
    .map((p) => p.trim())
    .filter((p) => p && !/^(pa_session|__Host-pa_priv)=/.test(p));
  if (maMayChu) giu.push(`pa_session=${encodeURIComponent(maMayChu)}`);
  if (giu.length) request.headers.cookie = giu.join('; ');
  else delete request.headers.cookie;
  delete request.headers.authorization;
}

// ── Cửa chặn ─────────────────────────────────────────────────────

export interface TuyChonDangNhap {
  /** Thư mục `<AI_OFFICE_HOME>`. */
  goc: string;
  /** Mã máy chủ (cookie `pa_session`) gắn vào yêu cầu đã đăng nhập. */
  maMayChu: string;
}

/** Đăng ký cửa chặn yêu cầu từ xa và các đường đăng nhập. Gọi ngay sau khi tạo Fastify, trước mọi đường khác. */
export function dangKyDangNhapTuXa(app: FastifyInstance, tuy: TuyChonDangNhap): void {
  const { goc, maMayChu } = tuy;

  app.addHook('onRequest', async (request, reply) => {
    if (!laTuXa(request)) return;
    const duong = duongCua(request.url);
    const chiTrenMay =
      TIEN_TO_CHI_TREN_MAY.some((t) => duong === t.replace(/\/$/, '') || duong.startsWith(t)) ||
      (request.method !== 'GET' &&
        request.method !== 'HEAD' &&
        TIEN_TO_DOI_CHI_TREN_MAY.some((t) => duong.startsWith(t)));
    if (chiTrenMay) {
      reply.code(403).send({ ok: false, error: 'Chỉ dùng được ngay trên máy chủ.' });
      return reply;
    }
    if (coMaTrenUrl(request.url)) {
      reply.code(403).send({
        ok: false,
        error: 'Không dùng link có mã qua mạng ngoài: hãy đăng nhập bằng mật khẩu.',
      });
      return reply;
    }
    if (DUONG_CONG_KHAI.has(`${request.method} ${duong}`)) {
      ganLaiQuyen(request, null);
      return;
    }
    const daDangNhap =
      daDatMatKhau(goc) && phienHopLe(goc, docCookie(request.headers.cookie, COOKIE_PHIEN));
    if (!daDangNhap) {
      const muonTrang =
        request.method === 'GET' &&
        !duong.startsWith('/api/') &&
        duong !== '/ws' &&
        String(request.headers.accept ?? '').includes('text/html');
      if (muonTrang || (request.method === 'GET' && duong === '/')) {
        reply.code(302).header('Location', '/dang-nhap').send();
      } else {
        reply.code(401).send({ ok: false, error: 'Cần đăng nhập.' });
      }
      return reply;
    }
    // Đã đăng nhập: phiên gắn với đúng tên miền này (cookie), nên chỉ còn kiểm cùng nguồn cho yêu cầu đổi dữ liệu
    // và WebSocket, rồi cho yêu cầu đi tiếp như yêu cầu trên máy. Tên miền tunnel (kể cả *.trycloudflare.com đổi mỗi lần
    // chạy) vì thế không cần nằm trong danh sách Host cho phép.
    const doiDuLieu = request.method !== 'GET' && request.method !== 'HEAD';
    if (
      (doiDuLieu || duong === '/ws') &&
      request.headers.origin !== undefined &&
      !cungNguon(request)
    ) {
      reply.code(403).send({ ok: false, error: 'Yêu cầu không cùng trang.' });
      return reply;
    }
    ganLaiQuyen(request, maMayChu);
    const cong = request.socket?.localPort;
    const mayTrong = cong ? `127.0.0.1:${cong}` : '127.0.0.1';
    request.headers.host = mayTrong;
    if (request.headers.origin !== undefined) request.headers.origin = `http://${mayTrong}`;
  });

  app.get('/dang-nhap', async (_request, reply) => {
    guiTrang(reply, trangDangNhap(daDatMatKhau(goc)));
  });

  app.post('/api/dang-nhap', async (request, reply) => {
    if (!cungNguon(request)) {
      reply.code(403).send({ ok: false, error: 'Yêu cầu không cùng trang.' });
      return;
    }
    if (!daDatMatKhau(goc)) {
      reply.code(403).send({
        ok: false,
        error: 'Chưa đặt mật khẩu. Người cài đặt cần đặt mật khẩu trên máy chủ trước.',
      });
      return;
    }
    const ip = ipNguoiGui(request);
    const khoa = kiemKhoa(goc, ip);
    if (khoa.khoa) {
      reply
        .code(429)
        .header('Retry-After', String(khoa.conGiay))
        .send({
          ok: false,
          error: `Sai quá nhiều lần. Thử lại sau ${khoa.conGiay} giây.`,
          con_giay: khoa.conGiay,
        });
      return;
    }
    const matKhau = String((request.body as { mat_khau?: unknown } | null)?.mat_khau ?? '');
    if (!kiemMatKhau(goc, matKhau)) {
      const { conLan } = ghiSai(goc, ip);
      const sau = kiemKhoa(goc, ip);
      if (sau.khoa) {
        reply
          .code(429)
          .header('Retry-After', String(sau.conGiay))
          .send({
            ok: false,
            error: `Sai quá nhiều lần. Thử lại sau ${sau.conGiay} giây.`,
            con_giay: sau.conGiay,
          });
        return;
      }
      reply
        .code(401)
        .send({ ok: false, error: `Sai mật khẩu. Còn ${conLan} lần thử trước khi bị khoá tạm.` });
      return;
    }
    ghiDung(goc, ip);
    reply
      .header('Set-Cookie', cookiePhien(taoPhien(goc), laHttps(request)))
      .header('Cache-Control', 'no-store')
      .send({ ok: true });
  });

  // Đặt hoặc đặt lại mật khẩu từ trang Cài đặt trên chính máy chủ (đường này bị chặn khi đi từ xa). Cần cookie mã
  // máy chủ của trình duyệt chủ trên máy: một lệnh curl của AI tới 127.0.0.1 không có, nên không đặt được.
  app.get('/api/tu-xa/trang-thai-dang-nhap', async (_request, reply) => {
    reply
      .header('Cache-Control', 'no-store')
      .send({ ok: true, da_dat_mat_khau: daDatMatKhau(goc) });
  });

  app.post('/api/tu-xa/mat-khau', async (request, reply) => {
    if (!cungNguon(request) || !cookieTokenValid(request.headers.cookie, maMayChu)) {
      reply
        .code(403)
        .send({ ok: false, error: 'Chỉ chủ văn phòng trên máy chủ mới đặt được mật khẩu.' });
      return;
    }
    const moi = String((request.body as { moi?: unknown } | null)?.moi ?? '');
    if (moi.length < MAT_KHAU_TOI_THIEU) {
      reply
        .code(400)
        .send({ ok: false, error: `Mật khẩu cần ít nhất ${MAT_KHAU_TOI_THIEU} ký tự.` });
      return;
    }
    ghiMatKhau(goc, moi);
    doiKhoa(goc); // đặt lại mật khẩu thì mọi máy đang đăng nhập phải vào lại
    reply.send({ ok: true });
  });

  app.get('/tai-khoan', async (request, reply) => {
    guiTrang(reply, trangTaiKhoan(laTuXa(request)));
  });

  app.post('/api/dang-xuat', async (request, reply) => {
    if (!cungNguon(request)) {
      reply.code(403).send({ ok: false, error: 'Yêu cầu không cùng trang.' });
      return;
    }
    reply.header('Set-Cookie', cookiePhien('', laHttps(request), 0)).send({ ok: true });
  });

  app.post('/api/dang-xuat-moi-may', async (request, reply) => {
    if (!cungNguon(request)) {
      reply.code(403).send({ ok: false, error: 'Yêu cầu không cùng trang.' });
      return;
    }
    doiKhoa(goc);
    reply.header('Set-Cookie', cookiePhien('', laHttps(request), 0)).send({ ok: true });
  });

  app.post('/api/doi-mat-khau', async (request, reply) => {
    if (!cungNguon(request)) {
      reply.code(403).send({ ok: false, error: 'Yêu cầu không cùng trang.' });
      return;
    }
    const ip = ipNguoiGui(request);
    const khoa = kiemKhoa(goc, ip);
    if (khoa.khoa) {
      reply
        .code(429)
        .send({ ok: false, error: `Sai quá nhiều lần. Thử lại sau ${khoa.conGiay} giây.` });
      return;
    }
    const body = (request.body ?? {}) as { cu?: unknown; moi?: unknown };
    const cu = String(body.cu ?? '');
    const moi = String(body.moi ?? '');
    if (!kiemMatKhau(goc, cu)) {
      ghiSai(goc, ip);
      reply.code(401).send({ ok: false, error: 'Mật khẩu hiện tại không đúng.' });
      return;
    }
    if (moi.length < MAT_KHAU_TOI_THIEU) {
      reply
        .code(400)
        .send({ ok: false, error: `Mật khẩu mới cần ít nhất ${MAT_KHAU_TOI_THIEU} ký tự.` });
      return;
    }
    ghiDung(goc, ip);
    ghiMatKhau(goc, moi);
    doiKhoa(goc); // mọi máy khác phải đăng nhập lại bằng mật khẩu mới
    reply.header('Set-Cookie', cookiePhien(taoPhien(goc), laHttps(request))).send({ ok: true });
  });
}

// ── Trang ────────────────────────────────────────────────────────

function guiTrang(reply: FastifyReply, html: string): void {
  reply
    .header('Content-Type', 'text/html; charset=utf-8')
    .header('Cache-Control', 'no-store')
    .header('X-Frame-Options', 'DENY')
    .header(
      'Content-Security-Policy',
      "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'",
    )
    .send(html);
}

function trangDangNhap(daDat: boolean): string {
  if (!daDat) {
    return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Văn phòng AI</title><style>${KIEU}</style></head><body><main><h1>Văn phòng AI</h1>
<p>Trang này chưa mở cho truy cập từ xa. Người cài đặt cần đặt mật khẩu trên máy chủ trước.</p></main></body></html>`;
  }
  return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Đăng nhập · Văn phòng AI</title><style>${KIEU}</style></head><body><main>
<h1>Văn phòng AI</h1><p>Anh/chị nhập mật khẩu để vào văn phòng.</p>
<form id="f"><label for="mk">Mật khẩu</label><input id="mk" type="password" autocomplete="current-password" required autofocus>
<button type="submit">Đăng nhập</button><div id="loi" role="alert"></div></form></main>
<script>
const f=document.getElementById('f'),loi=document.getElementById('loi');
f.addEventListener('submit',async(e)=>{e.preventDefault();loi.textContent='';
try{const r=await fetch('/api/dang-nhap',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
body:JSON.stringify({mat_khau:document.getElementById('mk').value})});
const d=await r.json().catch(()=>({}));if(r.ok&&d.ok){location.replace('/');return}
loi.textContent=d.error||'Chưa đăng nhập được, anh/chị thử lại.';}catch{loi.textContent='Mất kết nối, anh/chị thử lại.'}});
</script></body></html>`;
}

function trangTaiKhoan(tuXa: boolean): string {
  return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tài khoản · Văn phòng AI</title><style>${KIEU}</style></head><body><main>
<h1>Tài khoản</h1><p><a href="/">← Về văn phòng</a></p>
<form id="doi"><label for="cu">Mật khẩu hiện tại</label><input id="cu" type="password" autocomplete="current-password" required>
<label for="moi">Mật khẩu mới (ít nhất ${MAT_KHAU_TOI_THIEU} ký tự)</label><input id="moi" type="password" autocomplete="new-password" minlength="${MAT_KHAU_TOI_THIEU}" required>
<button type="submit">Đổi mật khẩu</button></form>
<hr>${tuXa ? '<button class="phu" id="ra">Đăng xuất máy này</button>' : ''}
<button class="phu" id="ra-het">Đăng xuất mọi máy</button>
<div id="loi" role="alert"></div><div id="ok" role="status"></div></main>
<script>
const loi=document.getElementById('loi'),ok=document.getElementById('ok');
async function gui(duong,body){loi.textContent='';ok.textContent='';
const r=await fetch(duong,{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify(body||{})});
const d=await r.json().catch(()=>({}));if(!r.ok||!d.ok){loi.textContent=d.error||'Chưa làm được, anh/chị thử lại.';return false}return true}
document.getElementById('doi').addEventListener('submit',async(e)=>{e.preventDefault();
if(await gui('/api/doi-mat-khau',{cu:document.getElementById('cu').value,moi:document.getElementById('moi').value})){
ok.textContent='Đã đổi mật khẩu. Các máy khác phải đăng nhập lại.';e.target.reset()}});
const ra=document.getElementById('ra');if(ra)ra.addEventListener('click',async()=>{if(await gui('/api/dang-xuat'))location.replace('/dang-nhap')});
document.getElementById('ra-het').addEventListener('click',async()=>{if(await gui('/api/dang-xuat-moi-may')){
ok.textContent='Đã đăng xuất mọi máy.';${tuXa ? "location.replace('/dang-nhap');" : ''}}});
</script></body></html>`;
}
