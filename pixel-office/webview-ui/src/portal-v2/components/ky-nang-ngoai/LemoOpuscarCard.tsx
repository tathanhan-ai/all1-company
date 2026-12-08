// typescript ~5.9 / src/portal-v2/components/ky-nang-ngoai/LemoOpuscarCard.tsx / Nút cài kỹ năng phim phong cách Lemo-Opuscar (docs/26)
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
import { Input } from '@v2/components/ui/input.js';
import { useCallback, useEffect, useState } from 'react';

import {
  fetchLemoOpuscarStatus,
  installLemoOpuscar,
  LEMO_OPUSCAR_LOG_LINES,
  LEMO_OPUSCAR_POLL_MS,
  type LemoOpuscarStatus,
  lemoOpuscarView,
} from './lemoOpuscarApi.js';

const TONE_VARIANT = {
  ready: 'default',
  busy: 'secondary',
  error: 'destructive',
  idle: 'outline',
} as const;

export interface LemoOpuscarCardProps {
  /** Trạng thái ban đầu (test, hoặc trang đã có sẵn); không có thì thẻ tự đọc. */
  initialStatus?: LemoOpuscarStatus | null;
  fetchImpl?: typeof fetch;
}

/**
 * Thẻ "Kỹ năng phim phong cách": VanPhongAI không mang theo tài liệu của LemoLab; chủ doanh nghiệp đọc điều khoản,
 * tick đồng ý rồi bấm Cài, máy chủ tải thẳng từ kho của LemoLab cho chính công ty này (lemo_opuscar_routes.py).
 */
export function LemoOpuscarCard({ initialStatus = null, fetchImpl = fetch }: LemoOpuscarCardProps) {
  const [status, setStatus] = useState<LemoOpuscarStatus | null>(initialStatus);
  const [agreed, setAgreed] = useState(false);
  const [name, setName] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const s = await fetchLemoOpuscarStatus(fetchImpl);
    if (s) setStatus(s);
  }, [fetchImpl]);

  const view = lemoOpuscarView(status);
  const busy = view.tone === 'busy';

  useEffect(() => {
    if (!initialStatus) void refresh();
  }, [initialStatus, refresh]);

  useEffect(() => {
    if (!busy) return undefined;
    const id = window.setInterval(() => void refresh(), LEMO_OPUSCAR_POLL_MS);
    return () => window.clearInterval(id);
  }, [busy, refresh]);

  const onInstall = async () => {
    setSending(true);
    setError(null);
    const res = await installLemoOpuscar(name, fetchImpl);
    setSending(false);
    if (!res.ok) {
      setError(res.data?.detail ?? 'Máy chủ không nhận lệnh cài.');
      return;
    }
    await refresh();
  };

  const log = (status?.viec?.nhat_ky ?? []).slice(-LEMO_OPUSCAR_LOG_LINES);

  return (
    <Card className="py-4" data-testid="lemo-opuscar-card">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm font-semibold">
          Kỹ năng phim phong cách (Lemo-Opuscar)
        </CardTitle>
        <CardDescription className="text-xs">
          100 phong cách phim làm bằng code cho vai Sản xuất video. Bộ phong cách của LemoLab, không
          thuộc VanPhongAI.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-xs">
        <div className="flex items-center gap-2">
          <Badge variant={TONE_VARIANT[view.tone]}>{view.label}</Badge>
          {status?.thu_vien_commit ? (
            <span className="text-muted-foreground">bản {status.thu_vien_commit.slice(0, 7)}</span>
          ) : null}
        </div>
        {view.detail ? <p className="text-destructive">{view.detail}</p> : null}
        {view.missingTools.length > 0 ? (
          <p className="text-destructive">
            Máy thiếu {view.missingTools.join(', ')}. Cài Git for Windows (đi kèm Claude Code) và
            phần node của bộ cài VanPhongAI trước.
          </p>
        ) : null}
        {status?.dieu_khoan ? <p className="text-muted-foreground">{status.dieu_khoan}</p> : null}
        {log.length > 0 ? (
          <pre className="max-h-40 overflow-auto rounded-md bg-muted p-2 text-xs whitespace-pre-wrap">
            {log.join('\n')}
          </pre>
        ) : null}
        {view.canInstall ? (
          <div className="space-y-2">
            <label className="flex items-start gap-2">
              <Checkbox
                checked={agreed}
                onCheckedChange={(v) => setAgreed(v === true)}
                aria-label="Đồng ý điều khoản của LemoLab"
              />
              <span>
                Tôi đã đọc và đồng ý điều khoản của LemoLab; công ty chỉ dùng để làm phim của chính
                mình.
              </span>
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Tên người đồng ý (ghi vào quyet-dinh/)"
              aria-label="Tên người đồng ý"
            />
          </div>
        ) : null}
        {error ? <p className="text-destructive">{error}</p> : null}
      </CardContent>
      {view.canInstall ? (
        <CardFooter>
          <Button disabled={!agreed || sending} onClick={() => void onInstall()}>
            {sending ? 'Đang gửi...' : 'Cài cho công ty này'}
          </Button>
        </CardFooter>
      ) : null}
    </Card>
  );
}
