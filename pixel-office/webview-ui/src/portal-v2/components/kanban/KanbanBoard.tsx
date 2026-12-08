/* eslint-disable react-refresh/only-export-components */
// typescript ~5.9 / src/portal-v2/components/kanban/KanbanBoard.tsx / Guarded AI Pipeline + Controlled CEO Intervention
import {
  closestCenter,
  type CollisionDetection,
  DndContext,
  type DragEndEvent,
  type DragOverEvent,
  DragOverlay,
  type DragStartEvent,
  PointerSensor,
  pointerWithin,
  rectIntersection,
  TouchSensor,
  useDroppable,
  useSensor,
  useSensors,
} from '@dnd-kit/core';
import { SortableContext, useSortable, verticalListSortingStrategy } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { formatRoleDisplayName } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import {
  Award,
  Bot,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileCheck2,
  GripVertical,
  Link2,
  Lock,
  PauseCircle,
  PlayCircle,
  RotateCcw,
  ShieldCheck,
  UserCheck,
  Zap,
} from 'lucide-react';
import { useEffect, useState } from 'react';

import type { OfficeTaskItem } from '../../../vn/vnOfficeDrawerHelpers.js';

export type KanbanColumnId =
  | 'pending'
  | 'in_progress'
  | 'peer_reviewed'
  | 'awaiting_approval'
  | 'done';

export interface KanbanColumnDef {
  id: KanbanColumnId;
  title: string;
  actorHint: string;
  targetStatus: string;
  accentClass: string;
  tasks: OfficeTaskItem[];
}

export const KANBAN_COLUMN_META: ReadonlyArray<{
  id: KanbanColumnId;
  rank: number;
  title: string;
  actorHint: string;
  targetStatus: string;
  accentClass: string;
}> = [
  {
    id: 'pending',
    rank: 0,
    title: 'Mới giao',
    actorHint: '01. CEO tách chuỗi',
    targetStatus: 'not_started',
    accentClass: 'bg-slate-500',
  },
  {
    id: 'in_progress',
    rank: 1,
    title: 'Đang làm & Nháp',
    actorHint: 'AI thực thi & Tự chấm',
    targetStatus: 'in_progress',
    accentClass: 'bg-blue-500',
  },
  {
    id: 'peer_reviewed',
    rank: 2,
    title: 'Đã chấm chéo 5×2',
    actorHint: 'Trưởng phòng AI gác cổng',
    targetStatus: 'review',
    accentClass: 'bg-indigo-500',
  },
  {
    id: 'awaiting_approval',
    rank: 3,
    title: 'Chờ CEO / URL Live',
    actorHint: 'Cổng Làn Đỏ của Chủ',
    targetStatus: 'awaiting_ceo',
    accentClass: 'bg-amber-500',
  },
  {
    id: 'done',
    rank: 4,
    title: 'Hoàn tất',
    actorHint: 'Mở khóa bước kế & +Tin cậy',
    targetStatus: 'done',
    accentClass: 'bg-emerald-500',
  },
];

const COLUMN_RANK: Record<KanbanColumnId, number> = {
  pending: 0,
  in_progress: 1,
  peer_reviewed: 2,
  awaiting_approval: 3,
  done: 4,
};

export type KanbanDropIntent =
  | { kind: 'noop' }
  | { kind: 'blocked'; reason: string; dropHint: string }
  | {
      kind: 'direct_move';
      taskCode: string;
      targetColumn: 'pending' | 'in_progress';
      dropHint: string;
    }
  | { kind: 'request_revision'; task: OfficeTaskItem; dropHint: string }
  | {
      kind: 'open_gate_modal';
      task: OfficeTaskItem;
      gateMode: 'ops_url' | 'ceo_verdict' | 'ceo_override';
      dropHint: string;
    };

export function resolveTaskKanbanColumn(status: string): KanbanColumnId {
  const s = (status || '').trim().toLowerCase();
  if (s === 'done' || s === 'completed') return 'done';
  if (
    s === 'awaiting_ceo' ||
    s === 'awaiting_ops' ||
    s === 'blocked' ||
    s === 'red_lane_pending' ||
    s === 'awaiting_ops_url' ||
    s === 'waiting_ops_url'
  ) {
    return 'awaiting_approval';
  }
  if (s === 'review' || s === 'peer_reviewed' || s === 'approved_internal') {
    return 'peer_reviewed';
  }
  if (
    s === 'in_progress' ||
    s === 'needs_revision' ||
    s === 'draft_submitted' ||
    s === 'draft_ready' ||
    s === 'working'
  ) {
    return 'in_progress';
  }
  return 'pending';
}

