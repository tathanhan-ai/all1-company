// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/StatusIcon.tsx@e77fbbee
// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/StatusGlyph.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/StatusIcon.tsx / Biểu tượng trạng thái phiếu, có thể bấm để đổi
import { Button } from '@v2/components/ui/button.js';
import { Popover, PopoverContent, PopoverTrigger } from '@v2/components/ui/popover.js';
import { cn } from '@v2/lib/utils.js';
import {
  Ban,
  Circle,
  CircleCheck,
  CircleDashed,
  CircleDot,
  CircleMinus,
  createLucideIcon,
  type LucideIcon,
} from 'lucide-react';
import { useState } from 'react';

import type { TrangThai } from '../../api/phieuApi.js';
import { COT_BANG, NHAN_TRANG_THAI } from '../../features/phieu/trangThai.js';

type KichCo = 'sm' | 'md' | 'lg';

const PX: Record<KichCo, number> = { sm: 14, md: 16, lg: 20 };

// Vòng hở có quay cho "Đang làm", cùng bán kính 10 như các hình còn lại.
const VongDangLam = createLucideIcon('VongDangLam', [
  ['circle', { cx: '12', cy: '12', r: '10', pathLength: '100', strokeDasharray: '80 20', key: 'tien-do' }],
]);

const HINH: Record<TrangThai, LucideIcon> = {
  backlog: CircleDashed,
  todo: Circle,
  in_progress: VongDangLam,
  in_review: CircleDot,
  blocked: CircleMinus,
  done: CircleCheck,
  cancelled: Ban,
};

const MAU: Record<TrangThai, string> = {
  backlog: 'text-muted-foreground',
  todo: 'text-blue-600 dark:text-blue-400',
  in_progress: 'text-yellow-600 dark:text-yellow-400',
  in_review: 'text-violet-600 dark:text-violet-400',
  blocked: 'text-red-600 dark:text-red-400',
  done: 'text-green-600 dark:text-green-400',
  cancelled: 'text-neutral-500 dark:text-neutral-400',
};

function Hinh({ trangThai, size, className, title }: { trangThai: TrangThai; size: KichCo; className?: string; title?: string }) {
  const Icon = HINH[trangThai];
  const a11y = title ? ({ role: 'img', 'aria-label': title } as const) : ({ 'aria-hidden': true } as const);
  return (
    <Icon
      size={PX[size]}
      className={cn(
        'inline-block shrink-0 align-middle',
        MAU[trangThai],
        trangThai === 'in_progress' && 'motion-safe:animate-spin',
        className,
      )}
      {...a11y}
    />
  );
}

export interface StatusIconProps {
  trangThai: TrangThai;
  size?: KichCo;
  hienChu?: boolean;
  onChange?: (t: TrangThai) => void;
  /** Các trạng thái được chọn trong popover; mặc định mọi cột. */
  choPhep?: readonly TrangThai[];
}

export function StatusIcon({ trangThai, size = 'md', hienChu, onChange, choPhep }: StatusIconProps) {
  const [mo, setMo] = useState(false);
  const nhan = NHAN_TRANG_THAI[trangThai];
  const hinh = <Hinh trangThai={trangThai} size={size} title={nhan} />;

  if (!onChange) {
    return hienChu ? (
      <span className='inline-flex items-center gap-1.5'>
        {hinh}
        <span className='text-sm'>{nhan}</span>
      </span>
    ) : (
      hinh
    );
  }

  const danhSach = COT_BANG.filter((t) => (choPhep ? choPhep.includes(t) : true));
  const nhanNut = `Đổi trạng thái (hiện tại: ${nhan})`;

  return (
    <Popover open={mo} onOpenChange={setMo}>
      <PopoverTrigger asChild>
        {hienChu ? (
          <button
            type='button'
            aria-label={nhanNut}
            className='-mx-1 inline-flex min-h-5 cursor-pointer items-center gap-1.5 rounded px-1 py-0.5 transition-colors hover:bg-accent/50'
          >
            {hinh}
            <span className='text-sm'>{nhan}</span>
          </button>
        ) : (
          <button
            type='button'
            aria-label={nhanNut}
            className='inline-flex cursor-pointer items-center justify-center rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
          >
            {hinh}
          </button>
        )}
      </PopoverTrigger>
      <PopoverContent className='w-40 p-1' align='start'>
        {danhSach.map((t) => (
          <Button
            key={t}
            variant='ghost'
            size='sm'
            className={cn('w-full justify-start gap-2 text-xs', t === trangThai && 'bg-accent')}
            onClick={() => {
              onChange(t);
              setMo(false);
            }}
          >
            <Hinh trangThai={t} size='lg' className={t === 'in_progress' ? 'motion-safe:animate-none' : undefined} />
            {NHAN_TRANG_THAI[t]}
          </Button>
        ))}
      </PopoverContent>
    </Popover>
  );
}
