// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TuanNayQuanTri.test.tsx / vitest
// Máy tính: "Mở Tuần này" mở trang Tuần này trong khung quản trị (còn thanh bên), không nhảy sang trang chủ shop một cột.
import { TuanNayAdminPage } from '@v2/features/chu/TuanNayAdminPage.js';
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

  it('dựng khung trang có tiêu đề Tuần này', () => {
    const ctx = {
      workspaces: [{ slug: 'all1', display_name: 'All1' }],
      activeCompanySlug: 'all1',
      onRefresh: async () => {},
    } as unknown as PortalV2Context;
    const html = renderToStaticMarkup(<TuanNayAdminPage ctx={ctx} />);
    expect(html).toContain('data-testid="trang-tuan-nay-quan-tri"');
    expect(html).toContain('Tuần này');
    expect(html).toContain('Đồng ý');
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
