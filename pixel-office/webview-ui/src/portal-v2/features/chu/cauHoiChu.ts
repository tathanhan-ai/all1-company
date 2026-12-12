// typescript ~5.9 / src/portal-v2/features/chu/cauHoiChu.ts / Câu hỏi nào tự bật lên giữa màn hình
import type { VnPendingQuestionBatch } from '../../../hooks/useExtensionMessages.js';

export function cauHoiBatLen(
  dangKhoiTao: boolean,
  daThuGon: boolean,
  danhSach: readonly VnPendingQuestionBatch[],
): VnPendingQuestionBatch | null {
  if (dangKhoiTao || daThuGon) return null;
  return danhSach[0] ?? null;
}
