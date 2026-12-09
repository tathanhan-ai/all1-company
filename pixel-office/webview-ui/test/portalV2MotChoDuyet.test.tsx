// typescript ~5.9 / pixel-office/webview-ui/test/portalV2MotChoDuyet.test.tsx / vitest
import type { PhieuDto } from '@v2/api/phieuApi.js';
import { classifyKanbanDropIntent } from '@v2/components/kanban/KanbanBoard.js';
import { ApprovalsPage } from '@v2/features/approvals/ApprovalsPage.js';
import type { TuanNay } from '@v2/features/chu/chuApi.js';
import {
  fetchPhieuBaTuan,
  GOI_Y_TUAN_NAY,
  moTuanNay,
  phieuCoBai,
  phieuCoBaiDang,
} from '@v2/features/chu/useMotChoDuyet.js';
import { IssuesPage } from '@v2/features/issues/IssuesPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { VnOfficeDrawer } from '../src/vn/VnOfficeDrawer.js';
import type { OfficeTaskItem, V4StateSnapshot } from '../src/vn/vnOfficeDrawerHelpers.js';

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

const propsTrang = {
  phieu: ['CT-07', 'CT-08'].map(
    (ma) =>
      ({
        ma,
        tieu_de: `Phiếu ${ma}`,
        trang_thai: 'in_review',
        uu_tien: 'medium',
        nguoi_nhan: 'content',
        ten_nguoi_nhan: 'Content',
        du_an_id: null,
        cap_nhat_luc: null,
        buoc_con: null,
        bi_tra_ve: false,
        dang_chay: false,
      }) as unknown as PhieuDto,
  ),
  trang: 'co' as const,
  duAn: [],
  coBai: new Map<string, string>(),
  soBaiChoDuyet: 0,
  onOpenIssue: vi.fn(),
  onNewIssue: vi.fn(),
  onMoTuanNay: vi.fn(),
};

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

const CAU = 'Bài đăng tuần này: 2 chờ anh/chị đồng ý';

