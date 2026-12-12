// typescript ~5.9 / src/portal-v2/features/chu/quangCaoLogic.ts / Luật thuần của khối Quảng cáo trên trang chủ shop (/api/v5/qc/*)
import { getJson, postJson } from '@v2/api/portalApi.js';

import type { ChoDuyet } from './chuApi.js';

export const QC_CHO_DUYET_API = '/api/v5/qc/cho-duyet';
export const QC_TONG_QUAN_API = '/api/v5/qc/tong-quan';
export const QC_DE_NGHI_API = '/api/v5/qc/de-nghi';
export const QC_DUNG_API = '/api/v5/qc/dung';
export const QC_TAT_HET_API = '/api/v5/qc/tat-het';

/** Cụm chủ phải gõ đúng mới tắt hết được (máy chủ cũng kiểm lại). */
export const CAU_TAT_HET = 'TẮT HẾT';
export const LY_DO_DUNG_WEB = 'Anh/chị bấm Dừng';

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
  /** Chỉ đổi ngân sách, giá thầu mới sửa số được. Máy cũ chưa gửi thì coi là được. */
  sua_duoc?: boolean;
  /** Có khi đề nghị là tạo quảng cáo mới: đủ nội dung để chủ xem trước khi duyệt. */
  quang_cao_moi?: QcQuangCaoMoi | null;
}

export interface QcQuangCaoMoi {
  ten: string;
  trang: string;
  tep: string;
  la_video: boolean;
  loi_chinh: string;
  tieu_de: string;
  ai_xem: string;
  ngan_sach_viet: string;
}

export const KHOA_QC_DE_SAU = 'vn_v2_quang_cao_de_sau';

