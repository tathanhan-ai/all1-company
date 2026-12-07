// typescript ~5.9 / src/portal-v2/components/org-chart/TeamOpenBanner.tsx / Banner for the "Mở đội ngay" step after the team is approved
import { Button } from '@v2/components/ui/button.js';
import { MessagesSquare } from 'lucide-react';
import { useEffect, useState } from 'react';

import {
  fetchSessionTree,
  TEAM_OPEN_POLL_MS,
  teamOpenNotice,
  type TeamOpenStatus,
} from './sessionTreeApi.js';

/** The banner itself: shown on every page until every department of the approved team has its chat. */
export function TeamOpenNotice({ status }: { status: TeamOpenStatus | null | undefined }) {
  const notice = teamOpenNotice(status);
  if (!notice) return null;
  return (
    <div
      className="mb-3.5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-sm"
      data-testid="crm-team-open-banner"
      role="status"
    >
      <div className="min-w-0 flex-1">
        <div className="font-semibold text-foreground">{notice.title}</div>
        <div className="text-xs text-muted-foreground">{notice.body}</div>
      </div>
      {notice.link ? (
        <div className="flex flex-col items-end gap-1">
          <Button asChild size="sm" className="h-8 gap-1.5 text-xs">
            <a href={notice.link} data-testid="crm-team-open-ceo-link">
              <MessagesSquare className="size-3.5" />
              Mở đoạn chat CEO
            </a>
          </Button>
          <span className="text-[11px] text-muted-foreground">
            Nút chỉ mở được khi xem web ngay trên máy chạy Claude Desktop.
          </span>
        </div>
      ) : null}
    </div>
  );
}

/** Polls the chat tree and shows the banner while the CEO chat waits for the owner's click. */
export function TeamOpenBanner() {
  const [status, setStatus] = useState<TeamOpenStatus | null>(null);

  useEffect(() => {
    let alive = true;
    const load = async () => {
      const res = await fetchSessionTree();
      if (alive && res?.ok) setStatus(res.mo_doi ?? null);
    };
    void load();
    const timer = setInterval(() => void load(), TEAM_OPEN_POLL_MS);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, []);

  return <TeamOpenNotice status={status} />;
}
