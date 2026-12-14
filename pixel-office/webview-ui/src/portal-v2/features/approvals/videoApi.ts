// Video của bài sắp đăng (GET /api/v5/video). Danh sách chỉ kèm ảnh bìa; video phát thẳng từ GET /api/v5/video/tep?duong=…
// (tua được) và chỉ tải khi chủ bấm phát.

import { postJson } from '@v2/api/portalApi.js';

export type TrangThaiVideo =
  | 'cho_duyet'
  | 'dang_sua'
  | 'cho_hen'
  | 'da_hen'
  | 'dang_go'
  | 'chua_xep'
  | 'se_xoa';

export interface VideoItem {
  ma_bai: string;
  phieu: string;
  gio_dang: string;
  gio_chu: string;
  tieu_de: string;
  trang_thai: TrangThaiVideo;
  duong_dan: string;
  kich_thuoc: number;
  url: string;
  bia: string;
}

export const NHAN_VIDEO: Record<TrangThaiVideo, string> = {
  cho_duyet: 'Chờ anh/chị duyệt',
  dang_sua: 'Đang sửa lại',
  cho_hen: 'Đã duyệt, chờ hẹn giờ',
  da_hen: 'Đã hẹn giờ',
  dang_go: 'Đang gỡ khỏi lịch',
  chua_xep: 'Đã duyệt, chưa xếp lịch',
  se_xoa: 'Đã bỏ, xoá đêm nay',
};

export interface KhoVideo {
  sapDang: VideoItem[];
  /** Đã duyệt mà chưa nằm trong bài nào: máy giữ tới khi đăng hay chủ bấm Bỏ. */
  chuaXep: VideoItem[];
}

/** Chủ bỏ (đợt dọn đêm xoá) hay giữ lại một video chưa xếp lịch. Trả câu lỗi, rỗng là xong. */
export async function boVideo(
  duong: string,
  bo: boolean,
  fetchImpl: typeof fetch = fetch,
): Promise<string> {
  const res = await postJson<{ detail?: unknown }>('/api/v5/chu/video-bo', { duong, bo }, fetchImpl);
  if (res.ok) return '';
  const chiTiet = res.data.detail;
  return res.status < 500 && typeof chiTiet === 'string' && chiTiet
    ? chiTiet
    : 'Chưa gửi được, anh/chị bấm lại giúp em.';
}

export async function fetchVideos(fetchImpl: typeof fetch = fetch): Promise<KhoVideo | null> {
  try {
    const res = await fetchImpl('/api/v5/video');
    if (!res.ok) return null;
    const body = (await res.json()) as { video?: VideoItem[]; chua_xep?: VideoItem[] };
    return Array.isArray(body.video) ? { sapDang: body.video, chuaXep: body.chua_xep ?? [] } : null;
  } catch {
    return null;
  }
}

export function formatSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 KB';
  const mb = bytes / (1024 * 1024);
  return mb >= 1 ? `${mb.toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}
