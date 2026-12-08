// typescript ~5.9 / pixel-office/webview-ui/test/portalV2LemoOpuscar.test.tsx / vitest
import {
  installLemoOpuscar,
  LEMO_OPUSCAR_INSTALL_API,
  type LemoOpuscarStatus,
  lemoOpuscarView,
} from '@v2/components/ky-nang-ngoai/lemoOpuscarApi.js';
import { LemoOpuscarCard } from '@v2/components/ky-nang-ngoai/LemoOpuscarCard.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

function status(partial: Partial<LemoOpuscarStatus> = {}): LemoOpuscarStatus {
  return {
    ok: true,
    dieu_khoan: 'Điều khoản của LemoLab.',
    nguon: 'https://github.com/lemomo-ai/lemo-opuscar.git',
    commit_ghim: '439b98af08b04400f8fd8a8dd19cd773c0c96532',
    thu_vien_co: false,
    thu_vien_commit: null,
    skill_cong_ty: false,
    goi_node: false,
    goi_python: false,
    san_sang: false,
    cong_cu: { git: true, sh: true, node: true, npm: true, uv: true, ffmpeg: true },
    viec: {},
    ...partial,
  };
}

describe('Lemo-Opuscar install card (docs/26)', () => {
  it('offers install only when tools are present and nothing is running', () => {
    expect(lemoOpuscarView(status()).canInstall).toBe(true);
    const missing = lemoOpuscarView(
      status({ cong_cu: { git: false, sh: false, node: true, npm: true } }),
    );
    expect(missing.canInstall).toBe(false);
    expect(missing.missingTools).toEqual(['git', 'sh']);
    expect(
      lemoOpuscarView(status({ viec: { trang_thai: 'dang_cai', buoc: 'tải thư viện' } })),
    ).toMatchObject({
      tone: 'busy',
      canInstall: false,
    });
    expect(lemoOpuscarView(status({ san_sang: true })).tone).toBe('ready');
    const failed = lemoOpuscarView(status({ viec: { trang_thai: 'loi', loi: 'mất mạng' } }));
    expect(failed).toMatchObject({ tone: 'error', canInstall: true, detail: 'mất mạng' });
    expect(lemoOpuscarView(null).canInstall).toBe(false);
  });

  it('sends the owner consent with the install request', async () => {
    const calls: Array<{ url: string; body: unknown }> = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({ url, body: JSON.parse(String(init?.body ?? '{}')) });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }) as unknown as typeof fetch;
    const res = await installLemoOpuscar('  Chủ An  ', fake);
    expect(res.ok).toBe(true);
    expect(calls).toEqual([
      { url: LEMO_OPUSCAR_INSTALL_API, body: { dong_y: true, nguoi: 'Chủ An' } },
    ]);
  });

  it('shows the terms and an unchecked consent before install', () => {
    const html = renderToStaticMarkup(<LemoOpuscarCard initialStatus={status()} />);
    expect(html).toContain('Điều khoản của LemoLab.');
    expect(html).toContain('Cài cho công ty này');
    expect(html).toContain('Tôi đã đọc và đồng ý');
    expect(html).toMatch(/<button[^>]*disabled/);
  });

  it('hides the install button once installed', () => {
    const html = renderToStaticMarkup(
      <LemoOpuscarCard
        initialStatus={status({ san_sang: true, thu_vien_commit: '439b98af0000' })}
      />,
    );
    expect(html).toContain('Đã cài');
    expect(html).not.toContain('Cài cho công ty này');
  });
});
