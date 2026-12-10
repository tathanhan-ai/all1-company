// typescript ~5.9 / src/portal-v2/features/chu/KhoiBaiChoDuyet.tsx / Dải nhắc số bài chờ đồng ý trên các trang cũ
// 10/12/2026: cùng kiểu dải báo của trang quản trị (chữ text-sm, viền mảnh, nút Button), không còn nút to kiểu điện thoại.
import { Button } from '@v2/components/ui/button.js';
import { BellRing } from 'lucide-react';

export function KhoiBaiChoDuyet({ soBai, onMo }: { soBai: number; onMo: () => void }) {
  return (
    <div
      data-testid="khoi-bai-cho-duyet"
      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/60 bg-amber-500/10 px-3 py-2"
    >
      <p className="flex items-center gap-2 text-sm font-semibold">
        <BellRing className="size-4 text-amber-700 dark:text-amber-300" aria-hidden="true" />
        {`Bài đăng tuần này: ${soBai} chờ anh/chị đồng ý`}
      </p>
      <Button type="button" size="sm" variant="outline" onClick={onMo}>
        Mở Tuần này
      </Button>
    </div>
  );
}
