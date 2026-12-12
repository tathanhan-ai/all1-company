import { MobileBottomNav } from '@v2/components/layout/MobileBottomNav.js';
import { PortalSidebar, type PortalSidebarProps } from '@v2/components/layout/PortalSidebar.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import type { NhanSu } from '@v2/api/phieuApi.js';
import type { ChatThread } from '@v2/features/chat/chatApi.js';
import { dangChayVai } from '@v2/features/agents/nhanSu.js';
import { PAGE_TITLES } from '@v2/lib/portalNav.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const role = (slug: string, name: string): RosterRoleItem => ({
  slug,
  display_name: name,
  tier: 'staff',
  department_name: 'Nội dung',
  model: 'sonnet',
  active: true,
});

const nhanSu = (slug: string, trangThai: NhanSu['trang_thai']): NhanSu => ({
  slug,
  ten: slug,
  chuc_danh: 'Chuyên viên',
  phong: 'Nội dung',
  la_truong_phong: false,
  bao_cao_cho: 'ceo',
  trang_thai: trangThai,
  nhan_trang_thai: '',
  luot_chay_cuoi: null,
  so_phieu_dang_lam: 0,
  so_phieu_cho_cham: 0,
  local_id: null,
});

function renderSidebar(over: Partial<PortalSidebarProps> = {}): string {
  const props: PortalSidebarProps = {
    activeView: { kind: 'page', page: 'overview' },
    onNavigate: vi.fn(),
    onNewIssue: vi.fn(),
    onOpenCommand: vi.fn(),
    viewLayout: 'crm',
    onViewLayoutChange: vi.fn(),
    onOpenOnboarding: vi.fn(),
    workspaces: [],
    activeCompanySlug: 'vanphong-ai',
    onSwitchCompany: vi.fn(),
    roster: [role('seo', 'Chuyên viên SEO'), role('noi-dung', 'Biên tập')],
    duAn: [],
    chatThreads: {},
    onAddAgent: vi.fn(),
    onAddProject: vi.fn(),
    nhanSu: [],
    badges: { inboxCount: 0, openTasksCount: 0, dangChay: 0 },
    ...over,
  };
  return renderToStaticMarkup(
    <SidebarProvider>
      <PortalSidebar {...props} />
    </SidebarProvider>,
  );
}

describe('thanh bên kiểu Paperclip', () => {
  it('thu_tu_thanh_ben', () => {
    const html = renderSidebar();
    const ds = ['Giao việc mới', 'Nhắn CEO', 'Đội AI làm việc', 'Tổng quan', 'Hộp thư', 'CÔNG VIỆC', 'Dự án', 'NHÂN SỰ AI', 'CÔNG TY'];
    const vt = ds.map((t) => html.indexOf(t));
    for (const i of vt) expect(i).toBeGreaterThan(-1);
    for (let i = 1; i < vt.length; i++) expect(vt[i], ds[i]).toBeGreaterThan(vt[i - 1]);
    expect(html).toContain('Chi phí');
    expect(html).toContain('Cài đặt');
    expect(html).not.toContain('Chi phí &amp; SePay');
    expect(html).not.toContain('Bộ não &amp; Cài đặt');
    expect(PAGE_TITLES.costs).toBe('Chi phí');
    expect(PAGE_TITLES.settings).toBe('Cài đặt');
  });

  it('nhan_su_chay_va_tam_dung', () => {
    const html = renderSidebar({
      nhanSu: [nhanSu('seo', 'dang_chay'), nhanSu('noi-dung', 'tam_dung')],
      badges: { inboxCount: 0, openTasksCount: 0, dangChay: 2 },
    });
    expect(html).toContain('sidebar-agent-running-seo');
    expect(html).toContain('sidebar-agent-paused-noi-dung');
    expect(html).toContain('Đang tạm dừng');
    expect(html).toMatch(/sidebar-overview-running[^>]*>2</);
    expect(html).toContain('sidebar-nav-agents');
    expect(html).toContain('Tất cả nhân sự');
    expect(html.indexOf('sidebar-nav-agents')).toBeLessThan(html.indexOf('sidebar-agent-seo'));
    expect(renderSidebar()).not.toContain('sidebar-overview-running');
  });

  it('dang_chay_vai', () => {
    const th = { run_status: 'running' } as unknown as ChatThread;
    expect(dangChayVai('seo', [nhanSu('seo', 'dang_chay')])).toBe(true);
    expect(dangChayVai('seo', [nhanSu('seo', 'ranh')])).toBe(false);
    expect(dangChayVai('seo', [nhanSu('seo', 'ranh')], th)).toBe(true);
    expect(dangChayVai('seo', [], th)).toBe(true);
  });

  it('giu_nut_cu', () => {
    const html = renderSidebar();
    expect(html).not.toContain('sidebar-pip-btn');
    expect(html).not.toContain('sidebar-spatial-btn');
    expect(html).toContain('sidebar-nav-ceo-chat');
    // Video đã dựng là một trang riêng trong nhóm Công việc, không còn là thẻ trong Hộp thư (10/12/2026).
    expect(html).toContain('sidebar-nav-videos');
  });
});

describe('thanh dưới điện thoại', () => {
  it('thanh_duoi', () => {
    const html = renderToStaticMarkup(
      <SidebarProvider>
        <MobileBottomNav
          activeView={{ kind: 'page', page: 'org' }}
          activeSection="departments"
          onNavigate={vi.fn()}
          onSelectSection={vi.fn()}
          onNewIssue={vi.fn()}
          badges={{ inboxCount: 3, openTasksCount: 5 }}
        />
      </SidebarProvider>,
    );
    const ids = ['org', 'ceo', 'issues', 'new-issue', 'overview', 'inbox', 'more'];
    const vt = ids.map((i) => html.indexOf(`mobile-nav-${i}"`));
    for (const i of vt) expect(i).toBeGreaterThan(-1);
    expect([...vt].sort((a, b) => a - b)).toEqual(vt);
    expect(html.match(/data-testid="mobile-nav-[a-z-]+"/g)).toHaveLength(7);
    expect(html.match(/min-h-12/g)!.length).toBeGreaterThanOrEqual(7);
    for (const t of ['CEO', 'Tổng quan', 'Phiếu việc', 'Giao việc', 'Đội AI', 'Hộp thư', 'Thêm']) {
      expect(html).toContain(t);
    }
    expect(html).not.toContain('mobile-nav-agents'); // danh sách nhân sự nằm trong "Thêm"
    expect(html).not.toContain('mobile-nav-spatial');
  });
});
