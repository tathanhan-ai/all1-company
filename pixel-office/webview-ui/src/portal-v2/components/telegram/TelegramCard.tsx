// typescript ~5.9 / src/portal-v2/components/telegram/TelegramCard.tsx / Thẻ "Bot Telegram" trong trang Cài đặt
import { laTrenMayChu, loiTu } from '@v2/components/tu-xa/tuXaApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import { useCallback, useEffect, useState } from 'react';

import {
  batBot,
  caiBot,
  docMaGhep,
  fetchTelegram,
  type MaGhep,
  taoMaGhep,
  taoQrGhep,
  TELEGRAM_POLL_MS,
  type TelegramStatus,
  telegramView,
  timMaBot,
} from './telegramApi.js';

const TONE_VARIANT = {
  ready: 'default',
  busy: 'secondary',
  error: 'destructive',
  idle: 'outline',
} as const;

export interface TelegramCardProps {
  initialStatus?: TelegramStatus | null;
  initialGhep?: MaGhep | null;
  /** Mặc định đọc `window.location.hostname`; test truyền vào. */
  hostname?: string;
  fetchImpl?: typeof fetch;
}

/**
 * Cài bot Telegram của chủ: dán mã của @BotFather là máy tự kiểm, lưu, bật bot và hiện mã QR để ghép điện thoại.
 * Ghép được Telegram là duyệt thay chủ được, nên mọi nút đổi chỉ dùng ngay trên máy chủ (cổng 3100 cũng chặn).
 */
