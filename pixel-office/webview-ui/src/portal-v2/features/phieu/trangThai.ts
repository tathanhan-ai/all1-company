// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/phieu/trangThai.ts / Trạng thái, ưu tiên và luật kéo tay của phiếu
import type { TrangThai, UuTien } from '../../api/phieuApi.js';

export const NHAN_TRANG_THAI: Record<TrangThai, string> = {
  backlog: 'Chờ xếp',
  todo: 'Cần làm',
  in_progress: 'Đang làm',
  in_review: 'Chờ xem lại',
  blocked: 'Kẹt',
  done: 'Xong',
  cancelled: 'Huỷ',
};

export const NHAN_UU_TIEN: Record<UuTien, string> = {
  critical: 'Khẩn',
  high: 'Cao',
  medium: 'Vừa',
  low: 'Thấp',
};

/** Thứ tự nhóm của danh sách. */
export const THU_TU_NHOM: TrangThai[] = [
  'in_progress',
  'in_review',
  'blocked',
  'todo',
  'backlog',
  'done',
  'cancelled',
];

/** Thứ tự cột của bảng. */
export const COT_BANG: TrangThai[] = [
  'backlog',
  'todo',
  'in_progress',
  'in_review',
  'blocked',
  'done',
  'cancelled',
];

export const THU_TU_UU_TIEN: UuTien[] = ['critical', 'high', 'medium', 'low'];

/** Bản TS của `trang_thai_hien_thi` (phieu_kho.py), bỏ phần bước con. */
export function trangThaiTuGoc(goc: string): TrangThai {
  switch (goc) {
    case 'backlog':
      return 'backlog';
    case 'not_started':
    case 'pending':
      return 'todo';
    case 'review':
    case 'peer_reviewed':
    case 'awaiting_ceo':
    case 'awaiting_ops':
      return 'in_review';
    case 'blocked':
    case 'done':
    case 'cancelled':
      return goc;
    default:
      return 'in_progress';
  }
}

export function nhanGocChiTiet(goc: string): string {
  switch (goc) {
    case 'review':
    case 'peer_reviewed':
      return 'Đang chấm chéo';
    case 'awaiting_ceo':
      return 'Chờ anh/chị duyệt';
    case 'awaiting_ops':
      return 'Chờ dán link';
    case 'needs_revision':
      return 'Bị trả về';
    default:
      return NHAN_TRANG_THAI[trangThaiTuGoc(goc)];
  }
}

/** Đúng câu của máy chủ (phieu_giao.py: CAU_KHONG_KEO_TAY). */
export const CAU_KHONG_KEO_TAY = 'Bước này do nhân sự và người chấm làm, không kéo tay được.';

/** Đúng bảng `kiem_doi_trang_thai` của máy chủ. */
export function buocChu(tu: TrangThai, den: TrangThai): 'giu_nguyen' | 'duoc' | 'khong_duoc' {
  if (tu === den) return 'giu_nguyen';
  if (tu === 'backlog' && den === 'todo') return 'duoc';
  if (tu === 'todo' && den === 'backlog') return 'duoc';
  if (den === 'cancelled' && tu !== 'done' && tu !== 'cancelled') return 'duoc';
  if ((tu === 'done' || tu === 'cancelled') && den === 'todo') return 'duoc';
  return 'khong_duoc';
}

export function dichChuChon(tu: TrangThai): TrangThai[] {
  return COT_BANG.filter((den) => buocChu(tu, den) === 'duoc');
}
