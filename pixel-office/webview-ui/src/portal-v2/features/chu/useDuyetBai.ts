// typescript ~5.9 / src/portal-v2/features/chu/useDuyetBai.ts / Một chỗ gửi lời duyệt bài: thẻ Tuần này (điện thoại), cửa sổ duyệt bài và lịch tuần (máy tính)
import { GHI_CHU_CHO_SUA } from '@v2/components/ceo-chat/tinChoChu.js';
import { useCallback, useEffect, useRef, useState } from 'react';

import type { VuaDongY } from './baiBatLenLogic.js';
import {
  canRutDongY,
  ghiBanDaXem,
  HOAN_TAC_MS,
  loiGuiDuyet,
  tuanGuiDuyet,
  vuaDoiBan,
} from './baiLogic.js';
import { type BaiTuan, duyetBai, fetchTuanNay, type LoiDuyet, type TuanNay } from './chuApi.js';

export const NHIP_TUAN_MS = 15_000;

export type LoiDuyetGon = Omit<LoiDuyet, 'ma_bam' | 'tuan'>;

/** Gửi lời duyệt cho đúng bản chủ đang xem (`ma_bam`) và đúng lô của bài; trả câu lỗi dễ hiểu khi không ghi được. */
export async function guiDuyet(
  bai: BaiTuan,
  loi: LoiDuyetGon,
  tuanTrang: string | undefined,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; loi: string }> {
  const res = await duyetBai(
    bai.ma_bai,
    { ...loi, ma_bam: bai.ma_bam, tuan: tuanGuiDuyet(bai, tuanTrang) },
    fetchImpl,
  );
  return { ok: res.ok, loi: res.ok ? '' : loiGuiDuyet(res.status, res.data.detail) };
}

/** Những gì một thẻ bài cần biết từ chỗ gửi chung. */
export interface CanhBai {
  hoanTacDen?: number;
  dangGui: boolean;
  loi?: string;
  vuaDoi: boolean;
}

export interface BoDuyetBai {
  duLieu: TuanNay | null;
  loiTai: boolean;
  /** Bài vừa đồng ý gần nhất (còn Hoàn tác được tới `den`). */
  vuaDongY: VuaDongY | null;
  taiLai: () => Promise<void>;
  canh: (bai: BaiTuan) => CanhBai;
  daXemBanMoi: (bai: BaiTuan) => void;
  dongY: (bai: BaiTuan, kem: { daXacNhanGia: boolean; giayXem: number }) => Promise<boolean>;
  /** Bài đã đồng ý mà chưa hẹn giờ thì rút lời đồng ý trước; trả true khi mở ô Nhắn AI sửa được. */
  sua: (bai: BaiTuan) => Promise<boolean>;
  bo: (bai: BaiTuan) => Promise<boolean>;
  hoanTac: (bai: BaiTuan) => Promise<boolean>;
}

export interface UseDuyetBaiOpts {
  duLieuBanDau?: TuanNay;
  /** Có thay đổi: đèn và số bài chờ cần tải lại. */
  onThayDoi: () => void;
  nhip?: number;
  /** false: không hỏi máy chủ (ví dụ đang ở trang chủ shop, trang đó có thẻ riêng). */
  bat?: boolean;
}

export function useDuyetBai({
  duLieuBanDau,
  onThayDoi,
  nhip = NHIP_TUAN_MS,
  bat = true,
}: UseDuyetBaiOpts): BoDuyetBai {
  const [duLieu, setDuLieu] = useState<TuanNay | null>(duLieuBanDau ?? null);
  const [loiTai, setLoiTai] = useState(false);
  const [dangGui, setDangGui] = useState('');
  const [loi, setLoi] = useState<Record<string, string>>({});
  const [hanHoanTac, setHanHoanTac] = useState<Record<string, number>>({});
  const [vuaDongY, setVuaDongY] = useState<VuaDongY | null>(null);
  const [daXem, setDaXem] = useState(() => ghiBanDaXem({}, duLieuBanDau?.bai ?? []));
  const thayDoi = useRef(onThayDoi);
  useEffect(() => {
    thayDoi.current = onThayDoi;
  }, [onThayDoi]);

  const taiLai = useCallback(async () => {
    const moi = await fetchTuanNay();
    if (moi) {
      setDuLieu(moi);
      setDaXem((cu) => ghiBanDaXem(cu, moi.bai));
    }
    setLoiTai(!moi);
  }, []);

  useEffect(() => {
    if (!bat) return;
    void taiLai();
    const timer = setInterval(() => void taiLai(), nhip);
    return () => clearInterval(timer);
  }, [taiLai, nhip, bat]);

  const gui = async (bai: BaiTuan, loiDuyet: LoiDuyetGon): Promise<boolean> => {
    const khoa = `${bai.ma_bai}:${bai.ma_bam}`;
    // Máy chủ tính 10 giây từ lúc ghi, nên đếm từ trước khi gửi cho chắc.
    const truocKhiGui = Date.now();
    setDangGui(khoa);
    const kq = await guiDuyet(bai, loiDuyet, duLieu?.tuan);
    setLoi((cu) => ({ ...cu, [bai.ma_bai]: kq.loi }));
    if (kq.ok && loiDuyet.hanh_dong === 'dong_y') {
      const den = truocKhiGui + HOAN_TAC_MS;
      setHanHoanTac((cu) => ({ ...cu, [khoa]: den }));
      setVuaDongY({ maBai: bai.ma_bai, maBam: bai.ma_bam, den });
    }
    if (kq.ok && loiDuyet.hanh_dong === 'hoan_tac') {
      setVuaDongY((cu) => (cu?.maBai === bai.ma_bai ? null : cu));
    }
    await taiLai();
    setDangGui('');
    thayDoi.current();
    return kq.ok;
  };

  return {
    duLieu,
    loiTai,
    vuaDongY,
    taiLai,
    canh: (bai) => {
      const khoa = `${bai.ma_bai}:${bai.ma_bam}`;
      return {
        hoanTacDen: hanHoanTac[khoa],
        dangGui: dangGui === khoa,
        loi: loi[bai.ma_bai],
        vuaDoi: vuaDoiBan(daXem, bai),
      };
    },
    daXemBanMoi: (bai) => setDaXem((cu) => ({ ...cu, [bai.ma_bai]: bai.ma_bam })),
    dongY: (bai, kem) =>
      gui(bai, { hanh_dong: 'dong_y', giay_xem: kem.giayXem, da_xac_nhan_gia: kem.daXacNhanGia }),
    sua: async (bai) => {
      // Bài đã đồng ý mà chưa hẹn giờ: rút lời đồng ý trước, để bản cũ không lên trong lúc sửa.
      if (canRutDongY(bai)) return gui(bai, { hanh_dong: 'sua', ghi_chu: GHI_CHU_CHO_SUA });
      return true;
    },
    bo: (bai) => gui(bai, { hanh_dong: 'bo' }),
    hoanTac: (bai) => gui(bai, { hanh_dong: 'hoan_tac' }),
  };
}
