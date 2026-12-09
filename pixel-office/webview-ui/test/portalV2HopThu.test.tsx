// Hộp thư có duyệt tại chỗ, lượt chạy lỗi gần đây, và khuôn trang cho các trang cũ.
import type { LuotChay, NhanSu } from '@v2/api/phieuApi.js';
import { loiGanDay } from '@v2/features/agents/nhanSu.js';
import { ActivityPage } from '@v2/features/activity/ActivityPage.js';
import { InboxPage } from '@v2/features/inbox/InboxPage.js';
import { RoutinesPage } from '@v2/features/routines/RoutinesPage.js';
import { SkillsPage } from '@v2/features/skills/SkillsPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const luot = (slug: string, ketQua: LuotChay['ket_qua'], batDau: string, tomTat = ''): LuotChay => ({
  id: 1, vai: slug, ten_vai: slug, ma_phieu: null, ly_do: 'giao_viec', nhan_ly_do: 'Giao việc',
  bat_dau_luc: batDau, ket_thuc_luc: null, ket_qua: ketQua, nhan_ket_qua: '', so_cong_cu: 0,
  tom_tat: tomTat, local_id: null,
});
const nguoi = (slug: string, ten: string, l: LuotChay | null): NhanSu => ({
  slug, ten, chuc_danh: 'Chuyên viên', phong: 'X', la_truong_phong: false, bao_cao_cho: 'ceo',
  trang_thai: 'ranh', nhan_trang_thai: 'Rảnh', luot_chay_cuoi: l, so_phieu_dang_lam: 0,
  so_phieu_cho_cham: 0, local_id: null,
});

const pageCtx = (nhanSu: NhanSu[]): PortalV2Context =>
  ({
    v4State: {
      roster: [],
      tasks: [
        { task_code: 'T-9', goal_title: 'Mục tiêu B', title: 'Chờ chủ', status: 'awaiting_ceo', requires_ceo_approval: 1 },
        { task_code: 'T-8', goal_title: 'Mục tiêu B', title: 'Chờ chủ có quyết định', status: 'awaiting_ceo', decision_id: ' d-1 ', requires_ceo_approval: 1 },
      ],
      decisions: [
        { id: 'D-1', department: 'X', proposal: 'a', state: 'pending' },
        { id: 'D-2', department: 'X', proposal: 'b', state: 'pending' },
      ],
      wiki_status: [{ page_name: 'w.md', owner_role: 'seo', exists: true, approval_status: 'CHỜ DUYỆT', content_state: 'pending_review', missing_data_count: 0 }],
      pending_decisions_count: 2,
    },
    fullRoster: [{ slug: 'seo', display_name: 'SEO', default_skills: ['viet-bai'] }],
    skillsCatalog: [],
    skillProposals: [],
    pendingQuestions: [{ question_id: 'q1', session_id: 's', role_slug: 'seo', role_title: 'SEO', status: 'pending', questions: [] }],
    nhanSu,
    onOpenIssue: vi.fn(),
    onOpenAgentChat: vi.fn(),
    onNavigateSection: vi.fn(),
    onRefresh: async () => undefined,
  }) as unknown as PortalV2Context;

describe('loi_gan_day', () => {
  it('chỉ lấy lượt cuối lỗi, mới trước, bỏ người chưa có lượt', () => {
    const ds = [
      nguoi('a', 'A', luot('a', 'loi', '2026-12-01T01:00:00Z')),
      nguoi('b', 'B', luot('b', 'thanh_cong', '2026-12-03T01:00:00Z')),
      nguoi('c', 'C', luot('c', 'loi', '2026-12-02T01:00:00Z')),
      nguoi('d', 'D', null),
    ];
    expect(loiGanDay(ds).map((n) => n.slug)).toEqual(['c', 'a']);
  });
});

describe('hop_thu', () => {
  const ctx = pageCtx([nguoi('content', 'Content', luot('content', 'loi', '2026-12-02T01:00:00Z', 'Hết hạn mức'))]);
  const html = renderToStaticMarkup(<InboxPage ctx={ctx} />);
  it('có nút duyệt tại chỗ', () => {
    expect(html).toContain('inbox-task-T-9');
    expect(html).toContain('inbox-T-9-action-approve');
  });
  it('có lượt chạy lỗi, không cộng vào số chờ', () => {
    expect(html).toContain('Lượt chạy lỗi gần đây');
    expect(html).toContain('inbox-loi-content');
    expect(html).toContain('Hết hạn mức');
    expect(html).toMatch(/data-testid="inbox-total"[^>]*>5</);
  });
  it('hop_thu_khong_loi', () => {
    const rong = renderToStaticMarkup(<InboxPage ctx={pageCtx([])} />);
    expect(rong).not.toContain('Lượt chạy lỗi gần đây');
  });
});

describe('khung_trang', () => {
  it('mỗi trang cũ có đúng một h1 và giữ testid', () => {
    const ctx = pageCtx([]);
    const dem = (s: string) => (s.match(/<h1[ >]/g) ?? []).length;
    const r = renderToStaticMarkup(<RoutinesPage ctx={ctx} />);
    const k = renderToStaticMarkup(<SkillsPage ctx={ctx} />);
    const a = renderToStaticMarkup(<ActivityPage ctx={ctx} />);
    expect(r).toContain('routines-page');
    expect(k).toContain('skills-page');
    expect(a).toContain('activity-page');
    expect([dem(r), dem(k), dem(a)]).toEqual([1, 1, 1]);
  });
});
