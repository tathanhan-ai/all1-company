// typescript ~5.9 / src/portal-v2/components/decisions/DecisionResolverCard.tsx / Adapted from paperclipai/paperclip (MIT)
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card } from '@v2/components/ui/card.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { formatRoleDisplayName } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import { Bot, Check, Loader2, Monitor, Send, Sparkles } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import type { VnPendingQuestionBatch } from '../../../hooks/useExtensionMessages.js';
import {
  answeredCount,
  buildAnswers,
  initialSelections,
  isFormCard,
  isPermissionCard,
  isWrapUpBox,
  splitPermissionText,
  toggleSelection,
} from './decisionAnswers.js';
import { QuestionAttachments } from './QuestionAttachments.js';

export interface DecisionResolverCardProps {
  batch: VnPendingQuestionBatch;
  busy?: boolean;
  /** Lần gửi vừa rồi không tới máy chủ: thẻ ở lại, lựa chọn còn nguyên, chủ bấm gửi lại. */
  guiHong?: boolean;
  /** Extra classes for the card; in a modal, cap its height so the questions scroll and the buttons stay. */
  className?: string;
  onSubmit: (questionId: string, answers: Record<string, string>) => void;
  onDelegateToClaude: (questionId: string) => void;
  /** Permission requests: leave the answer to Claude Desktop's own dialog (the owner is at the machine). */
  onAnswerInDesktop?: (questionId: string) => void;
  onMinimize?: () => void;
}

/**
 * Paperclip "Needs You / Make a Choice" card adapted for Claude Cowork `PreToolUse(AskUserQuestion)`.
 * Header and buttons stay put; only the questions scroll, so the send button is always on screen (phones too).
 */
