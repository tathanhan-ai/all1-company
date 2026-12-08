// typescript ~5.9 / src/portal-v2/features/issues/issueTimeline.ts / Các dòng của dòng thời gian phiếu (thuần, để test)
import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import type { IssueMeta } from '../chat/chatApi.js';

export interface TimelineRow {
  testId: string;
  text: string;
}

export function issueTimeline(
  task: OfficeTaskItem | null | undefined,
  issue: IssueMeta | null | undefined,
): TimelineRow[] {
  const delegatedBy = task?.delegated_by ?? issue?.delegated_by ?? '';
  const assignee = task?.assignee_slug ?? issue?.assignee_slug ?? '';
  const selfCheck = issue?.self_check_passed;
  const rows: TimelineRow[] = [
    {
      testId: 'issue-timeline-delegate',
      text: `Giao việc: ${delegatedBy || 'Chưa rõ'} → ${assignee || 'Chưa rõ'}`,
    },
    {
      testId: 'issue-timeline-selfcheck',
      text: `Tự chấm: ${
        selfCheck === null || selfCheck === undefined ? 'Chưa chấm' : selfCheck ? 'Đạt' : 'Chưa đạt'
      }`,
    },
  ];
  for (const r of issue?.peer_reviews ?? []) {
    rows.push({
      testId: `issue-timeline-review-${r.review_round}`,
      text: `Chấm chéo vòng ${r.review_round}: ${r.reviewer_slug} · ${r.total_score}/10 · ${
        r.passed ? 'Đạt' : 'Chưa đạt'
      }`,
    });
  }
  return rows;
}
