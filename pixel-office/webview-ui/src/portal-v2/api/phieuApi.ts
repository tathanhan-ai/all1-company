// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/api/phieuApi.ts / Lớp gọi API /api/v6 (phiếu, dự án, mục tiêu, nhân sự)
import {
  buildStandaloneAuthHeaders,
  normalizeNfc,
  patchJson,
  postJson,
} from '../../crm/crmApi.js';

export { patchJson };

export type TrangThai =
  | 'backlog'
  | 'todo'
  | 'in_progress'
  | 'in_review'
  | 'blocked'
  | 'done'
  | 'cancelled';
export type UuTien = 'critical' | 'high' | 'medium' | 'low';

export interface PhieuDto {
  ma: string;
  tieu_de: string;
  mo_ta: string;
  trang_thai: TrangThai;
  nhan_trang_thai: string;
  buoc_con: string | null;
  bi_tra_ve: boolean;
  trang_thai_goc: string;
  uu_tien: UuTien;
  nhan_uu_tien: string;
  nguoi_nhan: string;
  ten_nguoi_nhan: string;
  nguoi_cham: string;
  ten_nguoi_cham: string;
  nguoi_tao: string;
  du_an_id: number | null;
  muc_tieu_id: number | null;
  phieu_cha: string | null;
  chan_boi: string | null;
  loai_phieu: string;
  loai_viec: string | null;
  lan_do: boolean;
  decision_id: string | null;
  han: string;
  ngan_sach: number;
  diem_tu_cham: number | null;
  diem_cham_cheo: number | null;
  vong_cham: number;
  link_van_hanh: string | null;
  tao_luc: string | null;
  bat_dau_luc: string | null;
  xong_luc: string | null;
  cap_nhat_luc: string | null;
  so_binh_luan: number;
  so_viec_con: number;
  dang_chay: boolean;
  /** Nhân vật, sản phẩm chủ chọn cho video Flow; máy chủ bản cũ không trả khoá này. */
  video?: VideoCuaPhieuDto | null;
}

export interface VideoCuaPhieuDto {
  ma_goc: string;
  ban: number;
  nhan_vat: { id: number; nhan: string; ten: string; anh: string; mo_ta: string }[];
  khong_nguoi: boolean;
  san_pham: { id: number; ten: string; anh: string[] }[];
  khong_san_pham: boolean;
}

export interface VideoBody {
  nhan_vat: number[];
  khong_nguoi: boolean;
  san_pham: number[];
  khong_san_pham: boolean;
}

export interface BinhLuan {
  id: number;
  ma_phieu: string;
  tac_gia_loai: 'chu' | 'vai' | 'he_thong';
  tac_gia: string;
  noi_dung: string;
  nguon: string;
  tao_luc: string;
}

export interface HoatDong {
  id: number;
  ma_phieu: string;
  loai: string;
  tu: string | null;
  den: string | null;
  tac_gia: string;
  chi_tiet: string;
  tao_luc: string;
}

export interface DuAn {
  id: number;
  ten: string;
  mau: string;
  mo_ta: string;
  trang_thai: string;
  thu_muc: string;
  dac_biet: string;
  tao_luc: string;
  so_phieu?: number;
  so_xong?: number;
}

export interface MucTieu {
  id: number;
  ten: string;
  mo_ta: string;
  trang_thai: string;
  nguon_goal_title: string | null;
  tao_luc: string;
  so_phieu?: number;
  so_xong?: number;
}

export interface NgayThongKe {
  ngay: string;
  theo_trang_thai: Partial<Record<TrangThai, number>>;
  theo_uu_tien: Partial<Record<UuTien, number>>;
  luot_chay?: { thanh_cong: number; loi: number };
}

export interface LuotChay {
  id: number;
  vai: string;
  ten_vai: string;
  ma_phieu: string | null;
  ly_do:
    | 'giao_viec'
    | 'binh_luan_chu'
    | 'bi_tra_ve'
    | 'viec_con_xong'
    | 'het_bi_chan'
    | 'co_viec_ket'
    | 'phieu_dung_yen'
    | 'kiem_tin_khach'
    | 'lich_tu_chay'
    | 'chay_ngay'
    | 'chu_go'
    | 'khac';
  nhan_ly_do: string;
  bat_dau_luc: string;
  ket_thuc_luc: string | null;
  ket_qua: 'dang_chay' | 'thanh_cong' | 'loi' | 'bi_ngat' | 'khong_co_viec';
  nhan_ket_qua: string;
  so_cong_cu: number;
  tom_tat: string;
  local_id: string | null;
}

