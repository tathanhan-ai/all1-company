// typescript ~5.9 / src/portal-v2/features/canChu/useHanhDongCanChu.ts / Ba nút của thẻ "Cần anh/chị" (Cho chạy lại, Huỷ việc, Nhắn CEO), dùng chung cho Hộp thư và cửa sổ bật lên
import { useState } from 'react';

import { lamMoiV6 } from '../../api/useV6.js';
import { agentThreadKey } from '../chat/chatApi.js';
import { datDienSan, loiNhanCeoVePhieu } from '../chat/dienSanChat.js';
import { guiChoChayLai, guiHuyViec } from './canChuLogic.js';

export const VAI_CEO = 'ceo';

export interface HanhDongCanChu {
  /** Mã phiếu đang gửi (nút tạm khoá). */
  dangGui: string | null;
  thongBao: { ma: string; cau: string } | null;
  choChayLai: (ma: string) => Promise<void>;
  huy: (ma: string) => Promise<void>;
  nhanCeo: (ma: string) => void;
}

export function useHanhDongCanChu(opts: { onDaGhi?: () => void; onMoChatCeo?: (slug: string) => void }): HanhDongCanChu {
  const [dangGui, setDangGui] = useState<string | null>(null);
  const [thongBao, setThongBao] = useState<{ ma: string; cau: string } | null>(null);

  const chay = async (ma: string, gui: (m: string) => Promise<{ ok: boolean; cau: string }>) => {
    setDangGui(ma);
    try {
      const kq = await gui(ma);
      setThongBao({ ma, cau: kq.cau });
      if (kq.ok) {
        lamMoiV6();
        opts.onDaGhi?.();
      }
    } finally {
      setDangGui(null);
    }
  };

  return {
    dangGui,
    thongBao,
    choChayLai: (ma) => chay(ma, (m) => guiChoChayLai(m)),
    huy: (ma) => chay(ma, (m) => guiHuyViec(m)),
    nhanCeo: (ma) => {
      datDienSan(agentThreadKey(VAI_CEO), loiNhanCeoVePhieu(ma));
      opts.onMoChatCeo?.(VAI_CEO);
    },
  };
}
