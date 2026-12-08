// typescript ~5.9 / src/portal-v2/features/properties/IssueProperties.tsx / Cột thuộc tính của một phiếu và các nút của chủ
import { extractSeatUid, normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { Button } from '@v2/components/ui/button.js';
import { Input } from '@v2/components/ui/input.js';
import { formatTaskStatusMeta } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import { Globe } from 'lucide-react';
import { type ReactNode, useState } from 'react';

import type { OfficeTaskItem, RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import {
  type ChatThread,
  type IssueMeta,
  issueThreadKey,
  sendChatMessage,
  sendErrorText,
} from '../chat/chatApi.js';
import { GoiYTuanNay } from '../chu/GoiYTuanNay.js';
import { usePhieuCoBai } from '../chu/useMotChoDuyet.js';
import { rejectClick, VERDICT_HINT, verdictAllowed } from './issueVerdict.js';

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 py-2 text-sm">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd className="min-w-0 text-right text-foreground">{children}</dd>
    </div>
  );
}

function formatDate(iso: string | null | undefined): string {
  if (!iso) return 'Chưa có';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('vi-VN');
}

const DOT_BY_TONE = (status: string): string => {
  const s = status.toLowerCase();
  if (s === 'done') return 'bg-emerald-400';
  if (s === 'needs_revision' || s === 'blocked') return 'bg-red-400';
  if (s.startsWith('awaiting')) return 'bg-amber-400';
  if (s === 'in_progress' || s === 'working') return 'bg-blue-400';
  return 'bg-muted-foreground/50';
};

export interface IssuePropertiesProps {
  task?: OfficeTaskItem | null;
  issue?: IssueMeta | null;
  thread?: ChatThread | null;
  desktopOnline: boolean;
  role?: RosterRoleItem;
  taskCode?: string;
  /** Mã phiếu → mã bài của lô tuần (phiếu có bài đăng). */
  phieu?: ReadonlyMap<string, string>;
  onOpenTuanNay?: () => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
  onOpenAgent: (roleSlug: string) => void;
  onDone: () => void;
}