export function groupTasksIntoKanbanColumns(
  tasks: readonly OfficeTaskItem[],
): KanbanColumnDef[] {
  const buckets = new Map<KanbanColumnId, OfficeTaskItem[]>();
  for (const col of KANBAN_COLUMN_META) {
    buckets.set(col.id, []);
  }
  for (const task of tasks) {
    const colId = resolveTaskKanbanColumn(task.status);
    buckets.get(colId)?.push(task);
  }
  return KANBAN_COLUMN_META.map((col) => {
    const colTasks = [...(buckets.get(col.id) ?? [])];
    if (col.id === 'in_progress') {
      colTasks.sort((a, b) => {
        const aRev = a.status === 'needs_revision' ? 0 : 1;
        const bRev = b.status === 'needs_revision' ? 0 : 1;
        return aRev - bRev;
      });
    }
    return {
      id: col.id,
      title: col.title,
      actorHint: col.actorHint,
      targetStatus: col.targetStatus,
      accentClass: col.accentClass,
      tasks: colTasks,
    };
  });
}

export function isUpstreamDependencyLocked(
  task: OfficeTaskItem,
  allTasks: readonly OfficeTaskItem[],
): boolean {
  const dep = task.depends_on_code?.trim();
  if (!dep) return false;
  const upstream = allTasks.find((t) => t.task_code === dep);
  return upstream ? upstream.status !== 'done' : false;
}

/**
 * Pure classifier enforcing VanPhongAI's Guarded AI Pipeline (Option A):
 * - AI owns forward draft/review gates; CEO owns pullback-for-revision and final approval/URL gates.
 */
export function classifyKanbanDropIntent(
  task: OfficeTaskItem,
  sourceColumn: KanbanColumnId,
  targetColumn: KanbanColumnId,
  allTasks: readonly OfficeTaskItem[],
  phieuTuanNay?: ReadonlySet<string>,
): KanbanDropIntent {
  if (sourceColumn === targetColumn) {
    return { kind: 'noop' };
  }

  const srcRank = COLUMN_RANK[sourceColumn];
  const hasDraft = Boolean(task.draft_output && task.draft_output.trim().length > 0);
  const passedReview = typeof task.review_score === 'number' && task.review_score >= 8;
  const requiresOps = Boolean(task.requires_ops_handoff);
  const hasOpsUrl = Boolean(task.ops_evidence_url && task.ops_evidence_url.trim().length > 0);

  // 1. Target = Mới giao (Queue)
  if (targetColumn === 'pending') {
    if (sourceColumn === 'in_progress') {
      return {
        kind: 'direct_move',
        taskCode: task.task_code,
        targetColumn: 'pending',
        dropHint: 'Thả để tạm đưa về hàng đợi Mới giao',
      };
    }
    return {
      kind: 'blocked',
      dropHint: 'Kéo vào "Đang làm & Nháp" nếu muốn trả AI sửa bài',
      reason:
        'Phiếu đã qua giai đoạn nháp không trả thẳng về Mới giao — hãy kéo vào cột "Đang làm & Nháp" để yêu cầu AI chỉnh sửa lại.',
    };
  }

  // 2. Target = Đang làm & Nháp (Activate from queue OR CEO Pullback for AI Revision)
  if (targetColumn === 'in_progress') {
    if (srcRank >= 2) {
      // Sửa phiếu không đụng tới bài: bài đã đồng ý vẫn được hẹn giờ. Phải quyết ở trang Tuần này.
      if (phieuTuanNay?.has(task.task_code)) {
        return {
          kind: 'blocked',
          dropHint: 'Bài đăng trong tuần: sửa ở trang Tuần này',
          reason: 'Đây là một bài đăng trong tuần. Anh/chị sửa hoặc bỏ bài ở trang Tuần này.',
        };
      }
      return {
        kind: 'request_revision',
        task,
        dropHint: 'Thả để trả bài cho AI sửa lại theo ý bạn',
      };
    }
    if (isUpstreamDependencyLocked(task, allTasks)) {
      return {
        kind: 'blocked',
        dropHint: `Đang chờ phiếu ${task.depends_on_code} hoàn tất trước`,
        reason: `Khóa thứ tự dây chuyền: Phiếu ${task.task_code} phụ thuộc vào ${task.depends_on_code} (chưa Hoàn tất). Đội AI sẽ tự mở khóa ngay khi bước trước xong.`,
      };
    }
    return {
      kind: 'direct_move',
      taskCode: task.task_code,
      targetColumn: 'in_progress',
      dropHint: 'Thả để mở khóa cho AI bắt đầu làm ngay',
    };
  }

  // 3. Target = Đã chấm chéo 5×2 (AI-owned Quality Gate)
  if (targetColumn === 'peer_reviewed') {
    if (!hasDraft && srcRank < 2) {
      return {
        kind: 'blocked',
        dropHint: 'Cổng tự động khi Nhân sự AI nộp bản nháp',
        reason: `Cổng Tự Chấm AI: Phiếu ${task.task_code} do ${formatRoleDisplayName(task.assignee_slug)} tự đẩy sang cột này sau khi nộp bản nháp vượt kiểm định chống văn mẫu.`,
      };
    }
    return {
      kind: 'blocked',
      dropHint: 'Cổng chấm chéo do Trưởng phòng AI giữ',
      reason:
        'Cột "Đã chấm chéo 5×2" do Trưởng phòng AI chấm tự động — muốn trả bài sửa hãy kéo sang "Đang làm & Nháp".',
    };
  }

  // 4. Target = Chờ CEO / URL Live OR Hoàn tất -> Opens Guarded CEO Gate Modal (never silent status jump!)
  if (requiresOps && !hasOpsUrl) {
    return {
      kind: 'open_gate_modal',
      task,
      gateMode: 'ops_url',
      dropHint: 'Thả để dán đường dẫn bài thật & đóng phiếu',
    };
  }

  if (hasDraft || passedReview || sourceColumn === 'awaiting_approval' || sourceColumn === 'peer_reviewed') {
    return {
      kind: 'open_gate_modal',
      task,
      gateMode: 'ceo_verdict',
      dropHint: 'Thả để mở cổng Chủ duyệt & mở khóa bước kế',
    };
  }

  return {
    kind: 'open_gate_modal',
    task,
    gateMode: 'ceo_override',
    dropHint: 'Thả để mở cổng Duyệt đặc cách của Chủ',
  };
}