export function TelegramCard({
  initialStatus = null,
  initialGhep = null,
  hostname,
  fetchImpl = fetch,
}: TelegramCardProps) {
  const trenMay = laTrenMayChu(
    hostname ?? (typeof window !== 'undefined' ? window.location.hostname : ''),
  );
  const [status, setStatus] = useState<TelegramStatus | null>(initialStatus);
  const [ma, setMa] = useState('');
  const [doiBot, setDoiBot] = useState(false);
  const [ghep, setGhep] = useState<MaGhep | null>(initialGhep);
  const [qr, setQr] = useState<string | null>(null);
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  const [bao, setBao] = useState('');

  const refresh = useCallback(async () => {
    const s = await fetchTelegram(fetchImpl);
    if (s) setStatus(s);
  }, [fetchImpl]);

  useEffect(() => {
    if (!initialStatus) void refresh();
    const id = setInterval(() => void refresh(), TELEGRAM_POLL_MS);
    return () => clearInterval(id);
  }, [initialStatus, refresh]);

  const lienKet = ghep?.lien_ket ?? '';
  useEffect(() => {
    let conDung = true;
    setQr(null);
    if (lienKet) {
      void taoQrGhep(lienKet).then((anh) => {
        if (conDung) setQr(anh);
      });
    }
    return () => {
      conDung = false;
    };
  }, [lienKet]);

  async function lam(
    viec: () => Promise<{ ok: boolean; status: number; data: Record<string, unknown> }>,
    xong: string,
  ): Promise<Record<string, unknown> | null> {
    setDangGui(true);
    setLoi('');
    setBao('');
    try {
      const kq = await viec();
      if (!kq.ok) {
        setLoi(loiTu(kq));
        return null;
      }
      await refresh();
      setBao(xong);
      return kq.data;
    } finally {
      setDangGui(false);
    }
  }

  async function cai() {
    const data = await lam(() => caiBot(ma, fetchImpl), '');
    if (!data) return;
    setMa('');
    setDoiBot(false);
    setGhep(docMaGhep(data['ghep']));
  }

  async function ghepLai() {
    const data = await lam(() => taoMaGhep(fetchImpl), '');
    if (data) setGhep(docMaGhep(data));
  }

  const view = telegramView(status);
  const khoaDoi = !trenMay || dangGui;
  const hienNhapMa = status !== null && (!status.da_co_token || doiBot);
  // Máy chủ xoá mã ghép khi chủ đã bấm Bắt đầu, khi quá 10 phút hoặc khi gõ sai nhiều lần.
  const hienMaGhep = Boolean(ghep) && Boolean(status?.dang_cho_ghep) && !hienNhapMa;

  return (
    <Card className="py-4" data-testid="v2-telegram-card">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-sm font-semibold">Bot Telegram</CardTitle>
          <Badge variant={TONE_VARIANT[view.tone]} className="text-[11px]">
            {view.label}
          </Badge>
        </div>
        <CardDescription className="text-xs">
          Bot chỉ nhắn khi địa chỉ web đổi hoặc có việc chờ anh/chị duyệt. Anh/chị cũng giao việc cho
          CEO được ngay trong Telegram. Bot chỉ nghe đúng một tài khoản là của anh/chị.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        {!trenMay ? (
          <p className="rounded-md bg-muted p-2 text-xs" role="note">
            Anh/chị đang vào từ xa: chỉ xem được. Cài bot và ghép điện thoại phải làm ngay trên máy
            chủ.
          </p>
        ) : null}

        {hienNhapMa ? (
          <section className="space-y-2">
            <ol className="list-decimal space-y-1 pl-4 text-xs text-muted-foreground">
              <li>
                Mở{' '}
                <a
                  className="text-primary underline"
                  href="https://t.me/BotFather"
                  target="_blank"
                  rel="noreferrer"
                >
                  @BotFather
                </a>{' '}
                trên Telegram, gửi <code>/newbot</code>, đặt tên cho bot.
              </li>
              <li>Chép tin nhắn có mã bot mà @BotFather trả lời, dán vào ô dưới.</li>
            </ol>
            <form
              className="space-y-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (!khoaDoi && ma.trim()) void cai();
              }}
            >
              <div className="space-y-1">
                <Label htmlFor="telegram-ma">Mã bot</Label>
                <Input
                  id="telegram-ma"
                  type="password"
                  autoComplete="off"
                  placeholder="Dán mã, hoặc cả tin nhắn của @BotFather"
                  value={ma}
                  disabled={khoaDoi}
                  onChange={(e) => setMa(e.target.value)}
                  onPaste={(e) => {
                    // Ô một dòng bỏ dấu xuống dòng khi dán cả tin nhắn, làm mã dính vào chữ sau nó: tự lấy đúng mã.
                    const thay = timMaBot(e.clipboardData.getData('text'));
                    if (thay) {
                      e.preventDefault();
                      setMa(thay);
                    }
                  }}
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="submit" size="sm" disabled={khoaDoi || !ma.trim()}>
                  {dangGui ? 'Đang hỏi Telegram...' : 'Cài bot'}
                </Button>
                {doiBot ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={dangGui}
                    onClick={() => {
                      setDoiBot(false);
                      setMa('');
                      setLoi('');
                    }}
                  >
                    Thôi
                  </Button>
                ) : null}
              </div>
            </form>
            {doiBot ? (
              <p className="text-xs text-muted-foreground">
                Dán mã của bot khác thì phải ghép lại điện thoại.
              </p>
            ) : null}
          </section>
        ) : null}

        {hienMaGhep && ghep ? (
          <section
            className="flex flex-wrap items-start gap-4 rounded-md border p-3"
            data-testid="v2-telegram-ghep"
          >
            {qr ? (
              <img
                src={qr}
                alt={`Mã QR mở bot @${ghep.bot}`}
                width={176}
                height={176}
                className="rounded-md border bg-white p-1"
                data-testid="v2-telegram-qr"
              />
            ) : null}
            <div className="min-w-52 flex-1 space-y-2 text-xs">
              <p className="text-sm font-medium">Ghép điện thoại của anh/chị</p>
              <p>
                Quét mã bằng camera điện thoại, Telegram mở bot @{ghep.bot}, bấm <b>Bắt đầu</b>{' '}
                (Start).
              </p>
              <p className="text-muted-foreground">
                Không quét được thì nhắn cho @{ghep.bot}:{' '}
                <code className="select-all">/start {ghep.ma}</code>
              </p>
              {ghep.lien_ket ? (
                <p>
                  <a
                    className="text-primary underline"
                    href={ghep.lien_ket}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Mở bằng Telegram trên máy này
                  </a>
                </p>
              ) : null}
              <p className="text-muted-foreground">
                Mã dùng một lần, hết hạn sau {Math.round(ghep.giay / 60)} phút. Ghép xong thẻ tự
                đổi.
              </p>
            </div>
          </section>
        ) : null}

        {status?.da_co_token && !hienNhapMa ? (
          <>
            {!hienMaGhep ? (
              <p className="text-xs" data-testid="v2-telegram-trang-thai">
                {status.da_ghep
                  ? `Bot @${status.bot} đã ghép với ${status.ten_chu || 'tài khoản của anh/chị'}.`
                  : `Bot @${status.bot} đã cài, chưa ghép điện thoại nào. Bấm Ghép điện thoại để lấy mã.`}
              </p>
            ) : null}
            {status.bat && status.loi ? (
              <p className="text-xs text-destructive" role="alert">
                {status.loi}
              </p>
            ) : null}
            {status.bat && !status.giu_song ? (
              <p className="text-xs text-muted-foreground">
                Bot thường lên trong 2 phút. Lâu hơn thì khởi động lại máy chủ, hoặc báo người cài
                đặt kiểm tác vụ AI-Office-Telegram.
              </p>
            ) : null}
            <section className="flex flex-wrap items-center gap-2 border-t pt-3">
              {status.bat ? (
                <Button
                  type="button"
                  size="sm"
                  variant={status.da_ghep ? 'outline' : 'default'}
                  disabled={khoaDoi}
                  onClick={() => void ghepLai()}
                >
                  {status.da_ghep
                    ? 'Ghép điện thoại khác'
                    : hienMaGhep
                      ? 'Tạo mã mới'
                      : 'Ghép điện thoại'}
                </Button>
              ) : null}
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={khoaDoi}
                onClick={() => {
                  setDoiBot(true);
                  setBao('');
                  setLoi('');
                }}
              >
                Đổi bot
              </Button>
              <Button
                type="button"
                size="sm"
                variant={status.bat ? 'destructive' : 'default'}
                disabled={khoaDoi}
                onClick={() =>
                  void lam(
                    () => batBot(!status.bat, fetchImpl),
                    status.bat ? 'Đã tắt bot. Mã bot vẫn giữ.' : 'Đã bật, bot lên trong vài giây.',
                  )
                }
              >
                {status.bat ? 'Tắt bot' : 'Bật bot'}
              </Button>
            </section>
          </>
        ) : null}

        {loi ? (
          <p className="text-xs text-destructive" role="alert">
            {loi}
          </p>
        ) : null}
        {bao ? (
          <p className="text-xs text-primary" role="status">
            {bao}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
