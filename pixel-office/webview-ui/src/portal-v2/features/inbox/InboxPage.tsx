// Hộp thư: phiếu chờ chủ duyệt + trang duyệt cũ (Làn Đỏ và câu hỏi) trong một màn.
import { resolveWikiContentState } from '@v2/api/portalApi.js';
import { formatTaskStatusMeta } from '@v2/lib/humanizeBusinessText.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

import type { WikiPageStatusItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { ApprovalsPage } from '../approvals/ApprovalsPage.js';

interface InboxCountSource {
  v4State: {
    tasks?: readonly { status: string; decision_id?: string | null }[];
    decisions?: readonly { id: string; state?: string }[];
    pending_decisions_count?: number;
    wiki_status?: readonly WikiPageStatusItem[];
  } | null;
  pendingQuestions: readonly unknown[];
}

const idKey = (v: string | null | undefined): string => (v ?? '').trim().toUpperCase();

/** Một công thức chung cho tổng Hộp thư và huy hiệu thanh bên (không đếm trùng phiếu đã có quyết định chờ). */
// eslint-disable-next-line react-refresh/only-export-components
export function inboxCountOf(ctx: InboxCountSource): number {
  const st = ctx.v4State;
  const decisions = st?.decisions;
  const pendingIds = new Set(
    (decisions ?? []).filter((d) => (d.state || 'pending') === 'pending').map((d) => idKey(d.id)),
  );
  const pendingDecisions = decisions ? pendingIds.size : (st?.pending_decisions_count ?? 0);
  const awaiting = (st?.tasks ?? []).filter(
    (t) => t.status === 'awaiting_ceo' && !(t.decision_id && pendingIds.has(idKey(t.decision_id))),
  ).length;
  const wiki = (st?.wiki_status ?? []).filter(
    (w) => resolveWikiContentState(w) === 'pending_review',
  ).length;
  return awaiting + pendingDecisions + wiki + ctx.pendingQuestions.length;
}

export function InboxPage({ ctx }: { ctx: PortalV2Context }) {
  const awaiting = (ctx.v4State?.tasks ?? []).filter((t) => t.status === 'awaiting_ceo');
  return (
    <div data-testid="inbox-page" className="flex flex-col gap-6">
      <header className="flex items-center gap-2">
        <h1 className="text-lg font-semibold">Hộp thư</h1>
        <span
          data-testid="inbox-total"
          className="rounded-full bg-primary/15 px-2 py-0.5 text-xs font-semibold text-primary"
        >
          {inboxCountOf(ctx)}
        </span>
      </header>
      <section aria-label="Phiếu chờ chủ duyệt" className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold">Phiếu chờ chủ duyệt</h2>
        {awaiting.length === 0 ? (
          <p className="text-sm text-muted-foreground">Chưa có phiếu nào chờ chủ duyệt.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {awaiting.map((t) => (
              <li key={t.task_code}>
                <button
                  type="button"
                  data-testid={`inbox-task-${t.task_code}`}
                  onClick={() => ctx.onOpenIssue?.(t.task_code)}
                  className="flex w-full items-center justify-between gap-3 rounded-lg border px-3 py-2 text-left text-sm hover:bg-accent"
                >
                  <span className="truncate">
                    [{t.task_code}] {t.title}
                  </span>
                  <span className="shrink-0 text-xs text-muted-foreground">
                    {formatTaskStatusMeta(t.status).label}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
      <ApprovalsPage ctx={ctx} />
    </div>
  );
}
