// Dự án: phiếu dự án và các phiếu con của nó.
import { formatTaskStatusMeta } from '@v2/lib/humanizeBusinessText.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

export function ProjectView({ ctx, taskCode }: { ctx: PortalV2Context; taskCode: string }) {
  const tasks = ctx.v4State?.tasks ?? [];
  const project = tasks.find((t) => t.task_code === taskCode) ?? null;
  const children = tasks.filter((t) => t.parent_task_code === taskCode);
  return (
    <div data-testid="project-view" className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <h1 className="text-lg font-semibold">
          {project ? `[${project.task_code}] ${project.title}` : `[${taskCode}]`}
        </h1>
        {project ? (
          <span className="text-xs text-muted-foreground">
            {formatTaskStatusMeta(project.status).label}
          </span>
        ) : (
          <span className="text-xs text-muted-foreground">Không tìm thấy phiếu dự án này.</span>
        )}
      </header>
      <section aria-label="Phiếu thuộc dự án" className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold">Phiếu thuộc dự án ({children.length})</h2>
        {children.length === 0 ? (
          <p className="text-sm text-muted-foreground">Dự án này chưa có phiếu con.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {children.map((t) => (
              <li key={t.task_code}>
                <button
                  type="button"
                  data-testid={`project-task-${t.task_code}`}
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
    </div>
  );
}
