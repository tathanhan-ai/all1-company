// typescript ~5.9 / src/portal-v2/components/onboarding/InterviewChatV2.tsx / Claude-led onboarding interview (docs/21 §6.2)
import { normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Check, CircleDashed, Loader2, MessageSquareText, Send, Sparkles } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import {
  fetchInterviewSnapshot,
  INTERVIEW_API,
  INTERVIEW_POLL_MS,
  type InterviewMessage,
  type InterviewProposal,
  type InterviewSnapshot,
  type InterviewTopicStatus,
  isAwaitingClaude,
} from './interviewApi.js';

const FINAL_TOPIC = 'tong_ket';

const TOPIC_STATUS_LABEL: Record<InterviewTopicStatus, string> = {
  chua: 'Chưa hỏi',
  dang_hoi: 'Đang hỏi',
  cho_duyet: 'Chờ chủ duyệt',
  da_duyet: 'Đã duyệt',
};

const PROPOSAL_STATUS_LABEL: Record<string, string> = {
  cho_duyet: 'Chờ duyệt',
  da_duyet: 'Đã duyệt',
  can_sua: 'Đã yêu cầu sửa',
  tu_choi: 'Đã từ chối',
  thay_the: 'Đã có bản mới',
};

interface InterviewChatV2Props {
  onSwitchToForm: () => void;
  onFinished: () => void;
}

