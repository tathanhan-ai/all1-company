// typescript ~5.9 / pixel-office/webview-ui/test/portalV2AppAndModules.test.tsx / vitest
import type { PhieuDto } from '@v2/api/phieuApi.js';
import { suggestCompanySlug } from '@v2/api/portalApi.js';
import { CreateCompanyForm } from '@v2/components/layout/CreateCompanyModal.js';
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import { FinanceReportsPage } from '@v2/features/finance/FinanceReportsPage.js';
import { IssuesPage } from '@v2/features/issues/IssuesPage.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import { OverviewPage } from '@v2/features/overview/OverviewPage.js';
import { WorkforcePage } from '@v2/features/workforce/WorkforcePage.js';
import {
  PortalV2App,
  type PortalV2Context,
  resolvePortalVersion,
} from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function createMockPortalContext(): PortalV2Context {
  const roster = [
    {
      slug: 'ceo',
      display_name: '01. CEO / Điều Hành',
      department_name: 'Ban Điều Hành',
      is_department_head: true,
      tier: 'core',
      model: 'opus',
      active: true,
      default_skills: ['dieu-phoi-bang-viec'],
      visual_profile: { seat_uid: 'seat-staff-01' },
    },
    {
      slug: 'content',
      display_name: '04. Content & Đa Kênh',
      department_name: 'Chiến lược & Nội dung',
      is_department_head: false,
      tier: 'core',
      model: 'sonnet',
      active: true,
      default_skills: ['bai-dang-mang-xa-hoi'],
      visual_profile: { seat_uid: 'seat-staff-03' },
    },
    {
      slug: 'tiktok-ads',
      display_name: '10. TikTok Ads',
      department_name: 'Quảng cáo & Số liệu',
      is_department_head: false,
      tier: 'module',
      model: 'sonnet',
      active: false,
      default_skills: ['ke-hoach-quang-cao-tiktok'],
      visual_profile: { seat_uid: 'seat-module-13' },
    },
  ];

  return {
    v4State: {
      roster_preset: 'modular_v5',
      roster: roster.filter((r) => r.active),
      trust_roster: [
        {
          agent_slug: 'ceo',
          display_name: '01. CEO / Điều Hành',
          block_name: 'Ban Điều Hành',
          trust_level: 5,
          trust_label: 'Lv.5 · Tự trị',
          consecutive_pass_streak: 15,
          clean_days_streak: 12,
          total_done_tasks: 28,
          total_demotions: 0,
          peer_reviewer: 'ceo',
        },
        {
          agent_slug: 'content',
          display_name: '04. Content & Đa Kênh',
          block_name: 'Chiến lược & Nội dung',
          trust_level: 3,
          trust_label: 'Lv.3 · Ổn định',
          consecutive_pass_streak: 6,
          clean_days_streak: 5,
          total_done_tasks: 14,
          total_demotions: 0,
          peer_reviewer: 'leader',
        },
      ],
      tasks: [
        {
          task_code: 'TSK-201',
          goal_title: 'Chiến dịch Tết',
          title: 'Viết chuỗi bài mở bán Hộp Quà Tết Trà Việt',
          assignee_slug: 'content',
          assignee_name: '04. Content & Đa Kênh',
          reviewer_slug: 'ceo',
          status: 'in_progress',
          review_score: 9,
          requires_ceo_approval: 0,
        },
      ],
      decisions: [
        {
          id: 'DEC-261202-88',
          department: 'CONTENT',
          proposal: 'Xin xuất bản bài mở bán gói doanh nghiệp 4.900.000đ',
          state: 'pending',
        },
      ],
      pending_decisions_count: 1,
      daily_21h_report: {
        sections: { tom_tat: ['Hoàn thành 4/5 đầu việc trong ngày'] },
        formatted_text: 'Hoàn thành 4/5 đầu việc trong ngày, 0 sự cố rò rỉ PII.',
      },
      finance_roi: {
        verified_paid_orders: 5,
        net_revenue_vnd: 24_500_000,
        total_cost_vnd: 5_600_000,
        net_profit_vnd: 18_900_000,
        aov_vnd: 4_900_000,
        cpa_ads_vnd: 350_000,
        monthly_roi_pct: 338,
        per_bot_roi: [],
      },
      wiki_status: [
        {
          page_name: 'ho-so-doanh-nghiep.md',
          owner_role: 'ceo',
          exists: true,
          approval_status: 'VERIFIED',
          missing_data_count: 0,
        },
      ],
      model_eval_recommendations: [
        {
          agent_slug: 'content',
          skill_name: 'bai-dang-mang-xa-hoi',
          current_model: 'sonnet',
          recommended_model: 'sonnet',
          action: 'keep',
          sample_size: 12,
          reason: 'Đạt ngưỡng chất lượng ổn định với chi phí tối ưu',
        },
      ],
      inbox_playbook: [
        {
          code: 'OBJ-GIA',
          customer_says: 'Sao giá cao hơn bên khác vậy shop?',
          hidden_meaning: 'Chưa thấy rõ giá trị bảo hành & hậu mãi',
          reply_template: 'Dạ gói bên em đã kèm bảo hành 12 tháng và đội ngũ trực riêng ạ.',
        },
      ],
    },
    overview: {
      ok: true,
      stats: { active_memories: 18, superseded_memories: 3, neural_vec_enabled: true },
      handoffs: [
        {
          department: 'content',
          working_on: 'Biên tập 5 kịch bản Reels Tết',
          next_steps: 'Trình chấm chéo >= 8/10',
          updated_at: '2026-12-02T07:00:00Z',
        },
      ],
    },
    fullRoster: roster,
    skillsCatalog: [
      {
        slug: 'bai-dang-mang-xa-hoi',
        name: 'bai-dang-mang-xa-hoi',
        description: 'Viết bài đăng mạng xã hội chống văn mẫu AI',
        customized: true,
        source: 'workspace',
      },
    ],
    workspaces: [
      {
        slug: 'tra-viet',
        display_name: 'Công Ty Trà Việt',
        industry_template: 'an-uong',
        status: 'active',
      },
    ],
    activeCompanySlug: 'tra-viet',
    pendingQuestions: [
      {
        question_id: 'Q-LIVE-1',
        session_id: 'sess-live',
        role_slug: 'content',
        role_title: '04. Content & Đa Kênh',
        status: 'pending',
        questions: [
          {
            header: 'Ưu đãi mở bán',
            question: 'Tặng kèm hộp trà dùng thử hay miễn phí vận chuyển?',
            options: [
              { label: 'Tặng hộp trà dùng thử 50g', description: 'Tăng tỷ lệ mua lại lần 2' },
              { label: 'Miễn phí vận chuyển toàn quốc', description: 'Dễ chốt đơn lẻ ngay' },
            ],
          },
        ],
      },
    ],
    backupStatus: {
      ok: true,
      company_slug: 'tra-viet',
      hub_url: 'https://backup.vanphongai.vn/v1/upload',
      hub_configured: true,
      token_configured: true,
      token_masked: 'vp_***99',
      snapshots: [
        {
          snapshot_id: 'snap-20261202',
          company_slug: 'tra-viet',
          bundle_filename: 'tra-viet-snap-20261202.zip',
          bundle_sha256: 'abc123456789',
          size_bytes: 245760,
          sync_status: 'synced',
          created_at: '2026-12-02T06:00:00Z',
        },
      ],
    },
    retrospective: {
      ok: true,
      company_slug: 'tra-viet',
      display_name: 'Công Ty Trà Việt',
      industry_template: 'an-uong',
      schema_version: '5.0.0',
      skill_bottlenecks: [],
      top_peer_review_fixes: [{ fix_text: 'Đưa giá niêm yết lên 3 dòng đầu', count: 4 }],
      coaching_lessons: [],
      coaching_candidates: [],
      trust_demotions: [],
      customized_skills: ['bai-dang-mang-xa-hoi'],
      report_markdown: '# Hồ sơ cải tiến luồng vận hành Trà Việt',
    },
    onRefresh: vi.fn().mockResolvedValue(undefined),
    onNotifyCeoCommand: vi.fn(),
    onNavigateSection: vi.fn(),
    onJumpToAgentDesk: vi.fn(),
    onAnswerQuestion: vi.fn().mockResolvedValue(undefined),
  };
}

