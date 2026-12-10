// typescript ~5.9 / src/portal-v2/features/chu/LichTuanGon.tsx / Lịch tuần gọn (máy tính): mỗi bài một dòng, chỉ xem; nút mở cửa sổ duyệt bài
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { Check, ExternalLink, FileText, Play } from 'lucide-react';
import type { ReactNode } from 'react';

import {
  conDuyetDuoc,
  gioPhut,
  type KieuTrangThai,
  laVideo,
  ngayThang,
  nhanLoaiBai,
  nhomTheoNgay,
  trangThaiBai,
  urlBan,
  xemDuocTep,
} from './baiLogic.js';
import type { BaiTuan, TuanNay } from './chuApi.js';

export interface LichTuanGonProps {
  duLieu: TuanNay;
  now: number;
  onXemBai: (maBai: string) => void;
}

const KIEU_HUY_HIEU: Record<KieuTrangThai, string> = {
  cho: 'border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-300',
  xong: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
  dang: 'border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300',
  tat: 'border-border bg-muted text-muted-foreground',
  loi: 'border-red-500/25 bg-red-500/8 text-red-700 dark:text-red-400',
};

function HuyHieu({ kieu, children }: { kieu: KieuTrangThai; children: ReactNode }) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-medium whitespace-nowrap',
        KIEU_HUY_HIEU[kieu],
      )}
    >
      {kieu === 'cho' ? <span aria-hidden className="size-1.5 rounded-full bg-amber-500" /> : null}
      {kieu === 'xong' ? <Check aria-hidden className="size-3.5" /> : null}
      {children}
    </span>
  );
}

/** Ảnh thu nhỏ 56px: ảnh đầu tiên, khung đầu của video (không tiếng, không nút), hoặc biểu tượng bài chữ. */
function AnhNho({ bai }: { bai: BaiTuan }) {
  const i = bai.tep.findIndex(xemDuocTep);
  const url = i >= 0 ? bai.tep_url[i] : undefined;
  const khung = 'relative size-14 shrink-0 overflow-hidden rounded-lg border bg-muted';
  if (i < 0 || !url) {
    return (
      <span className={cn(khung, 'flex items-center justify-center text-muted-foreground')}>
        <FileText aria-hidden className="size-5" />
      </span>
    );
  }
  const src = urlBan(url, bai.ma_bam);
  if (laVideo(bai.tep[i] ?? '')) {
    return (
      <span className={khung}>
        <video
          src={`${src}#t=0.1`}
          muted
          playsInline
          preload="metadata"
          aria-hidden
          tabIndex={-1}
          className="size-full object-cover"
        />
        <span className="absolute inset-0 flex items-center justify-center">
          <span className="flex size-5 items-center justify-center rounded-full bg-black/55 text-white">
            <Play aria-hidden className="size-3 fill-current" />
          </span>
        </span>
      </span>
    );
  }
  return (
    <span className={khung}>
      <img src={src} alt="" className="size-full object-cover" />
    </span>
  );
}

function DongBai({ bai, now, onXemBai }: { bai: BaiTuan; now: number; onXemBai: (maBai: string) => void }) {
  const tt = trangThaiBai(bai, now);
  const duyet = conDuyetDuoc(bai, now);
  const dongDau = bai.chu_thich.split('\n').find((d) => d.trim()) ?? '';
  return (
    <li
      className="flex items-center gap-4 px-4 py-3 transition-colors hover:bg-muted/40"
      data-testid={`lich-bai-${bai.ma_bai}`}
    >
      <span className="w-12 shrink-0 text-[15px] font-semibold tabular-nums">{gioPhut(bai.gio_dang)}</span>
      <AnhNho bai={bai} />
      <div className="min-w-0 flex-1">
        <p className="text-sm text-muted-foreground">{nhanLoaiBai(bai)}</p>
        <p className="line-clamp-2 text-[15px] leading-snug break-words" title={bai.chu_thich}>
          {dongDau || 'Bài chưa có chữ'}
        </p>
      </div>
      <div className="flex shrink-0 flex-wrap items-center justify-end gap-1.5">
        {bai.mau === 'do' && tt.kieu !== 'loi' ? <HuyHieu kieu="loi">Cần xem kỹ</HuyHieu> : null}
        <HuyHieu kieu={tt.kieu}>{tt.nhan}</HuyHieu>
        {tt.link ? (
          <a
            href={tt.link}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-sm font-medium text-primary underline-offset-4 hover:underline"
          >
            Xem bài
            <ExternalLink aria-hidden className="size-3.5" />
          </a>
        ) : null}
      </div>
      <Button
        type="button"
        variant={duyet ? 'default' : 'outline'}
        className="w-28 shrink-0"
        onClick={() => onXemBai(bai.ma_bai)}
        aria-label={`${duyet ? 'Xem và duyệt' : 'Xem'} bài ${bai.gio_chu}`}
        data-testid={`lich-xem-${bai.ma_bai}`}
      >
        {duyet ? 'Xem & duyệt' : 'Xem'}
      </Button>
    </li>
  );
}

export function LichTuanGon({ duLieu, now, onXemBai }: LichTuanGonProps) {
  if (duLieu.bai.length === 0) {
    return (
      <div
        className="flex flex-col items-center gap-2 rounded-xl border border-dashed bg-card px-6 py-12 text-center"
        data-testid="lich-tuan-rong"
      >
        <p className="text-[16px] font-medium">Tuần này chưa có bài</p>
        <p className="text-sm text-muted-foreground">Khi em soạn xong, bài sẽ hiện ở đây để anh/chị duyệt.</p>
      </div>
    );
  }
  const homNay = ngayThang(new Date(now).toISOString());
  return (
    <div className="space-y-5" data-testid="lich-tuan-gon">
      {nhomTheoNgay(duLieu.bai).map((n) => (
        <section key={n.ngay} aria-label={n.ngay} className="space-y-2">
          <h3 className="flex items-center gap-2 px-1 text-sm font-semibold text-muted-foreground">
            {n.ngay}
            {n.bai[0] && ngayThang(n.bai[0].gio_dang) === homNay ? (
              <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
                Hôm nay
              </span>
            ) : null}
          </h3>
          <ul className="divide-y overflow-hidden rounded-xl border bg-card">
            {n.bai.map((b) => (
              <DongBai key={b.ma_bai} bai={b} now={now} onXemBai={onXemBai} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
