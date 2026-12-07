// typescript ~5.9 / src/portal-v2/features/approvals/TelegramPairCard.tsx / Ghép bot Telegram của chủ (docs/21 giai đoạn 5)
import { getJson, postJson } from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@v2/components/ui/card.js';
import { Smartphone } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

export interface TelegramStatus {
  da_co_token: boolean;
  bot: string;
  da_ghep: boolean;
  ten_chu: string;
  dang_cho_ghep: boolean;
}

interface PairCode {
  ma: string;
  bot: string;
  giay: number;
}

export function TelegramPairCard() {
  const [status, setStatus] = useState<TelegramStatus | null>(null);
  const [code, setCode] = useState<PairCode | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const res = await getJson<{ ok: boolean } & TelegramStatus>('/api/v5/telegram');
    if (res) setStatus(res);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  // While a code is shown, watch for the owner's /start so the card turns green by itself.
  useEffect(() => {
    if (!code || status?.da_ghep) return;
    const timer = window.setInterval(() => void load(), 5000);
    return () => window.clearInterval(timer);
  }, [code, status?.da_ghep, load]);

  const makeCode = async () => {
    setBusy(true);
    setError('');
    try {
      const res = await postJson<{ ok?: boolean; ma?: string; bot?: string; giay?: number; detail?: string }>(
        '/api/v5/telegram/ma-ghep',
        {},
      );
      if (res.ok && res.data.ma) {
        setCode({ ma: res.data.ma, bot: res.data.bot ?? '', giay: res.data.giay ?? 600 });
        await load();
      } else {
        setError(res.data.detail ?? 'Chưa tạo được mã ghép.');
      }
    } finally {
      setBusy(false);
    }
  };

  if (!status) return null;

  return (
    <Card data-testid="telegram-pair-card">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Smartphone className="size-4" aria-hidden="true" />
          Duyệt trên điện thoại qua Telegram
          {status.da_ghep ? (
            <Badge className="text-xs">Đã ghép{status.ten_chu ? ` · ${status.ten_chu}` : ''}</Badge>
          ) : (
            <Badge variant="secondary" className="text-xs">
              Chưa ghép
            </Badge>
          )}
        </CardTitle>
        <CardDescription className="text-xs">
          Bot gửi thẻ Làn Đỏ mới (Duyệt phải bấm xác nhận lần hai), nhận chỉ đạo gửi Trực ban và báo khi Trực ban cần
          anh/chị.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-xs">
        {!status.da_co_token ? (
          <p className="text-muted-foreground" data-testid="telegram-need-token">
            Chưa cài bot. Trên Telegram nhắn @BotFather lệnh /newbot để lấy token, rồi trên máy chạy văn phòng mở
            PowerShell: <code>deploy\windows-vps\telegram.ps1 -CaiToken</code> và <code>-Bat</code>.
          </p>
        ) : status.da_ghep ? (
          <p className="text-muted-foreground">
            Bot @{status.bot} chỉ nghe tài khoản đã ghép. Muốn đổi tài khoản: tạo mã mới và nhắn từ tài khoản kia.
          </p>
        ) : (
          <p className="text-muted-foreground">Bot @{status.bot} đã sẵn sàng. Tạo mã rồi nhắn mã đó cho bot.</p>
        )}
        {code && !status.da_ghep ? (
          <p className="rounded-md border px-3 py-2 font-medium" data-testid="telegram-pair-code">
            Trong {Math.round(code.giay / 60)} phút, mở Telegram và nhắn cho @{code.bot}:{' '}
            <code className="select-all">/start {code.ma}</code>
          </p>
        ) : null}
        {error ? <p className="text-destructive">{error}</p> : null}
        {status.da_co_token ? (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => void makeCode()} data-testid="telegram-make-code">
            {status.da_ghep ? 'Ghép lại tài khoản khác' : 'Tạo mã ghép'}
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}
