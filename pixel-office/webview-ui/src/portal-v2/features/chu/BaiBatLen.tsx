// typescript ~5.9 / src/portal-v2/features/chu/BaiBatLen.tsx / Cửa sổ bật lên "Bài Fanpage chờ duyệt": một bài, video nhỏ bên trái, nội dung bên phải
// Cùng chốt duyệt với thẻ bài điện thoại (theBai.tsx): đếm giây xem, đánh dấu giá/ngày, tô từ rủi ro, Hoàn tác 10 giây.
import { Badge } from '@v2/components/ui/badge.js';
import { Button, buttonVariants } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { CalendarCheck2, Check, ChevronRight, FileText, MessageSquareText } from 'lucide-react';

import { ngayThang,nhanLoaiBai } from './baiLogic.js';
import type { BaiTuan } from './chuApi.js';
import {
  ChuThichBai,
  type KemDongY,
  LoiGui,
  LoiTep,
  NutDongY,
  TepBai,
  TinhTrangBai,
  useTheBai,
  XacNhanBanMoi,
  XacNhanGiaNgay,
} from './theBai.js';
import type { CanhBai } from './useDuyetBai.js';

export interface BaiBatLenProps {
  bai: BaiTuan;
  /** Vị trí trong các bài đang chờ (null: bài không chờ, ví dụ đã đồng ý, mở bằng nút "Xem"). */
  viTri: { thuTu: number; tong: number } | null;
  canh: CanhBai;
  /** Bài vừa đồng ý ngay trước bài này: còn Hoàn tác được thì hiện một dòng trên đầu cửa sổ. */
  vuaDongYTruoc?: { bai: BaiTuan; dangGui: boolean } | null;
  coBaiTiep: boolean;
  className?: string;
  onDongY: (bai: BaiTuan, kem: KemDongY) => void;
  onSua: (bai: BaiTuan) => void;
  onBo: (bai: BaiTuan) => void;
  onHoanTac: (bai: BaiTuan) => void;
  onDaXemBanMoi: () => void;
  /** Cất cửa sổ (bài vẫn chờ ở lịch tuần); không phải lời duyệt. */
  onDeSau: () => void;
  onBaiTiep: () => void;
}

