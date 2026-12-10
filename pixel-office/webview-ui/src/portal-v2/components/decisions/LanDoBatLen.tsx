// typescript ~5.9 / src/portal-v2/components/decisions/LanDoBatLen.tsx / Cửa sổ bật lên: một đề xuất Làn Đỏ đang chờ chủ duyệt, như cửa sổ hỏi ý kiến

import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { Inbox, ShieldAlert } from 'lucide-react';

import type { DecisionItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { RedLaneApprovalCard } from './RedLaneApprovalCard.js';

export interface LanDoBatLenProps {
  deXuat: DecisionItem;
  /** Vị trí của đề xuất này trong số đang chờ (1, 2, …) và tổng số đang chờ. */
  thuTu: number;
  tong: number;
  busy?: boolean;
  thongBao?: string;
  className?: string;
  onDuyet: (id: string, note: string) => void;
  onSua: (id: string, note: string) => void;
  onBacBo: (id: string, note: string) => void;
  /** Cất cửa sổ (đề xuất vẫn chờ ở Hộp thư); không phải lời duyệt. */
  onThuGon: () => void;
  onMoHopThu: () => void;
}

/** Cùng thẻ duyệt và cùng đường ghi phán quyết như Hộp thư; chỉ là chỗ hiện khác, để chủ không phải đi tìm. */
export function LanDoBatLen({
  deXuat,
  thuTu,
  tong,
  busy = false,
  thongBao,
  className,
  onDuyet,
  onSua,
  onBacBo,
  onThuGon,
  onMoHopThu,
}: LanDoBatLenProps) {
  return (
    <div className={cn('flex flex-col bg-background', className)} data-testid="lan-do-bat-len">
      <div className="flex items-start justify-between gap-3 border-b px-5 py-4">
        <div className="flex min-w-0 items-start gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-red-500/12 text-red-600 dark:text-red-400">
            <ShieldAlert className="size-5" />
          </span>
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">Làn Đỏ chờ anh/chị duyệt</span>
              <Badge variant="destructive" className="px-1.5 py-0 text-[11px]">
                {tong > 1 ? `${thuTu}/${tong}` : 'Cần chủ duyệt'}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground">
              Đội AI đang dừng việc này chờ anh/chị quyết. Mã: {deXuat.id}
            </p>
          </div>
        </div>
      </div>

      <div className="max-h-[62dvh] overflow-y-auto px-4 py-4">
        <RedLaneApprovalCard
          key={deXuat.id}
          decision={deXuat}
          busy={busy}
          onApprove={onDuyet}
          onRevise={onSua}
          onReject={onBacBo}
        />
        {thongBao ? (
          <p className="mt-3 text-sm text-muted-foreground" role="status" data-testid="lan-do-bat-len-thong-bao">
            {thongBao}
          </p>
        ) : null}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t px-5 py-3">
        <Button type="button" variant="outline" size="sm" onClick={onThuGon} data-testid="lan-do-thu-gon">
          Thu gọn
        </Button>
        <Button type="button" variant="ghost" size="sm" onClick={onMoHopThu} data-testid="lan-do-mo-hop-thu">
          <Inbox className="size-4" />
          Mở Hộp thư
        </Button>
      </div>
    </div>
  );
}
