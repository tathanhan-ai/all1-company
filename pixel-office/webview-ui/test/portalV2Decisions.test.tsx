// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Decisions.test.tsx / vitest
// Owner answers on the web (2026-12-07): multi-choice questions, the phone sheet, the CEO's end-of-turn box, EXP.
import {
  answeredCount,
  buildAnswers,
  initialSelections,
  isFormCard,
  isPermissionCard,
  isWrapUpBox,
  joinPicks,
  splitPermissionText,
  toggleSelection,
} from '@v2/components/decisions/decisionAnswers.js';
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { DesktopWaitNotice } from '@v2/components/decisions/DesktopWaitBanner.js';
import {
  levelBadgeHint,
  levelTooltip,
  levelWaitsForOwner,
} from '@v2/components/org-chart/OrgChartCanvas.js';
import { TeamOpenNotice } from '@v2/components/org-chart/TeamOpenBanner.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import { daXongCauHoi } from '../src/crm/crmApi.js';
import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';
import type { TrustLevelProgress } from '../src/vn/vnOfficeDrawerHelpers.js';

const BATCH: VnPendingQuestionBatch = {
  question_id: 'q-645759fafe0f',
  session_id: 's',
  role_slug: 'ceo',
  role_title: 'CEO',
  status: 'pending',
  questions: [
    {
      question: 'Bài ghim nói "Sắp ra mắt". Xử lý sao?',
      header: 'Bài ghim',
      options: [{ label: 'Anh/chị tự sửa (Đề xuất)' }, { label: 'Giữ nguyên' }],
    },
    {
      question: 'Tính năng nào đang chạy thật?',
      header: 'Tính năng',
      multiSelect: true,
      options: [
        { label: 'Shopee, TikTok Shop' },
        { label: 'Instagram, Telegram' },
        { label: 'Tự xác nhận VietQR' },
      ],
    },
  ],
};

