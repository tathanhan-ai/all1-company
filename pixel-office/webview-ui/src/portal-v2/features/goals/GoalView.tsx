// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/GoalDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/goals/GoalView.tsx / Trang một mục tiêu: phiếu và dự án liên quan
import { IssueRow } from '@v2/components/phieu/IssueRow.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

import { type DuAn, layDanhSachPhieu, type MucTieu, type PhieuDto } from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';
import { duAnCuaMucTieu, NHAN_TRANG_THAI_MUC_TIEU, tienDo } from '../projects/duAn.js';
import { ThanhTienDo } from '../projects/ProjectsPage.js';

export interface GoalViewProps {
  mucTieu: MucTieu | null;
  phieu: readonly PhieuDto[];
  duAn: readonly DuAn[];
  onOpenIssue: (ma: string) => void;
  onOpenProject: (id: number) => void;
}

export function GoalView({ mucTieu, phieu, duAn, onOpenIssue, onOpenProject }: GoalViewProps) {
  if (!mucTieu) {
    return (
      <div data-testid='goal-view' className='text-sm text-muted-foreground'>
        Không tìm thấy mục tiêu này.
      </div>
    );
  }
  const tenDuAn = new Map(duAn.map((d) => [d.id, d.ten]));
  const cuaMucTieu = duAnCuaMucTieu(phieu, duAn);
  const xong = phieu.filter((p) => p.trang_thai === 'done').length;
  return (
    <div data-testid='goal-view' className='flex flex-col gap-4'>
      <header className='flex flex-col gap-2'>
        <div className='flex items-center gap-2'>
          <h1 className='min-w-0 flex-1 truncate text-lg font-semibold'>{mucTieu.ten}</h1>
          <span className='text-xs text-muted-foreground'>
            {NHAN_TRANG_THAI_MUC_TIEU[mucTieu.trang_thai] ?? mucTieu.trang_thai}
          </span>
        </div>
        {mucTieu.mo_ta ? <p className='text-sm text-muted-foreground'>{mucTieu.mo_ta}</p> : null}
        <div className='flex items-center gap-2'>
          <span className='w-40'>
            <ThanhTienDo phanTram={tienDo(xong, phieu.length)} />
          </span>
          <span className='text-xs tabular-nums text-muted-foreground'>
            {xong}/{phieu.length}
          </span>
        </div>
      </header>
      <section aria-label='Dự án' className='flex flex-col gap-2'>
        <h2 className='text-sm font-semibold'>Dự án</h2>
        {cuaMucTieu.length === 0 ? (
          <p className='text-sm text-muted-foreground'>Chưa có dự án nào gắn với mục tiêu này.</p>
        ) : (
          <div className='flex flex-wrap gap-2'>
            {cuaMucTieu.map((d) => (
              <button
                key={d.id}
                type='button'
                data-testid={`goal-project-${d.id}`}
                onClick={() => onOpenProject(d.id)}
                className='inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs hover:bg-accent/50'
              >
                <span className='size-2 rounded-full' style={{ backgroundColor: d.mau }} aria-hidden='true' />
                {d.ten}
              </button>
            ))}
          </div>
        )}
      </section>
      <section aria-label='Phiếu việc' className='overflow-hidden rounded-xl border'>
        <h2 className='border-b px-3 py-2 text-sm font-semibold'>Phiếu việc ({phieu.length})</h2>
        {phieu.length === 0 ? (
          <p className='px-3 py-6 text-center text-sm text-muted-foreground'>Mục tiêu này chưa có phiếu việc.</p>
        ) : (
          phieu.map((p) => (
            <IssueRow
              key={p.ma}
              phieu={p}
              tenDuAn={p.du_an_id !== null ? tenDuAn.get(p.du_an_id) : undefined}
              onOpen={onOpenIssue}
            />
          ))
        )}
      </section>
    </div>
  );
}

export function GoalViewLive({ mucTieuId, ctx }: { mucTieuId: number; ctx: PortalV2Context }) {
  const kq = useV6(`giao-viec-muc-tieu-${mucTieuId}`, (f) => layDanhSachPhieu({ muc_tieu_id: mucTieuId }, f));
  const phieu = kq && kq.trang === 'co' ? kq.data : [];
  return (
    <GoalView
      mucTieu={(ctx.mucTieu ?? []).find((m) => m.id === mucTieuId) ?? null}
      phieu={phieu}
      duAn={ctx.duAn ?? []}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onOpenProject={(id) => ctx.onOpenProject?.(id)}
    />
  );
}
