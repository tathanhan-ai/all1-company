// typescript ~5.9 / pixel-office/webview-ui/test/trangKhongTrang.test.tsx / vitest
// Mở http://127.0.0.1:3100/ không có ?token=: cookie còn hợp lệ thì hiện văn phòng; không có quyền thì nói cách vào
// lại; giao diện lỗi khi hiện thì nói tải lại. Không bao giờ để #root rỗng (trang trắng).
import { ChanTrangTrang, ManHinhKhongCoQuyen } from '@v2/components/khoi-dong/ManHinhKhoiDong.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import {
  CAU_LOI_HIEN_TRANG,
  CAU_MO_LAI_LINK,
  DUONG_HOI_QUYEN,
  dongLoiHienTrang,
  hienLoiKhoiDong,
  kiemQuyenTrang,
} from '../src/transport/kiemQuyen.js';

const traVe = (status: number) => vi.fn(async () => ({ status }));

describe('kiemQuyenTrang', () => {
  it('có mã trong link thì không hỏi máy chủ', async () => {
    const f = traVe(401);
    expect(await kiemQuyenTrang(f, true)).toBe('co-quyen');
    expect(f).not.toHaveBeenCalled();
  });

  it('cookie còn hợp lệ (200) thì hiện văn phòng bình thường', async () => {
    const f = traVe(200);
    expect(await kiemQuyenTrang(f, false)).toBe('co-quyen');
    expect(f).toHaveBeenCalledWith(DUONG_HOI_QUYEN, { credentials: 'same-origin', cache: 'no-store' });
  });

  it('máy chủ trả 401 là không có quyền', async () => {
    expect(await kiemQuyenTrang(traVe(401), false)).toBe('khong-co-quyen');
  });

  it('máy văn phòng chưa trả lời được thì chưa rõ, giao diện vẫn hiện như cũ', async () => {
    expect(await kiemQuyenTrang(traVe(502), false)).toBe('chua-ro');
    expect(await kiemQuyenTrang(traVe(403), false)).toBe('chua-ro');
    const hong = vi.fn(async () => {
      throw new TypeError('Failed to fetch');
    });
    expect(await kiemQuyenTrang(hong, false)).toBe('chua-ro');
  });
});

describe('màn hình thay cho trang trắng', () => {
  it('không có quyền: câu mở lại link có mã đăng nhập', () => {
    const html = renderToStaticMarkup(<ManHinhKhongCoQuyen />);
    expect(CAU_MO_LAI_LINK).toBe(
      'Mở lại đường link có mã đăng nhập (ai-office tunnel url --print-token trong PowerShell)',
    );
    expect(html).toContain(CAU_MO_LAI_LINK);
    expect(html).toContain('data-testid="trang-khong-co-quyen"');
  });

  it('chốt lỗi hiện con bình thường khi không có lỗi', () => {
    const html = renderToStaticMarkup(
      <ChanTrangTrang coMaTrongLink={false}>
        <p>văn phòng</p>
      </ChanTrangTrang>,
    );
    expect(html).toBe('<p>văn phòng</p>');
  });

  it('chốt lỗi bắt lỗi lúc hiện và nói tải lại; không có mã thì kèm câu mở lại link', () => {
    expect(ChanTrangTrang.getDerivedStateFromError()).toEqual({ loi: true });
    for (const coMa of [false, true]) {
      const chot = new ChanTrangTrang({ coMaTrongLink: coMa });
      chot.state = ChanTrangTrang.getDerivedStateFromError();
      const html = renderToStaticMarkup(<>{chot.render()}</>);
      expect(html).toContain(CAU_LOI_HIEN_TRANG);
      expect(html).toContain('data-testid="trang-loi-hien"');
      expect(html.includes(CAU_MO_LAI_LINK)).toBe(!coMa);
    }
  });

  it('khởi động hỏng (trước khi React dựng): ghi chữ thẳng vào #root', () => {
    const ghi: string[] = [];
    const root = { replaceChildren: (...nodes: Node[]) => ghi.push(...nodes.map((n) => String(n))) };
    hienLoiKhoiDong(root, false, (text) => text as unknown as Node);
    expect(ghi).toEqual(dongLoiHienTrang(false));
    expect(ghi.join(' ')).toContain(CAU_MO_LAI_LINK);
    hienLoiKhoiDong(null, false);
  });
});