/** Pointer-first collision strategy so tall empty Kanban columns register drops reliably. */
const kanbanCollisionDetection: CollisionDetection = (args) => {
  const pointerHits = pointerWithin(args);
  if (pointerHits.length > 0) {
    return pointerHits;
  }
  const rectHits = rectIntersection(args);
  if (rectHits.length > 0) {
    return rectHits;
  }
  return closestCenter(args);
};

function TaskPipelineBadges({
  task,
  lockedByDep,
}: {
  task: OfficeTaskItem;
  lockedByDep: boolean;
}) {
  const isRevision = task.status === 'needs_revision';
  const isAwaitingCeo = task.status === 'awaiting_ceo' || task.status === 'blocked';
  const needsOpsUrl =
    (task.status === 'awaiting_ops' || Boolean(task.requires_ops_handoff)) &&
    !task.ops_evidence_url &&
    task.status !== 'done';
  const hasDraft = Boolean(task.draft_output && task.draft_output.trim().length > 0);

  if (!lockedByDep && !isRevision && !isAwaitingCeo && !needsOpsUrl && !hasDraft) {
    return null;
  }

  return (
    <div className="mt-1.5 flex flex-wrap items-center gap-1">
      {lockedByDep && task.depends_on_code ? (
        <span className="inline-flex items-center gap-1 rounded bg-slate-500/12 px-1.5 py-0.5 text-[10px] font-medium text-slate-700 dark:text-slate-300">
          <Lock className="size-2.5" />
          Chờ {task.depends_on_code}
        </span>
      ) : null}

      {isRevision ? (
        <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800 dark:text-amber-300">
          <RotateCcw className="size-2.5" />
          Cần AI sửa lại
        </span>
      ) : null}

      {isAwaitingCeo ? (
        <span className="inline-flex items-center gap-1 rounded bg-rose-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-rose-700 dark:text-rose-300">
          <ShieldCheck className="size-2.5" />
          Chờ Chủ duyệt
        </span>
      ) : null}

      {needsOpsUrl ? (
        <span className="inline-flex items-center gap-1 rounded bg-indigo-500/15 px-1.5 py-0.5 text-[10px] font-medium text-indigo-700 dark:text-indigo-300">
          <Link2 className="size-2.5" />
          Cần URL thật
        </span>
      ) : null}

      {hasDraft && task.status !== 'done' ? (
        <span className="inline-flex items-center gap-1 rounded bg-emerald-500/12 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-300">
          <FileCheck2 className="size-2.5" />
          Có nháp AI
        </span>
      ) : null}
    </div>
  );
}

