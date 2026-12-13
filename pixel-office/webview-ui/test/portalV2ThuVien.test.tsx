// typescript ~5.9 / pixel-office/webview-ui/test/portalV2ThuVien.test.tsx / vitest
import type { PhieuDto } from '@v2/api/phieuApi.js';
import { formBanDau, thanGiao } from '@v2/features/giao-viec/giaoViec.js';
import { GiaoViecForm } from '@v2/features/giao-viec/GiaoViecDialog.js';
import { ChonVideo } from '@v2/features/thu-vien/ChonVideo.js';
import { TaoAnhAi } from '@v2/features/thu-vien/TaoAnhAi.js';
import {
  datMaGoogle,
  giaVnd,
  layMoTa,
  layTaoAnh,
  taoAnhAi,
  type TrangThaiTaoAnh,
} from '@v2/features/thu-vien/taoAnhApi.js';
import { FormNhanVat } from '@v2/features/thu-vien/TheForm.js';
import {
  cauTomTat,
  chonBanDau,
  type ChonVideoGiaTri,
  coVideo,
  doiNhanVat,
  doiSanPham,
  doiVideoCuaPhieu,
  layThuVien,
  loiChon,
  loiTep,
  luuThe,
  taiAnh,
  type ThuVien,
} from '@v2/features/thu-vien/thuVienApi.js';
import { ThuVienView } from '@v2/features/thu-vien/ThuVienPage.js';
import { VideoCuaPhieu } from '@v2/features/thu-vien/VideoCuaPhieu.js';
import { viewTuThe } from '@v2/lib/portalNav.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const nhanVat = (id: number, ten: string, macDinh = false) => ({
  id,
  ten,
  gioi: 'nu' as const,
  mien: 'northern' as const,
  giong: 'Kore',
  toc: '',
  trang_phuc: '',
  ghi_chu: '',
  loai: 'ai' as const,
  cho_phep_luc: '',
  mac_dinh: macDinh,
  anh: `/api/v6/thu-vien/anh?duong=nv${id}`,
  mo_ta: 'Giọng nữ, miền Bắc',
});
const sanPham = (id: number, ten: string, soAnh: number) => ({
  id,
  ten,
  ghi_chu: '',
  anh: Array.from({ length: soAnh }, (_, i) => ({ tep: `${id}-${i}`, url: `/anh/${id}-${i}` })),
});
const tv: ThuVien = {
  nhan_vat: [nhanVat(1, 'Lan', true), nhanVat(2, 'Mai')],
  san_pham: [sanPham(5, 'Trà sen', 3), sanPham(6, 'Cà phê', 6)],
  giong: { nu: ['Kore'], nam: ['Puck'] },
  so_anh_toi_da: 8,
  so_nhan_vat_toi_da: 4,
};
const RONG: ChonVideoGiaTri = { nhanVat: [], khongNguoi: false, sanPham: [], khongSanPham: false };
const roster = [{ slug: 'ceo', display_name: 'CEO', active: true }] as RosterRoleItem[];

function fetchGia(status: number, than: unknown, goi: string[] = []): typeof fetch {
  return (async (url: string, init?: RequestInit) => {
    goi.push(`${init?.method ?? 'GET'} ${url} ${String(init?.body ?? '')}`);
    return new Response(JSON.stringify(than), { status });
  }) as unknown as typeof fetch;
}

