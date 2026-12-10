// typescript ~5.9 / pixel-office/webview-ui/test/portalV2CoreComponents.test.tsx / vitest
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { RedLaneApprovalCard } from '@v2/components/decisions/RedLaneApprovalCard.js';
import {
  buildFileTree,
  parseFrontmatter,
  WorkspaceFileTree,
} from '@v2/components/file-tree/WorkspaceFileTree.js';
import { CompanySwitcher } from '@v2/components/layout/CompanySwitcher.js';
import { OrgChartCanvas } from '@v2/components/org-chart/OrgChartCanvas.js';
import {
  buildOrgTreeFromRoster,
  DEFAULT_ORG_GEOMETRY,
  flattenLayout,
  layoutOrganization,
  routeReportingEdges,
} from '@v2/components/org-chart/orgChartLayout.js';
import {
  buildPaginationTokens,
  PaginationBar,
} from '@v2/components/ui/pagination-bar.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

describe('Portal v2 extracted MIT components (shadcn-admin + paperclip + kaneo)', () => {
  it('computes non-overlapping OrgChart tree & connector edges for 6 departments without human attendance fields', () => {
    const roster = [
      {
        slug: 'ceo',
        display_name: '01. CEO / Điều Hành',
        department_name: 'Ban Điều Hành',
        is_department_head: true,
        tier: 'core',
        model: 'opus',
        active: true,
        visual_profile: { seat_uid: 'seat-staff-01' },
      },
      {
        slug: 'leader',
        display_name: '02. Trưởng Phòng Chiến Lược',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: true,
        tier: 'core',
        model: 'opus',
        active: true,
        visual_profile: { seat_uid: 'seat-staff-02' },
      },
      {
        slug: 'content',
        display_name: '04. Content & Đa Kênh',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: false,
        tier: 'core',
        model: 'sonnet',
        active: true,
        visual_profile: { seat_uid: 'seat-staff-03' },
      },
    ];
    const trust = [
      {
        agent_slug: 'ceo',
        display_name: '01. CEO / Điều Hành',
        block_name: 'Ban Điều Hành',
        trust_level: 5,
        trust_label: 'Lv.5 · Tự trị',
        consecutive_pass_streak: 12,
        clean_days_streak: 10,
        total_done_tasks: 20,
        total_demotions: 0,
        peer_reviewer: 'ceo',
      },
    ];
    const roots = buildOrgTreeFromRoster(roster, trust, []);
    expect(roots.length).toBeGreaterThan(0);

    const layout = layoutOrganization(roots, { width: 1280, height: 720 }, DEFAULT_ORG_GEOMETRY);
    expect(layout.roots.length).toBeGreaterThan(0);
    const edges = routeReportingEdges(layout.roots, DEFAULT_ORG_GEOMETRY.gap);
    expect(edges.length).toBeGreaterThan(0);
    expect(edges[0].path).toContain('M ');

    const html = renderToStaticMarkup(
      <OrgChartCanvas
        roster={[
          ...roster,
          {
            slug: 'facebook-ads',
            display_name: '09. Quảng Cáo Facebook',
            department_name: 'Quảng cáo & Số liệu',
            is_department_head: true,
            tier: 'module',
            model: 'sonnet',
            active: false,
            visual_profile: { seat_uid: 'seat-module-12' },
          },
        ]}
        trustRoster={trust}
        tasks={[]}
        defaultShowStandby
        onJumpToDesk={vi.fn()}
        onToggleRole={vi.fn()}
      />,
    );
    // Bấm vào ô nhân sự đang bật mở trò chuyện: ô có dấu để canvas nhận ra, vai đang tắt thì không.
    const coChat = renderToStaticMarkup(
      <OrgChartCanvas roster={roster} trustRoster={trust} tasks={[]} onOpenChat={vi.fn()} onToggleRole={vi.fn()} />,
    );
    expect(coChat).toContain('data-org-chat-slug="ceo"');
    expect(coChat).toContain('Bấm để nhắn');
    const khongChat = renderToStaticMarkup(
      <OrgChartCanvas roster={roster} trustRoster={trust} tasks={[]} onToggleRole={vi.fn()} />,
    );
    expect(khongChat).not.toContain('data-org-chat-slug');
    const fourMemberRoster = [
      ...roster,
      {
        slug: 'research',
        display_name: '03. Nghiên Cứu Thị Trường',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: false,
        tier: 'core',
        model: 'opus',
        active: true,
      },
      {
        slug: 'social-care',
        display_name: '06. Chăm Sóc Mạng Xã Hội',
        department_name: 'Chiến lược & Nội dung',
        is_department_head: false,
        tier: 'core',
        model: 'haiku',
        active: true,
      },
    ];
    const multiRowRoots = buildOrgTreeFromRoster(fourMemberRoster, trust, []);
    const multiRowLayout = layoutOrganization(
      multiRowRoots,
      { width: 1280, height: 760 },
      DEFAULT_ORG_GEOMETRY,
    );
    const nodes = flattenLayout(multiRowLayout.roots);
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i];
        const b = nodes[j];
        const overlapsWithClearance =
          a.x < b.x + b.width + 24 &&
          a.x + a.width + 24 > b.x &&
          a.y < b.y + b.height + 24 &&
          a.y + a.height + 24 > b.y;
        expect(overlapsWithClearance).toBe(false);
      }
    }

    expect(html).not.toContain('truncate');
    expect(html).toContain('01. CEO / Điều Hành');
    expect(html).toContain('02. Trưởng Phòng Chiến Lược');
    expect(html).toContain('04. Content &amp; Đa Kênh');
    expect(html).toContain('09. Quảng Cáo Facebook');
    expect(html).toContain('Quảng cáo &amp; Số liệu');
    expect(html).not.toContain('Chấm công');
    expect(html).not.toContain('Bảng lương');
  });

  it('renders Paperclip DecisionResolverCard (Claude Cowork AskUserQuestion) and RedLaneApprovalCard', () => {
    const qHtml = renderToStaticMarkup(
      <DecisionResolverCard
        batch={{
          question_id: 'Q-900',
          session_id: 'sess-1',
          role_slug: 'content',
          role_title: '04. Content & Đa Kênh',
          status: 'pending',
          questions: [
            {
              header: 'Giọng văn mở bán',
              question: 'Chọn hướng tiêu đề cho chiến dịch Tết?',
              multiSelect: false,
              options: [
                { label: 'Đi thẳng con số tiết kiệm', description: 'Tăng tỷ lệ đọc 3 giây đầu' },
                { label: 'Kể chuyện khách hàng thật', description: 'Tăng tin cậy dài hạn' },
              ],
            },
          ],
        }}
        onSubmit={vi.fn()}
        onDelegateToClaude={vi.fn()}
      />,
    );
    expect(qHtml).toContain('Chọn hướng tiêu đề cho chiến dịch Tết?');
    expect(qHtml).toContain('Đi thẳng con số tiết kiệm');
    expect(qHtml).toContain('Giao quyền Claude tự quyết');

    const decHtml = renderToStaticMarkup(
      <RedLaneApprovalCard
        decision={{
          id: 'DEC-261202-09',
          department: 'ADS',
          proposal: 'Xin bật ngân sách thử nghiệm 2.000.000đ',
          state: 'pending',
        }}
        onApprove={vi.fn()}
        onReject={vi.fn()}
      />,
    );
    expect(decHtml).toContain('DEC-261202-09');
    expect(decHtml).toContain('Xin bật ngân sách thử nghiệm 2.000.000đ');
  });

  it('builds Paperclip WorkspaceFileTree and renders shadcn-admin CompanySwitcher inside SidebarProvider', () => {
    const nodes = buildFileTree({
      'wiki/ho-so-doanh-nghiep.md': true,
      '.claude/skills/bai-dang-mang-xa-hoi/SKILL.md': true,
      'HO-SO-CAI-TIEN-LUONG.md': true,
    });
    expect(nodes.length).toBe(3);

    const parsed = parseFrontmatter(
      '---\nname: bai-dang\ndescription: Chống văn mẫu\n---\n# Nội dung',
    );
    expect(parsed?.data.name).toBe('bai-dang');

    const treeHtml = renderToStaticMarkup(
      <WorkspaceFileTree
        nodes={nodes}
        selectedFile="wiki/ho-so-doanh-nghiep.md"
        expandedDirs={new Set(['wiki', '.claude', '.claude/skills'])}
        onToggleDir={vi.fn()}
        onSelectFile={vi.fn()}
        fileBadges={{
          'wiki/ho-so-doanh-nghiep.md': { label: 'VERIFIED', status: 'ok' },
        }}
      />,
    );
    expect(treeHtml).toContain('ho-so-doanh-nghiep.md');
    expect(treeHtml).toContain('VERIFIED');

    const switcherHtml = renderToStaticMarkup(
      <SidebarProvider>
        <CompanySwitcher
          workspaces={[
            {
              slug: 'tra-viet',
              display_name: 'Công Ty Trà Việt',
              industry_template: 'an-uong',
              status: 'active',
            },
          ]}
          activeSlug="tra-viet"
          onSwitchCompany={vi.fn()}
        />
      </SidebarProvider>,
    );
    expect(switcherHtml).toContain('Công Ty Trà Việt');
  });

  it('computes ellipsis pagination tokens and renders the pagination bar', () => {
    expect(buildPaginationTokens(1, 5)).toEqual([1, 2, 3, 4, 5]);
    expect(buildPaginationTokens(1, 10)).toEqual([1, 2, 'ellipsis-right', 10]);
    expect(buildPaginationTokens(5, 10)).toEqual([
      1,
      'ellipsis-left',
      4,
      5,
      6,
      'ellipsis-right',
      10,
    ]);
    expect(buildPaginationTokens(10, 10)).toEqual([1, 'ellipsis-left', 9, 10]);

    const barHtml = renderToStaticMarkup(
      <PaginationBar
        page={2}
        totalPages={6}
        totalItems={65}
        rangeStart={13}
        rangeEnd={24}
        pageSize={12}
        pageSizeOptions={[12, 24, 48]}
        unitLabel="kỹ năng"
        testId="skills-catalog-pagination"
        onPageChange={vi.fn()}
        onPageSizeChange={vi.fn()}
      />,
    );
    expect(barHtml).toContain('data-testid="skills-catalog-pagination"');
    expect(barHtml).toContain('13–24');
    expect(barHtml).toContain('65');
    expect(barHtml).toContain('kỹ năng');
  });
});
