// Video của bài sắp đăng (GET /api/v5/video). Danh sách chỉ kèm ảnh bìa; video phát thẳng từ GET /api/v5/video/tep?duong=…
// (tua được) và chỉ tải khi chủ bấm phát.

export type TrangThaiVideo = 'cho_duyet' | 'dang_sua' | 'cho_hen' | 'da_hen' | 'dang_go';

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
};

export async function fetchVideos(fetchImpl: typeof fetch = fetch): Promise<VideoItem[] | null> {
  try {
    const res = await fetchImpl('/api/v5/video');
    if (!res.ok) return null;
    const body = (await res.json()) as { ok?: boolean; video?: VideoItem[] };
    return Array.isArray(body.video) ? body.video : null;
  } catch {
    return null;
  }
}

export function formatSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 KB';
  const mb = bytes / (1024 * 1024);
  return mb >= 1 ? `${mb.toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}
