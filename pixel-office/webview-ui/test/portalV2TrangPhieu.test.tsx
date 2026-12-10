// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TrangPhieu.test.tsx / vitest
import type { BinhLuan, HoatDong, LuotChay, NhanSu, PhieuDto, TrangThai } from '@v2/api/phieuApi.js';
import type { IssueMeta } from '@v2/features/chat/chatApi.js';
import { cauSauBinhLuan, ghiChuBinhLuan, hienOMoLai, tacGiaBinhLuan } from '@v2/features/issues/binhLuan.js';
import { BinhLuanTab } from '@v2/features/issues/BinhLuanTab.js';
import { dongHoatDong } from '@v2/features/issues/hoatDong.js';
import { IssueDetailView, type IssueDetailViewProps } from '@v2/features/issues/IssueDetailView.js';
import { hienHan } from '@v2/features/phieu/locPhieu.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const TEN: Record<string, string> = { content: 'Biên tập', social: 'Mạng xã hội', qa: 'Kiểm định' };
const tenVai = (s: string) => TEN[s] ?? s;
const NOOP = () => undefined;
const GUI = async () => ({ ok: true, cau: '' });

function phieu(o: Partial<PhieuDto> = {}): PhieuDto {
  return {
    ma: '261209-01',
    tieu_de: 'Viết bài Tết',
    mo_ta: 'Mô tả **đậm**',
    trang_thai: 'in_progress',
    nhan_trang_thai: 'Đang làm',
    buoc_con: null,
    bi_tra_ve: false,
    trang_thai_goc: 'in_progress',
    uu_tien: 'medium',
    nhan_uu_tien: 'Vừa',
    nguoi_nhan: 'content',
    ten_nguoi_nhan: 'Biên tập',
    nguoi_cham: '',
    ten_nguoi_cham: '',
    nguoi_tao: 'chu',
    du_an_id: null,
    muc_tieu_id: null,
    phieu_cha: null,
    chan_boi: null,
    loai_phieu: 'task',
    loai_viec: null,
    lan_do: false,
    decision_id: null,
    han: '',
    ngan_sach: 0,
    diem_tu_cham: null,
    diem_cham_cheo: null,
    vong_cham: 0,
    link_van_hanh: null,
    tao_luc: '2026-12-09T03:00:00',
    bat_dau_luc: null,
    xong_luc: null,
    cap_nhat_luc: null,
    so_binh_luan: 0,
    so_viec_con: 0,
    dang_chay: false,
    ...o,
  };
}

function hd(id: number, loai: string, tac_gia: string, luc: string, o: Partial<HoatDong> = {}): HoatDong {
  return { id, ma_phieu: '261209-01', loai, tu: null, den: null, tac_gia, chi_tiet: '', tao_luc: luc, ...o };
}

function luot(o: Partial<LuotChay> = {}): LuotChay {
  return {
    id: 1,
    vai: 'content',
    ten_vai: 'Biên tập',
    ma_phieu: '261209-01',
    ly_do: 'giao_viec',
    nhan_ly_do: 'Được giao việc',
    bat_dau_luc: '2026-12-09T10:50:00',
    ket_thuc_luc: null,
    ket_qua: 'thanh_cong',
    nhan_ket_qua: 'Thành công',
    so_cong_cu: 0,
    tom_tat: '',
    local_id: null,
    ...o,
  };
}

const ISSUE: IssueMeta = {
  task_code: '261209-01',
  draft_output: '## Bản nháp\n\nNội dung kết quả',
  peer_reviews: [
    { reviewer_slug: 'qa', review_round: 1, total_score: 7, passed: 0, created_at: '2026-12-09T10:30:00' },
  ],
};

function bl(id: number, loai: BinhLuan['tac_gia_loai'], tacGia: string): BinhLuan {
  return {
    id,
    ma_phieu: '261209-01',
    tac_gia_loai: loai,
    tac_gia: tacGia,
    noi_dung: `Lời ${id}`,
    nguon: 'web',
    tao_luc: '2026-12-09T03:00:00',
  };
}

function trang(o: Partial<IssueDetailViewProps> = {}): string {
  return renderToStaticMarkup(
    <IssueDetailView
      ma="261209-01"
      phieu={phieu()}
      viecCon={[]}
      issue={null}
      binhLuan={[]}
      hoatDong={[]}
      luotChay={[]}
      files={{ ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }}
      tenVai={tenVai}
      onOpenIssue={NOOP}
      onThemViecCon={NOOP}
      onGuiBinhLuan={GUI}
      {...o}
    />,
  );
}