export function InterviewChatV2({ onSwitchToForm, onFinished }: InterviewChatV2Props) {
  const [snap, setSnap] = useState<InterviewSnapshot | null>(null);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [revisingId, setRevisingId] = useState<number | null>(null);
  const [revisionNote, setRevisionNote] = useState('');
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const refresh = useCallback(async () => {
    const next = await fetchInterviewSnapshot();
    if (next?.ok) setSnap(next);
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), INTERVIEW_POLL_MS);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const messages = useMemo(() => snap?.tin_nhan ?? [], [snap]);
  const proposals = useMemo(() => new Map((snap?.de_xuat ?? []).map((p) => [p.id, p])), [snap]);
  const lastKey = messages[messages.length - 1]?.khoa;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' });
  }, [lastKey]);

  const online = snap?.truc_ban.online ?? false;
  const awaiting = isAwaitingClaude(messages);
  const finalApproved = (snap?.de_xuat ?? []).some(
    (p) => p.chu_de === FINAL_TOPIC && p.trang_thai === 'da_duyet',
  );

  const send = async (path: string, payload: unknown) => {
    setSending(true);
    setError(null);
    const res = await postJson<{ ok?: boolean; detail?: string }>(path, payload);
    setSending(false);
    if (!res.ok) {
      setError(typeof res.data.detail === 'string' ? res.data.detail : 'Không gửi được, thử lại.');
      return false;
    }
    void refresh();
    return true;
  };

  const sendMessage = async () => {
    const text = normalizeNfc(draft).trim();
    if (!text || sending) return;
    if (await send(`${INTERVIEW_API}/tin-nhan`, { noi_dung: text })) setDraft('');
  };

  const decide = async (id: number, quyetDinh: 'duyet' | 'sua' | 'tu_choi', ghiChu = '') => {
    if (
      await send(`/api/v5/de-xuat/${id}/quyet-dinh`, { quyet_dinh: quyetDinh, ghi_chu: ghiChu })
    ) {
      setRevisingId(null);
      setRevisionNote('');
    }
  };

  return (
    <div className="flex flex-col gap-3" data-testid="interview-chat">
      <div className="flex flex-wrap gap-1.5" aria-label="Tiến độ 6 chủ đề">
        {(snap?.chu_de ?? []).map((t) => (
          <span
            key={t.chu_de}
            title={TOPIC_STATUS_LABEL[t.trang_thai]}
            className={cn(
              'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px]',
              t.trang_thai === 'da_duyet' && 'border-primary bg-primary/10 text-primary',
              t.trang_thai === 'cho_duyet' && 'border-amber-500/60 bg-amber-500/10',
              t.trang_thai === 'dang_hoi' && 'border-foreground/40 font-semibold',
              t.trang_thai === 'chua' && 'text-muted-foreground',
            )}
          >
            {t.trang_thai === 'da_duyet' ? (
              <Check className="size-3" />
            ) : (
              <CircleDashed className="size-3" />
            )}
            {t.nhan}
          </span>
        ))}
      </div>

      {!online ? (
        <div className="rounded-lg border border-amber-500/50 bg-amber-500/10 p-2.5 text-xs">
          Trực ban chưa trực: mở Claude Desktop, vào đoạn chat CEO của công ty và gõ{' '}
          <code>/truc-ban</code>. Tin nhắn vẫn được xếp hàng và Claude trả lời khi vào ca.{' '}
          <button type="button" className="underline" onClick={onSwitchToForm}>
            Dùng biểu mẫu cố định
          </button>
        </div>
      ) : null}

      <div className="h-[46vh] overflow-y-auto rounded-xl border bg-muted/20 p-3">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-center">
            <MessageSquareText className="size-8 text-muted-foreground" />
            <p className="max-w-sm text-sm text-muted-foreground">
              Claude sẽ hỏi bạn về doanh nghiệp qua 6 chủ đề, khoảng 15 phút. Có website, fanpage
              hay bảng giá thì dán vào để Claude đọc trước và hỏi ít hơn.
            </p>
            <Button
              type="button"
              size="sm"
              disabled={sending}
              onClick={() => void send(`${INTERVIEW_API}/bat-dau`, {})}
            >
              <Sparkles className="size-4" />
              Bắt đầu phỏng vấn
            </Button>
          </div>
        ) : (
          <div className="space-y-2.5">
            {messages.map((m) => {
              const proposal = m.de_xuat_id !== null ? proposals.get(m.de_xuat_id) : undefined;
              if (m.tu === 'claude' && m.loai === 'de_xuat' && proposal) {
                return (
                  <ProposalCard
                    key={m.khoa}
                    proposal={proposal}
                    busy={sending}
                    revising={revisingId === proposal.id}
                    revisionNote={revisionNote}
                    onRevisionNote={setRevisionNote}
                    onApprove={() => void decide(proposal.id, 'duyet')}
                    onReject={() => void decide(proposal.id, 'tu_choi')}
                    onStartRevise={() => {
                      setRevisingId(proposal.id);
                      setRevisionNote('');
                    }}
                    onSubmitRevise={() => void decide(proposal.id, 'sua', revisionNote)}
                    onCancelRevise={() => setRevisingId(null)}
                  />
                );
              }
              return <MessageBubble key={m.khoa} message={m} />;
            })}
            {awaiting ? (
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-3.5 animate-spin" />
                {online ? 'Claude đang đọc và soạn câu hỏi…' : 'Đang chờ Trực ban vào ca…'}
              </div>
            ) : null}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {finalApproved ? (
        <div className="flex items-center justify-between gap-2 rounded-lg border border-primary/50 bg-primary/10 p-2.5 text-xs">
          <span>Hồ sơ và đội hình đã duyệt. Claude đang ghi wiki và mở đoạn chat các phòng.</span>
          <Button type="button" size="sm" onClick={onFinished}>
            Xong
          </Button>
        </div>
      ) : null}

      {error ? <p className="text-xs text-destructive">{error}</p> : null}

      <div className="flex items-end gap-2">
        <Textarea
          value={draft}
          placeholder="Trả lời Claude, hoặc dán link website / fanpage / bảng giá…"
          className="max-h-40 min-h-[44px] text-sm"
          onChange={(ev) => setDraft(ev.target.value)}
          onKeyDown={(ev) => {
            if (ev.key === 'Enter' && !ev.shiftKey && !ev.nativeEvent.isComposing) {
              ev.preventDefault();
              void sendMessage();
            }
          }}
        />
        <Button
          type="button"
          size="sm"
          className="min-h-[44px]"
          disabled={sending || !draft.trim()}
          onClick={() => void sendMessage()}
          aria-label="Gửi"
        >
          <Send className="size-4" />
        </Button>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: InterviewMessage }) {
  const mine = message.tu !== 'claude';
  return (
    <div className={cn('flex', mine ? 'justify-end' : 'justify-start')}>
      <div
        className={cn(
          'max-w-[85%] rounded-2xl px-3 py-2 text-sm whitespace-pre-wrap',
          mine ? 'bg-primary text-primary-foreground' : 'border bg-card',
          message.tu === 'he_thong' && 'bg-muted text-foreground italic',
          message.loai === 'loi' && 'border-destructive/60',
        )}
      >
        {message.noi_dung}
        {mine && !message.da_nhan ? (
          <div className="mt-1 text-[10px] opacity-70">Đang chờ Claude nhận…</div>
        ) : null}
      </div>
    </div>
  );
}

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

function ProposalCard({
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
