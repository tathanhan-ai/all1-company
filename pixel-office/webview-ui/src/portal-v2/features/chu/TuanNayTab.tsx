// typescript ~5.9 / src/portal-v2/features/chu/TuanNayTab.tsx / Thẻ Tuần này: lô bài của tuần và nút tạm dừng
import { GHI_CHU_CHO_SUA } from '@v2/components/ceo-chat/tinChoChu.js';
import { useCallback, useEffect, useState } from 'react';

import { BaiFacebookCard } from './BaiFacebookCard.js';
import {
  buocTamDung,
  canRutDongY,
  ghiBanDaXem,
  HOAN_TAC_MS,
  loiGuiDuyet,
  suaPrefill,
  tuanGuiDuyet,
  vuaDoiBan,
} from './baiLogic.js';
import {
  type BaiTuan,
  datTamDung,
  duyetBai,
  fetchTuanNay,
  type LoiDuyet,
  type TuanNay,
} from './chuApi.js';

const TUAN_POLL_MS = 15_000;

export interface TuanNayTabProps {
  tenTrang: string;
  duLieuBanDau?: TuanNay;
  /** Mở thẻ Nhắn AI với ô nhập điền sẵn. */
  onSua: (prefill: string) => void;
  /** Có thay đổi: đèn và số bài chờ cần tải lại. */
  onThayDoi: () => void;
}

