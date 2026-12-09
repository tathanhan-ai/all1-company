// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/MetricCard.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/MetricCard.tsx / Ô số liệu của Tổng quan
import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';

export interface MetricCardProps {
  icon: LucideIcon;
  giaTri: string | number;
  nhan: string;
  moTa?: ReactNode;
  onClick?: () => void;
  testId?: string;
}

export function MetricCard({ icon: Icon, giaTri, nhan, moTa, onClick, testId }: MetricCardProps) {
  const noiDung = (
    <div className='flex items-start justify-between gap-3'>
      <div className='min-w-0 flex-1'>
        <p className='text-2xl font-semibold tabular-nums tracking-tight sm:text-3xl'>{giaTri}</p>
        <p className='mt-1 text-xs font-medium text-muted-foreground sm:text-sm'>{nhan}</p>
        {moTa ? <div className='mt-1.5 hidden text-xs text-muted-foreground/70 sm:block'>{moTa}</div> : null}
      </div>
      <Icon aria-hidden='true' className='mt-1.5 h-4 w-4 shrink-0 text-muted-foreground/50' />
    </div>
  );
  const lop = 'h-full w-full rounded-lg border border-border px-4 py-4 text-left sm:px-5 sm:py-5';
  if (onClick) {
    return (
      <button
        type='button'
        data-testid={testId}
        onClick={onClick}
        className={`${lop} cursor-pointer transition-colors hover:bg-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring`}
      >
        {noiDung}
      </button>
    );
  }
  return (
    <div data-testid={testId} className={lop}>
      {noiDung}
    </div>
  );
}
