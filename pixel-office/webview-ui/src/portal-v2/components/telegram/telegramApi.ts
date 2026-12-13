// typescript ~5.9 / src/portal-v2/components/telegram/telegramApi.ts / Cài bot Telegram của chủ ngay trên web
import { getJson, postJson } from '@v2/api/portalApi.js';
import QRCode from 'qrcode';

export const TELEGRAM_API = '/api/v5/telegram';
export const TELEGRAM_POLL_MS = 3000;

export interface TelegramStatus {
  ok: boolean;
  da_co_token: boolean;
  bot: string;
  da_ghep: boolean;
  ten_chu: string;
  dang_cho_ghep: boolean;
  /** Công tắc trong thẻ. */
  bat: boolean;
  /** Tiến trình giữ bot (tác vụ AI-Office-Telegram) còn sống, kể cả khi bot đang tắt. */
  giu_song: boolean;
  /** Bot đang nhận tin từ Telegram. */
  dang_chay: boolean;
  loi: string;
}

export interface MaGhep {
  ma: string;
  bot: string;
  giay: number;
  lien_ket: string;
}

export interface TelegramView {
  label: string;
  tone: 'ready' | 'busy' | 'error' | 'idle';
}

/** Nhãn trạng thái trên thẻ (thuần, test được). */
export function telegramView(s: TelegramStatus | null): TelegramView {
  if (!s) return { label: 'Chưa đọc được trạng thái', tone: 'idle' };
  if (!s.da_co_token) return { label: 'Chưa cài', tone: 'idle' };
  if (!s.bat) return { label: 'Đang tắt', tone: 'idle' };
  if (s.loi) return { label: 'Bot báo lỗi', tone: 'error' };
  if (!s.dang_chay) return { label: 'Đang khởi động bot...', tone: 'busy' };
  if (!s.da_ghep) return { label: 'Chờ ghép điện thoại', tone: 'busy' };
  return { label: 'Đang chạy', tone: 'ready' };
}

const MA_BOT = /^\d{5,15}:[A-Za-z0-9_-]{30,64}$/;

/** Mã bot trong chữ vừa dán: đúng mã, hoặc nguyên tin nhắn của @BotFather. Không thấy hoặc thấy nhiều mã: ''. */
export function timMaBot(text: string): string {
  // Cắt thành từng cụm rồi so, không dùng lookbehind: Safari cũ gặp lookbehind là hỏng cả trang.
  const thay = [...new Set((text.match(/[A-Za-z0-9_:-]+/g) ?? []).filter((x) => MA_BOT.test(x)))];
  return thay.length === 1 ? (thay[0] ?? '') : '';
}

type KetQua = { ok: boolean; status: number; data: Record<string, unknown> };

export function fetchTelegram(fetchImpl: typeof fetch = fetch): Promise<TelegramStatus | null> {
  return getJson<TelegramStatus>(TELEGRAM_API, fetchImpl);
}

export function caiBot(ma: string, fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TELEGRAM_API}/cai`, { ma }, fetchImpl);
}

export function batBot(bat: boolean, fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TELEGRAM_API}/bat`, { bat }, fetchImpl);
}

export function taoMaGhep(fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TELEGRAM_API}/ma-ghep`, {}, fetchImpl);
}

/** Đọc mã ghép trong câu trả lời của máy chủ; thiếu phần nào thì null. */
export function docMaGhep(data: unknown): MaGhep | null {
  const d = (data ?? {}) as Record<string, unknown>;
  if (typeof d['ma'] !== 'string' || !d['ma']) return null;
  return {
    ma: d['ma'],
    bot: typeof d['bot'] === 'string' ? d['bot'] : '',
    giay: typeof d['giay'] === 'number' ? d['giay'] : 600,
    lien_ket: typeof d['lien_ket'] === 'string' ? d['lien_ket'] : '',
  };
}

/** Ảnh QR mở bot trên điện thoại kèm mã ghép. Chỉ nhận đúng liên kết t.me do máy chủ tạo. */
export async function taoQrGhep(lienKet: string): Promise<string | null> {
  if (!/^https:\/\/t\.me\/[A-Za-z0-9_]+\?start=\d{6}$/.test(lienKet)) return null;
  const svg = await QRCode.toString(lienKet, { type: 'svg', errorCorrectionLevel: 'M', margin: 2 });
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
