// Nhiều công ty, một cửa vào: chọn, bật, và danh sách kèm số việc chờ.
import { type CongTyTrenMay, vaoCongTy } from '@v2/api/congTyApi.js';
import { CompanySwitcher } from '@v2/components/layout/CompanySwitcher.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import { laySauKhiVao, lienKetTuMo, nhoSauKhiVao } from '@v2/lib/sauKhiVaoCongTy.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

type Goi = { url: string; method: string };

function webGia(tra: Array<[number, unknown]>): { fetchImpl: typeof fetch; goi: Goi[] } {
  const goi: Goi[] = [];
  const fetchImpl = vi.fn(async (url: string, init?: RequestInit) => {
    goi.push({ url: String(url), method: String(init?.method) });
    const [status, than] = tra.shift() ?? [500, {}];
    return new Response(JSON.stringify(than), { status });
  }) as unknown as typeof fetch;
  return { fetchImpl, goi };
}
const ngu = async () => {};

describe('vào một công ty', () => {
  it('đang chạy thì vào ngay', async () => {
    const { fetchImpl, goi } = webGia([[200, { ok: true }]]);
    expect(await vaoCongTy('cty-b', { fetchImpl, ngu })).toEqual({ kq: 'da_vao' });
    expect(goi).toEqual([{ url: '/api/cong-ty/chon/cty-b', method: 'POST' }]);
  });

  it('đang tắt thì bật rồi chờ lên', async () => {
    const chua: [number, unknown] = [409, { ok: false, chua_chay: true }];
    const { fetchImpl, goi } = webGia([
      chua,
      [200, { ok: true, dang_chay: false }],
      chua,
      [200, { ok: true }],
    ]);
    const khiDangBat = vi.fn();
    expect(await vaoCongTy('cty-b', { fetchImpl, ngu, khiDangBat })).toEqual({ kq: 'da_vao' });
    expect(goi[1]).toEqual({ url: '/api/v5/cong-ty/cty-b/bat', method: 'POST' });
    expect(khiDangBat).toHaveBeenCalledOnce();
  });

  it('chờ quá lâu, không bật được, hay máy chưa có cửa chung thì nói đúng tình trạng', async () => {
    const chua: [number, unknown] = [409, { ok: false, chua_chay: true }];
    const lau = webGia([chua, [200, { ok: true }], chua, chua, chua]);
    const kq = await vaoCongTy('b', { fetchImpl: lau.fetchImpl, ngu, toiDaMs: 6_000 });
    expect(kq.kq === 'loi' && kq.loi).toContain('khởi động lâu');
    const hong = webGia([chua, [502, { detail: 'Chưa bật được máy chủ' }]]);
    expect(await vaoCongTy('b', { fetchImpl: hong.fetchImpl, ngu })).toEqual({
      kq: 'loi',
      loi: 'Chưa bật được máy chủ',
    });
    const cu = webGia([[404, { ok: false, error: 'Unknown API endpoint' }]]);
    expect(await vaoCongTy('b', { fetchImpl: cu.fetchImpl, ngu })).toEqual({ kq: 'khong_co_cua' });
    const la = webGia([[404, { ok: false, error: 'Không có công ty này trên máy.' }]]);
    expect((await vaoCongTy('b', { fetchImpl: la.fetchImpl, ngu })).kq).toBe('loi');
  });
});

describe('tạo xong thì mở Claude Desktop', () => {
  const link = 'claude://code/new?folder=C%3A%5CCongTyAI%5Ctest&q=%2Ftruc-ban';
  const viec = {
    thuMuc: 'C:\\CongTyAI\\test',
    ten: 'Test',
    cach: 'thu_cong' as const,
    deeplink: link,
  };

  it('lời nhắn đi theo qua lần tải trang và chỉ mở một lần', () => {
    const kho = new Map<string, string>();
    vi.stubGlobal('sessionStorage', {
      getItem: (k: string) => kho.get(k) ?? null,
      setItem: (k: string, v: string) => void kho.set(k, v),
      removeItem: (k: string) => void kho.delete(k),
    });
    nhoSauKhiVao({ ...viec, tuMo: true });
    const lay = laySauKhiVao();
    expect(lay && lienKetTuMo(lay)).toBe(link);
    expect(laySauKhiVao()).toBeNull();
    vi.unstubAllGlobals();
  });

  it('không tự mở khi chủ ở máy khác, và không mở liên kết lạ', () => {
    expect(lienKetTuMo(viec)).toBeNull();
    expect(lienKetTuMo({ ...viec, tuMo: true, deeplink: 'https://la.example' })).toBeNull();
  });
});

describe('nút đổi công ty', () => {
  const ws = ['a', 'b', 'c'].map((slug) => ({
    slug,
    display_name: `Công ty ${slug.toUpperCase()}`,
    industry_template: 'an-uong',
    status: 'active',
  }));
  const tt = (slug: string, viec: number | null): CongTyTrenMay => ({
    ...ws.find((w) => w.slug === slug)!,
    chinh: slug === 'a',
    bat: true,
    dang_chay: true,
    viec_cho: viec,
  });
  const ve = (tinhTrang?: CongTyTrenMay[], label?: string) =>
    renderToStaticMarkup(
      <SidebarProvider>
        <CompanySwitcher
          workspaces={ws}
          activeSlug="a"
          tinhTrang={tinhTrang}
          switching={Boolean(label)}
          switchingLabel={label}
          onSwitchCompany={vi.fn()}
        />
      </SidebarProvider>,
    );

  it('báo số việc đang chờ ở công ty khác, không tính công ty đang xem', () => {
    expect(ve([tt('a', 9), tt('b', 2), tt('c', 3)])).toContain(
      '5 việc đang chờ anh/chị ở công ty khác',
    );
    expect(ve([tt('a', 9), tt('b', null), tt('c', 0)])).not.toContain('v2-company-cho-noi-khac');
    expect(ve()).not.toContain('v2-company-cho-noi-khac');
  });

  it('nói rõ khi đang phải bật công ty', () => {
    expect(ve([tt('a', 0)], 'Đang bật công ty, khoảng một phút...')).toContain('Đang bật công ty');
  });
});