export function TuanNayTab({ tenTrang, duLieuBanDau, onSua, onThayDoi }: TuanNayTabProps) {
  const [duLieu, setDuLieu] = useState<TuanNay | null>(duLieuBanDau ?? null);
  const [loiTai, setLoiTai] = useState(false);
  const [dangGui, setDangGui] = useState('');
  const [loi, setLoi] = useState<Record<string, string>>({});
  const [hanHoanTac, setHanHoanTac] = useState<Record<string, number>>({});
  const [hoiTamDung, setHoiTamDung] = useState(false);
  const [loiTamDung, setLoiTamDung] = useState('');
  const [daXem, setDaXem] = useState(() => ghiBanDaXem({}, duLieuBanDau?.bai ?? []));

  const taiLai = useCallback(async () => {
    const moi = await fetchTuanNay();
    if (moi) {
      setDuLieu(moi);
      setDaXem((cu) => ghiBanDaXem(cu, moi.bai));
    }
    setLoiTai(!moi);
  }, []);

  useEffect(() => {
    void taiLai();
    const timer = setInterval(() => void taiLai(), TUAN_POLL_MS);
    return () => clearInterval(timer);
  }, [taiLai]);

  const gui = async (bai: BaiTuan, loiDuyet: Omit<LoiDuyet, 'ma_bam' | 'tuan'>) => {
    const khoa = `${bai.ma_bai}:${bai.ma_bam}`;
    // Máy chủ tính 10 giây từ lúc ghi, nên đếm từ trước khi gửi cho chắc.
    const truocKhiGui = Date.now();
    setDangGui(khoa);
    const res = await duyetBai(bai.ma_bai, {
      ...loiDuyet,
      ma_bam: bai.ma_bam,
      tuan: tuanGuiDuyet(bai, duLieu?.tuan),
    });
    setLoi((cu) => ({
      ...cu,
      [bai.ma_bai]: res.ok ? '' : loiGuiDuyet(res.status, res.data.detail),
    }));
    if (res.ok && loiDuyet.hanh_dong === 'dong_y') {
      setHanHoanTac((cu) => ({ ...cu, [khoa]: truocKhiGui + HOAN_TAC_MS }));
    }
    await taiLai();
    setDangGui('');
    onThayDoi();
    return res.ok;
  };

  const sua = async (bai: BaiTuan) => {
    // Bài đã đồng ý mà chưa hẹn giờ: rút lời đồng ý trước, để bản cũ không lên trong lúc sửa.
    if (canRutDongY(bai)) {
      const daRut = await gui(bai, { hanh_dong: 'sua', ghi_chu: GHI_CHU_CHO_SUA });
      if (!daRut) return;
    }
    onSua(suaPrefill(bai));
  };

  const bamTamDung = async (suKien: 'bam' | 'xac-nhan' | 'thoi') => {
    const buoc = buocTamDung(hoiTamDung, suKien);
    setHoiTamDung(buoc.dangHoi);
    if (!buoc.gui) return;
    const res = await datTamDung(true, 'anh/chị đã bấm tạm dừng');
    setLoiTamDung(res.ok ? '' : 'Chưa tạm dừng được, anh/chị bấm lại giúp em.');
    await taiLai();
    onThayDoi();
  };

  if (!duLieu) {
    return (
      <section className="rounded-xl border bg-card p-4" data-testid="chu-the-tuan-nay">
        {loiTai ? 'Em chưa tải được bài, em thử lại sau ít giây.' : 'Em đang tải bài tuần này…'}
      </section>
    );
  }

  return (
    <section className="space-y-3" data-testid="chu-the-tuan-nay">
      {duLieu.tieu_de ? <h2 className="text-xl font-bold">{duLieu.tieu_de}</h2> : null}
      {loiTai ? (
        <p role="alert">Em chưa tải được bản mới nhất, em thử lại sau ít giây.</p>
      ) : null}
      {duLieu.bai.length === 0 ? (
        <p className="rounded-xl border bg-card p-4">
          Tuần này chưa có bài nào. Khi em soạn xong, bài sẽ hiện ở đây.
        </p>
      ) : (
        duLieu.bai.map((bai) => {
          const khoa = `${bai.ma_bai}:${bai.ma_bam}`;
          return (
            <BaiFacebookCard
              key={khoa}
              bai={bai}
              tenTrang={tenTrang}
              hoanTacDen={hanHoanTac[khoa]}
              dangGui={dangGui === khoa}
              loi={loi[bai.ma_bai]}
              vuaDoi={vuaDoiBan(daXem, bai)}
              onDaXemBanMoi={() => setDaXem((cu) => ({ ...cu, [bai.ma_bai]: bai.ma_bam }))}
              onDongY={(b, kem) =>
                void gui(b, {
                  hanh_dong: 'dong_y',
                  giay_xem: kem.giayXem,
                  da_xac_nhan_gia: kem.daXacNhanGia,
                })
              }
              onSua={(b) => void sua(b)}
              onBo={(b) => void gui(b, { hanh_dong: 'bo' })}
              onHoanTac={(b) => void gui(b, { hanh_dong: 'hoan_tac' })}
            />
          );
        })
      )}

      {duLieu.tam_dung ? (
        <p className="rounded-xl border-2 border-red-500 p-4 font-semibold">
          Đang tạm dừng đăng bài. Muốn đăng lại, anh/chị bấm “Chạy lại đăng bài” ở đầu trang.
        </p>
      ) : hoiTamDung ? (
        <div className="space-y-2 rounded-xl border-2 border-red-500 p-4">
          <p className="font-semibold">Tạm dừng đăng tất cả bài?</p>
          <button
            type="button"
            onClick={() => void bamTamDung('xac-nhan')}
            className="min-h-12 w-full rounded-xl bg-red-600 px-4 font-bold text-white"
          >
            Đúng, tạm dừng
          </button>
          <button
            type="button"
            onClick={() => void bamTamDung('thoi')}
            className="min-h-12 w-full rounded-xl border px-4 font-semibold"
          >
            Không, cứ đăng
          </button>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => void bamTamDung('bam')}
          className="min-h-12 w-full rounded-xl border border-red-500 px-4 font-semibold"
        >
          Tạm dừng đăng bài
        </button>
      )}
      {loiTamDung ? (
        <p role="alert" className="font-semibold text-destructive">
          {loiTamDung}
        </p>
      ) : null}
    </section>
  );
}
