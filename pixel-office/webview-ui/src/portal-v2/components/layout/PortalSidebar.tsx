// typescript ~5.9 / src/portal-v2/components/layout/PortalSidebar.tsx / Adapted from satnaing/shadcn-admin AppSidebar (MIT)
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar,
} from '@v2/components/ui/sidebar.js';
import {
  BarChart3,
  BookOpenCheck,
  Boxes,
  House,
  KanbanSquare,
  LayoutDashboard,
  Network,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import type { ElementType } from 'react';

import type { CrmSectionId } from '../../../crm/crmTypes.js';
import { CompanySwitcher, type WorkspaceSummaryItem } from './CompanySwitcher.js';

export interface PortalSidebarProps {
  activeSection: CrmSectionId;
  onSelectSection: (section: CrmSectionId) => void;
  onOpenSpatialFull: () => void;
  onOpenOnboarding: () => void;
  onOpenCreateCompany?: () => void;
  workspaces: readonly WorkspaceSummaryItem[];
  activeCompanySlug: string;
  switchingCompany?: boolean;
  onSwitchCompany: (slug: string) => void;
  badges: {
    activeRolesCount: number;
    openTasksCount: number;
    attentionCount: number;
  };
}

const NAV_SECTIONS: ReadonlyArray<{
  id: CrmSectionId;
  title: string;
  icon: ElementType;
  badgeKey?: keyof PortalSidebarProps['badges'];
  badgeDestructive?: boolean;
}> = [
  { id: 'chu', title: 'Trang chính', icon: House },
  { id: 'overview', title: 'Tổng quan Điều hành', icon: LayoutDashboard },
  {
    id: 'departments',
    title: 'Phòng ban & Nhân sự AI',
    icon: Network,
    badgeKey: 'activeRolesCount',
  },
  {
    id: 'tasks',
    title: 'Giao việc & Kanban',
    icon: KanbanSquare,
    badgeKey: 'openTasksCount',
  },
  {
    id: 'approvals',
    title: 'Cần Chủ Duyệt & Copy QA',
    icon: ShieldCheck,
    badgeKey: 'attentionCount',
    badgeDestructive: true,
  },
  { id: 'reports', title: 'Báo cáo, SePay & ROI', icon: BarChart3 },
  { id: 'knowledge_sales', title: '13 Wiki, Backup & Sale', icon: BookOpenCheck },
];

export function PortalSidebar({
  activeSection,
  onSelectSection,
  onOpenSpatialFull,
  onOpenOnboarding,
  onOpenCreateCompany,
  workspaces,
  activeCompanySlug,
  switchingCompany,
  onSwitchCompany,
  badges,
}: PortalSidebarProps) {
  const { setOpenMobile } = useSidebar();

  return (
    <Sidebar collapsible="icon" variant="sidebar" data-testid="v2-portal-sidebar">
      {/* Mobile Drawer Top Bar with Explicit Close Action (< md) */}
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
        <CompanySwitcher
          workspaces={workspaces}
          activeSlug={activeCompanySlug}
          switching={switchingCompany}
          onSwitchCompany={(slug) => {
            setOpenMobile(false);
            onSwitchCompany(slug);
          }}
          onOpenOnboarding={() => {
            setOpenMobile(false);
            onOpenOnboarding();
          }}
          onOpenCreateCompany={
            onOpenCreateCompany
              ? () => {
                  setOpenMobile(false);
                  onOpenCreateCompany();
                }
              : undefined
          }
        />
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Quản trị Doanh nghiệp AI</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {NAV_SECTIONS.map((item) => {
                const Icon = item.icon;
                const count = item.badgeKey ? badges[item.badgeKey] : 0;
                return (
                  <SidebarMenuItem key={item.id}>
                    <SidebarMenuButton
                      isActive={activeSection === item.id}
                      tooltip={item.title}
                      data-testid={`crm-nav-${item.id}`}
                      className="max-md:min-h-10 max-md:py-2"
                      onClick={() => {
                        onSelectSection(item.id);
                        setOpenMobile(false);
                      }}
                    >
                      <Icon className="size-4" />
                      <span className="flex-1 truncate">{item.title}</span>
                      {count > 0 ? (
                        <Badge
                          variant={item.badgeDestructive ? 'destructive' : 'secondary'}
                          className="ms-auto px-1.5 py-0 text-[11px]"
                        >
                          {count}
                        </Badge>
                      ) : null}
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>Không gian Sống</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  tooltip="Mở toàn màn hình Văn phòng 2D Pixel / 3D Diorama"
                  onClick={() => {
                    setOpenMobile(false);
                    onOpenSpatialFull();
                  }}
                >
                  <Boxes className="size-4 text-primary" />
                  <span>Văn phòng 2D / 3D Live</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="p-2 group-data-[collapsible=icon]:hidden">
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="w-full justify-start gap-2 text-xs"
          onClick={() => {
            setOpenMobile(false);
            onOpenOnboarding();
          }}
        >
          <Sparkles className="size-3.5 text-primary" />
          Bộ câu hỏi Khởi tạo
        </Button>
      </SidebarFooter>

      <SidebarRail />
    </Sidebar>
  );
}