describe('dong hoat dong', () => {
  it('dong_hoat_dong', () => {
    const ds = dongHoatDong(
      [
        hd(4, 'mo_lai', 'chu', '2026-12-09T10:40:00', {
          chi_tiet: '{"decision_id":"RED-261209-01","review_score":7}',
        }),
        hd(1, 'tao', 'chu', '2026-12-09T10:00:00'),
        hd(2, 'doi_trang_thai', '', '2026-12-09T10:10:00', { tu: 'not_started', den: 'in_progress' }),
        hd(3, 'giao_lai', 'chu', '2026-12-09T10:20:00', { tu: 'content', den: 'social' }),
      ],
      ISSUE,
      [luot()],
      tenVai,
    );
    expect(ds.map((d) => d.chu)).toEqual([
      'Chủ tạo phiếu',
      'Hệ thống đổi trạng thái: Cần làm → Đang làm',
      'Chủ giao lại: Biên tập → Mạng xã hội',
      'Chấm chéo vòng 1: Kiểm định · 7/10 · Chưa đạt',
      'Chủ mở lại phiếu (tách mã quyết định RED-261209-01)',
      'Lượt chạy của Biên tập (Được giao việc): Thành công',
    ]);
    expect(new Set(ds.map((d) => d.khoa)).size).toBe(ds.length);
  });

  it('doi_trang_thai_chi_tiet', () => {
    const [d] = dongHoatDong(
      [hd(1, 'doi_trang_thai', 'chu', '2026-12-09T10:00:00', { tu: 'review', den: 'awaiting_ceo' })],
      null,
      [],
      tenVai,
    );
    expect(d.chu).toBe('Chủ đổi trạng thái: Đang chấm chéo → Chờ anh/chị duyệt');
  });

  it('loai_la', () => {
    const [d] = dongHoatDong(
      [hd(1, 'nop_ket_qua', 'content', '2026-12-09T10:00:00', { chi_tiet: 'điểm 8' })],
      null,
      [],
      tenVai,
    );
    expect(d.chu).toBe('Biên tập cập nhật phiếu — điểm 8');
  });

  it('loai_la_khong_bao_gio_lo_json', () => {
    for (const ct of ['{"ket_luan":"duyet"}', '[1,2]', '{"a":', '42']) {
      const [d] = dongHoatDong([hd(1, 'nop_ket_qua', 'content', '2026-12-09T10:00:00', { chi_tiet: ct })], null, [], tenVai);
      expect(d.chu).toBe(ct === '{"a":' ? 'Biên tập cập nhật phiếu — {"a":' : 'Biên tập cập nhật phiếu');
      expect(d.chu).not.toContain('"ket_luan"');
    }
  });

  it('cac_loai_cua_ke_hoach_2', () => {
    const t = '2026-12-09T10:00:00';
    const chu = (h: HoatDong, luot: LuotChay[] = []) => dongHoatDong([h], null, luot, tenVai).map((d) => d.chu);
    expect(chu(hd(1, 'tu_cham', 'content', t, { chi_tiet: '{"tong":8,"truc":{"a":4}}' }))).toEqual(['Biên tập tự chấm 8/10']);
    expect(chu(hd(2, 'cham_cheo', 'qa', t, { chi_tiet: '{"vong":2,"tong":7,"dat":false,"diem_sua":[]}' }))).toEqual([
      'Chấm chéo vòng 2: Kiểm định · 7/10 · Chưa đạt',
    ]);
    expect(chu(hd(3, 'duyet', 'chu', t, { den: 'done', chi_tiet: '{"ket_luan":"duyệt","ghi_chu":""}' }))).toEqual(['Chủ duyệt']);
    expect(chu(hd(4, 'duyet', 'chu', t, { chi_tiet: '{"ket_luan":"yêu cầu sửa","ghi_chu":"Thêm số liệu"}' }))).toEqual([
      'Chủ yêu cầu sửa — Thêm số liệu',
    ]);
    expect(chu(hd(5, 'luot_chay', 'content', t, { den: 'loi', chi_tiet: '{"id":99}' }))).toEqual(['Lượt chạy của Biên tập: Lỗi']);
    expect(chu(hd(6, 'chua_ai_nhan', 'hệ thống', t, { chi_tiet: '{"vai":"social","danh_thuc_id":3}' }))).toEqual([
      'Chưa ai nhận: Mạng xã hội chưa có đoạn chat đang mở',
    ]);
    expect(chu(hd(7, 'tep_bi_sua', 'hệ thống', t, { chi_tiet: 'tệp phiếu bị sửa ngoài, đã khôi phục' }))).toEqual([
      'tệp phiếu bị sửa ngoài, đã khôi phục',
    ]);
    expect(chu(hd(8, 'tao', 'he_thong', t))).toEqual(['Hệ thống tạo phiếu']);
  });

  it('khong_trung_dong', () => {
    const t = '2026-12-09T10:00:00';
    const ds = dongHoatDong(
      [
        hd(1, 'cham_cheo', 'qa', t, { chi_tiet: '{"vong":1,"tong":7,"dat":false}' }),
        hd(2, 'luot_chay', 'content', t, { den: 'thanh_cong', chi_tiet: '{"id":5}' }),
        hd(3, 'luot_chay', 'content', t, { den: 'loi', chi_tiet: '{"id":77}' }),
      ],
      ISSUE,
      [luot({ id: 5 })],
      tenVai,
    );
    expect(ds.filter((d) => d.chu.startsWith('Chấm chéo'))).toHaveLength(1);
    expect(ds.filter((d) => d.chu.startsWith('Lượt chạy'))).toHaveLength(2);
    expect(ds.map((d) => d.chu)).toContain('Lượt chạy của Biên tập: Lỗi');
  });

  it('han_hien_thi', () => {
    expect(hienHan('2026-12-09')).toBe('09/12/2026');
    expect(hienHan('2026-12-09T03:00:00Z')).toBe('09/12/2026 10:00');
    expect(hienHan('today')).toBe('Trong ngày');
    expect(hienHan('24h')).toBe('24 giờ');
    expect(hienHan('')).toBe('Chưa có');
    expect(hienHan(null)).toBe('Chưa có');
    expect(hienHan('3 ngày')).toBe('3 ngày');
  });

  it('luot_chay_co_tom_tat', () => {
    const [d] = dongHoatDong([], null, [luot({ tom_tat: 'Đã viết xong' })], tenVai);
    expect(d.chu).toBe('Lượt chạy của Biên tập (Được giao việc): Thành công — Đã viết xong');
  });
});

