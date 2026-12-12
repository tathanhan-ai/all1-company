// typescript ~5.9 / pixel-office/webview-ui/test/portalV2ChuHome.test.tsx / vitest
import {
  CHU_CHO_DUYET_API,
  CHU_DEN_API,
  CHU_TAM_DUNG_API,
  datTamDung,
  type DenData,
  fetchChoDuyet,
  fetchDen,
} from '@v2/features/chu/chuApi.js';
import { ChuHomePage } from '@v2/features/chu/ChuHomePage.js';
import { DenTrangThai } from '@v2/features/chu/DenTrangThai.js';
import { KetQuaTab } from '@v2/features/chu/KetQuaTab.js';
import { docThe, ghiThe, hanhDongTuViec } from '@v2/features/chu/useTheParam.js';
import { PortalV2App,type PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

const ctx = {
  workspaces: [
    { slug: 'tra-an', display_name: 'Trà An', industry_template: '', status: 'active' },
  ],
  activeCompanySlug: 'tra-an',
  onNavigateSection: vi.fn(),
} as unknown as PortalV2Context;

const denVang: DenData = {
  mau: 'vang',
  cau: 'Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối',
  viec: { nhan: 'Xem 2 bài', the: 'tuan-nay' },
  goi: null,
};

const denDo: DenData = {
  mau: 'do',
  cau: 'Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, anh Hải đã được báo',
  viec: null,
  goi: { ten: 'Hải', dien_thoai: '0912 345 678' },
};

/** Chữ chủ shop nhìn thấy: bỏ thẻ HTML. */
function chu(html: string): string {
  return html.replace(/<[^>]*>/g, ' ');
}

const TU_CAM = /(?<!\p{L})(vai|phiếu|Làn Đỏ|Lv|OPUS|token|session|viral|bùng nổ)(?!\p{L})/iu;

/** Chữ nhỏ hơn 16px trong cổng (--text-sm = 14px, --text-base = 15px). */
const CHU_NHO = /(?<![\w-])text-(2xs|xs|sm|base)(?![\w-])/;

function moTrang(search: string) {
  vi.stubGlobal('window', { location: { search, pathname: '/', hash: '' } });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('Trang chính của chủ shop (Task 9)', () => {
  it('đèn vàng: câu nhắc và nút xem bài', () => {
    const html = renderToStaticMarkup(
      <DenTrangThai den={denVang} onViec={vi.fn()} onGoi={vi.fn()} />,
    );
    expect(html).toContain('Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối');
    expect(html).toContain('Xem 2 bài');
    expect(html).toContain('data-mau="vang"');
  });

  it('đèn đỏ: có nút gọi người cài đặt kèm số điện thoại', () => {
    const html = renderToStaticMarkup(<DenTrangThai den={denDo} onViec={vi.fn()} onGoi={vi.fn()} />);
    expect(chu(html)).toContain('Gọi anh Hải');
    expect(html).toContain('href="tel:0912345678"');
    expect(html).toContain('data-mau="do"');
  });

  it('đèn đỏ do tạm dừng: có nút chạy lại đăng bài', () => {
    const html = renderToStaticMarkup(
      <DenTrangThai
        den={{
          mau: 'do',
          cau: 'Đang tạm dừng đăng bài',
          viec: { nhan: 'Chạy lại đăng bài', the: 'chay-lai' },
          goi: null,
        }}
        onViec={vi.fn()}
        onGoi={vi.fn()}
      />,
    );
    expect(chu(html)).toContain('Chạy lại đăng bài');
    expect(chu(html)).not.toContain('Gọi anh');
    expect(hanhDongTuViec('chay-lai')).toEqual({ loai: 'chay-lai' });
    expect(hanhDongTuViec('tuan-nay')).toEqual({ loai: 'mo-the', the: 'tuan-nay' });
  });

  it('chưa có đèn thì không báo "ổn"', () => {
    const html = renderToStaticMarkup(<DenTrangThai den={null} onViec={vi.fn()} onGoi={vi.fn()} />);
    expect(chu(html)).toContain('Em đang kiểm tra');
    expect(chu(html)).not.toContain('Mọi thứ ổn');
  });

  it('ba thẻ, đèn ở trên cùng, nút xem văn phòng ở cuối', () => {
    const html = renderToStaticMarkup(<ChuHomePage ctx={ctx} denBanDau={denVang} />);
    const text = chu(html);
    for (const ten of ['Tuần này', 'Kết quả', 'Nhắn AI']) expect(text).toContain(ten);
    expect(html).toContain('data-testid="chu-the-tuan-nay"');
    const viTriDen = html.indexOf('data-testid="den-trang-thai"');
    const viTriThe = html.indexOf('role="tablist"');
    const viTriNoiDung = html.indexOf('data-testid="chu-the-tuan-nay"');
    const viTriVanPhong = html.indexOf('Xem văn phòng AI');
    expect(viTriDen).toBeGreaterThan(-1);
    expect(viTriDen).toBeLessThan(viTriThe);
    expect(viTriThe).toBeLessThan(viTriNoiDung);
    expect(viTriNoiDung).toBeLessThan(viTriVanPhong);
    // Nút về bảng điều khiển đứng trên cùng, không phải cuộn hết danh sách bài mới thấy.
    const viTriBang = html.indexOf('data-testid="chu-ve-bang-dieu-khien"');
    expect(viTriBang).toBeGreaterThan(-1);
    expect(viTriBang).toBeLessThan(viTriDen);
  });

  it('thẻ Tuần này hiện số bài đang chờ', () => {
    const html = renderToStaticMarkup(
      <ChuHomePage
        ctx={ctx}
        choDuyetBanDau={{
          bai: 2,
          de_xuat: 0,
          cau_hoi: 0,
          tam_dung: false,
          ly_do_tam_dung: '',
        }}
      />,
    );
    expect(html).toMatch(/data-testid="chu-so-cho"[^>]*>2</);
  });

  it('?the= mở đúng thẻ', () => {
    moTrang('?the=nhan-ai&token=abc');
    const html = renderToStaticMarkup(<ChuHomePage ctx={ctx} />);
    expect(html).toContain('data-testid="chu-the-nhan-ai"');
    expect(html).not.toContain('data-testid="chu-the-tuan-nay"');

    moTrang('?the=ket-qua');
    expect(renderToStaticMarkup(<ChuHomePage ctx={ctx} />)).toContain(
      'data-testid="chu-the-ket-qua"',
    );
  });

  it('đọc và ghi ?the=, giữ mã đăng nhập', () => {
    expect(docThe('')).toBe('tuan-nay');
    expect(docThe('?the=ket-qua')).toBe('ket-qua');
    expect(docThe('?the=chay-lai')).toBe('tuan-nay');
    const moi = new URLSearchParams(ghiThe('?token=abc123&the=tuan-nay', 'nhan-ai'));
    expect(moi.get('token')).toBe('abc123');
    expect(moi.get('the')).toBe('nhan-ai');
  });

  it('thẻ Kết quả chưa có số thì nói rõ khi nào có', () => {
    expect(chu(renderToStaticMarkup(<KetQuaTab />))).toContain(
      'Kết quả có sau bài đầu tiên 3 ngày',
    );
  });

  it('không dùng thuật ngữ, chữ từ 16px, nút cao từ 48px', () => {
    const trang: string[] = [];
    for (const the of ['tuan-nay', 'ket-qua', 'nhan-ai']) {
      moTrang(`?the=${the}`);
      trang.push(renderToStaticMarkup(<ChuHomePage ctx={ctx} denBanDau={denDo} />));
    }
    for (const html of trang) {
      expect(chu(html)).not.toMatch(TU_CAM);
      expect(html).not.toMatch(CHU_NHO);
      expect(html).toMatch(/data-testid="chu-home"[^>]*text-\[17px\]/);
      for (const nut of html.match(/<(button|a)\b[^>]*>/g) ?? []) {
        expect(nut, nut).toMatch(/min-h-(12|14|16)/);
      }
    }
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

  it('trang mặc định của cổng là trang chủ shop, không kèm khung kỹ thuật', () => {
    const html = renderToStaticMarkup(
      <PortalV2App viewLayout="crm" onViewLayoutChange={vi.fn()} onJumpToAgentDesk={vi.fn()} />,
    );
    expect(html).toContain('data-testid="chu-home"');
    expect(html).not.toContain('v2-mobile-bottom-nav');
    expect(chu(html)).not.toMatch(TU_CAM);

    const khac = renderToStaticMarkup(
      <PortalV2App
        activeSection="overview"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    // Thanh dưới điện thoại: nút đầu là CEO (nhắn CEO), không còn "Trang chính" (10/12/2026).
    expect(khac).toContain('data-testid="mobile-nav-ceo"');
    expect(khac.indexOf('mobile-nav-ceo')).toBeLessThan(khac.indexOf('mobile-nav-overview'));
    expect(khac).not.toContain('data-testid="mobile-nav-chu"');
  });
});
