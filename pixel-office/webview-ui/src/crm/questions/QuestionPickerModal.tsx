// typescript ~5.9 / pixel-office/webview-ui/src/crm/questions/QuestionPickerModal.tsx / Cowork-style Question Picker
/* eslint-disable react-refresh/only-export-components */
import { useEffect, useState } from 'react';

import type {
  VnPendingQuestionBatch,
  VnQuestionItem,
} from '../../hooks/useExtensionMessages.js';
import { normalizeNfc } from '../crmApi.js';

export interface QuestionItemSelection {
  selectedLabels: string[];
  useOther: boolean;
  otherText: string;
}

export function createInitialQuestionSelections(
  questions: readonly VnQuestionItem[],
): QuestionItemSelection[] {
  return questions.map((q) => {
    const firstRecommended = q.options.find((opt) =>
      opt.label.toLowerCase().includes('đề xuất'),
    );
    const defaultLabel = firstRecommended?.label ?? q.options[0]?.label ?? '';
    return {
      selectedLabels: !q.multiSelect && defaultLabel ? [normalizeNfc(defaultLabel)] : [],
      useOther: false,
      otherText: '',
    };
  });
}

export function selectQuestionOption(
  prev: readonly QuestionItemSelection[],
  questionIndex: number,
  rawLabel: string,
  multiSelect = false,
): QuestionItemSelection[] {
  const cleanLabel = normalizeNfc(rawLabel).trim();
  return prev.map((entry, idx) => {
    if (idx !== questionIndex) return entry;
    if (!multiSelect) {
      return {
        selectedLabels: [cleanLabel],
        useOther: false,
        otherText: entry.otherText,
      };
    }
    const exists = entry.selectedLabels.includes(cleanLabel);
    const nextLabels = exists
      ? entry.selectedLabels.filter((item) => item !== cleanLabel)
      : [...entry.selectedLabels, cleanLabel];
    return {
      ...entry,
      selectedLabels: nextLabels,
    };
  });
}

export function setQuestionOtherText(
  prev: readonly QuestionItemSelection[],
  questionIndex: number,
  rawText: string,
): QuestionItemSelection[] {
  const cleanText = normalizeNfc(rawText);
  return prev.map((entry, idx) => {
    if (idx !== questionIndex) return entry;
    return {
      ...entry,
      useOther: cleanText.trim().length > 0,
      otherText: cleanText,
    };
  });
}

export function buildQuestionAnswersMap(
  questions: readonly VnQuestionItem[],
  selections: readonly QuestionItemSelection[],
): Record<string, string> {
  const out: Record<string, string> = {};
  questions.forEach((q, idx) => {
    const key = normalizeNfc(q.question).trim();
    if (!key) return;
    const sel = selections[idx];
    if (!sel) {
      out[key] = '';
      return;
    }
    const trimmedOther = normalizeNfc(sel.otherText).trim();
    if (sel.useOther && trimmedOther) {
      if (q.multiSelect && sel.selectedLabels.length > 0) {
        out[key] = [...sel.selectedLabels.map(normalizeNfc), trimmedOther].join(', ');
      } else {
        out[key] = trimmedOther;
      }
      return;
    }
    out[key] = sel.selectedLabels.map((lbl) => normalizeNfc(lbl).trim()).filter(Boolean).join(', ');
  });
  return out;
}

export interface QuestionPickerModalProps {
  questionBatch: VnPendingQuestionBatch;
  submitting?: boolean;
  onSubmitAnswer: (
    questionId: string,
    action: 'answer' | 'delegate_to_claude' | 'claude_tu_quyet' | 'skip',
    answers: Record<string, string>,
  ) => void;
  onDelegateToClaude: (questionId: string) => void;
  onClose?: () => void;
}

