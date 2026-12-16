// typescript ~5.9 / src/portal-v2/components/ceo-chat/ceoChatApi.ts / Owner ↔ CEO conversation: keyset pages + merge (docs/24)
import { getJson, normalizeNfc, postJson } from '@v2/api/portalApi.js';

/** One message of the conversation: the owner's (`chu`), a system event (`he_thong`) or the CEO's reply. */
export interface CeoChatItem {
  khoa: string;
  nguon: 'chu' | 'he_thong' | 'ceo';
  id: number;
  loai: string;
  noi_dung: string;
  luc: string;
  inbox_id: number | null;
  da_nhan_luc: string | null;
}

export interface CeoChatCursors {
  truoc_o: number | null;
  truoc_r: number | null;
  sau_o: number | null;
  sau_r: number | null;
}

export interface CeoChatPage {
  ok: boolean;
  tin: CeoChatItem[];
  con_cu: boolean | null;
  con_moi: boolean | null;
  con_tro: CeoChatCursors;
  truc_ban?: { online: boolean; state: string; pending: number };
}

export const CEO_CHAT_API = '/api/v5/truc-ban/hoi-thoai';
export const CEO_SEND_API = '/api/v5/truc-ban/lenh';
export const CEO_CHAT_PAGE_SIZE = 30;
export const CEO_CHAT_POLL_MS = 4000;
/** Distance from the bottom (px) under which new messages keep the view pinned to the end. */
export const CEO_CHAT_PIN_PX = 80;
/** Scrolling this close to the top loads the next page of older messages. */
export const CEO_CHAT_TOP_PX = 120;
/** A burst of new messages is read in at most this many pages per poll. */
export const MAX_NEWER_ROUNDS = 5;

/** One-tap questions; they go to the CEO like a typed directive, except the approvals one, which opens that page. */
export const CEO_CHAT_PRESETS = [
  'Báo cáo tiến độ hôm nay',
  'Ai đang vướng việc?',
  'Có gì chờ tôi duyệt?',
  'Tổng kết hiệu quả tuần',
] as const;
export const OPEN_APPROVALS_PRESET = 'Có gì chờ tôi duyệt?';

export const REPLY_KIND_LABELS: Record<string, string> = {
  tra_loi: 'Trả lời',
  de_xuat: 'Đề xuất',
  tien_do: 'Tiến độ',
  loi: 'Lỗi',
  hoan_tat: 'Hoàn tất',
};

export const SYSTEM_KIND_LABELS: Record<string, string> = {
  web_duyet: 'Chủ duyệt đề xuất',
  web_he_thong: 'Hệ thống',
  wiki_approved: 'Duyệt wiki',
  wiki_draft_requested: 'Yêu cầu soạn wiki',
  ceo_task_verdict: 'Phán quyết phiếu',
};

export function replyKindLabel(kind: string): string {
  return REPLY_KIND_LABELS[kind] ?? 'Trả lời';
}

export function systemKindLabel(kind: string): string {
  return SYSTEM_KIND_LABELS[kind] ?? 'Hệ thống';
}

/** `[WEB-CRM] …` / `[LỆNH TỪ WEB …]` wrappers are for the CEO chat; the owner reads the sentence inside. */
export function cleanSystemText(text: string): string {
  return text
    .replace(/\[LỆNH TỪ WEB[^\]]*\]/g, '')
    .replace(/\[HẾT LỆNH[^\]]*\]/g, '')
    .replace(/\[WEB-CRM\]\s*/g, '')
    .trim();
}

export function chatQuery(params: Partial<CeoChatCursors> & { gioi_han?: number }): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined) qs.set(key, String(value));
  }
  const tail = qs.toString();
  return tail ? `${CEO_CHAT_API}?${tail}` : CEO_CHAT_API;
}

function sortKey(item: CeoChatItem): [number, number, number] {
  const t = Date.parse(item.luc);
  return [Number.isNaN(t) ? 0 : t, item.nguon === 'ceo' ? 1 : 0, item.id];
}

/** Union by `khoa` (a newer copy replaces the old one, e.g. a delivery time arrived), oldest first. */
export function mergeChatItems(current: CeoChatItem[], incoming: CeoChatItem[]): CeoChatItem[] {
  const byKey = new Map<string, CeoChatItem>();
  for (const item of current) byKey.set(item.khoa, item);
  for (const item of incoming) byKey.set(item.khoa, item);
  return [...byKey.values()].sort((a, b) => {
    const ka = sortKey(a);
    const kb = sortKey(b);
    return ka[0] - kb[0] || ka[1] - kb[1] || ka[2] - kb[2];
  });
}

/**
 * Where the "newer" poll starts in `channel_outbox`: just before the oldest owner message the CEO has not
 * received yet (so its "CEO đã nhận" shows up), else after the newest one seen.
 */
export function outboxPollFloor(items: CeoChatItem[], newestSeen: number): number {
  const waiting = items.filter((m) => m.nguon === 'chu' && !m.da_nhan_luc).map((m) => m.id);
  return waiting.length > 0 ? Math.min(...waiting) - 1 : newestSeen;
}

export function formatChatTime(iso: string, now: Date = new Date()): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const hm = d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  const sameDay = d.toDateString() === now.toDateString();
  return sameDay ? hm : `${hm} ${d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })}`;
}

export function fetchCeoChatPage(
  params: Partial<CeoChatCursors> & { gioi_han?: number },
  fetchImpl: typeof fetch = fetch,
) {
  return getJson<CeoChatPage>(chatQuery({ gioi_han: CEO_CHAT_PAGE_SIZE, ...params }), fetchImpl);
}

export function sendCeoDirective(text: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; inbox_id?: number; ghi_chu?: string; detail?: string }>(
    CEO_SEND_API,
    { noi_dung: normalizeNfc(text.trim()), loai: 'chi_dao' },
    fetchImpl,
  );
}
