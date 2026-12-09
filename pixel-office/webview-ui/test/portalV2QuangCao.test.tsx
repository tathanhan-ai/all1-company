// typescript ~5.9 / pixel-office/webview-ui/test/portalV2QuangCao.test.tsx / vitest
import { type ChoDuyet,CHU_CHO_DUYET_API } from '@v2/features/chu/chuApi.js';
import { KhoiQuangCaoView, TheQuangCaoHomNay } from '@v2/features/chu/KhoiQuangCao.js';
import {
  doiHanhDong,
  guiHanhDongQc,
  hanHoanTac,
  nhanTien,
  QC_CHO_DUYET_API,
  QC_DE_NGHI_API,
  QC_TONG_QUAN_API,
  type QcDaLam,
  type QcTongQuan,
  soNhoTuO,
  tongCanDuyet,
} from '@v2/features/chu/quangCaoLogic.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

function giaFetch(status: number, body: unknown) {
  return vi.fn(async () => ({ ok: status < 400, status, json: async () => body }) as unknown as Response);
}

function bodyDau(f: ReturnType<typeof giaFetch>): unknown {
  const goi = f.mock.calls[0] as unknown as [string, RequestInit];
  return JSON.parse(String(goi[1].body));
}

const DE_NGHI = [
  { ma: 'QC-1', ma_bam: 'bam-1', cau: 'Tăng ngân sách chiến dịch Trà lên 360.000đ', het_han: '2026-12-10T09:00:00+07:00' },
];

const KHONG_LAM = { dangGui: false, onHanhDong: vi.fn(), onHoanTac: vi.fn() };

