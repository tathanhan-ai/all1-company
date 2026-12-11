// typescript ~5.9 / src/portal-v2/components/tu-xa/tuXaApi.ts / Truy cập từ xa qua Cloudflare Tunnel (công tắc + mật khẩu)
import { getJson, postJson } from '@v2/api/portalApi.js';
import QRCode from 'qrcode';

export const TU_XA_API = '/api/v5/tu-xa';
/** Đặt mật khẩu: cổng 3100 lo (dangNhapTuXa.ts), chỉ trên máy chủ. */
export const TU_XA_MAT_KHAU_API = '/api/tu-xa/mat-khau';
export const TU_XA_POLL_MS = 3000;
export const MAT_KHAU_TOI_THIEU = 8;

export type CheDoTunnel = 'quick' | 'named';

export interface TuXaStatus {
  ok: boolean;
  tunnel_bat: boolean;
  che_do: CheDoTunnel;
  ten_mien: string;
  co_ma_tunnel: boolean;
  cloudflared: boolean;
  da_dat_mat_khau: boolean;
  dang_chay: boolean;
  dia_chi: string;
  ket_noi_xong: boolean;
  dang_cai_cloudflared?: boolean;
  loi_cai_cloudflared?: string;
}

export interface TuXaView {
  label: string;
  tone: 'ready' | 'busy' | 'error' | 'idle';
  /** Bấm Bật được chưa; nếu chưa thì `thieu` nói thiếu gì. */
  batDuoc: boolean;
  thieu: string[];
}

/** Trang này đang mở ngay trên máy chủ (127.0.0.1/localhost) hay qua tunnel. */
export function laTrenMayChu(hostname: string): boolean {
  const h = hostname.toLowerCase();
  return h === 'localhost' || h === '::1' || h === '[::1]' || h.startsWith('127.');
}

/** Trạng thái hiện trên thẻ (thuần, test được). */
export function tuXaView(s: TuXaStatus | null): TuXaView {
  if (!s) return { label: 'Chưa đọc được trạng thái', tone: 'idle', batDuoc: false, thieu: [] };
  const thieu: string[] = [];
  if (!s.da_dat_mat_khau) thieu.push('mật khẩu');
  if (!s.cloudflared) thieu.push('cloudflared');
  if (s.che_do === 'named' && !s.ten_mien) thieu.push('tên miền');
  if (s.che_do === 'named' && !s.co_ma_tunnel) thieu.push('mã tunnel');
  const batDuoc = thieu.length === 0;
  if (!s.tunnel_bat) return { label: 'Đang tắt', tone: 'idle', batDuoc, thieu };
  if (s.dang_chay && s.dia_chi && s.ket_noi_xong)
    return { label: 'Đang mở', tone: 'ready', batDuoc, thieu };
  if (s.dang_chay) return { label: 'Đang kết nối Cloudflare...', tone: 'busy', batDuoc, thieu };
  if (!batDuoc)
    return { label: `Bật nhưng còn thiếu ${thieu.join(', ')}`, tone: 'error', batDuoc, thieu };
  return { label: 'Đang khởi động tunnel...', tone: 'busy', batDuoc, thieu };
}

export function fetchTuXa(fetchImpl: typeof fetch = fetch): Promise<TuXaStatus | null> {
  return getJson<TuXaStatus>(TU_XA_API, fetchImpl);
}

type KetQua = { ok: boolean; status: number; data: Record<string, unknown> };

/** Câu lỗi để hiện: FastAPI trả `detail`, cổng 3100 trả `error`. */
export function loiTu(kq: KetQua): string {
  const d = kq.data ?? {};
  const msg =
    typeof d['detail'] === 'string'
      ? d['detail']
      : typeof d['error'] === 'string'
        ? d['error']
        : '';
  return msg || 'Chưa làm được, anh/chị thử lại.';
}

export function batTuXa(bat: boolean, fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TU_XA_API}/bat`, { bat }, fetchImpl);
}

export function luuCauHinhTuXa(
  cauHinh: { che_do: CheDoTunnel; ten_mien: string; ma_tunnel: string },
  fetchImpl: typeof fetch = fetch,
): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TU_XA_API}/cau-hinh`, cauHinh, fetchImpl);
}

export function caiCloudflared(fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(`${TU_XA_API}/cai-cloudflared`, {}, fetchImpl);
}

export function datMatKhauTuXa(moi: string, fetchImpl: typeof fetch = fetch): Promise<KetQua> {
  return postJson<Record<string, unknown>>(TU_XA_MAT_KHAU_API, { moi }, fetchImpl);
}

/** Ảnh QR (SVG, dạng data URI) của địa chỉ tunnel để quét bằng điện thoại. Chỉ nhận địa chỉ https. */
export async function taoQrDiaChi(diaChi: string): Promise<string | null> {
  if (!/^https:\/\/[^\s?#]+$/i.test(diaChi)) return null;
  const svg = await QRCode.toString(diaChi, { type: 'svg', errorCorrectionLevel: 'M', margin: 2 });
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
