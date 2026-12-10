// typescript ~5.9 / src/portal-v2/features/canChu/canChuLogic.ts / Thẻ "Cần anh/chị": phiếu Kẹt cần chủ nào bật lên, nhớ "Để sau", gửi "Cho chạy lại" (hàm thuần + lớp gọi API)

import type { CrmSectionId } from '../../../crm/crmTypes.js';
import { choChayLai, huyViecCuaChu, loiGhi, type PhieuCanChu } from '../../api/phieuApi.js';

export interface DieuKienCanChuBatLen {
  section: CrmSectionId;
  dangKhoiTao: boolean;
  coCauHoiDangBat: boolean;
  coLanDoDangBat: boolean;
  coBaiDangBat: boolean;
  /** Khoá `khoaDeSauCanChu` của các phiếu chủ đã bấm "Để sau" trong phiên tab này. */
  daDeSau: ReadonlySet<string>;
}

/** "Để sau" nhớ theo lần Kẹt: phiếu Kẹt lại lần mới thì bật lại. */
export function khoaDeSauCanChu(p: Pick<PhieuCanChu, 'ma' | 'ket_luc'>): string {
  return `${p.ma}:${p.ket_luc}`;
}

/**
 * Phiếu cần chủ bật lên giữa màn hình, mỗi lúc một phiếu. Thứ tự ưu tiên: câu hỏi của AI → Làn Đỏ → bài chờ duyệt →
 * việc cần chủ; không bật trên trang chủ shop hay lúc khởi tạo công ty, như `chonDeXuatBatLen`.
 */
export function chonCanChuBatLen(dk: DieuKienCanChuBatLen, ds: readonly PhieuCanChu[]): PhieuCanChu | null {
  if (dk.section === 'chu' || dk.dangKhoiTao || dk.coCauHoiDangBat || dk.coLanDoDangBat || dk.coBaiDangBat) {
    return null;
  }
  return ds.find((p) => !dk.daDeSau.has(khoaDeSauCanChu(p))) ?? null;
}

/** Một câu cho chủ: vì sao phiếu cần anh/chị. */
export function cauVeKet(p: PhieuCanChu): string {
  const ly = p.ly_do_ket.trim();
  if (p.loai === 'chu_dat') return ly ? `Anh/chị đã cho dừng: ${ly}` : 'Anh/chị đã cho dừng việc này.';
  if (p.loai === 'cho_chu') return ly.replace(/^(k[eẹ]t\s*:?\s*)?cho_chu\s*:?\s*/i, '') || 'Đội AI cần anh/chị quyết.';
  return ly || 'Việc đang dừng, chỉ anh/chị cho chạy lại được.';
}

/** Nút "Cho chạy lại": bình luận của chủ kèm mở lại. Luôn trả câu báo, kể cả khi lỗi. */
export async function guiChoChayLai(ma: string, fetchImpl: typeof fetch = fetch): Promise<{ ok: boolean; cau: string }> {
  const kq = await choChayLai(ma, fetchImpl);
  if (!kq.ok) return { ok: false, cau: loiGhi(kq.status, kq.data?.detail, 'Chưa gửi được, thử lại.') };
  return { ok: true, cau: `Đã cho chạy lại phiếu ${ma}; nhân sự được báo làm tiếp.` };
}

/** Nút "Huỷ việc": đường huỷ của chủ. */
export async function guiHuyViec(ma: string, fetchImpl: typeof fetch = fetch): Promise<{ ok: boolean; cau: string }> {
  const kq = await huyViecCuaChu(ma, fetchImpl);
  if (!kq.ok) return { ok: false, cau: loiGhi(kq.status, kq.data?.detail, 'Chưa huỷ được, thử lại.') };
  return { ok: true, cau: `Đã huỷ phiếu ${ma}.` };
}

const KHOA_DE_SAU = 'vn_v2_can_chu_de_sau';

/** Phiếu chủ đã "Để sau" trong phiên trình duyệt này. Dữ liệu hỏng thì coi như rỗng (cùng khuôn với Làn Đỏ, bài). */
export function docCanChuDeSau(kho: Pick<Storage, 'getItem'> | null = phienTrinhDuyet()): Set<string> {
  try {
    const raw = kho?.getItem(KHOA_DE_SAU);
    const ds: unknown = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(ds) ? ds.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    return new Set();
  }
}

export function ghiCanChuDeSau(
  ds: ReadonlySet<string>,
  kho: Pick<Storage, 'setItem'> | null = phienTrinhDuyet(),
): void {
  try {
    kho?.setItem(KHOA_DE_SAU, JSON.stringify([...ds]));
  } catch {
    /* hết chỗ hay bị chặn: chỉ mất phần nhớ */
  }
}

function phienTrinhDuyet(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage : null;
  } catch {
    return null;
  }
}
