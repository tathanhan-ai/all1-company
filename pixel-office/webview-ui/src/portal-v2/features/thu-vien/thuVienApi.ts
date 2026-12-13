// typescript ~5.9 / src/portal-v2/features/thu-vien/thuVienApi.ts / Nhân vật và sản phẩm chủ lưu sẵn cho video Flow
import { getJson, normalizeNfc, patchJson, postJson, putJson } from '../../../crm/crmApi.js';
import { type KetQuaDoc, loiGhi, type PhieuDto, type VideoBody } from '../../api/phieuApi.js';
import { thanhBase64 } from '../chu/anhChu.js';

export const THU_VIEN_API = '/api/v6/thu-vien';
const ANH_TOI_DA_BYTE = 10 * 1024 * 1024;

export type Gioi = 'nu' | 'nam';
export type Mien = 'northern' | 'southern' | 'neutral';
export type LoaiNhanVat = 'ai' | 'nguoi_that';

export interface NhanVat {
  id: number;
  ten: string;
  gioi: Gioi;
  mien: Mien;
  giong: string;
  toc: string;
  trang_phuc: string;
  ghi_chu: string;
  loai: LoaiNhanVat;
  cho_phep_luc: string;
  mac_dinh: boolean;
  anh: string;
  mo_ta: string;
}

export interface AnhSanPham {
  tep: string;
  url: string;
}

export interface SanPham {
  id: number;
  ten: string;
  ghi_chu: string;
  anh: AnhSanPham[];
}

export interface ThuVien {
  nhan_vat: NhanVat[];
  san_pham: SanPham[];
  giong: Record<Gioi, string[]>;
  so_anh_toi_da: number;
  so_nhan_vat_toi_da: number;
}

export const THU_VIEN_RONG: ThuVien = {
  nhan_vat: [],
  san_pham: [],
  giong: { nu: [], nam: [] },
  so_anh_toi_da: 8,
  so_nhan_vat_toi_da: 4,
};

/** Lựa chọn trong hộp Giao việc. Không chọn gì ở một hàng: đội đề xuất. */
export interface ChonVideoGiaTri {
  nhanVat: number[];
  khongNguoi: boolean;
  sanPham: number[];
  khongSanPham: boolean;
  /** Nhân vật mặc định do máy chọn sẵn, chủ chưa bấm: bấm người khác là thay, không thành hai người. */
  tuDong?: boolean;
}

export function chonBanDau(tv: ThuVien | null): ChonVideoGiaTri {
  const md = tv?.nhan_vat.find((n) => n.mac_dinh);
  return { nhanVat: md ? [md.id] : [], khongNguoi: false, sanPham: [], khongSanPham: false, tuDong: Boolean(md) };
}

export function chonTuPhieu(v: PhieuDto['video']): ChonVideoGiaTri {
  return {
    nhanVat: (v?.nhan_vat ?? []).map((n) => n.id),
    khongNguoi: v?.khong_nguoi ?? false,
    sanPham: (v?.san_pham ?? []).map((s) => s.id),
    khongSanPham: v?.khong_san_pham ?? false,
  };
}

/** Bấm một thẻ: chọn thêm hoặc bỏ chọn; chọn thẻ thì ô "Không có" tự tắt. */
export function doiNhanVat(v: ChonVideoGiaTri, id: number): ChonVideoGiaTri {
  const co = v.nhanVat.includes(id);
  return {
    ...v,
    khongNguoi: false,
    tuDong: false,
    nhanVat: co ? v.nhanVat.filter((x) => x !== id) : v.tuDong ? [id] : [...v.nhanVat, id],
  };
}

export function doiSanPham(v: ChonVideoGiaTri, id: number): ChonVideoGiaTri {
  const co = v.sanPham.includes(id);
  return {
    ...v,
    khongSanPham: false,
    sanPham: co ? v.sanPham.filter((x) => x !== id) : [...v.sanPham, id],
  };
}

export function thanVideo(v: ChonVideoGiaTri): VideoBody {
  return {
    nhan_vat: v.nhanVat,
    khong_nguoi: v.khongNguoi,
    san_pham: v.sanPham,
    khong_san_pham: v.khongSanPham,
  };
}

/** Câu tóm tắt dưới hai hàng chọn. */
export function cauTomTat(v: ChonVideoGiaTri, tv: ThuVien): string {
  const ten = (ds: readonly { id: number; ten: string }[], chon: readonly number[]): string =>
    chon.map((id) => ds.find((x) => x.id === id)?.ten ?? '').filter(Boolean).join(', ');
  const nv = ten(tv.nhan_vat, v.nhanVat) || (v.khongNguoi ? 'không có người' : 'đội đề xuất');
  const sp = ten(tv.san_pham, v.sanPham) || (v.khongSanPham ? 'không có sản phẩm' : 'đội đề xuất');
  return `Nhân vật: ${nv}. Sản phẩm: ${sp}.`;
}

