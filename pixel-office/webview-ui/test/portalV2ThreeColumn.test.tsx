import fs from 'node:fs';
import path from 'node:path';

import { PortalSidebar, type PortalSidebarProps } from '@v2/components/layout/PortalSidebar.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import type { ChatThread } from '@v2/features/chat/chatApi.js';
import {
  breadcrumbsFor,
  readThemePref,
  resolveInitialSection,
  sectionForView,
  useDarkFor,
  viewFromSection,
} from '@v2/lib/portalNav.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { vi } from 'vitest';
import { describe, expect, it } from 'vitest';

import type { CrmSectionId } from '../src/crm/crmTypes.js';
import type { OfficeTaskItem, RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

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
    expect(resolveInitialSection('', 375)).toBe('chu');
    expect(resolveInitialSection('', 1023)).toBe('chu');
    expect(resolveInitialSection('', 1440)).toBe('overview');
    expect(resolveInitialSection('?ui=v1', 375)).toBe('overview');
  });

  it('reads theme preference', () => {
    expect(readThemePref(store({}))).toEqual({ theme: 'dark', chosen: false });
    expect(readThemePref(store({ vn_v2_theme: 'light' }))).toEqual({ theme: 'dark', chosen: false });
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
    projects: [
      { task_code: 'P-1', title: 'Dự án một', status: 'in_progress', ticket_type: 'phong' },
    ] as unknown as OfficeTaskItem[],
    onboarding: [
      { step_number: 1, title: 'a', owner_role: 'x', status: 'done' },
      { step_number: 2, title: 'b', owner_role: 'x', status: 'pending' },
    ],
    chatThreads: { 'agent:seo': thread('seo', 'running', 3) },
    onAddAgent: vi.fn(),
    onAddProject: vi.fn(),
    badges: { inboxCount: 4, openTasksCount: 7 },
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
      'sidebar-search-btn',
      'sidebar-new-issue',
      'sidebar-nav-inbox',
      'sidebar-group-work',
      'sidebar-nav-routines',
      '24/7',
      'sidebar-group-projects',
      'sidebar-project-onboarding',
      'sidebar-project-P-1',
      'sidebar-group-agents',
      'sidebar-agent-seo',
      'sidebar-nav-org',
      'sidebar-nav-costs',
      'sidebar-nav-settings',
    ]) {
      expect(html).toContain(id);
    }
    expect(html).toContain('1/10');
    const order = ['Giao việc mới', 'CÔNG VIỆC', 'DỰ ÁN', 'NHÂN SỰ AI', 'CÔNG TY'].map((t) =>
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

  it('keeps 2D/3D switches in the footer', () => {
    const html = renderSidebar();
    expect(html).toContain('sidebar-pip-btn');
    expect(html).toContain('PiP 2D/3D');
    expect(html).toContain('sidebar-spatial-btn');
    expect(html).toContain('Văn phòng 2D / 3D');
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
