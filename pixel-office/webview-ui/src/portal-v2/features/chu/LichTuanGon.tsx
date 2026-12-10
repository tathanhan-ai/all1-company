// typescript ~5.9 / src/portal-v2/features/chu/LichTuanGon.tsx / Lịch tuần gọn (máy tính): mỗi bài một dòng, chỉ xem; nút mở cửa sổ duyệt bài
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { CalendarX2, Check, ExternalLink, FileText, Play } from 'lucide-react';
import { type ReactNode, useEffect, useState } from 'react';

import {
  conDuyetDuoc,
  gioPhut,
  goDuoc,
  type KieuTrangThai,
  laVideo,
  ngayThang,
  nhacGoDuoc,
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
  /** Gỡ một bài đang hẹn khỏi lịch Facebook; trả lỗi để hiện (rỗng là xong). */
  onGoKhoiLich?: (maBai: string) => Promise<string>;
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

/** Nút "Gỡ khỏi lịch": bấm một lần hỏi lại, bấm "Gỡ bài này" mới gửi. */
function NutGo({ bai, onGo }: { bai: BaiTuan; onGo: (maBai: string) => Promise<string> }) {
  const [hoi, setHoi] = useState(false);
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  useEffect(() => {
    if (!hoi) return;
    const hen = setTimeout(() => setHoi(false), 8000);
    return () => clearTimeout(hen);
  }, [hoi]);
  if (!hoi) {
    return (
      <div className="flex flex-col items-end gap-1">
        <Button
          type="button"
          variant="outline"
          className="shrink-0 text-destructive"
          onClick={() => setHoi(true)}
          aria-label={`Gỡ bài ${bai.gio_chu} khỏi lịch Facebook`}
          data-testid={`lich-go-${bai.ma_bai}`}
        >
          <CalendarX2 />
          Gỡ khỏi lịch
        </Button>
        {loi ? (
          <p role="alert" className="text-sm text-destructive">
            {loi}
          </p>
        ) : null}
      </div>
    );
  }
  return (
    <div className="flex shrink-0 items-center gap-1.5" data-testid={`lich-go-hoi-${bai.ma_bai}`}>
      <span className="text-sm text-muted-foreground">Bài này sẽ không lên Facebook.</span>
      <Button
        type="button"
        variant="destructive"
        disabled={dangGui}
        onClick={async () => {
          setDangGui(true);
          const l = await onGo(bai.ma_bai);
          setDangGui(false);
          setHoi(false);
          setLoi(l);
        }}
        data-testid={`lich-go-xac-nhan-${bai.ma_bai}`}
      >
        Gỡ bài này
      </Button>
      <Button type="button" variant="ghost" onClick={() => setHoi(false)}>
        Thôi
      </Button>
    </div>
  );
}

/** Đã bấm gỡ mà bài vẫn còn trong lịch: gửi lại lệnh cho Đăng bài (chủ đã xác nhận ở lần bấm trước). */
function NutNhacGo({ bai, onGo }: { bai: BaiTuan; onGo: (maBai: string) => Promise<string> }) {
  const [dangGui, setDangGui] = useState(false);
  const [bao, setBao] = useState('');
  return (
    <div className="flex flex-col items-end gap-1">
      <Button
        type="button"
        variant="outline"
        disabled={dangGui}
        onClick={async () => {
          setDangGui(true);
          const l = await onGo(bai.ma_bai);
          setDangGui(false);
          setBao(l || 'Đã nhắc Đăng bài gỡ lại.');
        }}
        data-testid={`lich-nhac-go-${bai.ma_bai}`}
      >
        <CalendarX2 />
        Nhắc gỡ lại
      </Button>
      {bao ? (
        <p role="status" className="text-sm text-muted-foreground">
          {bao}
        </p>
      ) : null}
    </div>
  );
}

function DongBai({
  bai,
  now,
  onXemBai,
  onGoKhoiLich,
}: {
  bai: BaiTuan;
  now: number;
  onXemBai: (maBai: string) => void;
  onGoKhoiLich?: (maBai: string) => Promise<string>;
}) {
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
      {onGoKhoiLich && goDuoc(bai, now) ? <NutGo bai={bai} onGo={onGoKhoiLich} /> : null}
      {onGoKhoiLich && nhacGoDuoc(bai, now) ? <NutNhacGo bai={bai} onGo={onGoKhoiLich} /> : null}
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

export function LichTuanGon({ duLieu, now, onXemBai, onGoKhoiLich }: LichTuanGonProps) {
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
              <DongBai key={b.ma_bai} bai={b} now={now} onXemBai={onXemBai} onGoKhoiLich={onGoKhoiLich} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