describe('Quảng cáo trên trang của chủ (Task 15b)', () => {
  it('địa chỉ đúng', () => {
    expect(QC_CHO_DUYET_API).toBe('/api/v5/qc/cho-duyet');
    expect(QC_TONG_QUAN_API).toBe('/api/v5/qc/tong-quan');
    expect(QC_DE_NGHI_API).toBe('/api/v5/qc/de-nghi');
    expect(CHU_CHO_DUYET_API).toBe('/api/v5/chu/cho-duyet');
  });

  it('thẻ hiện câu đề nghị và ba nút Duyệt, Bỏ, Sửa số', () => {
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={DE_NGHI} daLam={[]} loi="" {...KHONG_LAM} />));
    expect(html).toContain('Tăng ngân sách chiến dịch Trà lên 360.000đ');
    for (const nut of ['Duyệt', 'Bỏ', 'Sửa số']) expect(html).toContain(nut);
    expect(html).toContain('Quảng cáo');
  });

  it('Duyệt gửi đúng mã và ma_bam', async () => {
    const f = giaFetch(200, { ok: true });
    const kq = await guiHanhDongQc('QC-1', { hanh_dong: 'dong_y', ma_bam: 'bam-1' }, f as unknown as typeof fetch);
    expect(kq.ok).toBe(true);
    const goi = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(goi[0]).toBe('/api/v5/qc/de-nghi/QC-1');
    expect(goi[1].method).toBe('POST');
    expect(bodyDau(f)).toEqual({ hanh_dong: 'dong_y', ma_bam: 'bam-1' });
  });

  it('Sửa số gửi gia_tri_moi nguyên; hoàn tác dùng ma_moi và ma_bam_moi', async () => {
    const f = giaFetch(200, { ok: true, ma_moi: 'QC-2', ma_bam_moi: 'bam-2' });
    const kq = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'sua', ma_bam: 'bam-1', gia_tri_moi: soNhoTuO('350000', 0) as number },
      f as unknown as typeof fetch,
    );
    expect(bodyDau(f)).toEqual({ hanh_dong: 'sua', ma_bam: 'bam-1', gia_tri_moi: 350000 });
    const da = doiHanhDong(DE_NGHI[0], 'sua', kq, 1000);
    expect(da).toMatchObject({ ma: 'QC-2', ma_bam: 'bam-2', loai: 'sua' });
    expect(soNhoTuO('350.000', 0)).toBe(350000);
    expect(soNhoTuO('3,5', 0)).toBeNull();
    expect(soNhoTuO('0', 0)).toBeNull();
    expect(soNhoTuO('', 0)).toBeNull();
    expect(soNhoTuO('-5', 0)).toBeNull();
    expect(soNhoTuO('abc', 0)).toBeNull();
  });

  it('Sửa số đổi đúng đơn vị nhỏ nhất theo tiền tệ: VND và USD', () => {
    expect(soNhoTuO('360.000', 0)).toBe(360000);
    expect(soNhoTuO('360000', 0)).toBe(360000);
    expect(soNhoTuO('12,50', 2)).toBe(1250);
    expect(soNhoTuO('12,5', 2)).toBe(1250);
    expect(soNhoTuO('12', 2)).toBe(1200);
    expect(soNhoTuO('1.250,05', 2)).toBe(125005);
    expect(soNhoTuO('12,505', 2)).toBeNull();
    expect(soNhoTuO('0,00', 2)).toBeNull();
    expect(soNhoTuO('12.5', 2)).toBeNull();
    expect(soNhoTuO('-12,50', 2)).toBeNull();
    const usd = { ...DE_NGHI[0], tien_te: 'USD', so_mu: 2 };
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={[usd, DE_NGHI[0]]} daLam={[]} loi="" {...KHONG_LAM} />));
    expect(nhanTien('USD')).toBe('USD');
    expect(nhanTien('VND')).toBe('đ');
    expect(nhanTien(undefined)).toBe('đ');
    expect(html).toContain('Sửa số');
  });

  it('Hoàn tác hiện trong 10 giây rồi hết, và gửi hoan_tac cùng mã', async () => {
    const da: QcDaLam = doiHanhDong(DE_NGHI[0], 'dong_y', { ok: true, status: 200, data: {} }, 1000);
    expect(hanHoanTac(da, 1000 + 9_999)).toBe(true);
    expect(hanHoanTac(da, 1000 + 10_000)).toBe(false);
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={[]} daLam={[da]} loi="" {...KHONG_LAM} />));
    expect(html).toContain('Hoàn tác');
    const f = giaFetch(200, { ok: true });
    await guiHanhDongQc(da.ma, { hanh_dong: 'hoan_tac', ma_bam: da.ma_bam }, f as unknown as typeof fetch);
    expect(bodyDau(f)).toEqual({ hanh_dong: 'hoan_tac', ma_bam: 'bam-1' });
  });

  it('lỗi 400 hiện đúng lời của máy chủ; 401 và 409 có lời dễ hiểu', async () => {
    const kq400 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'sua', ma_bam: 'x', gia_tri_moi: 9 },
      giaFetch(400, { detail: 'Mức này vượt trần 300.000đ mỗi ngày.' }) as unknown as typeof fetch,
    );
    expect(kq400.ok).toBe(false);
    expect(kq400.loi).toBe('Mức này vượt trần 300.000đ mỗi ngày.');
    const kq401 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'dong_y', ma_bam: 'x' },
      giaFetch(401, { detail: 'Yêu cầu không có chữ ký' }) as unknown as typeof fetch,
    );
    expect(kq401.loi).toMatch(/anh\/chị/);
    expect(kq401.loi).not.toMatch(/chữ ký/);
    const kq409 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'dong_y', ma_bam: 'x' },
      giaFetch(409, { detail: 'Đề nghị đã thay đổi, anh/chị xem lại rồi duyệt lại' }) as unknown as typeof fetch,
    );
    expect(kq409.loi).toContain('Đề nghị đã thay đổi');
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={DE_NGHI} daLam={[]} loi={kq400.loi} {...KHONG_LAM} />));
    expect(html).toContain('Mức này vượt trần 300.000đ mỗi ngày.');
  });

  it('huy hiệu cộng cả đề nghị quảng cáo, không đổi nghĩa các số kia', () => {
    const cd: ChoDuyet = { bai: 2, quang_cao: 3, de_xuat: 1, cau_hoi: 1, tam_dung: false, ly_do_tam_dung: '' };
    expect(tongCanDuyet(cd)).toBe(5);
    expect(tongCanDuyet({ ...cd, quang_cao: undefined })).toBe(2);
    expect(tongCanDuyet(null)).toBe(0);
  });

  it('thẻ Quảng cáo hôm nay: tiền chi, trần, việc em tự làm, và không dùng chữ cấm', () => {
    const tq: QcTongQuan = {
      ngay: '2026-12-09',
      tien_te: [
        { tien_te: 'VND', chi_hom_nay: 120000, chi_hom_nay_viet: '120.000đ', tran: 300000, tran_viet: '300.000đ' },
      ],
      nhan_su: [
        {
          ma: 'facebook-ads',
          ten: 'Quảng cáo Facebook',
          cap: 2,
          tien_do: { cap: 2, duyet_khong_sua: 6, chuoi: 3, su_co_14_ngay: 0, ngay_o_cap: 1, du_dieu_kien_len: null, can_chu_cho_phep: false },
        },
      ],
      so_viec_tu_lam_hom_nay: 2,
      so_cho_duyet: 1,
    };
    const html = chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={tq} />));
    expect(html).toContain('Quảng cáo hôm nay');
    expect(html).toContain('120.000đ');
    expect(html).toContain('300.000đ');
    expect(html).toContain('2 việc');
    expect(html).not.toMatch(/(?<!\p{L})(vai|phiếu|Lv|token|API)(?!\p{L})/iu);
    expect(chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={null} />))).toBe('');
  });
});
