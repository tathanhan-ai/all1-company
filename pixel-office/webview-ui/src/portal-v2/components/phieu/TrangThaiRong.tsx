// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/EmptyState.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/TrangThaiRong.tsx / Trạng thái rỗng: biểu tượng, câu chữ, nút
import { Button } from '@v2/components/ui/button.js';
import { Plus } from 'lucide-react';
import type { ElementType } from 'react';

export interface TrangThaiRongProps {
  icon: ElementType;
  message: string;
  action?: string;
  onAction?: () => void;
  testId?: string;
}

export function TrangThaiRong({ icon: Icon, message, action, onAction, testId }: TrangThaiRongProps) {
  return (
    <div data-testid={testId} className='flex w-full flex-col items-center justify-center gap-4 py-12 text-center'>
      <div className='rounded-full bg-muted/50 p-4' aria-hidden='true'>
        <Icon className='size-8 text-muted-foreground/60' />
      </div>
      <p className='max-w-md text-sm text-muted-foreground'>{message}</p>
      {action && onAction ? (
        <Button type='button' onClick={onAction}>
          <Plus className='mr-1.5 size-4' />
          {action}
        </Button>
      ) : null}
    </div>
  );
}
