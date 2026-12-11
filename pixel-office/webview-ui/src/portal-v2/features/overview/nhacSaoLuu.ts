// typescript ~5.9 / src/portal-v2/features/overview/nhacSaoLuu.ts / Dải nhắc gắn kho sao lưu GitHub trên Tổng quan
import type { BackupHubStatusPayload } from '../../../crm/crmTypes.js';

export interface NhacSaoLuu {
  loai: 'chua_gan' | 'loi';
  cau: string;
  nut: string;
}

/**
 * Nhắc trên Tổng quan khi công ty chưa gắn kho sao lưu GitHub, hoặc lần sao lưu gần nhất hỏng.
 * Chưa tải được trạng thái thì im (không đoán là chưa gắn).
 */
export function nhacSaoLuu(trangThai: BackupHubStatusPayload | null | undefined): NhacSaoLuu | null {
  if (!trangThai) return null;
  const gh = trangThai.github;
  if (!gh?.configured) {
    return {
      loai: 'chua_gan',
      cau: 'Chưa gắn kho sao lưu GitHub: máy hỏng hay chuyển máy thì bộ nhớ AI không dựng lại được.',
      nut: 'Gắn kho sao lưu',
    };
  }
  if (gh.last_status === 'failed' || gh.last_status === 'partial_warning') {
    return {
      loai: 'loi',
      cau: 'Lần sao lưu GitHub gần nhất bị lỗi. Kiểm lại mã kết nối rồi bấm Sao lưu lên GitHub ngay.',
      nut: 'Xem sao lưu',
    };
  }
  return null;
}
