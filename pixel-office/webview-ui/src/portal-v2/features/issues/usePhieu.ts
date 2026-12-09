// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/usePhieu.ts / Phiếu và việc con, tải một lần ở vỏ, dùng chung cho cột giữa và cột Thuộc tính
import { layPhieu, type PhieuDto } from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';

export interface KetQuaPhieu {
  phieu: PhieuDto | null;
  viecCon: PhieuDto[];
  trang: 'dang_tai' | 'co' | 'chua_co' | 'loi';
}

export function usePhieu(ma: string | null): KetQuaPhieu {
  const kq = useV6(ma === null ? null : `phieu:${ma}`, (f) => layPhieu(ma ?? '', f));
  if (ma === null) return { phieu: null, viecCon: [], trang: 'chua_co' };
  if (kq === null) return { phieu: null, viecCon: [], trang: 'dang_tai' };
  if (kq.trang === 'co') {
    return { phieu: kq.data.phieu ?? null, viecCon: kq.data.viec_con ?? [], trang: 'co' };
  }
  return { phieu: null, viecCon: [], trang: kq.trang };
}