export function QuestionPickerModal({
  questionBatch,
  submitting = false,
  onSubmitAnswer,
  onDelegateToClaude,
  onClose,
}: QuestionPickerModalProps) {
  const [selections, setSelections] = useState<QuestionItemSelection[]>(() =>
    createInitialQuestionSelections(questionBatch.questions),
  );

  useEffect(() => {
    setSelections(createInitialQuestionSelections(questionBatch.questions));
  }, [questionBatch.question_id, questionBatch.questions]);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const onKeyDown = (ev: KeyboardEvent) => {
      const target = ev.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return;
      if (questionBatch.questions.length === 1) {
        const q0 = questionBatch.questions[0];
        const num = Number.parseInt(ev.key, 10);
        if (Number.isInteger(num) && num >= 1 && num <= q0.options.length) {
          ev.preventDefault();
          const picked = q0.options[num - 1];
          if (picked) {
            setSelections((prev) =>
              selectQuestionOption(prev, 0, picked.label, Boolean(q0.multiSelect)),
            );
          }
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [questionBatch]);

  const handleSubmit = () => {
    const answers = buildQuestionAnswersMap(questionBatch.questions, selections);
    onSubmitAnswer(questionBatch.question_id, 'answer', answers);
  };

  return (
    <div className="crm-modal-backdrop" data-testid="question-picker-modal">
      <div className="crm-picker-dialog" role="dialog" aria-modal="true">
        <div className="crm-card-header">
          <div>
            <span className="crm-badge" data-tone="primary">
              Claude Desktop App · {questionBatch.role_title || questionBatch.role_slug}
            </span>
            <h3 className="crm-page-title" style={{ marginTop: 8, marginBottom: 0 }}>
              Nhân sự AI đang xin ý kiến chủ doanh nghiệp
            </h3>
          </div>
          {onClose ? (
            <button type="button" className="crm-btn crm-btn-sm" onClick={onClose}>
              Thu nhỏ
            </button>
          ) : null}
        </div>

        {questionBatch.questions.map((q, qIdx) => {
          const sel = selections[qIdx] ?? { selectedLabels: [], useOther: false, otherText: '' };
          const otherOptionNum = q.options.length + 1;
          return (
            <div key={`${questionBatch.question_id}-${qIdx}`} style={{ marginBottom: 18 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
                {q.header ? (
                  <span className="crm-badge" data-tone="warning">
                    {q.header}
                  </span>
                ) : null}
                <strong style={{ fontSize: 15 }}>{q.question}</strong>
                {q.multiSelect ? (
                  <span className="crm-badge">Chọn nhiều</span>
                ) : null}
              </div>

              {q.options.map((opt, optIdx) => {
                const isSelected = !sel.useOther
                  ? sel.selectedLabels.includes(normalizeNfc(opt.label).trim())
                  : Boolean(q.multiSelect && sel.selectedLabels.includes(normalizeNfc(opt.label).trim()));
                const isRecommended = opt.label.toLowerCase().includes('đề xuất');
                return (
                  <button
                    key={`${optIdx}-${opt.label}`}
                    type="button"
                    className="crm-option-row"
                    data-selected={isSelected ? 'true' : 'false'}
                    data-testid={`question-option-${qIdx}-${optIdx}`}
                    onClick={() =>
                      setSelections((prev) =>
                        selectQuestionOption(prev, qIdx, opt.label, Boolean(q.multiSelect)),
                      )
                    }
                  >
                    <span className="crm-option-num">{optIdx + 1}</span>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span>{opt.label}</span>
                        {isRecommended ? (
                          <span className="crm-badge" data-tone="success">
                            Đề xuất
                          </span>
                        ) : null}
                      </div>
                      {opt.description ? (
                        <div style={{ fontSize: 12.5, opacity: 0.78, marginTop: 2 }}>
                          {opt.description}
                        </div>
                      ) : null}
                    </div>
                  </button>
                );
              })}

              <div
                className="crm-option-row"
                data-selected={sel.useOther ? 'true' : 'false'}
                style={{ cursor: 'default' }}
              >
                <span className="crm-option-num">{otherOptionNum}</span>
                <div style={{ flex: 1 }}>
                  <input
                    type="text"
                    className="crm-input"
                    data-testid={`question-other-input-${qIdx}`}
                    placeholder="Khác (nhập câu trả lời riêng của bạn...)"
                    value={sel.otherText}
                    onChange={(ev) =>
                      setSelections((prev) => setQuestionOtherText(prev, qIdx, ev.target.value))
                    }
                  />
                </div>
              </div>
            </div>
          );
        })}

        <div className="crm-picker-footer">
          <button
            type="button"
            className="crm-btn"
            disabled={submitting}
            data-testid="question-delegate-btn"
            onClick={() => onDelegateToClaude(questionBatch.question_id)}
          >
            Trả lời trên Claude
          </button>
          <div style={{ display: 'flex', gap: 8 }}>
            <button
              type="button"
              className="crm-btn"
              disabled={submitting}
              onClick={() => onSubmitAnswer(questionBatch.question_id, 'skip', {})}
            >
              Bỏ qua
            </button>
            <button
              type="button"
              className="crm-btn"
              data-variant="primary"
              disabled={submitting}
              data-testid="question-submit-btn"
              onClick={handleSubmit}
            >
              {submitting ? 'Đang gửi...' : 'Gửi trả lời ↵'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
