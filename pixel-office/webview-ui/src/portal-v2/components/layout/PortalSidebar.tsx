// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/Sidebar.production.tsx@e77fbbee
// typescript ~5.9 / src/portal-v2/components/layout/PortalSidebar.tsx / Thanh bên 5 khối kiểu Paperclip (nền shadcn-admin AppSidebar, MIT)
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@v2/components/ui/collapsible.js';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupAction,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar,
} from '@v2/components/ui/sidebar.js';
import { type PortalPageId, type PortalView, sameView } from '@v2/lib/portalNav.js';
import {
  Bot,
  Boxes,
  CalendarClock,
  CalendarDays,
  ChevronRight,
  CircleDollarSign,
  Inbox,
  KanbanSquare,
  Layers,
  LayoutDashboard,
  MessageSquare,
  Network,
  PauseCircle,
  Plus,
  Settings,
  SquarePen,
  Target,
  Users,
  X,
} from 'lucide-react';
import type { ElementType } from 'react';

import type { CrmViewLayout } from '../../../crm/crmTypes.js';
import type {
  OnboardingStepItem,
  RosterRoleItem,
} from '../../../vn/vnOfficeDrawerHelpers.js';
import type { DuAn, NhanSu } from '../../api/phieuApi.js';
import { dangChayVai, loiGanDay } from '../../features/agents/nhanSu.js';
import type { ChatThread } from '../../features/chat/chatApi.js';
import { agentThreadKey } from '../../features/chat/chatApi.js';
import { CompanySwitcher, type WorkspaceSummaryItem } from './CompanySwitcher.js';

export interface PortalSidebarProps {
  activeView: PortalView;
  onNavigate: (view: PortalView) => void;
  onNewIssue: () => void;
  onOpenCommand: () => void;
  viewLayout: CrmViewLayout;
  onViewLayoutChange: (next: CrmViewLayout) => void;
  onOpenOnboarding: () => void;
  onOpenCreateCompany?: () => void;
  workspaces: readonly WorkspaceSummaryItem[];
  activeCompanySlug: string;
  switchingCompany?: boolean;
  onSwitchCompany: (slug: string) => void;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  onboarding?: readonly OnboardingStepItem[];
  chatThreads: Readonly<Record<string, ChatThread>>;
  onAddAgent: () => void;
  onAddProject: () => void;
  nhanSu: readonly NhanSu[];
  badges: { inboxCount: number; openTasksCount: number; dangChay: number; baiCho?: number };
}

interface PageItem {
  page: PortalPageId;
  testId: string;
  title: string;
  icon: ElementType;
  badge?: 'inboxCount' | 'openTasksCount' | '24/7';
}

const WORK_ITEMS: readonly PageItem[] = [
  { page: 'issues', testId: 'sidebar-nav-issues', title: 'Phiếu việc', icon: KanbanSquare, badge: 'openTasksCount' },
  { page: 'routines', testId: 'sidebar-nav-routines', title: 'Lịch tự chạy', icon: CalendarClock, badge: '24/7' },
  { page: 'goals', testId: 'sidebar-nav-goals', title: 'Mục tiêu', icon: Target },
];

const COMPANY_ITEMS: readonly PageItem[] = [
  { page: 'costs', testId: 'sidebar-nav-costs', title: 'Chi phí', icon: CircleDollarSign },
  { page: 'settings', testId: 'sidebar-nav-settings', title: 'Cài đặt', icon: Settings },
];

/** Dòng thanh bên theo dáng Paperclip. */
const LOP_DONG =
  'h-auto gap-2.5 rounded-lg px-2 py-1.5 text-[13px] font-medium text-foreground/80 data-[active=true]:bg-sidebar-accent data-[active=true]:text-foreground';

