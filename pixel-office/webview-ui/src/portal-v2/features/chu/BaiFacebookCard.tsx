// typescript ~5.9 / src/portal-v2/features/chu/BaiFacebookCard.tsx / Một bài xem trước giống Facebook, kèm nút duyệt
import { cn } from '@v2/lib/utils.js';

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

export interface BaiFacebookCardProps {
  bai: BaiTuan;
  tenTrang: string;
  /** Mốc hết hạn nút "Hoàn tác" (mili giây). */
  hoanTacDen?: number;
  dangGui?: boolean;
  loi?: string;
  /** Bài bị đổi bản trong lúc đang xem: phải xác nhận đã xem rồi mới đồng ý được. */
  vuaDoi?: boolean;
  onDaXemBanMoi?: () => void;
  onDongY: (bai: BaiTuan, kem: KemDongY) => void;
  onSua: (bai: BaiTuan) => void;
  onBo: (bai: BaiTuan) => void;
  onHoanTac: (bai: BaiTuan) => void;
}

export function BaiFacebookCard({
  bai,
  tenTrang,
  hoanTacDen,
  dangGui = false,
  loi,
  vuaDoi = false,
  onDaXemBanMoi,
  onDongY,
  onSua,
  onBo,
  onHoanTac,
}: BaiFacebookCardProps) {
  const t = useTheBai(bai, hoanTacDen);

  return (
    <article
      ref={t.khung}
      data-testid={`bai-${bai.ma_bai}`}
      className={cn('space-y-3 rounded-xl border bg-card p-4', bai.mau === 'do' && 'border-red-500')}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-bold">{bai.gio_chu}</h3>
        {bai.mau === 'do' ? (
          <span className="rounded-full bg-red-600 px-3 py-1 text-[16px] font-semibold text-white">
            Cần xem kỹ
          </span>
        ) : null}
      </div>
      <div className="flex items-center gap-2">
        <span
          aria-hidden
          className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary font-bold text-primary-foreground"
        >
          {tenTrang.trim().charAt(0).toUpperCase()}
        </span>
        <span className="font-semibold">{tenTrang}</span>
      </div>

      <ChuThichBai t={t} bai={bai} />
      <TepBai t={t} bai={bai} />
      <LoiTep t={t} />
      {bai.co_ai ? <p className="text-[16px] text-muted-foreground">Video có sử dụng AI</p> : null}
      <p className="text-[16px] text-muted-foreground">{`Vì sao có bài này: ${bai.vi_sao}`}</p>

      <TinhTrangBai t={t} bai={bai} dangGui={dangGui} onHoanTac={onHoanTac} />
      <LoiGui loi={loi} />
      <XacNhanBanMoi t={t} vuaDoi={vuaDoi} onDaXemBanMoi={onDaXemBanMoi} />
      <XacNhanGiaNgay t={t} bai={bai} />

      {t.moiDongY ? (
        <NutDongY
          t={t}
          bai={bai}
          dangGui={dangGui}
          vuaDoi={vuaDoi}
          onDongY={onDongY}
          className="min-h-14 w-full rounded-xl bg-emerald-600 px-4 font-bold text-white disabled:opacity-50"
        />
      ) : null}
      {t.moiSua || t.moiBo ? (
        <div className="flex gap-2">
          {t.moiSua ? (
            <button
              type="button"
              disabled={dangGui}
              onClick={() => onSua(bai)}
              className="min-h-12 flex-1 rounded-xl border px-4 font-semibold"
            >
              Sửa
            </button>
          ) : null}
          {t.moiBo ? (
            <button
              type="button"
              disabled={dangGui}
              onClick={() => onBo(bai)}
              className="min-h-12 flex-1 rounded-xl border px-4 font-semibold"
            >
              Bỏ bài này
            </button>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}
