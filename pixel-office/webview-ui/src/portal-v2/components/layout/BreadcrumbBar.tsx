// typescript ~5.9 / src/portal-v2/components/layout/BreadcrumbBar.tsx / Thanh breadcrumb mảnh kiểu Paperclip (nền shadcn-admin Header & CommandMenu, MIT)
import { extractSeatUid } from '@v2/api/portalApi.js';
import { Button } from '@v2/components/ui/button.js';
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from '@v2/components/ui/command.js';
import { Separator } from '@v2/components/ui/separator.js';
import { SidebarTrigger } from '@v2/components/ui/sidebar.js';
import {
  formatRoleDisplayName,
  formatWikiDocMeta,
} from '@v2/lib/humanizeBusinessText.js';
import type { Crumb, PortalView } from '@v2/lib/portalNav.js';
import { cn } from '@v2/lib/utils.js';
import {
  BellRing,
  Bot,
  Boxes,
  CalendarCheck2,
  ChevronRight,
  FileText,
  KanbanSquare,
  Moon,
  PanelRightClose,
  PanelRightOpen,
  PictureInPicture2,
  RefreshCw,
  Search,
  ShieldAlert,
  Sun,
} from 'lucide-react';
import { useEffect } from 'react';

import type { CrmSectionId, CrmThemeMode, CrmViewLayout } from '../../../crm/crmTypes.js';
import type {
  OfficeTaskItem,
  RosterRoleItem,
  WikiPageStatusItem,
} from '../../../vn/vnOfficeDrawerHelpers.js';

export interface BreadcrumbBarProps {
  crumbs: readonly Crumb[];
  onNavigate: (view: PortalView) => void;
  propertiesAvailable: boolean;
  propertiesOpen: boolean;
  onToggleProperties: () => void;
  viewLayout: CrmViewLayout;
  onViewLayoutChange: (next: CrmViewLayout) => void;
  theme: CrmThemeMode;
  onToggleTheme: () => void;
  loading: boolean;
  onRefresh: () => void;
  pendingQuestionsCount: number;
  onOpenQuestionModal: () => void;
  pendingDecisionsCount: number;
  onOpenApprovals: () => void;
  /** Bài Fanpage còn chờ chủ đồng ý: nút mở cửa sổ duyệt bài. */
  pendingPostsCount?: number;
  onOpenPosts?: () => void;
  commandOpen: boolean;
  onCommandOpenChange: (open: boolean) => void;
  roster: readonly RosterRoleItem[];
  tasks: readonly OfficeTaskItem[];
  wikiPages: readonly WikiPageStatusItem[];
  onNavigateSection: (section: CrmSectionId) => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
}