function DropIntentIcon({ intent }: { intent: KanbanDropIntent }) {
  if (intent.kind === 'noop') return null;
  if (intent.kind === 'blocked') return <Lock className="size-3 shrink-0" />;
  if (intent.kind === 'request_revision') return <RotateCcw className="size-3 shrink-0" />;
  if (intent.kind === 'direct_move') {
    return intent.targetColumn === 'pending' ? (
      <PauseCircle className="size-3 shrink-0" />
    ) : (
      <PlayCircle className="size-3 shrink-0" />
    );
  }
  if (intent.gateMode === 'ops_url') return <Link2 className="size-3 shrink-0" />;
  if (intent.gateMode === 'ceo_override') return <Zap className="size-3 shrink-0" />;
  return <CheckCircle2 className="size-3 shrink-0" />;
}

function TaskCardVisual({
  task,
  overlay = false,
  dropIntent = null,
}: {
  task: OfficeTaskItem;
  overlay?: boolean;
  dropIntent?: KanbanDropIntent | null;
}) {
  return (
    <div
      className={cn(
        'rounded-lg border bg-card p-3 shadow-xs',
        overlay && 'pointer-events-none w-58 rotate-1 border-primary shadow-2xl ring-2 ring-primary/40',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-1">
        <div className="flex items-center gap-1">
          <GripVertical className="size-3.5 shrink-0 text-primary" />
          <span className="font-mono text-[11px] font-semibold text-primary">{task.task_code}</span>
        </div>
        {typeof task.review_score === 'number' ? (
          <Badge
            variant={task.review_score >= 8 ? 'default' : 'secondary'}
            className="shrink-0 gap-0.5 px-1.5 py-0 text-[10px]"
          >
            <Award className="size-2.5" />
            {task.review_score}/10
          </Badge>
        ) : null}
      </div>
      <div className="mt-1.5 text-sm font-medium leading-snug wrap-break-word text-foreground">
        {task.title}
      </div>
      <div className="mt-2 flex items-center gap-1 border-t pt-2 text-xs text-muted-foreground">
        <UserCheck className="size-3 shrink-0" />
        <span className="min-w-0 wrap-break-word">
          {formatRoleDisplayName(task.assignee_name || task.assignee_slug)}
          {task.reviewer_slug ? ` → ${formatRoleDisplayName(task.reviewer_slug)}` : ''}
        </span>
      </div>
      {overlay && dropIntent && dropIntent.kind !== 'noop' ? (
        <div
          className={cn(
            'mt-2 flex items-center justify-center gap-1.5 rounded-md border px-2 py-1 text-center text-[11px] font-semibold',
            dropIntent.kind === 'blocked' &&
              'border-slate-400/60 bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
            dropIntent.kind === 'request_revision' &&
              'border-amber-500/60 bg-amber-50 text-amber-900 dark:bg-amber-950 dark:text-amber-200',
            (dropIntent.kind === 'direct_move' || dropIntent.kind === 'open_gate_modal') &&
              'border-primary/50 bg-primary text-primary-foreground',
          )}
        >
          <DropIntentIcon intent={dropIntent} />
          <span>{dropIntent.dropHint}</span>
        </div>
      ) : null}
    </div>
  );
}

function SortableTaskCard({
  task,
  currentColumnId,
  lockedByDep,
  onSelect,
  onQuickAction,
  onMoTuanNay,
}: {
  task: OfficeTaskItem;
  currentColumnId: KanbanColumnId;
  lockedByDep: boolean;
  onSelect: (task: OfficeTaskItem) => void;
  onQuickAction: (intent: KanbanDropIntent) => void;
  /** Có thì phiếu này là một bài đăng: nút duyệt, trả sửa đổi thành nút mở trang Tuần này. */
  onMoTuanNay?: () => void;
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: task.task_code,
    data: { type: 'task', task, columnId: currentColumnId },
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const revisionReason =
    task.status === 'needs_revision'
      ? task.blocked_reason || task.review_fixes?.[0] || null
      : null;

  return (
    <div
      ref={setNodeRef}
      style={style}
      data-testid={`kanban-card-${task.task_code}`}
      {...attributes}
      {...listeners}
      onClick={() => {
        if (!isDragging) {
          onSelect(task);
        }
      }}
      className={cn(
        'group cursor-grab touch-manipulation rounded-lg border bg-card p-3 shadow-xs transition-all select-none hover:border-primary/50 hover:shadow-sm active:cursor-grabbing',
        task.status === 'needs_revision' && 'border-amber-500/50 bg-amber-500/4',
        isDragging && 'opacity-35 ring-2 ring-dashed ring-primary/50',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-1">
        <div className="flex items-center gap-1">
          <GripVertical className="size-3.5 shrink-0 text-muted-foreground transition-colors group-hover:text-primary" />
          <span className="font-mono text-[11px] font-semibold text-primary">{task.task_code}</span>
        </div>
        {typeof task.review_score === 'number' ? (
          <Badge
            variant={task.review_score >= 8 ? 'default' : 'secondary'}
            className="shrink-0 gap-0.5 px-1.5 py-0 text-[10px]"
          >
            <Award className="size-2.5" />
            {task.review_score}/10
          </Badge>
        ) : null}
      </div>

      <div className="mt-1.5 text-start text-sm font-medium leading-snug wrap-break-word text-foreground group-hover:text-primary">
        {task.title}
      </div>

      <TaskPipelineBadges task={task} lockedByDep={lockedByDep} />

      {revisionReason ? (
        <div className="mt-1.5 rounded border border-amber-500/30 bg-amber-500/8 px-2 py-1 text-[11px] leading-snug text-amber-900 dark:text-amber-200">
          Ghi chú sửa: {revisionReason}
        </div>
      ) : null}

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-1.5 border-t pt-2 text-xs text-muted-foreground">
        <span className="inline-flex min-w-0 items-center gap-1">
          <UserCheck className="size-3 shrink-0" />
          <span className="wrap-break-word">
            {formatRoleDisplayName(task.assignee_slug)}
            {task.reviewer_slug ? ` → ${formatRoleDisplayName(task.reviewer_slug)}` : ''}
          </span>
        </span>

        <div
          className="flex items-center gap-1"
          onPointerDown={(e) => e.stopPropagation()}
          onClick={(e) => e.stopPropagation()}
        >
          {task.ops_evidence_url ? (
            <a
              href={task.ops_evidence_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-0.5 text-emerald-600 hover:underline dark:text-emerald-400"
            >
              Live <ExternalLink className="size-3" />
            </a>
          ) : task.status === 'done' ? (
            <CheckCircle2 className="size-3.5 text-emerald-500" />
          ) : (
            <Clock className="size-3 text-muted-foreground" />
          )}

          {(currentColumnId === 'awaiting_approval' || currentColumnId === 'peer_reviewed') &&
          onMoTuanNay ? (
            <button
              type="button"
              data-testid={`kanban-action-tuan-nay-${task.task_code}`}
              onClick={onMoTuanNay}
              className="inline-flex h-6 items-center gap-1 rounded-md bg-primary px-2 text-[11px] font-semibold text-primary-foreground transition-opacity hover:opacity-90"
            >
              Mở Tuần này
            </button>
          ) : currentColumnId === 'awaiting_approval' ? (
            <button
              type="button"
              data-testid={`kanban-action-approve-${task.task_code}`}
              onClick={() =>
                onQuickAction({
                  kind: 'open_gate_modal',
                  task,
                  gateMode:
                    task.requires_ops_handoff && !task.ops_evidence_url ? 'ops_url' : 'ceo_verdict',
                  dropHint: '',
                })
              }
              className="inline-flex h-6 items-center gap-1 rounded-md bg-primary px-2 text-[11px] font-semibold text-primary-foreground transition-opacity hover:opacity-90"
            >
              <ShieldCheck className="size-3" />
              <span>{task.requires_ops_handoff && !task.ops_evidence_url ? 'Dán URL' : 'Duyệt'}</span>
            </button>
          ) : currentColumnId === 'peer_reviewed' || currentColumnId === 'done' ? (
            <button
              type="button"
              data-testid={`kanban-action-revise-${task.task_code}`}
              title="Trả bài bắt Nhân sự AI chỉnh sửa lại"
              onClick={() =>
                onQuickAction({
                  kind: 'request_revision',
                  task,
                  dropHint: '',
                })
              }
              className="inline-flex h-6 items-center gap-1 rounded-md border border-amber-500/40 bg-amber-500/10 px-1.5 text-[11px] font-medium text-amber-800 transition-colors hover:bg-amber-500/20 dark:text-amber-300"
            >
              <RotateCcw className="size-3" />
              <span>Trả AI sửa</span>
            </button>
          ) : (
            <button
              type="button"
              data-testid={`kanban-action-inspect-${task.task_code}`}
              onClick={() => onSelect(task)}
              className="inline-flex h-6 items-center rounded-md border bg-muted/40 px-1.5 text-[11px] font-medium text-foreground transition-colors hover:border-primary/40 hover:bg-primary/10 hover:text-primary"
            >
              Chi tiết
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function DroppableKanbanColumn({
  column,
  allTasks,
  activeDropIntent,
  isTargetColumn,
  onSelectTask,
  onQuickAction,
  phieuTuanNay,
  onMoTuanNay,
}: {
  column: KanbanColumnDef;
  allTasks: readonly OfficeTaskItem[];
  activeDropIntent: KanbanDropIntent | null;
  isTargetColumn: boolean;
  onSelectTask: (task: OfficeTaskItem) => void;
  onQuickAction: (intent: KanbanDropIntent) => void;
  phieuTuanNay?: ReadonlySet<string>;
  onMoTuanNay?: () => void;
}) {
  const { setNodeRef, isOver } = useDroppable({
    id: column.id,
    data: { type: 'column', columnId: column.id },
  });

  const hovered = Boolean(activeDropIntent && (isOver || isTargetColumn));
  const isBlockedHover = hovered && activeDropIntent?.kind === 'blocked';
  const isRevisionHover = hovered && activeDropIntent?.kind === 'request_revision';
  const isAllowedHover =
    hovered &&
    (activeDropIntent?.kind === 'direct_move' || activeDropIntent?.kind === 'open_gate_modal');
  const colPage = useClientPagination(column.tasks, 8);

  return (
    <div
      id={`kanban-col-dom-${column.id}`}
      ref={setNodeRef}
      data-testid={`kanban-col-${column.id}`}
      className={cn(
        'flex min-h-88 w-68 shrink-0 snap-start flex-col overflow-hidden rounded-xl border bg-muted/35 p-2.5 transition-all @[920px]/main:h-[calc(100dvh-14.75rem)] @[920px]/main:w-auto @[920px]/main:min-w-0 @[920px]/main:shrink',
        isAllowedHover && 'border-primary bg-primary/8 ring-2 ring-primary/25',
        isRevisionHover && 'border-amber-500 bg-amber-500/10 ring-2 ring-amber-500/30',
        isBlockedHover && 'border-dashed border-slate-400 bg-slate-500/6 opacity-85',
      )}
    >
      <div className="mb-2 px-1">
        <div className="flex items-center justify-between gap-1.5">
          <div className="flex min-w-0 items-center gap-1.5">
            <span className={cn('size-2.5 shrink-0 rounded-full', column.accentClass)} />
            <h3 className="text-xs font-semibold wrap-break-word text-foreground @[1120px]/main:text-sm">
              {column.title}
            </h3>
          </div>
          <Badge variant="secondary" className="shrink-0 px-1.5 py-0 font-mono text-xs">
            {column.tasks.length}
          </Badge>
        </div>
        <div className="mt-0.5 ps-4 text-[10px] text-muted-foreground">{column.actorHint}</div>
      </div>

      {hovered && activeDropIntent && activeDropIntent.kind !== 'noop' ? (
        <div
          className={cn(
            'mb-2 flex items-center justify-center gap-1.5 rounded-lg border px-2 py-1.5 text-center text-[11px] font-medium',
            isBlockedHover &&
              'border-dashed border-slate-400/70 bg-background/80 text-muted-foreground',
            isRevisionHover &&
              'border-amber-500/50 bg-amber-500/15 text-amber-900 dark:text-amber-200',
            isAllowedHover && 'border-primary/50 bg-primary/12 text-primary',
          )}
        >
          <DropIntentIcon intent={activeDropIntent} />
          <span>{activeDropIntent.dropHint}</span>
        </div>
      ) : null}

      <SortableContext
        items={colPage.pageItems.map((t) => t.task_code)}
        strategy={verticalListSortingStrategy}
      >
        <div className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto pr-0.5">
          {column.tasks.length === 0 ? (
            <div className="flex flex-1 items-center justify-center rounded-lg border border-dashed p-3 text-center text-xs text-muted-foreground">
              {column.id === 'peer_reviewed'
                ? 'AI tự chuyển vào đây sau khi nộp nháp đạt Tự chấm'
                : column.id === 'awaiting_approval'
                  ? 'Hiện không có phiếu Làn Đỏ chờ Chủ duyệt'
                  : 'Chưa có phiếu ở chặng này'}
            </div>
          ) : (
            colPage.pageItems.map((task) => (
              <SortableTaskCard
                key={task.task_code}
                task={task}
                currentColumnId={column.id}
                lockedByDep={isUpstreamDependencyLocked(task, allTasks)}
                onSelect={onSelectTask}
                onQuickAction={onQuickAction}
                onMoTuanNay={phieuTuanNay?.has(task.task_code) ? onMoTuanNay : undefined}
              />
            ))
          )}
        </div>
      </SortableContext>

      {colPage.totalPages > 1 ? (
        <PaginationBar
          compact
          page={colPage.page}
          totalPages={colPage.totalPages}
          totalItems={colPage.totalItems}
          rangeStart={colPage.rangeStart}
          rangeEnd={colPage.rangeEnd}
          unitLabel="phiếu"
          className="mt-2"
          testId={`kanban-col-pagination-${column.id}`}
          onPageChange={colPage.setPage}
        />
      ) : null}
    </div>
  );
}

export interface KanbanBoardProps {
  tasks: readonly OfficeTaskItem[];
  onSelectTask: (task: OfficeTaskItem) => void;
  onGuardedAction?: (intent: KanbanDropIntent) => void;
  /** Mã các phiếu mà việc duyệt nằm ở trang Tuần này. */
  phieuTuanNay?: ReadonlySet<string>;
  onMoTuanNay?: () => void;
}

export function KanbanBoard({
  tasks,
  onSelectTask,
  onGuardedAction,
  phieuTuanNay,
  onMoTuanNay,
}: KanbanBoardProps) {
  const [columns, setColumns] = useState<KanbanColumnDef[]>(() =>
    groupTasksIntoKanbanColumns(tasks),
  );
  const [activeDrag, setActiveDrag] = useState<{
    task: OfficeTaskItem;
    sourceCol: KanbanColumnId;
  } | null>(null);
  const [overColId, setOverColId] = useState<KanbanColumnId | null>(null);

  useEffect(() => {
    setColumns(groupTasksIntoKanbanColumns(tasks));
  }, [tasks]);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    }),
    useSensor(TouchSensor, {
      activationConstraint: { delay: 160, tolerance: 8 },
    }),
  );

  const resolveColumnFromOverId = (overId: string): KanbanColumnId | undefined => {
    const directCol = columns.find((c) => c.id === overId);
    if (directCol) return directCol.id;
    const ownerCol = columns.find((c) => c.tasks.some((t) => t.task_code === overId));
    return ownerCol?.id;
  };

  const handleDragStart = (event: DragStartEvent) => {
    const code = String(event.active.id);
    for (const col of columns) {
      const found = col.tasks.find((t) => t.task_code === code);
      if (found) {
        setActiveDrag({ task: found, sourceCol: col.id });
        setOverColId(col.id);
        break;
      }
    }
  };

  const handleDragOver = (event: DragOverEvent) => {
    if (!event.over) {
      setOverColId(null);
      return;
    }
    const targetCol = resolveColumnFromOverId(String(event.over.id));
    setOverColId(targetCol ?? null);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { over } = event;
    const currentDrag = activeDrag;
    setActiveDrag(null);
    setOverColId(null);
    if (!currentDrag || !over) return;

    const targetColId = resolveColumnFromOverId(String(over.id));
    if (!targetColId) return;

    const intent = classifyKanbanDropIntent(
      currentDrag.task,
      currentDrag.sourceCol,
      targetColId,
      tasks,
      phieuTuanNay,
    );
    if (intent.kind === 'noop') return;

    if (intent.kind === 'direct_move') {
      // Optimistically reflect legitimate queue/activation move while backend persists
      setColumns((prev) =>
        prev.map((col) => {
          if (col.id === currentDrag.sourceCol) {
            return {
              ...col,
              tasks: col.tasks.filter((t) => t.task_code !== currentDrag.task.task_code),
            };
          }
          if (col.id === intent.targetColumn) {
            return {
              ...col,
              tasks: [{ ...currentDrag.task, status: col.targetStatus }, ...col.tasks],
            };
          }
          return col;
        }),
      );
    }

    onGuardedAction?.(intent);
  };

  const activeDropIntent =
    activeDrag && overColId
      ? classifyKanbanDropIntent(
          activeDrag.task,
          activeDrag.sourceCol,
          overColId,
          tasks,
          phieuTuanNay,
        )
      : null;

  return (
    <div className="space-y-2.5">
      {/* AI Pipeline Operating Rule Legend */}
      <div
        className="flex flex-wrap items-center gap-2 rounded-lg border border-primary/20 bg-primary/4 px-3 py-2 text-xs text-muted-foreground"
        data-testid="kanban-pipeline-legend"
      >
        <Bot className="size-4 shrink-0 text-primary" />
        <span className="min-w-0 flex-1 leading-relaxed">
          <strong className="text-foreground">Dây chuyền AI tự vận hành:</strong>{' '}
          <strong>01. CEO</strong> tự tách chuỗi việc &amp; đội AI tự đẩy qua cổng{' '}
          <strong>Chấm chéo 5×2</strong>. Chủ chỉ cần{' '}
          <strong className="text-amber-700 dark:text-amber-300">
            kéo lùi về &ldquo;Đang làm&rdquo; để bắt AI sửa bài
          </strong>{' '}
          hoặc{' '}
          <strong className="text-primary">
            kéo vào &ldquo;Hoàn tất&rdquo; / bấm Duyệt ở Cột 4
          </strong>{' '}
          để nghiệm thu.
        </span>
      </div>

      {/* Quick-Jump Column Pills for Mobile & Split Windows (< 920px container width) */}
      <div
        className="flex items-center gap-1.5 overflow-x-auto pb-1 @[920px]/main:hidden"
        data-testid="kanban-column-jump-bar"
      >
        {columns.map((col) => (
          <Button
            key={col.id}
            type="button"
            variant="outline"
            size="sm"
            className="h-7 shrink-0 gap-1.5 rounded-full px-2.5 text-xs"
            onClick={() => {
              if (typeof document === 'undefined') return;
              const target = document.getElementById(`kanban-col-dom-${col.id}`);
              target?.scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' });
            }}
          >
            <span className={cn('size-2 rounded-full', col.accentClass)} />
            <span>{col.title}</span>
            <Badge variant="secondary" className="px-1 py-0 font-mono text-[10px]">
              {col.tasks.length}
            </Badge>
          </Button>
        ))}
      </div>

      <DndContext
        sensors={sensors}
        collisionDetection={kanbanCollisionDetection}
        onDragStart={handleDragStart}
        onDragOver={handleDragOver}
        onDragCancel={() => {
          setActiveDrag(null);
          setOverColId(null);
        }}
        onDragEnd={handleDragEnd}
      >
        <div
          className="flex snap-x snap-mandatory gap-3 overflow-x-auto pb-3 @[920px]/main:grid @[920px]/main:grid-cols-5 @[920px]/main:gap-2.5 @[920px]/main:overflow-x-visible @[920px]/main:pb-0"
          data-testid="v2-kanban-board"
        >
          {columns.map((col) => (
            <DroppableKanbanColumn
              key={col.id}
              column={col}
              allTasks={tasks}
              activeDropIntent={overColId === col.id ? activeDropIntent : null}
              isTargetColumn={overColId === col.id}
              onSelectTask={onSelectTask}
              onQuickAction={(intent) => onGuardedAction?.(intent)}
              phieuTuanNay={phieuTuanNay}
              onMoTuanNay={onMoTuanNay}
            />
          ))}
        </div>

        <DragOverlay dropAnimation={null}>
          {activeDrag ? (
            <TaskCardVisual task={activeDrag.task} overlay dropIntent={activeDropIntent} />
          ) : null}
        </DragOverlay>
      </DndContext>
    </div>
  );
}
