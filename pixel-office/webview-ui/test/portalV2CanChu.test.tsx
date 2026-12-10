// typescript ~5.9 / pixel-office/webview-ui/test/portalV2CanChu.test.tsx / vitest
// Hướng A: phiếu Kẹt cần chủ hiện ở Hộp thư ("Cần anh/chị") và bật lên sau câu hỏi AI, Làn Đỏ, bài chờ duyệt;
// nút "Cho chạy lại" đi đúng đường bình luận của chủ.
import type { PhieuCanChu, PhieuDto } from '@v2/api/phieuApi.js';
import { choChayLai, huyViecCuaChu, layCanChu, LOI_CHO_CHAY_LAI } from '@v2/api/phieuApi.js';
import {
  cauVeKet,
  chonCanChuBatLen,
  type DieuKienCanChuBatLen,
  docCanChuDeSau,
  ghiCanChuDeSau,
  guiChoChayLai,
  khoaDeSauCanChu,
} from '@v2/features/canChu/canChuLogic.js';
import { TheCanChu } from '@v2/features/canChu/TheCanChu.js';
import {
  boDienSan,
  datDienSan,
  layDienSan,
  loiNhanCeoVePhieu,
  ngheDienSan,
  xemDienSan,
} from '@v2/features/chat/dienSanChat.js';
import { inboxCountOf, InboxPage } from '@v2/features/inbox/InboxPage.js';
import { IssueDetailView } from '@v2/features/issues/IssueDetailView.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function pc(ma: string, o: Partial<PhieuCanChu> = {}): PhieuCanChu {
  return {
    ma,
    tieu_de: `Giọng đọc ${ma}`,
    trang_thai: 'blocked',
    nguoi_nhan: 'san-xuat',
    ten_nguoi_nhan: 'Sản xuất video',
    ly_do_ket: 'CHO_CHU: cần anh/chị đăng nhập Google Flow',
    nguoi_dat_ket: 'san-xuat',
    ket_luc: '2026-12-10T09:00:00+00:00',
    loai: 'cho_chu',
    ...o,
  };
}

const DK: DieuKienCanChuBatLen = {
  section: 'overview',
  dangKhoiTao: false,
  coCauHoiDangBat: false,
  coLanDoDangBat: false,
  coBaiDangBat: false,
  daDeSau: new Set(),
};

describe('chonCanChuBatLen', () => {
  const ds = [pc('261210-09b'), pc('261210-10')];

  it('bật phiếu đầu tiên chưa Để sau', () => {
    expect(chonCanChuBatLen(DK, ds)?.ma).toBe('261210-09b');
    const deSau = new Set([khoaDeSauCanChu(ds[0])]);
    expect(chonCanChuBatLen({ ...DK, daDeSau: deSau }, ds)?.ma).toBe('261210-10');
    expect(chonCanChuBatLen({ ...DK, daDeSau: new Set(ds.map(khoaDeSauCanChu)) }, ds)).toBeNull();
  });

  it('thứ tự ưu tiên: câu hỏi AI → Làn Đỏ → bài chờ duyệt → việc cần chủ', () => {
    expect(chonCanChuBatLen({ ...DK, coCauHoiDangBat: true }, ds)).toBeNull();
    expect(chonCanChuBatLen({ ...DK, coLanDoDangBat: true }, ds)).toBeNull();
    expect(chonCanChuBatLen({ ...DK, coBaiDangBat: true }, ds)).toBeNull();
    expect(chonCanChuBatLen({ ...DK, section: 'chu' }, ds)).toBeNull();
    expect(chonCanChuBatLen({ ...DK, dangKhoiTao: true }, ds)).toBeNull();
  });

  it('Để sau nhớ theo lần Kẹt: Kẹt lần mới thì bật lại', () => {
    const cu = pc('261210-09b');
    const moi = pc('261210-09b', { ket_luc: '2026-12-10T11:00:00+00:00' });
    expect(chonCanChuBatLen({ ...DK, daDeSau: new Set([khoaDeSauCanChu(cu)]) }, [moi])?.ma).toBe('261210-09b');
  });

  it('nhớ Để sau trong phiên, dữ liệu hỏng thì coi như rỗng', () => {
    const kho = new Map<string, string>();
    const storage = { getItem: (k: string) => kho.get(k) ?? null, setItem: (k: string, v: string) => void kho.set(k, v) };
    ghiCanChuDeSau(new Set(['a:1']), storage);
    expect([...docCanChuDeSau(storage)]).toEqual(['a:1']);
    kho.set('vn_v2_can_chu_de_sau', '{hỏng');
    expect(docCanChuDeSau(storage).size).toBe(0);
    expect(docCanChuDeSau(null).size).toBe(0);
  });

  it('câu vì sao cần chủ bỏ tiền tố CHO_CHU', () => {
    expect(cauVeKet(pc('x'))).toBe('cần anh/chị đăng nhập Google Flow');
    expect(cauVeKet(pc('x', { loai: 'chu_dat', ly_do_ket: 'Chờ chủ gửi ảnh' }))).toContain('Chờ chủ gửi ảnh');
  });
});

