// typescript ~5.9 / pixel-office/webview-ui/test/portalV2SoTayBatLen.test.tsx / vitest
// 12/12/2026: trang Sổ tay chờ xác nhận chỉ làm số trên nút đỏ tăng, không bật cửa sổ như Làn Đỏ và bài Fanpage.
import { SoTayBatLen } from '@v2/features/approvals/CuaSoSoTay.js';
import { moLanDoTuDauTrang } from '@v2/features/approvals/phanQuyet.js';
import {
  chonSoTayBatLen,
  khoaSoTay,
  soTayChoXacNhan,
  xacNhanSoTay,
} from '@v2/features/approvals/soTayBatLen.js';
import { docDeSau } from '@v2/lib/nhoDeSau.js';
import { soViecChoChu } from '@v2/lib/tieuDeTab.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { WikiPageStatusItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const trang = (ten: string, rieng: Partial<WikiPageStatusItem> = {}): WikiPageStatusItem => ({
  page_name: ten,
  owner_role: 'leader',
  exists: true,
  approval_status: 'CHƯA DUYỆT',
  missing_data_count: 0,
  has_substantive_content: true,
  content_state: 'pending_review',
  ma_ban: 'ban-1',
  ...rieng,
});
const chu = (html: string) => html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');

describe('trang Sổ tay chờ xác nhận bật lên', () => {
  const ds = [
    trang('san-pham.md', { content_state: 'approved' }),
    trang('khach-hang.md'),
    trang('doi-thu.md', { content_state: 'drafting' }),
    trang('tuyen-noi-dung.md'),
  ];

  it('chỉ trang có nháp thật chờ xác nhận; nhường mọi cửa sổ khác', () => {
    const cho = soTayChoXacNhan(ds);
    expect(cho.map((w) => w.page_name)).toEqual(['khach-hang.md', 'tuyen-noi-dung.md']);
    expect(chonSoTayBatLen(false, new Set(), cho)?.page_name).toBe('khach-hang.md');
    expect(chonSoTayBatLen(true, new Set(), cho)).toBeNull();
  });

  it('"Để sau" nhớ theo bản: AI viết lại thì bật lại; dữ liệu hỏng thì coi như rỗng', () => {
    const cho = soTayChoXacNhan(ds);
    const deSau = new Set([khoaSoTay(cho[0])]);
    expect(chonSoTayBatLen(false, deSau, cho)?.page_name).toBe('tuyen-noi-dung.md');
    const banMoi = [trang('khach-hang.md', { ma_ban: 'ban-2' })];
    expect(chonSoTayBatLen(false, deSau, banMoi)?.page_name).toBe('khach-hang.md');
    expect(docDeSau('x', { getItem: () => '{hỏng' }).size).toBe(0);
  });

  it('nút đỏ đầu trang và số trên tab trình duyệt tính cả Sổ tay', () => {
    expect(moLanDoTuDauTrang([], 1)).toBe('bat-len');
    expect(moLanDoTuDauTrang([], 0)).toBe('hop-thu');
    expect(soViecChoChu({ baiCho: 1, lanDo: 0, cauHoi: 0, canChu: 0, soTay: 2 })).toBe(3);
  });

  it('cửa sổ hiện nội dung trang, chỗ thiếu dữ liệu và các nút; chưa tải xong thì chưa cho xác nhận', () => {
    const ve = (noiDung?: { chu: string; maBan?: string }) =>
      renderToStaticMarkup(
        <SoTayBatLen
          trang={trang('khach-hang.md', { missing_data_count: 2 })}
          thuTu={1}
          tong={2}
          onXong={vi.fn()}
          onDeSau={vi.fn()}
          onMoTrang={vi.fn()}
          noiDungBanDau={noiDung}
        />,
      );
    const html = ve({ chu: '# Khách hàng\n\nChủ shop nhỏ bán online.', maBan: 'ban-1' });
    expect(chu(html)).toContain('Chủ shop nhỏ bán online.');
    expect(chu(html)).toContain('1/2');
    expect(chu(html)).toContain('còn 2 chỗ ghi thiếu dữ liệu');
    for (const t of ['Xác nhận chuẩn', 'Nhờ AI viết lại', 'Để sau', 'Mở trang']) expect(chu(html)).toContain(t);
    const nut = (h: string) => /<button[^>]*data-testid="so-tay-xac-nhan"[^>]*>/.exec(h)?.[0] ?? '';
    expect(nut(html)).not.toContain('disabled=""');
    expect(nut(ve())).toContain('disabled=""');
  });

  it('xác nhận gửi đúng bản đã đọc; bản đã đổi thì báo câu của máy chủ', async () => {
    const goi: unknown[] = [];
    const tra = (status: number, body: object) =>
      (async (_u: string, init?: RequestInit) => {
        goi.push(JSON.parse(String(init?.body)));
        return new Response(JSON.stringify(body), { status });
      }) as unknown as typeof fetch;
    expect(await xacNhanSoTay('khach-hang.md', 'ban-1', tra(200, { ok: true }))).toBe('');
    expect(goi[0]).toEqual({ page_name: 'khach-hang.md', approver: 'CEO', ma_ban: 'ban-1' });
    expect(await xacNhanSoTay('khach-hang.md', 'ban-1', tra(409, { detail: 'Trang vừa được sửa' }))).toContain('vừa được sửa');
    expect(await xacNhanSoTay('khach-hang.md', 'ban-1', tra(502, { detail: 'Bad gateway' }))).toContain('bấm lại');
  });
});
