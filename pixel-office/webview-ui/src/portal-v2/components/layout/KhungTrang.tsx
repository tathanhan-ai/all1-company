// Khung trang kiểu Paperclip: đầu trang một dòng (tiêu đề, mô tả nhỏ, nút bên phải), đường kẻ dưới, rồi nội dung.
import type { ReactNode } from 'react';

export interface KhungTrangProps {
  tieuDe: string;
  moTa?: string;
  hanhDong?: ReactNode;
  testId?: string;
  children: ReactNode;
}

export function KhungTrang({ tieuDe, moTa, hanhDong, testId, children }: KhungTrangProps) {
  return (
    <div data-testid={testId} className="flex flex-col gap-6">
      <header className="flex items-center justify-between gap-3 border-b pb-3">
        <div className="flex min-w-0 items-baseline gap-3">
          <h1 className="shrink-0 text-lg font-semibold">{tieuDe}</h1>
          {moTa ? <p className="truncate text-sm text-muted-foreground">{moTa}</p> : null}
        </div>
        {hanhDong ? <div className="flex shrink-0 items-center gap-2">{hanhDong}</div> : null}
      </header>
      {children}
    </div>
  );
}
