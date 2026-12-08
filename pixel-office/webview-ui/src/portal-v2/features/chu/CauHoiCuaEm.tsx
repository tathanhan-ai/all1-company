// typescript ~5.9 / src/portal-v2/features/chu/CauHoiCuaEm.tsx / Một câu AI hỏi chủ shop: lời thường, nút to
import {
  answeredCount,
  buildAnswers,
  toggleSelection,
} from '@v2/components/decisions/decisionAnswers.js';
import { cn } from '@v2/lib/utils.js';
import { Check } from 'lucide-react';
import { useState } from 'react';

import type {
  VnPendingQuestionBatch,
  VnQuestionFile,
} from '../../../hooks/useExtensionMessages.js';

export interface CauHoiCuaEmProps {
  batch: VnPendingQuestionBatch;
  dangGui?: boolean;
  onTraLoi: (questionId: string, answers: Record<string, string>) => void;
}

function TepKem({ tep }: { tep: VnQuestionFile }) {
  if (!tep.url) return <p className="break-all">{tep.ten}</p>;
  if (tep.loai === 'hinh') {
    return (
      <img
        src={tep.url}
        alt="Ảnh em gửi kèm"
        loading="lazy"
        className="w-full rounded-lg border"
      />
    );
  }
  if (tep.loai === 'video') {
    return (
      <video
        src={tep.url}
        controls
        playsInline
        preload="metadata"
        className="w-full rounded-lg bg-black"
      />
    );
  }
  if (tep.loai === 'am_thanh') return <audio src={tep.url} controls className="w-full" />;
  return (
    <a
      href={tep.url}
      target="_blank"
      rel="noreferrer"
      className="flex min-h-12 items-center break-all underline"
    >
      {`Mở ${tep.ten}`}
    </a>
  );
}

export function CauHoiCuaEm({ batch, dangGui = false, onTraLoi }: CauHoiCuaEmProps) {
  // Không chọn sẵn đáp án nào: chủ shop phải tự bấm.
  const [chon, setChon] = useState<Record<number, string[]>>({});
  const [loiNhan, setLoiNhan] = useState<Record<number, string>>({});
  const du = answeredCount(batch, chon, loiNhan) === batch.questions.length;

  return (
    <section className="space-y-3 rounded-xl border bg-card p-4" data-testid="chu-cau-hoi">
      {batch.loi_kem ? <p>{batch.loi_kem}</p> : null}
      {batch.tep_kem?.map((tep) => (
        <TepKem key={tep.url ?? tep.ten} tep={tep} />
      ))}
      {batch.questions.map((q, i) => {
        const nhieu = Boolean(q.multiSelect);
        return (
          <div key={q.question} className="space-y-2">
            <h3 className="font-semibold whitespace-pre-wrap">{q.question}</h3>
            {nhieu ? <p className="text-[16px] text-muted-foreground">Chọn được nhiều</p> : null}
            <div
              role={nhieu ? 'group' : 'radiogroup'}
              aria-label={q.question}
              className="flex flex-col gap-2"
            >
              {q.options.map((opt) => {
                const daChon = (chon[i] ?? []).includes(opt.label);
                return (
                  <button
                    key={opt.label}
                    type="button"
                    role={nhieu ? 'checkbox' : 'radio'}
                    aria-checked={daChon}
                    disabled={dangGui}
                    onClick={() =>
                      setChon((truoc) => ({
                        ...truoc,
                        [i]: toggleSelection(truoc[i] ?? [], opt.label, nhieu),
                      }))
                    }
                    className={cn(
                      'flex min-h-12 w-full items-center gap-2 rounded-xl border px-3 py-2 text-start',
                      daChon && 'border-primary bg-primary/10',
                    )}
                  >
                    <span className="flex size-6 shrink-0 items-center justify-center rounded-full border">
                      {daChon ? <Check className="size-4" /> : null}
                    </span>
                    <span>
                      <span className="block font-medium">{opt.label}</span>
                      {opt.description ? (
                        <span className="block text-[16px] text-muted-foreground">
                          {opt.description}
                        </span>
                      ) : null}
                    </span>
                  </button>
                );
              })}
            </div>
            <textarea
              value={loiNhan[i] ?? ''}
              onChange={(e) => setLoiNhan((truoc) => ({ ...truoc, [i]: e.target.value }))}
              aria-label="Nhắn thêm cho em"
              placeholder="Nhắn thêm cho em (không bắt buộc)"
              className="min-h-16 w-full rounded-xl border bg-background px-3 py-2 text-[17px]"
            />
          </div>
        );
      })}
      <button
        type="button"
        disabled={dangGui || !du}
        data-testid="chu-gui-tra-loi"
        onClick={() => onTraLoi(batch.question_id, buildAnswers(batch, chon, loiNhan))}
        className="min-h-12 w-full rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-50"
      >
        {dangGui ? 'Đang gửi…' : 'Gửi cho em'}
      </button>
    </section>
  );
}
