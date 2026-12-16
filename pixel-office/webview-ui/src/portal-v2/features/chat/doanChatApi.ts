// typescript ~5.9 / src/portal-v2/features/chat/doanChatApi.ts / Đoạn chat Claude Desktop của một nhân sự: đọc từng trang, nhắn thẳng vào đoạn
import { getJson, postJson } from '@v2/api/portalApi.js';

export type LoaiTin = 'chu' | 'dong_nghiep' | 'danh_thuc' | 'vai' | 'loi';

export interface TinDoanChat {
  id: string;
  loai: LoaiTin;
  /** Tên đồng nghiệp nhắn, hoặc lý do đánh thức. */
  tu: string;
  noi_dung: string;
  luc: string;
}

export interface TinChoNhan {
  id: string;
  noi_dung: string;
  luc: string;
}

export interface TrangDoanChat {
  ok: boolean;
  co_doan_chat: boolean;
  phien: string;
  trang_thai: 'cho_lenh' | 'dang_lam' | 'nghi';
  link: string | null;
  cho_nhan: TinChoNhan[];
  tin: TinDoanChat[];
  con_cu: boolean | null;
  truoc: number | null;
  sau: number | null;
  lam_lai: boolean;
}

export const NHIP_HOI_DOAN_CHAT_MS = 4000;

export function urlDoanChat(slug: string, hoi: { phien?: string; truoc?: number; sau?: number }): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(hoi)) if (v !== undefined && v !== '') q.set(k, String(v));
  const duoi = q.toString();
  return `/api/v6/nhan-su/${encodeURIComponent(slug)}/doan-chat${duoi ? `?${duoi}` : ''}`;
}

export function layTrangDoanChat(
  slug: string,
  hoi: { phien?: string; truoc?: number; sau?: number } = {},
  fetchImpl: typeof fetch = fetch,
) {
  return getJson<TrangDoanChat>(urlDoanChat(slug, hoi), fetchImpl);
}

export function nhanVai(slug: string, noiDung: string, fetchImpl: typeof fetch = fetch) {
  return postJson(
    `/api/v6/nhan-su/${encodeURIComponent(slug)}/nhan`,
    { noi_dung: noiDung },
    fetchImpl,
  ) as unknown as Promise<{
    ok: boolean;
    status: number;
    data: { ok?: boolean; da_gui?: boolean; detail?: string };
  }>;
}

/** Gộp tin theo mã; mã là vị trí trong bản ghi nên thứ tự số chính là thứ tự thời gian. */
export function gopTin(cu: readonly TinDoanChat[], moi: readonly TinDoanChat[]): TinDoanChat[] {
  const theoMa = new Map(cu.map((t) => [t.id, t]));
  for (const t of moi) theoMa.set(t.id, t);
  const so = (id: string): [number, number] => {
    const [a, b] = id.split('.');
    return [Number(a), Number(b ?? 0)];
  };
  return [...theoMa.values()].sort((x, y) => {
    const [a, b] = so(x.id);
    const [c, d] = so(y.id);
    return a - c || b - d;
  });
}

export function cauTrangThai(t: Pick<TrangDoanChat, 'co_doan_chat' | 'trang_thai'>, ten: string): string {
  if (t.trang_thai === 'dang_lam') return `${ten} đang làm việc. Tin của anh/chị được nhận khi xong lượt này.`;
  if (t.trang_thai === 'cho_lenh') return `${ten} đang chờ việc, nhận tin trong vài giây.`;
  return t.co_doan_chat
    ? `Đoạn chat của ${ten} đang đóng. Tin được giữ lại, CEO chuyển giúp khi đang trực.`
    : `${ten} chưa có đoạn chat trong Claude Desktop. Tin được giữ lại, CEO chuyển giúp khi đang trực.`;
}
