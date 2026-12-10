// typescript ~5.9 / src/portal-v2/features/chu/TuanNayTab.tsx / Thẻ Tuần này: lô bài của tuần và nút tạm dừng
import { BaiFacebookCard } from './BaiFacebookCard.js';
import { suaPrefill } from './baiLogic.js';
import type { TuanNay } from './chuApi.js';
import { TamDungDangBai } from './TamDungDangBai.js';
import { useDuyetBai } from './useDuyetBai.js';

export interface TuanNayTabProps {
  tenTrang: string;
  duLieuBanDau?: TuanNay;
  /** Mở thẻ Nhắn AI với ô nhập điền sẵn. */
  onSua: (prefill: string) => void;
  /** Có thay đổi: đèn và số bài chờ cần tải lại. */
  onThayDoi: () => void;
}

export function TuanNayTab({ tenTrang, duLieuBanDau, onSua, onThayDoi }: TuanNayTabProps) {
  const bo = useDuyetBai({ duLieuBanDau, onThayDoi });
  const { duLieu, loiTai } = bo;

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
          const canh = bo.canh(bai);
          return (
            <BaiFacebookCard
              key={`${bai.ma_bai}:${bai.ma_bam}`}
              bai={bai}
              tenTrang={tenTrang}
              hoanTacDen={canh.hoanTacDen}
              dangGui={canh.dangGui}
              loi={canh.loi}
              vuaDoi={canh.vuaDoi}
              onDaXemBanMoi={() => bo.daXemBanMoi(bai)}
              onDongY={(b, kem) => void bo.dongY(b, kem)}
              onSua={(b) =>
                void bo.sua(b).then((duoc) => {
                  if (duoc) onSua(suaPrefill(b));
                })
              }
              onBo={(b) => void bo.bo(b)}
              onHoanTac={(b) => void bo.hoanTac(b)}
            />
          );
        })
      )}

      <TamDungDangBai
        tamDung={duLieu.tam_dung}
        onDaGui={async () => {
          await bo.taiLai();
          onThayDoi();
        }}
      />
    </section>
  );
}
