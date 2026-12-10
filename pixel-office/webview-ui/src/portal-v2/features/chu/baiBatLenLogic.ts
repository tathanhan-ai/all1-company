// typescript ~5.9 / src/portal-v2/features/chu/baiBatLenLogic.ts / Cửa sổ "Bài Fanpage chờ duyệt": chọn bài nào bật lên, nhớ "Để sau" (hàm thuần)

import type { CrmSectionId } from '../../../crm/crmTypes.js';
import { daVaoLich, quaGio } from './baiLogic.js';
import type { BaiTuan } from './chuApi.js';

/** Bài vừa được đồng ý trong cửa sổ, còn bấm Hoàn tác được tới mốc `den` (mili giây). */
export interface VuaDongY {
  maBai: string;
  maBam: string;
  den: number;
}

export interface DieuKienBatLen {
  section: CrmSectionId;
  dangKhoiTao: boolean;
  coCauHoiDangBat: boolean;
  coLanDoDangBat: boolean;
  /** Khoá `khoaDeSau` của các bài chủ đã bấm "Để sau" trong phiên tab này. */
  daDeSau: ReadonlySet<string>;
  /** Bài chủ tự mở (nút "Xem & duyệt" của lịch tuần, "Bài tiếp"): hiện đúng bài đó. */
  dangMo: string | null;
  vuaDongY: VuaDongY | null;
  now: number;
}

/**
 * Bài còn chờ chủ đồng ý, theo giờ đăng: chưa đồng ý (cũng chưa bỏ, chưa nhờ sửa), chưa vào lịch đăng, chưa quá giờ.
 * Cùng cách đếm với số "bài chờ" của máy chủ (`so_duyet.bai_cho`).
 */
export function baiChoDuyet(ds: readonly BaiTuan[], now: number): BaiTuan[] {
  return ds
    .filter((b) => b.trang_thai === 'cho' && !daVaoLich(b) && !quaGio(b, now))
    .sort((a, b) => thoiDiem(a) - thoiDiem(b));
}

function thoiDiem(b: BaiTuan): number {
  const ms = Date.parse(b.gio_dang);
  return Number.isNaN(ms) ? Number.MAX_SAFE_INTEGER : ms;
}

/** "Để sau" nhớ theo bản: bài bị sửa (đổi mã bản) thì bật lại để chủ xem bản mới. */
export function khoaDeSau(bai: Pick<BaiTuan, 'ma_bai' | 'ma_bam'>): string {
  return `${bai.ma_bai}:${bai.ma_bam}`;
}

/**
 * Bài hiện trên cửa sổ, mỗi lúc một bài. Nhường câu hỏi của nhân sự AI rồi tới Làn Đỏ; không bật trên trang chủ shop
 * (trang đó có thẻ Tuần này riêng) hay lúc khởi tạo công ty, như `chonDeXuatBatLen`.
 */
export function chonBaiBatLen(dk: DieuKienBatLen, ds: readonly BaiTuan[]): BaiTuan | null {
  if (dk.section === 'chu' || dk.dangKhoiTao || dk.coCauHoiDangBat || dk.coLanDoDangBat) return null;
  if (dk.dangMo) {
    const mo = ds.find((b) => b.ma_bai === dk.dangMo);
    if (mo) return mo;
  }
  const cho = baiChoDuyet(ds, dk.now).find((b) => !dk.daDeSau.has(khoaDeSau(b)));
  if (cho) return cho;
  // Vừa đồng ý bài cuối: giữ bài đó trên cửa sổ cho tới hết hạn Hoàn tác, rồi đóng.
  if (dk.vuaDongY && dk.now < dk.vuaDongY.den) {
    return ds.find((b) => b.ma_bai === dk.vuaDongY?.maBai) ?? null;
  }
  return null;
}

/** Bài chờ kế tiếp sau bài đang xem (hết thì vòng lại từ đầu), bỏ bài đã "Để sau". */
export function baiTiepTheo(
  ds: readonly BaiTuan[],
  hienTai: BaiTuan,
  daDeSau: ReadonlySet<string>,
  now: number,
): BaiTuan | null {
  const cho = baiChoDuyet(ds, now);
  const viTri = cho.findIndex((b) => b.ma_bai === hienTai.ma_bai);
  const theoThuTu = viTri < 0 ? cho : [...cho.slice(viTri + 1), ...cho.slice(0, viTri)];
  return theoThuTu.find((b) => b.ma_bai !== hienTai.ma_bai && !daDeSau.has(khoaDeSau(b))) ?? null;
}

/** "2/3": vị trí của bài trong các bài đang chờ; bài không chờ (đã đồng ý, đã hẹn…) thì không có. */
export function viTriCho(
  ds: readonly BaiTuan[],
  bai: BaiTuan,
  now: number,
): { thuTu: number; tong: number } | null {
  const cho = baiChoDuyet(ds, now);
  const i = cho.findIndex((b) => b.ma_bai === bai.ma_bai);
  return i < 0 ? null : { thuTu: i + 1, tong: cho.length };
}

/** Nút "Bài chờ duyệt" trên thanh đầu trang: còn bài chờ thì bật cửa sổ (bỏ hết "Để sau"), không còn thì mở lịch tuần. */
export function moBaiTuDauTrang(soBaiCho: number): 'bat-len' | 'trang-tuan-nay' {
  return soBaiCho > 0 ? 'bat-len' : 'trang-tuan-nay';
}

const KHOA_DE_SAU = 'vn_v2_bai_de_sau';

/** Bài chủ đã "Để sau" trong phiên trình duyệt này (không bật lại tới khi mở lại tab). Dữ liệu hỏng thì coi như rỗng. */
export function docBaiDeSau(kho: Pick<Storage, 'getItem'> | null = phienTrinhDuyet()): Set<string> {
  try {
    const raw = kho?.getItem(KHOA_DE_SAU);
    const ds: unknown = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(ds) ? ds.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    return new Set();
  }
}

export function ghiBaiDeSau(
  ds: ReadonlySet<string>,
  kho: Pick<Storage, 'setItem'> | null = phienTrinhDuyet(),
): void {
  try {
    kho?.setItem(KHOA_DE_SAU, JSON.stringify([...ds]));
  } catch {
    /* hết chỗ hay bị chặn: chỉ mất phần nhớ, cửa sổ vẫn cất trong lần này */
  }
}

function phienTrinhDuyet(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage : null;
  } catch {
    return null;
  }
}
