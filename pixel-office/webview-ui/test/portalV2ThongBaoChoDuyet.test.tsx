// typescript ~5.9 / pixel-office/webview-ui/test/portalV2ThongBaoChoDuyet.test.tsx / vitest
// Chủ phải thấy ngay khi có bài chờ Đồng ý: dải báo đầu trang Tuần này, huy hiệu đỏ ở thanh bên, số trên tab trình duyệt.
import { cauGiuGio, goDuoc, nhacGoDuoc, trangThaiBai } from '@v2/features/chu/baiLogic.js';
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
    expect(nhacGoDuoc(bai({ trang_thai: 'bo' }), NOW)).toBe(true);
    expect(nhacGoDuoc(bai({}), NOW)).toBe(false);
    expect(nhacGoDuoc(bai({ trang_thai: 'bo', trang_thai_dang: 'go_khoi_lich' }), NOW)).toBe(false);
  });

  it('nhãn: đang gỡ, rồi đã gỡ', () => {
    expect(trangThaiBai(bai({ trang_thai: 'bo' }), NOW).nhan).toBe('Đang gỡ khỏi lịch');
    expect(trangThaiBai(bai({ trang_thai: 'bo', trang_thai_dang: 'go_khoi_lich' }), NOW).nhan).toBe('Đã gỡ khỏi lịch');
    expect(trangThaiBai(bai({}), NOW).nhan).toBe('Đã hẹn trên Facebook');
  });
});

describe('bài đã đồng ý bị bài cũ giữ giờ', () => {
  const NOW = Date.parse('2026-12-10T19:00:00+07:00');
  const bai = (o: Partial<BaiTuan>) =>
    ({ trang_thai: 'dong_y', trang_thai_dang: null, gio_dang: '2026-12-12T20:00:00+07:00', link_dang: null, ...o }) as BaiTuan;

  it('nói chưa vào lịch và vì sao, không báo Đã đồng ý suông', () => {
    const giu = bai({ bai_giu_gio: { ma_bai: 'T1207-01', dang_go: false } });
    expect(trangThaiBai(giu, NOW)).toMatchObject({ nhan: 'Chưa vào lịch', kieu: 'cho' });
    expect(cauGiuGio(giu, NOW)).toContain('Gỡ bài cũ khỏi lịch');
    expect(cauGiuGio(bai({ bai_giu_gio: { ma_bai: 'T1207-01', dang_go: true } }), NOW)).toContain('Đang gỡ bài cũ');
  });

  it('máy chủ bản cũ không gửi trường này, hay bài đã quá giờ, thì như trước', () => {
    expect(trangThaiBai(bai({}), NOW).nhan).toBe('Đã đồng ý');
    expect(cauGiuGio(bai({}), NOW)).toBe('');
    const tre = bai({ gio_dang: '2026-12-10T18:00:00+07:00', bai_giu_gio: { ma_bai: 'T1207-01', dang_go: false } });
    expect(cauGiuGio(tre, NOW)).toBe('');
    expect(trangThaiBai(tre, NOW).nhan).toBe('Quá giờ đăng');
  });

  it('dòng lịch hiện câu đó ngay dưới bài', async () => {
    const { renderToStaticMarkup } = await import('react-dom/server');
    const { LichTuanGon } = await import('@v2/features/chu/LichTuanGon.js');
    const mot = (o: object) =>
      ({
        ma_bai: 'T2', loai: 'video', mau: 'xanh', vi_sao: '', chu_thich: 'Bài thử', tep: [], tep_url: [], co_ai: false, ma_bam: 'h',
        tu_rui_ro: [], gio_chu: 'Thứ Bảy, 8 giờ tối', luc_dang: null, can_xac_nhan_gia: false, ...bai({}), ...o,
      }) as unknown as BaiTuan;
    const ve = (b: BaiTuan) =>
      renderToStaticMarkup(
        <LichTuanGon
          duLieu={{ tuan: '2026-12-07', tieu_de: '', bai: [b], tam_dung: false, ly_do_tam_dung: '' }}
          now={NOW} ngay="2026-12-12" onChonNgay={() => {}} onXemBai={() => {}}
        />,
      );
    expect(ve(mot({ bai_giu_gio: { ma_bai: 'T1', dang_go: false } }))).toContain('data-testid="lich-giu-gio-T2"');
    expect(ve(mot({}))).not.toContain('lich-giu-gio-');
  });
});

describe('lịch tuần có nút Gỡ khỏi lịch', () => {
  it('chỉ dòng bài đang hẹn có nút, và chỉ khi trang truyền hàm gỡ', async () => {
    const { renderToStaticMarkup } = await import('react-dom/server');
    const { LichTuanGon } = await import('@v2/features/chu/LichTuanGon.js');
    const now = Date.parse('2026-12-10T19:00:00+07:00');
    const mot = (ma: string, dang: string | null) =>
      ({
        ma_bai: ma, loai: 'video', mau: 'xanh', vi_sao: '', chu_thich: 'Bài thử', tep: [], tep_url: [], co_ai: false,
        ma_bam: 'h', trang_thai: 'dong_y', trang_thai_dang: dang, tu_rui_ro: [], gio_chu: 'Thứ Bảy, 8 giờ tối',
        gio_dang: '2026-12-12T20:00:00+07:00', luc_dang: null, link_dang: null, can_xac_nhan_gia: false,
      }) as unknown as BaiTuan;
    const duLieu = { tuan: '2026-12-07', tieu_de: '', bai: [mot('T1', 'da_hen'), mot('T2', null)], tam_dung: false, ly_do_tam_dung: '' };
    const co = renderToStaticMarkup(
      <LichTuanGon duLieu={duLieu} now={now} ngay="2026-12-12" onChonNgay={() => {}} onXemBai={() => {}} onGoKhoiLich={async () => ''} />,
    );
    expect(co).toContain('data-testid="lich-go-T1"');
    expect(co).not.toContain('data-testid="lich-go-T2"');
    expect(co).toContain('Gỡ khỏi lịch');
    const khong = renderToStaticMarkup(<LichTuanGon duLieu={duLieu} now={now} ngay="2026-12-12" onChonNgay={() => {}} onXemBai={() => {}} />);
    expect(khong).not.toContain('lich-go-');
  });
});
