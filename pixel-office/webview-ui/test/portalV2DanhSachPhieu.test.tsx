// typescript ~5.9 / pixel-office/webview-ui/test/portalV2DanhSachPhieu.test.tsx / vitest
import type { DuAn, PhieuDto } from '@v2/api/phieuApi.js';
import { dangKyLamMoi } from '@v2/api/useV6.js';
import { IssuesPage } from '@v2/features/issues/IssuesPage.js';
import { quetPhieuKet } from '@v2/features/issues/quetPhieuKet.js';
import {
  type CheDoXem,
  docCheDoXem,
  ghiCheDoXem,
  gomPhieu,
  KHOA_XEM,
  locPhieu,
  ngayGioVn,
  ngayNgan,
  sapXepPhieu,
  XEM_MAC_DINH,
} from '@v2/features/phieu/locPhieu.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function phieu(p: Partial<PhieuDto>): PhieuDto {
  return {
    ma: '261209-001',
    tieu_de: 'Tiêu đề',
    mo_ta: '',
    trang_thai: 'todo',
    nhan_trang_thai: 'Cần làm',
    buoc_con: null,
    bi_tra_ve: false,
    trang_thai_goc: 'not_started',
    uu_tien: 'medium',
    nhan_uu_tien: 'Vừa',
    nguoi_nhan: 'content',
    ten_nguoi_nhan: 'Content',
    nguoi_cham: 'leader',
    ten_nguoi_cham: 'Leader',
    nguoi_tao: 'chu',
    du_an_id: null,
    muc_tieu_id: null,
    phieu_cha: null,
    chan_boi: null,
    loai_phieu: 'viec',
    loai_viec: null,
    lan_do: false,
    decision_id: null,
    han: '',
    ngan_sach: 0,
    diem_tu_cham: null,
    diem_cham_cheo: null,
    vong_cham: 0,
    link_van_hanh: null,
    tao_luc: '2026-12-01T01:00:00+00:00',
    bat_dau_luc: null,
    xong_luc: null,
    cap_nhat_luc: '2026-12-09T01:00:00+00:00',
    so_binh_luan: 0,
    so_viec_con: 0,
    dang_chay: false,
    ...p,
  };
}

const A = phieu({
  ma: '261209-001',
  tieu_de: 'Viết bài Tết',
  trang_thai: 'in_progress',
  uu_tien: 'high',
  du_an_id: 1,
  dang_chay: true,
  cap_nhat_luc: '2026-12-09T03:00:00+00:00',
});
const B = phieu({
  ma: '261209-002',
  tieu_de: 'Dựng video giới thiệu',
  trang_thai: 'todo',
  uu_tien: 'critical',
  nguoi_nhan: 'ceo',
  ten_nguoi_nhan: 'CEO',
});
const C = phieu({
  ma: '261209-003',
  tieu_de: 'Chấm bài khuyến mãi',
  trang_thai: 'in_review',
  uu_tien: 'high',
  buoc_con: 'Chờ anh/chị duyệt',
  cap_nhat_luc: '2026-12-09T05:00:00+00:00',
});
const D = phieu({
  ma: '261209-004',
  tieu_de: 'Báo giá quà',
  trang_thai: 'done',
  uu_tien: 'low',
  nguoi_nhan: 'ceo',
  ten_nguoi_nhan: 'CEO',
  du_an_id: 2,
  cap_nhat_luc: null,
});
const E = phieu({
  ma: '261209-005',
  tieu_de: 'Sửa kịch bản',
  trang_thai: 'todo',
  uu_tien: 'medium',
  du_an_id: 1,
  bi_tra_ve: true,
});
const DS = [A, B, C, D, E];
const DU_AN = [
  { id: 1, ten: 'Tết' },
  { id: 2, ten: 'Quà' },
] as unknown as DuAn[];
const tenDuAn = (id: number) => DU_AN.find((d) => d.id === id)?.ten ?? `Dự án ${id}`;

const xem = (p: Partial<CheDoXem> = {}): CheDoXem => ({ ...XEM_MAC_DINH, ...p });
const maCua = (ds: readonly PhieuDto[]) => ds.map((p) => p.ma);

