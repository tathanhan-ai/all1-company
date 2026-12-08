// "Video": watch what the team rendered without opening the VPS (2026-12-07).
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card } from '@v2/components/ui/card.js';
import { Film, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { formatFlowTime } from '../../components/org-chart/workFlowApi.js';
import { fetchVideos, formatSize, type VideoItem, videoKind } from './videoApi.js';

export function VideoCard({ video }: { video: VideoItem }) {
  return (
    <Card className="gap-2 overflow-hidden p-3" data-testid="v2-video-card">
      <video
        controls
        playsInline
        preload="metadata"
        src={video.url}
        className="mx-auto max-h-[70dvh] w-full rounded-md bg-black"
      >
        <a href={video.url}>Tải video</a>
      </video>
      <div className="flex flex-wrap items-center gap-1.5 text-xs">
        {video.phieu ? (
          <Badge variant="outline" className="text-[11px]">
            {video.phieu}
          </Badge>
        ) : null}
        <Badge variant={videoKind(video.ten) === 'Bản cuối' ? 'default' : 'secondary'} className="text-[11px]">
          {videoKind(video.ten)}
        </Badge>
        <span className="text-muted-foreground tabular-nums">
          {formatSize(video.kich_thuoc)} · {formatFlowTime(video.luc)}
        </span>
      </div>
      <p className="truncate text-[11px] text-muted-foreground" title={video.duong_dan}>
        {video.duong_dan}
      </p>
    </Card>
  );
}

export function VideoGalleryView({
  videos,
  loading = false,
  onRefresh,
}: {
  videos: readonly VideoItem[] | null;
  loading?: boolean;
  onRefresh?: () => void;
}) {
  return (
    <div className="space-y-3" data-testid="v2-video-gallery">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-1.5 text-sm font-semibold">
            <Film className="size-4 text-primary" aria-hidden="true" />
            Video đội đã dựng
          </h3>
          <p className="text-xs text-muted-foreground">
            Video trong thanh-pham/, ban-giao/ và campaigns/ của công ty, mới nhất trước. Bấm phát để xem ngay.
          </p>
        </div>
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
        <p className="rounded-lg border border-dashed p-4 text-xs text-muted-foreground">
          Chưa có video nào. Khi vai Sản xuất video dựng xong, video hiện ở đây.
        </p>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {videos.map((v) => (
            <VideoCard key={v.duong_dan} video={v} />
          ))}
        </div>
      )}
    </div>
  );
}

export function VideoGallery() {
  const [videos, setVideos] = useState<VideoItem[] | null>([]);
  const [loading, setLoading] = useState(false);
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
  return <VideoGalleryView videos={videos} loading={loading} onRefresh={() => void load()} />;
}
