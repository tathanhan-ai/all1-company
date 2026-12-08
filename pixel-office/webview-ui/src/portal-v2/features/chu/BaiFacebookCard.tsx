// typescript ~5.9 / src/portal-v2/features/chu/BaiFacebookCard.tsx / Một bài xem trước giống Facebook, kèm nút duyệt
import { cn } from '@v2/lib/utils.js';
import { Check } from 'lucide-react';
import { Fragment, useEffect, useRef, useState } from 'react';

import { writeClipboardText } from '../../../terminal/clipboard.js';
import {
  daVaoLich,
  DemGiayXem,
  duocDongY,
  gioPhut,
  laVideo,
  linkAnToan,
  quaGio,
  rutGon,
  toTuRuiRo,
} from './baiLogic.js';
import type { BaiTuan } from './chuApi.js';

const NHIP_XEM_GIO_MS = 30_000;
const NGUONG_NHIN = Array.from({ length: 11 }, (_, i) => i / 10);

export interface BaiFacebookCardProps {
  bai: BaiTuan;
  tenTrang: string;
  /** Mốc hết hạn nút "Hoàn tác" (mili giây). */
  hoanTacDen?: number;
  dangGui?: boolean;
  loi?: string;
  onDongY: (bai: BaiTuan, kem: { daXacNhanGia: boolean; giayXem: number }) => void;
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
  onDongY,
  onSua,
  onBo,
  onHoanTac,
}: BaiFacebookCardProps) {
  const [luc, setLuc] = useState(() => Date.now());
  const [dem] = useState(() => new DemGiayXem());
  const khung = useRef<HTMLElement>(null);
  const [giaDung, setGiaDung] = useState(false);
  const [ngayDung, setNgayDung] = useState(false);
  const [daChep, setDaChep] = useState<boolean | null>(null);

  const { hien, conNua } = rutGon(bai.chu_thich);
  const soTuRuiRo = (text: string) => toTuRuiRo(text, bai.tu_rui_ro).filter((d) => d.ruiRo).length;
  // Từ cần xem kỹ nằm sau "Xem thêm" thì mở sẵn cả bài.
  const [moHet, setMoHet] = useState(
    () => bai.mau === 'do' && conNua && soTuRuiRo(bai.chu_thich) > soTuRuiRo(hien),
  );

  useEffect(() => {
    const nhip = setInterval(() => setLuc(Date.now()), NHIP_XEM_GIO_MS);
    return () => clearInterval(nhip);
  }, []);

  useEffect(() => {
    if (!hoanTacDen) return;
    const hen = setTimeout(() => setLuc(Date.now()), Math.max(0, hoanTacDen - Date.now()));
    return () => clearTimeout(hen);
  }, [hoanTacDen]);

  // Đếm thời gian thẻ thật sự hiện trên màn hình.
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
  const conHoanTac = hoanTacDen !== undefined && luc < hoanTacDen;
  const moiDongY = !vaoLich && !treGio && bai.trang_thai !== 'dong_y';
  const moiBo = !vaoLich && !treGio && bai.trang_thai !== 'bo';
  const moiSua = dang !== 'da_len' && !treGio;
  const link = linkAnToan(bai.link_dang);
  const gio = gioPhut(bai.luc_dang ?? '');
  const coVideo = bai.tep.some(laVideo);

  const chepChu = async () => setDaChep(await writeClipboardText(bai.chu_thich));

  return (
    <article
      ref={khung}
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

      <div>
        <p className="break-words whitespace-pre-wrap">
          {toTuRuiRo(moHet || !conNua ? bai.chu_thich : hien, bai.tu_rui_ro).map((doan, i) =>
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
            onClick={() => setMoHet((mo) => !mo)}
            className="min-h-12 font-semibold text-muted-foreground"
          >
            {moHet ? 'Thu gọn' : 'Xem thêm'}
          </button>
        ) : null}
      </div>

      {bai.tep_url.map((url, i) =>
        laVideo(bai.tep[i] ?? '') ? (
          <video
            key={url}
            src={url}
            controls
            playsInline
            preload="metadata"
            className="max-h-[70dvh] w-full rounded-lg bg-black"
          />
        ) : (
          <img key={url} src={url} alt="Ảnh trong bài" className="w-full rounded-lg" />
        ),
      )}
      {bai.co_ai ? <p className="text-[16px] text-muted-foreground">Video có sử dụng AI</p> : null}
      <p className="text-[16px] text-muted-foreground">{`Vì sao có bài này: ${bai.vi_sao}`}</p>

      {dang === 'dang_hen' ? <p className="font-semibold">Đang hẹn giờ…</p> : null}
      {dang === 'da_hen' ? (
        <p className="flex items-center gap-1.5 font-semibold text-emerald-600">
          <span>Đã hẹn giờ trên Facebook</span>
          <Check className="size-5" data-testid="dau-da-hen" />
        </p>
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
                className="inline-flex min-h-12 items-center text-primary underline"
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
      {dang === 'gui_chu_tu_dang' ? (
        <div className="space-y-2 rounded-xl border-2 border-dashed p-3">
          <p className="font-semibold">Gửi bài để tôi tự đăng</p>
          <p>{`Anh/chị lưu ${coVideo ? 'video' : 'ảnh'}, chép chữ rồi đăng trên Facebook giúp em.`}</p>
          {bai.tep_url.map((url, i) => (
            <a
              key={url}
              href={url}
              download=""
              className="flex min-h-12 items-center justify-center rounded-xl border px-4 font-semibold"
            >
              {`${laVideo(bai.tep[i] ?? '') ? 'Lưu video' : 'Lưu ảnh'}${bai.tep_url.length > 1 ? ` ${i + 1}` : ''}`}
            </a>
          ))}
          <button
            type="button"
            onClick={() => void chepChu()}
            className="min-h-12 w-full rounded-xl border px-4 font-semibold"
          >
            Chép chữ
          </button>
          {daChep === true ? <p role="status">Đã chép chữ.</p> : null}
          {daChep === false ? (
            <p role="alert">Chưa chép được, anh/chị giữ tay lên chữ của bài để chép.</p>
          ) : null}
        </div>
      ) : null}

      {vaoLich ? null : bai.trang_thai === 'dong_y' ? (
        conHoanTac ? (
          <div className="flex flex-wrap items-center gap-x-2 font-semibold">
            <span>Đã đồng ý ·</span>
            <button
              type="button"
              disabled={dangGui}
              onClick={() => onHoanTac(bai)}
              className="min-h-12 px-2 font-semibold text-primary underline"
            >
              Hoàn tác
            </button>
          </div>
        ) : (
          <p className="font-semibold">
            {!dang || dang === 'go_khoi_lich' ? 'Đã đồng ý · Chờ hẹn giờ' : 'Đã đồng ý'}
          </p>
        )
      ) : bai.trang_thai === 'bo' ? (
        <p>Anh/chị đã bỏ bài này, bài sẽ không đăng.</p>
      ) : bai.trang_thai === 'sua' ? (
        <p>Em đang sửa theo lời anh/chị. Bài này chưa đăng.</p>
      ) : treGio ? null : (
        <p className="text-[16px]">Nếu anh/chị chưa bấm, bài này sẽ không đăng</p>
      )}
      {treGio ? <p className="font-semibold">Đã quá giờ đăng của bài này.</p> : null}

      {loi ? (
        <p role="alert" className="font-semibold text-destructive">
          {loi}
        </p>
      ) : null}

      {moiDongY && bai.can_xac_nhan_gia ? (
        <div className="flex flex-wrap gap-2">
          <label className="flex min-h-12 flex-1 items-center gap-2 rounded-xl border px-3">
            <input
              type="checkbox"
              className="size-6"
              checked={giaDung}
              onChange={(e) => setGiaDung(e.target.checked)}
            />
            Giá đúng
          </label>
          <label className="flex min-h-12 flex-1 items-center gap-2 rounded-xl border px-3">
            <input
              type="checkbox"
              className="size-6"
              checked={ngayDung}
              onChange={(e) => setNgayDung(e.target.checked)}
            />
            Ngày đúng
          </label>
        </div>
      ) : null}

      {moiDongY ? (
        <button
          type="button"
          disabled={dangGui || !duocDongY(bai, giaDung, ngayDung)}
          onClick={() =>
            onDongY(bai, {
              daXacNhanGia: bai.can_xac_nhan_gia && giaDung && ngayDung,
              giayXem: dem.giay(Date.now()),
            })
          }
          className="min-h-14 w-full rounded-xl bg-emerald-600 px-4 font-bold text-white disabled:opacity-50"
        >
          Đồng ý
        </button>
      ) : null}
      {moiSua || moiBo ? (
        <div className="flex gap-2">
          {moiSua ? (
            <button
              type="button"
              disabled={dangGui}
              onClick={() => onSua(bai)}
              className="min-h-12 flex-1 rounded-xl border px-4 font-semibold"
            >
              Sửa
            </button>
          ) : null}
          {moiBo ? (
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