describe('PortalV2App & 6 Enterprise AI-Workforce Modules', () => {
  it('resolves v2 by default and preserves v1 via ?ui=v1 query switch', () => {
    expect(resolvePortalVersion('')).toBe('v2');
    expect(resolvePortalVersion('?token=abc')).toBe('v2');
    expect(resolvePortalVersion('?token=abc&ui=v1')).toBe('v1');
  });

  it('renders all 6 enterprise modules cleanly with zero human timekeeping/payroll', () => {
    const ctx = createMockPortalContext();

    const overviewHtml = renderToStaticMarkup(<OverviewPage ctx={ctx} />);
    expect(overviewHtml).toContain('Biên tập 5 kịch bản Reels Tết');
    expect(overviewHtml).toContain('24.500.000');

    const workforceHtml = renderToStaticMarkup(<WorkforcePage ctx={ctx} />);
    expect(workforceHtml).toContain('01. CEO / Điều Hành');
    expect(workforceHtml).toContain('Ban Điều Hành');
    expect(workforceHtml).not.toContain('Chấm công');

    const tasksHtml = renderToStaticMarkup(
      <IssuesPage
        phieu={[
          {
            ma: 'TSK-201',
            tieu_de: 'Biên tập kịch bản',
            trang_thai: 'in_progress',
            uu_tien: 'medium',
            ten_nguoi_nhan: 'Content',
            nguoi_nhan: 'content',
            du_an_id: null,
            cap_nhat_luc: null,
            buoc_con: null,
            bi_tra_ve: false,
            dang_chay: false,
          } as unknown as PhieuDto,
        ]}
        trang='co'
        duAn={[]}
        coBai={new Map()}
        soBaiChoDuyet={0}
        onOpenIssue={vi.fn()}
        onNewIssue={vi.fn()}
        onMoTuanNay={vi.fn()}
      />,
    );
    expect(tasksHtml).toContain('TSK-201');
    expect(tasksHtml).toContain('Giao việc mới');

    const approvalsHtml = renderToStaticMarkup(<ApprovalsPage ctx={ctx} />);
    expect(approvalsHtml).toContain('Tặng kèm hộp trà dùng thử hay miễn phí vận chuyển?');
    expect(approvalsHtml).toContain('DEC-261202-88');

    const financeHtml = renderToStaticMarkup(<FinanceReportsPage ctx={ctx} />);
    expect(financeHtml).toContain('338%');
    expect(financeHtml).toContain('VietQR');

    const kbHtml = renderToStaticMarkup(<KnowledgeBackupPage ctx={ctx} />);
    expect(kbHtml).toContain('Hồ sơ Doanh nghiệp');
    expect(kbHtml).toContain('Bản dễ đọc');
    expect(kbHtml).toContain('Sao Lưu Dữ Liệu (1)');
  });

  it('renders PortalV2App shell with spatial switchers and suppresses WS-resolved questions', () => {
    const html = renderToStaticMarkup(
      <PortalV2App
        activeSection="overview"
        viewLayout="crm_pip"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
        wsPendingQuestions={[
          {
            question_id: 'Q-DONE',
            session_id: 's1',
            role_slug: 'ceo',
            role_title: 'CEO',
            status: 'pending',
            questions: [{ question: 'Câu hỏi cũ đã trả lời?', options: [{ label: 'A' }] }],
          },
        ]}
        wsResolvedQuestionIds={new Set(['Q-DONE'])}
      />,
    );
    expect(html).toContain('Cửa sổ nhỏ 2D/3D');
    expect(html).toContain('v2-mobile-bottom-nav');
    expect(html).toContain('Nhân sự');
    expect(html).toContain('Hộp thư');
    expect(html).not.toContain('Câu hỏi cũ đã trả lời?');
  });

  it('auto-derives Vietnamese slugs and renders CreateCompanyForm for zero-CLI workspace setup', () => {
    expect(suggestCompanySlug('Mỹ Phẩm Xanh')).toBe('my-pham-xanh');
    expect(suggestCompanySlug('Nha Khoa Đông Á — Quận 1')).toBe('nha-khoa-dong-a-quan-1');

    const modalHtml = renderToStaticMarkup(
      <CreateCompanyForm onClose={vi.fn()} onCreated={vi.fn()} />,
    );
    expect(modalHtml).toContain('Tạo Không Gian Công Ty Mới');
    expect(modalHtml).toContain('Tên thương hiệu');
    expect(modalHtml).toContain('Bán hàng online / TMĐT');
    expect(modalHtml).toContain('Phần mềm &amp; Sản phẩm số');
    expect(modalHtml).toContain('Tạo &amp; Mở văn phòng mới');
  });
});
