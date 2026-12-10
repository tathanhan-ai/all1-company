// typescript ~5.9 / src/portal-v2/components/layout/OTrong.tsx / Ô "chưa có gì" dùng chung cho mọi danh sách quản trị
// 10/12/2026: trước đây có 5 kiểu (Card viền đứt, <p> xám, chữ giữa text-xs...); giờ một kiểu: viền đứt mảnh, chữ text-sm.
import type { ReactNode } from 'react';

export function OTrong({ children, testId }: { children: ReactNode; testId?: string }) {
  return (
    <p
      data-testid={testId}
      className="rounded-lg border border-dashed px-3 py-4 text-center text-sm text-muted-foreground"
    >
      {children}
    </p>
  );
}
