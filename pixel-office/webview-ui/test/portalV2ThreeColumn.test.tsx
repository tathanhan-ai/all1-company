import fs from 'node:fs';
import path from 'node:path';

import { BreadcrumbBar, type BreadcrumbBarProps } from '@v2/components/layout/BreadcrumbBar.js';
import { PortalSidebar, type PortalSidebarProps } from '@v2/components/layout/PortalSidebar.js';
import { PropertiesPanel } from '@v2/components/layout/PropertiesPanel.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import { ActivityPage } from '@v2/features/activity/ActivityPage.js';
import type { ChatThread } from '@v2/features/chat/chatApi.js';
import { GoalsPage } from '@v2/features/goals/GoalsPage.js';
import { inboxCountOf,InboxPage } from '@v2/features/inbox/InboxPage.js';
import { ProjectView } from '@v2/features/projects/ProjectView.js';
import { RoutinesPage, trangThaiTaiLich } from '@v2/features/routines/RoutinesPage.js';
import { SkillsPage } from '@v2/features/skills/SkillsPage.js';
import {
  breadcrumbsFor,
  readThemePref,
  resolveInitialSection,
  sectionForView,
  useDarkFor,
  viewFromSection,
} from '@v2/lib/portalNav.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { PortalV2App } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { vi } from 'vitest';
import { describe, expect, it } from 'vitest';

