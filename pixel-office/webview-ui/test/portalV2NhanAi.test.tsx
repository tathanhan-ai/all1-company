// typescript ~5.9 / pixel-office/webview-ui/test/portalV2NhanAi.test.tsx / vitest
import { type CeoChatItem } from '@v2/components/ceo-chat/ceoChatApi.js';
import { CeoChatMessage, CeoChatPanel } from '@v2/components/ceo-chat/CeoChatPanel.js';
import {
  chonGoiY,
  GOI_Y_CHU,
  loiChoChuDoc,
  tinChoChu,
} from '@v2/components/ceo-chat/tinChoChu.js';
import { guiAnh, kiemAnh } from '@v2/features/chu/anhChu.js';
import { NhanAiTab } from '@v2/features/chu/NhanAiTab.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function tin(partial: Partial<CeoChatItem> = {}): CeoChatItem {
  return {
    khoa: 'o:1',
    nguon: 'chu',
    id: 1,
    loai: 'web_chi_dao',
    noi_dung: 'Tuần sau đẩy sản phẩm trà gừng',
    luc: '2026-12-15T09:00:00+07:00',
    inbox_id: null,
    da_nhan_luc: null,
    ...partial,
  };
}

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

const TU_CAM = /(?<!\p{L})(vai|phiếu|Làn Đỏ|Lv|OPUS|token|session|viral|bùng nổ)(?!\p{L})/iu;
const CHU_NHO = /(?<![\w-])text-(2xs|xs|sm|base|\[1[0-5]px\])(?![\w-])/;

const ctx = { onNavigateSection: vi.fn() } as unknown as PortalV2Context;

describe('Tin chủ shop được đọc (Task 11)', () => {
  it('giữ lời của chủ và lời AI viết cho người đọc', () => {
    expect(loiChoChuDoc(tin())).toBe('Tuần sau đẩy sản phẩm trà gừng');
    expect(loiChoChuDoc(tin({ nguon: 'ceo', noi_dung: 'Em đã đổi giờ.' }))).toBe('Em đã đổi giờ.');
  });

  it('ẩn nhật ký máy và tin có mã câu hỏi', () => {
    expect(loiChoChuDoc(tin({ nguon: 'he_thong', noi_dung: 'Gỡ bài khỏi lịch' }))).toBeNull();
    const maCauHoi = tin({
      noi_dung: 'Chủ trả lời trên web câu hỏi q-3ba3d5e65ae6 (CEO hỏi): Đồng ý',
    });
    expect(loiChoChuDoc(maCauHoi)).toBeNull();
    expect(tinChoChu([maCauHoi, tin({ khoa: 'o:2' })]).map((t) => t.khoa)).toEqual(['o:2']);
    // "q-" trong chữ thường không phải mã
    expect(loiChoChuDoc(tin({ noi_dung: 'Thêm ảnh bbq-defaced' }))).toBe('Thêm ảnh bbq-defaced');
  });

  it('đổi lệnh do nút bấm sinh ra thành lời dễ đọc', () => {
    expect(
      loiChoChuDoc(
        tin({
          noi_dung:
            'Chủ gửi 2 ảnh mới: dau-vao/anh-chu/20261215-090000-1.jpg, dau-vao/anh-chu/20261215-090000-2.png',
        }),
      ),
    ).toBe('Đã gửi 2 ảnh mới');
    expect(loiChoChuDoc(tin({ noi_dung: 'Chủ muốn sửa bài T1214-02: đổi lời chào' }))).toBe(
      'Sửa một bài: đổi lời chào',
    );
    expect(
      loiChoChuDoc(
        tin({
          noi_dung: 'Chủ muốn sửa bài T1214-02: chờ chủ nhắn nội dung cần sửa ở khung chat',
        }),
      ),
    ).toBeNull();
  });

  it('tin hiện bằng lời "anh/chị" và "em", chữ to', () => {
    const cuaChu = renderToStaticMarkup(<CeoChatMessage item={tin()} chiTinNguoi />);
    expect(chu(cuaChu)).toContain('Anh/chị');
    expect(chu(cuaChu)).toContain('Đang chờ em nhận');
    expect(chu(cuaChu)).not.toContain('CEO');
    expect(cuaChu).not.toMatch(CHU_NHO);
    const cuaEm = renderToStaticMarkup(
      <CeoChatMessage item={tin({ nguon: 'ceo', loai: 'tra_loi' })} chiTinNguoi />,
    );
    expect(chu(cuaEm)).toContain('Em');
    expect(chu(cuaEm)).not.toContain('CEO');
    expect(cuaEm).not.toMatch(CHU_NHO);
    expect(
      renderToStaticMarkup(
        <CeoChatMessage item={tin({ nguon: 'he_thong' })} chiTinNguoi />,
      ),
    ).toBe('');
  });

  it('bấm gợi ý: điền sẵn ô nhắn, riêng gửi ảnh thì mở chọn ảnh', () => {
    expect(GOI_Y_CHU).toEqual([
      'Tuần sau đẩy sản phẩm…',
      'Đăng ít bài hơn',
      'Đổi giờ đăng',
      'Tạm nghỉ 1 tuần',
      'Gửi ảnh sản phẩm mới',
    ]);
    expect(chonGoiY('Tuần sau đẩy sản phẩm…')).toEqual({
      loai: 'dien',
      chu: 'Tuần sau đẩy sản phẩm ',
    });
    expect(chonGoiY('Đổi giờ đăng')).toEqual({ loai: 'dien', chu: 'Đổi giờ đăng' });
    expect(chonGoiY('Gửi ảnh sản phẩm mới')).toEqual({ loai: 'anh' });
  });
});