describe('luật danh sách phiếu (Task 5)', () => {
  it('loc_nhieu_chieu', () => {
    const loc = { ...XEM_MAC_DINH.loc, trangThai: ['todo', 'in_review'] as const, nguoiNhan: ['content'] };
    const kq = locPhieu(DS, xem({ loc: { ...loc, trangThai: [...loc.trangThai] } }));
    expect(maCua(kq).sort()).toEqual(['261209-003', '261209-005']);
    const kq2 = locPhieu(
      DS,
      xem({ loc: { ...loc, trangThai: [...loc.trangThai], duAn: ['khong'] } }),
    );
    expect(maCua(kq2)).toEqual(['261209-003']);
    expect(maCua(locPhieu(DS, xem()))).toEqual(maCua(DS));
  });

  it('tim_khong_dau', () => {
    expect(maCua(locPhieu(DS, xem({ tim: 'viet bai tet' })))).toEqual(['261209-001']);
    expect(maCua(locPhieu(DS, xem({ tim: 'Tết'.normalize('NFD') })))).toEqual(['261209-001']);
    expect(maCua(locPhieu(DS, xem({ tim: 'bao gia qua' })))).toEqual(['261209-004']);
    expect(maCua(locPhieu(DS, xem({ tim: '261209-0' }))).length).toBe(5);
    expect(maCua(locPhieu(DS, xem({ tim: '261209-003' })))).toEqual(['261209-003']);
  });

  it('sap_xep', () => {
    expect(maCua(sapXepPhieu(DS, 'uu_tien'))).toEqual([
      '261209-002',
      '261209-003',
      '261209-001',
      '261209-005',
      '261209-004',
    ]);
    const theoCapNhat = sapXepPhieu(DS, 'cap_nhat');
    expect(theoCapNhat[0]?.ma).toBe('261209-003');
    expect(theoCapNhat.at(-1)?.ma).toBe('261209-004');
    expect(maCua(sapXepPhieu([E, A, C], 'ma'))).toEqual(['261209-001', '261209-003', '261209-005']);
    expect(maCua(DS)).toEqual(['261209-001', '261209-002', '261209-003', '261209-004', '261209-005']);
  });

  it('gom', () => {
    const theoTrangThai = gomPhieu(DS, 'trang_thai', tenDuAn);
    expect(theoTrangThai.map((n) => n.khoa)).toEqual(['in_progress', 'in_review', 'todo', 'done']);
    expect(theoTrangThai[0]?.nhan).toBe('Đang làm');
    expect(theoTrangThai[1]?.nhan).toBe('Chờ xem lại');
    const theoDuAn = gomPhieu(DS, 'du_an', tenDuAn);
    expect(theoDuAn.map((n) => n.nhan)).toEqual(['Quà', 'Tết', 'Không thuộc dự án']);
    expect(theoDuAn.at(-1)?.khoa).toBe('khong');
    const khong = gomPhieu(DS, 'khong', tenDuAn);
    expect(khong).toHaveLength(1);
    expect(khong[0]).toMatchObject({ khoa: 'tat_ca', nhan: 'Tất cả' });
    expect(gomPhieu(DS, 'uu_tien', tenDuAn).map((n) => n.khoa)).toEqual([
      'critical',
      'high',
      'medium',
      'low',
    ]);
    expect(gomPhieu(DS, 'nguoi_nhan', tenDuAn).map((n) => n.nhan)).toEqual(['CEO', 'Content']);
  });

  it('doc_che_do_xem', () => {
    expect(docCheDoXem({ getItem: () => '{hỏng' })).toEqual(XEM_MAC_DINH);
    expect(docCheDoXem(null)).toEqual(XEM_MAC_DINH);
    expect(docCheDoXem({ getItem: () => null })).toEqual(XEM_MAC_DINH);
    const kho = new Map<string, string>();
    const storage = {
      getItem: (k: string) => kho.get(k) ?? null,
      setItem: (k: string, v: string) => void kho.set(k, v),
    };
    const x = xem({ gom: 'uu_tien', sapXep: 'ma', tim: 'tết', thuGon: ['todo'] });
    ghiCheDoXem(storage, x);
    expect(kho.has(KHOA_XEM)).toBe(true);
    expect(docCheDoXem(storage)).toEqual(x);
    const thieu = docCheDoXem({ getItem: () => JSON.stringify({ gom: 'du_an' }) });
    expect(thieu.gom).toBe('du_an');
    expect(thieu.thuGon).toEqual(['done', 'cancelled']);
  });

  it('ngay_gio_viet_nam', () => {
    expect(ngayNgan('2026-12-09T20:00:00Z')).toBe('10/12');
    expect(ngayNgan(null)).toBe('');
    expect(ngayGioVn('2026-12-09T20:05:00Z')).toBe('10/12/2026 03:05');
    expect(ngayGioVn(null)).toBe('Chưa có');
  });
});

