// typescript ~5.9 / pixel-office/webview-ui/test/portalV2BangPhieu.test.tsx / vitest
import { loiGhi, type PhieuDto, type TrangThai } from '@v2/api/phieuApi.js';
import { BangKeoTha } from '@v2/components/phieu/BangKeoTha.js';
import { IssuesPage } from '@v2/features/issues/IssuesPage.js';
import { apGhiDe, ketQuaTha } from '@v2/features/phieu/keoTha.js';
import { XEM_MAC_DINH } from '@v2/features/phieu/locPhieu.js';
import { CAU_KHONG_KEO_TAY, COT_BANG, NHAN_TRANG_THAI } from '@v2/features/phieu/trangThai.js';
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

const voiTrangThai = (t: TrangThai) => phieu({ trang_thai: t });
const A = phieu({ ma: '261209-001', tieu_de: 'Viết bài Tết', trang_thai: 'in_progress', dang_chay: true });
const B = phieu({ ma: '261209-002', tieu_de: 'Dựng video', trang_thai: 'todo', ten_nguoi_nhan: 'CEO' });
const C = phieu({ ma: '261209-003', tieu_de: 'Báo giá quà', trang_thai: 'cancelled' });

describe('bảng kéo thả phiếu (Task 6)', () => {
  it('tha_hop_le_gui_patch', () => {
    expect(ketQuaTha(voiTrangThai('todo'), 'backlog')).toEqual({
      loai: 'gui',
      than: { trang_thai: 'backlog' },
    });
    expect(ketQuaTha(voiTrangThai('in_progress'), 'cancelled')).toEqual({
      loai: 'gui',
      than: { trang_thai: 'cancelled' },
    });
    expect(ketQuaTha(voiTrangThai('done'), 'todo')).toEqual({
      loai: 'gui',
      than: { trang_thai: 'todo' },
    });
  });

  it('tha_sai_bat_ve', () => {
    const bat = { loai: 'bat_ve', cau: CAU_KHONG_KEO_TAY };
    expect(ketQuaTha(voiTrangThai('in_progress'), 'done')).toEqual(bat);
    expect(ketQuaTha(voiTrangThai('in_review'), 'in_progress')).toEqual(bat);
  });

  it('tha_cung_cot_bo_qua', () => {
    expect(ketQuaTha(voiTrangThai('todo'), 'todo')).toEqual({ loai: 'bo_qua' });
  });

  it('ap_ghi_de', () => {
    const ra = apGhiDe([A, B], { [B.ma]: 'backlog' });
    expect(ra.find((p) => p.ma === B.ma)).toMatchObject({
      trang_thai: 'backlog',
      nhan_trang_thai: NHAN_TRANG_THAI.backlog,
    });
    expect(ra.find((p) => p.ma === A.ma)).toBe(A);
    expect(apGhiDe([A, B], {})).toEqual([A, B]);
  });

  it('may_chu_tu_choi_bat_ve', () => {
    expect(loiGhi(409, CAU_KHONG_KEO_TAY, 'khác')).toBe(CAU_KHONG_KEO_TAY);
    expect(loiGhi(403, 'x', 'khác')).toBe(
      'Chỉ chủ mới làm được việc này. Mở lại trang bằng đường dẫn có mã của chủ.',
    );
  });

  it('bang_ve_dung', () => {
    const html = renderToStaticMarkup(
      <BangKeoTha phieu={[A, B, C]} thongBao={null} onTha={vi.fn()} onOpen={vi.fn()} />,
    );
    const cot = [...html.matchAll(/data-testid="kanban-col-([a-z_]+)"/g)].map((m) => m[1]);
    expect(cot).toEqual(COT_BANG);
    expect(html).toContain('Chờ xếp');
    expect(html).toContain('Huỷ');
    for (const ma of [A.ma, B.ma, C.ma]) expect(html).toContain(`data-testid="kanban-card-${ma}"`);
    expect(html).toContain('Đang chạy');
    expect(html).not.toContain('kanban-thong-bao');
    for (const en of ['Backlog', 'Todo', 'Done']) expect(html).not.toContain(en);

    const co = renderToStaticMarkup(
      <BangKeoTha phieu={[A]} thongBao={CAU_KHONG_KEO_TAY} onTha={vi.fn()} onOpen={vi.fn()} />,
    );
    expect(co).toContain('data-testid="kanban-thong-bao"');
    expect(co).toContain(CAU_KHONG_KEO_TAY);
  });

  it('trang_che_do_bang', () => {
    const html = renderToStaticMarkup(
      <IssuesPage
        phieu={[A, B]}
        trang='co'
        duAn={[]}
        coBai={new Map()}
        soBaiChoDuyet={0}
        xemBanDau={{ ...XEM_MAC_DINH, cheDo: 'bang' }}
        onOpenIssue={vi.fn()}
        onNewIssue={vi.fn()}
        onMoTuanNay={vi.fn()}
      />,
    );
    expect(html).toContain('kanban-col-todo');
    expect(html).not.toContain('issue-group-');
    expect(html).toContain('issues-view-list');
    expect(html).toContain('issues-view-board');
  });
});