export function DecisionResolverCard({
  batch,
  busy = false,
  guiHong = false,
  className,
  onSubmit,
  onDelegateToClaude,
  onAnswerInDesktop,
  onMinimize,
}: DecisionResolverCardProps) {
  const [selectedByIdx, setSelectedByIdx] = useState<Record<number, string[]>>(() =>
    initialSelections(batch),
  );
  const [customNotes, setCustomNotes] = useState<Record<number, string>>({});
  const rootRef = useRef<HTMLDivElement | null>(null);
  const total = batch.questions.length;

  // A new question starts at its top: a phone that scrolled the sheet to show the keyboard (or the previous
  // question's last field) would otherwise hide the header of the next one.
  useEffect(() => {
    const sheet = rootRef.current?.closest('[data-slot="drawer-content"], [data-slot="dialog-content"]');
    if (sheet instanceof HTMLElement) sheet.scrollTop = 0;
  }, [batch.question_id]);
  const done = answeredCount(batch, selectedByIdx, customNotes);
  const complete = done === total;
  const viaDuty = batch.cach_nhan === 'truc_ban';
  // Another chat of the team asked: the CEO carries the answer there (and clarifies when needed).
  const viaCeo = viaDuty && Boolean(batch.role_slug) && batch.role_slug !== 'ceo';
  const wrapUp = isWrapUpBox(batch);
  const permission = isPermissionCard(batch);
  const form = isFormCard(batch);
  // Claude Desktop's own dialogs copied to the web: "Claude decides" makes no sense, "answer in the app" does.
  const appDialog = permission || form;

  const toggleChoice = (qIdx: number, label: string, multiSelect?: boolean) => {
    setSelectedByIdx((prev) => ({
      ...prev,
      [qIdx]: toggleSelection(prev[qIdx] ?? [], label, Boolean(multiSelect)),
    }));
  };

  return (
    <Card
      ref={rootRef}
      className={cn('flex min-h-0 flex-col gap-0 border-primary/30 bg-card p-0 shadow-sm', className)}
      data-decision-state="pending"
      data-testid="v2-decision-resolver-card"
    >
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-4 pt-4 pb-3 sm:px-5">
        <div className="flex min-w-0 items-center gap-2">
          <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
            <Bot className="size-4" />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="text-sm font-semibold text-foreground">
                {batch.role_title || formatRoleDisplayName(batch.role_slug)}
              </span>
              <Badge
                variant={permission ? 'destructive' : 'default'}
                className="text-[11px]"
                data-testid={permission ? 'v2-permission-badge' : undefined}
              >
                {permission
                  ? 'Claude Desktop xin quyền'
                  : form
                    ? 'Biểu mẫu cần điền'
                    : wrapUp
                      ? 'Hỏi bước tiếp'
                      : 'Xin ý kiến Chủ doanh nghiệp'}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground">
              {permission
                ? 'Claude Desktop đang chờ bạn cho phép việc dưới đây; đọc kỹ rồi chọn'
                : form
                  ? 'Một máy chủ MCP xin thông tin; ô không có lựa chọn thì gõ vào ô ghi chú'
                  : viaCeo
                    ? 'Đoạn chat này hỏi bạn; CEO chuyển câu trả lời tới đoạn chat và làm rõ nếu cần'
                    : viaDuty
                  ? 'CEO đã chuyển sang việc khác; câu trả lời của bạn tới CEO như một lệnh mới'
                  : 'Nhân sự AI đang tạm dừng bước này để chờ bạn chọn phương án'}
              {' · '}Mã: {batch.question_id}
            </p>
          </div>
        </div>
        {onMinimize ? (
          <Button type="button" variant="ghost" size="sm" onClick={onMinimize}>
            Thu gọn
          </Button>
        ) : null}
      </div>

      <div
        className="min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain px-4 py-4 sm:px-5"
        data-testid="v2-decision-questions"
      >
        {batch.tep_kem && batch.tep_kem.length > 0 ? (
          <QuestionAttachments files={batch.tep_kem} caption={batch.loi_kem} />
        ) : null}
        {batch.questions.map((q, qIdx) => {
          const selected = selectedByIdx[qIdx] ?? [];
          const multi = Boolean(q.multiSelect);
          return (
            <div
              key={`${batch.question_id}-${qIdx}`}
              className="space-y-2.5 rounded-lg border bg-muted/30 p-3.5"
              data-needs-you-panel
            >
              <div className="flex flex-wrap items-center gap-1.5">
                {total > 1 ? (
                  <span className="text-[11px] font-semibold text-muted-foreground">
                    Câu {qIdx + 1}/{total}
                  </span>
                ) : null}
                {q.header && !wrapUp && !permission ? (
                  <Badge variant="outline" className="text-[11px] uppercase">
                    {q.header}
                  </Badge>
                ) : null}
                {multi ? (
                  <Badge
                    variant="secondary"
                    className="text-[11px]"
                    data-testid={`v2-question-multi-${qIdx}`}
                  >
                    Chọn được nhiều
                  </Badge>
                ) : null}
              </div>
              {permission ? (
                <>
                  <h4 className="text-sm font-semibold text-foreground">
                    {splitPermissionText(q.question).title}
                  </h4>
                  {splitPermissionText(q.question).detail ? (
                    <pre
                      className="max-h-48 overflow-auto rounded-md border bg-background px-3 py-2 font-mono text-xs leading-relaxed whitespace-pre-wrap break-all text-foreground"
                      // The portal sets its UI font on every element; the command must read as typed.
                      style={{ fontFamily: 'ui-monospace, Consolas, "Cascadia Mono", monospace' }}
                      data-testid="v2-permission-detail"
                    >
                      {splitPermissionText(q.question).detail}
                    </pre>
                  ) : null}
                </>
              ) : (
                <h4 className="text-sm font-semibold text-foreground">{q.question}</h4>
              )}

              <div
                role={multi ? 'group' : 'radiogroup'}
                aria-label={q.question}
                className="flex flex-col gap-1.5"
              >
                {q.options.map((opt) => {
                  const isChecked = selected.includes(opt.label);
                  return (
                    <button
                      key={opt.label}
                      type="button"
                      role={multi ? 'checkbox' : 'radio'}
                      aria-checked={isChecked}
                      disabled={busy}
                      onClick={() => toggleChoice(qIdx, opt.label, multi)}
                      className={cn(
                        'flex w-full items-start gap-2.5 rounded-md border px-3 py-2 text-start transition-colors',
                        isChecked
                          ? 'border-primary bg-primary/8 text-foreground'
                          : 'border-border/70 bg-card text-muted-foreground hover:border-primary/40 hover:text-foreground',
                      )}
                    >
                      <span
                        className={cn(
                          'mt-0.5 flex size-4 shrink-0 items-center justify-center border',
                          multi ? 'rounded-[4px]' : 'rounded-full',
                          isChecked
                            ? 'border-primary bg-primary text-primary-foreground'
                            : 'border-muted-foreground/50',
                        )}
                      >
                        {isChecked ? <Check className="size-2.5" /> : null}
                      </span>
                      <span className="flex min-w-0 flex-col gap-0.5">
                        <span className="text-sm font-medium">{opt.label}</span>
                        {opt.description ? (
                          <span className="text-xs text-muted-foreground">{opt.description}</span>
                        ) : null}
                      </span>
                    </button>
                  );
                })}
              </div>

              <Textarea
                value={customNotes[qIdx] ?? ''}
                onChange={(e) => setCustomNotes((prev) => ({ ...prev, [qIdx]: e.target.value }))}
                placeholder="Nhập chỉ đạo riêng hoặc điều kiện bổ sung (không bắt buộc)..."
                className="min-h-14 bg-card text-xs"
              />
            </div>
          );
        })}
      </div>

      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t px-4 py-3 sm:px-5">
        {guiHong && !busy ? (
          <p role="alert" className="w-full text-xs font-medium text-destructive">
            Chưa gửi được câu trả lời. Lựa chọn của bạn vẫn còn, bấm Gửi trả lời để gửi lại.
          </p>
        ) : null}
        {appDialog ? (
          onAnswerInDesktop ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={busy}
              onClick={() => onAnswerInDesktop(batch.question_id)}
              className="gap-1.5"
              title="Đang ngồi ở máy: để hộp của Claude Desktop hiện ra và trả lời ở đó"
            >
              <Monitor className="size-3.5 text-primary" />
              {permission ? 'Duyệt trong Claude Desktop' : 'Trả lời trong Claude Desktop'}
            </Button>
          ) : (
            <span />
          )
        ) : (
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={busy}
            onClick={() => onDelegateToClaude(batch.question_id)}
            className="gap-1.5"
          >
            <Sparkles className="size-3.5 text-primary" />
            {viaCeo ? 'Giao CEO xử lý' : 'Giao quyền Claude tự quyết'}
          </Button>
        )}

        <div className="flex items-center gap-2">
          {total > 1 ? (
            <span
              className="text-xs text-muted-foreground tabular-nums"
              data-testid="v2-question-progress"
            >
              Đã trả lời {done}/{total}
            </span>
          ) : null}
          <Button
            type="button"
            size="sm"
            disabled={busy || !complete}
            title={complete ? undefined : 'Chọn đáp án hoặc ghi chỉ đạo cho mọi câu trước khi gửi'}
            onClick={() => onSubmit(batch.question_id, buildAnswers(batch, selectedByIdx, customNotes))}
            className="gap-1.5"
            data-testid="v2-submit-question-answer"
          >
            {busy ? (
              <>
                <Loader2 className="size-3.5 animate-spin" />
                Đang gửi...
              </>
            ) : (
              <>
                <Send className="size-3.5" />
                Gửi trả lời
              </>
            )}
          </Button>
        </div>
      </div>
    </Card>
  );
}