describe('binh luan luat', () => {
  it('binh_luan_luat', () => {
    expect(tacGiaBinhLuan(bl(1, 'chu', ''), tenVai)).toBe('Chủ');
    expect(tacGiaBinhLuan(bl(2, 'vai', 'qa'), tenVai)).toBe('Kiểm định');
    expect(tacGiaBinhLuan(bl(3, 'he_thong', ''), tenVai)).toBe('Hệ thống');
    const co = (t: TrangThai) => hienOMoLai(t);
    expect(co('done')).toBe(true);
    expect(co('cancelled')).toBe(true);
    expect(co('blocked')).toBe(false);
    expect(co('in_progress')).toBe(false);
    expect(ghiChuBinhLuan('blocked')).toBe('Bình luận sẽ mở lại phiếu thành Cần làm.');
    expect(ghiChuBinhLuan('backlog')).toBe('Phiếu đang Chờ xếp: bình luận không đánh thức ai.');
    expect(ghiChuBinhLuan('todo')).toBeNull();
    expect(cauSauBinhLuan({ mo_lai: true })).toBe('Đã mở lại phiếu.');
    expect(cauSauBinhLuan({ mo_lai: false })).toBe('Đã gửi bình luận.');
  });
});

describe('the binh luan', () => {
  const tab = (t: TrangThai, ds: BinhLuan[] | null) =>
    renderToStaticMarkup(
      <BinhLuanTab ma="261209-01" trangThai={t} binhLuan={ds} tenVai={tenVai} onGui={GUI} />,
    );

  it('the_binh_luan', () => {
    const done = tab('done', [bl(5, 'vai', 'qa')]);
    expect(done).toContain('issue-comment-5');
    expect(done).toContain('Kiểm định');
    expect(done).toContain('issue-comment-input');
    expect(done).toContain('issue-comment-send');
    expect(done).toContain('issue-comment-mo-lai');
    expect(done).toContain('Mở lại phiếu');
    expect(done).not.toMatch(/issue-comment-mo-lai[^>]*checked/);
    const blocked = tab('blocked', []);
    expect(blocked).not.toContain('issue-comment-mo-lai');
    expect(blocked).toContain('issue-comment-ghi-chu');
    expect(blocked).toContain('Bình luận sẽ mở lại phiếu thành Cần làm.');
    expect(tab('in_progress', null)).toContain('Chưa có bình luận nào.');
  });
});

