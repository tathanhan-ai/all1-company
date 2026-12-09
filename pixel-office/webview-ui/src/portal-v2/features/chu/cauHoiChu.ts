// typescript ~5.9 / src/portal-v2/features/chu/cauHoiChu.ts / Câu hỏi nào được hiện cho chủ shop
import { isFormCard, isPermissionCard } from '@v2/components/decisions/decisionAnswers.js';

import type { CrmSectionId } from '../../../crm/crmTypes.js';
import type { VnPendingQuestionBatch } from '../../../hooks/useExtensionMessages.js';

/**
 * Việc kỹ thuật, hộp xin quyền và biểu mẫu của máy thuộc về người cài đặt
 * (docs/27: không bao giờ nhờ chủ shop việc kỹ thuật).
 */
export function laCauHoiCuaChu(batch: VnPendingQuestionBatch): boolean {
  return (batch.nguoi_nhan ?? 'chu') === 'chu' && !isPermissionCard(batch) && !isFormCard(batch);
}

/** Hộp hỏi tự bật chỉ ở cổng điều hành, không bao giờ đè lên trang chủ shop. */
export function cauHoiBatLen(
  section: CrmSectionId,
  dangKhoiTao: boolean,
  daThuGon: boolean,
  danhSach: readonly VnPendingQuestionBatch[],
): VnPendingQuestionBatch | null {
  if (section === 'chu' || dangKhoiTao || daThuGon) return null;
  return danhSach[0] ?? null;
}

/** Màn khởi tạo công ty là việc của người cài đặt: không hiện trên trang chủ shop. */
export function hienKhoiTao(dangKhoiTao: boolean, section: CrmSectionId): boolean {
  return dangKhoiTao && section !== 'chu';
}
