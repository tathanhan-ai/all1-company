// typescript ~5.9 / src/portal-v2/features/chu/useMotChoDuyet.ts / Một chỗ duyệt: các trang cũ đọc cùng số bài chờ và cùng lô tuần với trang chủ shop
import { useCallback, useEffect, useRef, useState } from 'react';

import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { DESKTOP_MIN_WIDTH } from '../../lib/portalNav.js';
import { type ChoDuyet, fetchChoDuyet, fetchTuanNay, type TuanNay } from './chuApi.js';
import { datTheTrenDiaChi } from './useTheParam.js';

const NHIP_CHO_DUYET_MS = 15_000;
/** Mã phiếu trong lô ít đổi, mà máy chủ phải đọc cả video để tính mã bản: hỏi thưa hơn. */
const NHIP_LO_TUAN_MS = 60_000;

/** Như useHoiDinhKy, thêm hàm tải lại ngay (sau một hành động của chủ). */
export function useHoiDinhKyCoTai<T>(
  hoi: () => Promise<T | null>,
  nhip: number,
): { duLieu: T | null; taiLai: () => Promise<void> } {
  const [duLieu, setDuLieu] = useState<T | null>(null);
  const conDung = useRef(true);
  const tai = useCallback(async () => {
    const moi = await hoi();
    if (conDung.current && moi) setDuLieu(moi);
  }, [hoi]);
  useEffect(() => {
    conDung.current = true;
    void tai();
    const timer = setInterval(() => void tai(), nhip);
    return () => {
      conDung.current = false;
      clearInterval(timer);
    };
  }, [tai, nhip]);
  return { duLieu, taiLai: tai };
}

export function useHoiDinhKy<T>(hoi: () => Promise<T | null>, nhip: number): T | null {
  return useHoiDinhKyCoTai(hoi, nhip).duLieu;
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

/** Phiếu này đã làm ra bài trong lô tuần: bài duyệt ở Tuần này, còn phiếu và đề xuất của nó duyệt như mọi phiếu. */
export function phieuCoBaiDang(task: OfficeTaskItem, phieu: ReadonlyMap<string, string>): boolean {
  return phieu.has(task.task_code);
}

/** Mã đề xuất (in hoa) gắn với phiếu có bài đăng: vẫn duyệt hay bác bỏ được, chỉ kèm lời nhắc xem bài ở Tuần này. */
export function deXuatCoBaiDang(
  tasks: readonly OfficeTaskItem[],
  phieu: ReadonlyMap<string, string>,
): ReadonlySet<string> {
  return new Set(
    tasks.flatMap((t) =>
      t.decision_id && phieuCoBaiDang(t, phieu) ? [t.decision_id.trim().toUpperCase()] : [],
    ),
  );
}

export const GOI_Y_TUAN_NAY = 'Có bài đăng: xem ở Tuần này';

/** Màn rộng (máy tính) thì Tuần này mở ngay trong khung quản trị, còn thanh bên; màn hẹp (điện thoại) sang trang chủ shop. */
export function moTuanNayTheoManHinh(
  dich: { onNavigateSection: (muc: 'chu') => void; onOpenTuanNay?: () => void },
  rong: boolean = laManRong(),
): void {
  if (rong && dich.onOpenTuanNay) {
    dich.onOpenTuanNay();
    return;
  }
  moTuanNay(dich.onNavigateSection);
}

function laManRong(): boolean {
  return typeof window !== 'undefined' && window.innerWidth >= DESKTOP_MIN_WIDTH;
}

export function moTuanNay(chuyenTrang: (muc: 'chu') => void): void {
  datTheTrenDiaChi('tuan-nay');
  chuyenTrang('chu');
}
