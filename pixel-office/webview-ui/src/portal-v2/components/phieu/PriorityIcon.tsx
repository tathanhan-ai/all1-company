// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/PriorityIcon.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/PriorityIcon.tsx / Biểu tượng ưu tiên phiếu, có thể bấm để đổi
import { Button } from '@v2/components/ui/button.js';
import { Popover, PopoverContent, PopoverTrigger } from '@v2/components/ui/popover.js';
import { cn } from '@v2/lib/utils.js';
import { AlertTriangle, ArrowDown, ArrowUp, Minus } from 'lucide-react';
import { useState } from 'react';

import type { UuTien } from '../../api/phieuApi.js';
import { NHAN_UU_TIEN, THU_TU_UU_TIEN } from '../../features/phieu/trangThai.js';

const CAU_HINH: Record<UuTien, { icon: typeof ArrowUp; mau: string }> = {
  critical: { icon: AlertTriangle, mau: 'text-red-600 dark:text-red-400' },
  high: { icon: ArrowUp, mau: 'text-orange-600 dark:text-orange-400' },
  medium: { icon: Minus, mau: 'text-yellow-600 dark:text-yellow-400' },
  low: { icon: ArrowDown, mau: 'text-blue-600 dark:text-blue-400' },
};

export interface PriorityIconProps {
  uuTien: UuTien;
  hienChu?: boolean;
  onChange?: (u: UuTien) => void;
}

export function PriorityIcon({ uuTien, hienChu, onChange }: PriorityIconProps) {
  const [mo, setMo] = useState(false);
  const { icon: Icon, mau } = CAU_HINH[uuTien];
  const nhan = NHAN_UU_TIEN[uuTien];

  const hinh = (
    <span
      className={cn('inline-flex shrink-0 items-center justify-center', mau, onChange && !hienChu && 'cursor-pointer')}
      role='img'
      aria-label={nhan}
    >
      <Icon className='h-3.5 w-3.5' />
    </span>
  );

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

  const nhanNut = `Đổi ưu tiên (hiện tại: ${nhan})`;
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
      <PopoverContent className='w-36 p-1' align='start'>
        {THU_TU_UU_TIEN.map((u) => {
          const c = CAU_HINH[u];
          const PIcon = c.icon;
          return (
            <Button
              key={u}
              variant='ghost'
              size='sm'
              className={cn('w-full justify-start gap-2 text-xs', u === uuTien && 'bg-accent')}
              onClick={() => {
                onChange(u);
                setMo(false);
              }}
            >
              <PIcon className={cn('h-3.5 w-3.5', c.mau)} />
              {NHAN_UU_TIEN[u]}
            </Button>
          );
        })}
      </PopoverContent>
    </Popover>
  );
}
