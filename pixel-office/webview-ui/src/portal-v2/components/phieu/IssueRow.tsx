// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/IssueRow.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/IssueRow.tsx / Một dòng phiếu trong danh sách
import { cn } from '@v2/lib/utils.js';

import type { PhieuDto } from '../../api/phieuApi.js';
import { ngayNgan } from '../../features/phieu/locPhieu.js';
import { PriorityIcon } from './PriorityIcon.js';
import { StatusIcon } from './StatusIcon.js';

export interface IssueRowProps {
  phieu: PhieuDto;
  tenDuAn?: string;
  coBai?: boolean;
  onOpen: (ma: string) => void;
}

export function IssueRow({ phieu, tenDuAn, coBai, onOpen }: IssueRowProps) {
  const dongPhu = phieu.bi_tra_ve ? 'Bị trả về' : phieu.buoc_con;
  return (
    <button
      type='button'
      data-testid={`issue-row-${phieu.ma}`}
      onClick={() => onOpen(phieu.ma)}
      className='flex w-full min-w-0 cursor-pointer items-center gap-2 border-b border-border px-3 py-2 text-left text-sm transition-colors last:border-b-0 hover:bg-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
    >
      <StatusIcon trangThai={phieu.trang_thai} />
      <span className='shrink-0 font-mono text-xs text-muted-foreground'>{phieu.ma}</span>
      <span className='min-w-0 flex-1'>
        <span className='block truncate'>{phieu.tieu_de}</span>
        {dongPhu ? (
          <span
            className={cn(
              'block truncate text-xs',
              phieu.bi_tra_ve ? 'text-red-600 dark:text-red-400' : 'text-muted-foreground',
            )}
          >
            {dongPhu}
          </span>
        ) : null}
      </span>
      {phieu.dang_chay ? (
        <span
          data-testid={`issue-row-live-${phieu.ma}`}
          className='inline-flex shrink-0 items-center gap-1 rounded-full bg-blue-500/10 px-2 py-0.5 text-xs text-blue-600 dark:text-blue-400'
        >
          <span className='size-1.5 rounded-full bg-blue-500 motion-safe:animate-pulse' aria-hidden='true' />
          Đang chạy
        </span>
      ) : null}
      {coBai ? (
        <span
          data-testid={`issue-row-tuan-nay-${phieu.ma}`}
          className='shrink-0 rounded-full border border-amber-500/50 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-800 dark:text-amber-300'
        >
          Có bài đăng
        </span>
      ) : null}
      {tenDuAn ? (
        <span className='hidden max-w-32 shrink-0 truncate text-xs text-muted-foreground md:inline'>{tenDuAn}</span>
      ) : null}
      <PriorityIcon uuTien={phieu.uu_tien} />
      <span className='hidden max-w-28 shrink-0 truncate text-xs text-muted-foreground sm:inline'>
        {phieu.ten_nguoi_nhan}
      </span>
      <span className='w-11 shrink-0 text-right text-xs text-muted-foreground'>{ngayNgan(phieu.cap_nhat_luc)}</span>
    </button>
  );
}
