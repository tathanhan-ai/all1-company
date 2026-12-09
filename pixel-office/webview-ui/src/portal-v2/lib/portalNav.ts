import type { CrmSectionId, CrmThemeMode } from '../../crm/crmTypes.js';

export type PortalPageId =
  | 'overview'
  | 'inbox'
  | 'issues'
  | 'routines'
  | 'goals'
  | 'agents'
  | 'org'
  | 'skills'
  | 'costs'
  | 'activity'
  | 'settings';

export type PortalView =
  | { kind: 'page'; page: PortalPageId }
  | { kind: 'issue'; taskCode: string }
  | { kind: 'agent'; roleSlug: string }
  | { kind: 'project'; taskCode: string };

export const PAGE_TITLES: Record<PortalPageId, string> = {
  overview: 'Tổng quan',
  inbox: 'Hộp thư',
  issues: 'Phiếu việc',
  routines: 'Lịch tự chạy',
  goals: 'Mục tiêu',
  agents: 'Nhân sự AI',
  org: 'Sơ đồ tổ chức',
  skills: 'Kỹ năng',
  costs: 'Chi phí & SePay',
  activity: 'Nhật ký',
  settings: 'Bộ não & Cài đặt',
};

const page = (p: PortalPageId): PortalView => ({ kind: 'page', page: p });

export function viewFromSection(section: CrmSectionId): PortalView {
  switch (section) {
    case 'overview':
    case 'chu':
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
        case 'goals':
          return 'tasks';
        case 'inbox':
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
    case 'project':
      return b.kind === a.kind && a.taskCode === (b as { taskCode: string }).taskCode;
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
        { label: 'Dự án', view: page('issues') },
        { label: codeLabel(view.taskCode, lookup.taskTitle(view.taskCode)) },
      ];
  }
}

export const DESKTOP_MIN_WIDTH = 1024;

export function resolveInitialSection(search: string, width: number): CrmSectionId {
  const params = new URLSearchParams(search.startsWith('?') ? search : `?${search}`);
  if (params.get('ui')?.trim().toLowerCase() === 'v1') return 'overview';
  if (params.has('the')) return 'chu';
  if (width < DESKTOP_MIN_WIDTH) return 'chu';
  return 'overview';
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

export function useDarkFor(section: CrmSectionId, pref: ThemePref): boolean {
  if (section === 'chu') return pref.chosen && pref.theme === 'dark';
  return pref.theme === 'dark';
}
