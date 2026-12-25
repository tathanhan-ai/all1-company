// typescript ~5.9 / src/portal-v2/features/chu/theBai.tsx / Phần dùng chung của một bài chờ duyệt: đếm giây xem, đánh dấu giá/ngày, tô từ rủi ro, tình trạng đăng, nút Đồng ý
// Các phần của cửa sổ duyệt bài (BaiBatLen); mọi chốt duyệt nằm ở đây.
/* eslint-disable react-refresh/only-export-components */
import { AnhBia } from '@v2/components/files/AnhBia.js';
import { cn } from '@v2/lib/utils.js';
import { Check } from 'lucide-react';
import { Fragment, useEffect, useRef, useState } from 'react';

import { writeClipboardText } from '../../../terminal/clipboard.js';
import {
  CAU_GO_BAI_DANG_HEN,
  cauGiuGio,
  conDuyetDuoc,
  daVaoLich,
  DemGiayXem,
  duocDongY,
  gioPhut,
  laVideo,
  linkAnToan,
  quaGio,
  rutGon,
  toTuRuiRo,
  urlBan,
  xemDuocTep,
} from './baiLogic.js';
import type { BaiTuan } from './chuApi.js';

const NHIP_XEM_GIO_MS = 30_000;
const NGUONG_NHIN = Array.from({ length: 11 }, (_, i) => i / 10);

export interface KemDongY {
  daXacNhanGia: boolean;
  giayXem: number;
}

/** Trạng thái của một bài đang mở (thẻ hay cửa sổ). Gắn `khung` vào phần tử bao cả bài để đếm giây bài hiện trên màn hình. */
export function useTheBai(bai: BaiTuan, hoanTacDen?: number) {
  const [luc, setLuc] = useState(() => Date.now());
  const [dem] = useState(() => new DemGiayXem());
  const khung = useRef<HTMLElement>(null);
  const [giaDung, setGiaDung] = useState(false);
  const [ngayDung, setNgayDung] = useState(false);
  const [daChep, setDaChep] = useState<boolean | null>(null);
  const [hongTep, setHongTep] = useState(false);
  // Bài cần xem kỹ (hoặc có giá, ngày) mở sẵn cả bài, để không đánh dấu đúng khi chưa thấy.
  const [moHet, setMoHet] = useState(() => bai.mau === 'do' || bai.can_xac_nhan_gia);

  useEffect(() => {
    const nhip = setInterval(() => setLuc(Date.now()), NHIP_XEM_GIO_MS);
    return () => clearInterval(nhip);
  }, []);

  useEffect(() => {
    if (!hoanTacDen) return;
    const hen = setTimeout(() => setLuc(Date.now()), Math.max(0, hoanTacDen - Date.now()));
    return () => clearTimeout(hen);
  }, [hoanTacDen]);

  // Đếm thời gian bài thật sự hiện trên màn hình.
  useEffect(() => {
    const coTheoDoi = typeof IntersectionObserver !== 'undefined';
    let trongKhung = !coTheoDoi;
    const capNhat = () => {
      if (trongKhung && document.visibilityState !== 'hidden') dem.batDau(Date.now());
      else dem.dung(Date.now());
    };
    let theoDoi: IntersectionObserver | undefined;
    if (coTheoDoi && khung.current) {
      theoDoi = new IntersectionObserver(
        (muc) => {
          const m = muc[muc.length - 1];
          const manHinh = m.rootBounds?.height ?? window.innerHeight;
          trongKhung =
            m.isIntersecting &&
            (m.intersectionRatio >= 0.5 || m.intersectionRect.height >= manHinh * 0.4);
          capNhat();
        },
        { threshold: NGUONG_NHIN },
      );
      theoDoi.observe(khung.current);
    }
    document.addEventListener('visibilitychange', capNhat);
    capNhat();
    return () => {
      theoDoi?.disconnect();
      document.removeEventListener('visibilitychange', capNhat);
      dem.dung(Date.now());
    };
  }, [dem]);

  const dang = bai.trang_thai_dang;
  const vaoLich = daVaoLich(bai);
  const treGio = quaGio(bai, luc);
  // Bước đăng đang giữ bản trước, không phải bản đang hiện (bài đã bị sửa sau khi đồng ý).
  const banCu = vaoLich && bai.trang_thai !== 'dong_y';
  const tepUrl = bai.tep_url.map((url) => urlBan(url, bai.ma_bam));

  return {
    khung,
    giaDung,
    setGiaDung,
    ngayDung,
    setNgayDung,
    moHet,
    setMoHet,
    daChep,
    chepChu: async () => setDaChep(await writeClipboardText(bai.chu_thich)),
    setHongTep,
    rutGon: rutGon(bai.chu_thich),
    dang,
    vaoLich,
    treGio,
    giuGio: cauGiuGio(bai, luc),
    banCu,
    conHoanTac: hoanTacDen !== undefined && luc < hoanTacDen,
    moiDongY: conDuyetDuoc(bai, luc),
    moiBo: !vaoLich && !treGio && bai.trang_thai !== 'bo',
    moiSua: dang !== 'da_len' && !treGio,
    dangHenGio: dang === 'dang_hen' || dang === 'da_hen',
    khongXemDuoc: hongTep || bai.tep.some((t) => !xemDuocTep(t)),
    tepUrl,
    link: linkAnToan(bai.link_dang),
    gio: gioPhut(bai.luc_dang ?? ''),
    coVideo: bai.tep.some(laVideo),
    /** Số giây đã xem tới lúc bấm (gửi kèm lời đồng ý). */
    giayXem: () => dem.giay(Date.now()),
  };
}