describe('Answering Claude questions on the web', () => {
  it('starts single choice on the recommended option and multi choice empty, like Claude Desktop', () => {
    expect(initialSelections(BATCH)).toEqual({ 0: ['Anh/chị tự sửa (Đề xuất)'], 1: [] });
    expect(toggleSelection(['A'], 'B', false)).toEqual(['B']);
    expect(toggleSelection(['A'], 'B', true)).toEqual(['A', 'B']);
    expect(toggleSelection(['A', 'B'], 'A', true)).toEqual(['B']);
  });

  it('sends multi-choice picks apart, even when a label holds a comma', () => {
    expect(joinPicks(['Fanpage', 'Zalo OA'])).toBe('Fanpage, Zalo OA');
    expect(joinPicks(['Shopee, TikTok Shop', 'Tự xác nhận VietQR'])).toBe(
      'Shopee, TikTok Shop; Tự xác nhận VietQR',
    );
    const picks = { 0: ['Giữ nguyên'], 1: ['Shopee, TikTok Shop', 'Tự xác nhận VietQR'] };
    expect(buildAnswers(BATCH, picks, { 0: 'gỡ trong tuần' })).toEqual({
      'Bài ghim nói "Sắp ra mắt". Xử lý sao?': 'Giữ nguyên — Ghi chú: gỡ trong tuần',
      'Tính năng nào đang chạy thật?': 'Shopee, TikTok Shop; Tự xác nhận VietQR',
    });
  });

  it('sends only when every question has a pick or a note', () => {
    expect(answeredCount(BATCH, initialSelections(BATCH), {})).toBe(1);
    expect(answeredCount(BATCH, initialSelections(BATCH), { 1: 'chưa rõ' })).toBe(2);
    const html = renderToStaticMarkup(
      <DecisionResolverCard batch={BATCH} onSubmit={() => {}} onDelegateToClaude={() => {}} />,
    );
    expect(html).toContain('Câu 2/2');
    expect(html).toContain('Chọn được nhiều');
    expect(html).toContain('role="checkbox"');
    expect(html).toContain('role="radio"');
    expect(html).toContain('Đã trả lời 1/2');
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*data-testid="v2-submit-question-answer"/);
  });

  it('keeps the card, and says so, when the answer did not reach the server', () => {
    expect(daXongCauHoi({ ok: true, status: 200 })).toBe(true);
    expect(daXongCauHoi({ ok: false, status: 404 })).toBe(true);
    expect(daXongCauHoi({ ok: false, status: 409 })).toBe(true); // vừa trả lời trên Telegram
    expect(daXongCauHoi({ ok: false, status: 0 })).toBe(false);
    expect(daXongCauHoi({ ok: false, status: 503 })).toBe(false);
    const the = (guiHong: boolean) =>
      renderToStaticMarkup(
        <DecisionResolverCard batch={BATCH} guiHong={guiHong} onSubmit={() => {}} onDelegateToClaude={() => {}} />,
      );
    expect(the(true)).toContain('Chưa gửi được câu trả lời');
    expect(the(false)).not.toContain('Chưa gửi được câu trả lời');
  });

  it('keeps the send button outside the scrolling questions (phones)', () => {
    const html = renderToStaticMarkup(
      <DecisionResolverCard
        batch={BATCH}
        className="max-h-[84dvh]"
        onSubmit={() => {}}
        onDelegateToClaude={() => {}}
      />,
    );
    const questionsAt = html.indexOf('data-testid="v2-decision-questions"');
    const scrollEnd = html.indexOf('data-testid="v2-question-progress"');
    expect(html).toContain('max-h-[84dvh]');
    expect(html).toMatch(/class="[^"]*overflow-y-auto[^"]*"[^>]*data-testid="v2-decision-questions"/);
    expect(questionsAt).toBeGreaterThan(0);
    expect(scrollEnd).toBeGreaterThan(questionsAt);
  });

  it("shows the CEO's end-of-turn box and says how a late answer travels", () => {
    const box: VnPendingQuestionBatch = {
      ...BATCH,
      cach_nhan: 'truc_ban',
      status: 'cho_web',
      questions: [
        {
          question: 'Phiếu 261207-02 đang ở Nghiên cứu. Giao mục tiêu Fanpage cho đội ngay?',
          header: 'Bước tiếp',
          options: [{ label: 'Giao mục tiêu ngay' }, { label: 'Chưa, để sau' }],
        },
      ],
    };
    expect(isWrapUpBox(box)).toBe(true);
    expect(isWrapUpBox(BATCH)).toBe(false);
    const html = renderToStaticMarkup(
      <DecisionResolverCard batch={box} onSubmit={() => {}} onDelegateToClaude={() => {}} />,
    );
    expect(html).toContain('Hỏi bước tiếp');
    expect(html).toContain('tới CEO như một lệnh mới');
    expect(html).not.toMatch(/disabled=""[^>]*data-testid="v2-submit-question-answer"/);
  });

  it('shows a Claude Desktop permission request with the exact command and nothing chosen', () => {
    const permission: VnPendingQuestionBatch = {
      ...BATCH,
      questions: [
        {
          question:
            'CEO xin chạy lệnh trên máy: bat vai san-xuat\nai-office --workspace "C:\\CongTyAI\\all1" enable-role san-xuat --model sonnet',
          header: 'Xin quyền',
          options: [{ label: 'Cho phép một lần' }, { label: 'Từ chối' }],
        },
      ],
    };
    expect(isPermissionCard(permission)).toBe(true);
    expect(initialSelections(permission)).toEqual({ 0: [] }); // "allow" is never preselected
    expect(splitPermissionText(permission.questions[0].question).title).toBe(
      'CEO xin chạy lệnh trên máy: bat vai san-xuat',
    );
    const html = renderToStaticMarkup(
      <DecisionResolverCard
        batch={permission}
        onSubmit={() => {}}
        onDelegateToClaude={() => {}}
        onAnswerInDesktop={() => {}}
      />,
    );
    expect(html).toContain('Claude Desktop xin quyền');
    expect(html).toMatch(/data-testid="v2-permission-detail"[^>]*>ai-office --workspace/);
    expect(html).toContain('Duyệt trong Claude Desktop');
    expect(html).not.toContain('Giao quyền Claude tự quyết');
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*data-testid="v2-submit-question-answer"/);
  });

  it('shows an MCP form with "answer in Claude Desktop" instead of "Claude decides"', () => {
    const form: VnPendingQuestionBatch = {
      ...BATCH,
      questions: [
        {
          question: 'Máy chủ all1-crm xin thông tin: Chọn kênh',
          header: 'Biểu mẫu',
          options: [{ label: 'Gửi thông tin' }, { label: 'Từ chối' }],
        },
        { question: 'Kênh', header: 'kenh', options: [{ label: 'Fanpage' }, { label: 'TikTok' }] },
      ],
    };
    expect(isFormCard(form)).toBe(true);
    const html = renderToStaticMarkup(
      <DecisionResolverCard
        batch={form}
        onSubmit={() => {}}
        onDelegateToClaude={() => {}}
        onAnswerInDesktop={() => {}}
      />,
    );
    expect(html).toContain('Biểu mẫu cần điền');
    expect(html).toContain('Trả lời trong Claude Desktop');
    expect(html).not.toContain('Giao quyền Claude tự quyết');
  });

  it('lists what still waits inside Claude Desktop, with a link to the chat', () => {
    expect(renderToStaticMarkup(<DesktopWaitNotice items={[]} />)).toBe('');
    const html = renderToStaticMarkup(
      <DesktopWaitNotice
        items={[
          {
            session_id: 's1',
            loai: 'elicitation_url_dialog',
            loai_ten: 'Đăng nhập qua trình duyệt',
            tieu_de: '',
            noi_dung: 'Đăng nhập Zalo OA',
            luc: '2026-12-07T02:40:00Z',
            vai: 'sale-cskh',
            ten: 'Sale',
            local_id: 'local_x',
            link: 'claude://claude.ai/epitaxy/local_x',
          },
        ]}
      />,
    );
    expect(html).toContain('Claude Desktop đang chờ bạn ở máy (1)');
    expect(html).toContain('Sale');
    expect(html).toContain('Đăng nhập qua trình duyệt');
    expect(html).toContain('href="claude://claude.ai/epitaxy/local_x"');
  });

  it('stacks the "Mở đội ngay" banner on phones instead of squeezing the text', () => {
    const html = renderToStaticMarkup(
      <TeamOpenNotice
        status={{
          doi_da_duyet: true,
          phong: [],
          con_thieu: ['Phòng Kinh doanh'],
          cho_mo_doi: true,
          nut: 'Mở đội ngay',
          ceo_local_id: 'local_x',
          ceo_link: 'claude://claude.ai/epitaxy/local_x',
        }}
      />,
    );
    expect(html).toContain('flex-col');
    expect(html).toContain('md:flex-row');
  });
});

