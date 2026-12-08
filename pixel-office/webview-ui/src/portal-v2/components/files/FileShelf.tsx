// typescript ~5.9 / src/portal-v2/components/files/FileShelf.tsx
// Pictures, videos, voice-overs and documents the team made, shown where the owner decides: on a question card
// (files sent before asking) and in a ticket's detail (what the ticket produced). Phones included.
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { ChevronLeft, ChevronRight, ExternalLink, FileText, Minimize2 } from 'lucide-react';
import { useState } from 'react';

export interface ShelfFile {
  ten: string;
  loai: 'hinh' | 'video' | 'am_thanh' | 'pdf' | 'van_ban' | 'khac' | string;
  duong_dan?: string;
  /** Absent for a file the web cannot show (only its name is listed). */
  url?: string;
}

export const SHELF_PICTURE_LIMIT = 9;

export interface FileShelfProps {
  files: readonly ShelfFile[];
  title: string;
  caption?: string;
  /** data-testid of the shelf; each item gets `${itemTestId}-picture|video|audio|other`. */
  testId?: string;
  itemTestId?: string;
}

export function FileShelf({
  files,
  title,
  caption,
  testId = 'v2-file-shelf',
  itemTestId = 'v2-file',
}: FileShelfProps) {
  const pictures = files.filter((f) => f.loai === 'hinh' && f.url);
  const videos = files.filter((f) => f.loai === 'video' && f.url);
  const voices = files.filter((f) => f.loai === 'am_thanh' && f.url);
  const others = files.filter((f) => !['hinh', 'video', 'am_thanh'].includes(f.loai) || !f.url);
  const [zoomed, setZoomed] = useState<number | null>(null);
  const [allPictures, setAllPictures] = useState(false);
  const [videoIdx, setVideoIdx] = useState(0);
  if (files.length === 0) return null;
  const shown = zoomed !== null ? pictures[zoomed] : undefined;
  const visiblePictures = allPictures ? pictures : pictures.slice(0, SHELF_PICTURE_LIMIT);
  const video = videos[Math.min(videoIdx, videos.length - 1)];

  return (
    <div className="space-y-2.5 rounded-lg border bg-muted/20 p-3" data-testid={testId}>
      <p className="text-xs font-semibold text-foreground">
        {title} ({files.length})
        {caption ? <span className="font-normal text-muted-foreground"> · {caption}</span> : null}
      </p>

      {video ? (
        <div className="space-y-1.5">
          <video
            key={video.url}
            controls
            playsInline
            preload="metadata"
            src={video.url}
            className="mx-auto max-h-[60dvh] w-full rounded-md bg-black"
            data-testid={`${itemTestId}-video`}
          >
            <a href={video.url}>{video.ten}</a>
          </video>
          {videos.length > 1 ? (
            <div className="flex flex-wrap gap-1" role="tablist" aria-label="Chọn video">
              {videos.map((v, i) => (
                <button
                  key={v.url}
                  type="button"
                  role="tab"
                  aria-selected={v === video}
                  onClick={() => setVideoIdx(i)}
                  className={cn(
                    'rounded-md border px-2 py-0.5 text-[11px] transition-colors',
                    v === video
                      ? 'border-primary bg-primary/10 text-foreground'
                      : 'text-muted-foreground hover:border-primary/40',
                  )}
                  title={v.duong_dan || v.ten}
                >
                  {v.ten}
                </button>
              ))}
            </div>
          ) : (
            <p className="truncate text-[11px] text-muted-foreground" title={video.duong_dan}>
              {video.duong_dan || video.ten}
            </p>
          )}
        </div>
      ) : null}

      {shown ? (
        <div className="space-y-2" data-testid={`${itemTestId}-zoom`}>
          <img
            src={shown.url}
            alt={shown.ten}
            className="mx-auto max-h-[62dvh] w-auto rounded-md border bg-background object-contain"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1">
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-8 px-2"
                disabled={pictures.length < 2}
                onClick={() => setZoomed((i) => ((i ?? 0) + pictures.length - 1) % pictures.length)}
                aria-label="Hình trước"
              >
                <ChevronLeft className="size-4" />
              </Button>
              <span className="text-xs tabular-nums text-muted-foreground">
                {(zoomed ?? 0) + 1}/{pictures.length} · {shown.ten}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-8 px-2"
                disabled={pictures.length < 2}
                onClick={() => setZoomed((i) => ((i ?? 0) + 1) % pictures.length)}
                aria-label="Hình sau"
              >
                <ChevronRight className="size-4" />
              </Button>
            </div>
            <div className="flex items-center gap-1.5">
              <a
                href={shown.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs text-primary underline-offset-2 hover:underline"
              >
                <ExternalLink className="size-3.5" />
                Ảnh gốc
              </a>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-8 gap-1 text-xs"
                onClick={() => setZoomed(null)}
              >
                <Minimize2 className="size-3.5" />
                Thu nhỏ
              </Button>
            </div>
          </div>
        </div>
      ) : null}

      {pictures.length > 0 ? (
        <>
          <div className={cn('grid gap-2', pictures.length === 1 ? 'grid-cols-1' : 'grid-cols-3')}>
            {visiblePictures.map((f, i) => (
              <button
                key={f.url}
                type="button"
                onClick={() => setZoomed(i)}
                className={cn(
                  'overflow-hidden rounded-md border bg-background transition-colors hover:border-primary/60',
                  zoomed === i && 'border-primary ring-1 ring-primary',
                )}
                title={`Xem lớn: ${f.ten}`}
                data-testid={`${itemTestId}-picture`}
              >
                <img
                  src={f.url}
                  alt={f.ten}
                  loading="lazy"
                  className={cn(
                    'w-full object-contain',
                    pictures.length === 1 ? 'max-h-72' : 'h-40 sm:h-48',
                  )}
                />
              </button>
            ))}
          </div>
          {pictures.length > SHELF_PICTURE_LIMIT ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-7 text-xs"
              onClick={() => setAllPictures((v) => !v)}
            >
              {allPictures ? 'Thu gọn hình' : `Xem thêm ${pictures.length - SHELF_PICTURE_LIMIT} hình`}
            </Button>
          ) : null}
        </>
      ) : null}

      {voices.map((f) => (
        <div key={f.url} className="space-y-1">
          <p className="text-xs text-muted-foreground">{f.ten}</p>
          <audio
            controls
            preload="metadata"
            src={f.url}
            className="w-full"
            data-testid={`${itemTestId}-audio`}
          />
        </div>
      ))}

      {others.map((f) => (
        <p
          key={f.duong_dan || f.url || f.ten}
          className="flex items-center gap-1.5 text-xs text-muted-foreground"
          data-testid={`${itemTestId}-other`}
        >
          <FileText className="size-3.5 shrink-0" />
          {f.url ? (
            <a
              href={f.url}
              target="_blank"
              rel="noreferrer"
              className="truncate text-primary underline-offset-2 hover:underline"
              title={f.duong_dan || f.ten}
            >
              {f.ten}
            </a>
          ) : (
            <span className="truncate" title={f.duong_dan}>
              {f.ten} (mở trong Claude Desktop)
            </span>
          )}
        </p>
      ))}
    </div>
  );
}