export type TheBai = ReturnType<typeof useTheBai>;

export function ChuThichBai({ t, bai, gon = false }: { t: TheBai; bai: BaiTuan; gon?: boolean }) {
  const { hien, conNua } = t.rutGon;
  return (
    <div>
      <p className="break-words whitespace-pre-wrap">
        {toTuRuiRo(t.moHet || !conNua ? bai.chu_thich : hien, bai.tu_rui_ro).map((doan, i) =>
          doan.ruiRo ? (
            <mark key={i} className="rounded bg-amber-300 px-0.5 text-amber-950">
              {doan.chu}
            </mark>
          ) : (
            <Fragment key={i}>{doan.chu}</Fragment>
          ),
        )}
      </p>
      {conNua ? (
        <button
          type="button"
          onClick={() => t.setMoHet((mo) => !mo)}
          className={
            gon
              ? 'mt-1 text-sm font-medium text-muted-foreground underline-offset-4 hover:underline'
              : 'min-h-12 font-semibold text-muted-foreground'
          }
        >
          {t.moHet ? 'Thu gọn' : 'Xem thêm'}
        </button>
      ) : null}
    </div>
  );
}

/** Ảnh, video của bài. `gon`: khung 9:16 hẹp cho cửa sổ máy tính. */
export function TepBai({ t, bai, gon = false }: { t: TheBai; bai: BaiTuan; gon?: boolean }) {
  return (
    <>
      {t.tepUrl.map((url, i) =>
        !xemDuocTep(bai.tep[i] ?? '') ? null : laVideo(bai.tep[i] ?? '') && bai.tep_con?.[i] === false ? (
          <figure key={url} className="space-y-1.5">
            <AnhBia src={bai.bia_url?.[i]} className="aspect-[9/16] w-full rounded-lg" />
            <figcaption className="text-sm text-muted-foreground">
              Video đã dọn khỏi máy chủ{bai.link_dang ? ', mở link bài để xem' : ''}.
            </figcaption>
          </figure>
        ) : laVideo(bai.tep[i] ?? '') ? (
          <video
            key={url}
            src={url}
            poster={bai.bia_url?.[i] ?? undefined}
            controls
            playsInline
            preload="metadata"
            onError={() => t.setHongTep(true)}
            className={
              gon
                ? 'aspect-[9/16] w-full rounded-lg bg-black object-contain'
                : 'max-h-[70dvh] w-full rounded-lg bg-black'
            }
          />
        ) : (
          <img
            key={url}
            src={url}
            alt="Ảnh trong bài"
            onError={() => t.setHongTep(true)}
            className={gon ? 'w-full rounded-lg border object-contain' : 'w-full rounded-lg'}
          />
        ),
      )}
    </>
  );
}

export function LoiTep({ t }: { t: TheBai }) {
  return t.khongXemDuoc ? (
    <p role="alert" className="font-semibold text-destructive">
      Em chưa mở được ảnh hoặc video của bài này nên chưa đồng ý được. Anh/chị tải lại trang,
      hoặc nhắn em ở thẻ Nhắn AI.
    </p>
  ) : null;
}

