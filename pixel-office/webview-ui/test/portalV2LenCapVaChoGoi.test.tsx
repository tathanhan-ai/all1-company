// typescript ~5.9 / pixel-office/webview-ui/test/portalV2LenCapVaChoGoi.test.tsx / vitest
// 12/12/2026: đủ điều kiện lên Lv.4 mà không có chỗ bấm; văn phòng mới chỉ hiện CEO, vai khác hiện khi được gọi việc.
import {
  buildOrgTreeFromRoster,
  nhanSuChoGoi,
  nhanSuDangHien,
} from '@v2/components/org-chart/orgChartLayout.js';
import { teamOpenNotice, type TeamOpenStatus } from '@v2/components/org-chart/sessionTreeApi.js';
import { LenCapBatLen } from '@v2/features/workforce/CuaSoLenCap.js';
import { choLenCap, chuyenLenCap, khoaLenCap, moCuaSoLenCap } from '@v2/features/workforce/lenCap.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { RosterRoleItem, TrustRosterItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const vai = (slug: string, cap: number, toi: number | null, du: boolean, kyNang: string[] = []) =>
  ({
    agent_slug: slug,
    display_name: slug,
    trust_level: cap,
    ky_nang_vung: kyNang,
    len_cap: { cap, toi, du_dieu_kien: du, chu_duyet: cap >= 3, dieu_kien: '', nhan: '' },
  }) as unknown as TrustRosterItem;
const chu = (html: string) => html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');

describe('cho nhân sự lên cấp', () => {
  const ds = [
    vai('san-xuat', 3, 4, true, ['dung-video-flow']),
    vai('leader', 3, 4, true),
    vai('content', 3, 4, false),
    vai('sale-cskh', 2, 3, true),
    vai('media', 5, null, false),
  ];

  it('chỉ người đủ điều kiện và cần chủ cho phép; nhường cửa sổ khác; "Để sau" thì thôi tới cấp kế', () => {
    const cho = choLenCap(ds);
    expect(cho.map((t) => t.agent_slug)).toEqual(['san-xuat', 'leader']);
    expect(moCuaSoLenCap(false, new Set(), cho)).toBe(true);
    expect(moCuaSoLenCap(true, new Set(), cho)).toBe(false);
    const deSau = new Set(cho.map(khoaLenCap));
    expect(moCuaSoLenCap(false, deSau, cho)).toBe(false);
    expect(moCuaSoLenCap(false, deSau, [vai('leader', 4, 5, true)])).toBe(true);
    expect(moCuaSoLenCap(false, new Set(), [])).toBe(false);
  });

  it('cửa sổ nói rõ áp cho kỹ năng nào và việc gì vẫn luôn hỏi', () => {
    const html = chu(
      renderToStaticMarkup(<LenCapBatLen ds={choLenCap(ds)} onXong={vi.fn()} onDeSau={vi.fn()} />),
    );
    for (const t of ['2 nhân sự', 'Lv.3 → Lv.4', '1 trong 5', 'Đăng bài, chi tiền', 'Cho lên Lv.4', 'Để sau', 'Chưa kỹ năng nào đủ']) {
      expect(html).toContain(t);
    }
  });

  it('máy chủ trả ok:false thì hiện lý do, không im lặng', async () => {
    const goi: unknown[] = [];
    const tra = (status: number, body: object) =>
      (async (_u: string, init?: RequestInit) => {
        goi.push(JSON.parse(String(init?.body)));
        return new Response(JSON.stringify(body), { status });
      }) as unknown as typeof fetch;
    expect(await chuyenLenCap('leader', 4, tra(200, { ok: true }))).toBe('');
    expect(goi[0]).toEqual({ agent_slug: 'leader', target_level: 4 });
    expect(await chuyenLenCap('leader', 4, tra(200, { ok: false, error: 'Chưa đủ: 9/10' }))).toContain('9/10');
    expect(await chuyenLenCap('leader', 4, tra(500, {}))).toContain('bấm lại');
  });
});

describe('văn phòng mới chỉ hiện CEO', () => {
  const r = (slug: string, active: boolean, da_goi?: boolean) =>
    ({ slug, display_name: slug, tier: 'core', department_name: slug === 'ceo' ? 'Ban Điều Hành' : 'Chiến lược & Nội dung', model: 'opus', active, da_goi }) as RosterRoleItem;

  it('vai bật mà chưa được gọi thì ẩn; máy chủ cũ không gửi da_goi thì hiện như trước', () => {
    const ds = [r('ceo', true, true), r('leader', true, false), r('content', true), r('tech', false, false)];
    expect(nhanSuDangHien(ds).map((x) => x.slug)).toEqual(['ceo', 'content']);
    expect(nhanSuChoGoi(ds).map((x) => x.slug)).toEqual(['leader']);
    const cay = buildOrgTreeFromRoster([ds[0], ds[1]], [], []);
    expect(cay).toHaveLength(1);
    expect(cay[0].reports).toHaveLength(0);
  });

  it('dải nhắc mở đội kể cả thành viên và số nhân sự mở sẵn để chờ', () => {
    const st = {
      doi_da_duyet: true, phong: [], con_thieu: ['Phòng Nội dung'], thanh_vien_thieu: ['Content'],
      cho_goi_thieu: ['Web', 'Tech'], cho_mo_doi: true, nut: 'Mở đội ngay', ceo_local_id: '', ceo_link: '',
    } as TeamOpenStatus;
    const b = teamOpenNotice(st)?.body ?? '';
    expect(b).toContain('Phòng Nội dung, Content');
    expect(b).toContain('2 nhân sự chờ gọi');
    expect(teamOpenNotice({ ...st, thanh_vien_thieu: undefined, cho_goi_thieu: undefined })?.body).toContain('cả đội');
  });
});
