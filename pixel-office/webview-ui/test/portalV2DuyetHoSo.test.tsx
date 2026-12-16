// typescript ~5.9 / pixel-office/webview-ui/test/portalV2DuyetHoSo.test.tsx / vitest
// 15/12/2026: thẻ duyệt hồ sơ chỉ nằm trong khung mở từ menu tên công ty nên chủ khó tìm. Giờ phải thấy ở Hộp thư, dải
// nhắc đầu trang, khung nhắn CEO, và được đếm vào số của Hộp thư.
import { type InterviewProposal, layHoSoChoDuyet } from '@v2/components/onboarding/interviewApi.js';
import { DaiNhacDuyetHoSo, KhungDuyetHoSo } from '@v2/components/onboarding/TheDeXuat.js';
import { inboxCountOf, InboxPage } from '@v2/features/inbox/InboxPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const dx = (id: number, tieuDe: string): InterviewProposal => ({
  id,
  chu_de: 'san_pham',
  nhan_chu_de: 'Sản phẩm & chính sách',
  tieu_de: tieuDe,
  noi_dung: `Nội dung ${tieuDe}`,
  trang_thai: 'cho_duyet',
  ghi_chu_chu: '',
});

describe('thẻ duyệt hồ sơ doanh nghiệp', () => {
  it('thẻ đầu mở sẵn kèm nút duyệt, thẻ sau thu gọn', () => {
    const html = renderToStaticMarkup(<KhungDuyetHoSo ds={[dx(1, 'Sản phẩm'), dx(2, 'Tổng kết')]} />);
    expect(html).toContain('chờ anh/chị duyệt (2)');
    expect(html).toContain('Nội dung Sản phẩm');
    expect(html).toContain('Yêu cầu sửa');
    expect(html).toContain('data-testid="ho-so-thu-gon-2"');
    expect(html).not.toContain('Nội dung Tổng kết');
    expect(renderToStaticMarkup(<KhungDuyetHoSo ds={[]} />)).toBe('');
  });

  it('Hộp thư hiện thẻ lên đầu và đếm vào tổng', () => {
    const ctx = { v4State: null, pendingQuestions: [], skillsCatalog: [], roster: [], hoSoCho: [dx(1, 'A'), dx(2, 'B')] } as unknown as PortalV2Context;
    expect(inboxCountOf(ctx)).toBe(2);
    const html = renderToStaticMarkup(<InboxPage ctx={ctx} />);
    expect(html.indexOf('khung-duyet-ho-so')).toBeGreaterThan(-1);
    expect(html.indexOf('khung-duyet-ho-so')).toBeLessThan(html.indexOf('inbox-can-chu'));
  });

  it('dải nhắc chỉ hiện khi có việc chờ', () => {
    expect(renderToStaticMarkup(<DaiNhacDuyetHoSo soCho={0} onMo={() => undefined} />)).toBe('');
    expect(renderToStaticMarkup(<DaiNhacDuyetHoSo soCho={6} onMo={() => undefined} />)).toContain('6 phần hồ sơ');
  });

  it('đọc danh sách chờ; máy chủ lỗi thì không coi là hết việc', async () => {
    const tra = (body: unknown, ok = true) =>
      vi.fn(async () => new Response(JSON.stringify(body), { status: ok ? 200 : 500 })) as unknown as typeof fetch;
    expect(await layHoSoChoDuyet(tra({ ok: true, de_xuat: [dx(1, 'A')] }))).toMatchObject({ trang: 'co' });
    expect((await layHoSoChoDuyet(tra({}, false))).trang).toBe('loi');
  });
});
