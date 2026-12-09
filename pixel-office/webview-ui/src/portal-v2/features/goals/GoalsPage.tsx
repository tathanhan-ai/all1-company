// Mục tiêu: gom phiếu theo tên mục tiêu, kèm thanh tiến độ done/tổng.
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

export function GoalsPage({ ctx }: { ctx: PortalV2Context }) {
  const groups = new Map<string, NonNullable<PortalV2Context['v4State']>['tasks']>();
  for (const t of ctx.v4State?.tasks ?? []) {
    const key = t.goal_title?.trim() || 'Chưa gắn mục tiêu';
    groups.set(key, [...(groups.get(key) ?? []), t]);
  }
  return (
    <div data-testid="goals-page" className="flex flex-col gap-4">
      <header className="flex items-center justify-between gap-2">
        <h1 className="text-lg font-semibold">Mục tiêu</h1>
        <Button type="button" size="sm" onClick={() => ctx.onNewIssue?.({ nguoiNhan: 'ceo', moSauDong: true })}>
          Giao mục tiêu 6 dòng
        </Button>
      </header>
      {groups.size === 0 ? (
        <p className="text-sm text-muted-foreground">Chưa có mục tiêu nào.</p>
      ) : (
        [...groups.entries()].map(([title, tasks], i) => {
          const done = tasks.filter((t) => t.status === 'done').length;
          const pct = tasks.length ? Math.round((done / tasks.length) * 100) : 0;
          return (
            <section
              key={title}
              data-testid={`goal-${i}`}
              className="flex flex-col gap-2 rounded-xl border p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold">{title}</h2>
                <span className="text-xs text-muted-foreground">
                  {done}/{tasks.length}
                </span>
              </div>
              <div
                role="progressbar"
                aria-valuenow={pct}
                aria-valuemin={0}
                aria-valuemax={100}
                className="h-1.5 overflow-hidden rounded-full bg-muted"
              >
                <div className="h-full bg-primary" style={{ width: `${pct}%` }} />
              </div>
              <ul className="flex flex-col gap-1">
                {tasks.map((t) => (
                  <li key={t.task_code}>
                    <button
                      type="button"
                      onClick={() => ctx.onOpenIssue?.(t.task_code)}
                      className="w-full truncate rounded px-2 py-1 text-left text-sm hover:bg-accent"
                    >
                      [{t.task_code}] {t.title}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          );
        })
      )}
    </div>
  );
}
