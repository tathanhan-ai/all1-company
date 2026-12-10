// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TongQuan.test.tsx / vitest
import type { NgayThongKe } from '@v2/api/phieuApi.js';
import { formatVnd } from '@v2/api/portalApi.js';
import {
  BieuDoLuotChay,
  BieuDoTrangThai,
  BieuDoUuTien,
} from '@v2/components/phieu/BieuDo14Ngay.js';
import { soTongQuan } from '@v2/features/overview/tongQuan.js';
import { TongQuanPage } from '@v2/features/overview/TongQuanPage.js';
import { coLuotChay, nhanNgay, tiLeNgay, tiLeTong } from '@v2/features/phieu/bieuDo.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

function muoiBonNgay(co: boolean): NgayThongKe[] {
  return Array.from({ length: 14 }, (_, i) => ({
    ngay: `2026-12-${String(i + 1).padStart(2, '0')}`,
    theo_trang_thai: { todo: 1, backlog: 2, cancelled: 1 },
    theo_uu_tien: { critical: 1, high: 2, medium: 3, low: 4 },
    ...(co ? { luot_chay: { thanh_cong: 3, loi: 1 } } : {}),
  }));
}

describe('bieu_do_thuan', () => {
  it('nhan_ngay_va_ti_le', () => {
    expect(nhanNgay('2026-12-09')).toBe('09/12');
    const n = (luot_chay?: { thanh_cong: number; loi: number }): NgayThongKe => ({
      ngay: '2026-12-09',
      theo_trang_thai: {},
      theo_uu_tien: {},
      ...(luot_chay ? { luot_chay } : {}),
    });
    expect(tiLeNgay(n({ thanh_cong: 3, loi: 1 }))).toBe(75);
    expect(tiLeNgay(n({ thanh_cong: 0, loi: 0 }))).toBeNull();
    expect(tiLeNgay(n())).toBeNull();
    expect(tiLeTong(muoiBonNgay(true))).toBe(75);
    expect(tiLeTong(muoiBonNgay(false))).toBeNull();
    expect(coLuotChay(muoiBonNgay(true))).toBe(true);
    expect(coLuotChay(muoiBonNgay(false))).toBe(false);
  });
});

describe('bieu_do_ve', () => {
  it('khong_co_luot_chay', () => {
    const html = renderToStaticMarkup(<BieuDoLuotChay ngay={muoiBonNgay(false)} />);
    expect(html).toContain('Chưa có lượt chạy nào.');
  });
  it('co_luot_chay', () => {
    const html = renderToStaticMarkup(<BieuDoLuotChay ngay={muoiBonNgay(true)} />);
    expect(html.match(/data-testid="bieu-do-cot"/g)).toHaveLength(14);
    expect(html).toContain('Thành công');
    expect(html).toContain('Lỗi');
  });
  it('uu_tien_va_trang_thai_tieng_viet', () => {
    const a = renderToStaticMarkup(<BieuDoUuTien ngay={muoiBonNgay(true)} />);
    for (const t of ['Khẩn', 'Cao', 'Vừa', 'Thấp']) expect(a).toContain(t);
    const b = renderToStaticMarkup(<BieuDoTrangThai ngay={muoiBonNgay(true)} />);
    expect(b).toContain('Chờ xếp');
    expect(b).toContain('Huỷ');
    for (const s of ['Succeeded', 'Failed', 'No runs', 'Critical']) {
      expect(a + b).not.toContain(s);
    }
    expect(renderToStaticMarkup(<BieuDoUuTien ngay={[]} />)).toContain('Chưa có phiếu nào.');
  });
});

describe('so_tong_quan_du_phong', () => {
  const duPhong = { nhanSuDangBat: 5, viecDangLam: 7, choDuyet: 2, dangChay: 1 };
  it('chua_co_va_null', () => {
    const mong = { nhanSuDangBat: 5, viecDangLam: 7, chiTieu: '–', choDuyet: 2, dangChay: 1 };
    expect(soTongQuan({ trang: 'chua_co' }, duPhong)).toEqual(mong);
    expect(soTongQuan(null, duPhong)).toEqual(mong);
  });
  it('co_lay_may_chu_tru_cho_duyet', () => {
    const r = soTongQuan(
      {
        trang: 'co',
        data: {
          nhan_su_dang_bat: 9,
          viec_dang_lam: 3,
          chi_tieu_thang_vnd: 1500000,
          cho_duyet: 4,
          dang_chay: 2,
        },
      },
      duPhong,
    );
    expect(r).toEqual({
      nhanSuDangBat: 9,
      viecDangLam: 3,
      chiTieu: formatVnd(1500000),
      choDuyet: 2,
      dangChay: 2,
    });
  });
});

describe('trang_tong_quan', () => {
  it('co_bon_o_bieu_do_khong_con_ban_tin_cu', () => {
    const ctx = {
      v4State: null,
      overview: null,
      fullRoster: [],
      skillsCatalog: [],
      workspaces: [],
      activeCompanySlug: 'x',
      pendingQuestions: [],
      backupStatus: null,
      retrospective: null,
    } as unknown as PortalV2Context;
    const html = renderToStaticMarkup(
      <TongQuanPage ctx={ctx} tongQuan={{ trang: 'chua_co' }} ngay={muoiBonNgay(true)} phieuGanDay={[]} />,
    );
    for (const id of ['nhan-su', 'dang-lam', 'chi-tieu', 'cho-duyet']) {
      expect(html).toContain(`data-testid="tong-quan-o-${id}"`);
    }
    for (const t of ['Nhân sự đang bật', 'Việc đang làm', 'Chi tiêu tháng', 'Chờ duyệt', 'Phiếu gần đây']) {
      expect(html).toContain(t);
    }
    expect(html).toContain('Lượt chạy theo ngày');
    // 10/12/2026: bản tin cũ (ô số lặp, trò chuyện CEO, khối bàn giao) không còn nằm dưới Tổng quan.
    expect(html).not.toContain('data-testid="tong-quan-ban-tin"');
    expect(html).not.toContain('data-testid="v2-overview-page"');
    expect(html).not.toContain('Trò chuyện với CEO');
    expect(html).toContain('<h1');
  });
});