describe('EXP toward the next level', () => {
  const p = (partial: Partial<TrustLevelProgress>): TrustLevelProgress => ({
    cap: 1,
    toi: 2,
    exp: 2,
    chuoi_dat: 2,
    ngay_sach: 0,
    ty_le: 0.667,
    du_dieu_kien: false,
    chu_duyet: false,
    dieu_kien: '3 phiếu đạt chuẩn (chấm chéo từ 8/10)',
    nhan: '2/3 EXP',
    ...partial,
  });

  it('reads the count, the rule and who decides', () => {
    expect(levelBadgeHint(p({}))).toBe('2/3');
    expect(levelBadgeHint(p({ nhan: '6/6 EXP · liền 1/3' }))).toBe('6/6');
    expect(levelBadgeHint(p({ toi: null }))).toBe('');
    expect(levelTooltip(p({}))).toContain('EXP lên Lv.2: 2/3 EXP');
    expect(levelTooltip(p({}))).toContain('1 EXP = 1 phiếu được chấm chéo từ 8/10');
    const waiting = p({ cap: 3, toi: 4, du_dieu_kien: true, chu_duyet: true, nhan: 'liền 10/10' });
    expect(levelWaitsForOwner(waiting)).toBe(true);
    expect(levelTooltip(waiting)).toContain('chờ chủ duyệt');
  });
});
