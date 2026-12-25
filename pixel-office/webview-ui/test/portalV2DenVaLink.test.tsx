// typescript ~5.9 / pixel-office/webview-ui/test/portalV2DenVaLink.test.tsx / vitest
// Link tin nhắn (?the=) mở trong cùng khung với bảng điều khiển, cả trên điện thoại; đèn trạng thái (hiện trên mọi trang).
import {
  CHU_CHO_DUYET_API,
  CHU_DEN_API,
  CHU_TAM_DUNG_API,
  datTamDung,
  type DenData,
  fetchChoDuyet,
  fetchDen,
} from '@v2/features/chu/chuApi.js';
import { denCanHien, DenTrangThai, taoHoiDen } from '@v2/features/chu/DenTrangThai.js';
import { hanhDongTuViec } from '@v2/features/chu/useTheParam.js';
import { PortalV2App } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

const GOI = { ten: 'Hải', dien_thoai: '0912 345 678' };
const den = (d: Partial<DenData>): DenData => ({ mau: 'do', cau: 'Đang tạm dừng đăng bài', viec: null, goi: null, ...d });
const chu = (html: string) => html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
const ve = (d: DenData) => renderToStaticMarkup(<DenTrangThai den={d} onViec={vi.fn()} onGoi={vi.fn()} />);

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('đèn trạng thái (hiện trên mọi trang)', () => {
  it('chỉ hiện khi có sự cố: xanh và "còn bài chờ" (đã có dải báo duyệt) thì không', () => {
    expect(denCanHien(null)).toBe(false);
    expect(denCanHien(den({ mau: 'xanh', cau: 'Mọi thứ ổn.' }))).toBe(false);
    expect(denCanHien(den({ mau: 'vang', viec: { nhan: 'Xem 2 bài', the: 'tuan-nay' } }))).toBe(false);
    expect(denCanHien(den({ viec: { nhan: 'Chạy lại đăng bài', the: 'chay-lai' } }))).toBe(true);
    expect(denCanHien(den({ mau: 'vang', viec: { nhan: 'Mở lại', the: 'khoi-dong-lai-workflow' } }))).toBe(true);
    expect(denCanHien(den({ goi: GOI }))).toBe(true);
  });

  it('một lần hỏi trượt thì giữ đèn cũ, trượt hai lần liền mới nói mất kết nối', async () => {
    const tra: (DenData | null)[] = [null, den({ mau: 'xanh' }), null, null, den({ mau: 'xanh' })];
    const hoi = taoHoiDen(async () => tra.shift() ?? null);
    expect(await hoi()).toBeNull();
    expect((await hoi())?.mau).toBe('xanh');
    expect(await hoi()).toBeNull();
    expect((await hoi())?.cau).toContain('chưa kết nối được máy văn phòng');
    expect((await hoi())?.mau).toBe('xanh');
  });

  it('đèn đỏ: câu lý do, nút chạy lại và nút gọi kèm số điện thoại', () => {
    const html = ve(den({ viec: { nhan: 'Chạy lại đăng bài', the: 'chay-lai' }, goi: GOI }));
    expect(html).toContain('data-mau="do"');
    expect(chu(html)).toContain('Đang tạm dừng đăng bài');
    expect(chu(html)).toContain('Chạy lại đăng bài');
    expect(chu(html)).toContain('Gọi anh Hải');
    expect(html).toContain('href="tel:0912345678"');
    expect(hanhDongTuViec('chay-lai')).toEqual({ loai: 'chay-lai' });
    expect(hanhDongTuViec('tuan-nay')).toEqual({ loai: 'mo-the', the: 'tuan-nay' });
  });

  it('gọi đúng địa chỉ API của chủ shop', async () => {
    const calls: Array<{ url: string; method?: string; body?: unknown }> = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({
        url,
        method: init?.method,
        body: init?.body ? JSON.parse(String(init.body)) : undefined,
      });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }) as unknown as typeof fetch;
    await fetchDen(fake);
    await fetchChoDuyet(fake);
    await datTamDung(false, '', fake);
    expect(calls).toEqual([
      { url: CHU_DEN_API, method: 'GET', body: undefined },
      { url: CHU_CHO_DUYET_API, method: 'GET', body: undefined },
      { url: CHU_TAM_DUNG_API, method: 'POST', body: { bat: false, ly_do: '' } },
    ]);
    expect([CHU_DEN_API, CHU_CHO_DUYET_API, CHU_TAM_DUNG_API]).toEqual([
      '/api/v5/chu/den',
      '/api/v5/chu/cho-duyet',
      '/api/v5/chu/tam-dung',
    ]);
  });
});

describe('link tin nhắn mở trong khung bảng điều khiển', () => {
  const mo = (search: string, width: number) => {
    vi.stubGlobal('window', {
      location: { search, pathname: '/', hash: '' },
      innerWidth: width,
      innerHeight: 812,
      matchMedia: () => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }),
    });
    return renderToStaticMarkup(
      <PortalV2App viewLayout="crm" onViewLayoutChange={vi.fn()} onJumpToAgentDesk={vi.fn()} />,
    );
  };

  it.each([375, 1440])('?the=ket-qua: trang Tuần này có thanh nút dưới và nền tối như Tổng quan (%i px)', (width) => {
    const html = mo('?the=ket-qua', width);
    expect(html).toContain('data-testid="trang-tuan-nay-quan-tri"');
    expect(html).toContain('data-testid="v2-mobile-bottom-nav"');
    expect(html).toMatch(/class="[^"]*vn-v2-portal[^"]*\bdark\b/);
  });

  it('không có ?the= hay link báo bài chờ thì mở sơ đồ Đội AI, cũng là nút đầu thanh dưới', () => {
    expect(mo('?the=tuan-nay', 375)).toContain('data-testid="so-do-to-chuc-page"');
    const html = mo('', 375);
    expect(html).not.toContain('data-testid="trang-tuan-nay-quan-tri"');
    expect(html).toContain('data-testid="v2-mobile-bottom-nav"');
    expect(html).toContain('data-testid="so-do-to-chuc-page"');
    expect(html.indexOf('mobile-nav-org')).toBeLessThan(html.indexOf('mobile-nav-ceo'));
  });
});
