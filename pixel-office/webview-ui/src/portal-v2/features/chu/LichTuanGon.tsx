// typescript ~5.9 / src/portal-v2/features/chu/LichTuanGon.tsx / Bài của một ngày, kèm thanh chọn ngày: mỗi bài một dòng (màn hẹp thì nhãn và nút xuống hàng dưới), chỉ xem; nút mở cửa sổ duyệt bài
import { AnhBia } from '@v2/components/files/AnhBia.js';
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { CalendarX2, Check, ChevronLeft, ChevronRight, ExternalLink, FileText, Play } from 'lucide-react';
import { type ReactNode, useState } from 'react';

import {
  baiConHien,
  baiTrongNgay,
  cacTuanCoBai,
  cauGiuGio,
  conDuyetDuoc,
  congNgay,
  gioPhut,
  goDuoc,
  khoaNgay,
  type KieuTrangThai,
  laVideo,
  ngayMoTuan,
  ngayThang,
  nhacGoDuoc,
  nhanLoaiBai,
  thuHaiCua,
  thuNgay,
  trangThaiBai,
  urlBan,
  xemDuocTep,
} from './baiLogic.js';
import type { BaiTuan, TuanNay } from './chuApi.js';

export interface LichTuanGonProps {
  duLieu: TuanNay;
  now: number;
  /** Ngày đang xem (khoá `khoaNgay`). */
  ngay: string;
  onChonNgay: (ngay: string) => void;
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

/** Ảnh thu nhỏ 56px: ảnh đầu tiên, ảnh bìa của video (không tải video), hoặc biểu tượng bài chữ. */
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
        <AnhBia src={bai.bia_url?.[i]} className="size-full" />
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
  // Câu hỏi lại đứng yên tới khi chủ chọn: tự tắt sau vài giây thì trông như đã gỡ xong (all1, 14/12/2026).
  if (!hoi) {
    return (
      <div className="flex flex-1 flex-col gap-1 @4xl/main:flex-none @4xl/main:items-end">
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
    <div
      className="flex w-full flex-wrap items-center gap-1.5 @4xl/main:w-auto @4xl/main:shrink-0"
      data-testid={`lich-go-hoi-${bai.ma_bai}`}
    >
      <span role="status" className="text-sm font-medium text-destructive">
        Chưa gỡ. Bấm &quot;Gỡ bài này&quot; để bài không lên Facebook.
      </span>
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
        {dangGui ? 'Đang gửi…' : 'Gỡ bài này'}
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
    <div className="flex flex-1 flex-col gap-1 @4xl/main:flex-none @4xl/main:items-end">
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
  const giuGio = cauGiuGio(bai, now);
  return (
    <li
      className="flex flex-wrap items-center gap-x-3 gap-y-2.5 px-3.5 py-3 transition-colors hover:bg-muted/40 @4xl/main:flex-nowrap @4xl/main:gap-4 @4xl/main:px-4"
      data-testid={`lich-bai-${bai.ma_bai}`}
    >
      <span className="w-12 shrink-0 text-sm font-semibold tabular-nums">{gioPhut(bai.gio_dang)}</span>
      <AnhNho bai={bai} />
      <div className="min-w-0 flex-1">
        <p className="text-sm text-muted-foreground">{nhanLoaiBai(bai)}</p>
        <p className="line-clamp-2 text-sm leading-snug break-words" title={bai.chu_thich}>
          {dongDau || 'Bài chưa có chữ'}
        </p>
        {giuGio ? (
          <p className="mt-1 text-sm font-medium text-destructive" data-testid={`lich-giu-gio-${bai.ma_bai}`}>
            {giuGio}
          </p>
        ) : null}
      </div>
      <div className="flex w-full flex-wrap items-center gap-1.5 @4xl/main:w-auto @4xl/main:shrink-0 @4xl/main:justify-end">
        {bai.mau === 'do' && duyet ? <HuyHieu kieu="loi">Cần xem kỹ</HuyHieu> : null}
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
        className="flex-1 @4xl/main:w-28 @4xl/main:flex-none"
        onClick={() => onXemBai(bai.ma_bai)}
        aria-label={`${duyet ? 'Xem và duyệt' : 'Xem'} bài ${bai.gio_chu}`}
        data-testid={`lich-xem-${bai.ma_bai}`}
      >
        {duyet ? 'Xem & duyệt' : 'Xem'}
      </Button>
    </li>
  );
}

const THU_GON = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];

/** Bảy ngày của một tuần: chấm vàng là ngày còn bài chờ duyệt, chấm nhạt là ngày có bài. */
function ThanhChonNgay({
  ds,
  now,
  ngay,
  homNay,
  onChonNgay,
}: {
  ds: readonly BaiTuan[];
  now: number;
  ngay: string;
  homNay: string;
  onChonNgay: (ngay: string) => void;
}) {
  const thuHai = thuHaiCua(ngay);
  const cacTuan = cacTuanCoBai(ds, homNay);
  const truoc = cacTuan.filter((t) => t < thuHai).at(-1);
  const sau = cacTuan.find((t) => t > thuHai);
  const sangTuan = (t: string | undefined) => {
    if (t) onChonNgay(ngayMoTuan(ds, t, homNay));
  };
  return (
    <div className="space-y-2 rounded-lg border bg-card p-2.5" data-testid="lich-chon-ngay">
      <div className="flex items-center justify-between gap-2">
        <Button
          type="button"
          variant="ghost"
          size="icon"
          disabled={!truoc}
          aria-label="Tuần trước"
          onClick={() => sangTuan(truoc)}
        >
          <ChevronLeft />
        </Button>
        <div className="flex items-center gap-2">
          <p className="text-sm font-semibold tabular-nums">
            {`Tuần ${ngayThang(thuHai)} – ${ngayThang(congNgay(thuHai, 6))}`}
          </p>
          {ngay !== homNay ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              data-testid="lich-ve-hom-nay"
              onClick={() => onChonNgay(homNay)}
            >
              Hôm nay
            </Button>
          ) : null}
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          disabled={!sau}
          aria-label="Tuần sau"
          onClick={() => sangTuan(sau)}
        >
          <ChevronRight />
        </Button>
      </div>
      <div className="grid grid-cols-7 gap-1">
        {THU_GON.map((thu, i) => {
          const k = congNgay(thuHai, i);
          const bai = baiTrongNgay(ds, k);
          const soCho = bai.filter((b) => conDuyetDuoc(b, now)).length;
          const chon = k === ngay;
          return (
            <button
              key={k}
              type="button"
              aria-pressed={chon}
              aria-label={[
                thuNgay(k),
                k === homNay ? 'hôm nay' : '',
                `${bai.length} bài`,
                soCho > 0 ? `${soCho} chờ duyệt` : '',
              ]
                .filter(Boolean)
                .join(', ')}
              data-testid={`lich-ngay-${k}`}
              onClick={() => onChonNgay(k)}
              className={cn(
                'flex min-h-14 flex-col items-center justify-center gap-0.5 rounded-md border border-transparent text-sm transition-colors',
                chon ? 'bg-primary text-primary-foreground' : 'hover:bg-muted/60',
                k === homNay && !chon ? 'border-primary/50' : '',
              )}
            >
              <span className={cn('text-xs', chon ? '' : 'text-muted-foreground')}>{thu}</span>
              <span className="font-semibold tabular-nums">{Number(k.slice(8))}</span>
              <span
                aria-hidden
                className={cn(
                  'size-1.5 rounded-full',
                  soCho > 0 ? 'bg-amber-500' : bai.length > 0 ? 'bg-current opacity-40' : 'bg-transparent',
                )}
              />
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function LichTuanGon({ duLieu, now, ngay, onChonNgay, onXemBai, onGoKhoiLich }: LichTuanGonProps) {
  const homNay = khoaNgay(new Date(now).toISOString());
  const ds = baiConHien(duLieu.bai, now);
  const bai = baiTrongNgay(ds, ngay);
  const tiep = ds
    .filter((b) => khoaNgay(b.gio_dang) > ngay)
    .sort((a, b) => Date.parse(a.gio_dang) - Date.parse(b.gio_dang))[0];
  return (
    <div className="space-y-4" data-testid="lich-tuan-gon">
      <ThanhChonNgay ds={ds} now={now} ngay={ngay} homNay={homNay} onChonNgay={onChonNgay} />
      <section aria-label={thuNgay(ngay)} className="space-y-2">
        <h2 className="flex items-center gap-2 px-1 text-sm font-semibold" data-testid="lich-ngay-dang-xem">
          {`${ngay === homNay ? 'Hôm nay, ' : ''}${thuNgay(ngay)}`}
          <span className="font-normal text-muted-foreground">{`${bai.length} bài`}</span>
        </h2>
        {bai.length > 0 ? (
          <ul className="divide-y overflow-hidden rounded-lg border bg-card">
            {bai.map((b) => (
              <DongBai key={b.ma_bai} bai={b} now={now} onXemBai={onXemBai} onGoKhoiLich={onGoKhoiLich} />
            ))}
          </ul>
        ) : (
          <div
            className="flex flex-col items-center gap-3 rounded-lg border border-dashed bg-card px-6 py-10 text-center"
            data-testid="lich-ngay-rong"
          >
            <p className="text-sm text-muted-foreground">Ngày này không có bài đăng.</p>
            {tiep ? (
              <Button type="button" variant="outline" onClick={() => onChonNgay(khoaNgay(tiep.gio_dang))}>
                {`Bài tiếp theo: ${tiep.gio_chu}`}
              </Button>
            ) : null}
          </div>
        )}
      </section>
    </div>
  );
}
