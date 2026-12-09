// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/OrgChartControls.tsx@e77fbbee
import { Maximize2, Minus, Plus } from 'lucide-react';

import { Button } from '../ui/button.js';

export interface OrgChartControlsProps {
  onPhongTo: () => void;
  onThuNho: () => void;
  onVuaKhung: () => void;
}

/** Ba nút điều khiển máy quay của sơ đồ. */
export function OrgChartControls({ onPhongTo, onThuNho, onVuaKhung }: OrgChartControlsProps) {
  return (
    <div className='flex items-center gap-1' role='group' aria-label='Điều khiển sơ đồ'>
      <Button variant='outline' size='icon' className='size-8' aria-label='Thu nhỏ' title='Thu nhỏ' onClick={onThuNho}>
        <Minus className='size-4' />
      </Button>
      <Button variant='outline' size='icon' className='size-8' aria-label='Phóng to' title='Phóng to' onClick={onPhongTo}>
        <Plus className='size-4' />
      </Button>
      <Button variant='outline' size='icon' className='size-8' aria-label='Vừa khung' title='Vừa khung' onClick={onVuaKhung}>
        <Maximize2 className='size-4' />
      </Button>
    </div>
  );
}
