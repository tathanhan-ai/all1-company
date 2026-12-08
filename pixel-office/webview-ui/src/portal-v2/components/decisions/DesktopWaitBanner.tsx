// "Claude Desktop đang chờ bạn ở máy": the dialogs only the app can answer (docs/25-ban-do-cho-chu.md).
import { Button } from '@v2/components/ui/button.js';
import { Monitor } from 'lucide-react';
import { useEffect, useState } from 'react';

import { formatFlowTime } from '../org-chart/workFlowApi.js';
import { DESKTOP_WAIT_POLL_MS, type DesktopWaitItem, fetchDesktopWaits } from './desktopWaitApi.js';

export function DesktopWaitNotice({ items }: { items: readonly DesktopWaitItem[] }) {
  if (items.length === 0) return null;
  return (
    <div
      className="mb-3.5 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-sm"
      data-testid="crm-desktop-wait-banner"
      role="status"
    >
      <div className="flex items-center gap-1.5 font-semibold text-foreground">
        <Monitor className="size-4 shrink-0 text-red-600 dark:text-red-400" aria-hidden="true" />
        Claude Desktop đang chờ bạn ở máy ({items.length})
      </div>
      <p className="text-xs text-muted-foreground">
        Những hộp này chỉ trả lời được trong app trên máy chạy Claude Desktop. Đoạn chat làm tiếp thì dòng tự mất.
      </p>
      <ul className="mt-2 space-y-1.5">
        {items.map((it) => (
          <li
            key={it.session_id}
            className="flex flex-col gap-1 text-xs sm:flex-row sm:items-center sm:justify-between"
          >
            <span className="min-w-0">
              <span className="font-semibold text-foreground">{it.ten}</span>
              <span className="text-muted-foreground"> · {it.loai_ten}</span>
              {it.noi_dung ? <span className="text-foreground">: {it.noi_dung}</span> : null}
              <span className="text-muted-foreground tabular-nums"> · {formatFlowTime(it.luc)}</span>
            </span>
            {it.link ? (
              <Button asChild size="sm" variant="outline" className="h-7 shrink-0 self-start text-xs">
                <a href={it.link}>Mở đoạn chat</a>
              </Button>
            ) : null}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Polls what waits in Claude Desktop and shows it on every page. */
export function DesktopWaitBanner() {
  const [items, setItems] = useState<DesktopWaitItem[]>([]);

  useEffect(() => {
    let alive = true;
    const load = async () => {
      const next = await fetchDesktopWaits();
      if (alive && next) setItems(next);
    };
    void load();
    const timer = setInterval(() => void load(), DESKTOP_WAIT_POLL_MS);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, []);

  return <DesktopWaitNotice items={items} />;
}