describe('Một chỗ duyệt trên các trang cũ (Task 12)', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('trang Cần duyệt và Kanban hiện cùng số bài chờ, kèm nút mở Tuần này', () => {
    const duyet = chu(renderToStaticMarkup(<ApprovalsPage ctx={ctx} />));
    const bang = chu(renderToStaticMarkup(<IssuesPage {...propsTrang} soBaiChoDuyet={2} />));
    for (const trang of [duyet, bang]) {
      expect(trang).toContain(CAU);
      expect(trang).toContain('Mở Tuần này');
    }
    // Con số trên đầu tab cũng tính các bài này, không còn "(0)" trong khi đang có bài chờ.
    expect(duyet).toContain('Cần Bạn Quyết Định (2)');
  });

  it('phiếu có bài đăng có chip nhắc xem bài ở Tuần này, phiếu khác thì không', () => {
    const lo = { bai: [{ ma_bai: 'T1214-01', ma_phieu: 'CT-07' }] } as unknown as TuanNay;
    const coBai = phieuCoBai(lo);
    const html = renderToStaticMarkup(<IssuesPage {...propsTrang} coBai={coBai} />);
    expect(html).toContain('data-testid="issue-row-tuan-nay-CT-07"');
    expect(html).toContain('data-testid="issue-row-CT-08"');
    expect(html).not.toContain('data-testid="issue-row-tuan-nay-CT-08"');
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

  it('phiếu có bài đăng là phiếu có mã trong lô tuần, ở trạng thái nào cũng vậy', () => {
    const map = new Map([['CT-07', 'T1214-01']]);
    for (const status of ['awaiting_ceo', 'in_progress', 'awaiting_ops', 'done']) {
      expect(phieuCoBaiDang(viec({ status }), map)).toBe(true);
    }
    expect(phieuCoBaiDang(viec({ task_code: 'CT-08' }), map)).toBe(false);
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

  const coDeXuat = {
    ...ctx,
    v4State: {
      tasks: [
        viec({ decision_id: 'RED-CT-07' }),
        viec({ task_code: 'CT-08', title: 'Báo giá quà Tết', decision_id: 'RED-CT-08' }),
      ],
      decisions: [
        { id: 'RED-CT-07', proposal: '[CT-07] Dựng video', department: 'content', state: 'pending' },
        { id: 'RED-CT-08', proposal: '[CT-08] Báo giá', department: 'content', state: 'pending' },
      ],
      wiki_status: [],
    },
  } as unknown as PortalV2Context;

  it('đề xuất gắn với phiếu có bài đăng vẫn duyệt, bác bỏ được ở Cần duyệt, kèm lời nhắc', () => {
    const html = renderToStaticMarkup(<ApprovalsPage ctx={coDeXuat} />);
    expect(html).toContain('data-testid="red-lane-card-RED-CT-07"');
    expect(html).toContain('data-testid="red-lane-card-RED-CT-08"');
    expect(html).toContain('data-testid="goi-y-tuan-nay-RED-CT-07"');
    expect(html).not.toContain('data-testid="goi-y-tuan-nay-RED-CT-08"');
    // 2 bài chờ đồng ý + 2 đề xuất: đề xuất của phiếu có bài vẫn đếm.
    expect(chu(html)).toContain('Cần Bạn Quyết Định (4)');
  });

  it('ngăn kéo văn phòng 2D duyệt được mọi đề xuất, kèm lời nhắc cho phiếu có bài đăng', () => {
    const ve = (tab: 'ceo' | 'tasks') =>
      renderToStaticMarkup(
        <VnOfficeDrawer
          tab={tab}
          onTabChange={vi.fn()}
          onClose={vi.fn()}
          onRefreshState={vi.fn()}
          v4State={coDeXuat.v4State as unknown as V4StateSnapshot}
        />,
      );
    const duyet = ve('ceo');
    expect(duyet).toContain('data-testid="approve-RED-CT-07"');
    expect(duyet).toContain('data-testid="approve-RED-CT-08"');
    expect(chu(duyet).split(GOI_Y_TUAN_NAY).length - 1).toBe(1);
    const bang = ve('tasks');
    expect(bang.split('Chấm Chéo (9/10)').length - 1).toBe(2);
    expect(chu(bang).split(GOI_Y_TUAN_NAY).length - 1).toBe(1);
  });

  it('phiếu của lô tuần trước và tuần sau cũng được gác, không chỉ tuần đang hiện', async () => {
    const daGoi: string[] = [];
    const lo = (tuan: string, ma_phieu: string) => ({
      tuan,
      bai: [{ ma_bai: `B-${ma_phieu}`, ma_phieu }],
    });
    const gia = vi.fn(async (url: string) => {
      daGoi.push(url);
      const du = url.endsWith('?tuan=2026-12-07')
        ? lo('2026-12-07', 'CU-01')
        : url.endsWith('?tuan=2026-12-21')
          ? lo('2026-12-21', 'SAU-01')
          : lo('2026-12-14', 'NAY-01');
      return { ok: true, json: async () => du };
    }) as unknown as typeof fetch;
    const phieu = await fetchPhieuBaTuan(gia);
    expect([...(phieu?.keys() ?? [])].sort()).toEqual(['CU-01', 'NAY-01', 'SAU-01']);
    expect(daGoi).toHaveLength(3);
    const hong = vi.fn(async () => ({ ok: false })) as unknown as typeof fetch;
    expect(await fetchPhieuBaTuan(hong)).toBeNull();
  });

  it('phiếu có bài đăng đang chấm vẫn kéo về Đang làm như mọi phiếu', () => {
    const tasks = [viec({ status: 'review' }), viec({ task_code: 'CT-08', status: 'review' })];
    for (const cot of ['peer_reviewed', 'awaiting_approval'] as const) {
      expect(classifyKanbanDropIntent(viec({}), cot, 'in_progress', tasks).kind).toBe(
        'request_revision',
      );
    }
  });
});
