// typescript ~5.9 / src/portal-v2/features/chu/quangCaoLogic.ts / Luật thuần của khối Quảng cáo trên trang chủ shop (/api/v5/qc/*)
import { getJson, postJson } from '@v2/api/portalApi.js';

import type { ChoDuyet } from './chuApi.js';

export const QC_CHO_DUYET_API = '/api/v5/qc/cho-duyet';
export const QC_TONG_QUAN_API = '/api/v5/qc/tong-quan';
export const QC_DE_NGHI_API = '/api/v5/qc/de-nghi';

/** Hoàn tác trong 10 giây, như bài đăng (baiLogic.HOAN_TAC_MS). */
export const QC_HOAN_TAC_MS = 10_000;

export interface QcDeNghi {
  ma: string;
  ma_bam: string;
  cau: string;
  het_han: string | null;
  /** Tiền tệ ISO và số mũ của đơn vị nhỏ nhất (VND 0, USD 2). Máy cũ chưa gửi thì coi là VND. */
  tien_te?: string;
  so_mu?: number;
}

export interface QcTienTe {
  tien_te: string;
  chi_hom_nay: number;
  chi_hom_nay_viet: string;
  tran: number | null;
  tran_viet: string | null;
}

export interface QcTienDo {
  cap: number;
  duyet_khong_sua: number;
  chuoi: number;
  su_co_14_ngay: number;
  ngay_o_cap: number;
  du_dieu_kien_len: number | null;
  can_chu_cho_phep: boolean;
}

export interface QcNhanSu {
  ma: string;
  ten: string;
  cap: number;
  tien_do: QcTienDo;
}

export interface QcTongQuan {
  ngay: string;
  tien_te: QcTienTe[];
  nhan_su: QcNhanSu[];
  so_viec_tu_lam_hom_nay: number;
  so_cho_duyet: number;
}

export type QcHanhDong = 'dong_y' | 'bo' | 'hoan_tac' | 'sua';

export interface QcLoiGui {
  hanh_dong: QcHanhDong;
  ma_bam: string;
  gia_tri_moi?: number;
}

export interface QcKetQua {
  ok: boolean;
  status: number;
  data: { ma_moi?: string; ma_bam_moi?: string; detail?: unknown };
  loi?: string;
}

/** Việc vừa làm, còn trong 10 giây Hoàn tác. `ma`/`ma_bam` là của đề nghị cần hoàn tác (đề nghị con nếu là Sửa số). */
export interface QcDaLam {
  ma: string;
  ma_bam: string;
  ma_goc: string;
  cau: string;
  loai: 'dong_y' | 'bo' | 'sua';
  het_luc: number;
}

export function fetchQcChoDuyet(fetchImpl: typeof fetch = fetch) {
  return getJson<{ de_nghi: QcDeNghi[] }>(QC_CHO_DUYET_API, fetchImpl);
}

export function fetchQcTongQuan(fetchImpl: typeof fetch = fetch) {
  return getJson<QcTongQuan>(QC_TONG_QUAN_API, fetchImpl);
}

const LOI_CHUNG = 'Em chưa làm được việc này, anh/chị thử lại giúp em.';

function loiTuMayChu(status: number, detail: unknown): string {
  if (status === 401) {
    return 'Em chưa chắc đây là anh/chị bấm, nên chưa làm. Anh/chị mở lại trang rồi bấm lại giúp em.';
  }
  if (status === 0) return 'Em chưa kết nối được máy văn phòng. Anh/chị thử lại sau ít phút.';
  if (typeof detail === 'string' && detail.trim()) return detail;
  return LOI_CHUNG;
}

export async function guiHanhDongQc(
  ma: string,
  loi: QcLoiGui,
  fetchImpl: typeof fetch = fetch,
): Promise<QcKetQua> {
  const res = await postJson<QcKetQua['data']>(
    `${QC_DE_NGHI_API}/${encodeURIComponent(ma)}`,
    loi,
    fetchImpl,
  );
  return res.ok
    ? { ok: true, status: res.status, data: res.data }
    : { ok: false, status: res.status, data: res.data, loi: loiTuMayChu(res.status, res.data?.detail) };
}

/**
 * Số tiền anh/chị gõ (đơn vị lớn, kiểu Việt: dấu chấm ngăn nghìn, dấu phẩy thập phân) đổi ra đơn vị nhỏ nhất.
 * VND (so_mu 0): "360.000" -> 360000. USD (so_mu 2): "12,50" -> 1250. Không phải số, bằng 0, âm, hoặc lẻ quá
 * đơn vị nhỏ nhất thì trả null.
 */
export function soNhoTuO(text: string, soMu: number): number | null {
  const t = text.trim().replace(/\s+/g, '');
  const m = /^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/.exec(t);
  if (!m) return null;
  const phanThap = m[2] ?? '';
  if (phanThap.length > soMu) return null;
  const nguyen = m[1].replace(/\./g, '');
  const n = Number(nguyen + phanThap.padEnd(soMu, '0'));
  return Number.isSafeInteger(n) && n > 0 ? n : null;
}

/** Tên tiền hiện cạnh ô gõ: "đ" cho VND, còn lại mã ISO. */
export function nhanTien(tienTe: string | undefined): string {
  const ma = (tienTe ?? 'VND').toUpperCase();
  return ma === 'VND' ? 'đ' : ma;
}

/** Ghi lại việc vừa làm để hiện Hoàn tác. Sửa số: hoàn tác nhắm vào đề nghị con (ma_moi, ma_bam_moi). */
export function doiHanhDong(
  de: Pick<QcDeNghi, 'ma' | 'ma_bam' | 'cau'>,
  loai: QcDaLam['loai'],
  kq: QcKetQua,
  bayGioMs: number,
): QcDaLam {
  const sua = loai === 'sua' && kq.data.ma_moi && kq.data.ma_bam_moi;
  return {
    ma: sua ? (kq.data.ma_moi as string) : de.ma,
    ma_bam: sua ? (kq.data.ma_bam_moi as string) : de.ma_bam,
    ma_goc: de.ma,
    cau: de.cau,
    loai,
    het_luc: bayGioMs + QC_HOAN_TAC_MS,
  };
}

export function hanHoanTac(da: QcDaLam, bayGioMs: number): boolean {
  return bayGioMs < da.het_luc;
}

/** Số việc chờ chủ trên huy hiệu: các số cũ giữ nguyên nghĩa, cộng thêm đề nghị quảng cáo. */
export function tongCanDuyet(cd: ChoDuyet | null): number {
  if (!cd) return 0;
  return (cd.bai ?? 0) + (cd.quang_cao ?? 0);
}
