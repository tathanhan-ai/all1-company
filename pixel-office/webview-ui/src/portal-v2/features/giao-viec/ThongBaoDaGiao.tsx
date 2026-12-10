// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/ThongBaoDaGiao.tsx / Khung "Đã giao …"
import { Button } from '@v2/components/ui/button.js';
import { X } from 'lucide-react';

import type { NutMoDoanChat } from './giaoViec.js';

export interface ThongBaoDaGiaoProps {
  dong: string[];
  ma: string | null;
  /** Việc chưa ai nhận vì đoạn chat của người nhận đang tắt: nút mở lại đoạn chat đó trong Claude Desktop. */
  moDoanChat: NutMoDoanChat | null;
  onMoPhieu: (ma: string) => void;
  onDong: () => void;
}

export function ThongBaoDaGiao({ dong, ma, moDoanChat, onMoPhieu, onDong }: ThongBaoDaGiaoProps) {
  return (
    <div
      className="mb-3.5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary/30 bg-primary/8 px-4 py-2.5 text-sm"
      data-testid="giao-viec-thong-bao"
    >
      <div className="min-w-0 flex-1">
        {dong.map((d, i) => (
          <div key={d} className={i === 0 ? 'font-semibold text-foreground' : 'text-xs text-muted-foreground'}>
            {d}
          </div>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {moDoanChat ? (
          <Button asChild variant="default" size="sm" className="h-8 text-xs">
            <a href={moDoanChat.href} data-testid="giao-viec-mo-doan-chat">
              {moDoanChat.nhan}
            </a>
          </Button>
        ) : null}
        {ma ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 text-xs"
            data-testid="giao-viec-mo-phieu"
            onClick={() => onMoPhieu(ma)}
          >
            Mở phiếu {ma}
          </Button>
        ) : null}
        <Button type="button" variant="ghost" size="icon" className="size-8" aria-label="Đóng thông báo" onClick={onDong}>
          <X className="size-3.5" />
        </Button>
      </div>
    </div>
  );
}
