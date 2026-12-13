// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Telegram.test.tsx / vitest
import {
  caiBot,
  docMaGhep,
  taoQrGhep,
  TELEGRAM_API,
  type TelegramStatus,
  telegramView,
  timMaBot,
} from '@v2/components/telegram/telegramApi.js';
import { TelegramCard } from '@v2/components/telegram/TelegramCard.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const MA = `123456789:${'A'.repeat(35)}`;

function status(partial: Partial<TelegramStatus> = {}): TelegramStatus {
  return {
    ok: true,
    da_co_token: true,
    bot: 'vanphong_bot',
    da_ghep: true,
    ten_chu: 'An',
    dang_cho_ghep: false,
    bat: true,
    giu_song: true,
    dang_chay: true,
    loi: '',
    ...partial,
  };
}

describe('Bot Telegram (thẻ Cài đặt)', () => {
  it('nhãn theo trạng thái bot', () => {
    expect(telegramView(null).tone).toBe('idle');
    expect(telegramView(status({ da_co_token: false, bat: false })).label).toBe('Chưa cài');
    expect(telegramView(status({ bat: false, dang_chay: false })).label).toBe('Đang tắt');
    expect(telegramView(status({ loi: 'Unauthorized', dang_chay: false })).tone).toBe('error');
    expect(telegramView(status({ giu_song: false, dang_chay: false })).tone).toBe('busy');
    expect(telegramView(status({ da_ghep: false })).label).toBe('Chờ ghép điện thoại');
    expect(telegramView(status())).toEqual({ label: 'Đang chạy', tone: 'ready' });
  });

  it('lấy đúng mã khi dán cả tin nhắn của @BotFather, không đoán khi có hai mã', () => {
    expect(timMaBot(`Use this token to access the HTTP API:\n${MA}\nKeep your token secure`)).toBe(
      MA,
    );
    expect(timMaBot('không có mã')).toBe('');
    expect(timMaBot(`${MA} 987654321:${'B'.repeat(35)}`)).toBe('');
  });

  it('chưa cài: chỉ một ô nhập, ô ẩn, không có lệnh PowerShell', () => {
    const html = renderToStaticMarkup(
      <TelegramCard
        initialStatus={status({ da_co_token: false, bat: false })}
        hostname="127.0.0.1"
      />,
    );
    expect(html.match(/<input/g)).toHaveLength(1);
    expect(html).toMatch(/type="password"/);
    expect(html).toContain('Cài bot');
    expect(html).not.toContain('.ps1');
  });

  it('có mã ghép còn hạn thì hiện cách ghép; hết hạn thì ẩn', () => {
    const ghep = docMaGhep({
      ma: '123456',
      bot: 'vanphong_bot',
      giay: 600,
      lien_ket: 'https://t.me/vanphong_bot?start=123456',
    });
    const ve = (dang_cho_ghep: boolean) =>
      renderToStaticMarkup(
        <TelegramCard
          initialStatus={status({ da_ghep: false, dang_cho_ghep })}
          initialGhep={ghep}
          hostname="localhost"
        />,
      );
    expect(ve(true)).toContain('/start 123456');
    expect(ve(false)).not.toContain('/start 123456');
    expect(ve(false)).toContain('Ghép điện thoại');
  });

  it('qua tunnel: chỉ xem, ô nhập và nút đều khoá', () => {
    const html = renderToStaticMarkup(
      <TelegramCard initialStatus={status()} hostname="office.vi-du.vn" />,
    );
    expect(html).toContain('chỉ xem được');
    expect(html.match(/<button/g)?.length).toBe(html.match(/<button[^>]*disabled=""/g)?.length);
  });

  it('gửi mã đúng đường; QR chỉ nhận liên kết ghép t.me', async () => {
    const goi: string[] = [];
    const fakeFetch = (async (url: string, init?: RequestInit) => {
      goi.push(`${url} ${String(init?.body)}`);
      return new Response('{"ok":true}', { status: 200 });
    }) as unknown as typeof fetch;
    await caiBot(MA, fakeFetch);
    expect(goi).toEqual([`${TELEGRAM_API}/cai {"ma":"${MA}"}`]);
    expect(
      (await taoQrGhep('https://t.me/vanphong_bot?start=123456'))?.startsWith('data:image'),
    ).toBe(true);
    expect(await taoQrGhep('https://khac.vn/?start=123456')).toBeNull();
  });
});