export interface NhanSu {
  slug: string;
  ten: string;
  chuc_danh: string;
  phong: string;
  la_truong_phong: boolean;
  bao_cao_cho: string | null;
  trang_thai: 'dang_chay' | 'ranh' | 'tam_dung' | 'chua_co_doan_chat';
  nhan_trang_thai: string;
  luot_chay_cuoi: LuotChay | null;
  so_phieu_dang_lam: number;
  so_phieu_cho_cham: number;
  local_id: string | null;
  /** Đường mở đoạn chat trong Claude Desktop trên máy (`claude://claude.ai/epitaxy/<local_…>`), máy chủ trả. */
  link_doan_chat?: string | null;
}

export interface NhanSuChiTiet {
  nhan_su: NhanSu;
  phieu_gan_day: PhieuDto[];
  luot_chay: LuotChay[];
}

export interface TongQuan {
  nhan_su_dang_bat: number;
  viec_dang_lam: number;
  chi_tieu_thang_vnd: number;
  cho_duyet: number;
  dang_chay: number;
}

/** Phiếu đang Kẹt cần chủ (`GET /api/v6/can-chu`): thẻ "Cần anh/chị" ở Hộp thư và cửa sổ bật lên. */
export interface PhieuCanChu {
  ma: string;
  tieu_de: string;
  trang_thai: TrangThai;
  nguoi_nhan: string;
  ten_nguoi_nhan: string;
  ly_do_ket: string;
  /** `chu`, slug vai AI, hoặc `he_thong`. */
  nguoi_dat_ket: string;
  ket_luc: string;
  /** `chu_dat`: chủ đặt Kẹt; `cho_chu`: lý do CHO_CHU (cần chủ quyết); `chi_chu_go`: máy chủ đặt, chỉ chủ gỡ. */
  loai: 'chu_dat' | 'cho_chu' | 'chi_chu_go';
}

export type KetQuaDoc<T> = { trang: 'co'; data: T } | { trang: 'chua_co' } | { trang: 'loi'; status: number };
export interface KetQuaGhi<T> {
  ok: boolean;
  status: number;
  data: T & { detail?: unknown };
}

export interface SauDong {
  muc_tieu: string;
  han: string;
  ngan_sach_vnd: number;
  rang_buoc: string;
  xong_khi: string;
  can_toi_duyet: string;
}
export interface TaoPhieuBody {
  tieu_de: string;
  mo_ta: string;
  nguoi_nhan: string;
  uu_tien: UuTien;
  du_an_id: number | null;
  phieu_cha: string | null;
  trang_thai: 'todo' | 'backlog';
  sau_dong?: SauDong;
  /** Hạn của việc thường, chữ kèm ngày (chip Hạn). */
  han?: string;
  /** Chủ muốn CEO hỏi lại cho rõ trước khi chia việc. */
  hoi_lai?: boolean;
  /** Video AI: nhân vật, sản phẩm chọn trong thư viện. */
  video?: VideoBody;
}
export type KetQuaGiao =
  | { ok: true; loai: 'phieu'; phieu: PhieuDto }
  | { ok: true; loai: 'muc_tieu'; ma_phieu: string[]; muc_tieu_id: number | null };
export type SuaPhieuBody = Partial<{
  tieu_de: string;
  mo_ta: string;
  uu_tien: UuTien;
  nguoi_nhan: string;
  du_an_id: number | null;
  muc_tieu_id: number | null;
  trang_thai: TrangThai;
}>;

const GOC = '/api/v6';

/** Chuẩn hoá NFC mọi chuỗi trong thân gửi lên (kể cả lồng nhau). */
function nfcSau<T>(v: T): T {
  if (typeof v === 'string') return normalizeNfc(v) as T;
  if (Array.isArray(v)) return v.map((x) => nfcSau(x)) as T;
  if (v && typeof v === 'object') {
    const ra: Record<string, unknown> = {};
    for (const [k, x] of Object.entries(v)) ra[k] = nfcSau(x);
    return ra as T;
  }
  return v;
}

