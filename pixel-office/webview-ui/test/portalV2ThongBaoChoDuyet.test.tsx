// typescript ~5.9 / pixel-office/webview-ui/test/portalV2ThongBaoChoDuyet.test.tsx / vitest
// Chủ phải thấy ngay khi có bài chờ Đồng ý: dải báo đầu trang Tuần này, huy hiệu đỏ ở thanh bên, số trên tab trình duyệt.
import { goDuoc, trangThaiBai } from '@v2/features/chu/baiLogic.js';
import { baiChoSomNhat } from '@v2/features/chu/TuanNayAdminPage.js';
import { soViecChoChu, tieuDeVoiSoCho } from '@v2/lib/tieuDeTab.js';
import { describe, expect, it } from 'vitest';

import type { BaiTuan, TuanNay } from '../src/portal-v2/features/chu/chuApi.js';

const lo = (bai: Array<{ trang_thai: string; gio_dang: string; gio_chu: string }>) => ({ bai }) as unknown as TuanNay;

describe('thông báo bài chờ duyệt', () => {
  it('bài chờ sớm nhất theo giờ đăng, bỏ bài đã đồng ý', () => {
    const d = lo([
      { trang_thai: 'cho', gio_dang: '2026-12-15T20:00:00+07:00', gio_chu: 'Thứ Ba, 8 giờ tối' },
      { trang_thai: 'dong_y', gio_dang: '2026-12-13T20:00:00+07:00', gio_chu: 'Chủ nhật, 8 giờ tối' },
      { trang_thai: 'cho', gio_dang: '2026-12-14T20:00:00+07:00', gio_chu: 'Thứ Hai, 8 giờ tối' },
    ]);
    expect(baiChoSomNhat(d)?.gio_chu).toBe('Thứ Hai, 8 giờ tối');
    expect(baiChoSomNhat(lo([]))).toBeNull();
    expect(baiChoSomNhat(null)).toBeNull();
  });

  it('tiêu đề tab có số việc chờ, không chồng số cũ', () => {
    expect(soViecChoChu({ baiCho: 2, lanDo: 1, cauHoi: 0, canChu: 1 })).toBe(4);
    expect(tieuDeVoiSoCho('Văn phòng AI', 4)).toBe('(4) Văn phòng AI');
    expect(tieuDeVoiSoCho('(4) Văn phòng AI', 2)).toBe('(2) Văn phòng AI');
    expect(tieuDeVoiSoCho('(2) Văn phòng AI', 0)).toBe('Văn phòng AI');
  });
});

describe('gỡ khỏi lịch', () => {
  const NOW = Date.parse('2026-12-10T19:00:00+07:00');
  const bai = (o: Partial<BaiTuan>) =>
    ({ trang_thai: 'dong_y', trang_thai_dang: 'da_hen', gio_dang: '2026-12-12T20:00:00+07:00', link_dang: null, ...o }) as BaiTuan;

  it('chỉ hiện nút với bài đang hẹn, chưa tới giờ, chủ chưa bấm gỡ', () => {
    expect(goDuoc(bai({}), NOW)).toBe(true);
    expect(goDuoc(bai({ trang_thai_dang: 'dang_hen' }), NOW)).toBe(true);
    expect(goDuoc(bai({ trang_thai: 'bo' }), NOW)).toBe(false);
    expect(goDuoc(bai({ trang_thai_dang: 'da_len' }), NOW)).toBe(false);
    expect(goDuoc(bai({ trang_thai_dang: null }), NOW)).toBe(false);
    expect(goDuoc(bai({ gio_dang: '2026-12-10T18:00:00+07:00' }), NOW)).toBe(false);
  });

  it('nhãn: đang gỡ, rồi đã gỡ', () => {
    expect(trangThaiBai(bai({ trang_thai: 'bo' }), NOW).nhan).toBe('Đang gỡ khỏi lịch');
    expect(trangThaiBai(bai({ trang_thai: 'bo', trang_thai_dang: 'go_khoi_lich' }), NOW).nhan).toBe('Đã gỡ khỏi lịch');
    expect(trangThaiBai(bai({}), NOW).nhan).toBe('Đã hẹn trên Facebook');
  });
});
