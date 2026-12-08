// typescript ~5.9 / src/portal-v2/components/layout/MobileBottomNav.tsx / Mobile Thumb-Friendly Bottom Tab Bar (< md)
import { useSidebar } from '@v2/components/ui/sidebar.js';
import { cn } from '@v2/lib/utils.js';
import {
  Boxes,
  House,
  KanbanSquare,
  LayoutDashboard,
  Menu,
  Network,
  ShieldCheck,
} from 'lucide-react';
import type { ElementType } from 'react';

import type { CrmSectionId } from '../../../crm/crmTypes.js';

export interface MobileBottomNavProps {
  activeSection: CrmSectionId;
  onSelectSection: (section: CrmSectionId) => void;
  onOpenSpatialFull: () => void;
  badges: {
    activeRolesCount: number;
    openTasksCount: number;
    attentionCount: number;
  };
}

const PRIMARY_MOBILE_TABS: ReadonlyArray<{
  id: CrmSectionId;
  label: string;
  icon: ElementType;
  badgeKey?: keyof MobileBottomNavProps['badges'];
  destructiveBadge?: boolean;
}> = [
  { id: 'chu', label: 'Trang chính', icon: House },
  { id: 'overview', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'departments', label: 'Đội AI', icon: Network, badgeKey: 'activeRolesCount' },
  { id: 'tasks', label: 'Giao việc', icon: KanbanSquare, badgeKey: 'openTasksCount' },
  {
    id: 'approvals',
    label: 'Cần duyệt',
    icon: ShieldCheck,
    badgeKey: 'attentionCount',
    destructiveBadge: true,
  },
];

export function MobileBottomNav({
  activeSection,
  onSelectSection,
  onOpenSpatialFull,
  badges,
}: MobileBottomNavProps) {
  const { setOpenMobile } = useSidebar();
  const isMoreSectionActive = activeSection === 'reports' || activeSection === 'knowledge_sales';

  return (
    <nav
      aria-label="Điều hướng di động"
      data-testid="v2-mobile-bottom-nav"
      className="flex shrink-0 items-stretch justify-around border-t bg-background/95 px-1 pt-1 pb-[max(0.35rem,env(safe-area-inset-bottom))] backdrop-blur md:hidden"
    >
      {PRIMARY_MOBILE_TABS.map((tab) => {
        const Icon = tab.icon;
        const active = activeSection === tab.id;
        const count = tab.badgeKey ? badges[tab.badgeKey] : 0;

        return (
          <button
            key={tab.id}
            type="button"
            data-testid={`mobile-nav-${tab.id}`}
            onClick={() => onSelectSection(tab.id)}
            className={cn(
              'relative flex min-h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-0.5 py-1 text-[10px] tracking-tight font-medium transition-colors',
              active
                ? 'bg-primary/10 font-semibold text-primary'
                : 'text-muted-foreground active:bg-accent',
            )}
          >
            <div className="relative flex items-center justify-center">
              <Icon className="size-4" />
              {count > 0 ? (
                <span
                  className={cn(
                    'absolute -top-1.5 -right-2.5 inline-flex h-3.5 min-w-3.5 items-center justify-center rounded-full px-1 text-[9px] font-bold leading-none text-white',
                    tab.destructiveBadge ? 'bg-destructive' : 'bg-primary',
                  )}
                >
                  {count > 99 ? '99+' : count}
                </span>
              ) : null}
            </div>
            {/* Bảy nút trên màn 375px: chữ dài thì xuống dòng thay vì đè nút bên cạnh. */}
            <span className="text-center leading-tight">{tab.label}</span>
          </button>
        );
      })}

      {/* 1-Tap Live 2D/3D Office */}
      <button
        type="button"
        data-testid="mobile-nav-spatial"
        onClick={onOpenSpatialFull}
        className="flex min-h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-0.5 py-1 text-[10px] tracking-tight font-medium text-muted-foreground transition-colors active:bg-accent"
      >
        <Boxes className="size-4 text-primary" />
        <span className="whitespace-nowrap">2D/3D</span>
      </button>

      {/* More Menu (ROI, 13 Wiki & Backup, Company Switcher) */}
      <button
        type="button"
        data-testid="mobile-nav-more"
        onClick={() => setOpenMobile(true)}
        className={cn(
          'flex min-h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-0.5 py-1 text-[10px] tracking-tight font-medium transition-colors',
          isMoreSectionActive
            ? 'bg-primary/10 font-semibold text-primary'
            : 'text-muted-foreground active:bg-accent',
        )}
      >
        <Menu className="size-4" />
        <span className="whitespace-nowrap">Thêm</span>
      </button>
    </nav>
  );
}