import type { CrmSectionId } from '../src/crm/crmTypes.js';
import type { RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const store = (o: Record<string, string>) => ({ getItem: (k: string) => o[k] ?? null });

describe('portalNav', () => {
  it('maps every legacy CrmSectionId to a view and back', () => {
    const all: CrmSectionId[] = [
      'overview',
      'departments',
      'tasks',
      'approvals',
      'reports',
      'knowledge_sales',
    ];
    for (const s of all) expect(sectionForView(viewFromSection(s))).toBe(s);
  });

  it('routes new views to the closest legacy section', () => {
    expect(sectionForView({ kind: 'issue', taskCode: 'T-01' })).toBe('tasks');
    expect(sectionForView({ kind: 'agent', roleSlug: 'a' })).toBe('departments');
    expect(sectionForView({ kind: 'page', page: 'routines' })).toBe('tasks');
    expect(sectionForView({ kind: 'page', page: 'activity' })).toBe('overview');
    expect(sectionForView({ kind: 'page', page: 'skills' })).toBe('departments');
  });

  it('builds breadcrumbs', () => {
    const lookup = {
      taskTitle: (c: string) => (c === 'T-01' ? 'Viết bài' : undefined),
      roleName: () => undefined,
    };
    const crumbs = breadcrumbsFor({ kind: 'issue', taskCode: 'T-01' }, lookup);
    expect(crumbs.map((c) => c.label)).toEqual(['Phiếu việc', '[T-01] Viết bài']);
    const first = crumbs[0].view;
    expect(first && first.kind === 'page' && first.page).toBe('issues');
    expect(breadcrumbsFor({ kind: 'issue', taskCode: 'T-02' }, lookup)[1].label).toBe('[T-02]');
  });

  it('chooses the initial section', () => {
    expect(resolveInitialSection('?the=tuan-nay', 1440)).toBe('chu');
    expect(resolveInitialSection('?the=ket-qua', 1920)).toBe('chu');
    expect(resolveInitialSection('?the=nhan-ai&token=x', 1440)).toBe('chu');
    expect(resolveInitialSection('', 375)).toBe('overview');
    expect(resolveInitialSection('', 1023)).toBe('overview');
    expect(resolveInitialSection('', 1440)).toBe('overview');
    expect(resolveInitialSection('?ui=v1', 375)).toBe('overview');
  });

  it('reads theme preference', () => {
    expect(readThemePref(store({}))).toEqual({ theme: 'dark', chosen: false });
    expect(readThemePref(store({ vn_v2_theme: 'light' }))).toEqual({ theme: 'dark', chosen: false });
    // R8: một giá trị 'dark' đã lưu (không có cờ) là lựa chọn thật; 'light' không cờ vẫn bị bỏ qua.
    expect(readThemePref(store({ vn_v2_theme: 'dark' }))).toEqual({ theme: 'dark', chosen: true });
    expect(readThemePref(store({ vn_v2_theme: 'dark', vn_v2_theme_chon: '1' }))).toEqual({
      theme: 'dark',
      chosen: true,
    });
    expect(readThemePref(store({ vn_v2_theme: 'tim' }))).toEqual({ theme: 'dark', chosen: false });
    expect(readThemePref(null)).toEqual({ theme: 'dark', chosen: false });
    expect(readThemePref(store({ vn_v2_theme: 'light', vn_v2_theme_chon: '1' }))).toEqual({
      theme: 'light',
      chosen: true,
    });
    expect(useDarkFor('chu', { theme: 'dark', chosen: false })).toBe(false);
    expect(useDarkFor('overview', { theme: 'dark', chosen: false })).toBe(true);
    expect(useDarkFor('chu', { theme: 'dark', chosen: true })).toBe(true);
  });
});

const role = (slug: string, name: string, active = true): RosterRoleItem => ({
  slug,
  display_name: name,
  tier: 'staff',
  department_name: 'Nội dung',
  model: 'sonnet',
  active,
});

const thread = (slug: string, run: 'running' | 'idle', unread: number): ChatThread =>
  ({
    thread_key: `agent:${slug}`,
    thread_type: 'agent',
    role_slug: slug,
    task_code: null,
    title: slug,
    active_lane: 'lam_viec',
    run_status: run,
    unread_count: unread,
    last_message_at: '',
    has_session: true,
  }) as unknown as ChatThread;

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
    roster: [role('seo', 'Chuyên viên SEO'), role('noi-dung', 'Biên tập'), role('cu', 'Vai cũ', false)],
    duAn: [
      { id: 7, ten: 'Dự án một', mau: '#3b82f6', mo_ta: '', trang_thai: 'in_progress', thu_muc: '', dac_biet: '', tao_luc: '' },
    ],
    onboarding: [
      { step_number: 1, title: 'a', owner_role: 'x', status: 'done' },
      { step_number: 2, title: 'b', owner_role: 'x', status: 'pending' },
    ],
    chatThreads: { 'agent:seo': thread('seo', 'running', 3) },
    onAddAgent: vi.fn(),
    onAddProject: vi.fn(),
    nhanSu: [],
    badges: { inboxCount: 4, openTasksCount: 7, dangChay: 0 },
    ...over,
  };
  return renderToStaticMarkup(
    <SidebarProvider>
      <PortalSidebar {...props} />
    </SidebarProvider>,
  );
}

