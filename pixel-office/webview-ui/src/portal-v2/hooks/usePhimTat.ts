// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/hooks/useKeyboardShortcuts.ts@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/hooks/usePhimTat.ts / Nghe phím C trên document
import { useEffect, useRef } from 'react';

import { coHopThoaiMo, dangGoChu, lamPhimGiaoViec } from '../lib/phimTat.js';

export function usePhimTat({ bat, onGiaoViec }: { bat: boolean; onGiaoViec: () => void }): void {
  const giaoRef = useRef(onGiaoViec);
  giaoRef.current = onGiaoViec;

  useEffect(() => {
    if (!bat) return undefined;
    const xuLy = (e: KeyboardEvent): void => {
      if (e.defaultPrevented) return;
      const ok = lamPhimGiaoViec({
        key: e.key,
        metaKey: e.metaKey,
        ctrlKey: e.ctrlKey,
        altKey: e.altKey,
        dangGo: dangGoChu(e.target),
        coHopThoai: coHopThoaiMo(document),
      });
      if (!ok) return;
      e.preventDefault();
      giaoRef.current();
    };
    document.addEventListener('keydown', xuLy);
    return () => document.removeEventListener('keydown', xuLy);
  }, [bat]);
}
