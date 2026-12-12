// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/MobileBottomNav.tsx@e77fbbee
// typescript ~5.9 / src/portal-v2/components/layout/MobileBottomNav.tsx / Thanh dưới điện thoại (< md): 7 nút, nút Giao việc nổi giữa
import { useSidebar } from '@v2/components/ui/sidebar.js';
import { type PortalPageId, type PortalView, sameView } from '@v2/lib/portalNav.js';
import { cn } from '@v2/lib/utils.js';
import { Inbox, KanbanSquare, LayoutDashboard, Menu, MessageSquare, Network, SquarePen } from 'lucide-react';
import type { ElementType } from 'react';

import type { CrmSectionId } from '../../../crm/crmTypes.js';

export interface MobileBottomNavProps {
  activeView: PortalView;
  activeSection: CrmSectionId;
  onNavigate: (view: PortalView) => void;
  onSelectSection: (section: CrmSectionId) => void;
  onNewIssue: () => void;
  badges: { inboxCount: number; openTasksCount: number };
}

/** Nút CEO: mở thẳng thẻ Trò chuyện của CEO. */
const CHAT_CEO: PortalView = { kind: 'agent', roleSlug: 'ceo', the: 'tro_chuyen' };

const NUT =
  'relative flex min-h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-0.5 py-1 text-[10px] font-medium tracking-tight transition-colors';

export function MobileBottomNav({
  activeView,
  onNavigate,
  onNewIssue,
  badges,
}: MobileBottomNavProps) {
  const { setOpenMobile } = useSidebar();
  const trang = (p: PortalPageId): PortalView => ({ kind: 'page', page: p });
  const dangO = (p: PortalPageId): boolean => sameView(activeView, trang(p));
  const laCeo = activeView.kind === 'agent' && activeView.roleSlug === 'ceo';

  const nut = (
    id: string,
    label: string,
    Icon: ElementType,
    active: boolean,
    onClick: () => void,
    count = 0,
  ) => (
    <button
      key={id}
      type="button"
      data-testid={`mobile-nav-${id}`}
      aria-label={label}
      onClick={onClick}
      className={cn(
        NUT,
        active ? 'bg-primary/10 font-semibold text-primary' : 'text-muted-foreground active:bg-accent',
      )}
    >
      <span className="relative flex items-center justify-center">
        <Icon className="size-[18px]" />
        {count > 0 ? (
          <span className="absolute -top-1.5 -right-2.5 inline-flex h-3.5 min-w-3.5 items-center justify-center rounded-full bg-destructive px-1 text-[9px] font-bold leading-none text-white">
            {count > 99 ? '99+' : count}
          </span>
        ) : null}
      </span>
      <span className="text-center leading-tight">{label}</span>
    </button>
  );

  return (
    <nav
      aria-label="Điều hướng di động"
      data-testid="v2-mobile-bottom-nav"
      className="flex shrink-0 items-stretch justify-around border-t bg-muted/95 px-1 pt-1 pb-[max(0.35rem,env(safe-area-inset-bottom))] backdrop-blur md:hidden"
    >
      {/* Ghim đầu: sơ đồ Đội AI, cũng là trang mở ra khi vào web (chủ chọn 12/12/2026); danh sách Nhân sự nằm trong "Thêm". */}
      {nut(
        'org',
        'Đội AI',
        Network,
        dangO('org') || dangO('agents') || (activeView.kind === 'agent' && !laCeo),
        () => onNavigate(trang('org')),
      )}
      {nut('ceo', 'CEO', MessageSquare, laCeo, () => onNavigate(CHAT_CEO))}
      {nut(
        'issues',
        'Phiếu việc',
        KanbanSquare,
        dangO('issues') || activeView.kind === 'issue',
        () => onNavigate(trang('issues')),
        0,
      )}

      {/* Nút nổi giữa: hành động, không phải trang */}
      <button
        type="button"
        data-testid="mobile-nav-new-issue"
        aria-label="Giao việc"
        onClick={onNewIssue}
        className={cn(NUT, '-mt-4 flex-none basis-14 text-primary-foreground')}
      >
        <span className="flex size-11 items-center justify-center rounded-full bg-primary shadow-lg">
          <SquarePen className="size-5" />
        </span>
        <span className="text-center leading-tight text-muted-foreground">Giao việc</span>
      </button>

      {nut('overview', 'Tổng quan', LayoutDashboard, dangO('overview'), () => onNavigate(trang('overview')))}
      {nut('inbox', 'Hộp thư', Inbox, dangO('inbox'), () => onNavigate(trang('inbox')), badges.inboxCount)}

      <button
        type="button"
        data-testid="mobile-nav-more"
        aria-label="Thêm"
        onClick={() => setOpenMobile(true)}
        className={cn(NUT, 'text-muted-foreground active:bg-accent')}
      >
        <Menu className="size-[18px]" />
        <span className="whitespace-nowrap">Thêm</span>
      </button>
    </nav>
  );
}
