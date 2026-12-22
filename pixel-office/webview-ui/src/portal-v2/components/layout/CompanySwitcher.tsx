// typescript ~5.9 / src/portal-v2/components/layout/CompanySwitcher.tsx / Adapted from satnaing/shadcn-admin TeamSwitcher (MIT)
import type { CongTyTrenMay } from '@v2/api/congTyApi.js';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@v2/components/ui/dropdown-menu.js';
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from '@v2/components/ui/sidebar.js';
import { formatIndustryTemplateLabel } from '@v2/lib/humanizeBusinessText.js';
import { Building2, Check, ChevronsUpDown, Pause, Plus, Sparkles } from 'lucide-react';

export interface WorkspaceSummaryItem {
  slug: string;
  display_name: string;
  industry_template: string;
  status: string;
}

export interface CompanySwitcherProps {
  workspaces: readonly WorkspaceSummaryItem[];
  activeSlug: string;
  switching?: boolean;
  /** Câu hiện thay cho "Đang chuyển công ty..." khi còn phải bật máy chủ của công ty đó. */
  switchingLabel?: string;
  /** Tình trạng từng công ty khi mỗi công ty chạy riêng (`/api/v5/cong-ty`); không có thì chỉ hiện tên như cũ. */
  tinhTrang?: readonly CongTyTrenMay[];
  onPauseCompany?: (slug: string) => void;
  onSwitchCompany: (slug: string) => void;
  onOpenOnboarding?: () => void;
  onOpenCreateCompany?: () => void;
}

function dongPhu(ws: WorkspaceSummaryItem, tt: CongTyTrenMay | undefined): string {
  const nganh = formatIndustryTemplateLabel(ws.industry_template);
  if (!tt) return nganh;
  if (!tt.bat) return 'Tạm dừng · bấm để bật lại';
  return tt.dang_chay ? `Đang chạy · ${nganh}` : 'Đang khởi động...';
}

function coTheTamDung(tt: CongTyTrenMay | undefined, activeSlug: string): boolean {
  return Boolean(tt && tt.bat && !tt.chinh && tt.slug !== activeSlug);
}

export function CompanySwitcher({
  workspaces,
  activeSlug,
  switching = false,
  switchingLabel = 'Đang chuyển công ty...',
  tinhTrang,
  onPauseCompany,
  onSwitchCompany,
  onOpenOnboarding,
  onOpenCreateCompany,
}: CompanySwitcherProps) {
  const { isMobile } = useSidebar();
  const activeCompany =
    workspaces.find((w) => w.slug === activeSlug) ??
    workspaces[0] ?? {
      slug: 'vanphong-ai',
      display_name: 'VanPhongAI OS',
      industry_template: 'Doanh nghiệp Nhân sự AI',
      status: 'active',
    };

  const theoMa = new Map((tinhTrang ?? []).map((c) => [c.slug, c]));
  // Việc đang chờ ở công ty KHÁC: công ty đang xem đã có Hộp thư ngay trên trang.
  const choNoiKhac = (tinhTrang ?? []).reduce(
    (tong, c) => (c.slug === activeSlug ? tong : tong + (c.viec_cho ?? 0)),
    0,
  );

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <SidebarMenuButton
              size="lg"
              data-testid="v2-company-switcher-btn"
              className="data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
            >
              <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
                <Building2 className="size-4" />
              </div>
              <div className="grid flex-1 text-start text-sm leading-tight">
                <span className="truncate font-semibold">{activeCompany.display_name}</span>
                <span className="truncate text-xs text-muted-foreground">
                  {switching
                    ? switchingLabel
                    : formatIndustryTemplateLabel(activeCompany.industry_template)}
                </span>
              </div>
              {choNoiKhac > 0 && !switching ? (
                <span
                  className="ms-auto shrink-0 rounded-full bg-primary px-1.5 text-[11px] font-semibold text-primary-foreground"
                  title={`${choNoiKhac} việc đang chờ anh/chị ở công ty khác`}
                  data-testid="v2-company-cho-noi-khac"
                >
                  {choNoiKhac}
                </span>
              ) : null}
              <ChevronsUpDown className={choNoiKhac > 0 && !switching ? 'size-4' : 'ms-auto size-4'} />
            </SidebarMenuButton>
          </DropdownMenuTrigger>

          <DropdownMenuContent
            className="w-(--radix-dropdown-menu-trigger-width) min-w-60 rounded-lg"
            align="start"
            side={isMobile ? 'bottom' : 'right'}
            sideOffset={4}
          >
            <DropdownMenuLabel className="text-xs text-muted-foreground">
              Các công ty của anh/chị
            </DropdownMenuLabel>

            {workspaces.map((ws) => (
              <DropdownMenuItem
                key={ws.slug}
                onClick={() => {
                  if (ws.slug !== activeSlug) onSwitchCompany(ws.slug);
                }}
                className="gap-2 p-2"
              >
                <div className="flex size-6 items-center justify-center rounded-sm border">
                  <Building2 className="size-3.5 shrink-0" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{ws.display_name}</div>
                  <div className="truncate text-[11px] text-muted-foreground">
                    {dongPhu(ws, theoMa.get(ws.slug))}
                  </div>
                </div>
                {ws.slug !== activeSlug && (theoMa.get(ws.slug)?.viec_cho ?? 0) > 0 ? (
                  <span
                    className="shrink-0 rounded-full bg-primary px-1.5 text-[11px] font-semibold text-primary-foreground"
                    title="Việc đang chờ anh/chị"
                  >
                    {theoMa.get(ws.slug)?.viec_cho}
                  </span>
                ) : null}
                {onPauseCompany && coTheTamDung(theoMa.get(ws.slug), activeSlug) ? (
                  <button
                    type="button"
                    className="shrink-0 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                    title={`Tạm dừng ${ws.display_name}`}
                    aria-label={`Tạm dừng ${ws.display_name}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      onPauseCompany(ws.slug);
                    }}
                  >
                    <Pause className="size-3.5" />
                  </button>
                ) : null}
                {ws.slug === activeSlug ? <Check className="size-4 text-primary" /> : null}
              </DropdownMenuItem>
            ))}

            {onOpenCreateCompany || onOpenOnboarding ? <DropdownMenuSeparator /> : null}

            {onOpenCreateCompany ? (
              <DropdownMenuItem
                onClick={onOpenCreateCompany}
                className="gap-2 p-2"
                data-testid="v2-create-company-menu-item"
              >
                <div className="flex size-6 items-center justify-center rounded-md border bg-background">
                  <Plus className="size-3.5 text-primary" />
                </div>
                <span className="text-xs font-medium">Tạo công ty / thương hiệu mới</span>
              </DropdownMenuItem>
            ) : null}

            {onOpenOnboarding ? (
              <DropdownMenuItem onClick={onOpenOnboarding} className="gap-2 p-2">
                <div className="flex size-6 items-center justify-center rounded-md border bg-background">
                  <Sparkles className="size-3.5 text-primary" />
                </div>
                <span className="text-xs font-medium">Thiết lập Hồ sơ Thương hiệu &amp; Đội hình</span>
              </DropdownMenuItem>
            ) : null}
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
  );
}
