// typescript ~5.9 / src/portal-v2/components/quang-cao/qcCaiDatApi.ts / Cài phòng Quảng cáo Facebook trên web (5 bước)
import { getJson, postJson } from '@v2/api/portalApi.js';

export const QC_CAI_DAT_API = '/api/v5/qc/cai-dat';
export const VAI_META = 'facebook-ads';

export interface ChienDichCaiDat {
  ma: string;
  ten: string | null;
  trang_thai: string | null;
  ngan_sach_ngay: number | null;
  quan_ly: boolean;
}

export interface TaiKhoanCaiDat {
  ma: string;
  ten: string | null;
  tien_te: string | null;
  bat: boolean;
  trang: { ma: string | null; ten: string | null };
  muc_tieu: { loai: string | null; gia: number | null };
  lech_gio_utc: number | null;
  chien_dich: ChienDichCaiDat[];
  quyen: Record<string, string[]>;
}

export interface TranCaiDat {
  tien_te: string;
  tran_ngay: number | null;
  tran_cung: number | null;
  tran_gia_thau: number | null;
  nghi_min: number;
  nghi_max: number;
}

export interface QcCaiDat {
  ok: boolean;
  ket_noi: { id: number; ten: string; trang_thai: string; luc: string | null }[];
  tai_khoan: TaiKhoanCaiDat[];
  tran: TranCaiDat[];
  chay_thu: boolean;
  cap: number;
  vai_bat: boolean;
  quyen_co: string[];
  ten_quyen: Record<string, string>;
  buoc: { ket_noi: boolean; tai_khoan: boolean; tran: boolean; giao: boolean; vai: boolean };
}

export type KetQua = { ok: boolean; status: number; data: Record<string, unknown> };

export const LOAI_KET_QUA: { ma: string; ten: string }[] = [
  { ma: 'tin_nhan', ten: 'Tin nhắn' },
  { ma: 'don_hang', ten: 'Đơn hàng' },
  { ma: 'khach_tiem_nang', ten: 'Khách để lại thông tin' },
];

/** Gõ "650k", "1,5tr", "300.000" đều ra số đồng (VND không có số lẻ). Không đọc được thì null. */
export function docTien(chu: string): number | null {
  const s = chu.trim().toLowerCase().replace(/\s/g, '').replace(/đ$/, '');
  if (!s) return null;
  const m = /^([\d.,]+)(k|tr|triệu|trieu)?$/.exec(s);
  if (!m) return null;
  let so: number;
  if (m[2]) {
    so = Number(m[1].replace(',', '.'));
    so *= m[2] === 'k' ? 1_000 : 1_000_000;
  } else {
    so = Number(m[1].replace(/[.,]/g, ''));
  }
  return Number.isFinite(so) && so > 0 ? Math.round(so) : null;
}

export function vietTien(so: number | null | undefined, tienTe = 'VND'): string {
  if (so === null || so === undefined) return 'chưa đặt';
  return tienTe === 'VND' ? `${so.toLocaleString('vi-VN')}đ` : `${so} (${tienTe})`;
}

export function soBuocXong(s: QcCaiDat | null): number {
  if (!s) return 0;
  return Object.values(s.buoc).filter(Boolean).length;
}

/** Lời lỗi đọc được cho chủ từ câu trả lời của máy chủ. */
export function loiTu(kq: KetQua): string {
  if (kq.status === 401 || kq.status === 403) return 'Chỉ chủ mới làm được. Mở lại trang bằng đường dẫn có mã của chủ.';
  const d = kq.data.detail;
  return typeof d === 'string' && d ? d : 'Chưa làm được, thử lại sau ít giây.';
}

export const layCaiDat = (f: typeof fetch = fetch) => getJson<QcCaiDat>(QC_CAI_DAT_API, f);
export const layTrang = (tk: string, f: typeof fetch = fetch) =>
  getJson<{ ok: boolean; trang: { ma: string; ten: string }[] }>(
    `${QC_CAI_DAT_API}/trang?tai_khoan=${encodeURIComponent(tk)}`,
    f,
  );
export const layGioiHan = (tk: string, f: typeof fetch = fetch) =>
  getJson<{ ok: boolean; gioi_han: number | null; da_chi: number; tien_te: string }>(
    `${QC_CAI_DAT_API}/gioi-han?tai_khoan=${encodeURIComponent(tk)}`,
    f,
  );
export const gui = (duong: string, du_lieu: unknown, f: typeof fetch = fetch) =>
  postJson<Record<string, unknown>>(`${QC_CAI_DAT_API}/${duong}`, du_lieu, f) as Promise<KetQua>;
export const batVaiMeta = (f: typeof fetch = fetch) =>
  postJson<Record<string, unknown>>('/api/v4/roster/enable', { slug: VAI_META }, f) as Promise<KetQua>;

/** Câu báo sau khi nối mã: kể những gì văn phòng đã đặt sẵn để chủ xem lại. */
export function baoSauKhiNoi(kq: KetQua): string {
  const da = kq.data?.da_dat_san;
  const ds = Array.isArray(da) ? da.filter((x): x is string => typeof x === 'string') : [];
  if (!ds.length) return 'Đã nối. Bật tài khoản ở bước 3.';
  return `Đã nối và đặt sẵn: ${ds.join('; ')}. Xem lại ở bước 3–4, sửa nếu muốn.`;
}