export function BaiBatLen({
  bai,
  viTri,
  canh,
  vuaDongYTruoc,
  coBaiTiep,
  className,
  onDongY,
  onSua,
  onBo,
  onHoanTac,
  onDaXemBanMoi,
  onDeSau,
  onBaiTiep,
}: BaiBatLenProps) {
  const t = useTheBai(bai, canh.hoanTacDen);
  const coTep = t.tepUrl.length > 0;
  const tieuDeId = `bai-bat-len-tieu-de-${bai.ma_bai}`;
  const ngay = ngayThang(bai.gio_dang);

  return (
    <article
      ref={t.khung}
      aria-labelledby={tieuDeId}
      className={cn('flex max-h-[88dvh] flex-col bg-background', className)}
      data-testid="bai-bat-len"
    >
      <header className="flex shrink-0 items-start gap-3 border-b px-5 py-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
          <CalendarCheck2 className="size-5" />
        </span>
        <div className="min-w-0 space-y-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <h2 id={tieuDeId} className="font-semibold">
              {viTri ? 'Bài Fanpage chờ duyệt' : 'Bài Fanpage'}
            </h2>
            {viTri && viTri.tong > 1 ? (
              <Badge variant="secondary" className="tabular-nums">{`${viTri.thuTu}/${viTri.tong}`}</Badge>
            ) : null}
          </div>
          <p className="text-sm text-muted-foreground">
            Xem kỹ bài rồi bấm Đồng ý. Chưa bấm thì bài không đăng.
          </p>
        </div>
      </header>

      {vuaDongYTruoc ? (
        <div
          role="status"
          className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-emerald-500/8 px-5 py-2 text-sm"
          data-testid="bai-bat-len-vua-dong-y"
        >
          <span className="flex items-center gap-1.5 text-emerald-700 dark:text-emerald-400">
            <Check className="size-4 shrink-0" />
            {`Đã đồng ý bài ${vuaDongYTruoc.bai.gio_chu}.`}
          </span>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={vuaDongYTruoc.dangGui}
            onClick={() => onHoanTac(vuaDongYTruoc.bai)}
          >
            Hoàn tác
          </Button>
        </div>
      ) : null}

      <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
          {/* Bài chỉ có chữ: màn hẹp bỏ khung trống để thấy chữ ngay. */}
          <div
            className={cn(
              'mx-auto w-full max-w-[180px] shrink-0 space-y-2 sm:mx-0 sm:w-[200px] sm:max-w-none',
              coTep ? '' : 'hidden sm:block',
            )}
          >
            {coTep ? (
              <TepBai t={t} bai={bai} gon />
            ) : (
              <div className="flex aspect-[9/16] w-full flex-col items-center justify-center gap-2 rounded-lg border border-dashed text-sm text-muted-foreground">
                <FileText className="size-6" />
                Bài chỉ có chữ
              </div>
            )}
          </div>

          <div className="min-w-0 flex-1 space-y-3 text-[15px] leading-relaxed">
            <p className="font-semibold">
              {[bai.gio_chu, ngay, nhanLoaiBai(bai)].filter(Boolean).join(' · ')}
            </p>
            {bai.mau === 'do' || bai.co_ai ? (
              <div className="flex flex-wrap gap-1.5">
                {bai.mau === 'do' ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-red-500/25 bg-red-500/8 px-2.5 py-0.5 text-sm font-medium text-red-700 dark:text-red-400">
                    <span aria-hidden className="size-1.5 rounded-full bg-red-500" />
                    {bai.co_nguoi_ai ? 'Có nhân vật AI: xem kỹ' : 'Cần xem kỹ'}
                  </span>
                ) : null}
                {bai.co_ai ? (
                  <span className="inline-flex items-center rounded-full border bg-muted/50 px-2.5 py-0.5 text-sm text-muted-foreground">
                    Video có sử dụng AI
                  </span>
                ) : null}
              </div>
            ) : null}

            <ChuThichBai t={t} bai={bai} gon />
            <LoiTep t={t} />
            <p className="text-sm text-muted-foreground">{`Vì sao có bài này: ${bai.vi_sao}`}</p>

            <TinhTrangBai t={t} bai={bai} dangGui={canh.dangGui} onHoanTac={onHoanTac} gon />
            <LoiGui loi={canh.loi} />
            <XacNhanBanMoi t={t} vuaDoi={canh.vuaDoi} onDaXemBanMoi={onDaXemBanMoi} gon />
            <XacNhanGiaNgay t={t} bai={bai} gon />

            {t.moiBo ? (
              <button
                type="button"
                disabled={canh.dangGui}
                onClick={() => onBo(bai)}
                className="text-sm text-muted-foreground underline-offset-4 hover:text-destructive hover:underline disabled:opacity-50"
              >
                Bỏ bài này (không đăng)
              </button>
            ) : null}
          </div>
        </div>
      </div>

      <footer className="flex shrink-0 flex-wrap items-center gap-2 border-t bg-muted/30 px-5 py-3">
        {t.moiDongY ? (
          <NutDongY
            t={t}
            bai={bai}
            dangGui={canh.dangGui}
            vuaDoi={canh.vuaDoi}
            onDongY={onDongY}
            className={cn(buttonVariants({ size: 'lg' }), 'min-w-28')}
          />
        ) : null}
        {t.moiSua ? (
          <Button
            type="button"
            variant="outline"
            size="lg"
            disabled={canh.dangGui}
            onClick={() => onSua(bai)}
          >
            <MessageSquareText />
            Nhắn AI sửa
          </Button>
        ) : null}
        <Button type="button" variant="ghost" size="lg" onClick={onDeSau} data-testid="bai-bat-len-de-sau">
          {viTri ? 'Để sau' : 'Đóng'}
        </Button>
        {coBaiTiep ? (
          <Button
            type="button"
            variant="ghost"
            size="lg"
            className="ml-auto"
            onClick={onBaiTiep}
            data-testid="bai-bat-len-bai-tiep"
          >
            Bài tiếp
            <ChevronRight />
          </Button>
        ) : null}
      </footer>
    </article>
  );
}
