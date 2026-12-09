import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { NhanSu } from '../src/portal-v2/api/phieuApi.js';
import { OrgChartControls } from '../src/portal-v2/components/org-chart/OrgChartControls.js';
import {
  cayTuNhanSu,
  chanClickSauKeo,
  laKeoThat,
  duongNoiSoDo,
  type NutSoDo,
  vuaKhung,
  xepSoDo,
  zoomKep,
} from '../src/portal-v2/features/org/soDoLayout.js';
import { SoDoToChucPage } from '../src/portal-v2/features/org/SoDoToChucPage.js';
import type { PortalV2Context } from '../src/portal-v2/PortalV2App.js';

function ns(slug: string, baoCao: string | null, laTruong = false): NhanSu {
  return {
    slug,
    ten: `Ten ${slug}`,
    chuc_danh: laTruong ? 'Trưởng phòng' : 'Chuyên viên',
    phong: 'p',
    la_truong_phong: laTruong,
    bao_cao_cho: baoCao,
    trang_thai: 'ranh',
    nhan_trang_thai: 'Rảnh',
    luot_chay_cuoi: null,
    so_phieu_dang_lam: 0,
    so_phieu_cho_cham: 0,
    local_id: null,
  };
}

function slugs(n: readonly NutSoDo[]): string[] {
  return n.flatMap((x) => [x.slug, ...slugs(x.con)]);
}

describe('cay_tu_nhan_su', () => {
  it('CEO co 2 con, truong phong co chuyen vien', () => {
    const cay = cayTuNhanSu([
      ns('ceo', null),
      ns('content', 'ceo', true),
      ns('research', 'ceo', true),
      ns('viet-bai', 'content'),
    ]);
    expect(cay).toHaveLength(1);
    expect(cay[0].slug).toBe('ceo');
    expect(cay[0].con.map((c) => c.slug)).toEqual(['content', 'research']);
    expect(cay[0].con[0].con.map((c) => c.slug)).toEqual(['viet-bai']);
    expect(cay[0].ten).toBe('Ten ceo');
    expect(cay[0].chucDanh).toBe('Chuyên viên');
  });

  it('bao_cao_cho tro toi slug khong co thi thanh goc', () => {
    const cay = cayTuNhanSu([ns('ceo', null), ns('mo-coi', 'khong-co')]);
    expect(cay.map((c) => c.slug)).toEqual(['ceo', 'mo-coi']);
  });

  it('vong a->b->a ket thuc, moi slug dung mot lan', () => {
    const cay = cayTuNhanSu([ns('a', 'b'), ns('b', 'a'), ns('ceo', null)]);
    const ds = slugs(cay).sort();
    expect(ds).toEqual(['a', 'b', 'ceo']);
  });
});

describe('xep_so_do_khong_chong', () => {
  it('1 CEO, 3 truong phong, 5 chuyen vien khong giao nhau', () => {
    const cay = cayTuNhanSu([
      ns('ceo', null),
      ns('t1', 'ceo', true),
      ns('t2', 'ceo', true),
      ns('t3', 'ceo', true),
      ns('c1', 't1'),
      ns('c2', 't1'),
      ns('c3', 't2'),
      ns('c4', 't3'),
      ns('c5', 't3'),
    ]);
    const { nut, rong, cao } = xepSoDo(cay);
    expect(nut).toHaveLength(9);
    for (let i = 0; i < nut.length; i++) {
      for (let j = i + 1; j < nut.length; j++) {
        const a = nut[i];
        const b = nut[j];
        const giao =
          a.x < b.x + b.rong && b.x < a.x + a.rong && a.y < b.y + b.cao && b.y < a.y + a.cao;
        expect(giao, `${a.slug} / ${b.slug}`).toBe(false);
      }
      expect(nut[i].x + nut[i].rong).toBeLessThanOrEqual(rong);
      expect(nut[i].y + nut[i].cao).toBeLessThanOrEqual(cao);
    }
    const vt = new Map(nut.map((n) => [n.slug, n]));
    const kiemCon = (n: NutSoDo) => {
      for (const c of n.con) {
        expect(vt.get(c.slug)!.y).toBeGreaterThan(vt.get(n.slug)!.y);
        kiemCon(c);
      }
    };
    cay.forEach(kiemCon);
    const duong = duongNoiSoDo(cay, nut);
    expect(duong).toHaveLength(8);
    expect(duong[0].d.startsWith('M ')).toBe(true);
  });

  it('khong co ai thi sơ đồ rỗng', () => {
    expect(xepSoDo([])).toEqual({ nut: [], rong: 0, cao: 0 });
  });
});

