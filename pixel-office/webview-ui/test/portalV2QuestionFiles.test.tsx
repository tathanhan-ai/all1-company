// typescript ~5.9 / pixel-office/webview-ui/test/portalV2QuestionFiles.test.tsx / vitest
// (1) The pictures the CEO sent before asking show on the web card too. (2) "Quá tải" counts only the role's own
// desk: all1 (2026-12-07) showed "Sản xuất video · Quá tải (7 việc)" while every ticket waited on someone else.
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { buildOrgTreeFromRoster, workloadTooltip } from '@v2/components/org-chart/orgChartLayout.js';
import { TaskFilesPanel } from '@v2/features/tasks/TaskFilesPanel.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';
import type { OfficeTaskItem, RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

describe('Files sent with a question', () => {
  const batch: VnPendingQuestionBatch = {
    question_id: 'q-45e2b1c74afa',
    session_id: 'sid-ceo',
    role_slug: 'ceo',
    role_title: 'CEO',
    status: 'pending',
    loi_kem: 'Hình 1–3 bản v4 của video ND-01',
    tep_kem: [
      { ten: 'hinh-1.png', loai: 'hinh', url: '/api/v4/questions/q-45e2b1c74afa/tep/0' },
      { ten: 'hinh-2.png', loai: 'hinh', url: '/api/v4/questions/q-45e2b1c74afa/tep/1' },
      { ten: 'final.mp4', loai: 'video', url: '/api/v4/questions/q-45e2b1c74afa/tep/2' },
      { ten: 'giong.mp3', loai: 'am_thanh', url: '/api/v4/questions/q-45e2b1c74afa/tep/3' },
      { ten: 'kich-ban.md', loai: 'khac', duong_dan: 'thanh-pham/kich-ban.md' },
    ],
    questions: [
      {
        question: 'Anh/chị ưng phong cách này không?',
        header: 'Hình v4',
        options: [{ label: 'Ưng, làm tiếp' }, { label: 'Chưa ưng' }],
      },
    ],
  };

  it('shows the pictures, the video and the voice above the question', () => {
    const html = renderToStaticMarkup(
      <DecisionResolverCard batch={batch} onSubmit={() => {}} onDelegateToClaude={() => {}} />,
    );
    expect(html).toContain('data-testid="v2-question-files"');
    expect(html).toContain('Tệp gửi kèm (5)');
    expect(html).toContain('Hình 1–3 bản v4 của video ND-01');
    expect(html).toContain('src="/api/v4/questions/q-45e2b1c74afa/tep/0"');
    expect(html).toContain('src="/api/v4/questions/q-45e2b1c74afa/tep/1"');
    expect(html.match(/data-testid="v2-question-file-picture"/g)).toHaveLength(2);
    expect(html).toMatch(/<video[^>]*playsinline=""/i);
    expect(html).toContain('data-testid="v2-question-file-audio"');
    expect(html).toContain('kich-ban.md (mở trong Claude Desktop)');
    // the files come before the question, so the owner looks first and then answers
    expect(html.indexOf('v2-question-files')).toBeLessThan(html.indexOf('Anh/chị ưng phong cách này không?'));
  });

  it('a question without files has no files block', () => {
    const html = renderToStaticMarkup(
      <DecisionResolverCard
        batch={{ ...batch, tep_kem: [], loi_kem: '' }}
        onSubmit={() => {}}
        onDelegateToClaude={() => {}}
      />,
    );
    expect(html).not.toContain('v2-question-files');
  });
});

describe('A ticket shows what it produced', () => {
  it('plays the video, shows the pictures, links the notes, folds the working files', () => {
    const html = renderToStaticMarkup(
      <TaskFilesPanel
        files={{
          thu_muc: 'thanh-pham/261207-14j/',
          noi_dung: '# 261207-14j',
          ket_qua: [
            { ten: 'final-v3.mp4', loai: 'video', duong_dan: 'thanh-pham/261207-14d/final-v3.mp4', url: '/api/v5/phieu/tep?duong=a' },
            { ten: 'final-v2.mp4', loai: 'video', duong_dan: 'thanh-pham/261207-14d/final-v2.mp4', url: '/api/v5/phieu/tep?duong=b' },
            { ten: 'hinh-2.png', loai: 'hinh', duong_dan: 'thanh-pham/261207-14j/hinh/hinh-2.png', url: '/api/v5/phieu/tep?duong=c' },
            { ten: 'nghiem-thu-v3.md', loai: 'van_ban', duong_dan: 'thanh-pham/261207-14d/nghiem-thu-v3.md', url: '/api/v5/phieu/tep?duong=d' },
            { ten: 'hinh-2.svg', loai: 'khac', duong_dan: 'thanh-pham/261207-14j/hinh/hinh-2.svg' },
          ],
          lam_viec: [{ ten: 'goc.png', loai: 'hinh', duong_dan: 'thanh-pham/261207-14j/du-an/goc.png', url: '/api/v5/phieu/tep?duong=e' }],
        }}
      />,
    );
    expect(html).toContain('Kết quả của phiếu (5)');
    expect(html.match(/<video/g)).toHaveLength(1); // one player, the other video is a choice
    expect(html).toContain('src="/api/v5/phieu/tep?duong=a"');
    expect(html).toContain('aria-selected="false"');
    expect(html).toContain('src="/api/v5/phieu/tep?duong=c"');
    expect(html).toContain('href="/api/v5/phieu/tep?duong=d"');
    expect(html).toContain('hinh-2.svg (mở trong Claude Desktop)');
    expect(html).toContain('<details');
    expect(html).toContain('Tệp làm việc (1)');
  });

  it('says so when nothing is there yet', () => {
    expect(renderToStaticMarkup(<TaskFilesPanel files={null} />)).toContain('Đang tìm kết quả');
    expect(
      renderToStaticMarkup(
        <TaskFilesPanel files={{ ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }} />,
      ),
    ).toContain('Chưa có tệp kết quả');
  });
});

describe('Workload on the org chart', () => {
  const roster = [
    { slug: 'ceo', display_name: '01. CEO', department_name: 'Ban Điều Hành', is_department_head: true, active: true },
    { slug: 'media', display_name: '05. Thiết Kế & Media', department_name: 'Hình ảnh & Video', is_department_head: true, active: true },
    { slug: 'san-xuat', display_name: '16. Sản Xuất Video (MP4)', department_name: 'Hình ảnh & Video', is_department_head: false, active: true },
  ] as unknown as RosterRoleItem[];
  const t = (code: string, status: string, extra: Partial<OfficeTaskItem> = {}) =>
    ({
      task_code: code,
      goal_title: 'Video',
      title: code,
      assignee_slug: 'san-xuat',
      reviewer_slug: 'media',
      status,
      ticket_type: 'con',
      parent_task_code: '261207-14',
      ...extra,
    }) as OfficeTaskItem;
  // all1's tickets of 2026-12-07 03:50
  const tasks = [
    t('261207-14', 'in_progress', { assignee_slug: 'media', reviewer_slug: 'leader', ticket_type: 'phong', parent_task_code: null }),
    t('261207-14a', 'blocked'),
    t('261207-14b', 'review', { review_score: null }),
    t('261207-14c', 'review', { review_score: null }),
    t('261207-14d', 'blocked', { depends_on_code: '261207-14b' }),
    t('261207-14e', 'review', { review_score: 8 }),
    t('261207-14f', 'review', { review_score: 9 }),
    t('261207-14g', 'not_started', { depends_on_code: '261207-14f' }),
    t('261207-14h', 'not_started', { depends_on_code: '261207-14e' }),
    t('261207-14i', 'review', { review_score: 9 }),
    t('261207-14j', 'review', { review_score: 8 }),
  ];

  it('a role whose tickets all wait on others is not overloaded', () => {
    const media = buildOrgTreeFromRoster(roster, [], tasks)[0]!.reports.find((n) => n.meta.slug === 'media')!;
    const sx = media.reports.find((n) => n.meta.slug === 'san-xuat')!;
    expect(sx.meta.activeTaskCount).toBe(0);
    expect(sx.meta.wipOverloaded).toBe(false);
    expect(sx.meta.waitingReviewCount).toBe(6);
    expect(sx.meta.blockedTaskCount).toBe(2);
    expect(sx.meta.queuedTaskCount).toBe(2);
    expect(media.meta.toReviewCount).toBe(2); // 14b and 14c are not scored yet: the queue is at Media
    expect(media.meta.coordTaskCount).toBe(1);
    expect(workloadTooltip(sx.meta)).toContain('Đã nộp, chờ chấm/duyệt: 6');
    expect(workloadTooltip(sx.meta)).toContain('Kẹt, chờ người khác: 2');
  });

  it('three tickets on the role\'s own desk still read as overloaded', () => {
    const busy = [t('A', 'in_progress'), t('B', 'needs_revision'), t('C', 'working')];
    const sx = buildOrgTreeFromRoster(roster, [], busy)[0]!.reports[0]!.reports[0]!;
    expect(sx.meta.slug).toBe('san-xuat');
    expect(sx.meta.activeTaskCount).toBe(3);
    expect(sx.meta.wipOverloaded).toBe(true);
  });
});
