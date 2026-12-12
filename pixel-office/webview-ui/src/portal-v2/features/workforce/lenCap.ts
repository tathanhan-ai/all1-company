// typescript ~5.9 / src/portal-v2/features/workforce/lenCap.ts / Nhân sự đủ điều kiện lên Lv.4, Lv.5 chờ chủ cho phép
import { postJson } from '@v2/api/portalApi.js';

import type { TrustRosterItem } from '../../../vn/vnOfficeDrawerHelpers.js';

export const KHOA_LEN_CAP_DE_SAU = 'vn_v2_len_cap_de_sau';

export function khoaLenCap(t: TrustRosterItem): string {
  return `${t.agent_slug}:${t.len_cap?.toi ?? ''}`;
}

export function choLenCap(ds: readonly TrustRosterItem[] | undefined): TrustRosterItem[] {
  return (ds ?? []).filter((t) => t.len_cap?.du_dieu_kien && t.len_cap.chu_duyet && t.len_cap.toi !== null);
}

/** Không gấp: chỉ bật lên khi không còn cửa sổ nào khác và còn ít nhất một người chưa "Để sau". */
export function moCuaSoLenCap(
  coCuaSoKhac: boolean,
  daDeSau: ReadonlySet<string>,
  ds: readonly TrustRosterItem[],
): boolean {
  return !coCuaSoKhac && ds.some((t) => !daDeSau.has(khoaLenCap(t)));
}

/** Trả câu lỗi cho chủ, rỗng là xong. Máy chủ trả 200 kèm `ok: false` khi chưa đủ điều kiện. */
export async function chuyenLenCap(slug: string, cap: number, fetchImpl: typeof fetch = fetch): Promise<string> {
  const res = await postJson<{ ok?: boolean; error?: string; detail?: unknown }>(
    '/api/v4/trust/promote',
    { agent_slug: slug, target_level: cap },
    fetchImpl,
  );
  if (res.ok && res.data.ok !== false) return '';
  return (res.status < 500 && res.data.error) || 'Chưa lên cấp được, anh/chị bấm lại giúp em.';
}

export const NGHIA_CAP: Record<number, string> = {
  4: 'Việc nội bộ đã qua chấm chéo thì dùng luôn, anh/chị chỉ xem ngẫu nhiên 1 trong 5 việc.',
  5: 'Việc nội bộ đã qua chấm chéo thì chạy luôn, anh/chị đọc báo cáo cuối ngày.',
};
