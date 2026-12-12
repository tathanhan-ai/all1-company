// typescript ~5.9 / src/portal-v2/components/org-chart/sessionTreeApi.ts / Claude Desktop chat tree (docs/21 giai đoạn 3)
import { getJson } from '@v2/api/portalApi.js';

export interface SessionTreeNode {
  ten: string;
  nam_duoi: string;
  vai: string;
  local_id: string;
  ma_phien: string;
  bo_nao: string;
  mo_ngay: string;
  trang_thai_so: string;
  trang_thai: string;
  lan_cuoi: string | null;
  nguon: 'so_phien' | 'dang_ky_phien';
  truc_ban: boolean;
  children: SessionTreeNode[];
}

/** What the watchdog is doing / what the owner should do so the Trực ban is on duty (docs/21 giai đoạn 4). */
export interface DesktopConnection {
  viec: 'on' | 'can_dang_nhap' | 'chua_nhan_ca' | 'mo_desktop' | 'goi_lai' | 'dang_cho' | 'can_chu' | string;
  ghi_chu: string;
  link?: string;
  mo_doan_chat_moi?: string;
  may?: { gui: boolean | null; desktop_chay: boolean | null };
  watchdog?: { viec: string; ghi_chu: string; lan_cuoi: string } | null;
}

/**
 * Step "Mở đội ngay": the owner approved the team on the web, but some department chats are not open yet.
 * Claude Desktop only opens a new chat in a turn the owner starts, so the CEO chat waits for that click.
 */
export interface TeamOpenStatus {
  doi_da_duyet: boolean;
  phong: { phong: string; doan_chat: string; truong_phong: string; da_mo: boolean }[];
  con_thieu: string[];
  /** Thành viên đang bật chưa có đoạn chat, và vai chưa bật sẽ được mở sẵn. Máy chủ cũ chưa gửi. */
  thanh_vien_thieu?: string[];
  cho_goi_thieu?: string[];
  cho_mo_doi: boolean;
  nut: string;
  ceo_local_id: string;
  ceo_link: string;
}

export interface SessionTreePayload {
  ok: boolean;
  thuong_hieu: string;
  thu_muc: string;
  co_so_phien: boolean;
  cay: SessionTreeNode[];
  truc_ban: { online: boolean; state: string; pending: number };
  ket_noi?: DesktopConnection | null;
  mo_doi?: TeamOpenStatus | null;
}

export const TEAM_OPEN_POLL_MS = 10000;
export const TEAM_OPEN_DEFAULT_BUTTON = 'Mở đội ngay';

/** What the owner must do so the approved team gets its chats; null when nothing is waiting. */
export function teamOpenNotice(
  status: TeamOpenStatus | null | undefined,
): { title: string; body: string; link: string } | null {
  if (!status?.cho_mo_doi || status.con_thieu.length === 0) return null;
  const button = status.nut || TEAM_OPEN_DEFAULT_BUTTON;
  const vaoViec = [...status.con_thieu, ...(status.thanh_vien_thieu ?? [])];
  const choGoi = status.cho_goi_thieu?.length ?? 0;
  return {
    title: 'Bước cuối: mở đoạn chat cho đội',
    body:
      `Đội đã duyệt nhưng ${vaoViec.join(', ')} chưa có đoạn chat. ` +
      `Trên Claude Desktop, vào đoạn chat CEO và bấm "${button}" ` +
      `(không thấy nút thì gõ "${button}" rồi nhấn Enter). ` +
      'App chỉ cho mở đoạn chat mới khi chính chủ bấm, nên em mở sẵn cả đội trong một lần bấm này' +
      (choGoi > 0 ? `, kèm ${choGoi} nhân sự chờ gọi khi cần.` : '.'),
    link: status.ceo_link || '',
  };
}

/** Steps the watchdog takes by itself: the owner only waits. */
export const AUTOMATIC_STEPS = new Set(['mo_desktop', 'goi_lai', 'dang_cho']);

export const SESSION_TREE_API = '/api/v5/cay-phien';
export const SESSION_TREE_POLL_MS = 5000;

export type SessionStateTone = 'busy' | 'idle' | 'waiting' | 'off' | 'unknown';

export const SESSION_STATE_META: Record<string, { label: string; tone: SessionStateTone }> = {
  dang_lam: { label: 'Đang làm', tone: 'busy' },
  cho_lenh: { label: 'Đang trực, chờ lệnh', tone: 'waiting' },
  ranh: { label: 'Rảnh', tone: 'idle' },
  nghi_truc: { label: 'Nghỉ trực', tone: 'off' },
  da_dong: { label: 'Đã đóng', tone: 'off' },
  chua_ro: { label: 'Chưa có tín hiệu', tone: 'unknown' },
};

export function sessionStateMeta(state: string): { label: string; tone: SessionStateTone } {
  return SESSION_STATE_META[state] ?? SESSION_STATE_META.chua_ro;
}

export function countSessions(nodes: SessionTreeNode[]): number {
  return nodes.reduce((sum, n) => sum + 1 + countSessions(n.children), 0);
}

export function fetchSessionTree(fetchImpl: typeof fetch = fetch) {
  return getJson<SessionTreePayload>(SESSION_TREE_API, fetchImpl);
}
