// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/EntityRow.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/DongThucThe.tsx / Một dòng thực thể (dự án, mục tiêu)
import { cn } from '@v2/lib/utils.js';
import type { ReactNode } from 'react';

export interface DongThucTheProps {
  leading?: ReactNode;
  identifier?: string;
  title: string;
  subtitle?: ReactNode;
  meta?: ReactNode;
  trailing?: ReactNode;
  onClick?: () => void;
  testId?: string;
  className?: string;
}

export function DongThucThe({
  leading,
  identifier,
  title,
  subtitle,
  meta,
  trailing,
  onClick,
  testId,
  className,
}: DongThucTheProps) {
  const noiDung = (
    <>
      {leading ? <div className='flex shrink-0 items-center gap-2'>{leading}</div> : null}
      <div className={cn('min-w-0', !meta && 'flex-1')}>
        <div className='flex items-center gap-2'>
          {identifier ? (
            <span className='shrink-0 font-mono text-xs text-muted-foreground'>{identifier}</span>
          ) : null}
          <span className='truncate' title={title}>
            {title}
          </span>
        </div>
        {subtitle ? <p className='mt-0.5 min-h-4 truncate text-xs text-muted-foreground'>{subtitle}</p> : null}
      </div>
      {meta ? <div className='flex shrink-0 items-center gap-2'>{meta}</div> : null}
      {meta ? <div className='flex-1' /> : null}
      {trailing ? <div className='flex shrink-0 items-center gap-2'>{trailing}</div> : null}
    </>
  );
  const lop = cn(
    'flex w-full items-center gap-3 border-b border-border px-4 py-2 text-left text-sm transition-colors last:border-b-0',
    onClick && 'cursor-pointer hover:bg-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
    className,
  );
  if (onClick) {
    return (
      <button type='button' data-testid={testId} onClick={onClick} className={lop}>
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
