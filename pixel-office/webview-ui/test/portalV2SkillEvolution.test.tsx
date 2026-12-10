// typescript ~5.9 / pixel-office/webview-ui/test/portalV2SkillEvolution.test.tsx / vitest
import {
  createSkillProposalApi,
  fetchSkillDetailApi,
  fetchSkillProposalsApi,
  resolveSkillProposalApi,
  rollbackSkillOverlayApi,
  type SkillCatalogItem,
  type SkillDetailPayload,
  type SkillOverlayProposalItem,
} from '@v2/api/portalApi.js';
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import {
  filterSkillsCatalog,
  WorkforcePage,
} from '@v2/features/workforce/WorkforcePage.js';
import {
  type PortalV2Context,
  resolveChoreographyPulseSlug,
} from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function makeMockCtx(overrides: Partial<PortalV2Context> = {}): PortalV2Context {
  const skillsCatalog: SkillCatalogItem[] = [
    {
      slug: 'bai-dang-mang-xa-hoi',
      name: 'bai-dang-mang-xa-hoi',
      description: 'Viết bài đăng mạng xã hội đúng giọng thương hiệu',
      customized: true,
      has_overlay: true,
      base_modified: false,
      overlay_version: 2,
      reviews_count: 12,
      pass_rate_pct: 92,
      avg_score: 9.1,
      weakest_axis: 'Dùng được ngay',
      golden_count: 2,
      last_used_at: '2026-12-02T10:00:00+00:00',
      days_since_used: 1,
      is_stale_30d: false,
      source: 'workspace',
    },
    {
      slug: 'kich-ban-tu-van-chot-don',
      name: 'kich-ban-tu-van-chot-don',
      description: 'Kịch bản tư vấn giải đáp băn khoăn khách hàng',
      customized: false,
      has_overlay: false,
      base_modified: false,
      overlay_version: 0,
      reviews_count: 6,
      pass_rate_pct: 66.7,
      avg_score: 7.2,
      weakest_axis: 'Đúng dữ kiện',
      golden_count: 0,
      last_used_at: '2026-10-20T10:00:00+00:00',
      days_since_used: 44,
      is_stale_30d: true,
      source: 'workspace',
    },
  ];

  const proposals: SkillOverlayProposalItem[] = [
    {
      id: 1,
      proposal_code: 'SKP-261203-001',
      skill_slug: 'bai-dang-mang-xa-hoi',
      agent_slug: 'content',
      trigger_source: 'gold_disagreement',
      root_cause_type: 'checklist_gap',
      target_section: 'extra_checks',
      axis_label: 'Đúng dữ kiện',
      summary_title: 'Bổ sung tiêu chí kiểm [Đúng dữ kiện] cho bai-dang-mang-xa-hoi',
      proposed_bullet: '[Đúng dữ kiện] Kiểm tra khu vực giao hàng khớp trang sản phẩm',
      reason_evidence: 'Chủ yêu cầu sửa ở phiếu 261203-10 dù chấm chéo đạt 9/10',
      source_task_codes: ['261203-10'],
      before_markdown: '',
      after_markdown:
        '# Chuẩn riêng công ty — `bai-dang-mang-xa-hoi`\n- [Đúng dữ kiện] Kiểm tra khu vực giao hàng khớp trang sản phẩm',
      occurrences: 2,
      status: 'pending',
      decision_id: 'RED-SKILL-001',
      created_at: '2026-12-03T07:00:00+00:00',
      updated_at: '2026-12-03T07:00:00+00:00',
    },
  ];

  return {
    v4State: {
      roster_preset: 'modular_v5',
      roster: [],
      trust_roster: [],
      tasks: [],
      decisions: [
        {
          id: 'RED-SKILL-001',
          department: 'content',
          proposal: 'Tinh chỉnh kỹ năng bai-dang-mang-xa-hoi (rieng-cong-ty.md)',
          state: 'pending',
        },
      ],
      pending_decisions_count: 1,
      wiki_status: [
        {
          page_name: 'san-pham.md',
          owner_role: 'ceo',
          exists: true,
          approval_status: 'VERIFIED',
          missing_data_count: 0,
        },
      ],
    },
    overview: null,
    fullRoster: [],
    skillsCatalog,
    skillProposals: proposals,
    selectedKnowledgePath: null,
    workspaces: [],
    activeCompanySlug: 'tra-viet',
    pendingQuestions: [],
    backupStatus: null,
    retrospective: null,
    onRefresh: async () => undefined,
    onNotifyCeoCommand: () => undefined,
    onNavigateSection: () => undefined,
    onOpenSkillDoc: () => undefined,
    onJumpToAgentDesk: () => undefined,
    onAnswerQuestion: async () => undefined,
    ...overrides,
  };
}

