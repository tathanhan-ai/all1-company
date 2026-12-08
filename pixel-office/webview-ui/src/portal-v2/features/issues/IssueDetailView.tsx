// typescript ~5.9 / src/portal-v2/features/issues/IssueDetailView.tsx / Đọc phiếu toàn trang ở cột giữa: bài, dòng thời gian chấm điểm và chat của phiếu
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { formatTaskStatusMeta } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import { useEffect, useState } from 'react';

import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { type ChatPage, issueThreadKey } from '../chat/chatApi.js';
import { ChatThreadView } from '../chat/ChatThreadView.js';
import { fetchTaskFiles, type TaskFiles } from '../tasks/taskFilesApi.js';
import { TaskFilesPanel } from '../tasks/TaskFilesPanel.js';

export interface IssueDetailViewProps {
  taskCode: string;
  task?: OfficeTaskItem | null;
  initialPage?: ChatPage | null;
  /** Test truyền sẵn; không truyền thì tự tải. */
  files?: TaskFiles | null;
}

export function IssueDetailView({ taskCode, task, initialPage, files }: IssueDetailViewProps) {
  const issue = initialPage?.issue ?? null;
  const [loaded, setLoaded] = useState<TaskFiles | null>(null);
  useEffect(() => {
    if (files !== undefined) return;
    const ctrl = new AbortController();
    setLoaded(null);
    fetchTaskFiles(taskCode, ctrl.signal)
      .then(setLoaded)
      .catch(() => undefined);
    return () => ctrl.abort();
  }, [taskCode, files]);
  const shownFiles = files !== undefined ? files : loaded;

  const title = task?.title ?? issue?.title ?? '';
  const status = task?.status ?? issue?.status ?? '';
  const meta = formatTaskStatusMeta(status);
  const draft = (task?.draft_output ?? issue?.draft_output ?? '').trim();
  const delegatedBy = task?.delegated_by ?? issue?.delegated_by ?? '';
  const assignee = task?.assignee_slug ?? issue?.assignee_slug ?? '';
  const selfCheck = issue?.self_check_passed;
  const reviews = issue?.peer_reviews ?? [];

  return (
    <div
      data-testid="issue-detail"
      className="flex h-[calc(100dvh-9rem)] min-h-96 flex-col overflow-hidden rounded-xl border bg-[#0b0b0d]"
    >
      <div className="min-h-0 flex-1 space-y-5 overflow-y-auto p-4">
        <header className="flex flex-wrap items-center gap-2">
          <h2 className="text-base font-semibold text-foreground">
            [{taskCode}] {title}
          </h2>
          <span
            data-testid="issue-status-chip"
            className={cn('rounded-full border px-2 py-0.5 text-xs', meta.toneClass)}
          >
            {meta.label}
          </span>
        </header>

        <section data-testid="issue-doc" className="space-y-3">
          {draft ? (
            <ExecutiveMarkdownReader markdown={draft} />
          ) : (
            <p className="text-sm text-muted-foreground">Phiếu chưa có bản nháp.</p>
          )}
          <TaskFilesPanel files={shownFiles} />
        </section>

        <section data-testid="issue-timeline" className="space-y-1.5 text-sm">
          <h3 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
            Dòng thời gian
          </h3>
          <p data-testid="issue-timeline-delegate">
            Giao việc: {delegatedBy || 'Chưa rõ'} → {assignee || 'Chưa rõ'}
          </p>
          <p data-testid="issue-timeline-selfcheck">
            Tự chấm:{' '}
            {selfCheck === null || selfCheck === undefined
              ? 'Chưa chấm'
              : selfCheck
                ? 'Đạt'
                : 'Chưa đạt'}
          </p>
          {reviews.map((r) => (
            <p key={r.review_round} data-testid={`issue-timeline-review-${r.review_round}`}>
              Chấm chéo vòng {r.review_round}: {r.reviewer_slug} · {r.total_score}/10 ·{' '}
              {r.passed ? 'Đạt' : 'Chưa đạt'}
            </p>
          ))}
        </section>
      </div>
      <ChatThreadView
        key={taskCode}
        threadKey={issueThreadKey(taskCode)}
        initialPage={initialPage}
        emptyHint="Chưa có tin nào trên phiếu này. Gõ ở khung bên dưới để nhờ nhân sự."
      />
    </div>
  );
}
