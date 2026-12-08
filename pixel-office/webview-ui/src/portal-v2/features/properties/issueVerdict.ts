// typescript ~5.9 / src/portal-v2/features/properties/issueVerdict.ts / Luật bật nút phán quyết của chủ trên một phiếu (thuần, để test)

/**
 * Trạng thái mà trang Phiếu việc cũ (TasksPage) coi là đang chờ chủ phán quyết thường (không phải duyệt đặc cách):
 * `awaiting_ceo` (Chờ Chủ duyệt) và `review` (đã chấm chéo, chờ chủ chốt).
 */
const VERDICT_STATUSES: ReadonlySet<string> = new Set(['awaiting_ceo', 'review']);

export const VERDICT_HINT = 'Phiếu chưa ở bước chờ chủ duyệt';

export function verdictAllowed(status: string | null | undefined): boolean {
  return VERDICT_STATUSES.has(String(status ?? '').trim().toLowerCase());
}

/** Bác bỏ hai bước ngay trên nút: lần một chỉ mở xác nhận, lần hai mới gửi. */
export function rejectClick(armed: boolean): { armed: boolean; send: boolean } {
  return armed ? { armed: false, send: true } : { armed: true, send: false };
}