function fetchGia(status = 200, data: unknown = { ok: true, id: 1, mo_lai: true, trang_thai: 'todo' }) {
  const goi: { url: string; init: RequestInit | undefined }[] = [];
  const f = vi.fn(async (url: string, init?: RequestInit) => {
    goi.push({ url, init });
    return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  });
  return { f: f as unknown as typeof fetch, goi };
}

describe('nút Cho chạy lại và Huỷ việc', () => {
  it('Cho chạy lại gửi đúng body qua đường bình luận của chủ', async () => {
    const { f, goi } = fetchGia();
    const kq = await choChayLai('261210-09b', f);
    expect(kq.ok).toBe(true);
    expect(goi).toHaveLength(1);
    expect(goi[0].url).toBe('/api/v6/phieu/261210-09b/binh-luan');
    expect(goi[0].init?.method).toBe('POST');
    expect(JSON.parse(String(goi[0].init?.body))).toEqual({ noi_dung: 'Cho chạy lại', mo_lai: true });
    expect(LOI_CHO_CHAY_LAI).toBe('Cho chạy lại');
  });

  it('báo câu dễ hiểu khi không phải chủ hay lỗi', async () => {
    expect((await guiChoChayLai('X', fetchGia(200).f)).ok).toBe(true);
    const loi = await guiChoChayLai('X', fetchGia(403, { detail: 'x' }).f);
    expect(loi.ok).toBe(false);
    expect(loi.cau).toContain('Chỉ chủ');
  });

  it('Huỷ việc đi đường huỷ của chủ', async () => {
    const { f, goi } = fetchGia(200, { ok: true, phieu: {} });
    await huyViecCuaChu('261210-09b', f);
    expect(goi[0].url).toBe('/api/v6/phieu/261210-09b');
    expect(goi[0].init?.method).toBe('PATCH');
    expect(JSON.parse(String(goi[0].init?.body))).toEqual({ trang_thai: 'cancelled' });
  });

  it('đọc danh sách cần chủ', async () => {
    const { f, goi } = fetchGia(200, { phieu: [pc('A')] });
    const kq = await layCanChu(f);
    expect(goi[0].url).toBe('/api/v6/can-chu');
    expect(kq.trang === 'co' && kq.data.map((p) => p.ma)).toEqual(['A']);
  });
});

describe('Nhắn CEO điền sẵn', () => {
  it('chữ điền sẵn tới đúng luồng, lấy một lần', () => {
    const nghe: string[] = [];
    const bo = ngheDienSan((k) => nghe.push(k));
    datDienSan('agent:ceo', loiNhanCeoVePhieu('261210-09b'));
    bo();
    expect(nghe).toEqual(['agent:ceo']);
    expect(layDienSan('agent:seo')).toBeNull();
    expect(layDienSan('agent:ceo')).toBe('Về phiếu 261210-09b: ');
    expect(layDienSan('agent:ceo')).toBeNull();
  });

  it('xem không xoá (StrictMode gọi khởi tạo hai lần), bỏ thì xoá', () => {
    datDienSan('agent:ceo', 'Về phiếu A: ');
    expect(xemDienSan('agent:ceo')).toBe('Về phiếu A: ');
    expect(xemDienSan('agent:ceo')).toBe('Về phiếu A: ');
    boDienSan('agent:ceo');
    expect(xemDienSan('agent:ceo')).toBeNull();
  });
});

