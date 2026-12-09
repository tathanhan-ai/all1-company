// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/quetPhieuKet.ts / Quét phiếu kẹt quá 3 giờ và báo kết quả
import { postJson } from '@v2/api/portalApi.js';

import { loiGhi } from '../../api/phieuApi.js';
import { lamMoiV6 } from '../../api/useV6.js';

/** Luôn trả câu để báo cho người dùng, kể cả khi lỗi (postJson không ném lỗi). */
export async function quetPhieuKet(
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; cau: string }> {
  const kq = await postJson<{ detail?: unknown }>('/api/v4/tasks/scan-3h', {}, fetchImpl);
  if (kq.ok) {
    lamMoiV6();
    return { ok: true, cau: 'Đã quét phiếu kẹt quá 3 giờ.' };
  }
  return { ok: false, cau: loiGhi(kq.status, kq.data?.detail, 'Không quét được phiếu kẹt, thử lại.') };
}
