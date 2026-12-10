// typescript ~5.9 / pixel-office/webview-ui/test/portalV2WikiLifecycle.test.tsx / vitest TDD suite for 4-state Wiki Lifecycle
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

export function buildWikiLifecycleContext(
  selectedKnowledgePath = 'wiki/san-pham.md',
): PortalV2Context {
  return {
    v4State: {
      roster_preset: 'modular_v5',
      roster: [
        {
          slug: 'ceo',
          display_name: '01. CEO Điều hành',
          tier: 'core',
          department_name: 'Ban Điều Hành',
          is_department_head: true,
          model: 'opus',
          active: true,
        },
        {
          slug: 'nghien-cuu',
          display_name: '03. Nghiên cứu Thị trường',
          tier: 'core',
          department_name: 'Chiến lược & Nội dung',
          is_department_head: false,
          model: 'opus',
          active: true,
        },
      ],
      trust_roster: [],
      tasks: [],
      decisions: [],
      pending_decisions_count: 0,
      wiki_status: [
        {
          page_name: 'ho-so-doanh-nghiep.md',
          owner_role: 'ceo',
          effective_assignee: 'ceo',
          exists: true,
          approval_status: 'ĐÃ DUYỆT',
          missing_data_count: 0,
          has_substantive_content: true,
          is_living_log: false,
          content_state: 'approved',
        },
        {
          page_name: 'khach-hang.md',
          owner_role: 'nghien-cuu',
          effective_assignee: 'nghien-cuu',
          exists: true,
          approval_status: 'CHƯA DUYỆT',
          missing_data_count: 3,
          has_substantive_content: true,
          is_living_log: false,
          content_state: 'pending_review',
        },
        {
          page_name: 'doi-thu.md',
          owner_role: 'nghien-cuu',
          effective_assignee: 'nghien-cuu',
          exists: true,
          approval_status: 'CHƯA DUYỆT',
          missing_data_count: 5,
          has_substantive_content: false,
          is_living_log: false,
          active_task_code: 'TSK-808',
          content_state: 'drafting',
        },
        {
          page_name: 'san-pham.md',
          owner_role: 'san-pham-dao-tao',
          effective_assignee: 'ceo',
          exists: true,
          approval_status: 'CHƯA DUYỆT',
          missing_data_count: 6,
          has_substantive_content: false,
          is_living_log: false,
          content_state: 'empty_template',
        },
        {
          page_name: 'so-bai-hoc.md',
          owner_role: 'ceo',
          effective_assignee: 'ceo',
          exists: true,
          approval_status: 'CHƯA DUYỆT',
          missing_data_count: 2,
          has_substantive_content: false,
          is_living_log: true,
          content_state: 'living_empty',
        },
      ],
    },
    overview: { ok: true },
    fullRoster: [],
    skillsCatalog: [],
    skillProposals: [],
    selectedKnowledgePath,
    workspaces: [
      {
        slug: 'sim3s',
        display_name: 'Sim3S',
        industry_template: 'ban-hang-online',
        status: 'active',
      },
    ],
    activeCompanySlug: 'sim3s',
    pendingQuestions: [],
    backupStatus: null,
    retrospective: null,
    onRefresh: vi.fn().mockResolvedValue(undefined),
    onNotifyCeoCommand: vi.fn(),
    onNavigateSection: vi.fn(),
    onJumpToAgentDesk: vi.fn(),
    onAnswerQuestion: vi.fn().mockResolvedValue(undefined),
  };
}

describe('Portal v2 — 4-State Enterprise Wiki Lifecycle in KnowledgeBackupPage', () => {
  it('renders distinct tree badges (Đã duyệt, Chờ duyệt, Đang soạn, Chưa soạn, Tự tích lũy) and hides approve button on empty templates', () => {
    const emptyCtx = buildWikiLifecycleContext('wiki/san-pham.md');
    const html = renderToStaticMarkup(<KnowledgeBackupPage ctx={emptyCtx} />);

    // Tree badges distinguish all states accurately
    expect(html).toContain('Đã duyệt');
    expect(html).toContain('Chờ duyệt');
    expect(html).toContain('Đang soạn');
    expect(html).toContain('Chưa soạn');
    expect(html).toContain('Tự tích lũy');

    // Empty template selected (`san-pham.md`) MUST NOT show `Xác nhận thông tin chuẩn` button
    expect(html).not.toContain('Xác nhận thông tin chuẩn');
    expect(html).toContain('soạn trang này');
    expect(html).toContain('Tự điền trực tiếp');
    // Batch Step 4 button shows count of empty core pages
    expect(html).toContain('Giao AI soạn trang trống');
  });

  it('replaces active approve button with static Đã xác nhận chuẩn status + Sửa nội dung when viewing an approved page', () => {
    const approvedCtx = buildWikiLifecycleContext('wiki/ho-so-doanh-nghiep.md');
    const html = renderToStaticMarkup(<KnowledgeBackupPage ctx={approvedCtx} />);

    expect(html).not.toContain('Xác nhận thông tin chuẩn');
    expect(html).toContain('Đã xác nhận chuẩn');
    expect(html).toContain('Sửa nội dung');
  });

  it('shows active Xác nhận thông tin chuẩn + Sửa trực tiếp + Nhờ AI viết lại when viewing a pending_review draft', () => {
    const pendingCtx = buildWikiLifecycleContext('wiki/khach-hang.md');
    const html = renderToStaticMarkup(<KnowledgeBackupPage ctx={pendingCtx} />);

    expect(html).toContain('Xác nhận thông tin chuẩn');
    expect(html).toContain('Sửa trực tiếp');
    expect(html).toContain('Nhờ AI viết lại');
  });

  it('surfaces ONLY pending_review wiki drafts inside ApprovalsPage Cần Bạn Quyết Định while ignoring empty_template, living_empty, drafting, and approved pages', () => {
    const ctx = buildWikiLifecycleContext('wiki/khach-hang.md');
    ctx.onOpenWikiDoc = vi.fn();
    const html = renderToStaticMarkup(<ApprovalsPage ctx={ctx} />);

    // Total count in Cần Bạn Quyết Định includes the 1 pending_review wiki page (`khach-hang.md`)
    expect(html).toContain('Cần anh/chị quyết (1)');
    expect(html).toContain('Sổ tay doanh nghiệp chờ xác nhận (1)');
    expect(html).toContain('Chân dung Khách hàng Mục tiêu');
    expect(html).toContain('Xác nhận chuẩn');
    expect(html).toContain('Mở trang tài liệu');

    // Must NOT list approved (`Hồ sơ Doanh nghiệp`), empty_template (`Danh mục Sản phẩm`), drafting (`Hồ sơ Đối thủ`), or living_empty (`Sổ Bài học`)
    expect(html).not.toContain('Danh mục Sản phẩm &amp; Bảng giá');
    expect(html).not.toContain('Hồ sơ Đối thủ Cạnh tranh');
    expect(html).not.toContain('Sổ Bài học Vận hành Đúc kết');
  });
});