describe('thẻ và Hộp thư', () => {
  it('thẻ có ba nút, cửa sổ bật lên có thêm Để sau', () => {
    const p = pc('261210-09b');
    const noop = () => undefined;
    const html = renderToStaticMarkup(
      <TheCanChu phieu={p} onChoChayLai={noop} onHuy={noop} onNhanCeo={noop} onDeSau={noop} viTri={{ thuTu: 1, tong: 2 }} />,
    );
    for (const t of ['can-chu-261210-09b-chay-lai', 'Cho chạy lại', 'Huỷ việc', 'Nhắn CEO', 'can-chu-261210-09b-de-sau', '1/2']) {
      expect(html).toContain(t);
    }
    expect(html).toContain('cần anh/chị đăng nhập Google Flow');
  });

  const ctx = (canChu: PhieuCanChu[]): PortalV2Context =>
    ({
      v4State: { roster: [], tasks: [], decisions: [], wiki_status: [], pending_decisions_count: 0 },
      fullRoster: [],
      skillsCatalog: [],
      skillProposals: [],
      pendingQuestions: [],
      nhanSu: [],
      canChu,
      onOpenIssue: vi.fn(),
      onOpenAgentChat: vi.fn(),
      onNavigateSection: vi.fn(),
      onRefresh: async () => undefined,
    }) as unknown as PortalV2Context;

  it('Hộp thư có mục "Cần anh/chị", đếm vào tổng', () => {
    const c = ctx([pc('261210-09b')]);
    const html = renderToStaticMarkup(<InboxPage ctx={c} />);
    expect(html).toContain('inbox-can-chu');
    expect(html).toContain('Cần anh/chị');
    expect(html).toContain('can-chu-261210-09b-chay-lai');
    expect(inboxCountOf(c)).toBe(1);
    const rong = renderToStaticMarkup(<InboxPage ctx={ctx([])} />);
    expect(rong).toContain('Không có việc nào đang dừng chờ anh/chị.');
  });
});

function phieu(o: Partial<PhieuDto>): PhieuDto {
  return {
    ma: '261210-09b', tieu_de: 'Giọng đọc', mo_ta: '', trang_thai: 'blocked', nhan_trang_thai: 'Kẹt', buoc_con: null,
    bi_tra_ve: false, trang_thai_goc: 'blocked', uu_tien: 'medium', nhan_uu_tien: 'Vừa', nguoi_nhan: 'san-xuat',
    ten_nguoi_nhan: 'Sản xuất', nguoi_cham: 'leader', ten_nguoi_cham: 'Leader', nguoi_tao: 'chu', du_an_id: null,
    muc_tieu_id: null, phieu_cha: null, chan_boi: null, loai_phieu: 'le', loai_viec: null, lan_do: false,
    decision_id: null, han: '', ngan_sach: 0, diem_tu_cham: null, diem_cham_cheo: null, vong_cham: 0,
    link_van_hanh: null, tao_luc: null, bat_dau_luc: null, xong_luc: null, cap_nhat_luc: null, so_binh_luan: 0,
    so_viec_con: 0, dang_chay: false, ...o,
  };
}

describe('trang phiếu', () => {
  const props = {
    ma: '261210-09b',
    viecCon: [],
    issue: null,
    binhLuan: [],
    hoatDong: [],
    luotChay: [],
    tenVai: (s: string) => s,
    onOpenIssue: () => undefined,
    onThemViecCon: () => undefined,
    onGuiBinhLuan: async () => ({ ok: true, cau: '' }),
    onChoChayLai: async () => ({ ok: true, cau: '' }),
  };

  it('phiếu Kẹt có nút Cho chạy lại, phiếu khác thì không', () => {
    expect(renderToStaticMarkup(<IssueDetailView {...props} phieu={phieu({})} />)).toContain('issue-nut-cho-chay-lai');
    expect(
      renderToStaticMarkup(<IssueDetailView {...props} phieu={phieu({ trang_thai: 'in_progress' })} />),
    ).not.toContain('issue-nut-cho-chay-lai');
  });
});