/** Cửa sổ quảng cáo mở khi có đề nghị chưa "Để sau", hoặc khi nút Hoàn tác của việc vừa bấm còn hạn. */
export function moCuaSoQuangCao(
  biChan: boolean,
  ds: readonly Pick<QcDeNghi, 'ma_bam'>[],
  daDeSau: ReadonlySet<string>,
  conHoanTac: boolean,
): boolean {
  return !biChan && (conHoanTac || ds.some((d) => !daDeSau.has(d.ma_bam)));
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

export interface QcDungKhanCap {
  bat: boolean;
  ly_do: string;
  luc: string | null;
}

export interface QcTongQuan {
  ngay: string;
  tien_te: QcTienTe[];
  nhan_su: QcNhanSu[];
  so_viec_tu_lam_hom_nay: number;
  so_cho_duyet: number;
  /** Máy văn phòng cũ chưa gửi trường này thì coi là chưa dừng. */
  dung_khan_cap?: QcDungKhanCap;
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
  data: {
    ma_moi?: string;
    ma_bam_moi?: string;
    detail?: unknown;
    so_luong?: number;
    de_nghi?: { ma: string; ma_bam: string }[];
  };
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

export function guiHanhDongQc(
  ma: string,
  loi: QcLoiGui,
  fetchImpl: typeof fetch = fetch,
): Promise<QcKetQua> {
  return guiQc(`${QC_DE_NGHI_API}/${encodeURIComponent(ma)}`, loi, fetchImpl);
}

async function guiQc(duong: string, than: unknown, fetchImpl: typeof fetch): Promise<QcKetQua> {
  const res = await postJson<QcKetQua['data']>(duong, than, fetchImpl);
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
  de: Pick<QcDeNghi, 'ma' | 'ma_bam' | 'cau' | 'quang_cao_moi'>,
  loai: QcDaLam['loai'],
  kq: QcKetQua,
  bayGioMs: number,
): QcDaLam {
  const sua = loai === 'sua' && kq.data.ma_moi && kq.data.ma_bam_moi;
  return {
    ma: sua ? (kq.data.ma_moi as string) : de.ma,
    ma_bam: sua ? (kq.data.ma_bam_moi as string) : de.ma_bam,
    ma_goc: de.ma,
    cau: de.quang_cao_moi ? `quảng cáo mới "${de.quang_cao_moi.ten}"` : de.cau,
    loai,
    het_luc: bayGioMs + QC_HOAN_TAC_MS,
  };
}

export function hanHoanTac(da: QcDaLam, bayGioMs: number): boolean {
  return bayGioMs < da.het_luc;
}

/** Số việc chờ chủ trên huy hiệu của trang Cần duyệt: các số cũ giữ nguyên nghĩa, cộng thêm đề nghị quảng cáo. */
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
  de: Pick<QcDeNghi, 'ma' | 'ma_bam' | 'cau' | 'quang_cao_moi'>,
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


// ---- Dừng AI quảng cáo, Cho chạy lại, Tắt hết quảng cáo (Task 16b) -------------------------------------------

export const HOI_DUNG =
  'Em sẽ dừng mọi việc em tự làm với quảng cáo. Quảng cáo đang chạy vẫn chạy. Anh/chị chắc chứ?';

/** Thân yêu cầu của nút Dừng (bat=true) và Cho chạy lại (bat=false). */
export function thanDung(bat: boolean): { bat: boolean; ly_do: string } {
  return { bat, ly_do: bat ? LY_DO_DUNG_WEB : '' };
}

export function guiDung(bat: boolean, fetchImpl: typeof fetch = fetch): Promise<QcKetQua> {
  return guiQc(QC_DUNG_API, thanDung(bat), fetchImpl);
}

/** Chỉ khi chủ gõ đúng cụm (không phân biệt hoa thường, bỏ khoảng thừa đầu cuối) mới đủ điều kiện gửi. */
export function gonDungCauTatHet(go: string): boolean {
  return go.normalize('NFC').trim().replace(/\s+/g, ' ').toLocaleUpperCase('vi') === CAU_TAT_HET;
}

/** Gửi "Tắt hết": gõ sai thì trả null, không gửi gì. */
export async function guiTatHet(go: string, fetchImpl: typeof fetch = fetch): Promise<QcKetQua | null> {
  if (!gonDungCauTatHet(go)) return null;
  return guiQc(QC_TAT_HET_API, { xac_nhan: CAU_TAT_HET }, fetchImpl);
}

/** "Em đang tắt N mục" còn trong 10 giây Hoàn tác: mỗi mục một cặp mã và mã kiểm. */
export interface QcDaTatHet {
  deNghi: readonly { ma: string; ma_bam: string }[];
  het_luc: number;
}

/** Giờ dừng hiện cho chủ: "08:30 ngày 09/12" từ mốc ISO (đọc thẳng từ chuỗi, không đổi múi giờ). */
export function gioDung(luc: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(luc ?? '');
  return m ? `${m[4]}:${m[5]} ngày ${m[3]}/${m[2]}` : '';
}

export function cauDangDung(dk: QcDungKhanCap): string {
  const gio = gioDung(dk.luc);
  return `Em đang dừng mọi việc tự làm với quảng cáo${gio ? ` (từ ${gio})` : ''}`;
}

/** Trạng thái các nút điều khiển. Mọi đổi đều qua hàm thuần dưới đây. */
export interface QcDieuKhien {
  hoi: 'khong' | 'dung' | 'tat_het';
  go: string;
  dangGui: boolean;
  loi: string;
  tatHet: QcDaTatHet | null;
  /** Lời báo sau khi làm xong (ví dụ "Em đang tắt 2 mục"), tách khỏi lỗi. */
  bao: string;
}

export const QC_DIEU_KHIEN_DAU: QcDieuKhien = { hoi: 'khong', go: '', dangGui: false, loi: '', tatHet: null, bao: '' };

export function moHoi(st: QcDieuKhien, hoi: 'dung' | 'tat_het'): QcDieuKhien {
  return { ...st, hoi, go: '', loi: '', bao: '' };
}

export function dongHoi(st: QcDieuKhien): QcDieuKhien {
  return { ...st, hoi: 'khong', go: '', loi: '' };
}

export function goCau(st: QcDieuKhien, go: string): QcDieuKhien {
  return { ...st, go };
}

export function batDauDieuKhien(st: QcDieuKhien): QcDieuKhien {
  return { ...st, dangGui: true, loi: '' };
}

/** Kết quả Dừng hay Cho chạy lại. Lỗi thì giữ câu hỏi mở để chủ thấy lời; luôn nên tải lại sau đó. */
export function xongDung(st: QcDieuKhien, kq: QcKetQua): QcDieuKhien {
  if (!kq.ok) return { ...st, dangGui: false, hoi: 'khong', loi: kq.loi ?? '' };
  return { ...st, dangGui: false, hoi: 'khong', go: '', loi: '', bao: '' };
}

/** Kết quả Tắt hết: thành công thì mở 10 giây Hoàn tác cho từng mục; lỗi thì giữ ô gõ để chủ thấy lời. */
export function xongTatHet(st: QcDieuKhien, kq: QcKetQua, bayGioMs: number): QcDieuKhien {
  if (!kq.ok) return { ...st, dangGui: false, loi: kq.loi ?? '' };
  const ds = kq.data.de_nghi ?? [];
  const n = kq.data.so_luong ?? ds.length;
  return {
    ...st,
    dangGui: false,
    hoi: 'khong',
    go: '',
    loi: '',
    bao: n > 0 ? `Em đang tắt ${n} mục` : 'Hiện không có quảng cáo nào em quản lý để tắt',
    tatHet: ds.length ? { deNghi: ds, het_luc: bayGioMs + QC_HOAN_TAC_MS } : null,
  };
}

export function coTheHoanTacTatHet(st: QcDieuKhien, bayGioMs: number): boolean {
  return st.tatHet !== null && bayGioMs < st.tatHet.het_luc;
}

/** Hết 10 giây thì bỏ nút Hoàn tác (lời báo giữ nguyên). */
export function hetHanTatHet(st: QcDieuKhien, bayGioMs: number): QcDieuKhien {
  return st.tatHet && bayGioMs >= st.tatHet.het_luc ? { ...st, tatHet: null } : st;
}

export function mocHetHanTatHet(st: QcDieuKhien): number | null {
  return st.tatHet ? st.tatHet.het_luc : null;
}

/** Hoàn tác tắt hết: gửi `hoan_tac` cho từng mục, lần lượt. Trả kết quả đầu tiên bị lỗi (nếu có). */
export async function hoanTacTatHet(
  tat: QcDaTatHet,
  fetchImpl: typeof fetch = fetch,
): Promise<{ loi: QcKetQua | null; soLanGui: number }> {
  let soLanGui = 0;
  let loi: QcKetQua | null = null;
  for (const d of tat.deNghi) {
    const kq = await guiHanhDongQc(d.ma, { hanh_dong: 'hoan_tac', ma_bam: d.ma_bam }, fetchImpl);
    soLanGui += 1;
    if (!kq.ok && !loi) loi = kq;
  }
  return { loi, soLanGui };
}

export function xongHoanTacTatHet(st: QcDieuKhien, loi: QcKetQua | null): QcDieuKhien {
  if (loi) return { ...st, dangGui: false, tatHet: null, loi: loi.loi ?? '' };
  return { ...st, dangGui: false, tatHet: null, bao: 'Em đã hoàn tác, các mục được giữ như cũ' };
}