describe('Portal v2 — Company Skill Overlay & Governed Evolution', () => {
  it('normalizes NFC and calls exact FastAPI v4 skill evolution endpoints', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.startsWith('/api/v4/skills/proposals') && (!init || init.method === 'GET')) {
        return new Response(
          JSON.stringify({ ok: true, pending_count: 1, proposals: [{ proposal_code: 'SKP-1' }] }),
          { status: 200 },
        );
      }
      if (url === '/api/v4/skills/proposals' && init?.method === 'POST') {
        return new Response(
          JSON.stringify({
            ok: false,
            route: 'wiki_fact_redirect',
            suggested_wiki_page: 'wiki/san-pham.md',
            message: 'Giá bán là dữ kiện theo đợt',
          }),
          { status: 200 },
        );
      }
      if (url === '/api/v4/skills/proposals/SKP-1/verdict' && init?.method === 'POST') {
        return new Response(JSON.stringify({ ok: true, status: 'applied', version_no: 1 }), {
          status: 200,
        });
      }
      if (url === '/api/v4/skills/bai-dang-mang-xa-hoi' && init?.method === 'GET') {
        return new Response(
          JSON.stringify({
            ok: true,
            slug: 'bai-dang-mang-xa-hoi',
            name: 'bai-dang-mang-xa-hoi',
            description: 'Viết bài MXH',
            has_overlay: true,
            base_modified: false,
            overlay_version: 1,
            can_rollback: true,
            skill_markdown: '# Quy trình 10 mục',
            overlay_markdown: '# Chuẩn riêng công ty',
            golden_examples: [],
            ledger_history: [],
            pending_proposals: [],
          }),
          { status: 200 },
        );
      }
      if (url === '/api/v4/skills/bai-dang-mang-xa-hoi/rollback' && init?.method === 'POST') {
        return new Response(
          JSON.stringify({ ok: true, restored_has_overlay: false, overlay_markdown: '' }),
          { status: 200 },
        );
      }
      return new Response('{}', { status: 404 });
    }) as unknown as typeof fetch;

    const list = await fetchSkillProposalsApi('pending', fetchMock);
    expect(list).toHaveLength(1);

    const nfdBullet = 'Gia\u0301 hô\u0323p tra\u0300 499k';
    const created = await createSkillProposalApi(
      { skill_slug: 'bai-dang-mang-xa-hoi', proposed_bullet: nfdBullet },
      fetchMock,
    );
    expect(created.data.route).toBe('wiki_fact_redirect');
    expect(created.data.suggested_wiki_page).toBe('wiki/san-pham.md');

    const postCall = (fetchMock as unknown as ReturnType<typeof vi.fn>).mock.calls.find(
      (c) => c[0] === '/api/v4/skills/proposals' && c[1]?.method === 'POST',
    );
    expect(JSON.parse(String(postCall?.[1]?.body)).proposed_bullet).toBe(
      nfdBullet.normalize('NFC'),
    );

    const verdict = await resolveSkillProposalApi('SKP-1', 'approve', 'Đồng ý', fetchMock);
    expect(verdict.data.status).toBe('applied');

    const detail = await fetchSkillDetailApi('bai-dang-mang-xa-hoi', fetchMock);
    expect(detail?.skill_markdown).toContain('# Quy trình 10 mục');

    const rb = await rollbackSkillOverlayApi('bai-dang-mang-xa-hoi', fetchMock);
    expect(rb.data.restored_has_overlay).toBe(false);
  });

  it('renders Before -> After skill evolution cards in ApprovalsPage without duplicating RED-SKILL-* in section 2', () => {
    const html = renderToStaticMarkup(<ApprovalsPage ctx={makeMockCtx()} />);
    expect(html).toContain('Đề xuất chỉnh kỹ năng (1)');
    expect(html).toContain('Đề xuất chi tiền và đăng bài chờ duyệt (0)');
    expect(html).toContain('Cần anh/chị quyết (1)');
    expect(html).toContain('SKP-261203-001');
    expect(html).toContain('Trước khi chỉnh');
    expect(html).toContain('Sau khi thêm chuẩn riêng');
    expect(html).toContain('Kiểm tra khu vực giao hàng khớp trang sản phẩm');
    expect(html).toContain('Duyệt áp dụng cho công ty');
    expect(html).toContain('Bỏ qua đề xuất này');
  });

  it('renders operational health badges and filters skills accurately in WorkforcePage', () => {
    const ctx = makeMockCtx();
    expect(filterSkillsCatalog(ctx.skillsCatalog, '', 'overlay')).toHaveLength(1);
    expect(filterSkillsCatalog(ctx.skillsCatalog, '', 'needs_attention')).toHaveLength(1);
    expect(filterSkillsCatalog(ctx.skillsCatalog, '', 'all')).toHaveLength(2);

    const html = renderToStaticMarkup(
      <WorkforcePage ctx={ctx} defaultTab="modules_skills" />,
    );
    expect(html).toContain('Chuẩn riêng công ty (v2)');
    expect(html).toContain('Đạt 92%');
    expect(html).toContain('Ví dụ Vàng 2/2');
    expect(html).toContain('30 ngày chưa dùng');
    expect(html).toContain('Xem &amp; Tinh chỉnh');
  });

  it('renders full SKILL.md, rieng-cong-ty.md overlay, and 1-Click Rollback in KnowledgeBackupPage', () => {
    const mockDetail: SkillDetailPayload = {
      ok: true,
      slug: 'bai-dang-mang-xa-hoi',
      name: 'bai-dang-mang-xa-hoi',
      description: 'Viết bài MXH',
      has_overlay: true,
      base_modified: false,
      overlay_version: 2,
      can_rollback: true,
      skill_markdown: '# Bài đăng mạng xã hội\n\n## Các bước\n1. Đọc hồ sơ thương hiệu.',
      overlay_markdown:
        '# Chuẩn riêng công ty — `bai-dang-mang-xa-hoi`\n- [2026-12-03] Luôn xưng Tụi mình.',
      golden_examples: [
        {
          task_code: '261203-11',
          total_score: 10,
          excerpt_markdown: 'Ấm trà Ô Long thanh vị buổi sáng.',
        },
      ],
      ledger_history: [
        {
          id: 2,
          version_no: 2,
          action_type: 'apply_proposal',
          proposal_code: 'SKP-261203-001',
          actor_name: 'CEO',
          summary_note: 'Bổ sung xưng hô Tụi mình',
          created_at: '2026-12-03T07:10:00+00:00',
        },
      ],
      pending_proposals: [],
    };

    const html = renderToStaticMarkup(
      <KnowledgeBackupPage
        ctx={makeMockCtx({
          selectedKnowledgePath: '.claude/skills/bai-dang-mang-xa-hoi/SKILL.md',
        })}
        initialSkillDetail={mockDetail}
      />,
    );
    expect(html).toContain('Chuẩn riêng công ty (v2)');
    expect(html).toContain('Luôn xưng Tụi mình');
    expect(html).toContain('Khôi phục bản trước');
    expect(html).toContain('Thêm lưu ý riêng cho kỹ năng này');
  });

  it('extracts specialist flow target slugs from live Claude Desktop vnChoreography events', () => {
    expect(
      resolveChoreographyPulseSlug({
        seq: 1,
        eventType: 'handoff_walk',
        fromSlug: 'leader',
        toSlug: 'content',
      }),
    ).toBe('content');
    expect(
      resolveChoreographyPulseSlug({
        seq: 2,
        eventType: 'subagent_active',
        fromSlug: 'nghien-cuu',
        toSlug: null,
      }),
    ).toBe('nghien-cuu');
    expect(
      resolveChoreographyPulseSlug({
        seq: 3,
        eventType: 'ceo_red_lane_alert',
        fromSlug: 'ceo',
        toSlug: null,
      }),
    ).toBeNull();
  });

  it('renders wiki/ho-so-doanh-nghiep.md as a clean Executive Document without raw Markdown noise', () => {
    const sampleHoSo = `# Hồ sơ doanh nghiệp

- Chủ trang (\`owner_role\`): \`ceo\` (CEO / Điều Hành)
- Trạng thái: CHƯA DUYỆT
- Cập nhật: chưa có dữ liệu

Trang này dài tối đa một trang. Chi tiết nằm ở các trang riêng trong \`wiki/\`.

## 1. Doanh nghiệp

- Tên thương hiệu: Trà Việt Cổ Thụ
- Bán gì, trong một câu: chưa có dữ liệu

## 2. Sản phẩm chính và giá

chưa có dữ liệu. Chi tiết: \`wiki/san-pham.md\`.

## 6. Kênh và nguồn lực

| Kênh | Đang có chưa | Người vận hành |
|---|---|---|
| chưa có dữ liệu | | |
`;
    const html = renderToStaticMarkup(
      <ExecutiveMarkdownReader
        markdown={sampleHoSo}
        documentPath="wiki/ho-so-doanh-nghiep.md"
        onNavigatePath={() => undefined}
        knownSkillSlugs={new Set(['bai-dang-mang-xa-hoi'])}
      />,
    );

    expect(html).not.toContain('owner_role');
    expect(html).not.toContain('## 1.');
    expect(html).toContain('01. CEO Điều hành');
    expect(html).toContain('Chờ chủ xác nhận');
    expect(html).toContain('Sổ tay doanh nghiệp');
    expect(html).toContain('Trà Việt Cổ Thụ');
    expect(html).toContain('Chưa cập nhật');
    expect(html).toContain('Danh mục Sản phẩm &amp; Bảng giá');
    expect(html).toContain('<table');
  });
});
