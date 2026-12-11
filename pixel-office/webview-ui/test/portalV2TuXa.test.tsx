// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TuXa.test.tsx / vitest
import {
  batTuXa,
  datMatKhauTuXa,
  laTrenMayChu,
  loiTu,
  taoQrDiaChi,
  TU_XA_API,
  TU_XA_MAT_KHAU_API,
  type TuXaStatus,
  tuXaView,
} from '@v2/components/tu-xa/tuXaApi.js';
import { TuXaCard } from '@v2/components/tu-xa/TuXaCard.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

function status(partial: Partial<TuXaStatus> = {}): TuXaStatus {
  return {
    ok: true,
    tunnel_bat: false,
    che_do: 'quick',
    ten_mien: '',
    co_ma_tunnel: false,
    cloudflared: true,
    da_dat_mat_khau: true,
    dang_chay: false,
    dia_chi: '',
    ket_noi_xong: false,
    ...partial,
  };
}

describe('Truy cập từ xa (thẻ Cài đặt)', () => {
  it('chỉ cho bật khi đủ mật khẩu, cloudflared, và tên miền + mã khi dùng tên miền riêng', () => {
    expect(tuXaView(status()).batDuoc).toBe(true);
    expect(tuXaView(status({ da_dat_mat_khau: false, cloudflared: false })).thieu).toEqual([
      'mật khẩu',
      'cloudflared',
    ]);
    expect(tuXaView(status({ che_do: 'named' })).thieu).toEqual(['tên miền', 'mã tunnel']);
    expect(
      tuXaView(status({ che_do: 'named', ten_mien: 'office.vi-du.vn', co_ma_tunnel: true }))
        .batDuoc,
    ).toBe(true);
  });

  it('nhãn theo trạng thái tunnel', () => {
    expect(tuXaView(status()).label).toBe('Đang tắt');
    expect(tuXaView(status({ tunnel_bat: true })).tone).toBe('busy');
    expect(
      tuXaView(
        status({
          tunnel_bat: true,
          dang_chay: true,
          ket_noi_xong: true,
          dia_chi: 'https://a.trycloudflare.com',
        }),
      ),
    ).toMatchObject({ label: 'Đang mở', tone: 'ready' });
    expect(tuXaView(status({ tunnel_bat: true, cloudflared: false })).tone).toBe('error');
  });

  it('nhận ra trang đang mở trên máy chủ hay qua tunnel', () => {
    expect(laTrenMayChu('127.0.0.1')).toBe(true);
    expect(laTrenMayChu('localhost')).toBe(true);
    expect(laTrenMayChu('office.vi-du.vn')).toBe(false);
  });

  it('qua tunnel: thẻ chỉ cho xem, mọi nút đổi bị khoá', () => {
    const html = renderToStaticMarkup(
      <TuXaCard initialStatus={status({ tunnel_bat: true })} hostname="office.vi-du.vn" />,
    );
    expect(html).toContain('chỉ xem được');
    expect(html).toContain('disabled');
    expect(html).not.toContain('Bật truy cập từ xa</button>');
  });

  it('trên máy chủ: có nút bật, có ô đặt mật khẩu, mã tunnel là ô ẩn', () => {
    const html = renderToStaticMarkup(
      <TuXaCard
        initialStatus={status({ che_do: 'named', co_ma_tunnel: true, ten_mien: 'office.vi-du.vn' })}
        hostname="127.0.0.1"
      />,
    );
    expect(html).toContain('Bật truy cập từ xa');
    expect(html).toContain('Đặt lại mật khẩu');
    expect(html).toMatch(/id="tu-xa-ma"[^>]*type="password"|type="password"[^>]*id="tu-xa-ma"/);
    expect(html).toContain('href="/tai-khoan"');
  });

  it('gọi đúng đường và đọc lỗi từ cả hai máy chủ', async () => {
    const goi: Array<{ url: string; body: string }> = [];
    const fakeFetch = (async (url: string, init?: RequestInit) => {
      goi.push({ url, body: String(init?.body ?? '') });
      return new Response(
        JSON.stringify({ detail: 'Đặt mật khẩu truy cập từ xa trước khi bật.' }),
        {
          status: 400,
          headers: { 'Content-Type': 'application/json' },
        },
      );
    }) as unknown as typeof fetch;
    const kq = await batTuXa(true, fakeFetch);
    expect(goi[0]).toEqual({ url: `${TU_XA_API}/bat`, body: '{"bat":true}' });
    expect(loiTu(kq)).toContain('mật khẩu');
    await datMatKhauTuXa('mat-khau-dai-1', fakeFetch);
    expect(goi[1]?.url).toBe(TU_XA_MAT_KHAU_API);
    expect(
      loiTu({ ok: false, status: 403, data: { error: 'Chỉ dùng được ngay trên máy chủ.' } }),
    ).toBe('Chỉ dùng được ngay trên máy chủ.');
  });

  it('mã QR chỉ tạo cho địa chỉ https, ra ảnh SVG', async () => {
    const anh = await taoQrDiaChi('https://curve-type-maintains-round.trycloudflare.com');
    expect(anh?.startsWith('data:image/svg+xml')).toBe(true);
    expect(decodeURIComponent(anh ?? '')).toContain('<svg');
    expect(await taoQrDiaChi('http://127.0.0.1:3100/?token=abc')).toBeNull();
    expect(await taoQrDiaChi('')).toBeNull();
  });
});
