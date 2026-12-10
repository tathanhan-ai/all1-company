// typescript ~5.9 / pixel-office/webview-ui/test/portalV2GiaoViec.test.tsx / vitest
import type { DuAn, KetQuaGiao, NhanSu } from '@v2/api/phieuApi.js';
import {
  cauSauKhiGiao,
  duAnMacDinh,
  formBanDau,
  type FormGiaoViec,
  loiForm,
  nguoiNhanMacDinh,
  nutMoDoanChat,
  thanGiao,
} from '@v2/features/giao-viec/giaoViec.js';
import { GiaoViecDialog, GiaoViecForm } from '@v2/features/giao-viec/GiaoViecDialog.js';
import { GOAL_TEMPLATES, SAU_DONG_BAN_DAU } from '@v2/features/giao-viec/mauMucTieu.js';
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
    tieuDe: 'Viết 3 bài',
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
    const g = formBanDau(roster, duAnDs, null, { nguoiNhan: 'ceo', moSauDong: true });
    expect(g.sauDongMo).toBe(true);
  });

  it('than_giao_thuong', () => {
    const f = form({
      tieuDe: 'Viết 3 bài'.normalize('NFD'),
      nguoiNhan: 'content',
      trangThai: 'backlog',
      duAnId: 2,
    });
    const than = thanGiao(f);
    expect(than).toEqual({
      tieu_de: 'Viết 3 bài'.normalize('NFC'),
      mo_ta: f.moTa,
      nguoi_nhan: 'content',
      uu_tien: 'medium',
      du_an_id: 2,
      phieu_cha: null,
      trang_thai: 'backlog',
    });
    expect('sau_dong' in than).toBe(false);
  });

  it('than_giao_ceo_sau_dong', () => {
    const f = form({
      nguoiNhan: 'ceo',
      sauDongMo: true,
      sauDong: { ...SAU_DONG_BAN_DAU, nganSach: '500000' },
    });
    const than = thanGiao(f);
    expect(than.sau_dong?.ngan_sach_vnd).toBe(500000);
    expect(than.sau_dong?.muc_tieu).toBe(than.tieu_de);
    expect(than.mo_ta).toBe('');
    expect('sau_dong' in thanGiao({ ...f, sauDongMo: false })).toBe(false);
    expect('sau_dong' in thanGiao({ ...f, nguoiNhan: 'content' })).toBe(false);
  });

  it('loi_form', () => {
    expect(loiForm(form({ tieuDe: '   ' }))).toBe('Cần tiêu đề');
    expect(loiForm(form({ tieuDe: 'a'.repeat(201) }))).toBe('Tiêu đề tối đa 200 ký tự');
    const sd = (nganSach: string) =>
      form({ nguoiNhan: 'ceo', sauDongMo: true, sauDong: { ...SAU_DONG_BAN_DAU, nganSach } });
    expect(loiForm(sd('-1'))).toBe('Ngân sách phải là số không âm');
    expect(loiForm(sd('abc'))).toBe('Ngân sách phải là số không âm');
    expect(loiForm(sd('100'))).toBeNull();
    expect(loiForm(form())).toBeNull();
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

  it('form_ve_dung_o', () => {
    const html = renderToStaticMarkup(
      <GiaoViecForm {...props} form={form({ nguoiNhan: 'ceo', sauDongMo: true })} />,
    );
    for (const id of [
      'giao-viec-tieu-de',
      'giao-viec-nguoi-nhan',
      'giao-viec-uu-tien',
      'giao-viec-du-an',
      'giao-viec-trang-thai',
      'giao-viec-sau-dong-toggle',
      'giao-viec-han',
      'giao-viec-ngan-sach',
      'giao-viec-rang-buoc',
      'giao-viec-xong-khi',
      'giao-viec-can-duyet',
      'giao-viec-gui',
    ]) {
      expect(html, id).toContain(`data-testid="${id}"`);
    }
    for (const t of GOAL_TEMPLATES) expect(html).toContain(t.label.replace(/&/g, '&amp;'));
    expect(html).toContain('Cần làm');
    expect(html).toContain('Chờ xếp');
    expect(html).not.toContain('giao-viec-lan-do');
    expect(html).not.toContain('giao-viec-mo-ta');

    const lanDo = renderToStaticMarkup(
      <GiaoViecForm
        {...props}
        form={form({
          nguoiNhan: 'ceo',
          sauDongMo: true,
          sauDong: { ...SAU_DONG_BAN_DAU, nganSach: '1000000' },
        })}
      />,
    );
    expect(lanDo).toContain('giao-viec-lan-do');

    const thuong = renderToStaticMarkup(<GiaoViecForm {...props} form={form({ nguoiNhan: 'content' })} />);
    expect(thuong).not.toContain('giao-viec-sau-dong-toggle');
    expect(thuong).toContain('giao-viec-mo-ta');

    const dangGui = renderToStaticMarkup(<GiaoViecForm {...props} dangGui form={form()} />);
    expect(dangGui).toMatch(/<button[^>]*disabled=""[^>]*data-testid="giao-viec-gui"|<button[^>]*data-testid="giao-viec-gui"[^>]*disabled=""/);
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
    expect(html).toContain('giao-viec-tieu-de');
  });
});
