// typescript ~5.9 / src/portal-v2/features/chu/DenTrangThai.tsx / Đèn trạng thái ba màu ở đầu trang chủ shop
import { cn } from '@v2/lib/utils.js';
import { Check, type LucideIcon, TriangleAlert, X } from 'lucide-react';

import type { DenData, DenViec, MauDen, NguoiGoi } from './chuApi.js';

const KIEU_DEN: Record<MauDen, { Dau: LucideIcon; ten: string; khung: string; cham: string }> = {
  xanh: {
    Dau: Check,
    ten: 'Đèn xanh',
    khung: 'border-emerald-500/50 bg-emerald-500/10',
    cham: 'bg-emerald-600 text-white',
  },
  vang: {
    Dau: TriangleAlert,
    ten: 'Đèn vàng',
    khung: 'border-amber-500/60 bg-amber-500/15',
    cham: 'bg-amber-500 text-amber-950',
  },
  do: {
    Dau: X,
    ten: 'Đèn đỏ',
    khung: 'border-destructive/60 bg-destructive/10',
    cham: 'bg-destructive text-white',
  },
};

export interface DenTrangThaiProps {
  den: DenData | null;
  onViec: (viec: DenViec) => void;
  onGoi: (goi: NguoiGoi) => void;
  dangBan?: boolean;
}

export function DenTrangThai({ den, onViec, onGoi, dangBan = false }: DenTrangThaiProps) {
  if (!den) {
    return (
      <div className="rounded-xl border bg-muted/40 p-3" data-testid="den-trang-thai" role="status">
        Em đang kiểm tra tình trạng đăng bài…
      </div>
    );
  }
  const kieu = KIEU_DEN[den.mau];
  const soDienThoai = den.goi?.dien_thoai.replace(/[^\d+]/g, '') ?? '';
  return (
    <div
      className={cn('space-y-2.5 rounded-xl border p-3', kieu.khung)}
      data-testid="den-trang-thai"
      data-mau={den.mau}
      role="status"
    >
      <div className="flex items-start gap-2.5">
        <span
          className={cn(
            'inline-flex size-8 shrink-0 items-center justify-center rounded-full',
            kieu.cham,
          )}
          aria-label={kieu.ten}
          role="img"
        >
          <kieu.Dau className="size-5" aria-hidden="true" />
        </span>
        <p className="min-w-0 flex-1 text-lg font-semibold">{den.cau}</p>
      </div>
      {den.viec || den.goi ? (
        <div className="flex flex-wrap gap-2">
          {den.viec ? (
            <button
              type="button"
              disabled={dangBan}
              onClick={() => den.viec && onViec(den.viec)}
              className="min-h-12 flex-1 rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-50"
            >
              {den.viec.nhan}
            </button>
          ) : null}
          {den.goi ? (
            <a
              href={soDienThoai ? `tel:${soDienThoai}` : undefined}
              onClick={() => den.goi && onGoi(den.goi)}
              className="inline-flex min-h-12 flex-1 items-center justify-center rounded-xl border bg-background px-4 font-semibold"
              role="button"
            >
              Gọi anh {den.goi.ten}
            </a>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