export function IssueProperties({
  task,
  issue,
  desktopOnline,
  role,
  taskCode,
  phieu,
  onOpenTuanNay,
  onJumpToAgentDesk,
  onOpenAgent,
  onDone,
}: IssuePropertiesProps) {
  const code = task?.task_code ?? issue?.task_code ?? taskCode ?? '';
  const status = task?.status ?? issue?.status ?? '';
  const meta = formatTaskStatusMeta(status);
  const assignee = task?.assignee_slug ?? issue?.assignee_slug ?? '';
  const reviewer = task?.reviewer_slug ?? issue?.reviewer_slug ?? '';
  const score = task?.review_score ?? issue?.review_score;
  const redLane = Boolean(task?.requires_ceo_approval ?? issue?.requires_ceo_approval);
  const budget = issue?.budget_vnd;
  const hasPosts = code !== '' && (phieu?.has(code) ?? false);
  const decisionId = (task?.decision_id ?? issue?.decision_id ?? '').trim();
  // Chỉ phiếu đang chờ chủ phán quyết mới bấm được Duyệt / Yêu cầu sửa / Bác bỏ (như trang Phiếu việc cũ).
  const canVerdict = verdictAllowed(status);

  const [revise, setRevise] = useState('');
  const [evidence, setEvidence] = useState(task?.ops_evidence_url ?? issue?.ops_evidence_url ?? '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [rejectArmed, setRejectArmed] = useState(false);
  const awaitingOps = status === 'awaiting_ops';
  const rejectPending = rejectArmed && canVerdict;

  const verdict = async (v: 'DUYỆT' | 'SỬA' | 'BÁC BỎ') => {
    setRejectArmed(false);
    if (!canVerdict) return;
    if (v === 'SỬA' && !revise.trim()) {
      setError('Cần ghi chú để yêu cầu sửa.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await postJson<{ detail?: string }>(
        `/api/v4/tasks/${encodeURIComponent(code)}/ceo-verdict`,
        { verdict: v, note: v === 'SỬA' ? normalizeNfc(revise.trim()) : '' },
      );
      if (!res.ok) {
        setError(res.data.detail || 'Không cập nhật được phán quyết cho phiếu này.');
        return;
      }
      setRevise('');
      onDone();
    } finally {
      setBusy(false);
    }
  };

  const onReject = () => {
    const next = rejectClick(rejectPending);
    setRejectArmed(next.armed);
    if (next.send) void verdict('BÁC BỎ');
  };

  const handoffChrome = async () => {
    setBusy(true);
    setError('');
    try {
      const res = await sendChatMessage(issueThreadKey(code), {
        content: `/dang-da-kenh-tu-dong ${code}`,
        lane: 'desktop_chrome',
      });
      if (!res.ok) setError(sendErrorText(res.status, res.detail));
      else onDone();
    } finally {
      setBusy(false);
    }
  };

  const submitEvidence = async () => {
    if (!evidence.trim()) {
      setError('Dán link nghiệm thu trước khi gửi.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await postJson<{ detail?: string }>(
        `/api/v4/tasks/${encodeURIComponent(code)}/complete-ops`,
        { evidence_url: evidence.trim(), operator_note: normalizeNfc('Đã nghiệm thu link thật') },
      );
      if (!res.ok) {
        setError(res.data.detail || 'Không gửi được link nghiệm thu.');
        return;
      }
      onDone();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="issue-properties" className="space-y-3 p-3">
      <dl className="divide-y">
        <Row label="Trạng thái">
          <span className="inline-flex items-center gap-1.5">
            <span className={cn('size-2 rounded-full', DOT_BY_TONE(status))} aria-hidden="true" />
            {meta.label}
          </span>
        </Row>
        <Row label="Mức ưu tiên / Làn Đỏ">{redLane ? 'Làn Đỏ' : 'Thường'}</Row>
        {decisionId ? (
          <Row label="Mã quyết định">
            <span data-testid="issue-decision-id" className="font-mono text-xs">
              {decisionId}
            </span>
          </Row>
        ) : null}
        <Row label="Kỹ năng">{task?.skill_name ?? issue?.skill_name ?? 'Chưa có'}</Row>
        <Row label="Phụ trách">
          {assignee ? (
            <button
              type="button"
              data-testid="issue-assignee-link"
              className="text-primary underline-offset-2 hover:underline"
              onClick={() => onOpenAgent(assignee)}
            >
              {task?.assignee_name || assignee}
            </button>
          ) : (
            'Chưa giao'
          )}
        </Row>
        <Row label="Người chấm & Điểm">
          {reviewer || 'Chưa có'}
          {typeof score === 'number' ? ` · ${score}/10` : ''}
        </Row>
        <Row label="Dự án">{task?.parent_task_code ?? issue?.parent_task_code ?? 'Chưa có'}</Row>
        <Row label="Ngân sách">
          {typeof budget === 'number' ? `${budget.toLocaleString('vi-VN')} ₫` : 'Chưa có'}
        </Row>
        <Row label="Người tạo">{task?.delegated_by ?? issue?.delegated_by ?? 'Chưa rõ'}</Row>
        <Row label="Bắt đầu">{formatDate(issue?.created_at)}</Row>
        {status === 'done' ? <Row label="Hoàn thành">{formatDate(issue?.updated_at)}</Row> : null}
        <Row label="Cập nhật">{formatDate(issue?.updated_at)}</Row>
      </dl>

      {hasPosts && onOpenTuanNay ? (
        <GoiYTuanNay testId="issue-goi-y-tuan-nay" onMo={onOpenTuanNay} />
      ) : hasPosts ? (
        <p data-testid="issue-goi-y-tuan-nay" className="text-xs text-muted-foreground">
          Có bài đăng: xem ở Tuần này
        </p>
      ) : null}

      <div className="space-y-2">
        <div className="flex gap-2">
          <Button
            type="button"
            size="sm"
            className="flex-1"
            data-testid="issue-action-approve"
            disabled={busy || !canVerdict}
            onClick={() => void verdict('DUYỆT')}
          >
            Duyệt
          </Button>
          {rejectPending ? (
            <Button
              type="button"
              size="sm"
              variant="destructive"
              className="flex-1"
              data-testid="issue-action-reject-confirm"
              disabled={busy}
              onClick={onReject}
            >
              Bấm lần nữa để bác bỏ
            </Button>
          ) : (
            <Button
              type="button"
              size="sm"
              variant="destructive"
              className="flex-1"
              data-testid="issue-action-reject"
              disabled={busy || !canVerdict}
              onClick={onReject}
            >
              Bác bỏ
            </Button>
          )}
        </div>
        <Input
          data-testid="issue-revise-note"
          value={revise}
          onChange={(e) => {
            setRevise(e.target.value);
            setError('');
          }}
          placeholder="Ghi chú để yêu cầu sửa"
        />
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="w-full"
          data-testid="issue-action-revise"
          disabled={busy || !canVerdict}
          onClick={() => void verdict('SỬA')}
        >
          Yêu cầu sửa
        </Button>
        {canVerdict ? null : (
          <p data-testid="issue-verdict-hint" className="text-xs text-muted-foreground">
            {VERDICT_HINT}
          </p>
        )}
      </div>

      <div className="space-y-1.5">
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="w-full"
          data-testid="issue-action-chrome"
          disabled={busy}
          onClick={() => void handoffChrome()}
        >
          <Globe className="size-3.5" aria-hidden />
          Giao Claude Desktop đăng qua Chrome
        </Button>
        <p data-testid="issue-desktop-status" className="text-xs text-muted-foreground">
          Claude Desktop: {desktopOnline ? 'Online' : 'Chờ bật'}
        </p>
        {hasPosts && onOpenTuanNay ? (
          <GoiYTuanNay testId="issue-goi-y-tuan-nay-chrome" onMo={onOpenTuanNay} />
        ) : null}
      </div>

      <div className="space-y-1.5">
        <p data-testid="issue-action-evidence" className="text-sm text-muted-foreground">
          Dán link nghiệm thu
        </p>
        <Input
          data-testid="issue-evidence-url"
          value={evidence}
          disabled={!awaitingOps}
          onChange={(e) => {
            setEvidence(e.target.value);
            setError('');
          }}
          placeholder="https://…"
        />
        {awaitingOps ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="w-full"
            data-testid="issue-evidence-submit"
            disabled={busy}
            onClick={() => void submitEvidence()}
          >
            Gửi nghiệm thu
          </Button>
        ) : (
          <p className="text-xs text-muted-foreground">Phiếu chưa ở bước chờ nghiệm thu.</p>
        )}
      </div>

      {error ? (
        <p data-testid="issue-action-error" className="text-xs text-red-400" role="alert">
          {error}
        </p>
      ) : null}

      <Button
        type="button"
        variant="outline"
        size="sm"
        className="w-full"
        data-testid="issue-jump-desk-btn"
        disabled={!assignee}
        onClick={() => onJumpToAgentDesk(assignee, extractSeatUid(role?.visual_profile))}
      >
        Xem bàn làm việc 2D/3D ↗
      </Button>
    </div>
  );
}

/** Bản nối dữ liệu thật: gác lô tuần để nhận ra phiếu có bài đăng; `issue` do vỏ tải (một nguồn chung với cột giữa). */
export function IssuePropertiesLive(props: Omit<IssuePropertiesProps, 'phieu'>) {
  const phieu = usePhieuCoBai();
  return <IssueProperties {...props} phieu={phieu} />;
}
