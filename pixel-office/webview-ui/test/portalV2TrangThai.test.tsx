// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TrangThai.test.tsx / vitest
import { PriorityIcon } from '@v2/components/phieu/PriorityIcon.js';
import { StatusIcon } from '@v2/components/phieu/StatusIcon.js';
import {
  buocChu,
  dichChuChon,
  NHAN_TRANG_THAI,
  NHAN_UU_TIEN,
  nhanGocChiTiet,
  trangThaiTuGoc,
} from '@v2/features/phieu/trangThai.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

describe('trạng thái phiếu', () => {
  it('nhan_dung_bo', () => {
    expect(NHAN_TRANG_THAI).toEqual({
      backlog: 'Chờ xếp',
      todo: 'Cần làm',
      in_progress: 'Đang làm',
      in_review: 'Chờ xem lại',
      blocked: 'Kẹt',
      done: 'Xong',
      cancelled: 'Huỷ',
    });
    expect(NHAN_UU_TIEN).toEqual({ critical: 'Khẩn', high: 'Cao', medium: 'Vừa', low: 'Thấp' });
  });

  it('trang_thai_tu_goc', () => {
    expect(trangThaiTuGoc('not_started')).toBe('todo');
    expect(trangThaiTuGoc('pending')).toBe('todo');
    expect(trangThaiTuGoc('backlog')).toBe('backlog');
    expect(trangThaiTuGoc('needs_revision')).toBe('in_progress');
    for (const g of ['review', 'peer_reviewed', 'awaiting_ceo', 'awaiting_ops']) {
      expect(trangThaiTuGoc(g)).toBe('in_review');
    }
    for (const g of ['blocked', 'done', 'cancelled'] as const) expect(trangThaiTuGoc(g)).toBe(g);
    expect(trangThaiTuGoc('la-lung')).toBe('in_progress');
    expect(nhanGocChiTiet('awaiting_ceo')).toBe('Chờ anh/chị duyệt');
    expect(nhanGocChiTiet('awaiting_ops')).toBe('Chờ dán link');
    expect(nhanGocChiTiet('peer_reviewed')).toBe('Đang chấm chéo');
    expect(nhanGocChiTiet('needs_revision')).toBe('Bị trả về');
    expect(nhanGocChiTiet('done')).toBe('Xong');
  });

  it('buoc_chu', () => {
    expect(buocChu('backlog', 'todo')).toBe('duoc');
    expect(buocChu('todo', 'backlog')).toBe('duoc');
    expect(buocChu('in_progress', 'cancelled')).toBe('duoc');
    expect(buocChu('done', 'todo')).toBe('duoc');
    expect(buocChu('cancelled', 'todo')).toBe('duoc');
    expect(buocChu('in_progress', 'done')).toBe('khong_duoc');
    expect(buocChu('done', 'cancelled')).toBe('khong_duoc');
    expect(buocChu('in_review', 'in_progress')).toBe('khong_duoc');
    expect(buocChu('todo', 'todo')).toBe('giu_nguyen');
  });

  it('dich_chu_chon', () => {
    expect(dichChuChon('todo')).toEqual(['backlog', 'cancelled']);
    expect(dichChuChon('done')).toEqual(['todo']);
  });

  it('bieu_tuong_tieng_viet', () => {
    const a = renderToStaticMarkup(<StatusIcon trangThai='in_review' hienChu />);
    const b = renderToStaticMarkup(<PriorityIcon uuTien='critical' hienChu />);
    expect(a).toContain('Chờ xem lại');
    expect(b).toContain('Khẩn');
    for (const html of [a, b]) {
      for (const tu of ['In review', 'Critical', 'Change']) expect(html).not.toContain(tu);
    }
    const c = renderToStaticMarkup(<StatusIcon trangThai='todo' onChange={() => {}} />);
    expect(c).toContain('Đổi trạng thái (hiện tại: Cần làm)');
  });
});
