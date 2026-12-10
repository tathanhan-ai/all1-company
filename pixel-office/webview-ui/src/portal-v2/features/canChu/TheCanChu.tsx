// typescript ~5.9 / src/portal-v2/features/canChu/TheCanChu.tsx / Thẻ "Cần anh/chị": một phiếu Kẹt cần chủ, nút Cho chạy lại, Huỷ việc, Nhắn CEO (Hộp thư và cửa sổ bật lên)
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { CirclePause, MessageSquareText, Play, X } from 'lucide-react';
import { useState } from 'react';

import type { PhieuCanChu } from '../../api/phieuApi.js';
import { cauVeKet } from './canChuLogic.js';

export interface TheCanChuProps {
  phieu: PhieuCanChu;
  busy?: boolean;
  thongBao?: string;
  /** Cửa sổ bật lên: vị trí trong số phiếu đang chờ. */
  viTri?: { thuTu: number; tong: number } | null;
  className?: string;
  onChoChayLai: (ma: string) => void;
  onHuy: (ma: string) => void;
  onNhanCeo: (ma: string) => void;
  onMoPhieu?: (ma: string) => void;
  /** Chỉ có ở cửa sổ bật lên: cất cửa sổ, phiếu vẫn chờ ở Hộp thư. */
  onDeSau?: () => void;
}

export function TheCanChu({
  phieu,
  busy = false,
  thongBao,
  viTri,
  className,
  onChoChayLai,
  onHuy,
  onNhanCeo,
  onMoPhieu,
  onDeSau,
}: TheCanChuProps) {
  const [hoiHuy, setHoiHuy] = useState(false);
  const tien = `can-chu-${phieu.ma}`;
  return (
    <article
      data-testid={tien}
      className={cn('flex flex-col gap-2 rounded-lg border bg-background px-3 py-2', className)}
    >
      <header className="flex items-start gap-2">
        <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-amber-500/12 text-amber-700 dark:text-amber-400">
          <CirclePause className="size-4" />
        </span>
        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="font-semibold">Cần anh/chị</span>
            {viTri && viTri.tong > 1 ? (
              <span className="text-xs tabular-nums text-muted-foreground">{`${viTri.thuTu}/${viTri.tong}`}</span>
            ) : null}
          </div>
          <button
            type="button"
            data-testid={`${tien}-mo`}
            onClick={() => onMoPhieu?.(phieu.ma)}
            className="block w-full truncate text-left text-sm hover:underline"
          >
            [{phieu.ma}] {phieu.tieu_de}
          </button>
          <p className="text-sm text-muted-foreground">
            {phieu.ten_nguoi_nhan ? `${phieu.ten_nguoi_nhan}: ` : ''}
            {cauVeKet(phieu)}
          </p>
        </div>
      </header>
      {thongBao ? (
        <p role="status" className="text-sm text-muted-foreground" data-testid={`${tien}-thong-bao`}>
          {thongBao}
        </p>
      ) : null}
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="sm"
          disabled={busy}
          data-testid={`${tien}-chay-lai`}
          onClick={() => onChoChayLai(phieu.ma)}
          className="bg-emerald-600 text-white hover:bg-emerald-700"
        >
          <Play className="size-4" />
          Cho chạy lại
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={busy}
          data-testid={`${tien}-nhan-ceo`}
          onClick={() => onNhanCeo(phieu.ma)}
        >
          <MessageSquareText className="size-4" />
          Nhắn CEO
        </Button>
        {hoiHuy ? (
          <>
            <Button
              type="button"
              size="sm"
              variant="destructive"
              disabled={busy}
              data-testid={`${tien}-huy-chac`}
              onClick={() => {
                setHoiHuy(false);
                onHuy(phieu.ma);
              }}
            >
              Huỷ hẳn việc này
            </Button>
            <Button type="button" size="sm" variant="ghost" onClick={() => setHoiHuy(false)}>
              Thôi
            </Button>
          </>
        ) : (
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={busy}
            data-testid={`${tien}-huy`}
            onClick={() => setHoiHuy(true)}
          >
            <X className="size-4" />
            Huỷ việc
          </Button>
        )}
        {onDeSau ? (
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="ml-auto"
            data-testid={`${tien}-de-sau`}
            onClick={onDeSau}
          >
            Để sau
          </Button>
        ) : null}
      </div>
    </article>
  );
}
