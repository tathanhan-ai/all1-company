// typescript ~5.9 / pixel-office/webview-ui/test/portalV2MotChoDuyet.test.tsx / vitest
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import type { TuanNay } from '@v2/features/chu/chuApi.js';
import { duyetOTuanNay, moTuanNay, phieuCoBai } from '@v2/features/chu/useMotChoDuyet.js';
import { TasksPage } from '@v2/features/tasks/TasksPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { OfficeTaskItem } from '../src/vn/vnOfficeDrawerHelpers.js';

// Số "2" và phiếu của bài đăng đến từ API; trong môi trường test không có máy chủ nên giả hai hook.
vi.mock('@v2/features/chu/useMotChoDuyet.js', async (goc) => {
  const that = await goc<typeof import('@v2/features/chu/useMotChoDuyet.js')>();
  return {
    ...that,
    useChoDuyet: () => ({ bai: 2, de_xuat: 0, cau_hoi: 0, tam_dung: false, ly_do_tam_dung: '' }),
    usePhieuCoBai: () => new Map([['CT-07', 'T1214-01']]),
  };
});

function viec(partial: Partial<OfficeTaskItem>): OfficeTaskItem {
  return {
    task_code: 'CT-07',
    goal_title: 'Lô bài tuần',
    title: 'Dựng video giới thiệu trà gừng',
    assignee_slug: 'content',
    assignee_name: 'Content',
    reviewer_slug: 'leader',
    status: 'awaiting_ceo',
    requires_ceo_approval: 1,
    draft_output: 'bản nháp',
    ...partial,
  };
}

const ctx = {
  v4State: {
    tasks: [viec({}), viec({ task_code: 'CT-08', title: 'Báo giá quà Tết' })],
    decisions: [],
    wiki_status: [],
  },
  skillProposals: [],
  skillsCatalog: [],
  pendingQuestions: [],
  onNavigateSection: vi.fn(),
  onRefresh: vi.fn(),
  onNotifyCeoCommand: vi.fn(),
  onAnswerQuestion: vi.fn(),
} as unknown as PortalV2Context;

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

const CAU = 'Bài đăng tuần này: 2 chờ anh/chị đồng ý';

describe('Một chỗ duyệt trên các trang cũ (Task 12)', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('trang Cần duyệt và Kanban hiện cùng số bài chờ, kèm nút mở Tuần này', () => {
    const duyet = chu(renderToStaticMarkup(<ApprovalsPage ctx={ctx} />));
    const bang = chu(renderToStaticMarkup(<TasksPage ctx={ctx} />));
    for (const trang of [duyet, bang]) {
      expect(trang).toContain(CAU);
      expect(trang).toContain('Mở Tuần này');
    }
    // Con số trên đầu tab cũng tính các bài này, không còn "(0)" trong khi đang có bài chờ.
    expect(duyet).toContain('Cần Bạn Quyết Định (2)');
  });

  it('phiếu của một bài đăng không có nút Duyệt riêng, mở sang Tuần này', () => {
    const html = renderToStaticMarkup(<TasksPage ctx={ctx} />);
    expect(html).not.toContain('data-testid="kanban-action-approve-CT-07"');
    expect(html).toContain('data-testid="kanban-action-tuan-nay-CT-07"');
    // Phiếu khác vẫn duyệt như cũ.
    expect(html).toContain('data-testid="kanban-action-approve-CT-08"');
    expect(html).not.toContain('data-testid="kanban-action-tuan-nay-CT-08"');
  });

  it('phiếu nối với bài qua mã phiếu trong lô tuần', () => {
    const lo = {
      bai: [
        { ma_bai: 'T1214-01', ma_phieu: 'CT-07' },
        { ma_bai: 'T1214-02', ma_phieu: '' },
      ],
    } as unknown as TuanNay;
    expect([...phieuCoBai(lo)]).toEqual([['CT-07', 'T1214-01']]);
    expect(phieuCoBai(null).size).toBe(0);
  });

  it('chỉ chuyển sang Tuần này khi còn phải duyệt; dán link bài đã duyệt thì vẫn ở bảng việc', () => {
    const map = new Map([['CT-07', 'T1214-01']]);
    expect(duyetOTuanNay(viec({}), map)).toBe(true);
    expect(duyetOTuanNay(viec({ status: 'in_progress' }), map)).toBe(true);
    expect(duyetOTuanNay(viec({ status: 'awaiting_ops' }), map)).toBe(false);
    expect(duyetOTuanNay(viec({ status: 'done' }), map)).toBe(false);
    expect(duyetOTuanNay(viec({ task_code: 'CT-08' }), map)).toBe(false);
  });

  it('mở Tuần này: đặt thẻ trên địa chỉ, giữ mã đăng nhập, rồi sang trang chủ shop', () => {
    const replaceState = vi.fn();
    vi.stubGlobal('window', {
      location: { pathname: '/', search: '?token=abc&the=nhan-ai', hash: '' },
      history: { state: null, replaceState },
    });
    const chuyen = vi.fn();
    moTuanNay(chuyen);
    expect(replaceState).toHaveBeenCalledWith(null, '', '/?token=abc&the=tuan-nay');
    expect(chuyen).toHaveBeenCalledWith('chu');
  });
});
