// typescript ~5.9 / src/portal-v2/components/files/AnhBia.tsx / Ảnh bìa nhẹ của một video: không tải video; chưa có ảnh thì lộ biểu tượng phía sau
import { cn } from '@v2/lib/utils.js';
import { Film } from 'lucide-react';

export function AnhBia({ src, className }: { src: string | null | undefined; className?: string }) {
  return (
    <span
      className={cn(
        'relative flex items-center justify-center overflow-hidden bg-muted text-muted-foreground',
        className,
      )}
    >
      <Film aria-hidden className="size-6" />
      {src ? (
        <img
          key={src}
          src={src}
          alt=""
          loading="lazy"
          decoding="async"
          onError={(e) => {
            e.currentTarget.style.display = 'none';
          }}
          className="absolute inset-0 size-full object-cover"
        />
      ) : null}
    </span>
  );
}
