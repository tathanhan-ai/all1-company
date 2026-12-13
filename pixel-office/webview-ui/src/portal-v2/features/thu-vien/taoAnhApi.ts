// typescript ~5.9 / src/portal-v2/features/thu-vien/taoAnhApi.ts / Gọi /api/v6/tao-nhan-vat (ảnh chân dung nhân vật AI)
import { getJson, normalizeNfc, postJson } from '../../../crm/crmApi.js';
import { loiGhi } from '../../api/phieuApi.js';
import type { AnhSanPham, Gioi } from './thuVienApi.js';

export type { AnhSanPham, Gioi };

export const TAO_ANH_API = '/api/v6/tao-nhan-vat';
export const TUOI_CHON = ['18-25', '26-35', '36-50', '51-65'] as const;
export type Tuoi = (typeof TUOI_CHON)[number];

export interface TrangThaiTaoAnh {
  co_ma: boolean;
  so_anh: number;
  gia_vnd: number;
  con_lai_hom_nay: number;
  trang_tao_ma: string;
  trang_gemini: string;
}

export interface MoTaNhanVat {
  gioi: Gioi;
  tuoi: Tuoi;
  mo_ta: string;
  toc: string;
  trang_phuc: string;
}

type Loi = { ok: false; loi: string };

/** 3600 thành "3.600đ". */
export function giaVnd(so: number): string {
  return `${String(Math.round(so)).replace(/\B(?=(\d{3})+$)/g, '.')}đ`;
}

function than(du: MoTaNhanVat): MoTaNhanVat {
  return {
    ...du,
    mo_ta: normalizeNfc(du.mo_ta),
    toc: normalizeNfc(du.toc),
    trang_phuc: normalizeNfc(du.trang_phuc),
  };
}

export async function layTaoAnh(fetchImpl: typeof fetch = fetch): Promise<TrangThaiTaoAnh | null> {
  const d = await getJson<TrangThaiTaoAnh>(TAO_ANH_API, fetchImpl);
  return d && typeof d.co_ma === 'boolean' ? d : null;
}

/** Chuỗi rỗng là bỏ mã. */
export async function datMaGoogle(
  ma: string,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: true; trangThai: TrangThaiTaoAnh } | Loi> {
  const r = await postJson<Record<string, unknown>>(`${TAO_ANH_API}/ma`, { ma: ma.trim() }, fetchImpl);
  return r.ok
    ? { ok: true, trangThai: r.data as unknown as TrangThaiTaoAnh }
    : { ok: false, loi: loiGhi(r.status, r.data['detail'], 'Chưa lưu được mã, anh/chị thử lại giúp em.') };
}

export async function layMoTa(
  du: MoTaNhanVat,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: true; moTa: string } | Loi> {
  const r = await postJson<{ mo_ta?: string; detail?: unknown }>(`${TAO_ANH_API}/mo-ta`, than(du), fetchImpl);
  return r.ok && r.data.mo_ta
    ? { ok: true, moTa: r.data.mo_ta }
    : { ok: false, loi: loiGhi(r.status, r.data.detail, 'Chưa viết được mô tả, anh/chị thử lại giúp em.') };
}

export async function taoAnhAi(
  du: MoTaNhanVat,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: true; anh: AnhSanPham[]; trangThai: TrangThaiTaoAnh } | Loi> {
  const r = await postJson<Record<string, unknown>>(`${TAO_ANH_API}/anh`, than(du), fetchImpl);
  const anh = r.data['anh'];
  return r.ok && Array.isArray(anh)
    ? { ok: true, anh: anh as AnhSanPham[], trangThai: r.data as unknown as TrangThaiTaoAnh }
    : { ok: false, loi: loiGhi(r.status, r.data['detail'], 'Chưa tạo được ảnh, anh/chị thử lại giúp em.') };
}