describe('vua_khung', () => {
  it('so do lon thu nho vao khung, can giua', () => {
    const r = vuaKhung({ rong: 2000, cao: 600 }, { rong: 1000, cao: 500 });
    expect(2000 * r.zoom).toBeLessThanOrEqual(920 + 1e-9);
    expect(600 * r.zoom).toBeLessThanOrEqual(420 + 1e-9);
    expect(r.x).toBeCloseTo((1000 - 2000 * r.zoom) / 2);
    expect(r.y).toBeCloseTo((500 - 600 * r.zoom) / 2);
  });
  it('so do nho thi zoom 1', () => {
    expect(vuaKhung({ rong: 200, cao: 100 }, { rong: 1000, cao: 500 }).zoom).toBe(1);
  });
  it('zoomKep', () => {
    expect(zoomKep(5)).toBe(2);
    expect(zoomKep(0)).toBe(0.2);
    expect(zoomKep(1.3)).toBe(1.3);
  });
});

const baseCtx = (extra: Partial<PortalV2Context> = {}): PortalV2Context =>
  ({
    nhanSu: [ns('ceo', null), ns('content', 'ceo', true)],
    fullRoster: [],
    skillsCatalog: [],
    ...extra,
  }) as unknown as PortalV2Context;

describe('so_do_ve', () => {
  it('co the vai, cham trang thai, nut tieng Viet, hai the', () => {
    const html = renderToStaticMarkup(<SoDoToChucPage ctx={baseCtx()} />);
    expect(html).toContain('data-testid="org-card-ceo"');
    expect(html).toContain('data-testid="org-dot-content"');
    expect(html).toContain('aria-label="Thu nhỏ"');
    expect(html).toContain('aria-label="Phóng to"');
    expect(html).toContain('aria-label="Vừa khung"');
    expect(html).toContain('Sơ đồ');
    expect(html).toContain('Luồng giao việc');
    expect(html).not.toContain('Zoom');
    expect(html).not.toContain('Fit');
  });
  it('OrgChartControls rieng', () => {
    const html = renderToStaticMarkup(
      <OrgChartControls onPhongTo={() => {}} onThuNho={() => {}} onVuaKhung={() => {}} />,
    );
    expect(html).toContain('aria-label="Thu nhỏ"');
  });
});

describe('the_mac_dinh_theo_luong', () => {
  it('co dispatchedSlugs thi mo the Luong giao viec', () => {
    const html = renderToStaticMarkup(
      <SoDoToChucPage ctx={baseCtx({ dispatchedSlugs: new Set(['content']) })} />,
    );
    expect(html).toContain('v2-workforce-page');
  });
  it('khong co thi mo so do', () => {
    const html = renderToStaticMarkup(<SoDoToChucPage ctx={baseCtx()} />);
    expect(html).toContain('org-card-ceo');
    expect(html).not.toContain('v2-workforce-page');
  });
  it('dispatchedSlugs rong van la so do', () => {
    const html = renderToStaticMarkup(
      <SoDoToChucPage ctx={baseCtx({ dispatchedSlugs: new Set() })} />,
    );
    expect(html).not.toContain('v2-workforce-page');
  });
  it('them_vai va luong mo Luong giao viec', () => {
    for (const the of ['them_vai', 'luong'] as const) {
      const html = renderToStaticMarkup(<SoDoToChucPage ctx={baseCtx()} theMacDinh={the} />);
      expect(html).toContain('v2-workforce-page');
    }
  });
  it('so_do ep mo so do du co dispatchedSlugs', () => {
    const html = renderToStaticMarkup(
      <SoDoToChucPage ctx={baseCtx({ dispatchedSlugs: new Set(['x']) })} theMacDinh="so_do" />,
    );
    expect(html).toContain('org-card-ceo');
  });
});

describe('keo_khong_mo_the', () => {
  it('chan click chi khi vua keo that', () => {
    expect(chanClickSauKeo(true)).toBe(true);
    expect(chanClickSauKeo(false)).toBe(false);
    expect(laKeoThat(1, 1, 4)).toBe(false);
    expect(laKeoThat(3, 4, 4)).toBe(true);
  });
});
