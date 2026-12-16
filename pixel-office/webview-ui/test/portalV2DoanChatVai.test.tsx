// typescript ~5.9 / pixel-office/webview-ui/test/portalV2DoanChatVai.test.tsx / vitest
import { cauTrangThai, gopTin, type TinDoanChat, urlDoanChat } from '@v2/features/chat/doanChatApi.js';
import { ChuCauTraLoi, DoanChatVai, TinCuaDoan, TinDangCho } from '@v2/features/chat/DoanChatVai.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const tin = (o: Partial<TinDoanChat> = {}): TinDoanChat => ({
  id: '10.0',
  loai: 'vai',
  tu: '',
  noi_dung: 'Xong rồi',
  luc: '2026-12-16T03:00:00Z',
  ...o,
});

describe('đoạn chat của từng nhân sự', () => {
  it('gộp tin theo vị trí trong bản ghi, không lặp', () => {
    const cu = [tin({ id: '900.0' }), tin({ id: '1000.0', noi_dung: 'cũ' })];
    const ra = gopTin(cu, [tin({ id: '1000.0', noi_dung: 'mới' }), tin({ id: '20.1' }), tin({ id: '20.0' })]);
    expect(ra.map((t) => t.id)).toEqual(['20.0', '20.1', '900.0', '1000.0']);
    expect(ra[3].noi_dung).toBe('mới');
  });

  it('đường gọi: trang đầu không kèm con trỏ, lướt lên thì kèm', () => {
    expect(urlDoanChat('content', {})).toBe('/api/v6/nhan-su/content/doan-chat');
    expect(urlDoanChat('content', { phien: 'S2', truoc: 0 })).toBe('/api/v6/nhan-su/content/doan-chat?phien=S2&truoc=0');
  });

  it('phân biệt lời chủ, đồng nghiệp, vai và lời đánh thức', () => {
    const ve = (o: Partial<TinDoanChat>) => renderToStaticMarkup(<TinCuaDoan tin={tin(o)} ten='Content' />);
    expect(ve({ loai: 'chu' })).toContain('Bạn');
    expect(ve({ loai: 'dong_nghiep', tu: 'Media' })).toContain('Media');
    expect(ve({})).toContain('Content');
    expect(ve({ loai: 'danh_thuc', tu: 'Được giao việc' })).toContain('Được giao việc');
    expect(ve({ loai: 'loi' })).toContain('Lượt này lỗi');
    expect(renderToStaticMarkup(<TinDangCho tin={{ id: 'cho-1', noi_dung: 'Chào', luc: '' }} />)).toContain('Đang chờ nhận');
  });

  it('chữ đậm và tên tệp đọc được, không hiện đường dẫn, không chèn HTML', () => {
    const html = renderToStaticMarkup(<ChuCauTraLoi chu='**Xong** [kịch bản](thanh-pham/a.md) `C6` <b>x</b>' />);
    expect(html).toContain('<strong>Xong</strong>');
    expect(html).toContain('kịch bản');
    expect(html).not.toContain('thanh-pham/a.md');
    expect(html).toContain('&lt;b&gt;');
  });

  it('khung có ô nhắn, không còn chọn làn', () => {
    const html = renderToStaticMarkup(<DoanChatVai slug='content' ten='Content' />);
    expect(html).toContain('doan-chat-o-nhap');
    expect(html).not.toContain('Làn 1');
    expect(cauTrangThai({ co_doan_chat: true, trang_thai: 'cho_lenh' }, 'Content')).toContain('vài giây');
    expect(cauTrangThai({ co_doan_chat: false, trang_thai: 'nghi' }, 'Content')).toContain('chưa có đoạn chat');
  });
});
