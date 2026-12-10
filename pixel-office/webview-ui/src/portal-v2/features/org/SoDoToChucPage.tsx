// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/OrgChart.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/org/SoDoToChucPage.tsx / Trang đội AI: luồng giao việc
import type { PortalV2Context } from '../../PortalV2App.js';
import { WorkforcePage } from '../workforce/WorkforcePage.js';

/** Thẻ mở sẵn khi điều hướng tới trang; 'so_do' cũ (sơ đồ đơn giản đã bỏ) mở luồng giao việc như 'luong'. */
export type TheSoDo = 'so_do' | 'luong' | 'them_vai';

/**
 * Trang dễ quan sát nhân sự AI làm việc nhất: sơ đồ cây tổ chức có luồng giao việc (WorkforcePage), mở thẳng, không
 * còn thẻ "Sơ đồ" đơn giản (chủ dự án bỏ 10/12/2026). 'them_vai' mở bảng vai để thêm nhân sự.
 */
export function SoDoToChucPage({ ctx, theMacDinh }: { ctx: PortalV2Context; theMacDinh?: TheSoDo | null }) {
  return (
    <div className="space-y-3" data-testid="so-do-to-chuc-page">
      {theMacDinh === 'them_vai' ? <WorkforcePage ctx={ctx} defaultTab="roster_table" /> : <WorkforcePage ctx={ctx} />}
    </div>
  );
}
