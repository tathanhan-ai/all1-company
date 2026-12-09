// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/StatusBadge.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/NhanTrangThai.tsx / Nhãn trạng thái của dự án và mục tiêu
import { cn } from '@v2/lib/utils.js';

const MAU: Readonly<Record<string, string>> = {
  in_progress: 'bg-blue-500/10 text-blue-600 dark:text-blue-400',
  active: 'bg-blue-500/10 text-blue-600 dark:text-blue-400',
  completed: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400',
  achieved: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400',
  cancelled: 'bg-red-500/10 text-red-600 dark:text-red-400',
};

export function NhanTrangThai({ trangThai, nhan }: { trangThai: string; nhan: string }) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium',
        MAU[trangThai] ?? 'bg-muted text-muted-foreground',
      )}
    >
      {nhan}
    </span>
  );
}