describe('PortalSidebar (Paperclip 5 blocks)', () => {
  it('renders the five Paperclip sidebar blocks', () => {
    const html = renderSidebar();
    for (const id of [
      'v2-portal-sidebar',
      'mobile-sidebar-close-btn',
      'sidebar-nav-ceo-chat',
      'sidebar-new-issue',
      'sidebar-nav-inbox',
      'sidebar-group-work',
      'sidebar-nav-routines',
      '24/7',
      'sidebar-group-projects',
      'sidebar-project-onboarding',
      'sidebar-project-7',
      'sidebar-group-agents',
      'sidebar-agent-seo',
      'sidebar-nav-org',
      'sidebar-nav-costs',
      'sidebar-nav-settings',
    ]) {
      expect(html).toContain(id);
    }
    expect(html).toContain('1/10');
    const order = ['Giao việc mới', 'DỰ ÁN', 'CÔNG VIỆC', 'NHÂN SỰ AI', 'CÔNG TY'].map((t) =>
      html.indexOf(t),
    );
    for (const i of order) expect(i).toBeGreaterThan(-1);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
  });

  it('marks running agents and unread counts', () => {
    const html = renderSidebar();
    expect(html).toContain('sidebar-agent-running-seo');
    expect(html).toMatch(/sidebar-agent-unread-seo[^>]*>3</);
    expect(html).not.toContain('sidebar-agent-running-noi-dung');
    expect(html).toContain('sidebar-agent-noi-dung');
    expect(html).not.toContain('sidebar-agent-cu');
  });

  it('hides the unread badge of the agent whose chat is open', () => {
    const html = renderSidebar({
      activeView: { kind: 'agent', roleSlug: 'seo' },
      chatThreads: {
        'agent:seo': thread('seo', 'running', 3),
        'agent:noi-dung': thread('noi-dung', 'idle', 2),
      },
    });
    expect(html).not.toContain('sidebar-agent-unread-seo');
    expect(html).toContain('sidebar-agent-running-seo');
    expect(html).toMatch(/sidebar-agent-unread-noi-dung[^>]*>2</);
  });

  it('2D/3D switches live only in the header, not the sidebar footer (10/12/2026)', () => {
    const html = renderSidebar();
    expect(html).not.toContain('sidebar-pip-btn');
    expect(html).not.toContain('sidebar-spatial-btn');
    expect(html).not.toContain('Văn phòng 2D / 3D');
  });

  it('dark tokens follow Paperclip', () => {
    const css = fs.readFileSync(
      path.resolve(import.meta.dirname, '../src/portal-v2/styles/portal-v2.css'),
      'utf8',
    );
    const start = css.indexOf('.vn-v2-portal.dark,');
    const block = css.slice(start, css.indexOf('}', start));
    /* eslint-disable pixel-agents/no-inline-colors -- kiểm token CSS, không phải màu giao diện */
    expect(block).toContain('--background: #0b0b0d');
    expect(block).toContain('--sidebar: #111114');
    /* eslint-enable pixel-agents/no-inline-colors */
  });
});

function shellClasses(html: string): string[] {
  const m = /<div class="([^"]*)" data-testid="crm-app-shell"/.exec(html);
  return m ? m[1].split(/\s+/) : [];
}