function GroupHeader({
  label,
  testId,
  onAdd,
  addTestId,
  addLabel,
}: {
  label: string;
  testId: string;
  onAdd?: () => void;
  addTestId?: string;
  addLabel?: string;
}) {
  return (
    <>
      <CollapsibleTrigger asChild>
        <SidebarGroupLabel
          asChild
          data-testid={testId}
          className="h-7 cursor-pointer text-[10px] font-medium font-mono uppercase tracking-widest text-muted-foreground hover:text-foreground"
        >
          <button type="button">
            <span>{label}</span>
            <ChevronRight className="ms-1 !size-3 shrink-0 text-muted-foreground/60 opacity-0 transition-all group-hover/menu-group:opacity-100 group-focus-within/menu-group:opacity-100 group-data-[state=open]/collapsible:rotate-90 max-md:opacity-100" />
          </button>
        </SidebarGroupLabel>
      </CollapsibleTrigger>
      {onAdd ? (
        <SidebarGroupAction
          type="button"
          title={addLabel}
          aria-label={addLabel}
          data-testid={addTestId}
          className="opacity-0 transition-opacity group-hover/menu-group:opacity-100 group-focus-within/menu-group:opacity-100 max-md:opacity-100"
          onClick={onAdd}
        >
          <Plus className="size-4" />
        </SidebarGroupAction>
      ) : null}
    </>
  );
}

