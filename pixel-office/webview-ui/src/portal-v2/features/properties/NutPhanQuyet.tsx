// typescript ~5.9 / src/portal-v2/features/properties/NutPhanQuyet.tsx / Nút Duyệt, Yêu cầu sửa, Bác bỏ của chủ (dùng ở cột Thuộc tính và Hộp thư)
import { loiGhi } from '@v2/api/phieuApi.js';
import { normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { Button } from '@v2/components/ui/button.js';
import { Input } from '@v2/components/ui/input.js';
import { useState } from 'react';

import { rejectClick, VERDICT_HINT, verdictAllowed } from './issueVerdict.js';

export interface NutPhanQuyetProps {
  ma: string;
  trangThaiGoc: string;
  /** Tiền tố `data-testid`: `issue` ở cột Thuộc tính, `inbox-<mã>` ở Hộp thư. */
  tienTo: string;
  onDone: () => void;
}

export function NutPhanQuyet({ ma, trangThaiGoc, tienTo, onDone }: NutPhanQuyetProps) {
  const canVerdict = verdictAllowed(trangThaiGoc);
  const [revise, setRevise] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [rejectArmed, setRejectArmed] = useState(false);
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
        `/api/v4/tasks/${encodeURIComponent(ma)}/ceo-verdict`,
        { verdict: v, note: v === 'SỬA' ? normalizeNfc(revise.trim()) : '' },
      );
      if (!res.ok) {
        setError(loiGhi(res.status, res.data.detail, 'Không cập nhật được phán quyết cho phiếu này.'));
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

  return (
    <div className="space-y-2">
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          className="flex-1"
          data-testid={`${tienTo}-action-approve`}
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
            data-testid={`${tienTo}-action-reject-confirm`}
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
            data-testid={`${tienTo}-action-reject`}
            disabled={busy || !canVerdict}
            onClick={onReject}
          >
            Bác bỏ
          </Button>
        )}
      </div>
      <Input
        data-testid={`${tienTo}-revise-note`}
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
        data-testid={`${tienTo}-action-revise`}
        disabled={busy || !canVerdict}
        onClick={() => void verdict('SỬA')}
      >
        Yêu cầu sửa
      </Button>
      {canVerdict ? null : (
        <p data-testid={`${tienTo}-verdict-hint`} className="text-xs text-muted-foreground">
          {VERDICT_HINT}
        </p>
      )}
      {error ? (
        <p data-testid={`${tienTo}-action-error`} className="text-xs text-red-400" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
