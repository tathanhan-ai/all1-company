// typescript ~5.9 / src/portal-v2/components/decisions/RedLaneApprovalCard.tsx / Non-Tech Friendly Executive Approval Card
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card } from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import { parseDecisionForOwner } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Wallet,
  XCircle,
} from 'lucide-react';
import { useMemo, useState } from 'react';

import type { DecisionItem } from '../../../vn/vnOfficeDrawerHelpers.js';

export interface RedLaneApprovalCardProps {
  decision: DecisionItem;
  busy?: boolean;
  onApprove: (decisionId: string, note: string) => void;
  onReject: (decisionId: string, note: string) => void;
  onRevise?: (decisionId: string, note: string) => void;
}

const QUICK_OWNER_NOTES = [
  'Đồng ý triển khai, bám sát ngưỡng an toàn',
  'Chạy thử 50% ngân sách trước rồi báo cáo',
  'Kiểm tra kỹ câu chữ và hình ảnh trước khi đăng',
] as const;

export function RedLaneApprovalCard({
  decision,
  busy = false,
  onApprove,
  onReject,
  onRevise,
}: RedLaneApprovalCardProps) {
  const [note, setNote] = useState('');
  const state = (decision.state || 'pending').toLowerCase();
  const isPending = state === 'pending';

  const parsed = useMemo(() => parseDecisionForOwner(decision), [decision]);
  const hasStructuredHighlights =
    Boolean(parsed.budgetAmount) ||
    Boolean(parsed.stopLossAmount) ||
    parsed.evidenceBadges.length > 0;

  return (
    <Card className="border-border/80 p-4 shadow-xs" data-testid={`red-lane-card-${decision.id}`}>
      {/* Header: Human Department + Clean Vector Lane Badge + Status */}
      <div className="flex flex-wrap items-start justify-between gap-2.5">
        <div className="flex min-w-0 flex-1 items-start gap-3">
          <div
            className={cn(
              'mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-full border',
              parsed.laneTone === 'red'
                ? 'border-destructive/30 bg-destructive/10 text-destructive'
                : 'border-amber-500/30 bg-amber-500/15 text-amber-700 dark:text-amber-400',
            )}
          >
            <ShieldAlert className="size-4" aria-hidden="true" />
          </div>

          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge variant="secondary" className="text-xs font-semibold">
                {parsed.departmentLabel}
              </Badge>

              <Badge
                variant={parsed.laneTone === 'red' ? 'destructive' : 'outline'}
                className="gap-1 text-[11px]"
              >
                <ShieldAlert className="size-3" aria-hidden="true" />
                <span>{parsed.laneLabel}</span>
              </Badge>

              <span className="text-[11px] text-muted-foreground">
                Mã phiếu: <span className="font-mono font-medium">{parsed.id}</span>
                {parsed.dateLabel ? ` · ${parsed.dateLabel}` : ''}
              </span>
            </div>

            <h3 className="text-sm font-semibold leading-relaxed wrap-break-word text-foreground sm:text-[15px]">
              {parsed.cleanTitle}
            </h3>

            {/* Structured Financial & Evidence Highlights (Mercury/Ramp Non-Tech Pattern) */}
            {hasStructuredHighlights ? (
              <div className="flex flex-wrap items-center gap-2 pt-0.5">
                {parsed.budgetAmount ? (
                  <span className="inline-flex items-center gap-1.5 rounded-md border border-primary/25 bg-primary/6 px-2.5 py-1 text-xs text-foreground">
                    <Wallet className="size-3.5 text-primary" aria-hidden="true" />
                    <span className="text-muted-foreground">Mức đề xuất:</span>
                    <strong className="font-semibold">{parsed.budgetAmount}</strong>
                  </span>
                ) : null}

                {parsed.stopLossAmount ? (
                  <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/30 bg-amber-500/8 px-2.5 py-1 text-xs text-amber-950 dark:text-amber-200">
                    <ShieldCheck
                      className="size-3.5 text-amber-600 dark:text-amber-400"
                      aria-hidden="true"
                    />
                    <span>Ngưỡng cắt lỗ:</span>
                    <strong className="font-semibold">{parsed.stopLossAmount}</strong>
                  </span>
                ) : null}

                {parsed.evidenceBadges.map((ev) =>
                  ev.kind === 'verified' ? (
                    <span
                      key={ev.code}
                      title={`Đối chiếu mã dẫn chứng ${ev.code}`}
                      className="inline-flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[11px] font-medium text-emerald-800 dark:text-emerald-300"
                    >
                      <ShieldCheck className="size-3" aria-hidden="true" />
                      <span>{ev.label}</span>
                    </span>
                  ) : (
                    <span
                      key={ev.code}
                      className="inline-flex items-center gap-1 rounded-md border border-amber-500/35 bg-amber-500/10 px-2 py-1 text-[11px] font-medium text-amber-800 dark:text-amber-300"
                    >
                      <AlertTriangle className="size-3" aria-hidden="true" />
                      <span>{ev.label}</span>
                    </span>
                  ),
                )}
              </div>
            ) : null}
          </div>
        </div>

        <div className="inline-flex shrink-0 items-center gap-1.5 rounded-full border bg-muted/30 px-2.5 py-1 text-xs">
          {state === 'approved' ? (
            <CheckCircle2 className="size-3.5 text-emerald-600" aria-hidden="true" />
          ) : state === 'rejected' ? (
            <XCircle className="size-3.5 text-destructive" aria-hidden="true" />
          ) : state === 'changes_requested' ? (
            <RotateCcw className="size-3.5 text-amber-600" aria-hidden="true" />
          ) : (
            <Clock className="size-3.5 text-amber-500" aria-hidden="true" />
          )}
          <span className="font-medium">
            {state === 'pending'
              ? 'Chờ bạn duyệt'
              : state === 'approved'
                ? 'Đã phê duyệt'
                : state === 'changes_requested'
                  ? 'Đã yêu cầu sửa'
                  : 'Đã từ chối'}
          </span>
        </div>
      </div>

      {/* Non-Tech 1-Tap Guided Decision Bar */}
      {isPending ? (
        <div className="mt-3.5 space-y-2.5 border-t pt-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] font-medium text-muted-foreground">
              Gợi ý ghi chú nhanh:
            </span>
            {QUICK_OWNER_NOTES.map((preset) => (
              <button
                key={preset}
                type="button"
                disabled={busy}
                onClick={() => setNote(preset)}
                className="rounded-full border bg-muted/35 px-2.5 py-0.5 text-[11px] text-foreground transition-colors hover:border-primary/40 hover:bg-primary/8"
              >
                + {preset}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Ghi chú dặn dò thêm cho Nhân sự AI (không bắt buộc)..."
              className="h-8 min-w-52 flex-1 text-xs"
            />
            <Button
              type="button"
              size="sm"
              disabled={busy}
              className="gap-1.5"
              onClick={() => onApprove(decision.id, note)}
            >
              <CheckCircle2 className="size-3.5" aria-hidden="true" />
              <span>Duyệt ngay</span>
            </Button>

            {onRevise ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={busy}
                className="gap-1.5"
                onClick={() => onRevise(decision.id, note || 'Cần điều chỉnh lại phương án trước khi chạy')}
              >
                <RotateCcw className="size-3.5" aria-hidden="true" />
                <span>Yêu cầu sửa</span>
              </Button>
            ) : null}

            <Button
              type="button"
              variant="destructive"
              size="sm"
              disabled={busy}
              className="gap-1.5"
              onClick={() => onReject(decision.id, note)}
            >
              <XCircle className="size-3.5" aria-hidden="true" />
              <span>Bác bỏ</span>
            </Button>
          </div>
        </div>
      ) : parsed.verdictSummary ? (
        <div className="mt-3 rounded-lg border bg-muted/25 px-3 py-2 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">
            {parsed.verdictSummary.actor}
            {parsed.verdictSummary.timestamp ? ` (${parsed.verdictSummary.timestamp})` : ''}
          </span>
          {parsed.verdictSummary.note ? `: ${parsed.verdictSummary.note}` : ''}
        </div>
      ) : null}
    </Card>
  );
}
