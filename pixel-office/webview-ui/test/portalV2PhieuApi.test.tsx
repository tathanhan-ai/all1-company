// typescript ~5.9 / pixel-office/webview-ui/test/portalV2PhieuApi.test.tsx / vitest
import type { KetQuaDoc } from '@v2/api/phieuApi.js';
import {
  chayNgay,
  danhSach,
  guiBinhLuan,
  layBinhLuan,
  layDanhSachPhieu,
  layDuAn,
  layHoatDong,
  layLuotChay,
  layMotDuAn,
  layMotNhanSu,
  layMucTieu,
  layNhanSu,
  layPhieu,
  layThongKe,
  layTongQuan,
  loiGhi,
  suaPhieu,
  tamDungNhanSu,
  taoPhieu,
} from '@v2/api/phieuApi.js';
import { dangKyLamMoi, gopKetQua, lamMoiV6 } from '@v2/api/useV6.js';
import { describe, expect, it, vi } from 'vitest';

interface Goi {
  url: string;
  method: string;
  body: unknown;
}

function fetchGia(status = 200, body: unknown = {}) {
  const goi: Goi[] = [];
  const f = (async (url: string, init?: RequestInit) => {
    goi.push({
      url,
      method: init?.method ?? 'GET',
      body: typeof init?.body === 'string' ? JSON.parse(init.body) : undefined,
    });
    return new Response(JSON.stringify(body), { status });
  }) as unknown as typeof fetch;
  return { f, goi };
}

