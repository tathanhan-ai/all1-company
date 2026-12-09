// typescript ~5.9 / pixel-office/webview-ui/test/portalV2NhanSu.test.tsx / vitest
import type { LuotChay, NgayThongKe, NhanSu } from '@v2/api/phieuApi.js';
import { AgentPage, type AgentPageProps } from '@v2/features/agents/AgentPage.js';
import { AgentsPage } from '@v2/features/agents/AgentsPage.js';
import {
  cauChayNgay,
  linkDoanChat,
  luotChayNoiBat,
  nhanSuHienCo,
  nhanSuTuRoster,
} from '@v2/features/agents/nhanSu.js';
import type { ChatThread } from '@v2/features/chat/chatApi.js';
import { breadcrumbsFor, sectionForView } from '@v2/lib/portalNav.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { RosterRoleItem } from '../src/crm/crmTypes.js';

const NOOP = () => undefined;

function vai(slug: string, o: Partial<RosterRoleItem> = {}): RosterRoleItem {
  return {
    slug,
    display_name: slug,
    tier: 'specialist',
    department_name: 'Khác',
    model: 'sonnet',
    active: true,
    ...o,
  };
}

function luot(o: Partial<LuotChay> = {}): LuotChay {
  return {
    id: 7,
    vai: 'content',
    ten_vai: 'Biên tập',
    ma_phieu: '261209-01',
    ly_do: 'giao_viec',
    nhan_ly_do: 'Được giao việc',
    bat_dau_luc: '2026-12-09T03:00:00',
    ket_thuc_luc: '2026-12-09T03:05:00',
    ket_qua: 'thanh_cong',
    nhan_ket_qua: 'Thành công',
    so_cong_cu: 4,
    tom_tat: 'Viết xong bản nháp bài Tết',
    local_id: null,
    ...o,
  };
}

function nhanSu(o: Partial<NhanSu> = {}): NhanSu {
  return {
    slug: 'content',
    ten: 'Biên tập',
    chuc_danh: 'Biên tập viên',
    phong: 'Nội dung',
    la_truong_phong: false,
    bao_cao_cho: 'leader',
    trang_thai: 'ranh',
    nhan_trang_thai: 'Rảnh',
    luot_chay_cuoi: luot(),
    so_phieu_dang_lam: 2,
    so_phieu_cho_cham: 1,
    local_id: null,
    ...o,
  };
}

function thread(slug: string, run: ChatThread['run_status']): ChatThread {
  return {
    thread_key: `agent:${slug}`,
    thread_type: 'agent',
    role_slug: slug,
    task_code: null,
    title: slug,
    active_lane: 'desktop',
    run_status: run,
    unread_count: 0,
    last_message_at: '',
    has_session: true,
  } as ChatThread;
}

function trang(o: Partial<AgentPageProps> = {}): string {
  return renderToStaticMarkup(
    <AgentPage
      slug='content'
      nhanSu={nhanSu()}
      phieuGanDay={[]}
      luotChay={[luot()]}
      ngay={[]}
      dangBan={false}
      thongBao={null}
      onGiaoViec={NOOP}
      onChayNgay={NOOP}
      onTamDung={NOOP}
      onOpenIssue={NOOP}
      {...o}
    />,
  );
}

