// typescript ~5.9 / pixel-office/webview-ui/test/portalV2GiaoViec.test.tsx / vitest
import type { DuAn, KetQuaGiao, NhanSu } from '@v2/api/phieuApi.js';
import {
  cauGoiY,
  cauSauKhiGiao,
  chuHan,
  coTheGiao,
  datHan,
  datHoiLai,
  datNoiDung,
  dienMau,
  duAnMacDinh,
  formBanDau,
  type FormGiaoViec,
  KHOA_NHAP,
  loiForm,
  luuNhap,
  nenHoiLai,
  nguoiNhanMacDinh,
  nutMoDoanChat,
  tachTieuDe,
  thanGiao,
  thieuY,
  tomTatTuyChon,
} from '@v2/features/giao-viec/giaoViec.js';
import { GiaoViecDialog, GiaoViecForm } from '@v2/features/giao-viec/GiaoViecDialog.js';
import { GOAL_TEMPLATES, MAU_CAU, SAU_DONG_BAN_DAU } from '@v2/features/giao-viec/mauMucTieu.js';
import { ThongBaoDaGiao } from '@v2/features/giao-viec/ThongBaoDaGiao.js';
import { coHopThoaiMo, dangGoChu, lamPhimGiaoViec, phimTatBat } from '@v2/lib/phimTat.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const vai = (slug: string, active: boolean) =>
  ({ slug, display_name: slug, tier: 't', department_name: 'd', model: 'm', active }) as RosterRoleItem;
const roster = [vai('ceo', true), vai('content', true), vai('video', false)];
const duAnDs = [
  { id: 1, ten: 'Khởi tạo', dac_biet: 'khoi_tao' },
  { id: 2, ten: 'Tết', dac_biet: '' },
] as DuAn[];

function form(riêng: Partial<FormGiaoViec> = {}): FormGiaoViec {
  return {
    ...formBanDau(roster, duAnDs, null),
    noiDung: 'Viết 3 bài',
    ...riêng,
  };
}

