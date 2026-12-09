// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/KanbanBoard.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/BangKeoTha.tsx / Bảng 7 cột kéo thả phiếu
import {
  DndContext,
  type DragEndEvent,
  DragOverlay,
  type DragStartEvent,
  PointerSensor,
  useDroppable,
  useSensor,
  useSensors,
} from '@dnd-kit/core';
import { SortableContext, useSortable, verticalListSortingStrategy } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { cn } from '@v2/lib/utils.js';
import { useMemo, useState } from 'react';

import type { PhieuDto, TrangThai } from '../../api/phieuApi.js';
import { COT_BANG, NHAN_TRANG_THAI } from '../../features/phieu/trangThai.js';
import { PriorityIcon } from './PriorityIcon.js';
import { StatusIcon } from './StatusIcon.js';

export interface BangKeoThaProps {
  phieu: readonly PhieuDto[];
  coBai?: ReadonlyMap<string, string>;
  thongBao: string | null;
  onTha: (ma: string, den: TrangThai) => void;
  onOpen: (ma: string) => void;
}

const MAU_COT: Record<TrangThai, { dau: string; than: string; thanKhiTha: string }> = {
  backlog: {
    dau: 'text-muted-foreground',
    than: 'bg-muted/30 ring-1 ring-inset ring-border/50',
    thanKhiTha: 'bg-muted/50 ring-1 ring-inset ring-neutral-400/25',
  },
  todo: {
    dau: 'text-amber-700 dark:text-amber-300',
    than: 'bg-amber-50/45 ring-1 ring-inset ring-amber-500/15 dark:bg-amber-950/15',
    thanKhiTha: 'bg-amber-100/70 ring-1 ring-inset ring-amber-500/25 dark:bg-amber-950/30',
  },
  in_progress: {
    dau: 'text-blue-700 dark:text-blue-300',
    than: 'bg-blue-50/45 ring-1 ring-inset ring-blue-500/15 dark:bg-blue-950/15',
    thanKhiTha: 'bg-blue-100/70 ring-1 ring-inset ring-blue-500/25 dark:bg-blue-950/30',
  },
  in_review: {
    dau: 'text-violet-700 dark:text-violet-300',
    than: 'bg-violet-50/45 ring-1 ring-inset ring-violet-500/15 dark:bg-violet-950/15',
    thanKhiTha: 'bg-violet-100/70 ring-1 ring-inset ring-violet-500/25 dark:bg-violet-950/30',
  },
  blocked: {
    dau: 'text-red-700 dark:text-red-300',
    than: 'bg-red-50/45 ring-1 ring-inset ring-red-500/15 dark:bg-red-950/15',
    thanKhiTha: 'bg-red-100/70 ring-1 ring-inset ring-red-500/25 dark:bg-red-950/30',
  },
  done: {
    dau: 'text-green-700 dark:text-green-300',
    than: 'bg-green-50/45 ring-1 ring-inset ring-green-500/15 dark:bg-green-950/15',
    thanKhiTha: 'bg-green-100/70 ring-1 ring-inset ring-green-500/25 dark:bg-green-950/30',
  },
  cancelled: {
    dau: 'text-muted-foreground/80',
    than: 'bg-muted/25 ring-1 ring-inset ring-border/50',
    thanKhiTha: 'bg-muted/45 ring-1 ring-inset ring-neutral-400/25',
  },
};

function TheKeoTha({
  phieu,
  coBai,
  dangKeo,
  onOpen,
}: {
  phieu: PhieuDto;
  coBai: boolean;
  dangKeo?: boolean;
  onOpen?: (ma: string) => void;
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: phieu.ma,
    attributes: { roleDescription: 'phiếu kéo được' },
  });
  const style = { transform: CSS.Transform.toString(transform), transition };
  return (
    <div
      ref={setNodeRef}
      style={style}
      data-testid={`kanban-card-${phieu.ma}`}
      {...attributes}
      {...listeners}
      onClick={() => {
        // Không mở phiếu khi vừa kéo xong.
        if (!isDragging) onOpen?.(phieu.ma);
      }}
      className={cn(
        'block cursor-grab rounded-lg border bg-card p-2.5 text-card-foreground shadow-xs transition-shadow active:cursor-grabbing',
        isDragging && !dangKeo ? 'opacity-30' : 'hover:shadow-sm',
        dangKeo && 'shadow-lg ring-1 ring-primary/20',
      )}
    >
      <div className='mb-1.5 flex items-start gap-1.5'>
        <span className='shrink-0 font-mono text-xs text-muted-foreground'>{phieu.ma}</span>
        {phieu.dang_chay ? (
          <span className='inline-flex shrink-0 items-center gap-1 text-xs font-medium text-blue-600 dark:text-blue-400'>
            <span className='size-1.5 rounded-full bg-blue-500 motion-safe:animate-pulse' aria-hidden='true' />
            Đang chạy
          </span>
        ) : null}
        {coBai ? (
          <span className='shrink-0 rounded-full border border-amber-500/50 bg-amber-500/10 px-1.5 text-xs text-amber-800 dark:text-amber-300'>
            Có bài đăng
          </span>
        ) : null}
      </div>
      <p className='mb-2 line-clamp-2 text-sm leading-snug'>{phieu.tieu_de}</p>
      <div className='flex min-w-0 items-center gap-2'>
        <PriorityIcon uuTien={phieu.uu_tien} />
        <span className='truncate text-xs text-muted-foreground'>{phieu.ten_nguoi_nhan}</span>
        {phieu.bi_tra_ve ? (
          <span className='ml-auto shrink-0 text-xs text-red-600 dark:text-red-400'>Bị trả về</span>
        ) : null}
      </div>
    </div>
  );
}