export function PortalSidebar({
  activeView,
  onNavigate,
  onNewIssue,
  viewLayout,
  onViewLayoutChange,
  onOpenOnboarding,
  onOpenCreateCompany,
  workspaces,
  activeCompanySlug,
  switchingCompany,
  onSwitchCompany,
  roster,
  duAn,
  onboarding,
  chatThreads,
  onAddAgent,
  onAddProject,
  nhanSu,
  badges,
}: PortalSidebarProps) {
  const { setOpenMobile } = useSidebar();

  const go = (view: PortalView) => {
    onNavigate(view);
    setOpenMobile(false);
  };
  const run = (fn: () => void) => () => {
    fn();
    setOpenMobile(false);
  };
  const isActive = (view: PortalView) => sameView(activeView, view);
  const pageView = (page: PortalPageId): PortalView => ({ kind: 'page', page });

  const coLoiChay = loiGanDay(nhanSu).length > 0;
  const doneSteps = (onboarding ?? []).filter((s) => s.status === 'done').length;
  const duAnThuong = duAn.filter((d) => d.dac_biet !== 'khoi_tao');
  const activeRoles = roster.filter((r) => r.active !== false);

  const renderPage = (item: PageItem) => {
    const Icon = item.icon;
    const count = item.badge === 'openTasksCount' ? badges.openTasksCount : 0;
    return (
      <SidebarMenuItem key={item.page}>
        <SidebarMenuButton
          isActive={isActive(pageView(item.page))}
          tooltip={item.title}
          data-testid={item.testId}
          className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
          onClick={() => go(pageView(item.page))}
        >
          <Icon className="size-4" />
          <span className="flex-1 truncate">{item.title}</span>
          {item.badge === '24/7' ? (
            <Badge variant="outline" className="ms-auto px-1.5 py-0 text-[11px]">
              24/7
            </Badge>
          ) : count > 0 ? (
            <Badge variant="secondary" className="ms-auto px-1.5 py-0 text-[11px]">
              {count}
            </Badge>
          ) : null}
        </SidebarMenuButton>
      </SidebarMenuItem>
    );
  };

  return (
    <Sidebar collapsible="icon" variant="sidebar" data-testid="v2-portal-sidebar">
      {/* Dải đóng trên điện thoại (< md) */}
      <div className="flex items-center justify-between border-b border-sidebar-border px-3 py-2.5 md:hidden">
        <span className="text-xs font-semibold tracking-tight text-sidebar-foreground">
          Danh mục Điều hành
        </span>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          data-testid="mobile-sidebar-close-btn"
          className="h-7 gap-1 px-2 text-xs text-muted-foreground hover:text-foreground"
          onClick={() => setOpenMobile(false)}
        >
          <span>Đóng</span>
          <X className="size-3.5" />
        </Button>
      </div>

      <SidebarHeader>
        <div className="flex items-center gap-1">
          <div className="min-w-0 flex-1">
            <CompanySwitcher
              workspaces={workspaces}
              activeSlug={activeCompanySlug}
              switching={switchingCompany}
              onSwitchCompany={(slug) => {
                setOpenMobile(false);
                onSwitchCompany(slug);
              }}
              onOpenOnboarding={run(onOpenOnboarding)}
              onOpenCreateCompany={
                onOpenCreateCompany ? run(onOpenCreateCompany) : undefined
              }
            />
          </div>
        </div>
      </SidebarHeader>

      <SidebarContent>
        {/* Khối 1: thao tác nhanh, không tiêu đề */}
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  tooltip="Giao việc mới"
                  data-testid="sidebar-new-issue"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={run(onNewIssue)}
                >
                  <SquarePen className="size-4" />
                  <span>Giao việc mới</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                {/* Chủ điều hành bằng cách nhắn CEO: mở thẳng thẻ Trò chuyện của CEO (tìm kiếm vẫn ở thanh đầu trang) */}
                <SidebarMenuButton
                  isActive={isActive({ kind: 'agent', roleSlug: 'ceo', the: 'tro_chuyen' })}
                  tooltip="Nhắn CEO"
                  data-testid="sidebar-nav-ceo-chat"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={() => go({ kind: 'agent', roleSlug: 'ceo', the: 'tro_chuyen' })}
                >
                  <MessageSquare className="size-4" />
                  <span>Nhắn CEO</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              {/* Ghim đầu: nơi dễ quan sát nhân sự AI làm việc nhất (sơ đồ cây có luồng giao việc) */}
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={isActive(pageView('org'))}
                  tooltip="Đội AI làm việc"
                  data-testid="sidebar-nav-org"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={() => go(pageView('org'))}
                >
                  <Network className="size-4" />
                  <span className="flex-1 truncate">Đội AI làm việc</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={isActive(pageView('overview'))}
                  tooltip="Tổng quan"
                  data-testid="sidebar-nav-overview"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={() => go(pageView('overview'))}
                >
                  <LayoutDashboard className="size-4" />
                  <span className="flex-1 truncate">Tổng quan</span>
                  {badges.dangChay > 0 ? (
                    <span className="ms-auto inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap">
                      <span className="relative flex size-2">
                        <span className="absolute inline-flex size-full animate-pulse rounded-full bg-blue-600 opacity-75 dark:bg-blue-400" />
                        <span className="relative inline-flex size-2 rounded-full bg-blue-600 dark:bg-blue-400" />
                      </span>
                      <span className="text-[11px] font-medium text-blue-600 dark:text-blue-400">
                        <span data-testid="sidebar-overview-running" title="đang chạy">
                          {badges.dangChay}
                        </span>{' '}
                        đang chạy
                      </span>
                    </span>
                  ) : null}
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={isActive(pageView('inbox'))}
                  tooltip="Hộp thư"
                  data-testid="sidebar-nav-inbox"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={() => go(pageView('inbox'))}
                >
                  <span className="relative flex size-4 shrink-0 items-center justify-center">
                    <Inbox className="size-4" />
                    {coLoiChay ? (
                      <span
                        data-testid="sidebar-inbox-loi-chay"
                        className="absolute -right-0.5 -top-0.5 size-2 rounded-full bg-red-500"
                      />
                    ) : null}
                  </span>
                  <span className="flex-1 truncate">Hộp thư</span>
                  {badges.inboxCount > 0 ? (
                    <Badge
                      variant={coLoiChay ? 'destructive' : 'default'}
                      className={`ms-auto px-1.5 py-0 text-[11px] ${
                        coLoiChay ? '' : 'bg-primary text-primary-foreground'
                      }`}
                    >
                      {badges.inboxCount}
                    </Badge>
                  ) : null}
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={isActive(pageView('tuan-nay'))}
                  tooltip="Tuần này"
                  data-testid="sidebar-nav-tuan-nay"
                  className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                  onClick={() => go(pageView('tuan-nay'))}
                >
                  <CalendarDays className="size-4" />
                  <span className="flex-1 truncate">Tuần này</span>
                  {(badges.baiCho ?? 0) > 0 ? (
                    <span
                      data-testid="sidebar-tuan-nay-cho"
                      title="Bài chờ anh/chị duyệt"
                      className="ms-auto inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-destructive px-1.5 text-[11px] font-bold text-white"
                    >
                      {badges.baiCho}
                    </span>
                  ) : null}
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        {/* Khối 2: DỰ ÁN */}
        <Collapsible defaultOpen className="group/collapsible">
          <SidebarGroup className="group/menu-group">
            <GroupHeader
              label="DỰ ÁN"
              testId="sidebar-group-projects"
              onAdd={run(onAddProject)}
              addTestId="sidebar-add-project"
              addLabel="Thêm dự án"
            />
            <CollapsibleContent>
              <SidebarGroupContent>
                <SidebarMenu>
                  <SidebarMenuItem>
                    <SidebarMenuButton
                      tooltip="Khởi tạo công ty"
                      data-testid="sidebar-project-onboarding"
                      className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                      onClick={run(onOpenOnboarding)}
                    >
                      <span className="size-2 shrink-0 rounded-full bg-violet-500" />
                      <span className="flex-1 truncate">Khởi tạo công ty</span>
                      <span className="ms-auto text-[11px] text-muted-foreground">
                        {doneSteps}/10
                      </span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                  {duAnThuong.map((d) => (
                    <SidebarMenuItem key={d.id}>
                      <SidebarMenuButton
                        isActive={isActive({ kind: 'project', duAnId: d.id })}
                        tooltip={d.ten}
                        data-testid={`sidebar-project-${d.id}`}
                        className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                        onClick={() => go({ kind: 'project', duAnId: d.id })}
                      >
                        <span
                          className="size-2 shrink-0 rounded-full"
                          style={{ backgroundColor: d.mau }}
                        />
                        <span className="flex-1 truncate">{d.ten}</span>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  ))}
                  <SidebarMenuItem>
                    <SidebarMenuButton
                      isActive={isActive(pageView('projects'))}
                      tooltip="Tất cả dự án"
                      data-testid="sidebar-nav-projects"
                      className={`${LOP_DONG} max-md:min-h-10 max-md:py-2 text-muted-foreground`}
                      onClick={() => go(pageView('projects'))}
                    >
                      <span className="flex-1 truncate">Tất cả dự án</span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                </SidebarMenu>
              </SidebarGroupContent>
            </CollapsibleContent>
          </SidebarGroup>
        </Collapsible>

        {/* Khối 3: CÔNG VIỆC */}
        <Collapsible defaultOpen className="group/collapsible">
          <SidebarGroup className="group/menu-group">
            <GroupHeader label="CÔNG VIỆC" testId="sidebar-group-work" />
            <CollapsibleContent>
              <SidebarGroupContent>
                <SidebarMenu>{WORK_ITEMS.map(renderPage)}</SidebarMenu>
              </SidebarGroupContent>
            </CollapsibleContent>
          </SidebarGroup>
        </Collapsible>

        {/* Khối 4: NHÂN SỰ AI */}
        <Collapsible defaultOpen className="group/collapsible">
          <SidebarGroup className="group/menu-group">
            <GroupHeader
              label="NHÂN SỰ AI"
              testId="sidebar-group-agents"
              onAdd={run(onAddAgent)}
              addTestId="sidebar-add-agent"
              addLabel="Thêm nhân sự AI"
            />
            <CollapsibleContent>
              <SidebarGroupContent>
                <SidebarMenu>
                  <SidebarMenuItem>
                    <SidebarMenuButton
                      isActive={isActive(pageView('agents'))}
                      tooltip="Tất cả nhân sự"
                      data-testid="sidebar-nav-agents"
                      className={`${LOP_DONG} max-md:min-h-10 max-md:py-2 text-muted-foreground`}
                      onClick={() => go(pageView('agents'))}
                    >
                      <Users className="size-4" />
                      <span className="flex-1 truncate">Tất cả nhân sự</span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                  {activeRoles.map((r) => {
                    const th = chatThreads[agentThreadKey(r.slug)];
                    const running = dangChayVai(r.slug, nhanSu, th);
                    const tamDung = nhanSu.some((n) => n.slug === r.slug && n.trang_thai === 'tam_dung');
                    const open = isActive({ kind: 'agent', roleSlug: r.slug });
                    // Chat của nhân sự này đang mở: chủ đang đọc nên không hiện số chưa đọc.
                    const unread = open ? 0 : (th?.unread_count ?? 0);
                    return (
                      <SidebarMenuItem key={r.slug}>
                        <SidebarMenuButton
                          isActive={open}
                          tooltip={r.display_name}
                          data-testid={`sidebar-agent-${r.slug}`}
                          className={`${LOP_DONG} max-md:min-h-10 max-md:py-2`}
                          onClick={() => go({ kind: 'agent', roleSlug: r.slug })}
                        >
                          <Bot className="size-4" />
                          <span className="flex-1 truncate">{r.display_name}</span>
                          {tamDung ? (
                            <span
                              data-testid={`sidebar-agent-paused-${r.slug}`}
                              title="Đang tạm dừng"
                              aria-label="Đang tạm dừng"
                              className="inline-flex shrink-0 text-amber-500"
                            >
                              <PauseCircle className="size-3.5" />
                            </span>
                          ) : null}
                          {running ? (
                            <span
                              data-testid={`sidebar-agent-running-${r.slug}`}
                              title="Đang chạy"
                              className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap"
                            >
                              <span className="relative flex size-2">
                                <span className="absolute inline-flex size-full animate-pulse rounded-full bg-blue-600 opacity-75 dark:bg-blue-400" />
                                <span className="relative inline-flex size-2 rounded-full bg-blue-600 dark:bg-blue-400" />
                              </span>
                              <span className="text-[11px] font-medium text-blue-600 dark:text-blue-400">
                                đang chạy
                              </span>
                            </span>
                          ) : null}
                          {unread > 0 ? (
                            <Badge
                              data-testid={`sidebar-agent-unread-${r.slug}`}
                              className="px-1.5 py-0 text-[11px]"
                            >
                              {unread}
                            </Badge>
                          ) : null}
                        </SidebarMenuButton>
                      </SidebarMenuItem>
                    );
                  })}
                </SidebarMenu>
              </SidebarGroupContent>
            </CollapsibleContent>
          </SidebarGroup>
        </Collapsible>

        {/* Khối 5: CÔNG TY */}
        <Collapsible defaultOpen className="group/collapsible">
          <SidebarGroup className="group/menu-group">
            <GroupHeader label="CÔNG TY" testId="sidebar-group-company" />
            <CollapsibleContent>
              <SidebarGroupContent>
                <SidebarMenu>{COMPANY_ITEMS.map(renderPage)}</SidebarMenu>
              </SidebarGroupContent>
            </CollapsibleContent>
          </SidebarGroup>
        </Collapsible>
      </SidebarContent>

      <SidebarFooter className="gap-1 p-2 group-data-[collapsible=icon]:hidden">
        <Button
          type="button"
          variant="outline"
          size="sm"
          data-testid="sidebar-pip-btn"
          className="w-full justify-start gap-2 text-xs"
          onClick={run(() => onViewLayoutChange(viewLayout === 'crm_pip' ? 'crm' : 'crm_pip'))}
        >
          <Layers className="size-3.5 text-primary" />
          PiP 2D/3D
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          data-testid="sidebar-spatial-btn"
          className="w-full justify-start gap-2 text-xs"
          onClick={run(() => onViewLayoutChange('spatial'))}
        >
          <Boxes className="size-3.5 text-primary" />
          Văn phòng 2D / 3D
        </Button>
      </SidebarFooter>

      <SidebarRail />
    </Sidebar>
  );
}