describe('giao việc: luật thuần', () => {
  it('nguoi_nhan_mac_dinh', () => {
    expect(nguoiNhanMacDinh(roster, 'content')).toBe('content');
    expect(nguoiNhanMacDinh(roster, 'video')).toBe('ceo');
    expect(nguoiNhanMacDinh(roster, 'ceo', 'content')).toBe('content');
    expect(nguoiNhanMacDinh([vai('content', true), vai('video', false)], null)).toBe('content');
    expect(nguoiNhanMacDinh([], null)).toBe('');
  });

  it('du_an_mac_dinh', () => {
    expect(duAnMacDinh(duAnDs, '2')).toBe(2);
    expect(duAnMacDinh(duAnDs, '9')).toBeNull();
    expect(duAnMacDinh(duAnDs, '1')).toBeNull();
    expect(duAnMacDinh(duAnDs, 'x')).toBeNull();
    expect(duAnMacDinh(duAnDs, '2', null)).toBeNull();
    expect(duAnMacDinh(duAnDs, null, 2)).toBe(2);
  });

  it('form_ban_dau_dien_san_6_dong_ngan_sach_0', () => {
    const f = formBanDau(roster, duAnDs, { getItem: (k) => (k === 'vn_v2_giao_viec_nguoi_nhan' ? 'content' : null) });
    expect(f.nguoiNhan).toBe('content');
    expect(f.sauDong).toEqual(SAU_DONG_BAN_DAU);
    expect(f.sauDong.nganSach).toBe('0');
    expect(f.trangThai).toBe('todo');
    expect(f.noiDung).toBe('');
    expect(f.han).toBe('khong_gap');
    expect(f.gap).toBe(false);
    expect(f.tuyChonMo).toBe(false);
    expect(f.hoiLai).toBe(true);
    expect(f.hoiLaiTay).toBe(false);
    const g = formBanDau(roster, duAnDs, null, { nguoiNhan: 'ceo', moSauDong: true });
    expect(g.sauDongMo).toBe(true);
    expect(g.tuyChonMo).toBe(true);
  });

  it('form_ban_dau_doc_ban_nhap_trong_phien', () => {
    const cau = 'Làm 3 video về nỗi đau khách để ra đơn, đăng Reels, xong trước thứ 6';
    const phien = { getItem: (k: string) => (k === KHOA_NHAP ? cau : null) };
    const f = formBanDau(roster, duAnDs, null, undefined, phien);
    expect(f.noiDung).toBe(cau);
    expect(f.hoiLai).toBe(false);
    const hong = { getItem: () => { throw new Error('chặn'); } };
    expect(formBanDau(roster, duAnDs, null, undefined, hong).noiDung).toBe('');
  });

  it('luu_nhap_ghi_va_xoa', () => {
    const kho = new Map<string, string>();
    const phien = {
      setItem: (k: string, v: string) => void kho.set(k, v),
      removeItem: (k: string) => void kho.delete(k),
    };
    luuNhap(phien, 'Làm clip');
    expect(kho.get(KHOA_NHAP)).toBe('Làm clip');
    luuNhap(phien, '   ');
    expect(kho.has(KHOA_NHAP)).toBe(false);
    luuNhap(null, 'x');
    const hong = { setItem: () => { throw new Error('đầy'); }, removeItem: () => {} };
    expect(() => luuNhap(hong, 'x')).not.toThrow();
  });

  it('tach_tieu_de_mot_dong', () => {
    expect(tachTieuDe('Làm clip')).toEqual({ tieuDe: 'Làm clip', moTa: '' });
    expect(tachTieuDe('   Làm    clip\tnhanh  ')).toEqual({ tieuDe: 'Làm clip nhanh', moTa: '' });
    expect(tachTieuDe('')).toEqual({ tieuDe: '', moTa: '' });
    expect(tachTieuDe(' \n \n ')).toEqual({ tieuDe: '', moTa: '' });
  });

  it('tach_tieu_de_nhieu_dong', () => {
    const kq = tachTieuDe('\n\n  Làm clip  \r\nquay ở quán   \n\nđăng TikTok\n');
    expect(kq.tieuDe).toBe('Làm clip');
    expect(kq.moTa).toBe('Làm clip\nquay ở quán\n\nđăng TikTok');
  });

  it('tach_tieu_de_dong_dau_dai_cat_o_ranh_gioi_tu', () => {
    const dong =
      'Làm ba video ngắn về nỗi đau của khách hàng khi mua cà phê rang mộc ở quán để ra đơn trong tháng mười hai';
    expect(dong.length).toBeGreaterThan(80);
    const kq = tachTieuDe(dong);
    expect(kq.tieuDe.endsWith('…')).toBe(true);
    const than = kq.tieuDe.slice(0, -1);
    expect(than.length).toBeLessThanOrEqual(80);
    expect(dong.startsWith(than)).toBe(true);
    expect(dong[than.length]).toBe(' ');
    expect(kq.moTa).toBe(dong);
    const tu = 'a'.repeat(120);
    expect(tachTieuDe(tu).tieuDe).toBe('a'.repeat(80) + '…');
  });

  it('tach_tieu_de_nfc', () => {
    const kq = tachTieuDe('Viết 3 bài\nGiọng vui'.normalize('NFD'));
    expect(kq.tieuDe).toBe('Viết 3 bài'.normalize('NFC'));
    expect(kq.moTa).toBe('Viết 3 bài\nGiọng vui'.normalize('NFC'));
  });

  const MO_HO = 'Làm clip';
  const DU_Y = 'Làm 3 video về nỗi đau khách để ra đơn, đăng Reels, xong trước thứ 6';

  it('nen_hoi_lai', () => {
    expect(nenHoiLai(MO_HO)).toBe(true);
    expect(nenHoiLai(DU_Y)).toBe(false);
    expect(nenHoiLai(DU_Y.normalize('NFD'))).toBe(false);
    expect(nenHoiLai('')).toBe(true);
    // Đủ dài nhưng không có mục đích, hạn hay số lượng: vẫn hỏi lại.
    expect(nenHoiLai('Viết bài giới thiệu sản phẩm cà phê rang mộc của quán mình thật hay và thật hấp dẫn')).toBe(true);
    // Đủ dài, có mục đích: không hỏi.
    expect(nenHoiLai('Viết bài giới thiệu cà phê rang mộc của quán mình để khách quen quay lại mua thêm')).toBe(false);
    // Đủ dài, có hạn: không hỏi.
    expect(nenHoiLai('Viết bài giới thiệu cà phê rang mộc của quán mình, cần xong trong tuần sau nhé anh')).toBe(false);
    // "để" phải là một từ: "đểu" không tính.
    expect(nenHoiLai('Viết bài giới thiệu cà phê rang mộc thật đểu, giọng tự nhiên như người quen nói chuyện')).toBe(true);
  });

  it('thieu_y', () => {
    expect(thieuY(MO_HO)).toEqual(['để làm gì?', 'cho ai?', 'khi nào xong?']);
    expect(thieuY(DU_Y)).toEqual([]);
    expect(thieuY('')).toEqual([]);
    expect(thieuY('Làm clip để ra đơn')).toEqual(['cho ai?', 'khi nào xong?']);
    expect(thieuY('Làm clip', true)).toEqual(['để làm gì?', 'cho ai?']);
    expect(thieuY('Làm clip cho khách mới, xong trước 15/12')).toEqual(['để làm gì?']);
  });

  it('cau_goi_y', () => {
    expect(cauGoiY(MO_HO, false)).toBe('Nên thêm: để làm gì? cho ai? khi nào xong?');
    expect(cauGoiY(DU_Y, false)).toBeNull();
    expect(cauGoiY('', false)).toBeNull();
    expect(cauGoiY(MAU_CAU[0].cau, false)).toContain('[ ]');
  });

  it('dien_mau', () => {
    const [a, b] = [MAU_CAU[0].cau, MAU_CAU[1].cau];
    expect(dienMau('', a)).toBe(a);
    expect(dienMau('   \n', a)).toBe(a);
    expect(dienMau(a, b)).toBe(b);
    expect(dienMau('Quán cà phê rang mộc  \n', a)).toBe('Quán cà phê rang mộc\n' + a);
    expect(MAU_CAU.map((m) => m.nhan)).toEqual(['Làm video', 'Bài Fanpage', 'Quảng cáo', 'Nghiên cứu đối thủ']);
  });

  it('chu_han', () => {
    const thu5 = new Date(2026, 11, 10, 9, 0);
    const thu2 = new Date(2026, 11, 7, 9, 0);
    const cn = new Date(2026, 11, 13, 9, 0);
    expect(chuHan('khong_gap', thu5)).toBe('');
    expect(chuHan('hom_nay', thu5)).toBe('Hôm nay (10/12/2026)');
    expect(chuHan('3_ngay', thu2)).toBe('3 ngày (đến 10/12/2026)');
    expect(chuHan('3_ngay', new Date(2026, 11, 30))).toBe('3 ngày (đến 02/01/2027)');
    expect(chuHan('tuan_nay', thu2)).toBe('Tuần này (đến Chủ nhật 13/12/2026)');
    expect(chuHan('tuan_nay', cn)).toBe('Tuần này (đến Chủ nhật 13/12/2026)');
  });

  it('dat_noi_dung_tu_bat_tat_hoi_lai_cho_toi_khi_bam_tay', () => {
    let f = form({ noiDung: '' });
    f = datNoiDung(f, MO_HO);
    expect(f.hoiLai).toBe(true);
    f = datNoiDung(f, DU_Y);
    expect(f.hoiLai).toBe(false);
    f = datHoiLai(f, true);
    expect(f.hoiLaiTay).toBe(true);
    f = datNoiDung(f, DU_Y + ' thêm chữ');
    expect(f.hoiLai).toBe(true);
    f = datHoiLai(f, false);
    f = datNoiDung(f, MO_HO);
    expect(f.hoiLai).toBe(false);
  });

  it('dat_han_ghi_ca_o_han_6_dong', () => {
    const now = new Date(2026, 11, 10);
    const f = datHan(form(), 'hom_nay', now);
    expect(f.han).toBe('hom_nay');
    expect(f.sauDong.han).toBe('Hôm nay (10/12/2026)');
    expect(datHan(f, 'khong_gap', now).sauDong.han).toBe(SAU_DONG_BAN_DAU.han);
  });

  it('than_giao_thuong', () => {
    const f = form({
      noiDung: 'Viết 3 bài'.normalize('NFD'),
      nguoiNhan: 'content',
      trangThai: 'backlog',
      duAnId: 2,
    });
    const than = thanGiao(f);
    expect(than).toEqual({
      tieu_de: 'Viết 3 bài'.normalize('NFC'),
      mo_ta: '',
      nguoi_nhan: 'content',
      uu_tien: 'medium',
      du_an_id: 2,
      phieu_cha: null,
      trang_thai: 'backlog',
    });
    expect('sau_dong' in than).toBe(false);
    // Việc giao vai khác CEO: không mang yêu cầu hỏi lại dù ô đang bật.
    expect('hoi_lai' in thanGiao({ ...f, hoiLai: true })).toBe(false);
  });

  it('than_giao_nhieu_dong_tach_tieu_de_mo_ta', () => {
    const than = thanGiao(form({ noiDung: 'Làm clip\nquay ở quán' }));
    expect(than.tieu_de).toBe('Làm clip');
    expect(than.mo_ta).toBe('Làm clip\nquay ở quán');
  });

  it('than_giao_hoi_lai_han_gap', () => {
    const now = new Date(2026, 11, 10);
    const f = form({ nguoiNhan: 'ceo', noiDung: MO_HO, hoiLai: true, han: 'hom_nay', gap: true });
    const than = thanGiao(f, now);
    expect(than.hoi_lai).toBe(true);
    expect(than.han).toBe('Hôm nay (10/12/2026)');
    expect(than.uu_tien).toBe('critical');
    const tat = thanGiao({ ...f, hoiLai: false, han: 'khong_gap', gap: false }, now);
    expect('hoi_lai' in tat).toBe(false);
    expect('han' in tat).toBe(false);
    expect(tat.uu_tien).toBe('medium');
  });

  it('than_giao_ceo_sau_dong_giu_nhu_cu', () => {
    const f = form({
      nguoiNhan: 'ceo',
      sauDongMo: true,
      hoiLai: true,
      han: 'hom_nay',
      sauDong: { ...SAU_DONG_BAN_DAU, nganSach: '500000' },
    });
    const than = thanGiao(f);
    expect(than.sau_dong).toEqual({
      muc_tieu: 'Viết 3 bài',
      han: SAU_DONG_BAN_DAU.han,
      ngan_sach_vnd: 500000,
      rang_buoc: SAU_DONG_BAN_DAU.rangBuoc,
      xong_khi: SAU_DONG_BAN_DAU.xongKhi,
      can_toi_duyet: SAU_DONG_BAN_DAU.canDuyet,
    });
    expect(than.sau_dong?.muc_tieu).toBe(than.tieu_de);
    expect(than.mo_ta).toBe('');
    expect('hoi_lai' in than).toBe(false);
    expect('han' in than).toBe(false);
    expect(thanGiao(form({ nguoiNhan: 'ceo', sauDongMo: true })).sau_dong?.ngan_sach_vnd).toBe(0);
    expect('sau_dong' in thanGiao({ ...f, sauDongMo: false })).toBe(false);
    expect('sau_dong' in thanGiao({ ...f, nguoiNhan: 'content' })).toBe(false);
    // Mục tiêu dài nhiều dòng: giữ đủ ý trong muc_tieu, tiêu đề vẫn ngắn.
    const dai = thanGiao({ ...f, noiDung: GOAL_TEMPLATES[0].mucTieu + '\nđăng Reels' });
    expect(dai.sau_dong?.muc_tieu).toBe(GOAL_TEMPLATES[0].mucTieu + ' đăng Reels');
    expect(dai.tieu_de.length).toBeLessThanOrEqual(81);
  });

  it('loi_form_va_co_the_giao', () => {
    expect(loiForm(form({ noiDung: '   ' }))).toBeNull();
    expect(coTheGiao(form({ noiDung: '   ' }))).toBe(false);
    expect(coTheGiao(form({ noiDung: 'Làm clip' }))).toBe(true);
    const sd = (nganSach: string) =>
      form({ nguoiNhan: 'ceo', sauDongMo: true, sauDong: { ...SAU_DONG_BAN_DAU, nganSach } });
    expect(loiForm(sd('-1'))).toBe('Ngân sách phải là số không âm');
    expect(loiForm(sd('abc'))).toBe('Ngân sách phải là số không âm');
    expect(loiForm(sd('100'))).toBeNull();
    expect(loiForm(form())).toBeNull();
  });

  it('tom_tat_tuy_chon', () => {
    expect(tomTatTuyChon(form(), duAnDs)).toEqual([]);
    expect(tomTatTuyChon(form({ duAnId: 2, trangThai: 'backlog' }), duAnDs)).toEqual(['Dự án Tết', 'Chờ xếp']);
    expect(tomTatTuyChon(form({ nguoiNhan: 'ceo', sauDongMo: true }), duAnDs)).toEqual(['Mục tiêu 6 dòng']);
    expect(tomTatTuyChon(form({ nguoiNhan: 'content', sauDongMo: true }), duAnDs)).toEqual([]);
  });

  it('cau_sau_khi_giao', () => {
    const phieu = { ok: true, loai: 'phieu', phieu: { ma: '261209-04' } } as unknown as KetQuaGiao;
    expect(cauSauKhiGiao(phieu, form())).toEqual(['Đã giao 261209-04']);
    expect(cauSauKhiGiao(phieu, form({ trangThai: 'backlog' }))).toContain('Chờ xếp: chưa đánh thức ai.');
    const ns = (trang_thai: NhanSu['trang_thai']) => ({ ten: 'Biên tập', trang_thai }) as NhanSu;
    expect(cauSauKhiGiao(phieu, form(), ns('tam_dung')).join('|')).toContain('đang tạm dừng');
    expect(cauSauKhiGiao(phieu, form(), ns('chua_co_doan_chat'))).toContain(
      'Chưa ai nhận: Biên tập chưa có đoạn chat đang mở.',
    );
    const mt = { ok: true, loai: 'muc_tieu', ma_phieu: ['a', 'b'], muc_tieu_id: 1 } as KetQuaGiao;
    expect(cauSauKhiGiao(mt, form())[0]).toBe('Đã giao a, b');
    const rong = { ok: true, loai: 'muc_tieu', ma_phieu: [], muc_tieu_id: null } as KetQuaGiao;
    expect(cauSauKhiGiao(rong, form())[0]).toBe('Đã giao mục tiêu cho CEO');
  });

  it('nut_mo_doan_chat_khi_chua_ai_nhan', () => {
    const link = 'claude://claude.ai/epitaxy/local_c-1';
    const ns = (trang_thai: NhanSu['trang_thai'], link_doan_chat: string | null) =>
      ({ ten: 'Content', trang_thai, link_doan_chat }) as NhanSu;
    expect(nutMoDoanChat(ns('chua_co_doan_chat', link))).toEqual({ nhan: 'Mở đoạn chat Content', href: link });
    expect(nutMoDoanChat(ns('ranh', link))).toBeNull();
    expect(nutMoDoanChat(ns('chua_co_doan_chat', null))).toBeNull();
    expect(nutMoDoanChat(ns('chua_co_doan_chat', 'https://evil.example/x'))).toBeNull();
    expect(nutMoDoanChat(ns('chua_co_doan_chat', 'claude://claude.ai/epitaxy/local_x"><script>'))).toBeNull();
    expect(nutMoDoanChat(null)).toBeNull();
  });

  it('thong_bao_da_giao_co_nut_mo_doan_chat', () => {
    const link = 'claude://claude.ai/epitaxy/local_c-1';
    const html = renderToStaticMarkup(
      <ThongBaoDaGiao
        dong={['Đã giao 261210-01', 'Chưa ai nhận: Content chưa có đoạn chat đang mở.']}
        ma="261210-01"
        moDoanChat={{ nhan: 'Mở đoạn chat Content', href: link }}
        onMoPhieu={() => {}}
        onDong={() => {}}
      />,
    );
    expect(html).toContain('giao-viec-thong-bao');
    expect(html).toContain('Chưa ai nhận: Content chưa có đoạn chat đang mở.');
    expect(html).toMatch(/data-testid="giao-viec-mo-doan-chat"[^>]*href="claude:\/\/claude.ai\/epitaxy\/local_c-1"|href="claude:\/\/claude.ai\/epitaxy\/local_c-1"[^>]*data-testid="giao-viec-mo-doan-chat"/);
    expect(html).toContain('Mở đoạn chat Content');
    expect(html).toContain('Mở phiếu 261210-01');
    const khong = renderToStaticMarkup(
      <ThongBaoDaGiao dong={['Đã giao 261210-01']} ma="261210-01" moDoanChat={null} onMoPhieu={() => {}} onDong={() => {}} />,
    );
    expect(khong).not.toContain('giao-viec-mo-doan-chat');
  });
});

