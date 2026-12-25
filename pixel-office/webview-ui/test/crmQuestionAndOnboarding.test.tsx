// typescript ~5.9 / pixel-office/webview-ui/test/crmQuestionAndOnboarding.test.tsx / vitest
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import { cauDaDong, mergeActivePendingQuestions } from '../src/crm/CrmAppShell.js';
import {
  BRAND_SURVEY_ROUNDS,
  buildBrandSurveySubmission,
  INDUSTRY_TEMPLATES,
  OnboardingWizard,
} from '../src/crm/questions/OnboardingWizard.js';
import {
  buildQuestionAnswersMap,
  createInitialQuestionSelections,
  QuestionPickerModal,
  selectQuestionOption,
  setQuestionOtherText,
} from '../src/crm/questions/QuestionPickerModal.js';
import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';

describe('QuestionPickerModal and OnboardingWizard', () => {
  const sampleBatch: VnPendingQuestionBatch = {
    question_id: 'q-batch-1',
    session_id: 'sess-cowork',
    role_slug: 'leader',
    role_title: '02. Trưởng Phòng Chiến Lược',
    status: 'pending',
    questions: [
      {
        question: 'Ngành hàng chính là gì?',
        header: 'Ngành hàng',
        options: [
          { label: 'Ăn uống F&B (Đề xuất)', description: 'Quán ăn, cà phê, trà sữa' },
          { label: 'Bán hàng Online', description: 'Shopee, TikTok Shop, Facebook' },
        ],
        multiSelect: false,
      },
      {
        question: 'Kênh bán ưu tiên?',
        header: 'Kênh bán',
        options: [
          { label: 'Facebook Ads', description: 'Chạy tin nhắn & chuyển đổi' },
          { label: 'TikTok Shop', description: 'Video ngắn gắn giỏ hàng' },
          { label: 'Zalo OA', description: 'Chăm sóc khách cũ' },
        ],
        multiSelect: true,
      },
    ],
  };

  it('builds exact NFC answers map for single, multi, and custom Other inputs', () => {
    let state = createInitialQuestionSelections(sampleBatch.questions);
    const nfdCustom = 'Cafe\u0301 Rang Xay Đa\u0300 La\u0323t';
    state = setQuestionOtherText(state, 0, nfdCustom);
    state = selectQuestionOption(state, 1, 'Facebook Ads', true);
    state = selectQuestionOption(state, 1, 'TikTok Shop', true);

    const answers = buildQuestionAnswersMap(sampleBatch.questions, state);
    expect(answers).toEqual({
      'Ngành hàng chính là gì?': nfdCustom.normalize('NFC'),
      'Kênh bán ưu tiên?': 'Facebook Ads, TikTok Shop',
    });
    expect(answers['Ngành hàng chính là gì?']).toBe('Café Rang Xay Đà Lạt');
  });

  it('renders numbered options, (Đề xuất) badge, Khác input, and Delegate/Submit controls', () => {
    const html = renderToStaticMarkup(
      <QuestionPickerModal
        questionBatch={sampleBatch}
        onSubmitAnswer={vi.fn()}
        onDelegateToClaude={vi.fn()}
        onClose={vi.fn()}
      />,
    );
    expect(html).toContain('Ngành hàng chính là gì?');
    expect(html).toContain('Đề xuất');
    expect(html).toContain('question-other-input-0');
    expect(html).toContain('question-submit-btn');
    expect(html).toContain('Trả lời trên Claude');
  });

  it('exposes 6 canonical industry templates, 6 brand survey rounds, and NFC payload builder', () => {
    expect(INDUSTRY_TEMPLATES).toHaveLength(6);
    expect(BRAND_SURVEY_ROUNDS).toHaveLength(6);

    const payload = buildBrandSurveySubmission({
      industryTemplate: 'an-uong',
      answersByField: {
        brand_name: 'Tra\u0300 O\u0302 Long Mô\u0323c',
        one_line_pitch: '',
      },
      enabledModules: ['sale-cskh', 'social'],
      approveWiki: true,
    });
    expect(payload.brand_name).toBe('Trà Ô Long Mộc');
    expect(payload.one_line_pitch).toBe('chưa có dữ liệu');
    expect(payload.enabled_modules).toEqual(['sale-cskh', 'social']);
    expect(payload.approve_wiki).toBe(true);

    const wizardHtml = renderToStaticMarkup(
      <OnboardingWizard onComplete={vi.fn()} onSkip={vi.fn()} />,
    );
    expect(wizardHtml).toContain('Thiết lập');
    expect(wizardHtml).toContain('Ăn uống');
  });

  it('suppresses stale polled questions once resolved over WebSocket or local submit', () => {
    const q2: VnPendingQuestionBatch = {
      ...sampleBatch,
      question_id: 'q-batch-2',
    };
    const merged = mergeActivePendingQuestions(
      [sampleBatch, q2],
      [q2],
      new Set(['q-batch-1']),
    );
    expect(merged.map((item) => item.question_id)).toEqual(['q-batch-2']);
  });

  it('chủ trả lời trong chat với CEO: thẻ đang mở trên trang tự mất ở lần hỏi máy chủ kế tiếp', () => {
    const trucTiep = [sampleBatch]; // thẻ tới qua kênh trực tiếp, câu hỏi đóng thẳng trong kho nên không có tin "resolved"
    expect(mergeActivePendingQuestions([], trucTiep, cauDaDong(new Set(), undefined, undefined))).toHaveLength(1);
    expect(mergeActivePendingQuestions([], trucTiep, cauDaDong(new Set(), new Set(), [sampleBatch.question_id]))).toHaveLength(0);
    expect([...cauDaDong(new Set(['a']), new Set(['b']), ['c'])]).toEqual(['a', 'b', 'c']);
  });
});