function CotBang({
  trangThai,
  phieu,
  coBai,
  onOpen,
}: {
  trangThai: TrangThai;
  phieu: readonly PhieuDto[];
  coBai?: ReadonlyMap<string, string>;
  onOpen: (ma: string) => void;
}) {
  const { setNodeRef, isOver } = useDroppable({ id: trangThai });
  const mau = MAU_COT[trangThai];
  return (
    <div data-testid={`kanban-col-${trangThai}`} className='flex w-64 min-w-64 shrink-0 flex-col'>
      <div className='mb-1 flex items-center gap-2 px-3 py-2'>
        <StatusIcon trangThai={trangThai} />
        <span className={cn('text-xs font-semibold tracking-wide uppercase', mau.dau)}>
          {NHAN_TRANG_THAI[trangThai]}
        </span>
        <span className='ml-auto text-xs text-muted-foreground tabular-nums'>{phieu.length}</span>
      </div>
      <div
        ref={setNodeRef}
        className={cn(
          'min-h-32 flex-1 space-y-1 rounded-md p-2 transition-colors',
          isOver ? mau.thanKhiTha : mau.than,
        )}
      >
        <SortableContext items={phieu.map((p) => p.ma)} strategy={verticalListSortingStrategy}>
          {phieu.map((p) => (
            <TheKeoTha key={p.ma} phieu={p} coBai={coBai?.has(p.ma) ?? false} onOpen={onOpen} />
          ))}
        </SortableContext>
      </div>
    </div>
  );
}

const CHU_DOC_MAN_HINH = {
  draggable:
    'Để nhấc một phiếu, bấm phím cách. Dùng phím mũi tên để di chuyển, bấm phím cách lần nữa để thả, hoặc bấm Esc để huỷ.',
};

export function BangKeoTha({ phieu, coBai, thongBao, onTha, onOpen }: BangKeoThaProps) {
  const [dangKeo, datDangKeo] = useState<string | null>(null);
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  const theoCot = useMemo(() => {
    const nhom = Object.fromEntries(COT_BANG.map((t) => [t, [] as PhieuDto[]])) as Record<
      TrangThai,
      PhieuDto[]
    >;
    for (const p of phieu) nhom[p.trang_thai]?.push(p);
    return nhom;
  }, [phieu]);
  const theDangKeo = dangKeo ? phieu.find((p) => p.ma === dangKeo) : undefined;

  const cotCua = (id: string): TrangThai | null => {
    if ((COT_BANG as readonly string[]).includes(id)) return id as TrangThai;
    return phieu.find((p) => p.ma === id)?.trang_thai ?? null;
  };

  const khiNhac = (e: DragStartEvent): void => datDangKeo(String(e.active.id));
  const khiTha = (e: DragEndEvent): void => {
    datDangKeo(null);
    if (!e.over) return;
    const den = cotCua(String(e.over.id));
    if (den) onTha(String(e.active.id), den);
  };

  return (
    <div className='space-y-2' data-testid='kanban-bang'>
      {thongBao !== null ? (
        <p
          role='alert'
          data-testid='kanban-thong-bao'
          className='rounded-md border border-red-500/40 px-3 py-1.5 text-xs text-red-600 dark:text-red-400'
        >
          {thongBao}
        </p>
      ) : null}
      <DndContext
        sensors={sensors}
        onDragStart={khiNhac}
        onDragEnd={khiTha}
        onDragCancel={() => datDangKeo(null)}
        accessibility={{
          screenReaderInstructions: CHU_DOC_MAN_HINH,
          announcements: {
            onDragStart: ({ active }) => `Đã nhấc phiếu ${active.id}.`,
            onDragOver: ({ active, over }) =>
              over ? `Phiếu ${active.id} đang ở trên cột ${NHAN_TRANG_THAI[cotCua(String(over.id)) ?? 'todo']}.` : undefined,
            onDragEnd: ({ active, over }) =>
              over
                ? `Đã thả phiếu ${active.id} vào cột ${NHAN_TRANG_THAI[cotCua(String(over.id)) ?? 'todo']}.`
                : `Đã thả phiếu ${active.id} ra ngoài bảng.`,
            onDragCancel: ({ active }) => `Đã huỷ kéo phiếu ${active.id}.`,
          },
        }}
      >
        <div className='-mx-2 flex gap-3 overflow-x-auto px-2 pb-4'>
          {COT_BANG.map((t) => (
            <CotBang key={t} trangThai={t} phieu={theoCot[t]} {...(coBai ? { coBai } : {})} onOpen={onOpen} />
          ))}
        </div>
        <DragOverlay>
          {theDangKeo ? (
            <TheKeoTha phieu={theDangKeo} coBai={coBai?.has(theDangKeo.ma) ?? false} dangKeo />
          ) : null}
        </DragOverlay>
      </DndContext>
    </div>
  );
}