describe('Nhân vật, sản phẩm cho video', () => {
  it('chọn sẵn nhân vật mặc định; bấm thẻ thì bật tắt và ô Không có tự nhả', () => {
    expect(chonBanDau(tv).nhanVat).toEqual([1]);
    expect(chonBanDau(null)).toMatchObject(RONG);
    // Người mặc định chọn sẵn: bấm người khác là thay; chủ đã bấm rồi thì mới cộng thêm người.
    const doi = doiNhanVat(chonBanDau(tv), 2);
    expect(doi.nhanVat).toEqual([2]);
    expect(doiNhanVat(doi, 1).nhanVat).toEqual([2, 1]);
    expect(doiNhanVat(chonBanDau(tv), 1).nhanVat).toEqual([]);
    const khong = { ...RONG, khongNguoi: true, khongSanPham: true };
    expect(doiNhanVat(khong, 2)).toMatchObject({ nhanVat: [2], khongNguoi: false, khongSanPham: true });
    expect(doiNhanVat({ ...RONG, nhanVat: [1, 2] }, 1).nhanVat).toEqual([2]);
    expect(doiSanPham(khong, 5)).toMatchObject({ sanPham: [5], khongSanPham: false });
  });

  it('tóm tắt và báo vượt giới hạn ảnh của Flow', () => {
    expect(cauTomTat({ ...RONG, nhanVat: [1], khongSanPham: true }, tv)).toBe(
      'Nhân vật: Lan. Sản phẩm: không có sản phẩm.',
    );
    expect(cauTomTat(RONG, tv)).toContain('đội đề xuất');
    expect(loiChon({ ...RONG, sanPham: [5] }, tv)).toBe('');
    expect(loiChon({ ...RONG, sanPham: [5, 6] }, tv)).toContain('9 ảnh');
  });

  it('nhận ra việc có video, không khớp giữa chữ', () => {
    for (const c of ['Làm 3 video trà sen', 'quay REEL Tết', 'đăng TikTok']) expect(coVideo(c)).toBe(true);
    for (const c of ['Viết 3 bài Facebook', 'eclipse', 'videographer']) expect(coVideo(c)).toBe(false);
  });

  it('giao việc gửi lựa chọn, cả việc thường lẫn mục tiêu 6 dòng; không bật thì không gửi khoá', () => {
    const f = { ...formBanDau(roster, [], null), noiDung: 'Video trà sen' };
    expect('video' in thanGiao(f)).toBe(false);
    const video = { ...RONG, nhanVat: [1], sanPham: [5] };
    const than = { nhan_vat: [1], khong_nguoi: false, san_pham: [5], khong_san_pham: false };
    expect(thanGiao({ ...f, video }).video).toEqual(than);
    const sau = thanGiao({ ...f, video, sauDongMo: true });
    expect(sau.sau_dong).toBeDefined();
    expect(sau.video).toEqual(than);
  });

  it('hộp Giao việc: có chữ video thì mời chọn, bật lên thì hiện hai hàng, quá ảnh thì khoá nút Giao', () => {
    const ve = (noiDung: string, video: ChonVideoGiaTri | null) =>
      renderToStaticMarkup(
        <GiaoViecForm
          form={{ ...formBanDau(roster, [], null), noiDung, video }}
          onChange={() => undefined}
          roster={roster}
          duAn={[]}
          dangGui={false}
          loi={null}
          thuVien={tv}
          onGiao={() => undefined}
          onHuy={() => undefined}
        />,
      );
    expect(ve('Viết bài', null)).not.toContain('giao-viec-moi-video');
    expect(ve('Làm video trà', null)).toContain('giao-viec-moi-video');
    const mo = ve('Làm video trà', { ...RONG, nhanVat: [1] });
    expect(mo).toContain('Ai xuất hiện trong video?');
    expect(mo).toContain('chỉ chạy khi anh/chị duyệt');
    expect(mo).not.toContain('giao-viec-moi-video');
    const nutGiao = (html: string) => /<button[^>]*data-testid="giao-viec-gui"[^>]*>/.exec(html)?.[0] ?? '';
    expect(nutGiao(mo)).not.toContain('disabled=""');
    expect(nutGiao(ve('Làm video trà', { ...RONG, sanPham: [5, 6] }))).toContain('disabled=""');
  });

  it('hai hàng chọn đánh dấu thẻ đang chọn; thư viện trống vẫn có lối thêm', () => {
    const html = renderToStaticMarkup(
      <ChonVideo thuVien={tv} giaTri={{ ...RONG, nhanVat: [2] }} onChange={() => undefined} />,
    );
    expect(html).toMatch(/aria-pressed="true"[^>]*data-testid="chon-video-nv-2"/);
    expect(html).toMatch(/aria-pressed="false"[^>]*data-testid="chon-video-nv-1"/);
    const trong = renderToStaticMarkup(
      <ChonVideo thuVien={{ ...tv, nhan_vat: [], san_pham: [] }} giaTri={RONG} onChange={() => undefined} />,
    );
    expect(trong).toContain('Thêm nhân vật');
    expect(trong).toContain('Thêm sản phẩm');
  });

  it('người thật thì form đòi xác nhận đồng ý; nhân vật AI thì không', () => {
    const ve = (loai: 'ai' | 'nguoi_that') =>
      renderToStaticMarkup(
        <FormNhanVat
          thuVien={tv}
          cu={{ ...nhanVat(1, 'Lan'), loai }}
          onXong={() => undefined}
          onHuy={() => undefined}
        />,
      );
    expect(ve('nguoi_that')).toContain('đã đồng ý cho dùng hình và giọng');
    expect(ve('ai')).not.toContain('đã đồng ý cho dùng hình và giọng');
  });

  it('trang thư viện: trống thì mời thêm, có thẻ thì hiện tên, giọng, mặc định', () => {
    const ve = (t: ThuVien) =>
      renderToStaticMarkup(<ThuVienView thuVien={t} onMo={() => undefined} onBo={() => undefined} />);
    expect(ve({ ...tv, nhan_vat: [], san_pham: [] })).toContain('Thêm người đầu tiên');
    const html = ve(tv);
    expect(html).toContain('Lan');
    expect(html).toContain('Mặc định');
    expect(html).toContain('6 ảnh');
  });

  it('trang phiếu: hiện ảnh đã chọn và nút Đổi; phiếu đóng thì chỉ xem; phiếu không dính video thì ẩn', () => {
    const phieu = (p: Partial<PhieuDto>) =>
      ({ ma: '1', tieu_de: 'Bài viết', mo_ta: '', trang_thai: 'todo', video: null, ...p }) as PhieuDto;
    const video = {
      ma_goc: '1',
      ban: 1,
      nhan_vat: [{ id: 1, nhan: 'NV1', ten: 'Lan', anh: '/a', mo_ta: 'Giọng nữ, miền Bắc' }],
      khong_nguoi: false,
      san_pham: [],
      khong_san_pham: true,
    };
    const ve = (p: Partial<PhieuDto>) => renderToStaticMarkup(<VideoCuaPhieu phieu={phieu(p)} />);
    expect(ve({})).toBe('');
    expect(ve({ tieu_de: 'Làm video Tết' })).toContain('Chưa chọn');
    const co = ve({ video });
    expect(co).toContain('Lan');
    expect(co).toContain('Không có sản phẩm');
    expect(co).toContain('issue-video-doi');
    expect(ve({ video, trang_thai: 'done' })).not.toContain('issue-video-doi');
  });

  it('gọi đúng đường, đúng phương thức; lỗi trả câu của máy chủ', async () => {
    const goi: string[] = [];
    expect(await luuThe('nhan-vat', null, { ten: 'Lan' }, fetchGia(200, { the: { id: 9 } }, goi))).toEqual({
      ok: true,
      id: 9,
    });
    await luuThe('san-pham', 5, { ten: 'Trà' }, fetchGia(200, { the: { id: 5 } }, goi));
    expect(await doiVideoCuaPhieu('261213-01', { ...RONG, nhanVat: [1] }, fetchGia(200, {}, goi))).toBe('');
    expect(goi.map((g) => g.split(' ').slice(0, 2).join(' '))).toEqual([
      'POST /api/v6/thu-vien/nhan-vat',
      'PATCH /api/v6/thu-vien/san-pham/5',
      'PUT /api/v6/phieu/261213-01/video',
    ]);
    expect(await luuThe('nhan-vat', null, {}, fetchGia(400, { detail: 'Đã có tên Lan' }))).toEqual({
      ok: false,
      loi: 'Đã có tên Lan',
    });
    expect((await layThuVien(fetchGia(200, { ok: true, ...tv }))).trang).toBe('co');
    expect((await layThuVien(fetchGia(404, {}))).trang).toBe('loi');
  });

  it('ảnh sai loại hoặc quá nặng thì báo ngay, không tải lên', async () => {
    const goi: string[] = [];
    const heic = new File(['x'], 'a.heic', { type: 'image/heic' });
    expect(await taiAnh(heic, fetchGia(200, {}, goi))).toMatchObject({ ok: false });
    expect(goi).toEqual([]);
    expect(loiTep({ type: 'image/png', size: 11 * 1024 * 1024 } as File)).toContain('10 MB');
    const ok = await taiAnh(
      new File(['x'], 'a.png', { type: 'image/png' }),
      fetchGia(200, { tep: 'a.png', url: '/u' }, goi),
    );
    expect(ok).toEqual({ ok: true, anh: { tep: 'a.png', url: '/u' } });
    expect(goi[0]).toContain('POST /api/v6/thu-vien/anh');
  });

  it('trang mở từ link cũ không đổi', () => {
    expect(viewTuThe('?the=ket-qua')).toEqual({ kind: 'page', page: 'tuan-nay' });
  });
});