/** Vượt giới hạn của Flow thì báo ngay trong hộp; '' là được. */
export function loiChon(v: ChonVideoGiaTri, tv: ThuVien): string {
  if (v.nhanVat.length > tv.so_nhan_vat_toi_da) {
    return `Mỗi video tối đa ${tv.so_nhan_vat_toi_da} nhân vật, anh/chị bỏ bớt giúp em.`;
  }
  const soAnh = tv.san_pham
    .filter((s) => v.sanPham.includes(s.id))
    .reduce((tong, s) => tong + s.anh.length, 0);
  return soAnh > tv.so_anh_toi_da
    ? `Các món đã chọn có ${soAnh} ảnh, Flow nhận tối đa ${tv.so_anh_toi_da} ảnh mỗi video. Anh/chị bỏ bớt món hoặc bớt ảnh giúp em.`
    : '';
}

const TU_VIDEO = /(?<![\p{L}\p{N}])(video|videos|clip|clips|reel|reels|tiktok|shorts|quay phim|thước phim)(?![\p{L}\p{N}])/u;

/** Việc đang gõ có nhắc tới video không (để mời chọn nhân vật, sản phẩm). */
export function coVideo(text: string): boolean {
  return TU_VIDEO.test(normalizeNfc(text).toLocaleLowerCase('vi'));
}

export async function layThuVien(fetchImpl: typeof fetch = fetch): Promise<KetQuaDoc<ThuVien>> {
  const d = await getJson<ThuVien & { ok?: boolean }>(THU_VIEN_API, fetchImpl);
  return d && Array.isArray(d.nhan_vat) ? { trang: 'co', data: d } : { trang: 'loi', status: 0 };
}

export function loiTep(tep: File): string {
  if (tep.type && !/^image\/(jpeg|png|webp)$/.test(tep.type)) {
    return 'Anh/chị chỉ gửi ảnh JPG, PNG hoặc WEBP giúp em.';
  }
  return tep.size > ANH_TOI_DA_BYTE
    ? 'Có ảnh nặng quá 10 MB, anh/chị chọn ảnh nhỏ hơn giúp em.'
    : '';
}

export type KetQuaAnh = { ok: true; anh: AnhSanPham } | { ok: false; loi: string };

export async function taiAnh(tep: File, fetchImpl: typeof fetch = fetch): Promise<KetQuaAnh> {
  const loi = loiTep(tep);
  if (loi) return { ok: false, loi };
  let duLieu: string;
  try {
    duLieu = await thanhBase64(tep);
  } catch {
    return { ok: false, loi: 'Chưa đọc được ảnh, anh/chị chọn lại giúp em.' };
  }
  const r = await postJson<{ tep?: string; url?: string; detail?: unknown }>(
    `${THU_VIEN_API}/anh`,
    { du_lieu: duLieu },
    fetchImpl,
  );
  return r.ok && r.data.tep && r.data.url
    ? { ok: true, anh: { tep: r.data.tep, url: r.data.url } }
    : { ok: false, loi: loiGhi(r.status, r.data.detail, 'Chưa tải được ảnh, anh/chị thử lại giúp em.') };
}

export type LoaiThe = 'nhan-vat' | 'san-pham';
export type KetQuaLuu = { ok: true; id: number } | { ok: false; loi: string };

export async function luuThe(
  loai: LoaiThe,
  id: number | null,
  than: Record<string, unknown>,
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaLuu> {
  const sach = Object.fromEntries(
    Object.entries(than).map(([k, v]) => [k, typeof v === 'string' ? normalizeNfc(v) : v]),
  );
  const goc = `${THU_VIEN_API}/${loai}`;
  const r =
    id === null
      ? await postJson<{ the?: { id: number }; detail?: unknown }>(goc, sach, fetchImpl)
      : await patchJson<{ the?: { id: number }; detail?: unknown }>(`${goc}/${id}`, sach, fetchImpl);
  return r.ok && r.data.the
    ? { ok: true, id: r.data.the.id }
    : { ok: false, loi: loiGhi(r.status, r.data.detail, 'Chưa lưu được, anh/chị thử lại giúp em.') };
}

export async function boThe(loai: LoaiThe, id: number, fetchImpl: typeof fetch = fetch): Promise<string> {
  const r = await postJson<{ detail?: unknown }>(`${THU_VIEN_API}/${loai}/${id}/bo`, {}, fetchImpl);
  return r.ok ? '' : loiGhi(r.status, r.data.detail, 'Chưa bỏ được, anh/chị thử lại giúp em.');
}

/** Chủ đổi nhân vật, sản phẩm của video đang làm. '' là xong. */
export async function doiVideoCuaPhieu(
  ma: string,
  v: ChonVideoGiaTri,
  fetchImpl: typeof fetch = fetch,
): Promise<string> {
  const r = await putJson<{ detail?: unknown }>(
    `/api/v6/phieu/${encodeURIComponent(ma)}/video`,
    thanVideo(v),
    fetchImpl,
  );
  return r.ok ? '' : loiGhi(r.status, r.data.detail, 'Chưa đổi được, anh/chị thử lại giúp em.');
}