describe('lớp gọi API /api/v6', () => {
  it('goi_dung_duong_v6', async () => {
    const { f, goi } = fetchGia(200, {
      phieu: [],
      viec_con: [],
      binh_luan: [],
      hoat_dong: [],
      du_an: [],
      muc_tieu: [],
      ngay: [],
      luot_chay: [],
      nhan_su: [],
    });
    await layDanhSachPhieu(undefined, f);
    await layDanhSachPhieu({ muc_tieu_id: 3 }, f);
    await layPhieu('261209-03a', f);
    await layBinhLuan('261209-03a', f);
    await layHoatDong('261209-03a', f);
    await layDuAn(f);
    await layMotDuAn(7, f);
    await layMucTieu(f);
    await layThongKe(undefined, f);
    await layThongKe('ceo', f);
    await layLuotChay({ vai: 'content', ma_phieu: '261209-01', gioi_han: 20 }, f);
    await layLuotChay({}, f);
    await layNhanSu(f);
    await layMotNhanSu('content', f);
    await layMotNhanSu('a b', f);
    await layTongQuan(f);
    expect(goi.map((g) => g.url)).toEqual([
      '/api/v6/phieu',
      '/api/v6/phieu?muc_tieu_id=3',
      '/api/v6/phieu/261209-03a',
      '/api/v6/phieu/261209-03a/binh-luan',
      '/api/v6/phieu/261209-03a/hoat-dong',
      '/api/v6/du-an',
      '/api/v6/du-an/7',
      '/api/v6/muc-tieu',
      '/api/v6/thong-ke',
      '/api/v6/thong-ke?vai=ceo',
      '/api/v6/luot-chay?vai=content&ma_phieu=261209-01&gioi_han=20',
      '/api/v6/luot-chay',
      '/api/v6/nhan-su',
      '/api/v6/nhan-su/content',
      '/api/v6/nhan-su/a%20b',
      '/api/v6/tong-quan',
    ]);
    expect(goi.every((g) => g.method === 'GET')).toBe(true);
  });

  it('bóc khoá bọc ngoài', async () => {
    const p = { ma: 'x' };
    const a = fetchGia(200, { phieu: p, viec_con: [p] });
    expect(await layPhieu('x', a.f)).toEqual({ trang: 'co', data: { phieu: p, viec_con: [p] } });
    const b = fetchGia(200, { phieu: [p] });
    expect(await layDanhSachPhieu(undefined, b.f)).toEqual({ trang: 'co', data: [p] });
    const c = fetchGia(200, { du_an: { id: 7 }, phieu: [p] });
    expect(await layMotDuAn(7, c.f)).toEqual({
      trang: 'co',
      data: { du_an: { id: 7 }, phieu: [p] },
    });
    const d = fetchGia(200, { nhan_su: { slug: 's' }, phieu_gan_day: [], luot_chay: [] });
    expect(await layMotNhanSu('s', d.f)).toEqual({
      trang: 'co',
      data: { nhan_su: { slug: 's' }, phieu_gan_day: [], luot_chay: [] },
    });
    const e = fetchGia(200, { ngay: [{ ngay: '2026-12-09' }] });
    expect(await layThongKe(undefined, e.f)).toEqual({ trang: 'co', data: [{ ngay: '2026-12-09' }] });
  });

  it('doc_404_la_chua_co', async () => {
    expect(await layNhanSu(fetchGia(404).f)).toEqual({ trang: 'chua_co' });
    expect(await layNhanSu(fetchGia(500).f)).toEqual({ trang: 'loi', status: 500 });
    const hong = (async () => {
      throw new Error('mạng hỏng');
    }) as unknown as typeof fetch;
    expect(await layNhanSu(hong)).toEqual({ trang: 'loi', status: 0 });
  });

  it('ghi_dung_phuong_thuc_va_nfc', async () => {
    const nfd = 'Viết bài Tết'.normalize('NFD');
    const nfc = 'Viết bài Tết';
    expect(nfd).not.toBe(nfc);
    const { f, goi } = fetchGia(200, { ok: true });
    await taoPhieu(
      {
        tieu_de: nfd,
        mo_ta: nfd,
        nguoi_nhan: 'ceo',
        uu_tien: 'medium',
        du_an_id: null,
        phieu_cha: null,
        trang_thai: 'todo',
      },
      f,
    );
    await suaPhieu('261209-01', { trang_thai: 'cancelled' }, f);
    await guiBinhLuan('261209-01', nfd, true, f);
    await tamDungNhanSu('content', true, f);
    await chayNgay('content', f);
    expect(goi[0]?.url).toBe('/api/v6/phieu');
    expect(goi[0]?.method).toBe('POST');
    expect((goi[0]?.body as { tieu_de: string }).tieu_de).toBe(nfc);
    expect((goi[0]?.body as { mo_ta: string }).mo_ta).toBe(nfc);
    expect(goi[1]).toEqual({
      url: '/api/v6/phieu/261209-01',
      method: 'PATCH',
      body: { trang_thai: 'cancelled' },
    });
    expect(goi[2]?.url).toBe('/api/v6/phieu/261209-01/binh-luan');
    expect(goi[2]?.method).toBe('POST');
    expect(goi[2]?.body).toEqual({ noi_dung: nfc, mo_lai: true });
    expect(goi[3]).toEqual({
      url: '/api/v6/nhan-su/content/tam-dung',
      method: 'POST',
      body: { tam_dung: true },
    });
    expect(goi[4]?.url).toBe('/api/v6/nhan-su/content/chay-ngay');
    expect(goi[4]?.method).toBe('POST');
  });

  it('loi_ghi', () => {
    expect(loiGhi(403, undefined, 'x')).toBe(
      'Chỉ chủ mới làm được việc này. Mở lại trang bằng đường dẫn có mã của chủ.',
    );
    expect(loiGhi(0, undefined, 'x')).toBe('Không kết nối được máy chủ.');
    expect(loiGhi(400, 'Người nhận không tồn tại.', 'x')).toBe('Người nhận không tồn tại.');
    expect(loiGhi(422, [{ loc: [] }], 'Không lưu được.')).toBe('Không lưu được.');
  });

  it('danh_sach', () => {
    expect(danhSach<number>(null)).toEqual([]);
    expect(danhSach<number>({ trang: 'chua_co' })).toEqual([]);
    expect(danhSach<number>({ trang: 'loi', status: 500 })).toEqual([]);
    expect(danhSach<number>({ trang: 'co', data: [1] })).toEqual([1]);
  });

  it('gop_ket_qua_giu_du_lieu_cu', () => {
    const co: KetQuaDoc<number[]> = { trang: 'co', data: [1] };
    expect(gopKetQua<number[]>(co, { trang: 'loi', status: 500 })).toEqual(co);
    expect(gopKetQua<number[]>(null, { trang: 'loi', status: 500 })).toEqual({
      trang: 'loi',
      status: 500,
    });
    expect(gopKetQua<number[]>(co, { trang: 'chua_co' })).toEqual({ trang: 'chua_co' });
  });

  it('lam_moi_goi_nguoi_dang_ky', () => {
    const cb = vi.fn();
    const huy = dangKyLamMoi(cb);
    lamMoiV6();
    expect(cb).toHaveBeenCalledTimes(1);
    huy();
    lamMoiV6();
    expect(cb).toHaveBeenCalledTimes(1);
  });
});
