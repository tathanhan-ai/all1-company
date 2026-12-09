// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Projects.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/ProjectsPage.tsx / Danh sách dự án kèm tiến độ
import { Button } from '@v2/components/ui/button.js';
import { Plus } from 'lucide-react';

import type { DuAn } from '../../api/phieuApi.js';
import { NHAN_TRANG_THAI_DU_AN, tienDo } from './duAn.js';

export interface ProjectsPageProps {
  duAn: readonly DuAn[];
  soBuocKhoiTao: number;
  onOpenProject: (id: number) => void;
  onOpenOnboarding: () => void;
  onTaoDuAn: () => void;
}

export function ThanhTienDo({ phanTram }: { phanTram: number }) {
  return (
    <div
      role='progressbar'
      aria-valuenow={phanTram}
      aria-valuemin={0}
      aria-valuemax={100}
      className='h-1.5 w-full overflow-hidden rounded-full bg-muted'
    >
      <div className='h-full bg-primary' style={{ width: `${phanTram}%` }} />
    </div>
  );
}

export function ProjectsPage({
  duAn,
  soBuocKhoiTao,
  onOpenProject,
  onOpenOnboarding,
  onTaoDuAn,
}: ProjectsPageProps) {
  const khoiTao = duAn.find((d) => d.dac_biet === 'khoi_tao');
  const khac = duAn.filter((d) => d.dac_biet !== 'khoi_tao');
  return (
    <div data-testid='projects-page' className='flex flex-col gap-4'>
      <header className='flex items-center justify-between gap-2'>
        <h1 className='text-lg font-semibold'>Dự án</h1>
        <Button type='button' size='sm' data-testid='projects-tao' onClick={onTaoDuAn}>
          <Plus className='size-4' />
          Dự án mới
        </Button>
      </header>
      <div className='overflow-hidden rounded-xl border'>
        <button
          type='button'
          data-testid='project-row-khoi-tao'
          onClick={onOpenOnboarding}
          className='flex w-full items-center gap-3 border-b px-3 py-3 text-left text-sm hover:bg-accent/50'
        >
          <span className='size-2.5 shrink-0 rounded-full bg-violet-500' aria-hidden='true' />
          <span className='min-w-0 flex-1 truncate font-medium'>{khoiTao?.ten ?? 'Khởi tạo công ty'}</span>
          <span className='text-xs text-muted-foreground'>{soBuocKhoiTao}/10</span>
          <span className='hidden w-32 sm:block'>
            <ThanhTienDo phanTram={Math.round((soBuocKhoiTao / 10) * 100)} />
          </span>
        </button>
        {khac.length === 0 ? (
          <p className='px-3 py-6 text-center text-sm text-muted-foreground'>Chưa có dự án nào.</p>
        ) : (
          khac.map((d) => (
            <button
              key={d.id}
              type='button'
              data-testid={`project-row-${d.id}`}
              onClick={() => onOpenProject(d.id)}
              className='flex w-full items-center gap-3 border-b px-3 py-3 text-left text-sm last:border-b-0 hover:bg-accent/50'
            >
              <span
                className='size-2.5 shrink-0 rounded-full'
                style={{ backgroundColor: d.mau }}
                aria-hidden='true'
              />
              <span className='min-w-0 flex-1 truncate font-medium'>{d.ten}</span>
              <span className='hidden text-xs text-muted-foreground sm:inline'>
                {NHAN_TRANG_THAI_DU_AN[d.trang_thai] ?? d.trang_thai}
              </span>
              <span className='text-xs tabular-nums text-muted-foreground'>
                {d.so_xong ?? 0}/{d.so_phieu ?? 0}
              </span>
              <span className='hidden w-32 sm:block'>
                <ThanhTienDo phanTram={tienDo(d.so_xong, d.so_phieu)} />
              </span>
            </button>
          ))
        )}
      </div>
    </div>
  );
}
