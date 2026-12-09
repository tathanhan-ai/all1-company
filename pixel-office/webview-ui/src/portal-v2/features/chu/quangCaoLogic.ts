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

/** Lời khi máy chủ báo yêu cầu đã dùng: lần bấm trước thực ra đã tới nơi. */
export const LOI_DA_GUI = 'Yêu cầu này đã được gửi rồi, em làm mới danh sách.';

function loiTuMayChu(status: number, detail: unknown): string {
  if (status === 401) {
    if (typeof detail === 'string' && detail.includes('đã được dùng')) return LOI_DA_GUI;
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

/** Chỉ "Duyệt" và "Sửa số" hoàn tác được; máy chủ chỉ hoàn tác lời đồng ý, nên "Bỏ" không có nút. */
export function coTheHoanTac(da: QcDaLam, bayGioMs: number): boolean {
  return da.loai !== 'bo' && hanHoanTac(da, bayGioMs);
}

export const CAU_DA_BO = 'Em đã bỏ đề nghị này';

/** Trạng thái khối quảng cáo trên màn hình, đổi chỉ bằng các hàm thuần dưới đây. */
export interface QcTrangThai {
  /** Mã đề nghị chủ vừa xử lý: ẩn khỏi danh sách dù bản chụp cũ của máy chủ còn nó. */
  an: ReadonlySet<string>;
  daLam: readonly QcDaLam[];
  loi: string;
  dangGui: boolean;
}

export const QC_TRANG_THAI_DAU: QcTrangThai = { an: new Set(), daLam: [], loi: '', dangGui: false };

export function batDauGui(st: QcTrangThai): QcTrangThai {
  return { ...st, dangGui: true, loi: '' };
}

/** Kết quả Duyệt, Bỏ hay Sửa số. Luôn nên tải lại danh sách sau đó (cả khi lỗi). */
export function xongHanhDong(
  st: QcTrangThai,
  de: Pick<QcDeNghi, 'ma' | 'ma_bam' | 'cau'>,
  loai: QcDaLam['loai'],
  kq: QcKetQua,
  bayGioMs: number,
): QcTrangThai {
  if (!kq.ok) return { ...st, dangGui: false, loi: kq.loi ?? '' };
  return {
    ...st,
    dangGui: false,
    an: new Set(st.an).add(de.ma),
    daLam: [...st.daLam, doiHanhDong(de, loai, kq, bayGioMs)],
  };
}

export function xongHoanTac(st: QcTrangThai, da: QcDaLam, kq: QcKetQua): QcTrangThai {
  if (!kq.ok) return { ...st, dangGui: false, loi: kq.loi ?? '' };
  const an = new Set(st.an);
  an.delete(da.ma_goc);
  an.delete(da.ma);
  return { ...st, dangGui: false, an, daLam: st.daLam.filter((d) => d.ma !== da.ma) };
}

/** Bỏ các việc đã quá 10 giây (hạn tính từ chính trạng thái, không từ bộ hẹn giờ). */
export function hetHan(st: QcTrangThai, bayGioMs: number): QcTrangThai {
  const con = st.daLam.filter((d) => hanHoanTac(d, bayGioMs));
  return con.length === st.daLam.length ? st : { ...st, daLam: con };
}

/** Mốc gần nhất một việc hết hạn, để hẹn một lần render lại; null nếu không còn việc nào. */
export function mocHetHanKe(st: QcTrangThai): number | null {
  return st.daLam.length ? Math.min(...st.daLam.map((d) => d.het_luc)) : null;
}

/** Máy gửi: mỗi lúc chỉ một yêu cầu bay đi; bấm lần hai trước khi xong thì không gửi gì (trả null). */
export function taoMayGui(fetchImpl: typeof fetch = fetch) {
  let ban = false;
  return {
    async gui(ma: string, loi: QcLoiGui): Promise<QcKetQua | null> {
      if (ban) return null;
      ban = true;
      try {
        return await guiHanhDongQc(ma, loi, fetchImpl);
      } finally {
        ban = false;
      }
    },
  };
}