function chuoiTruyVan(tham: Array<[string, string | number | undefined]>): string {
  const phan = tham
    .filter((p): p is [string, string | number] => p[1] !== undefined)
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`);
  return phan.length ? `?${phan.join('&')}` : '';
}

async function docV6(url: string, fetchImpl: typeof fetch): Promise<KetQuaDoc<unknown>> {
  try {
    const headers = buildStandaloneAuthHeaders();
    const res = await fetchImpl(url, headers ? { method: 'GET', headers } : { method: 'GET' });
    if (res.status === 404) return { trang: 'chua_co' };
    if (!res.ok) return { trang: 'loi', status: res.status };
    return { trang: 'co', data: await res.json() };
  } catch {
    return { trang: 'loi', status: 0 };
  }
}

/** Đọc rồi bóc khoá bọc ngoài; `boc` nhận thân JSON. */
async function doc<T>(
  url: string,
  fetchImpl: typeof fetch,
  boc: (than: Record<string, unknown>) => T,
): Promise<KetQuaDoc<T>> {
  const kq = await docV6(url, fetchImpl);
  if (kq.trang !== 'co') return kq;
  return { trang: 'co', data: boc((kq.data ?? {}) as Record<string, unknown>) };
}

const khoa = <T>(k: string) => (than: Record<string, unknown>) => than[k] as T;

export function layDanhSachPhieu(
  loc?: { nguoi_nhan?: string; du_an_id?: number; muc_tieu_id?: number },
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaDoc<PhieuDto[]>> {
  const q = chuoiTruyVan([
    ['nguoi_nhan', loc?.nguoi_nhan],
    ['du_an_id', loc?.du_an_id],
    ['muc_tieu_id', loc?.muc_tieu_id],
  ]);
  return doc(`${GOC}/phieu${q}`, fetchImpl, khoa<PhieuDto[]>('phieu'));
}

export function layPhieu(
  ma: string,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaDoc<{ phieu: PhieuDto; viec_con: PhieuDto[] }>> {
  return doc(`${GOC}/phieu/${encodeURIComponent(ma)}`, fetchImpl, (t) => ({
    phieu: t['phieu'] as PhieuDto,
    viec_con: t['viec_con'] as PhieuDto[],
  }));
}

export function layBinhLuan(ma: string, fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<BinhLuan[]>> {
  return doc(`${GOC}/phieu/${encodeURIComponent(ma)}/binh-luan`, fetchImpl, khoa<BinhLuan[]>('binh_luan'));
}

export function layHoatDong(ma: string, fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<HoatDong[]>> {
  return doc(`${GOC}/phieu/${encodeURIComponent(ma)}/hoat-dong`, fetchImpl, khoa<HoatDong[]>('hoat_dong'));
}

export function layDuAn(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<DuAn[]>> {
  return doc(`${GOC}/du-an`, fetchImpl, khoa<DuAn[]>('du_an'));
}

export function layMotDuAn(
  id: number,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaDoc<{ du_an: DuAn; phieu: PhieuDto[] }>> {
  return doc(`${GOC}/du-an/${encodeURIComponent(String(id))}`, fetchImpl, (t) => ({
    du_an: t['du_an'] as DuAn,
    phieu: t['phieu'] as PhieuDto[],
  }));
}

export function layMucTieu(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<MucTieu[]>> {
  return doc(`${GOC}/muc-tieu`, fetchImpl, khoa<MucTieu[]>('muc_tieu'));
}

export function layThongKe(vai?: string, fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<NgayThongKe[]>> {
  return doc(`${GOC}/thong-ke${chuoiTruyVan([['vai', vai]])}`, fetchImpl, khoa<NgayThongKe[]>('ngay'));
}

export function layLuotChay(
  loc: { vai?: string; ma_phieu?: string; gioi_han?: number },
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaDoc<LuotChay[]>> {
  const q = chuoiTruyVan([
    ['vai', loc.vai],
    ['ma_phieu', loc.ma_phieu],
    ['gioi_han', loc.gioi_han],
  ]);
  return doc(`${GOC}/luot-chay${q}`, fetchImpl, khoa<LuotChay[]>('luot_chay'));
}

export function layNhanSu(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<NhanSu[]>> {
  return doc(`${GOC}/nhan-su`, fetchImpl, khoa<NhanSu[]>('nhan_su'));
}

export function layMotNhanSu(slug: string, fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<NhanSuChiTiet>> {
  return doc(`${GOC}/nhan-su/${encodeURIComponent(slug)}`, fetchImpl, (t) => t as unknown as NhanSuChiTiet);
}

export function layTongQuan(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<TongQuan>> {
  return doc(`${GOC}/tong-quan`, fetchImpl, (t) => t as unknown as TongQuan);
}

export function taoPhieu(
  than: TaoPhieuBody,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<KetQuaGiao>> {
  return postJson(`${GOC}/phieu`, nfcSau(than), fetchImpl) as unknown as Promise<KetQuaGhi<KetQuaGiao>>;
}

export function suaPhieu(
  ma: string,
  than: SuaPhieuBody,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; phieu: PhieuDto }>> {
  return patchJson(`${GOC}/phieu/${encodeURIComponent(ma)}`, nfcSau(than), fetchImpl) as unknown as Promise<
    KetQuaGhi<{ ok: boolean; phieu: PhieuDto }>
  >;
}

export function guiBinhLuan(
  ma: string,
  noiDung: string,
  moLai: boolean,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; id: number; mo_lai: boolean; trang_thai: TrangThai }>> {
  return postJson(
    `${GOC}/phieu/${encodeURIComponent(ma)}/binh-luan`,
    { noi_dung: normalizeNfc(noiDung), mo_lai: moLai },
    fetchImpl,
  ) as unknown as Promise<KetQuaGhi<{ ok: boolean; id: number; mo_lai: boolean; trang_thai: TrangThai }>>;
}

/** Lời bình luận của nút "Cho chạy lại": đi đúng đường bình luận của chủ, nên chốt "Kẹt của chủ chỉ chủ gỡ" giữ nguyên. */
export const LOI_CHO_CHAY_LAI = 'Cho chạy lại';

export function layCanChu(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<PhieuCanChu[]>> {
  return doc(`${GOC}/can-chu`, fetchImpl, khoa<PhieuCanChu[]>('phieu'));
}

/** Nút "Cho chạy lại": bình luận "Cho chạy lại" của chủ kèm mở lại (`POST /phieu/{ma}/binh-luan`). */
export function choChayLai(
  ma: string,
  fetchImpl: typeof fetch = fetch,
): ReturnType<typeof guiBinhLuan> {
  return guiBinhLuan(ma, LOI_CHO_CHAY_LAI, true, fetchImpl);
}

/** Nút "Huỷ việc": đường huỷ của chủ (`PATCH /phieu/{ma}` với `trang_thai: cancelled`). */
export function huyViecCuaChu(
  ma: string,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; phieu: PhieuDto }>> {
  return suaPhieu(ma, { trang_thai: 'cancelled' }, fetchImpl);
}

export function taoDuAn(
  than: { ten: string; mau?: string; mo_ta?: string; thu_muc?: string },
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; du_an: DuAn }>> {
  return postJson(`${GOC}/du-an`, nfcSau(than), fetchImpl) as unknown as Promise<
    KetQuaGhi<{ ok: boolean; du_an: DuAn }>
  >;
}

export function taoMucTieu(
  than: { ten: string; mo_ta?: string },
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; muc_tieu: MucTieu }>> {
  return postJson(`${GOC}/muc-tieu`, nfcSau(than), fetchImpl) as unknown as Promise<
    KetQuaGhi<{ ok: boolean; muc_tieu: MucTieu }>
  >;
}

export function tamDungNhanSu(
  slug: string,
  tamDung: boolean,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; nhan_su: NhanSu }>> {
  return postJson(
    `${GOC}/nhan-su/${encodeURIComponent(slug)}/tam-dung`,
    { tam_dung: tamDung },
    fetchImpl,
  ) as unknown as Promise<KetQuaGhi<{ ok: boolean; nhan_su: NhanSu }>>;
}

export function chayNgay(
  slug: string,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaGhi<{ ok: boolean; da_gui: boolean; ly_do_khong_gui: string | null }>> {
  return postJson(
    `${GOC}/nhan-su/${encodeURIComponent(slug)}/chay-ngay`,
    {},
    fetchImpl,
  ) as unknown as Promise<KetQuaGhi<{ ok: boolean; da_gui: boolean; ly_do_khong_gui: string | null }>>;
}

export function loiGhi(status: number, detail: unknown, macDinh: string): string {
  if (status === 403) return 'Chỉ chủ mới làm được việc này. Mở lại trang bằng đường dẫn có mã của chủ.';
  if (status === 0) return 'Không kết nối được máy chủ.';
  if (typeof detail === 'string') return detail;
  return macDinh;
}

export function danhSach<T>(k: KetQuaDoc<T[]> | null): T[] {
  return k && k.trang === 'co' ? k.data : [];
}
