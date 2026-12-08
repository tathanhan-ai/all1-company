import {
  breadcrumbsFor,
  readThemePref,
  resolveInitialSection,
  sectionForView,
  useDarkFor,
  viewFromSection,
} from '@v2/lib/portalNav.js';
import { describe, expect, it } from 'vitest';

import type { CrmSectionId } from '../src/crm/crmTypes.js';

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