describe('nhân sự AI', () => {
  it('nhan_su_tu_roster', () => {
    const roster = [
      vai('ceo', { department_name: 'Ban Điều Hành' }),
      vai('content', { department_name: 'Nội dung' }),
      vai('seo', { department_name: 'SEO' }),
      vai('leader', { department_name: 'Nội dung', is_department_head: true }),
      vai('cu', { active: false }),
    ];
    const ds = nhanSuTuRoster(roster, { 'agent:content': thread('content', 'running') });
    expect(ds.map((n) => n.slug)).toEqual(['ceo', 'leader', 'content', 'seo']);
    expect(ds.map((n) => n.bao_cao_cho)).toEqual([null, 'ceo', 'leader', 'ceo']);
    expect(ds.find((n) => n.slug === 'content')?.trang_thai).toBe('dang_chay');
    expect(ds.find((n) => n.slug === 'seo')?.trang_thai).toBe('ranh');
    const tuMayChu = [nhanSu({ slug: 'x' })];
    expect(nhanSuHienCo({ trang: 'co', data: tuMayChu }, roster, {})).toBe(tuMayChu);
    expect(nhanSuHienCo({ trang: 'chua_co' }, roster, {}).length).toBe(4);
    expect(nhanSuHienCo(null, roster, {}).length).toBe(4);
  });

  it('link_va_luot_noi_bat', () => {
    expect(linkDoanChat('local_abc')).toBe('claude://claude.ai/epitaxy/local_abc');
    expect(linkDoanChat(null)).toBeNull();
    const cu = luot({ id: 1, ket_qua: 'dang_chay', bat_dau_luc: '2026-12-01T00:00:00' });
    const moi = luot({ id: 2, bat_dau_luc: '2026-12-09T00:00:00' });
    expect(luotChayNoiBat([moi, cu])?.id).toBe(1);
    expect(luotChayNoiBat([cu, moi].map((l) => ({ ...l, ket_qua: 'thanh_cong' as const })))?.id).toBe(2);
    expect(luotChayNoiBat([])).toBeNull();
  });

  it('cau_chay_ngay', () => {
    expect(cauChayNgay(200, { da_gui: true }, 'Biên tập')).toBe('Đã gọi Biên tập chạy ngay.');
    expect(cauChayNgay(200, { da_gui: false, ly_do_khong_gui: 'Chưa mở Claude Desktop.' }, 'A')).toBe(
      'Chưa mở Claude Desktop.',
    );
    expect(cauChayNgay(200, { da_gui: false }, 'A')).toBe('Chưa gọi được.');
    expect(cauChayNgay(409, {}, 'A')).toBe('Nhân sự đang tạm dừng: bỏ tạm dừng trước.');
    expect(cauChayNgay(404, {}, 'A')).toBe('Máy chủ chưa có nút Chạy ngay (cần bản cập nhật).');
    expect(cauChayNgay(500, {}, 'A')).toBe('Chưa gọi được.');
  });

  it('trang_nhan_su_tong_quan', () => {
    const html = trang({
      nhanSu: nhanSu({ luot_chay_cuoi: luot({ ket_qua: 'loi', nhan_ket_qua: 'Lỗi', local_id: 'local_abc' }) }),
      luotChay: [luot({ ket_qua: 'loi', nhan_ket_qua: 'Lỗi', local_id: 'local_abc' })],
    });
    expect(html).toContain('agent-luot-chay-cuoi');
    expect(html).toContain('Lỗi');
    expect(html).toContain('href="claude://claude.ai/epitaxy/local_abc"');
    expect(html).toContain('agent-giao-viec');
    expect(html).toContain('agent-chay-ngay');
    expect(html).toContain('agent-tam-dung');
    expect(html).toContain('Giao việc');
    expect(html).toContain('Chạy ngay');
    expect(html).toContain('Tạm dừng');
  });

  it('trang_nhan_su_tam_dung', () => {
    const html = trang({ nhanSu: nhanSu({ trang_thai: 'tam_dung', nhan_trang_thai: 'Đang tạm dừng' }) });
    expect(html).toContain('agent-tam-dung-nhan');
    expect(html).toContain('Đang tạm dừng');
    expect(html).toContain('Bỏ tạm dừng');
  });

  it('trang_nhan_su_luot_chay', () => {
    const html = trang({
      theMacDinh: 'luot_chay',
      luotChay: [luot(), luot({ id: 8, ket_qua: 'khong_co_viec', nhan_ket_qua: 'Không có việc' })],
    });
    expect(html).toContain('agent-run-7');
    expect(html).toContain('Không có việc');
  });

  it('trang_nhan_su_khi_chua_co_api', () => {
    const ngay: NgayThongKe[] = [{ ngay: '2026-12-09', theo_trang_thai: {}, theo_uu_tien: {} }];
    const html = trang({ nhanSu: nhanSu({ luot_chay_cuoi: null }), luotChay: null, ngay });
    expect(html.match(/Chưa có lượt chạy nào\./g)?.length).toBeGreaterThanOrEqual(2);
    expect(html).toContain('agent-giao-viec');
  });

  it('thong_bao_va_dang_ban', () => {
    const html = trang({ dangBan: true, thongBao: 'Đã gọi Biên tập chạy ngay.' });
    expect(html).toContain('agent-thong-bao');
    expect(html).toContain('Đã gọi Biên tập chạy ngay.');
    expect(html).toMatch(/data-testid="agent-chay-ngay"[^>]*disabled/);
  });

  it('danh_sach_nhan_su', () => {
    const html = renderToStaticMarkup(
      <AgentsPage
        nhanSu={[
          nhanSu({ slug: 'ceo', ten: 'CEO', bao_cao_cho: null }),
          nhanSu({ trang_thai: 'dang_chay', nhan_trang_thai: 'Đang chạy' }),
        ]}
        onOpenAgent={NOOP}
        onNewIssue={NOOP}
      />,
    );
    expect(html).toContain('agents-row-ceo');
    expect(html).toContain('agents-row-content');
    expect(html).toContain('Đang chạy');
    expect(html).toContain('2 đang làm · 1 chờ chấm');
  });

  it('dieu_huong_nhan_su', () => {
    const c = breadcrumbsFor(
      { kind: 'agent', roleSlug: 'content' },
      { taskTitle: () => undefined, roleName: () => 'Biên tập' },
    );
    expect(c.map((x) => x.label)).toEqual(['Nhân sự AI', 'Biên tập']);
    const dau = c[0].view;
    expect(dau && dau.kind === 'page' && dau.page).toBe('agents');
    expect(sectionForView({ kind: 'page', page: 'agents' })).toBe('departments');
  });
});
