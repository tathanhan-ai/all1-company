// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Goals.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/goals/GoalsPage.tsx / Danh sách mục tiêu kèm tiến độ
import { Button } from '@v2/components/ui/button.js';
import { Plus } from 'lucide-react';

import type { MucTieu } from '../../api/phieuApi.js';
import { NHAN_TRANG_THAI_MUC_TIEU, tienDo } from '../projects/duAn.js';
import { ThanhTienDo } from '../projects/ProjectsPage.js';

export interface GoalsPageProps {
  mucTieu: readonly MucTieu[];
  onOpenGoal: (id: number) => void;
  onTaoMucTieu: () => void;
  onGiaoCeo: () => void;
}

export function GoalsPage({ mucTieu, onOpenGoal, onTaoMucTieu, onGiaoCeo }: GoalsPageProps) {
  return (
    <div data-testid='goals-page' className='flex flex-col gap-4'>
      <header className='flex flex-wrap items-center justify-between gap-2'>
        <h1 className='text-lg font-semibold'>Mục tiêu</h1>
        <div className='flex flex-wrap items-center gap-2'>
          <Button type='button' size='sm' variant='outline' data-testid='goals-tao' onClick={onTaoMucTieu}>
            <Plus className='size-4' />
            Mục tiêu mới
          </Button>
          <Button type='button' size='sm' data-testid='goals-giao-ceo' onClick={onGiaoCeo}>
            Giao việc cho CEO kèm mục tiêu 6 dòng
          </Button>
        </div>
      </header>
      {mucTieu.length === 0 ? (
        <p className='text-sm text-muted-foreground'>Chưa có mục tiêu nào.</p>
      ) : (
        <div className='overflow-hidden rounded-xl border'>
          {mucTieu.map((m) => (
            <button
              key={m.id}
              type='button'
              data-testid={`goal-${m.id}`}
              onClick={() => onOpenGoal(m.id)}
              className='flex w-full items-center gap-3 border-b px-3 py-3 text-left text-sm last:border-b-0 hover:bg-accent/50'
            >
              <span className='min-w-0 flex-1 truncate font-medium'>{m.ten}</span>
              <span className='hidden text-xs text-muted-foreground sm:inline'>
                {NHAN_TRANG_THAI_MUC_TIEU[m.trang_thai] ?? m.trang_thai}
              </span>
              <span className='text-xs tabular-nums text-muted-foreground'>
                {m.so_xong ?? 0}/{m.so_phieu ?? 0}
              </span>
              <span className='hidden w-32 sm:block'>
                <ThanhTienDo phanTram={tienDo(m.so_xong, m.so_phieu)} />
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
