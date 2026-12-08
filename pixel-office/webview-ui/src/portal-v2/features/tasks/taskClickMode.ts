// typescript ~5.9 / src/portal-v2/features/tasks/taskClickMode.ts / Bấm một phiếu: mở toàn trang ở cột giữa hay mở khung nổi
import type { PortalV2Context } from '@v2/PortalV2App.js';

export function taskClickMode(ctx: Pick<PortalV2Context, 'onOpenIssue'>): 'issue-view' | 'modal' {
  return ctx.onOpenIssue ? 'issue-view' : 'modal';
}
