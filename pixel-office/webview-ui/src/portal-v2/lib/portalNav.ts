import type { CrmSectionId, CrmThemeMode } from '../../crm/crmTypes.js';

export type PortalPageId =
  | 'overview'
  | 'inbox'
  | 'tuan-nay'
  | 'issues'
  | 'routines'
  | 'videos'
  | 'thu-vien'
  | 'goals'
  | 'projects'
  | 'agents'
  | 'org'
  | 'skills'
  | 'costs'
  | 'activity'
  | 'settings';

export type PortalView =
  | { kind: 'page'; page: PortalPageId }
  | { kind: 'issue'; taskCode: string }
  | { kind: 'agent'; roleSlug: string; the?: 'tro_chuyen' }
  | { kind: 'project'; duAnId: number }
  | { kind: 'goal'; mucTieuId: number };

export const PAGE_TITLES: Record<PortalPageId, string> = {
  overview: 'Tổng quan',
  inbox: 'Hộp thư',
  'tuan-nay': 'Tuần này',
  issues: 'Phiếu việc',
  routines: 'Lịch tự chạy',
  videos: 'Video sắp đăng',
  'thu-vien': 'Nhân vật, sản phẩm',
  goals: 'Mục tiêu',
  projects: 'Dự án',
  agents: 'Nhân sự AI',
  org: 'Đội AI làm việc',
  skills: 'Kỹ năng',
  costs: 'Chi phí',
  activity: 'Nhật ký',
  settings: 'Cài đặt',
};

const page = (p: PortalPageId): PortalView => ({ kind: 'page', page: p });

export function viewFromSection(section: CrmSectionId): PortalView {
  switch (section) {
    case 'overview':
      return page('overview');
    case 'departments':
      return page('org');
    case 'tasks':
      return page('issues');
    case 'approvals':
      return page('inbox');
    case 'reports':
      return page('costs');
    case 'knowledge_sales':
      return page('settings');
  }
}

export function sectionForView(view: PortalView): CrmSectionId {
  switch (view.kind) {
    case 'agent':
      return 'departments';
    case 'issue':
    case 'project':
    case 'goal':
      return 'tasks';
    case 'page':
      switch (view.page) {
        case 'overview':
        case 'activity':
          return 'overview';
        case 'agents':
        case 'org':
        case 'skills':
          return 'departments';
        case 'issues':
        case 'routines':
        case 'videos':
        case 'thu-vien':
        case 'goals':
        case 'projects':
          return 'tasks';
        case 'inbox':
        case 'tuan-nay':
          return 'approvals';
        case 'costs':
          return 'reports';
        case 'settings':
          return 'knowledge_sales';
      }
  }
}

export function sameView(a: PortalView, b: PortalView): boolean {
  if (a.kind !== b.kind) return false;
  switch (a.kind) {
    case 'page':
      return b.kind === 'page' && a.page === b.page;
    case 'issue':
      return b.kind === 'issue' && a.taskCode === b.taskCode;
    case 'project':
      return b.kind === 'project' && a.duAnId === b.duAnId;
    case 'goal':
      return b.kind === 'goal' && a.mucTieuId === b.mucTieuId;
    case 'agent':
      return b.kind === 'agent' && a.roleSlug === b.roleSlug;
  }
}

export interface Crumb {
  label: string;
  view?: PortalView;
}

export interface CrumbLookup {
  taskTitle(code: string): string | undefined;
  roleName(slug: string): string | undefined;
  projectName?(id: number): string | undefined;
  goalName?(id: number): string | undefined;
}

function codeLabel(code: string, title: string | undefined): string {
  return title ? `[${code}] ${title}` : `[${code}]`;
}

export function breadcrumbsFor(view: PortalView, lookup: CrumbLookup): Crumb[] {
  switch (view.kind) {
    case 'page':
      return [{ label: PAGE_TITLES[view.page] }];
    case 'issue':
      return [
        { label: 'Phiếu việc', view: page('issues') },
        { label: codeLabel(view.taskCode, lookup.taskTitle(view.taskCode)) },
      ];
    case 'agent':
      return [
        { label: 'Nhân sự AI', view: page('agents') },
        { label: lookup.roleName(view.roleSlug) ?? view.roleSlug },
      ];
    case 'project':
      return [
        { label: 'Dự án', view: page('projects') },
        { label: lookup.projectName?.(view.duAnId) ?? `Dự án ${view.duAnId}` },
      ];
    case 'goal':
      return [
        { label: 'Mục tiêu', view: page('goals') },
        { label: lookup.goalName?.(view.mucTieuId) ?? `Mục tiêu ${view.mucTieuId}` },
      ];
  }
}

export const DESKTOP_MIN_WIDTH = 1024;

/**
 * Link trong tin nhắn (`?the=`) mở trang nào của bảng điều khiển: `nhan-ai` là trò chuyện với CEO, `ket-qua` là Tuần này,
 * `hop-thu` (tin Telegram báo có việc chờ duyệt) là Hộp thư.
 * `tuan-nay` (tin báo có bài chờ) vào trang đầu như thường: cửa sổ duyệt bài tự bật lên ngay ở đó (xem laLinkBaoBai).
 * Điện thoại và máy tính dùng chung một khung, không có trang riêng cho màn hẹp.
 */
export function viewTuThe(search: string): PortalView | null {
  const the = new URLSearchParams(search).get('the');
  if (the === 'nhan-ai') return { kind: 'agent', roleSlug: 'ceo', the: 'tro_chuyen' };
  if (the === 'hop-thu') return page('inbox');
  return the === 'ket-qua' ? page('tuan-nay') : null;
}

export function laLinkBaoBai(search: string): boolean {
  return new URLSearchParams(search).get('the') === 'tuan-nay';
}

export function resolveInitialSection(search: string): CrmSectionId {
  const params = new URLSearchParams(search);
  if (params.get('ui')?.trim().toLowerCase() === 'v1') return 'overview';
  const view = viewTuThe(search);
  // Trang mở ra khi vào web: sơ đồ Đội AI làm việc, để thấy ngay ai đang chạy (chủ chọn 12/12/2026).
  return sectionForView(view ?? page('org'));
}

export const THEME_KEY = 'vn_v2_theme';
export const THEME_CHOSEN_KEY = 'vn_v2_theme_chon';

export interface ThemePref {
  theme: CrmThemeMode;
  chosen: boolean;
}

/**
 * Lựa chọn Sáng/Tối của người dùng. Có cờ `vn_v2_theme_chon=1` thì giá trị đã lưu là lựa chọn. Không có cờ (phán quyết R8):
 * `dark` vẫn là lựa chọn thật (bản cũ chỉ ghi `dark` khi người dùng bấm), còn `light` bản cũ tự ghi khi mở trang nên bỏ qua.
 */
export function readThemePref(storage: Pick<Storage, 'getItem'> | null): ThemePref {
  try {
    if (storage) {
      const saved = storage.getItem(THEME_KEY);
      if (storage.getItem(THEME_CHOSEN_KEY) === '1') {
        if (saved === 'dark' || saved === 'light') return { theme: saved, chosen: true };
      } else if (saved === 'dark') {
        return { theme: 'dark', chosen: true };
      }
    }
  } catch {
    // storage lỗi: dùng mặc định
  }
  return { theme: 'dark', chosen: false };
}

export function writeThemeChoice(
  storage: Pick<Storage, 'setItem'> | null,
  theme: CrmThemeMode,
): void {
  try {
    storage?.setItem(THEME_KEY, theme);
    storage?.setItem(THEME_CHOSEN_KEY, '1');
  } catch {
    // nuốt lỗi
  }
}
