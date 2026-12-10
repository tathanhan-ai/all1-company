// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TuanNayQuanTri.test.tsx / vitest
// Máy tính: "Mở Tuần này" mở trang Tuần này trong khung quản trị (còn thanh bên), không nhảy sang trang chủ shop một cột.
import { type LichTuanCtx, TuanNayAdminPage } from '@v2/features/chu/TuanNayAdminPage.js';
import { moTuanNayTheoManHinh } from '@v2/features/chu/useMotChoDuyet.js';
import { xoaTheTrenDiaChi } from '@v2/features/chu/useTheParam.js';
import { PAGE_TITLES, sectionForView } from '@v2/lib/portalNav.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('moTuanNayTheoManHinh', () => {
  it('màn rộng có trang Tuần này trong khung quản trị thì mở trang đó, không sang trang chủ shop', () => {
    const onOpenTuanNay = vi.fn();
    const onNavigateSection = vi.fn();
    moTuanNayTheoManHinh({ onOpenTuanNay, onNavigateSection }, true);
    expect(onOpenTuanNay).toHaveBeenCalledTimes(1);
    expect(onNavigateSection).not.toHaveBeenCalled();
  });

  it('màn hẹp (điện thoại) vẫn sang trang chủ shop, thẻ Tuần này', () => {
    const replaceState = vi.fn();
    vi.stubGlobal('window', {
      location: { pathname: '/', search: '?token=abc', hash: '' },
      history: { state: null, replaceState },
    });
    const onOpenTuanNay = vi.fn();
    const onNavigateSection = vi.fn();
    moTuanNayTheoManHinh({ onOpenTuanNay, onNavigateSection }, false);
    expect(onOpenTuanNay).not.toHaveBeenCalled();
    expect(onNavigateSection).toHaveBeenCalledWith('chu');
    expect(replaceState).toHaveBeenCalledWith(null, '', '/?token=abc&the=tuan-nay');
  });

  it('màn rộng nhưng vỏ không có trang Tuần này thì vẫn sang trang chủ shop', () => {
    vi.stubGlobal('window', {
      location: { pathname: '/', search: '', hash: '' },
      history: { state: null, replaceState: vi.fn() },
    });
    const onNavigateSection = vi.fn();
    moTuanNayTheoManHinh({ onNavigateSection }, true);
    expect(onNavigateSection).toHaveBeenCalledWith('chu');
  });
});

describe('trang Tuần này trong khung quản trị', () => {
  it('có tên trang và thuộc mục Hộp thư', () => {
    expect(PAGE_TITLES['tuan-nay']).toBe('Tuần này');
    expect(sectionForView({ kind: 'page', page: 'tuan-nay' })).toBe('approvals');
  });

  const lichTuan = (rieng: Partial<LichTuanCtx> = {}): LichTuanCtx => ({
    duLieu: {
      tuan: '2026-12-07',
      tieu_de: 'Tuần 7–13/12 · 1 bài · không có bài nào cần xem kỹ',
      tam_dung: false,
      ly_do_tam_dung: '',
      bai: [
        {
          ma_bai: 'T1207-01',
          gio_dang: '2099-12-12T20:00:00+07:00',
          gio_chu: 'Thứ Bảy, 8 giờ tối',
          loai: 'video-lai',
          mau: 'xanh',
          vi_sao: 'Khách hỏi buổi tối',
          chu_thich: 'Tối em mở tin nhắn',
          tep: ['a.mp4'],
          tep_url: ['/tep/a.mp4'],
          co_ai: false,
          ma_bam: 'bam-1',
          trang_thai: 'cho',
          trang_thai_dang: null,
          tu_rui_ro: [],
          luc_dang: null,
          link_dang: null,
          can_xac_nhan_gia: false,
        },
      ],
    },
    loiTai: false,
    now: Date.parse('2026-12-10T09:00:00+07:00'),
    soCho: 1,
    onXemBai: vi.fn(),
    onDuyetLanLuot: vi.fn(),
    onDaDoiTamDung: async () => {},
    dienSan: '',
    onDongNhanAi: vi.fn(),
    ...rieng,
  });
  const ve = (lich?: LichTuanCtx) =>
    renderToStaticMarkup(
      <TuanNayAdminPage
        ctx={
          {
            workspaces: [{ slug: 'all1', display_name: 'All1' }],
            activeCompanySlug: 'all1',
            onRefresh: async () => {},
            lichTuan: lich,
          } as unknown as PortalV2Context
        }
      />,
    );
  const chu = (html: string) =>
    html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ');

  it('dựng lịch tuần gọn, chỉ xem: tóm tắt, mỗi bài một dòng, nút Xem & duyệt, chỗ tạm dừng; không có nút Đồng ý', () => {
    const html = ve(lichTuan());
    const text = chu(html);
    expect(html).toContain('data-testid="trang-tuan-nay-quan-tri"');
    expect(text).toContain('Tuần 7–13/12 · 1 bài · 1 chờ duyệt');
    expect(html).toContain('data-testid="lich-bai-T1207-01"');
    expect(text).toContain('Xem & duyệt');
    expect(text).not.toContain('Duyệt lần lượt'); // một nút duyệt duy nhất, ở dải báo
    expect(html).toContain('data-testid="tuan-nay-duyet-ngay"');
    expect(html).toContain('data-testid="tuan-nay-tam-dung"');
    expect(text).toContain('Tạm dừng đăng bài');
    expect(text).not.toMatch(/(?<!\p{L})Đồng ý(?!\p{L})/u);
    // Không còn thẻ bài to với video chiếm cả bề ngang.
    expect(html).not.toContain('max-h-[70dvh]');
  });

  it('đang tải, lỗi tải, đang tạm dừng và ô Nhắn AI điền sẵn', () => {
    expect(chu(ve(undefined))).toContain('Em đang tải bài tuần này');
    expect(chu(ve(lichTuan({ duLieu: null, loiTai: true })))).toContain('Em chưa tải được bài');
    const dung = ve(lichTuan({ duLieu: { ...lichTuan().duLieu!, tam_dung: true } }));
    expect(chu(dung)).toContain('Đang tạm dừng đăng bài');
    expect(chu(dung)).toContain('Chạy lại đăng bài');
    expect(dung).not.toContain('border-2 border-red-500');
    const sua = ve(lichTuan({ dienSan: 'Sửa bài Thứ Bảy, 8 giờ tối: ' }));
    expect(sua).toContain('data-testid="tuan-nay-nhan-ai"');
    expect(chu(sua)).toContain('Nhắn AI sửa bài');
  });
});

describe('xoaTheTrenDiaChi', () => {
  it('rời trang chủ shop thì bỏ ?the= nhưng giữ mã đăng nhập', () => {
    const replaceState = vi.fn();
    vi.stubGlobal('window', {
      location: { pathname: '/', search: '?token=abc&the=ket-qua', hash: '' },
      history: { state: null, replaceState },
    });
    xoaTheTrenDiaChi();
    expect(replaceState).toHaveBeenCalledWith(null, '', '/?token=abc');
  });

  it('không có ?the= thì không đụng địa chỉ', () => {
    const replaceState = vi.fn();
    vi.stubGlobal('window', {
      location: { pathname: '/', search: '?token=abc', hash: '' },
      history: { state: null, replaceState },
    });
    xoaTheTrenDiaChi();
    expect(replaceState).not.toHaveBeenCalled();
  });
});
