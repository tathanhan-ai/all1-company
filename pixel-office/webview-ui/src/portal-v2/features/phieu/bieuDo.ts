// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/phieu/bieuDo.ts / Luật thuần của biểu đồ 14 ngày
import type { NgayThongKe } from '../../api/phieuApi.js';

/** '2026-12-09' → '09/12'. */
export function nhanNgay(ngay: string): string {
  const [, thang, ngayTrongThang] = ngay.split('-');
  return thang && ngayTrongThang ? `${ngayTrongThang}/${thang}` : ngay;
}

export function coLuotChay(ngay: readonly NgayThongKe[]): boolean {
  return ngay.some((n) => n.luot_chay !== undefined);
}

function phanTram(thanhCong: number, loi: number): number | null {
  const tong = thanhCong + loi;
  return tong > 0 ? Math.round((thanhCong / tong) * 100) : null;
}

export function tiLeNgay(n: NgayThongKe): number | null {
  if (!n.luot_chay) return null;
  return phanTram(n.luot_chay.thanh_cong, n.luot_chay.loi);
}

export function tiLeTong(ngay: readonly NgayThongKe[]): number | null {
  let thanhCong = 0;
  let loi = 0;
  for (const n of ngay) {
    thanhCong += n.luot_chay?.thanh_cong ?? 0;
    loi += n.luot_chay?.loi ?? 0;
  }
  return phanTram(thanhCong, loi);
}
