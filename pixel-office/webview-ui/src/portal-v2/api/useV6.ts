// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/api/useV6.ts / Hook hỏi lại /api/v6 mỗi 8 giây
import { useEffect, useRef, useState } from 'react';

import type { KetQuaDoc } from './phieuApi.js';

const nguoiDangKy = new Set<() => void>();

export function dangKyLamMoi(cb: () => void): () => void {
  nguoiDangKy.add(cb);
  return () => {
    nguoiDangKy.delete(cb);
  };
}

/** Gọi sau mỗi lần ghi để mọi màn đang mở tải lại ngay. */
export function lamMoiV6(): void {
  for (const cb of [...nguoiDangKy]) cb();
}

/** Lỗi thoáng qua không xoá dữ liệu đang hiện. */
export function gopKetQua<T>(cu: KetQuaDoc<T> | null, moi: KetQuaDoc<T>): KetQuaDoc<T> {
  if (moi.trang === 'loi' && cu?.trang === 'co') return cu;
  return moi;
}

export function useV6<T>(
  khoa: string | null,
  nap: (f: typeof fetch) => Promise<KetQuaDoc<T>>,
  chuKyMs = 8000,
): KetQuaDoc<T> | null {
  const [ketQua, datKetQua] = useState<{ khoa: string | null; kq: KetQuaDoc<T> | null }>({
    khoa,
    kq: null,
  });
  const napRef = useRef(nap);
  napRef.current = nap;

  useEffect(() => {
    if (khoa === null) return undefined;
    let huy = false;
    let gui = 0;
    let apDung = 0;
    const tai = (): void => {
      const so = ++gui;
      void napRef.current(fetch).then((moi) => {
        if (huy || so < apDung) return;
        apDung = so;
        datKetQua((truoc) => ({
          khoa,
          kq: gopKetQua(truoc.khoa === khoa ? truoc.kq : null, moi),
        }));
      });
    };
    tai();
    const timer = setInterval(tai, chuKyMs);
    const huyDangKy = dangKyLamMoi(tai);
    return () => {
      huy = true;
      clearInterval(timer);
      huyDangKy();
    };
  }, [khoa, chuKyMs]);

  return khoa !== null && ketQua.khoa === khoa ? ketQua.kq : null;
}
