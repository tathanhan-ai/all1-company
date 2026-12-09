// typescript ~5.9 / pixel-office/webview-ui/test/portalV2QuangCaoTrangChu.test.tsx / vitest
// Final review 2 (M3): huy hiệu "Tuần này" chỉ đếm bài; thẻ "Quảng cáo hôm nay" hiện thẳng các thẻ chờ duyệt.
import type { ChoDuyet } from '@v2/features/chu/chuApi.js';
import { TheQuangCaoHomNay, TheQuangCaoHomNayTuDong } from '@v2/features/chu/KhoiQuangCao.js';
import { type QcDeNghi, type QcTongQuan, soHuyHieuTuanNay } from '@v2/features/chu/quangCaoLogic.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const DE_NGHI: QcDeNghi[] = [
  { ma: 'QC-1', ma_bam: 'bam-1', cau: 'Đổi ngân sách ngày của "Nhóm 1": 300.000đ → 360.000đ', het_han: null },
];

const TONG_QUAN: QcTongQuan = {
  ngay: '2026-12-09',
  tien_te: [{ tien_te: 'VND', chi_hom_nay: 120000, chi_hom_nay_viet: '120.000đ', tran: 300000, tran_viet: '300.000đ' }],
  nhan_su: [],
  so_viec_tu_lam_hom_nay: 0,
  so_cho_duyet: 1,
};

// Hook hỏi định kỳ trả dữ liệu ngay (máy chủ giả), chọn theo hàm hỏi mà khối truyền vào.
vi.mock('@v2/features/chu/useMotChoDuyet.js', async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  useHoiDinhKyCoTai: (hoi: { name: string }) => ({
    duLieu: hoi.name === 'fetchQcChoDuyet' ? { de_nghi: DE_NGHI } : hoi.name === 'fetchQcTongQuan' ? TONG_QUAN : null,
    taiLai: async () => {},
  }),
}));

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

describe('Trang chính của chủ: quảng cáo (M3)', () => {
  it('huy hiệu "Tuần này" chỉ đếm bài, không cộng đề nghị quảng cáo', () => {
    const cd: ChoDuyet = { bai: 2, quang_cao: 3, de_xuat: 1, cau_hoi: 1, tam_dung: false, ly_do_tam_dung: '' };
    expect(soHuyHieuTuanNay(cd)).toBe(2);
    expect(soHuyHieuTuanNay({ ...cd, bai: 0 })).toBe(0);
    expect(soHuyHieuTuanNay(null)).toBe(0);
  });

  it('thẻ "Quảng cáo hôm nay" hiện khối thẻ chờ duyệt được truyền vào', () => {
    const html = chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={TONG_QUAN} theChoDuyet={<b>KHOI-THE-CHO</b>} />));
    expect(html).toContain('Quảng cáo hôm nay');
    expect(html).toContain('KHOI-THE-CHO');
  });

  it('thẻ có trạng thái trên trang chính có nút Duyệt ngay trong thẻ (duyệt được trên điện thoại)', () => {
    const html = chu(renderToStaticMarkup(<TheQuangCaoHomNayTuDong />));
    expect(html).toContain('Quảng cáo hôm nay');
    expect(html).toContain('300.000đ → 360.000đ');
    for (const nut of ['Duyệt', 'Bỏ', 'Sửa số']) expect(html).toContain(nut);
    expect(html).not.toMatch(/(?<!\p{L})(vai|phiếu|Lv|token|API)(?!\p{L})/iu);
  });
});