describe('3-column shell', () => {
  it('renders the 3-column desktop shell for admin sections', () => {
    const html = renderToStaticMarkup(
      <PortalV2App
        activeSection="tasks"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    for (const s of [
      'v2-portal-sidebar',
      'breadcrumb-bar',
      'Phiếu việc',
      'v2-mobile-bottom-nav',
      'crm-layout-pip-btn',
      'Cửa sổ nhỏ 2D/3D',
      'Văn phòng 2D / 3D',
    ]) {
      expect(html).toContain(s);
    }
    expect(html).toMatch(/data-testid="breadcrumb-crumb-0"[^>]*>Phiếu việc</);
  });

  it('keeps the owner home page standalone', () => {
    const html = renderToStaticMarkup(
      <PortalV2App
        activeSection="chu"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    expect(html).toContain('chu-home');
    expect(html).not.toContain('breadcrumb-bar');
    expect(html).not.toContain('v2-portal-sidebar');
  });

  it('admin shell is dark by default, owner page is not', () => {
    const admin = renderToStaticMarkup(
      <PortalV2App
        activeSection="overview"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    expect(shellClasses(admin)).toContain('vn-v2-portal');
    expect(shellClasses(admin)).toContain('dark');
    const owner = renderToStaticMarkup(
      <PortalV2App
        activeSection="chu"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    expect(shellClasses(owner)).toContain('vn-v2-portal');
    expect(shellClasses(owner)).not.toContain('dark');
    // App.tsx truyền theme="dark" mặc định: trang chủ vẫn sáng khi chưa ai tự chọn.
    const ownerControlled = renderToStaticMarkup(
      <PortalV2App
        activeSection="chu"
        theme="dark"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    expect(shellClasses(ownerControlled)).not.toContain('dark');
  });

  it('PropertiesPanel docks at 320px with a close button', () => {
    const open = renderToStaticMarkup(
      <PropertiesPanel open docked title="Thuộc tính" onOpenChange={vi.fn()}>
        x
      </PropertiesPanel>,
    );
    expect(open).toContain('properties-panel');
    expect(open).toContain('width:320px');
    expect(open).toContain('properties-close-btn');
    expect(open).toContain('Thuộc tính');
    expect(open).toMatch(/<aside[^>]*style="width:320px"/);
    const closed = renderToStaticMarkup(
      <PropertiesPanel open={false} docked title="Thuộc tính" onOpenChange={vi.fn()}>
        x
      </PropertiesPanel>,
    );
    expect(closed).toContain('properties-panel');
    expect(closed).toContain('width:0px');
    expect(closed).toMatch(/<aside[^>]*style="width:0px"/);
    expect(closed).toContain('aria-hidden="true"');
  });

  it('BreadcrumbBar links parent crumbs and shows the properties toggle only when available', () => {
    const base: BreadcrumbBarProps = {
      crumbs: [
        { label: 'Phiếu việc', view: { kind: 'page', page: 'issues' } },
        { label: '[T-01] Viết bài' },
      ],
      onNavigate: vi.fn(),
      propertiesAvailable: true,
      propertiesOpen: true,
      onToggleProperties: vi.fn(),
      viewLayout: 'crm',
      onViewLayoutChange: vi.fn(),
      theme: 'dark',
      onToggleTheme: vi.fn(),
      loading: false,
      onRefresh: vi.fn(),
      pendingQuestionsCount: 2,
      onOpenQuestionModal: vi.fn(),
      pendingDecisionsCount: 0,
      onOpenApprovals: vi.fn(),
      commandOpen: false,
      onCommandOpenChange: vi.fn(),
      roster: [],
      tasks: [],
      wikiPages: [],
      onNavigateSection: vi.fn(),
      onJumpToAgentDesk: vi.fn(),
    };
    const html = renderToStaticMarkup(
      <SidebarProvider>
        <BreadcrumbBar {...base} />
      </SidebarProvider>,
    );
    expect(html).toContain('breadcrumb-bar');
    expect(html).toMatch(/<button[^>]*data-testid="breadcrumb-crumb-0"/);
    expect(html).toMatch(/data-testid="breadcrumb-crumb-1"[^>]*>\[T-01\] Viết bài</);
    expect(html).toContain('breadcrumb-properties-toggle');
    expect(html).toContain('crm-pending-questions-btn');
    expect(html).toContain('crm-layout-pure-btn');
    expect(html).toContain('crm-layout-spatial-btn');
    expect(html).toContain('crm-mobile-pip-toggle');
    const without = renderToStaticMarkup(
      <SidebarProvider>
        <BreadcrumbBar {...base} propertiesAvailable={false} />
      </SidebarProvider>,
    );
    expect(without).not.toContain('breadcrumb-properties-toggle');
  });
});

const pageCtx = (): PortalV2Context =>
  ({
    v4State: {
      roster: [],
      tasks: [
        { task_code: 'P-1', goal_title: 'Mục tiêu A', title: 'Dự án một', status: 'in_progress', ticket_type: 'phong', requires_ceo_approval: 0 },
        { task_code: 'T-2', goal_title: 'Mục tiêu A', title: 'Việc con', status: 'done', parent_task_code: 'P-1', requires_ceo_approval: 0 },
        { task_code: 'T-9', goal_title: 'Mục tiêu B', title: 'Chờ chủ', status: 'awaiting_ceo', requires_ceo_approval: 1 },
        { task_code: 'T-8', goal_title: 'Mục tiêu B', title: 'Chờ chủ có quyết định', status: 'awaiting_ceo', decision_id: ' d-1 ', requires_ceo_approval: 1 },
      ],
      decisions: [
        { id: 'D-1', department: 'X', proposal: 'a', state: 'pending' },
        { id: 'D-2', department: 'X', proposal: 'b', state: 'pending' },
        { id: 'D-3', department: 'X', proposal: 'c', state: 'approved' },
      ],
      wiki_status: [{ page_name: 'w.md', owner_role: 'seo', exists: true, approval_status: 'CHỜ DUYỆT', content_state: 'pending_review', missing_data_count: 0 }],
      pending_decisions_count: 2,
    },
    fullRoster: [{ slug: 'seo', display_name: 'SEO', default_skills: ['viet-bai'] }],
    skillsCatalog: [{ slug: 'viet-bai', name: 'Viết bài', description: 'Viết bài chuẩn', customized: false, source: 'workspace' }],
    skillProposals: [{ id: 1, proposal_code: 'SP-1', skill_slug: 'viet-bai', summary_title: 'Thêm bước kiểm', status: 'pending' }],
    pendingQuestions: [
      { question_id: 'q1', session_id: 's', role_slug: 'seo', role_title: 'SEO', status: 'pending', questions: [] },
    ],
    onOpenIssue: vi.fn(),
    onNavigateSection: vi.fn(),
    onOpenSkillDoc: vi.fn(),
    onRefresh: async () => undefined,
  }) as unknown as PortalV2Context;

describe('remaining sidebar pages', () => {
  it('Inbox gathers awaiting tickets, decisions and questions', () => {
    const ctx = pageCtx();
    const html = renderToStaticMarkup(<InboxPage ctx={ctx} />);
    expect(html).toContain('inbox-page');
    expect(html).toContain('inbox-task-T-9');
    expect(html).toMatch(/data-testid="inbox-total"[^>]*>5</);
    expect(inboxCountOf(ctx)).toBe(5);
  });

  it('Routines shows the failed state when the schedule GET returns nothing', () => {
    expect(trangThaiTaiLich(null)).toEqual({ data: null, failed: true });
    const ok = { ok: true, lich: [], vong_tuan: ['hen-gio'] };
    expect(trangThaiTaiLich(ok)).toEqual({ data: ok, failed: false });
  });

  it('Routines, Goals, Project, Activity and Skills pages render', () => {
    const ctx = pageCtx();
    expect(renderToStaticMarkup(<RoutinesPage ctx={ctx} />)).toContain('routines-page');
    const goals = renderToStaticMarkup(
      <GoalsPage
        mucTieu={[{ id: 3, ten: 'Mục tiêu A', mo_ta: '', trang_thai: 'active', nguon_goal_title: null, tao_luc: '', so_phieu: 2, so_xong: 1 }]}
        onOpenGoal={vi.fn()}
        onTaoMucTieu={vi.fn()}
        onGiaoCeo={vi.fn()}
      />,
    );
    expect(goals).toContain('goals-page');
    expect(goals).toContain('goal-3');
    expect(goals).toContain('1/2');
    const project = renderToStaticMarkup(
      <ProjectView
        duAn={{ id: 7, ten: 'Dự án một', mau: '#3b82f6', mo_ta: '', trang_thai: 'in_progress', thu_muc: '', dac_biet: '', tao_luc: '' }}
        phieu={[{ ma: 'T-2', tieu_de: 'Việc hai', trang_thai: 'todo', uu_tien: 'medium', du_an_id: 7, buoc_con: null, bi_tra_ve: false, dang_chay: false } as never]}
        onOpenIssue={vi.fn()}
        onNewIssue={vi.fn()}
      />,
    );
    expect(project).toContain('project-view');
    expect(project).toContain('T-2');
    expect(renderToStaticMarkup(<ActivityPage ctx={ctx} />)).toContain('activity-page');
    const skills = renderToStaticMarkup(<SkillsPage ctx={ctx} />);
    expect(skills).toContain('skills-page');
    expect(skills).toContain('Viết bài');
    expect(skills).toContain('Xem ở Hộp thư');
  });
});
