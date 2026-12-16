// typescript ~5.9 / src/portal-v2/components/onboarding/TheDeXuat.tsx / Thẻ duyệt một phần hồ sơ doanh nghiệp, dùng chung cho khung phỏng vấn, Hộp thư và khung nhắn CEO
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Check, ChevronDown, ClipboardCheck } from 'lucide-react';
import { useState } from 'react';

import {
  type InterviewProposal,
  PROPOSAL_STATUS_LABEL,
  type QuyetDinhDeXuat,
  quyetDinhDeXuat,
} from './interviewApi.js';

interface ProposalCardProps {
  proposal: InterviewProposal;
  busy: boolean;
  revising: boolean;
  revisionNote: string;
  onRevisionNote: (value: string) => void;
  onApprove: () => void;
  onReject: () => void;
  onStartRevise: () => void;
  onSubmitRevise: () => void;
  onCancelRevise: () => void;
}

export function ProposalCard({
  proposal,
  busy,
  revising,
  revisionNote,
  onRevisionNote,
  onApprove,
  onReject,
  onStartRevise,
  onSubmitRevise,
  onCancelRevise,
}: ProposalCardProps) {
  const pending = proposal.trang_thai === 'cho_duyet';
  return (
    <div className="rounded-xl border-2 border-primary/40 bg-card p-3" data-testid="proposal-card">
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <Badge variant="secondary" className="text-[11px]">
          Đề xuất · {proposal.nhan_chu_de}
        </Badge>
        <span className="text-[11px] text-muted-foreground">
          {PROPOSAL_STATUS_LABEL[proposal.trang_thai] ?? proposal.trang_thai}
        </span>
      </div>
      <div className="text-sm font-semibold">{proposal.tieu_de}</div>
      <div className="mt-1 max-h-72 overflow-y-auto text-sm whitespace-pre-wrap">
        {proposal.noi_dung}
      </div>
      {proposal.ghi_chu_chu ? (
        <p className="mt-2 text-xs text-muted-foreground">
          Ghi chú của bạn: {proposal.ghi_chu_chu}
        </p>
      ) : null}
      {pending && !revising ? (
        <div className="mt-3 flex flex-wrap gap-2">
          <Button type="button" size="sm" disabled={busy} onClick={onApprove}>
            <Check className="size-4" />
            Duyệt
          </Button>
          <Button type="button" size="sm" variant="outline" disabled={busy} onClick={onStartRevise}>
            Yêu cầu sửa
          </Button>
          <Button type="button" size="sm" variant="ghost" disabled={busy} onClick={onReject}>
            Từ chối
          </Button>
        </div>
      ) : null}
      {pending && revising ? (
        <div className="mt-3 space-y-2">
          <Textarea
            value={revisionNote}
            placeholder="Sửa chỗ nào? Ví dụ: giá gói 250g là 175.000đ, không phải 165.000đ"
            className="min-h-[60px] text-sm"
            onChange={(ev) => onRevisionNote(ev.target.value)}
          />
          <div className="flex gap-2">
            <Button
              type="button"
              size="sm"
              disabled={busy || !revisionNote.trim()}
              onClick={onSubmitRevise}
            >
              Gửi yêu cầu sửa
            </Button>
            <Button type="button" size="sm" variant="ghost" onClick={onCancelRevise}>
              Huỷ
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

/** Dải nhắc ở đầu mọi trang: có phần hồ sơ chờ duyệt thì chủ thấy ngay, bấm là tới. */
export function DaiNhacDuyetHoSo({ soCho, onMo }: { soCho: number; onMo: () => void }) {
  if (soCho <= 0) return null;
  return (
    <div
      role="status"
      data-testid="dai-nhac-ho-so"
      className="mb-3.5 flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-amber-500/60 bg-amber-500/10 px-4 py-2.5"
    >
      <span className="flex min-w-0 items-center gap-2 text-sm font-semibold">
        <ClipboardCheck className="size-5 shrink-0 text-amber-600" aria-hidden="true" />
        {soCho} phần hồ sơ doanh nghiệp đang chờ anh/chị duyệt
      </span>
      <Button type="button" size="sm" onClick={onMo} data-testid="dai-nhac-ho-so-mo">
        Xem và duyệt
      </Button>
    </div>
  );
}

/** Các phần đang chờ: thẻ đầu mở sẵn để đọc rồi duyệt, thẻ sau thu gọn một dòng. Duyệt xong tự mở thẻ kế. */
export function KhungDuyetHoSo({
  ds,
  tieuDe = 'Hồ sơ doanh nghiệp chờ anh/chị duyệt',
  lon = false,
  quyet = quyetDinhDeXuat,
}: {
  ds: readonly InterviewProposal[];
  tieuDe?: string;
  /** Trang chủ shop: chữ to, nút to. */
  lon?: boolean;
  quyet?: (id: number, quyetDinh: QuyetDinhDeXuat, ghiChu?: string) => Promise<string | null>;
}) {
  const [moId, setMoId] = useState<number | null>(null);
  const [ban, setBan] = useState(false);
  const [loi, setLoi] = useState<string | null>(null);
  const [suaId, setSuaId] = useState<number | null>(null);
  const [ghiChu, setGhiChu] = useState('');
  if (ds.length === 0) return null;
  const dangMo = ds.some((p) => p.id === moId) ? moId : ds[0].id;
  const gui = async (id: number, quyetDinh: QuyetDinhDeXuat, chu = '') => {
    setBan(true);
    setLoi(null);
    const cau = await quyet(id, quyetDinh, chu);
    setBan(false);
    setLoi(cau);
    if (cau === null) {
      setSuaId(null);
      setGhiChu('');
      setMoId(null);
    }
  };
  return (
    <section
      aria-label={tieuDe}
      data-testid="khung-duyet-ho-so"
      className="flex flex-col gap-2 rounded-xl border-2 border-amber-500/60 bg-amber-500/5 p-3"
    >
      <h2 className={cn('flex items-center gap-2 font-semibold', lon ? 'text-[17px]' : 'text-sm')}>
        <ClipboardCheck className="size-4 text-amber-600" aria-hidden="true" />
        {tieuDe} ({ds.length})
      </h2>
      {ds.map((p) =>
        p.id === dangMo ? (
          <ProposalCard
            key={p.id}
            proposal={p}
            busy={ban}
            revising={suaId === p.id}
            revisionNote={ghiChu}
            onRevisionNote={setGhiChu}
            onApprove={() => void gui(p.id, 'duyet')}
            onReject={() => void gui(p.id, 'tu_choi')}
            onStartRevise={() => {
              setSuaId(p.id);
              setGhiChu('');
            }}
            onSubmitRevise={() => void gui(p.id, 'sua', ghiChu)}
            onCancelRevise={() => setSuaId(null)}
          />
        ) : (
          <button
            key={p.id}
            type="button"
            data-testid={`ho-so-thu-gon-${p.id}`}
            onClick={() => setMoId(p.id)}
            className={cn(
              'flex w-full items-center justify-between gap-2 rounded-lg border bg-card px-3 text-left hover:bg-accent',
              lon ? 'min-h-12 text-[16px]' : 'py-2 text-sm',
            )}
          >
            <span className="truncate">{p.tieu_de || p.nhan_chu_de}</span>
            <span className="flex shrink-0 items-center gap-1 text-xs text-muted-foreground">
              Đọc và duyệt
              <ChevronDown className="size-4" aria-hidden="true" />
            </span>
          </button>
        ),
      )}
      {loi ? (
        <p role="alert" className="text-sm font-medium text-destructive">
          {loi}
        </p>
      ) : null}
    </section>
  );
}
