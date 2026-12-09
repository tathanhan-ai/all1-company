// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/ProjectDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/ProjectView.tsx / Trang một dự án và các phiếu của nó
import { IssueRow } from '@v2/components/phieu/IssueRow.js';
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

import { type DuAn, layMotDuAn, type PhieuDto } from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';
import type { MauGiaoViec } from '../giao-viec/giaoViec.js';
import { NHAN_TRANG_THAI_DU_AN, tienDo } from './duAn.js';
import { ThanhTienDo } from './ProjectsPage.js';

export interface ProjectViewProps {
  duAn: DuAn | null;
  phieu: readonly PhieuDto[];
  onOpenIssue: (ma: string) => void;
  onNewIssue: (mau: MauGiaoViec) => void;
}

export function ProjectView({ duAn, phieu, onOpenIssue, onNewIssue }: ProjectViewProps) {
  if (!duAn) {
    return (
      <div data-testid='project-view' className='text-sm text-muted-foreground'>
        Không tìm thấy dự án này.
      </div>
    );
  }
  const xong = phieu.filter((p) => p.trang_thai === 'done').length;
  return (
    <div data-testid='project-view' className='flex flex-col gap-4'>
      <header className='flex flex-col gap-2'>
        <div className='flex items-center gap-2'>
          <span className='size-3 shrink-0 rounded-full' style={{ backgroundColor: duAn.mau }} aria-hidden='true' />
          <h1 className='min-w-0 flex-1 truncate text-lg font-semibold'>{duAn.ten}</h1>
          <span className='text-xs text-muted-foreground'>
            {NHAN_TRANG_THAI_DU_AN[duAn.trang_thai] ?? duAn.trang_thai}
          </span>
        </div>
        {duAn.mo_ta ? <p className='text-sm text-muted-foreground'>{duAn.mo_ta}</p> : null}
        {duAn.thu_muc ? (
          <p className='text-xs text-muted-foreground'>
            Thư mục:{' '}
            <code data-testid='project-thu-muc' className='rounded bg-muted px-1 py-0.5'>
              {duAn.thu_muc}
            </code>
          </p>
        ) : null}
        <div className='flex items-center gap-2'>
          <span className='w-40'>
            <ThanhTienDo phanTram={tienDo(xong, phieu.length)} />
          </span>
          <span className='text-xs tabular-nums text-muted-foreground'>
            {xong}/{phieu.length}
          </span>
        </div>
      </header>
      <section aria-label='Phiếu việc' className='overflow-hidden rounded-xl border'>
        <div className='flex items-center justify-between gap-2 border-b px-3 py-2'>
          <h2 className='text-sm font-semibold'>Phiếu việc ({phieu.length})</h2>
          <Button
            type='button'
            size='sm'
            data-testid='project-giao-viec'
            onClick={() => onNewIssue({ duAnId: duAn.id })}
          >
            Giao việc mới
          </Button>
        </div>
        {phieu.length === 0 ? (
          <p className='px-3 py-6 text-center text-sm text-muted-foreground'>Dự án này chưa có phiếu việc.</p>
        ) : (
          phieu.map((p) => (
            <div key={p.ma} data-testid={`project-task-${p.ma}`}>
              <IssueRow phieu={p} onOpen={onOpenIssue} />
            </div>
          ))
        )}
      </section>
    </div>
  );
}

export function ProjectViewLive({ duAnId, ctx }: { duAnId: number; ctx: PortalV2Context }) {
  const kq = useV6(`giao-viec-du-an-${duAnId}`, (f) => layMotDuAn(duAnId, f));
  const data = kq && kq.trang === 'co' ? kq.data : null;
  const tuDanhSach = (ctx.duAn ?? []).find((d) => d.id === duAnId) ?? null;
  return (
    <ProjectView
      duAn={data?.du_an ?? tuDanhSach}
      phieu={data?.phieu ?? []}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onNewIssue={(mau) => ctx.onNewIssue?.(mau)}
    />
  );
}