function CrumbTrail({
  crumbs,
  onNavigate,
}: {
  crumbs: readonly Crumb[];
  onNavigate: (view: PortalView) => void;
}) {
  return (
    <nav aria-label="Đường dẫn trang" className="min-w-0 flex-1">
      <ol className="flex min-w-0 items-center gap-1 text-sm">
        {crumbs.map((crumb, i) => {
          const last = i === crumbs.length - 1;
          const target = crumb.view;
          return (
            <li
              key={`${i}-${crumb.label}`}
              className={cn('flex items-center gap-1', last ? 'min-w-0' : 'shrink-0')}
            >
              {i > 0 ? (
                <ChevronRight aria-hidden className="size-3.5 shrink-0 text-muted-foreground" />
              ) : null}
              {target ? (
                <button
                  type="button"
                  data-testid={`breadcrumb-crumb-${i}`}
                  className="max-w-48 truncate rounded-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-hidden"
                  onClick={() => onNavigate(target)}
                >
                  {crumb.label}
                </button>
              ) : (
                <span
                  data-testid={`breadcrumb-crumb-${i}`}
                  aria-current={last ? 'page' : undefined}
                  className={cn(
                    'truncate',
                    last ? 'font-semibold text-foreground' : 'text-muted-foreground',
                  )}
                >
                  {crumb.label}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export function BreadcrumbBar({
  crumbs,
  onNavigate,
  propertiesAvailable,
  propertiesOpen,
  onToggleProperties,
  viewLayout,
  onViewLayoutChange,
  theme,
  onToggleTheme,
  loading,
  onRefresh,
  pendingQuestionsCount,
  onOpenQuestionModal,
  pendingDecisionsCount,
  onOpenApprovals,
  pendingPostsCount = 0,
  onOpenPosts,
  commandOpen,
  onCommandOpenChange,
  roster,
  tasks,
  wikiPages,
  onNavigateSection,
  onJumpToAgentDesk,
}: BreadcrumbBarProps) {
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        onCommandOpenChange(!commandOpen);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [commandOpen, onCommandOpenChange]);

  return (
    <>
      <header
        data-testid="breadcrumb-bar"
        className="@container/header sticky top-0 z-30 flex h-11 shrink-0 items-center justify-between gap-2 border-b bg-background px-2 sm:px-3"
      >
        <div className="flex min-w-0 flex-1 items-center gap-1.5">
          <SidebarTrigger className="size-7 shrink-0" />
          <Separator orientation="vertical" className="h-4 shrink-0" />
          <CrumbTrail crumbs={crumbs} onNavigate={onNavigate} />
        </div>

        <div className="flex shrink-0 items-center gap-1">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            title="Tìm nhanh (Ctrl+K)"
            aria-label="Tìm nhanh"
            onClick={() => onCommandOpenChange(true)}
            className="size-7"
          >
            <Search className="size-3.5" />
          </Button>

          {pendingQuestionsCount > 0 ? (
            <Button
              type="button"
              size="sm"
              className="h-7 gap-1 px-2 text-[11px] sm:text-xs"
              data-testid="crm-pending-questions-btn"
              onClick={onOpenQuestionModal}
            >
              <BellRing className="size-3.5 shrink-0" />
              <span className="hidden @3xl/header:inline">Câu hỏi AI</span>
              <span>{pendingQuestionsCount}</span>
            </Button>
          ) : null}

          {pendingDecisionsCount > 0 ? (
            <Button
              type="button"
              variant="destructive"
              size="sm"
              className="h-7 gap-1 px-2 text-[11px] sm:text-xs"
              onClick={onOpenApprovals}
            >
              <ShieldAlert className="size-3.5 shrink-0" />
              <span className="hidden @3xl/header:inline">Làn Đỏ</span>
              <span>{pendingDecisionsCount}</span>
            </Button>
          ) : null}

          {pendingPostsCount > 0 && onOpenPosts ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-7 gap-1 px-2 text-[11px] sm:text-xs"
              data-testid="crm-bai-cho-duyet-btn"
              title="Mở cửa sổ duyệt bài Fanpage"
              aria-label={`Bài chờ duyệt: ${pendingPostsCount}`}
              onClick={onOpenPosts}
            >
              <CalendarCheck2 className="size-3.5 shrink-0 text-primary" />
              <span className="hidden @3xl/header:inline">Bài chờ duyệt</span>
              <span className="tabular-nums">{pendingPostsCount}</span>
            </Button>
          ) : null}

          {/* Màn hẹp: một nút bật/tắt cửa sổ nhỏ 2D/3D */}
          <Button
            type="button"
            variant={viewLayout === 'crm_pip' ? 'default' : 'outline'}
            size="sm"
            className="h-7 gap-1 px-2 text-[11px] @xl/header:hidden"
            data-testid="crm-mobile-pip-toggle"
            onClick={() => onViewLayoutChange(viewLayout === 'crm_pip' ? 'crm' : 'crm_pip')}
          >
            <PictureInPicture2 className="size-3.5" />
            <span>2D/3D</span>
          </Button>

          {/* Màn vừa trở lên: cụm chuyển chế độ không gian */}
          <div
            role="group"
            aria-label="Chế độ không gian"
            className="hidden items-center rounded-md border bg-muted/50 p-0.5 @xl/header:inline-flex"
          >
            <Button
              type="button"
              variant={viewLayout === 'crm' ? 'default' : 'ghost'}
              size="sm"
              className="h-6 px-2 text-xs"
              data-testid="crm-layout-pure-btn"
              onClick={() => onViewLayoutChange('crm')}
            >
              <span className="@4xl/header:hidden">Quản trị</span>
              <span className="hidden @4xl/header:inline">Trang quản trị</span>
            </Button>
            <Button
              type="button"
              variant={viewLayout === 'crm_pip' ? 'default' : 'ghost'}
              size="sm"
              className="h-6 gap-1 px-2 text-xs"
              data-testid="crm-layout-pip-btn"
              title="Cửa sổ nhỏ 2D/3D"
              onClick={() => onViewLayoutChange('crm_pip')}
            >
              <PictureInPicture2 className="size-3.5 shrink-0" />
              <span className="@4xl/header:hidden">Cửa sổ</span>
              <span className="hidden @4xl/header:inline">Cửa sổ nhỏ 2D/3D</span>
            </Button>
            <Button
              type="button"
              variant={viewLayout === 'spatial' ? 'default' : 'ghost'}
              size="sm"
              className="h-6 gap-1 px-2 text-xs"
              data-testid="crm-layout-spatial-btn"
              title="Văn phòng 2D / 3D"
              onClick={() => onViewLayoutChange('spatial')}
            >
              <Boxes className="size-3.5 shrink-0" />
              <span className="@4xl/header:hidden">2D/3D</span>
              <span className="hidden @4xl/header:inline">Văn phòng 2D / 3D</span>
            </Button>
          </div>

          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="size-7"
            title={theme === 'light' ? 'Chuyển sang Giao diện Tối' : 'Chuyển sang Giao diện Sáng'}
            aria-label={theme === 'light' ? 'Chuyển sang Giao diện Tối' : 'Chuyển sang Giao diện Sáng'}
            onClick={onToggleTheme}
          >
            {theme === 'light' ? <Moon className="size-3.5" /> : <Sun className="size-3.5" />}
          </Button>

          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="hidden size-7 sm:inline-flex"
            title="Làm mới dữ liệu"
            aria-label="Làm mới dữ liệu"
            onClick={onRefresh}
          >
            <RefreshCw className={loading ? 'size-3.5 animate-spin' : 'size-3.5'} />
          </Button>

          {propertiesAvailable ? (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-7"
              data-testid="breadcrumb-properties-toggle"
              aria-pressed={propertiesOpen}
              title={propertiesOpen ? 'Ẩn cột Thuộc tính' : 'Hiện cột Thuộc tính'}
              aria-label={propertiesOpen ? 'Ẩn cột Thuộc tính' : 'Hiện cột Thuộc tính'}
              onClick={onToggleProperties}
            >
              {propertiesOpen ? (
                <PanelRightClose className="size-3.5" />
              ) : (
                <PanelRightOpen className="size-3.5" />
              )}
            </Button>
          ) : null}
        </div>
      </header>

      <CommandDialog
        open={commandOpen}
        onOpenChange={onCommandOpenChange}
        title="Bảng điều khiển nhanh VanPhongAI"
        description="Tìm nhân sự AI, phiếu việc, trang Wiki hoặc chuyển phân hệ"
      >
        <CommandInput placeholder="Gõ tên nhân sự AI, mã phiếu việc, trang Wiki..." />
        <CommandList>
          <CommandEmpty>Không tìm thấy kết quả phù hợp.</CommandEmpty>
          <CommandGroup heading="Phân hệ Quản trị">
            <CommandItem
              onSelect={() => {
                onNavigateSection('overview');
                onCommandOpenChange(false);
              }}
            >
              <span>01. Tổng quan Điều hành</span>
            </CommandItem>
            <CommandItem
              onSelect={() => {
                onNavigateSection('departments');
                onCommandOpenChange(false);
              }}
            >
              <span>02. Phòng ban, Cây OrgChart & Kho Module/Skill</span>
            </CommandItem>
            <CommandItem
              onSelect={() => {
                onNavigateSection('tasks');
                onCommandOpenChange(false);
              }}
            >
              <span>03. Giao Mục tiêu 6 dòng & Kanban</span>
            </CommandItem>
            <CommandItem
              onSelect={() => {
                onNavigateSection('approvals');
                onCommandOpenChange(false);
              }}
            >
              <span>04. Quyết định Claude Cowork & Phê duyệt Làn Đỏ</span>
            </CommandItem>
            <CommandItem
              onSelect={() => {
                onNavigateSection('reports');
                onCommandOpenChange(false);
              }}
            >
              <span>05. Báo cáo 21:00, Đối soát SePay & ROI</span>
            </CommandItem>
            <CommandItem
              onSelect={() => {
                onNavigateSection('knowledge_sales');
                onCommandOpenChange(false);
              }}
            >
              <span>06. Kho 13 Wiki, Sao lưu Backup Hub & Sale</span>
            </CommandItem>
          </CommandGroup>

          <CommandSeparator />

          <CommandGroup heading="Nhân sự AI (Nhảy tới bàn 2D/3D)">
            {roster.slice(0, 16).map((role) => (
              <CommandItem
                key={role.slug}
                onSelect={() => {
                  onJumpToAgentDesk(role.slug, extractSeatUid(role.visual_profile));
                  onCommandOpenChange(false);
                }}
              >
                <Bot className="size-4 text-primary" />
                <span>
                  {formatRoleDisplayName(role.slug, role.display_name)} ({role.department_name})
                </span>
              </CommandItem>
            ))}
          </CommandGroup>

          {tasks.length > 0 ? (
            <>
              <CommandSeparator />
              <CommandGroup heading="Phiếu việc gần đây">
                {tasks.slice(0, 8).map((task) => (
                  <CommandItem
                    key={task.task_code}
                    onSelect={() => {
                      onNavigateSection('tasks');
                      onCommandOpenChange(false);
                    }}
                  >
                    <KanbanSquare className="size-4" />
                    <span>
                      {task.task_code} · {task.title}
                    </span>
                  </CommandItem>
                ))}
              </CommandGroup>
            </>
          ) : null}

          {wikiPages.length > 0 ? (
            <>
              <CommandSeparator />
              <CommandGroup heading="Kho Tri thức Wiki">
                {wikiPages.slice(0, 8).map((w) => (
                  <CommandItem
                    key={w.page_name}
                    onSelect={() => {
                      onNavigateSection('knowledge_sales');
                      onCommandOpenChange(false);
                    }}
                  >
                    <FileText className="size-4" />
                    <span>{formatWikiDocMeta(w.page_name).title}</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            </>
          ) : null}
        </CommandList>
      </CommandDialog>
    </>
  );
}

export { BreadcrumbBar as PortalHeader };
export type { BreadcrumbBarProps as PortalHeaderProps };
