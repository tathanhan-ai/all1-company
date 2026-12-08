// typescript ~5.9 / src/portal-v2/features/chu/useMotChoDuyet.ts / Một chỗ duyệt: các trang cũ đọc cùng số bài chờ và cùng lô tuần với trang chủ shop
import { useEffect, useMemo, useState } from 'react';

import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { type ChoDuyet, fetchChoDuyet, fetchTuanNay, type TuanNay } from './chuApi.js';
import { datTheTrenDiaChi } from './useTheParam.js';

const NHIP_CHO_DUYET_MS = 15_000;
/** Mã phiếu trong lô ít đổi, mà máy chủ phải đọc cả video để tính mã bản: hỏi thưa hơn. */
const NHIP_LO_TUAN_MS = 60_000;

function useHoiDinhKy<T>(hoi: () => Promise<T | null>, nhip: number): T | null {
  const [duLieu, setDuLieu] = useState<T | null>(null);
  useEffect(() => {
    let conDung = true;
    const tai = async () => {
      const moi = await hoi();
      if (conDung && moi) setDuLieu(moi);
    };
    void tai();
    const timer = setInterval(() => void tai(), nhip);
    return () => {
      conDung = false;
      clearInterval(timer);
    };
  }, [hoi, nhip]);
  return duLieu;
}

export function useChoDuyet(): ChoDuyet | null {
  return useHoiDinhKy<ChoDuyet>(fetchChoDuyet, NHIP_CHO_DUYET_MS);
}

/** Mã phiếu → mã bài, theo lô tuần đang hiện ở trang Tuần này. */
export function phieuCoBai(lo: TuanNay | null): ReadonlyMap<string, string> {
  return new Map(
    (lo?.bai ?? []).flatMap((b) => (b.ma_phieu ? [[b.ma_phieu, b.ma_bai] as const] : [])),
  );
}

export function usePhieuCoBai(): ReadonlyMap<string, string> {
  const lo = useHoiDinhKy<TuanNay>(fetchTuanNay, NHIP_LO_TUAN_MS);
  return useMemo(() => phieuCoBai(lo), [lo]);
}

/** Phiếu của một bài đăng còn phải duyệt: duyệt ở Tuần này. Đã duyệt, chỉ chờ dán link thì ở lại bảng việc. */
export function duyetOTuanNay(task: OfficeTaskItem, phieu: ReadonlyMap<string, string>): boolean {
  return phieu.has(task.task_code) && task.status !== 'done' && task.status !== 'awaiting_ops';
}

export function moTuanNay(chuyenTrang: (muc: 'chu') => void): void {
  datTheTrenDiaChi('tuan-nay');
  chuyenTrang('chu');
}
