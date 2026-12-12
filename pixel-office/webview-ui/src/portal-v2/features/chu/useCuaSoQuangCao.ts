// typescript ~5.9 / src/portal-v2/features/chu/useCuaSoQuangCao.ts / Trạng thái cửa sổ bật lên của đề nghị quảng cáo: mở lúc nào, nhớ "Để sau"
import { docDeSau, ghiDeSau } from '@v2/lib/nhoDeSau.js';
import { useCallback, useState } from 'react';

import { fetchQcChoDuyet, KHOA_QC_DE_SAU, moCuaSoQuangCao } from './quangCaoLogic.js';
import { useHoiDinhKyCoTai } from './useMotChoDuyet.js';

const NHIP_MS = 15_000;

/** `biChan`: đang có cửa sổ gấp hơn (câu hỏi của AI, Làn Đỏ, bài chờ duyệt). */
export function useCuaSoQuangCao(biChan: boolean) {
  const { duLieu } = useHoiDinhKyCoTai(fetchQcChoDuyet, NHIP_MS);
  const [deSau, setDeSau] = useState<ReadonlySet<string>>(() => docDeSau(KHOA_QC_DE_SAU));
  const [conHoanTac, setConHoanTac] = useState(false);
  const ds = duLieu?.de_nghi ?? [];
  const dat = useCallback((doi: (cu: ReadonlySet<string>) => Set<string>) => {
    setDeSau((cu) => {
      const moi = doi(cu);
      ghiDeSau(KHOA_QC_DE_SAU, moi);
      return moi;
    });
  }, []);
  return {
    soCho: ds.length,
    mo: moCuaSoQuangCao(biChan, ds, deSau, conHoanTac),
    setConHoanTac,
    deSauHet: () => {
      setConHoanTac(false);
      dat((cu) => new Set([...cu, ...ds.map((d) => d.ma_bam)]));
    },
    moLai: () => dat(() => new Set()),
    xuLy: (maBam: string, xong: boolean) =>
      dat((cu) => {
        const moi = new Set(cu);
        if (xong) moi.add(maBam);
        else moi.delete(maBam);
        return moi;
      }),
  };
}
