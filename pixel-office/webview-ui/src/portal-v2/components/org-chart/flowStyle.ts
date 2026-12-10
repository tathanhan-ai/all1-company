// typescript ~5.9 / src/portal-v2/components/org-chart/flowStyle.ts
// One look per flow state on the org chart (FlowEdges draws them; the legend explains them).
import type { OrgFlowState } from './orgChartLayout.js';

export const FLOW_COLOR_VAR: Record<OrgFlowState, string> = {
  dispatch: 'var(--org-flow-dispatch)',
  working: 'var(--org-flow-working)',
  review: 'var(--org-flow-review)',
  blocked: 'var(--org-flow-blocked)',
};

export const FLOW_MOTION: Record<OrgFlowState, { dur: number; dots: number; upward: boolean }> = {
  dispatch: { dur: 1.2, dots: 3, upward: false },
  working: { dur: 3.4, dots: 3, upward: false },
  review: { dur: 3.4, dots: 2, upward: true },
  blocked: { dur: 0, dots: 0, upward: false },
};

export const FLOW_LEGEND: ReadonlyArray<{ state: OrgFlowState; label: string; hint: string }> = [
  { state: 'dispatch', label: 'Giao việc', hint: 'Việc mới vừa giao, chạy xuống người nhận' },
  {
    state: 'working',
    label: 'Đang làm',
    hint: 'Việc đang nằm trên bàn vai đó; chấm chỉ chạy khi đoạn chat của vai đó đang làm thật',
  },
  { state: 'review', label: 'Nộp chấm', hint: 'Đã nộp, chạy ngược lên người chấm/duyệt' },
  { state: 'blocked', label: 'Kẹt', hint: 'Chờ người khác, chờ chủ hay thiếu công cụ' },
];

/**
 * Tắt chấm chạy của một đường? Đường "Đang làm" chỉ chạy khi đoạn chat của vai nhận việc đang làm thật
 * (`dangLam` = id các ô có đoạn chat đang làm): phiếu mở mà không ai làm (chờ tới giờ đăng, chờ người khác) đứng yên,
 * để sơ đồ không trông như văn phòng đang chạy. Giao việc và nộp chấm chạy như cũ; tắt chuyển động thì tắt hết.
 */
export function tatChamChay(
  state: OrgFlowState,
  childId: string,
  dangLam: ReadonlySet<string>,
  motionOff: boolean,
): boolean {
  if (motionOff) return true;
  return state === 'working' && !dangLam.has(childId);
}

/** Nhả chuột gần chỗ nhấn (dưới 6 px): là bấm vào ô, không phải kéo sơ đồ. */
export function laBamThe(nhan: { x: number; y: number }, x: number, y: number): boolean {
  return Math.hypot(x - nhan.x, y - nhan.y) < 6;
}