describe('trang danh sách phiếu', () => {
  const base = {
    phieu: DS,
    trang: 'co' as const,
    duAn: DU_AN,
    coBai: new Map<string, string>(),
    soBaiChoDuyet: 0,
    onOpenIssue: vi.fn(),
    onNewIssue: vi.fn(),
    onMoTuanNay: vi.fn(),
  };

  it('trang_ve_dung', () => {
    const html = renderToStaticMarkup(<IssuesPage {...base} soBaiChoDuyet={2} />);
    const chu = html.replace(/<!-- -->/g, '');
    expect(html).toContain('data-testid="issue-group-in_progress"');
    expect(html).toContain('data-testid="issue-row-261209-001"');
    expect(html).toContain('data-testid="issue-group-done"');
    expect(html).not.toContain('data-testid="issue-row-261209-004"');
    expect(html).toContain('data-testid="issue-row-live-261209-001"');
    expect(chu).toContain('Chờ anh/chị duyệt');
    expect(chu).toContain('Bị trả về');
    expect(html).toContain('data-testid="issues-new-issue"');
    expect(html).toContain('data-testid="issues-quet-ket"');
    expect(chu).toContain('Giao việc mới');
    expect(chu).toContain('Bài đăng tuần này: 2 chờ anh/chị đồng ý');
    expect(chu).toContain('Mở Tuần này');
  });

  it('khong_co_khoi_bai_khi_khong_cho', () => {
    const html = renderToStaticMarkup(<IssuesPage {...base} />);
    expect(html).not.toContain('khoi-bai-cho-duyet');
  });

  it('chip_co_bai_dang', () => {
    const html = renderToStaticMarkup(
      <IssuesPage {...base} coBai={new Map([['261209-001', 'T1209-01']])} />,
    );
    expect(html).toContain('data-testid="issue-row-tuan-nay-261209-001"');
    expect(html).not.toContain('data-testid="issue-row-tuan-nay-261209-002"');
  });

  it('trang_rong_va_loi', () => {
    const chu = (h: string) => h.replace(/<!-- -->/g, '');
    expect(chu(renderToStaticMarkup(<IssuesPage {...base} trang='chua_co' phieu={[]} />))).toContain(
      'Chưa có phiếu nào. Bấm Giao việc mới để bắt đầu.',
    );
    expect(chu(renderToStaticMarkup(<IssuesPage {...base} phieu={[]} />))).toContain(
      'Chưa có phiếu nào. Bấm Giao việc mới để bắt đầu.',
    );
    expect(chu(renderToStaticMarkup(<IssuesPage {...base} trang='loi' phieu={[]} />))).toContain(
      'Không tải được danh sách phiếu.',
    );
    expect(chu(renderToStaticMarkup(<IssuesPage {...base} trang='dang_tai' phieu={[]} />))).toContain(
      'Đang tải…',
    );
  });
});

describe('nút quét phiếu kẹt', () => {
  const giaFetch = (status: number, than: unknown = {}) =>
    vi.fn(async () => ({
      ok: status >= 200 && status < 300,
      status,
      json: async () => than,
    })) as unknown as typeof fetch;

  it('quet_thanh_cong_lam_moi_dung_mot_lan', async () => {
    const f = giaFetch(200, { ok: true });
    const lamMoi = vi.fn();
    const huy = dangKyLamMoi(lamMoi);
    const kq = await quetPhieuKet(f);
    huy();
    expect(kq).toEqual({ ok: true, cau: 'Đã quét phiếu kẹt quá 3 giờ.' });
    expect(lamMoi).toHaveBeenCalledTimes(1);
    const [url, init] = (f as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(url).toBe('/api/v4/tasks/scan-3h');
    expect(init.method).toBe('POST');
  });

  it('quet_bi_403_bao_cau_cua_chu', async () => {
    const lamMoi = vi.fn();
    const huy = dangKyLamMoi(lamMoi);
    const kq = await quetPhieuKet(giaFetch(403));
    huy();
    expect(kq).toEqual({
      ok: false,
      cau: 'Chỉ chủ mới làm được việc này. Mở lại trang bằng đường dẫn có mã của chủ.',
    });
    expect(lamMoi).not.toHaveBeenCalled();
  });

  it('quet_mat_ket_noi', async () => {
    const hong = vi.fn(async () => {
      throw new Error('mạng');
    }) as unknown as typeof fetch;
    const kq = await quetPhieuKet(hong);
    expect(kq).toEqual({ ok: false, cau: 'Không kết nối được máy chủ.' });
  });
});
