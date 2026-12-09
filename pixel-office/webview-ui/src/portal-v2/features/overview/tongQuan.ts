// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/overview/tongQuan.ts / Số của bốn ô Tổng quan
import type { KetQuaDoc, TongQuan } from '../../api/phieuApi.js';
import { formatVnd } from '../../api/portalApi.js';

export interface SoDuPhong {
  nhanSuDangBat: number;
  viecDangLam: number;
  choDuyet: number;
  dangChay: number;
}

export interface SoTongQuan extends SoDuPhong {
  chiTieu: string;
}

/** Có số của máy chủ thì lấy; chưa có (404, lỗi, chưa tải) thì dùng số tự đếm từ vỏ. */
export function soTongQuan(tq: KetQuaDoc<TongQuan> | null, duPhong: SoDuPhong): SoTongQuan {
  if (tq && tq.trang === 'co') {
    return {
      nhanSuDangBat: tq.data.nhan_su_dang_bat,
      viecDangLam: tq.data.viec_dang_lam,
      chiTieu: formatVnd(tq.data.chi_tieu_thang_vnd),
      // Cùng số với thanh bên và Hộp thư (inboxCountOf), không dùng cho_duyet của máy chủ.
      choDuyet: duPhong.choDuyet,
      dangChay: tq.data.dang_chay,
    };
  }
  return { ...duPhong, chiTieu: '–' };
}

const TRANG_THAI_DANG_LAM = new Set(['in_progress', 'working', 'needs_revision']);

/** Đếm phiếu v4 đang làm (số dự phòng). */
export function demViecDangLam(tasks: readonly { status: string }[] | undefined): number {
  return (tasks ?? []).filter((t) => TRANG_THAI_DANG_LAM.has(t.status)).length;
}
