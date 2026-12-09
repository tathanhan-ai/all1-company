// typescript ~5.9 / pixel-office/webview-ui/test/portalV2BanQuyen.test.ts / vitest
import fs from 'node:fs';
import path from 'node:path';

import { describe, expect, it } from 'vitest';

/** Tệp trong src/portal-v2 chuyển thể từ Paperclip → các đường gốc ui/src/… (mỗi task thêm tệp của mình). */
export const TEP_CHUYEN_THE: Record<string, string[]> = {
  'components/phieu/StatusIcon.tsx': [
    'ui/src/components/StatusIcon.tsx',
    'ui/src/components/StatusGlyph.tsx',
  ],
  'components/phieu/PriorityIcon.tsx': ['ui/src/components/PriorityIcon.tsx'],
  'features/giao-viec/GiaoViecDialog.tsx': ['ui/src/components/NewIssueDialog.tsx'],
  'components/phieu/IssueRow.tsx': ['ui/src/components/IssueRow.tsx'],
  'features/issues/IssuesPage.tsx': ['ui/src/components/IssuesList.tsx'],
  'components/phieu/BangKeoTha.tsx': ['ui/src/components/KanbanBoard.tsx'],
  'lib/phimTat.ts': ['ui/src/lib/keyboardShortcuts.ts'],
  'hooks/usePhimTat.ts': ['ui/src/hooks/useKeyboardShortcuts.ts'],
  'features/issues/BinhLuanTab.tsx': ['ui/src/components/CommentThread.tsx'],
  'features/issues/IssueDetailView.tsx': ['ui/src/pages/IssueDetail.tsx'],
  'features/properties/IssueProperties.tsx': ['ui/src/components/issue-properties/IssueProperties.tsx'],
  'components/phieu/BieuDo14Ngay.tsx': ['ui/src/components/ActivityCharts.tsx'],
  'components/phieu/MetricCard.tsx': ['ui/src/components/MetricCard.tsx'],
  'features/overview/TongQuanPage.tsx': ['ui/src/pages/Dashboard.tsx'],
  'features/agents/AgentsPage.tsx': ['ui/src/pages/Agents.tsx'],
  'features/agents/AgentPage.tsx': ['ui/src/pages/AgentDetail.tsx'],
  'features/org/soDoLayout.ts': ['ui/src/pages/org-chart/layout.ts'],
  'components/org-chart/OrgChartControls.tsx': ['ui/src/components/OrgChartControls.tsx'],
  'features/org/SoDoToChucPage.tsx': ['ui/src/pages/OrgChart.tsx'],
  'features/projects/ProjectsPage.tsx': ['ui/src/pages/Projects.tsx', 'ui/src/components/ProjectsToolbar.tsx'],
  'components/phieu/DongThucThe.tsx': ['ui/src/components/EntityRow.tsx'],
  'components/phieu/TrangThaiRong.tsx': ['ui/src/components/EmptyState.tsx'],
  'components/phieu/NhanTrangThai.tsx': ['ui/src/components/StatusBadge.tsx'],
  'features/projects/ProjectView.tsx': ['ui/src/pages/ProjectDetail.tsx'],
  'features/goals/GoalsPage.tsx': ['ui/src/pages/Goals.tsx'],
  'features/goals/GoalView.tsx': ['ui/src/pages/GoalDetail.tsx'],
  'components/layout/PortalSidebar.tsx': ['ui/src/components/Sidebar.production.tsx'],
  'components/layout/MobileBottomNav.tsx': ['ui/src/components/MobileBottomNav.tsx'],
};

const GOC = path.resolve(__dirname, '../src/portal-v2');
const DAU = 'Chuyển thể từ paperclipai/paperclip';

function docTep(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) return docTep(p);
    return /\.(ts|tsx)$/.test(e.name) ? [p] : [];
  });
}

describe('bản quyền Paperclip', () => {
  it('tep_trong_danh_sach_mo_dau_dung_mau', () => {
    for (const [tep, goc] of Object.entries(TEP_CHUYEN_THE)) {
      const dong = fs.readFileSync(path.join(GOC, tep), 'utf8').split(/\r?\n/);
      const mau = goc.map((g) => `// ${DAU} (MIT) ${g}@e77fbbee`);
      expect(dong.slice(0, mau.length), tep).toEqual(mau);
    }
  });

  it('tep_co_ghi_chu_phai_nam_trong_danh_sach', () => {
    const trongDs = new Set(Object.keys(TEP_CHUYEN_THE));
    for (const p of docTep(GOC)) {
      const tuongDoi = path.relative(GOC, p).split(path.sep).join('/');
      if (fs.readFileSync(p, 'utf8').includes(DAU)) {
        expect(trongDs.has(tuongDoi), tuongDoi).toBe(true);
      }
    }
  });

  it('ghi_chu_ban_quyen_co_pham_vi_moi', () => {
    const notices = fs.readFileSync(path.resolve(__dirname, '../../../THIRD-PARTY-NOTICES.md'), 'utf8');
    expect(notices).toContain('e77fbbee');
    expect(notices).toContain('giao việc kiểu Paperclip');
    expect(notices).toContain('MIT License');
    expect(notices).toContain('Copyright (c) 2025 Paperclip AI');
  });

  it('khong_con_kaneo', () => {
    for (const p of docTep(GOC)) {
      expect(fs.readFileSync(p, 'utf8').toLowerCase().includes('kaneo'), p).toBe(false);
    }
    const notices = fs.readFileSync(path.resolve(__dirname, '../../../THIRD-PARTY-NOTICES.md'), 'utf8');
    expect(notices).not.toContain('usekaneo/kaneo');
  });
});
