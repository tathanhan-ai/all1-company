// Videos the team rendered (GET /api/v5/video): thanh-pham/, ban-giao/ and campaigns/ of the company, newest first.
// Each plays straight from GET /api/v5/video/tep?duong=… (range requests, so the player can seek).

export interface VideoItem {
  duong_dan: string;
  ten: string;
  thu_muc: string;
  phieu: string;
  kich_thuoc: number;
  luc: string;
  url: string;
}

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

/** "Bản cuối" for final.mp4 and the like, "Bản nháp" for nhap.mp4 or a draft, else the file name. */
export function videoKind(name: string): string {
  const stem = name.replace(/\.[^.]+$/, '').toLowerCase();
  if (stem.startsWith('final') || stem.includes('ban-cuoi') || stem.includes('dang')) return 'Bản cuối';
  if (stem.startsWith('nhap') || stem.includes('draft')) return 'Bản nháp';
  return name;
}