describe('Thẻ Nhắn AI (Task 11)', () => {
  const html = renderToStaticMarkup(
    <NhanAiTab ctx={ctx} prefill="Sửa bài Thứ Năm, 8 giờ tối: " />,
  );
  const text = chu(html);

  it('có gợi ý sẵn, nút gửi ảnh và ô nhắn đã điền', () => {
    expect(html).toContain('data-testid="chu-the-nhan-ai"');
    for (const goiY of GOI_Y_CHU) expect(text).toContain(goiY);
    expect(html).toMatch(/<input[^>]*type="file"[^>]*accept="image\/\*"/);
    expect(html).toMatch(/<textarea[^>]*>Sửa bài Thứ Năm, 8 giờ tối: <\/textarea>/);
    expect(text).toContain('Gửi cho em');
  });

  it('không dùng thuật ngữ, chữ từ 16px, nút cao từ 48px', () => {
    expect(text).not.toMatch(TU_CAM);
    expect(text).not.toContain('CEO');
    expect(text).not.toContain('Trực ban');
    expect(html).not.toMatch(CHU_NHO);
    for (const nut of html.match(/<(button|a)\b[^>]*>/g) ?? []) {
      expect(nut, nut).toMatch(/min-h-(12|14|16)/);
    }
  });

  it('gửi ảnh từ nút gợi ý: báo ngay cạnh nút đó và không cho bấm trùng', () => {
    const dangGui = renderToStaticMarkup(
      <CeoChatPanel chiTinNguoi dangGuiAnh onOpenApprovals={vi.fn()} />,
    );
    expect(chu(dangGui)).toContain('Đang gửi ảnh…');
    expect(dangGui).toMatch(/<button[^>]*disabled=""[^>]*>Gửi ảnh sản phẩm mới<\/button>/);
    expect(dangGui).not.toMatch(/<button[^>]*disabled=""[^>]*>Đổi giờ đăng<\/button>/);

    const loi = renderToStaticMarkup(
      <CeoChatPanel
        chiTinNguoi
        thongBaoAnh={{ ok: false, chu: 'Mỗi ảnh tối đa 10 MB.' }}
        onOpenApprovals={vi.fn()}
      />,
    );
    const cho = loi.indexOf('Mỗi ảnh tối đa 10 MB.');
    expect(cho).toBeGreaterThan(loi.indexOf('Gửi ảnh sản phẩm mới'));
    expect(cho).toBeLessThan(loi.indexOf('<textarea'));
  });

  it('khung chat của văn phòng giữ nguyên như cũ', () => {
    const cu = renderToStaticMarkup(<CeoChatPanel onOpenApprovals={vi.fn()} />);
    expect(chu(cu)).toContain('Trò chuyện với CEO');
    expect(chu(cu)).toContain('Gửi CEO');
  });
});

describe('Gửi ảnh sản phẩm (Task 11)', () => {
  const tep = (ten: string, type: string, size = 100) =>
    ({
      name: ten,
      type,
      size,
      arrayBuffer: async () => new Uint8Array([255, 216, 255, 224]).buffer,
    }) as unknown as File;

  it('chặn sớm bằng lời dễ hiểu', () => {
    expect(kiemAnh([tep('a.jpg', 'image/jpeg'), tep('b.png', 'image/png')])).toBe('');
    expect(kiemAnh([])).not.toBe('');
    expect(kiemAnh(Array.from({ length: 6 }, () => tep('a.jpg', 'image/jpeg')))).toContain('5 ảnh');
    expect(kiemAnh([tep('a.jpg', 'image/jpeg', 11 * 1024 * 1024)])).toContain('10 MB');
    expect(kiemAnh([tep('a.gif', 'image/gif')])).toContain('JPG hoặc PNG');
  });

  it('không chặn ở điện thoại tệp không ghi loại hay ảnh HEIC/HEIF: máy chủ kiểm byte', () => {
    expect(kiemAnh([tep('anh', '')])).toBe('');
    expect(kiemAnh([tep('IMG_0001.HEIC', 'image/heic'), tep('IMG_0002.heif', 'image/heif')])).toBe('');
    expect(kiemAnh([tep('a.webp', 'image/webp')])).toContain('JPG hoặc PNG');
    expect(kiemAnh([tep('anh', '', 11 * 1024 * 1024)])).toContain('10 MB');
  });

  it('gửi đúng địa chỉ, ảnh ở dạng base64', async () => {
    const calls: Array<{ url: string; method?: string; body?: unknown }> = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({ url, method: init?.method, body: JSON.parse(String(init?.body)) });
      return new Response(JSON.stringify({ ok: true, tep: ['x'] }), { status: 200 });
    }) as unknown as typeof fetch;
    const res = await guiAnh([tep('a.jpg', 'image/jpeg')], fake);
    expect(res.ok).toBe(true);
    expect(calls).toEqual([
      {
        url: '/api/v5/chu/anh',
        method: 'POST',
        body: { anh: [{ ten: 'a.jpg', du_lieu: '/9j/4A==' }] },
      },
    ]);
  });
});