describe('Tạo nhân vật bằng AI', () => {
  const tt: TrangThaiTaoAnh = {
    co_ma: true,
    so_anh: 4,
    gia_vnd: 3600,
    con_lai_hom_nay: 40,
    trang_tao_ma: 'https://aistudio.google.com/api-keys',
    trang_gemini: 'https://gemini.google.com/app',
  };
  const ve = (banDau: TrangThaiTaoAnh, hostname = 'localhost') =>
    renderToStaticMarkup(
      <TaoAnhAi
        gioi="nu"
        toc=""
        trangPhuc=""
        dangChon=""
        onChon={() => undefined}
        banDau={banDau}
        hostname={hostname}
      />,
    );
  const du = { gioi: 'nu', tuoi: '26-35', mo_ta: 'cười hiền', toc: '', trang_phuc: '' } as const;

  it('có mã: nút ghi rõ số ảnh và giá; hết lượt trong ngày thì khoá nút', () => {
    expect(giaVnd(3600)).toBe('3.600đ');
    const html = ve(tt);
    expect(html).toContain('Tạo 4 ảnh (khoảng 3.600đ)');
    expect(html).not.toContain('Dán mã Google');
    expect(ve({ ...tt, con_lai_hom_nay: 3 })).toMatch(/<button[^>]*disabled=""[^>]*tao-anh-ai-nut/);
  });

  it('chưa có mã: hướng dẫn dán mã (che chữ) và lối miễn phí; qua mạng ngoài thì không cho dán', () => {
    const html = ve({ ...tt, co_ma: false });
    expect(html).toMatch(/<input[^>]*type="password"/);
    expect(html).toContain('Chép mô tả');
    expect(html).not.toContain('tao-anh-ai-nut');
    const xa = ve({ ...tt, co_ma: false }, 'abc.trycloudflare.com');
    expect(xa).not.toContain('type="password"');
    expect(xa).toContain('ngay trên máy chủ');
    expect(xa).toContain('Chép mô tả');
  });

  it('gọi đúng đường; lỗi trả câu của máy chủ', async () => {
    const goi: string[] = [];
    expect((await layTaoAnh(fetchGia(200, tt, goi)))?.co_ma).toBe(true);
    expect(await datMaGoogle(' AIza ', fetchGia(200, tt, goi))).toMatchObject({ ok: true });
    expect(await layMoTa(du, fetchGia(200, { mo_ta: 'Portrait' }, goi))).toEqual({ ok: true, moTa: 'Portrait' });
    const anh = [{ tep: 'a.png', url: '/a' }];
    expect(await taoAnhAi(du, fetchGia(200, { ...tt, anh }, goi))).toMatchObject({ ok: true, anh });
    expect(goi.map((g) => g.split(' ').slice(0, 2).join(' '))).toEqual([
      'GET /api/v6/tao-nhan-vat',
      'POST /api/v6/tao-nhan-vat/ma',
      'POST /api/v6/tao-nhan-vat/mo-ta',
      'POST /api/v6/tao-nhan-vat/anh',
    ]);
    expect(goi[1]).toContain('{"ma":"AIza"}');
    expect(await taoAnhAi(du, fetchGia(400, { detail: 'Chưa bật thanh toán' }))).toEqual({
      ok: false,
      loi: 'Chưa bật thanh toán',
    });
  });
});
