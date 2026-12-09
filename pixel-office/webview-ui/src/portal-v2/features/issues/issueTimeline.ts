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
  // Hai lần chấm cùng một vòng: lần đầu giữ `issue-timeline-review-<vòng>`, các lần sau thêm `-<chỉ số>` (khóa React duy nhất).
  const seenRounds = new Set<string>();
  (issue?.peer_reviews ?? []).forEach((r, i) => {
    const base = `issue-timeline-review-${r.review_round}`;
    const testId = seenRounds.has(base) ? `${base}-${i}` : base;
    seenRounds.add(base);
    rows.push({
      testId,
      text: `Chấm chéo vòng ${r.review_round}: ${r.reviewer_slug} · ${r.total_score}/10 · ${
        r.passed ? 'Đạt' : 'Chưa đạt'
      }`,
    });
  });
  return rows;
}
