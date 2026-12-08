// typescript ~5.9 / src/portal-v2/features/chu/useMotChoDuyet.ts / Một chỗ duyệt: các trang cũ đọc cùng số bài chờ và cùng lô tuần với trang chủ shop
import { useEffect, useState } from 'react';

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

/** Mã phiếu → mã bài, gộp các lô tuần đưa vào. */
export function phieuCoBai(...cacLo: (TuanNay | null)[]): ReadonlyMap<string, string> {
  return new Map(
    cacLo.flatMap((lo) =>
      (lo?.bai ?? []).flatMap((b) => (b.ma_phieu ? [[b.ma_phieu, b.ma_bai] as const] : [])),
    ),
  );
}

function congNgay(ngay: string, them: number): string {
  const d = new Date(`${ngay}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + them);
  return d.toISOString().slice(0, 10);
}

/**
 * Gác cả ba tuần, không chỉ tuần đang hiện: lô tuần sau được viết trước khi trang chuyển sang nó,
 * còn phiếu của tuần trước vẫn nằm trên bảng.
 */
export async function fetchPhieuBaTuan(fetchImpl: typeof fetch = fetch) {
  const nay = await fetchTuanNay(fetchImpl);
  if (!nay) return null;
  const haiBen = await Promise.all(
    [-7, 7].map((them) => fetchTuanNay(fetchImpl, congNgay(nay.tuan, them))),
  );
  return phieuCoBai(nay, ...haiBen);
}

const CHUA_CO_PHIEU: ReadonlyMap<string, string> = new Map();

export function usePhieuCoBai(): ReadonlyMap<string, string> {
  return useHoiDinhKy(fetchPhieuBaTuan, NHIP_LO_TUAN_MS) ?? CHUA_CO_PHIEU;
}

/** Phiếu của một bài đăng còn phải duyệt: duyệt ở Tuần này. Đã duyệt, chỉ chờ dán link thì ở lại bảng việc. */
export function duyetOTuanNay(task: OfficeTaskItem, phieu: ReadonlyMap<string, string>): boolean {
  return phieu.has(task.task_code) && task.status !== 'done' && task.status !== 'awaiting_ops';
}

/** Mã đề xuất sinh từ phiếu bài đăng: duyệt nó chỉ đóng phiếu, bài vẫn chưa được đồng ý. */
export function deXuatCuaBaiDang(
  tasks: readonly OfficeTaskItem[],
  phieu: ReadonlyMap<string, string>,
): ReadonlySet<string> {
  return new Set(
    tasks.flatMap((t) =>
      t.decision_id && duyetOTuanNay(t, phieu) ? [t.decision_id.trim().toUpperCase()] : [],
    ),
  );
}

/** Nút chủ chấm thay Trưởng phòng: không dành cho phiếu bài đăng. */
export function coChamTay(task: OfficeTaskItem, oTuanNay: boolean): boolean {
  return !oTuanNay && task.status === 'review';
}

export function moTuanNay(chuyenTrang: (muc: 'chu') => void): void {
  datTheTrenDiaChi('tuan-nay');
  chuyenTrang('chu');
}
