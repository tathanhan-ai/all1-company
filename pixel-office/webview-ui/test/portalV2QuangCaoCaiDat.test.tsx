// typescript ~5.9 / pixel-office/webview-ui/test/portalV2QuangCaoCaiDat.test.tsx / vitest
import { baoSauKhiNoi, docTien, loiTu, type QcCaiDat, soBuocXong, vietTien } from '@v2/components/quang-cao/qcCaiDatApi.js';
import { QuangCaoCaiDatCard } from '@v2/components/quang-cao/QuangCaoCaiDatCard.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const caiDat = (o: Partial<QcCaiDat> = {}): QcCaiDat => ({
  ok: true,
  ket_noi: [{ id: 1, ten: 'Shop', trang_thai: 'hoat_dong', luc: null }],
  tai_khoan: [
    {
      ma: '111',
      ten: 'Shop A',
      tien_te: 'VND',
      bat: true,
      trang: { ma: '777', ten: 'Trang Shop A' },
      muc_tieu: { loai: 'tin_nhan', gia: 25000 },
      lech_gio_utc: 7,
      chien_dich: [{ ma: '501', ten: 'Thử', trang_thai: 'PAUSED', ngan_sach_ngay: null, quan_ly: true }],
      quyen: { 'facebook-ads': ['xem', 'sua'] },
    },
  ],
  tran: [{ tien_te: 'VND', tran_ngay: 100000, tran_cung: 150000, tran_gia_thau: null, nghi_min: 5, nghi_max: 30 }],
  chay_thu: false,
  cap: 1,
  vai_bat: false,
  quyen_co: ['xem', 'bat_tat', 'sua', 'sao_chep', 'tao', 'xoa'],
  ten_quyen: { xem: 'xem số liệu', sua: 'sửa' },
  buoc: { ket_noi: true, tai_khoan: true, tran: true, giao: true, vai: false },
  ...o,
});

describe('thẻ cài quảng cáo Facebook', () => {
  it('đọc số tiền chủ gõ kiểu Việt', () => {
    expect(docTien('650k')).toBe(650000);
    expect(docTien('1,5tr')).toBe(1500000);
    expect(docTien('300.000đ')).toBe(300000);
    expect(docTien('abc')).toBeNull();
    expect(docTien('0')).toBeNull();
    expect(vietTien(null)).toBe('chưa đặt');
  });

  it('báo những gì đã đặt sẵn sau khi nối mã', () => {
    expect(baoSauKhiNoi({ ok: true, status: 200, data: {} })).toBe('Đã nối. Bật tài khoản ở bước 3.');
    const bao = baoSauKhiNoi({ ok: true, status: 200, data: { da_dat_san: ['bật Chạy thử', 'chọn Trang ALL1'] } });
    expect(bao).toContain('bật Chạy thử; chọn Trang ALL1');
    expect(bao).toContain('sửa nếu muốn');
  });

  it('đếm bước và lời lỗi', () => {
    expect(soBuocXong(caiDat())).toBe(4);
    expect(soBuocXong(null)).toBe(0);
    expect(loiTu({ ok: false, status: 401, data: {} })).toContain('Chỉ chủ');
    expect(loiTu({ ok: false, status: 400, data: { detail: 'Trần cứng sai' } })).toBe('Trần cứng sai');
  });

  it('vẽ đủ 5 bước, ô mã kín, không hiện mã', () => {
    const html = renderToStaticMarkup(<QuangCaoCaiDatCard initial={caiDat()} />);
    for (let i = 1; i <= 5; i += 1) expect(html).toContain(`qc-buoc-${i}`);
    expect(html).toContain('type="password"');
    expect(html).toContain('Trang Shop A');
    expect(html).toContain('Nhờ AI chuẩn bị');
    expect(html).toContain('4/5 bước');
  });
});