describe('phím C', () => {
  const co = { metaKey: false, ctrlKey: false, altKey: false, dangGo: false, coHopThoai: false };
  it('phim_c_chi_khi_duoc_phep', () => {
    expect(lamPhimGiaoViec({ ...co, key: 'c' })).toBe(true);
    expect(lamPhimGiaoViec({ ...co, key: 'C' })).toBe(true);
    expect(lamPhimGiaoViec({ ...co, key: 'c', ctrlKey: true })).toBe(false);
    expect(lamPhimGiaoViec({ ...co, key: 'c', metaKey: true })).toBe(false);
    expect(lamPhimGiaoViec({ ...co, key: 'c', altKey: true })).toBe(false);
    expect(lamPhimGiaoViec({ ...co, key: 'c', dangGo: true })).toBe(false);
    expect(lamPhimGiaoViec({ ...co, key: 'c', coHopThoai: true })).toBe(false);
    expect(lamPhimGiaoViec({ ...co, key: 'x' })).toBe(false);
    expect(phimTatBat('chu', 'crm')).toBe(false);
    expect(phimTatBat('tasks', 'spatial')).toBe(false);
    expect(phimTatBat('tasks', 'crm_pip')).toBe(true);
  });

  it('co_hop_thoai_mo_gom_dialog_alertdialog_listbox_menu', () => {
    const goc = (...vaiTro: string[]) =>
      ({
        querySelector: (sel: string) => (vaiTro.some((v) => sel.includes('[role="' + v + '"]')) ? {} : null),
      }) as unknown as ParentNode;
    for (const v of ['dialog', 'alertdialog', 'listbox', 'menu']) {
      expect(coHopThoaiMo(goc(v)), v).toBe(true);
    }
    expect(coHopThoaiMo(goc())).toBe(false);
  });

  it('dang_go_chu_nhan_o_nhap_va_bo_qua_the_thuong', () => {
    expect(dangGoChu(null)).toBe(false);
    for (const tagName of ['INPUT', 'TEXTAREA', 'SELECT']) {
      expect(dangGoChu({ tagName } as unknown as EventTarget), tagName).toBe(true);
    }
    expect(dangGoChu({ tagName: 'DIV', isContentEditable: true } as unknown as EventTarget)).toBe(true);
    expect(dangGoChu({ tagName: 'DIV', isContentEditable: false } as unknown as EventTarget)).toBe(false);
  });
});