describe('trang phieu', () => {
  it('trang_phieu', () => {
    const html = trang({
      theMacDinh: 'viec_con',
      phieu: phieu({ trang_thai: 'in_review', nhan_trang_thai: 'Chờ xem lại', buoc_con: 'Chờ anh/chị duyệt' }),
      viecCon: [phieu({ ma: '261209-02', tieu_de: 'Việc con một' })],
    });
    for (const t of ['issue-detail', '[261209-01]', 'Viết bài Tết', 'issue-status-chip', 'Chờ xem lại']) {
      expect(html).toContain(t);
    }
    expect(html).toMatch(/issue-status-chip[\s\S]*Chờ anh\/chị duyệt/);
    expect(html).toContain('issue-row-261209-02');
    expect(html).toContain('issue-them-viec-con');
    for (const t of ['Bình luận (', 'Việc con (', 'Hoạt động', 'Trò chuyện']) expect(html).toContain(t);
  });

  it('mo_ta_va_ket_qua', () => {
    const html = trang({ issue: ISSUE });
    expect(html).toContain('Mô tả');
    expect(html).toContain('issue-doc');
    expect(html).toContain('Nội dung kết quả');
    expect(trang({ phieu: phieu({ mo_ta: '' }) })).toContain('Chưa có mô tả.');
  });

  it('trang_phieu_luot_chay', () => {
    const co = trang({
      phieu: phieu({ dang_chay: true }),
      luotChay: [luot({ ket_qua: 'dang_chay', nhan_ket_qua: 'Đang chạy', local_id: 'local_abc' })],
    });
    expect(co).toContain('issue-live-run');
    expect(co).toContain('href="claude://claude.ai/epitaxy/local_abc"');
    expect(co).toContain('Mở đoạn chat');
    const khong = trang({ luotChay: null });
    expect(khong).not.toContain('issue-live-run');
  });

  it('chua_ai_nhan', () => {
    const ns = { ten: 'Biên tập', trang_thai: 'chua_co_doan_chat' } as NhanSu;
    const todo = trang({ phieu: phieu({ trang_thai: 'todo' }), nhanSuNhan: ns });
    expect(todo).toContain('issue-chua-ai-nhan');
    expect(todo).toContain('Chưa ai nhận: Biên tập chưa có đoạn chat đang mở');
    expect(todo).not.toContain('issue-mo-doan-chat');
    const coLink = trang({
      phieu: phieu({ trang_thai: 'todo' }),
      nhanSuNhan: { ...ns, link_doan_chat: 'claude://claude.ai/epitaxy/local_bt' } as NhanSu,
    });
    expect(coLink).toContain('issue-mo-doan-chat');
    expect(coLink).toContain('href="claude://claude.ai/epitaxy/local_bt"');
    expect(coLink).toContain('Mở đoạn chat Biên tập');
    expect(trang({ phieu: phieu({ trang_thai: 'in_progress' }), nhanSuNhan: ns })).not.toContain(
      'issue-chua-ai-nhan',
    );
  });

  it('the_hoat_dong', () => {
    const html = trang({
      theMacDinh: 'hoat_dong',
      issue: ISSUE,
      luotChay: [luot()],
      hoatDong: [hd(1, 'tao', 'chu', '2026-12-09T10:00:00')],
    });
    expect(html).toContain('Chủ tạo phiếu');
    expect(html).toContain('Chấm chéo vòng 1: Kiểm định · 7/10 · Chưa đạt');
    expect(html).toContain('Lượt chạy của Biên tập (Được giao việc): Thành công');
  });

  it('phieu_chua_tai', () => {
    expect(trang({ phieu: null })).toContain('issue-detail');
  });
});
