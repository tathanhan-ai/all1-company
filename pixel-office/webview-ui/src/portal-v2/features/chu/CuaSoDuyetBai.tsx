// typescript ~5.9 / src/portal-v2/features/chu/CuaSoDuyetBai.tsx / Cửa sổ bật lên duyệt bài Fanpage (máy tính và khung quản trị), như cửa sổ Làn Đỏ
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';

import { BaiBatLen } from './BaiBatLen.js';
import { suaPrefill } from './baiLogic.js';
import type { CuaSoBai } from './useBaiBatLen.js';
import type { BoDuyetBai } from './useDuyetBai.js';

export interface CuaSoDuyetBaiProps {
  bo: BoDuyetBai;
  cuaSo: CuaSoBai;
  /** "Nhắn AI sửa": mở ô Nhắn AI điền sẵn lời sửa (trang Tuần này). */
  onNhanAiSua: (prefill: string) => void;
}

/** Mọi lời duyệt đi qua `bo` (useDuyetBai), cùng đường với thẻ Tuần này trên điện thoại. */
export function CuaSoDuyetBai({ bo, cuaSo, onNhanAiSua }: CuaSoDuyetBaiProps) {
  const { bai } = cuaSo;
  const truoc = cuaSo.vuaDongYTruoc;
  return (
    <Credenza
      open={Boolean(bai)}
      onOpenChange={(open) => {
        if (!open && bai) cuaSo.deSau(bai);
      }}
    >
      <CredenzaContent className="gap-0 overflow-hidden p-0 sm:max-w-2xl" showCloseButton={false}>
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Bài Fanpage chờ anh/chị duyệt</CredenzaTitle>
          <CredenzaDescription>
            Xem bài, đồng ý hoặc nhắn AI sửa; Để sau thì bài vẫn chờ ở trang Tuần này.
          </CredenzaDescription>
        </CredenzaHeader>
        {bai ? (
          <BaiBatLen
            key={`${bai.ma_bai}:${bai.ma_bam}`}
            className="rounded-none sm:rounded-xl"
            bai={bai}
            viTri={cuaSo.viTri}
            canh={bo.canh(bai)}
            vuaDongYTruoc={truoc ? { bai: truoc, dangGui: bo.canh(truoc).dangGui } : null}
            coBaiTiep={cuaSo.coBaiTiep}
            onDongY={(b, kem) =>
              void bo.dongY(b, kem).then((ok) => {
                if (ok) cuaSo.sauKhiQuyet();
              })
            }
            onBo={(b) =>
              void bo.bo(b).then((ok) => {
                if (ok) cuaSo.sauKhiQuyet();
              })
            }
            onHoanTac={(b) =>
              void bo.hoanTac(b).then((ok) => {
                if (ok) cuaSo.moBai(b.ma_bai);
              })
            }
            onSua={(b) =>
              void bo.sua(b).then((duoc) => {
                if (!duoc) return;
                cuaSo.sauKhiNhanSua(b);
                onNhanAiSua(suaPrefill(b));
              })
            }
            onDaXemBanMoi={() => bo.daXemBanMoi(bai)}
            onDeSau={() => cuaSo.deSau(bai)}
            onBaiTiep={() => cuaSo.baiTiep(bai)}
          />
        ) : null}
      </CredenzaContent>
    </Credenza>
  );
}
