// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/binhLuan.ts / Luật thuần của luồng bình luận phiếu
import type { BinhLuan, TrangThai } from '../../api/phieuApi.js';

export function tacGiaBinhLuan(bl: BinhLuan, tenVai: (slug: string) => string): string {
  if (bl.tac_gia_loai === 'chu') return 'Chủ';
  if (bl.tac_gia_loai === 'vai') return tenVai(bl.tac_gia);
  return 'Hệ thống';
}

/** Chỉ phiếu đã xong hoặc đã huỷ mới có ô "Mở lại phiếu". */
export function hienOMoLai(t: TrangThai): boolean {
  return t === 'done' || t === 'cancelled';
}

export function ghiChuBinhLuan(t: TrangThai): string | null {
  if (t === 'blocked') return 'Bình luận sẽ mở lại phiếu thành Cần làm.';
  if (t === 'backlog') return 'Phiếu đang Chờ xếp: bình luận không đánh thức ai.';
  return null;
}

export function cauSauBinhLuan(kq: { mo_lai: boolean }): string {
  return kq.mo_lai ? 'Đã mở lại phiếu.' : 'Đã gửi bình luận.';
}
