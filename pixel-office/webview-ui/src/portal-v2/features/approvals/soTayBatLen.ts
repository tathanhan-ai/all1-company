// typescript ~5.9 / src/portal-v2/features/approvals/soTayBatLen.ts / Trang Sổ tay doanh nghiệp chờ chủ xác nhận: trang nào bật lên, nhớ "Để sau", gửi xác nhận hay yêu cầu viết lại

import { normalizeNfc, postJson, requestWikiDraftApi, resolveWikiContentState } from '@v2/api/portalApi.js';

import type { WikiPageStatusItem } from '../../../vn/vnOfficeDrawerHelpers.js';

/** Trang đã có nội dung nháp thật, chờ chủ xác nhận: một bộ lọc cho Hộp thư, nút đầu trang và cửa sổ bật lên. */
export function soTayChoXacNhan(ds: readonly WikiPageStatusItem[] | undefined): WikiPageStatusItem[] {
  return (ds ?? []).filter((w) => resolveWikiContentState(w) === 'pending_review');
}

/** "Để sau" nhớ theo bản: AI viết lại (đổi mã bản) thì bật lại để chủ xem bản mới. */
export function khoaSoTay(w: Pick<WikiPageStatusItem, 'page_name' | 'ma_ban'>): string {
  return `${w.page_name}:${w.ma_ban ?? ''}`;
}

/** Mỗi lúc một cửa sổ, Sổ tay xếp sau cùng: câu hỏi của AI, Làn Đỏ, bài chờ duyệt và việc cần chủ đều có người đang đợi. */
export function chonSoTayBatLen(
  coCuaSoKhac: boolean,
  daDeSau: ReadonlySet<string>,
  ds: readonly WikiPageStatusItem[],
): WikiPageStatusItem | null {
  return coCuaSoKhac ? null : (ds.find((w) => !daDeSau.has(khoaSoTay(w))) ?? null);
}

function cauLoi(status: number, detail: unknown): string {
  return status < 500 && typeof detail === 'string' && detail
    ? detail
    : 'Chưa gửi được, anh/chị bấm lại giúp em.';
}

/** Xác nhận đúng bản chủ vừa đọc (`maBan`); trang đổi sau khi mở thì máy chủ từ chối. Trả câu lỗi, rỗng là xong. */
export async function xacNhanSoTay(
  trang: string,
  maBan: string | undefined,
  fetchImpl: typeof fetch = fetch,
): Promise<string> {
  const res = await postJson<{ detail?: unknown }>(
    '/api/v4/wiki/approve',
    { page_name: trang, approver: 'CEO', ma_ban: maBan ?? '' },
    fetchImpl,
  );
  return res.ok ? '' : cauLoi(res.status, res.data.detail);
}

export async function yeuCauVietLaiSoTay(
  trang: string,
  ghiChu: string,
  fetchImpl: typeof fetch = fetch,
): Promise<string> {
  const res = await requestWikiDraftApi(
    { page_name: trang, instruction_note: normalizeNfc(ghiChu) },
    fetchImpl,
  );
  return res.ok ? '' : cauLoi(res.status, res.data.detail);
}

const KHOA_DE_SAU = 'vn_v2_so_tay_de_sau';

/** Trang chủ đã "Để sau" trong phiên trình duyệt này. Dữ liệu hỏng thì coi như rỗng (cùng khuôn với Làn Đỏ, bài). */
export function docSoTayDeSau(kho: Pick<Storage, 'getItem'> | null = phienTrinhDuyet()): Set<string> {
  try {
    const ds: unknown = JSON.parse(kho?.getItem(KHOA_DE_SAU) ?? '[]');
    return new Set(Array.isArray(ds) ? ds.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    return new Set();
  }
}

export function ghiSoTayDeSau(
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