/** Tình trạng đăng và lời đã duyệt (kể cả nút Hoàn tác 10 giây). */
export function TinhTrangBai({
  t,
  bai,
  dangGui,
  onHoanTac,
  gon = false,
}: {
  t: TheBai;
  bai: BaiTuan;
  dangGui: boolean;
  onHoanTac: (bai: BaiTuan) => void;
  gon?: boolean;
}) {
  const { dang, banCu, dangHenGio, moiSua, treGio, link, gio, tepUrl, coVideo, daChep } = t;
  const nutCao = gon ? 'min-h-10' : 'min-h-12';
  const chuPhu = gon ? 'text-sm text-muted-foreground' : 'text-[16px] text-muted-foreground';
  return (
    <>
      {banCu && dangHenGio ? (
        <p className="font-semibold text-destructive">
          {`Facebook đang giữ bản cũ, khác với bài đang hiện ở đây. ${CAU_GO_BAI_DANG_HEN}`}
        </p>
      ) : null}
      {dang === 'dang_hen' && !banCu ? <p className="font-semibold">Đang hẹn giờ…</p> : null}
      {dang === 'da_hen' && !banCu ? (
        <p className="flex items-center gap-1.5 font-semibold text-emerald-600">
          <span>Đã hẹn giờ trên Facebook</span>
          <Check className="size-5" data-testid="dau-da-hen" />
        </p>
      ) : null}
      {dangHenGio && !banCu && moiSua ? (
        <p className={chuPhu}>
          {`Bấm Sửa hay Bỏ không gỡ bài khỏi lịch Facebook. ${CAU_GO_BAI_DANG_HEN}`}
        </p>
      ) : null}
      {dang === 'da_len' && banCu ? (
        <p className="font-semibold">Bản đã lên Facebook là bản cũ, khác với bài đang hiện ở đây.</p>
      ) : null}
      {dang === 'da_len' ? (
        <div className="flex flex-wrap items-center gap-x-2 font-semibold">
          <span>{gio ? `Đã lên lúc ${gio}` : 'Đã lên'}</span>
          {link ? (
            <>
              <span aria-hidden>·</span>
              <a
                href={link}
                target="_blank"
                rel="noreferrer"
                className={cn('inline-flex items-center text-primary underline', nutCao)}
              >
                Xem trên Facebook
              </a>
            </>
          ) : null}
        </div>
      ) : null}
      {dang === 'loi' ? (
        <p className="font-semibold text-destructive">Chưa lên được, em đã báo người cài đặt</p>
      ) : null}
      {dang === 'gui_chu_tu_dang' && banCu ? (
        <p className="font-semibold text-destructive">
          Bài đã đổi sau khi anh/chị đồng ý, anh/chị đừng đăng bản này. Anh/chị nhắn cho em ở thẻ
          Nhắn AI nhé.
        </p>
      ) : null}
      {dang === 'gui_chu_tu_dang' && !banCu ? (
        <div className="space-y-2 rounded-xl border-2 border-dashed p-3">
          <p className="font-semibold">Gửi bài để tôi tự đăng</p>
          <p>{`Anh/chị lưu ${coVideo ? 'video' : 'ảnh'}, chép chữ rồi đăng trên Facebook giúp em.`}</p>
          {tepUrl.map((url, i) => (
            <a
              key={url}
              href={url}
              download=""
              className={cn('flex items-center justify-center rounded-xl border px-4 font-semibold', nutCao)}
            >
              {`${laVideo(bai.tep[i] ?? '') ? 'Lưu video' : 'Lưu ảnh'}${tepUrl.length > 1 ? ` ${i + 1}` : ''}`}
            </a>
          ))}
          <button
            type="button"
            onClick={() => void t.chepChu()}
            className={cn('w-full rounded-xl border px-4 font-semibold', nutCao)}
          >
            Chép chữ
          </button>
          {daChep === true ? <p role="status">Đã chép chữ.</p> : null}
          {daChep === false ? (
            <p role="alert">Chưa chép được, anh/chị giữ tay lên chữ của bài để chép.</p>
          ) : null}
        </div>
      ) : null}

      {t.vaoLich ? null : bai.trang_thai === 'dong_y' ? (
        t.conHoanTac ? (
          <div className="flex flex-wrap items-center gap-x-2 font-semibold">
            <span>Đã đồng ý ·</span>
            <button
              type="button"
              disabled={dangGui}
              onClick={() => onHoanTac(bai)}
              className={cn('px-2 font-semibold text-primary underline', nutCao)}
            >
              Hoàn tác
            </button>
          </div>
        ) : (
          <p className="font-semibold">
            {t.giuGio
              ? `Đã đồng ý · Chưa vào lịch. ${t.giuGio}`
              : !dang || dang === 'go_khoi_lich'
                ? 'Đã đồng ý · Chờ hẹn giờ'
                : 'Đã đồng ý'}
          </p>
        )
      ) : bai.trang_thai === 'bo' ? (
        <p>Anh/chị đã bỏ bài này, bài sẽ không đăng.</p>
      ) : bai.trang_thai === 'sua' ? (
        <p>Em đang sửa theo lời anh/chị. Bài này chưa đăng.</p>
      ) : treGio ? null : (
        <p className={gon ? 'text-sm text-muted-foreground' : 'text-[16px]'}>
          Nếu anh/chị chưa bấm, bài này sẽ không đăng
        </p>
      )}
      {treGio ? <p className="font-semibold">Đã quá giờ đăng của bài này.</p> : null}
    </>
  );
}

