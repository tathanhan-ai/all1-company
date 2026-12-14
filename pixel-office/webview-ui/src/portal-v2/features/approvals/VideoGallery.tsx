// Video sắp đăng: mỗi bài một ảnh bìa, bấm phát mới tải đúng video đó (14/12/2026: trước đây mở cả 47 video một lúc nên lag).
import { AnhBia } from '@v2/components/files/AnhBia.js';
import { OTrong } from '@v2/components/layout/OTrong.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card } from '@v2/components/ui/card.js';
import { Play, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { fetchVideos, formatSize, NHAN_VIDEO, type VideoItem } from './videoApi.js';

const khoaCua = (v: VideoItem): string => `${v.ma_bai}:${v.duong_dan}`;

export function VideoCard({
  video,
  dangPhat = false,
  onPhat,
  onXemBai,
}: {
  video: VideoItem;
  dangPhat?: boolean;
  onPhat?: () => void;
  onXemBai?: (maBai: string) => void;
}) {
  const choDuyet = video.trang_thai === 'cho_duyet';
  return (
    <Card className="gap-2 overflow-hidden p-2.5" data-testid="v2-video-card">
      {dangPhat ? (
        <video
          controls
          autoPlay
          playsInline
          src={video.url}
          poster={video.bia}
          className="aspect-[9/16] w-full rounded-md bg-black object-contain"
        >
          <a href={video.url}>Tải video</a>
        </video>
      ) : (
        <button
          type="button"
          onClick={onPhat}
          aria-label={`Phát video bài ${video.gio_chu}`}
          className="group relative block w-full overflow-hidden rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        >
          <AnhBia src={video.bia} className="aspect-[9/16] w-full" />
          <span className="absolute inset-0 flex items-center justify-center">
            <span className="flex size-12 items-center justify-center rounded-full bg-black/55 text-white transition-transform group-hover:scale-110">
              <Play aria-hidden className="size-6 fill-current" />
            </span>
          </span>
        </button>
      )}
      <div className="flex flex-wrap items-center gap-1.5">
        <Badge variant={choDuyet ? 'default' : 'secondary'} className="text-[11px]">
          {NHAN_VIDEO[video.trang_thai] ?? video.trang_thai}
        </Badge>
        <span className="text-xs text-muted-foreground tabular-nums">{formatSize(video.kich_thuoc)}</span>
      </div>
      <p className="text-sm font-semibold">{video.gio_chu}</p>
      <p className="line-clamp-2 text-xs text-muted-foreground" title={video.tieu_de}>
        {video.tieu_de || 'Bài chưa có chữ'}
      </p>
      {onXemBai ? (
        <Button
          type="button"
          size="sm"
          variant={choDuyet ? 'default' : 'outline'}
          className="mt-auto"
          onClick={() => onXemBai(video.ma_bai)}
        >
          {choDuyet ? 'Xem & duyệt' : 'Xem bài'}
        </Button>
      ) : null}
    </Card>
  );
}

export function VideoGalleryView({
  videos,
  loading = false,
  onRefresh,
  onXemBai,
  phatBanDau = null,
}: {
  videos: readonly VideoItem[] | null;
  loading?: boolean;
  onRefresh?: () => void;
  onXemBai?: (maBai: string) => void;
  phatBanDau?: string | null;
}) {
  // Mỗi lúc một video: bấm video khác thì video đang phát trở lại thành ảnh bìa và ngừng tải.
  const [phat, setPhat] = useState<string | null>(phatBanDau);
  return (
    <div className="space-y-3" data-testid="v2-video-gallery">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          Bài lên trước đứng trước. Video đã đăng, bản nháp và bài đã bỏ được dọn mỗi đêm; video đã đăng thì xem ở link bài.
        </p>
        {onRefresh ? (
          <Button type="button" variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={onRefresh} disabled={loading}>
            <RefreshCw className={loading ? 'size-3.5 animate-spin' : 'size-3.5'} aria-hidden="true" />
            Tải lại
          </Button>
        ) : null}
      </div>
      {videos === null ? (
        <p className="text-xs text-muted-foreground">Chưa đọc được danh sách video.</p>
      ) : videos.length === 0 ? (
        <OTrong>{loading ? 'Đang tải…' : 'Chưa có video nào sắp đăng. Bài có video được xếp lịch thì video hiện ở đây.'}</OTrong>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
          {videos.map((v) => (
            <VideoCard
              key={khoaCua(v)}
              video={v}
              dangPhat={phat === khoaCua(v)}
              onPhat={() => setPhat(khoaCua(v))}
              onXemBai={onXemBai}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function VideoGallery({ onXemBai }: { onXemBai?: (maBai: string) => void }) {
  const [videos, setVideos] = useState<VideoItem[] | null>([]);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    setLoading(true);
    try {
      setVideos(await fetchVideos());
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    void load();
  }, [load]);
  return <VideoGalleryView videos={videos} loading={loading} onRefresh={() => void load()} onXemBai={onXemBai} />;
}
