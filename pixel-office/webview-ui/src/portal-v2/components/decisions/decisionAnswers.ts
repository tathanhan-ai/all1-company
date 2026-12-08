// Answers of a Claude `AskUserQuestion` batch picked on the web: what is chosen by default, when the batch is
// complete, and the text each answer becomes (the same shape Claude Desktop's own question box returns).
import type { VnPendingQuestionBatch } from '../../../hooks/useExtensionMessages.js';

/** Header the company hook gives the CEO's end-of-turn box copied to the web (office_hook.WRAP_UP_HEADER). */
export const WRAP_UP_HEADER = 'Bước tiếp';

/** Header the company hook gives a Claude Desktop permission dialog copied to the web (office_hook.PERMISSION_HEADER). */
export const PERMISSION_HEADER = 'Xin quyền';

export function isPermissionCard(batch: VnPendingQuestionBatch): boolean {
  return batch.questions.length === 1 && batch.questions[0].header === PERMISSION_HEADER;
}

/** Header of the first question when an MCP server's form is copied to the web (hooks/cho_chu.FORM_HEADER). */
export const FORM_HEADER = 'Biểu mẫu';

export function isFormCard(batch: VnPendingQuestionBatch): boolean {
  return batch.questions[0]?.header === FORM_HEADER;
}

/** A permission question reads "<who> xin chạy lệnh…" on its first line and the exact command after it. */
export function splitPermissionText(text: string): { title: string; detail: string } {
  const at = text.indexOf('\n');
  return at < 0 ? { title: text, detail: '' } : { title: text.slice(0, at), detail: text.slice(at + 1) };
}

/**
 * Single choice starts on the recommended (first) option; multi choice starts empty, like Claude Desktop.
 * A permission request starts empty too: "allow" is never one careless click away.
 */
export function initialSelections(batch: VnPendingQuestionBatch): Record<number, string[]> {
  const init: Record<number, string[]> = {};
  const permission = isPermissionCard(batch);
  batch.questions.forEach((q, idx) => {
    init[idx] = !permission && !q.multiSelect && q.options.length > 0 ? [q.options[0].label] : [];
  });
  return init;
}

export function toggleSelection(current: readonly string[], label: string, multi: boolean): string[] {
  if (!multi) return [label];
  return current.includes(label) ? current.filter((l) => l !== label) : [...current, label];
}

/** Several picks are joined with ", "; when a label itself has a comma, "; " keeps them apart. */
export function joinPicks(picks: readonly string[]): string {
  return picks.join(picks.some((p) => p.includes(',')) ? '; ' : ', ');
}

export function answerText(picks: readonly string[], note: string): string {
  const base = joinPicks(picks);
  const extra = note.trim();
  return extra ? (base ? `${base} — Ghi chú: ${extra}` : extra) : base;
}

/** Answers keyed by question text, as the hook hands them to Claude (`updatedInput.answers`). */
export function buildAnswers(
  batch: VnPendingQuestionBatch,
  picks: Record<number, readonly string[]>,
  notes: Record<number, string>,
): Record<string, string> {
  const answers: Record<string, string> = {};
  batch.questions.forEach((q, idx) => {
    const key = q.question || q.header || `q_${idx + 1}`;
    answers[key] = answerText(picks[idx] ?? [], notes[idx] ?? '');
  });
  return answers;
}

/** How many questions have a pick or a note; the batch is sent only when every one has. */
export function answeredCount(
  batch: VnPendingQuestionBatch,
  picks: Record<number, readonly string[]>,
  notes: Record<number, string>,
): number {
  return batch.questions.filter(
    (_q, idx) => (picks[idx]?.length ?? 0) > 0 || (notes[idx] ?? '').trim().length > 0,
  ).length;
}

export function isWrapUpBox(batch: VnPendingQuestionBatch): boolean {
  return batch.questions.length === 1 && batch.questions[0].header === WRAP_UP_HEADER;
}