export function LoiGui({ loi }: { loi?: string }) {
  return loi ? (
    <p role="alert" className="font-semibold text-destructive">
      {loi}
    </p>
  ) : null;
}

/** Bài đổi bản trong lúc đang xem: phải bấm "Tôi đã xem bản mới" rồi mới đồng ý được. */
export function XacNhanBanMoi({
  t,
  vuaDoi,
  onDaXemBanMoi,
  gon = false,
}: {
  t: TheBai;
  vuaDoi: boolean;
  onDaXemBanMoi?: () => void;
  gon?: boolean;
}) {
  return t.moiDongY && vuaDoi ? (
    <div className="space-y-2 rounded-xl border-2 border-amber-500 p-3">
      <p className="font-semibold">Bài vừa được sửa, anh/chị xem lại bản mới giúp em.</p>
      <button
        type="button"
        onClick={() => onDaXemBanMoi?.()}
        className={cn('w-full rounded-xl border px-4 font-semibold', gon ? 'min-h-10' : 'min-h-12')}
      >
        Tôi đã xem bản mới
      </button>
    </div>
  ) : null;
}

/** Bài đỏ có giá hoặc ngày: phải đánh dấu "Giá đúng" và "Ngày đúng". */
export function XacNhanGiaNgay({ t, bai, gon = false }: { t: TheBai; bai: BaiTuan; gon?: boolean }) {
  if (!t.moiDongY || !bai.can_xac_nhan_gia) return null;
  const o = cn('flex flex-1 items-center gap-2 rounded-xl border px-3', gon ? 'min-h-10' : 'min-h-12');
  const hop = gon ? 'size-5' : 'size-6';
  return (
    <div className="flex flex-wrap gap-2">
      <label className={o}>
        <input
          type="checkbox"
          className={hop}
          checked={t.giaDung}
          onChange={(e) => t.setGiaDung(e.target.checked)}
        />
        Giá đúng
      </label>
      <label className={o}>
        <input
          type="checkbox"
          className={hop}
          checked={t.ngayDung}
          onChange={(e) => t.setNgayDung(e.target.checked)}
        />
        Ngày đúng
      </label>
    </div>
  );
}

/** Có hiện được nút Đồng ý mà bấm được không: mọi chốt duyệt gom một chỗ. */
export function duocBamDongY(t: TheBai, bai: BaiTuan, dangGui: boolean, vuaDoi: boolean): boolean {
  return !dangGui && !vuaDoi && !t.khongXemDuoc && duocDongY(bai, t.giaDung, t.ngayDung);
}

export function NutDongY({
  t,
  bai,
  dangGui,
  vuaDoi,
  onDongY,
  className,
}: {
  t: TheBai;
  bai: BaiTuan;
  dangGui: boolean;
  vuaDoi: boolean;
  onDongY: (bai: BaiTuan, kem: KemDongY) => void;
  className: string;
}) {
  return (
    <button
      type="button"
      disabled={!duocBamDongY(t, bai, dangGui, vuaDoi)}
      onClick={() =>
        onDongY(bai, {
          daXacNhanGia: bai.can_xac_nhan_gia && t.giaDung && t.ngayDung,
          giayXem: t.giayXem(),
        })
      }
      className={className}
    >
      Đồng ý
    </button>
  );
}
