// Nhiều công ty, một cửa vào (server/src/cuaChung.ts): mỗi công ty có máy chủ riêng, trình duyệt chọn công ty đang xem.
import { getJson, postJson } from './portalApi.js';

export interface CongTyTrenMay {
  slug: string;
  display_name: string;
  industry_template: string;
  /** Công ty chính: web của nó là cửa vào chung nên không tạm dừng được. */
  chinh: boolean;
  /** Được bật chạy song song (khác với tạm dừng). */
  bat: boolean;
  /** Máy chủ của nó đang trả lời. */
  dang_chay: boolean;
  /** Số việc đang chờ chủ; null khi chưa hỏi được. */
  viec_cho: number | null;
}

export interface DanhSachCongTy {
  ok: boolean;
  chay_rieng: boolean;
  dang_xem: string;
  cong_ty: CongTyTrenMay[];
}

export function fetchCongTyApi(fetchImpl: typeof fetch = fetch): Promise<DanhSachCongTy | null> {
  return getJson<DanhSachCongTy>('/api/v5/cong-ty', fetchImpl);
}

export type KetQuaVao =
  | { kq: 'da_vao' }
  /** Máy chưa có cửa chung (bản cũ, bản phát triển): dùng cách đổi kho như trước. */
  | { kq: 'khong_co_cua' }
  | { kq: 'loi'; loi: string };

const HOI_LAI_MS = 2_000;
const CHO_TOI_DA_MS = 120_000;

/** Chọn công ty đang xem; công ty đang tắt thì bật máy chủ của nó rồi chờ lên. Xong thì trang phải tải lại. */
export async function vaoCongTy(
  slug: string,
  tuy: {
    fetchImpl?: typeof fetch;
    ngu?: (ms: number) => Promise<void>;
    khiDangBat?: () => void;
    toiDaMs?: number;
  } = {},
): Promise<KetQuaVao> {
  const { fetchImpl = fetch, khiDangBat, toiDaMs = CHO_TOI_DA_MS } = tuy;
  const ngu = tuy.ngu ?? ((ms: number) => new Promise<void>((xong) => setTimeout(xong, ms)));
  const ma = encodeURIComponent(slug);
  const chon = () =>
    postJson<{ ok?: boolean; chua_chay?: boolean; error?: string }>(
      `/api/cong-ty/chon/${ma}`,
      {},
      fetchImpl,
    );
  let r = await chon();
  if (r.ok && r.data.ok) return { kq: 'da_vao' };
  if (!r.data.chua_chay) {
    return r.status === 404 && !String(r.data.error ?? '').startsWith('Không có công ty')
      ? { kq: 'khong_co_cua' }
      : { kq: 'loi', loi: r.data.error || 'Chưa chuyển được công ty. Thử lại sau giây lát.' };
  }
  const bat = await postJson<{ ok?: boolean; detail?: string }>(
    `/api/v5/cong-ty/${ma}/bat`,
    {},
    fetchImpl,
  );
  if (!bat.ok) {
    return { kq: 'loi', loi: bat.data.detail || 'Chưa bật được công ty này.' };
  }
  khiDangBat?.();
  for (let da = 0; da < toiDaMs; da += HOI_LAI_MS) {
    await ngu(HOI_LAI_MS);
    r = await chon();
    if (r.ok && r.data.ok) return { kq: 'da_vao' };
  }
  return {
    kq: 'loi',
    loi: 'Công ty này đang khởi động lâu hơn thường lệ. Đợi vài phút rồi chọn lại; công ty đang mở vẫn chạy bình thường.',
  };
}

export function tamDungCongTyApi(slug: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: string }>(
    `/api/v5/cong-ty/${encodeURIComponent(slug)}/tam-dung`,
    {},
    fetchImpl,
  );
}