describe('giao việc: giao diện', () => {
  const props = {
    roster,
    duAn: duAnDs,
    dangGui: false,
    loi: null,
    onChange: vi.fn(),
    onGiao: vi.fn(),
    onHuy: vi.fn(),
  };
  const ve = (f: FormGiaoViec, them: Partial<typeof props> = {}) =>
    renderToStaticMarkup(<GiaoViecForm {...props} {...them} form={f} />);
  const nutGiaoTat = /<button[^>]*disabled=""[^>]*data-testid="giao-viec-gui"|<button[^>]*data-testid="giao-viec-gui"[^>]*disabled=""/;

  it('mot_o_nhap_chinh_va_chip_mac_dinh', () => {
    const html = ve(form({ nguoiNhan: 'ceo', noiDung: '' }));
    expect(html.match(/<textarea/g)?.length).toBe(1);
    expect(html).not.toMatch(/<input(?![^>]*aria-hidden="true")/);
    expect(html).toContain('data-testid="giao-viec-noi-dung"');
    expect(html).toContain('Anh/chị cần đội AI làm gì?');
    for (const id of ['giao-viec-nguoi-nhan', 'giao-viec-han', 'giao-viec-gap', 'giao-viec-hoi-lai', 'giao-viec-tuy-chon']) {
      expect(html, id).toContain(`data-testid="${id}"`);
    }
    expect(html).toContain('Giao cho');
    expect(html).toContain('Không gấp');
    expect(html).toContain('CEO hỏi lại cho rõ trước khi làm');
    expect(html).not.toContain('giao-viec-tieu-de');
    expect(html).not.toContain('giao-viec-mo-ta');
    expect(html).not.toContain('giao-viec-uu-tien');
  });

  it('o_rong_nut_giao_tat_khong_bao_loi', () => {
    const html = ve(form({ noiDung: '' }));
    expect(html).toMatch(nutGiaoTat);
    expect(html).not.toContain('Cần tiêu đề');
    expect(html).not.toContain('giao-viec-loi');
    expect(html).not.toContain('Nên thêm');
    expect(ve(form({ noiDung: 'Làm clip' }))).not.toMatch(nutGiaoTat);
    expect(ve(form(), { dangGui: true })).toMatch(nutGiaoTat);
  });

  it('them_tuy_chon_thu_gon_san', () => {
    const html = ve(form({ nguoiNhan: 'ceo' }));
    expect(html).toContain('Thêm tuỳ chọn');
    expect(html).toMatch(/data-testid="giao-viec-tuy-chon"[^>]*aria-expanded="false"|aria-expanded="false"[^>]*data-testid="giao-viec-tuy-chon"/);
    for (const id of ['giao-viec-du-an', 'giao-viec-trang-thai', 'giao-viec-sau-dong-toggle', 'giao-viec-ngan-sach']) {
      expect(html, id).not.toContain(`data-testid="${id}"`);
    }
    const tom = ve(form({ duAnId: 2, trangThai: 'backlog' }));
    expect(tom).toContain('Dự án Tết');
  });

  it('nut_goi_y_va_goi_y_tuc_thi', () => {
    const html = ve(form({ noiDung: 'Làm clip' }));
    MAU_CAU.forEach((m, i) => {
      expect(html).toContain(`data-testid="giao-viec-mau-${i}"`);
      expect(html).toContain(m.nhan);
    });
    expect(html).toContain('Nên thêm: để làm gì? cho ai? khi nào xong?');
    expect(ve(form({ noiDung: 'Làm 3 video về nỗi đau khách để ra đơn, đăng Reels, xong trước thứ 6' }))).not.toContain(
      'Nên thêm',
    );
  });

  it('hoi_lai_chi_khi_giao_ceo_va_khong_6_dong', () => {
    expect(ve(form({ nguoiNhan: 'content' }))).not.toContain('giao-viec-hoi-lai');
    const bat = ve(form({ nguoiNhan: 'ceo', hoiLai: true }));
    expect(bat).toMatch(/data-testid="giao-viec-hoi-lai"[^>]*aria-checked="true"|aria-checked="true"[^>]*data-testid="giao-viec-hoi-lai"/);
    expect(ve(form({ nguoiNhan: 'ceo', sauDongMo: true, tuyChonMo: true }))).not.toContain('giao-viec-hoi-lai');
  });

  it('gap_bat_hien_ro', () => {
    expect(ve(form({ gap: true }))).toMatch(/data-testid="giao-viec-gap"[^>]*aria-pressed="true"|aria-pressed="true"[^>]*data-testid="giao-viec-gap"/);
  });

  it('tuy_chon_mo_ve_6_dong_nhu_cu', () => {
    const html = ve(form({ nguoiNhan: 'ceo', sauDongMo: true, tuyChonMo: true }));
    for (const id of [
      'giao-viec-du-an',
      'giao-viec-trang-thai',
      'giao-viec-sau-dong-toggle',
      'giao-viec-sau-dong-han',
      'giao-viec-ngan-sach',
      'giao-viec-rang-buoc',
      'giao-viec-xong-khi',
      'giao-viec-can-duyet',
    ]) {
      expect(html, id).toContain(`data-testid="${id}"`);
    }
    for (const t of GOAL_TEMPLATES) expect(html).toContain(t.label.replace(/&/g, '&amp;'));
    expect(html).toContain('Cần làm');
    expect(html).toContain('Chờ xếp');
    expect(html).not.toContain('giao-viec-lan-do');

    const lanDo = ve(
      form({ nguoiNhan: 'ceo', sauDongMo: true, tuyChonMo: true, sauDong: { ...SAU_DONG_BAN_DAU, nganSach: '1000000' } }),
    );
    expect(lanDo).toContain('giao-viec-lan-do');

    const thuong = ve(form({ nguoiNhan: 'content', tuyChonMo: true }));
    expect(thuong).toContain('giao-viec-du-an');
    expect(thuong).not.toContain('giao-viec-sau-dong-toggle');
  });

  it('loi_hien_khi_co', () => {
    expect(ve(form(), { loi: 'Ngân sách phải là số không âm' })).toContain('giao-viec-loi');
  });

  it('hop_tat_khong_ve_gi', () => {
    const html = renderToStaticMarkup(
      <GiaoViecDialog
        mau={null}
        roster={roster}
        duAn={duAnDs}
        nhanSu={[]}
        renderInlineForSsr
        onClose={vi.fn()}
        onDaGiao={vi.fn()}
      />,
    );
    expect(html).toBe('');
  });

  it('hop_mo_hien_form', () => {
    const html = renderToStaticMarkup(
      <GiaoViecDialog
        mau={{}}
        roster={roster}
        duAn={duAnDs}
        nhanSu={[]}
        renderInlineForSsr
        onClose={vi.fn()}
        onDaGiao={vi.fn()}
      />,
    );
    expect(html).toContain('giao-viec-noi-dung');
    expect(html).toContain('Giao việc');
  });
});
