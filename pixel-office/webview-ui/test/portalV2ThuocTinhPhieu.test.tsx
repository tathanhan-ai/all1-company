// typescript ~5.9 / pixel-office/webview-ui/test/portalV2ThuocTinhPhieu.test.tsx / vitest
import type { PhieuDto } from '@v2/api/phieuApi.js';
import { IssueProperties } from '@v2/features/properties/IssueProperties.js';
import { NutPhanQuyet } from '@v2/features/properties/NutPhanQuyet.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { RosterRoleItem } from '../src/vn/vnOfficeDrawerHelpers.js';

const NOOP = () => undefined;

function phieu(o: Partial<PhieuDto> = {}): PhieuDto {
  return {
    ma: '261209-01',
    tieu_de: 'Viết bài Tết',
    mo_ta: '',
    trang_thai: 'in_review',
    nhan_trang_thai: 'Chờ xem lại',
    buoc_con: 'Chờ anh/chị duyệt',
    bi_tra_ve: false,
    trang_thai_goc: 'awaiting_ceo',
    uu_tien: 'medium',
    nhan_uu_tien: 'Vừa',
    nguoi_nhan: 'content',
    ten_nguoi_nhan: 'Biên tập',
    nguoi_cham: 'qa',
    ten_nguoi_cham: 'Kiểm định',
    nguoi_tao: 'chu',
    du_an_id: 1,
    muc_tieu_id: null,
    phieu_cha: null,
    chan_boi: null,
    loai_phieu: 'task',
    loai_viec: null,
    lan_do: true,
    decision_id: 'RED-1',
    han: '',
    ngan_sach: 1500000,
    diem_tu_cham: 8,
    diem_cham_cheo: 9,
    vong_cham: 1,
    link_van_hanh: null,
    tao_luc: '2026-12-09T01:00:00+00:00',
    bat_dau_luc: null,
    xong_luc: null,
    cap_nhat_luc: '2026-12-09T02:00:00+00:00',
    so_binh_luan: 0,
    so_viec_con: 0,
    dang_chay: false,
    ...o,
  };
}

const ROSTER: RosterRoleItem[] = [
  { slug: 'content', display_name: 'Biên tập', tier: 'specialist', department_name: 'Nội dung', model: 'x', active: true },
  { slug: 'qa', display_name: 'Kiểm định', tier: 'specialist', department_name: 'QA', model: 'x', active: true },
];

function ve(p: PhieuDto | null, o: Partial<Parameters<typeof IssueProperties>[0]> = {}) {
  return renderToStaticMarkup(
    <IssueProperties
      ma="261209-01"
      phieu={p}
      roster={ROSTER}
      duAn={[{ id: 1, ten: 'Tết', mau: 'blue', mo_ta: '', trang_thai: 'dang_chay', thu_muc: '', dac_biet: '', tao_luc: '' }]}
      mucTieu={[]}
      desktopOnline
      onJumpToAgentDesk={NOOP}
      onOpenAgent={NOOP}
      onOpenIssue={NOOP}
      onDone={NOOP}
      {...o}
    />,
  );
}

describe('cột Thuộc tính phiếu', () => {
  it('cho_chu_duyet', () => {
    const html = ve(phieu());
    expect(html).toContain('Chờ xem lại');
    expect(html).toContain('Chờ anh/chị duyệt');
    expect(html).toMatch(/data-testid="issue-decision-id"[^>]*>RED-1</);
    expect(html).not.toMatch(/data-testid="issue-action-approve"[^>]*disabled/);
    expect(html).toContain('Giao Claude Desktop đăng qua Chrome');
    expect(html).toContain('issue-assignee-link');
    for (const t of ['trang-thai', 'uu-tien', 'du-an', 'muc-tieu']) {
      expect(html).toContain(`issue-prop-${t}`);
    }
  });

  it('chua_toi_buoc_duyet', () => {
    const html = ve(phieu({ trang_thai: 'in_progress', trang_thai_goc: 'in_progress', buoc_con: null }));
    expect(html).toMatch(/data-testid="issue-action-approve"[^>]*disabled/);
    expect(html).toContain('issue-verdict-hint');
  });

  it('cho_dan_link', () => {
    const html = ve(phieu({ trang_thai_goc: 'awaiting_ops', buoc_con: 'Chờ dán link' }));
    expect(html).toContain('issue-evidence-submit');
  });

  it('phieu_co_bai_van_duyet_duoc', () => {
    const html = ve(phieu(), { phieuCoBai: new Map([['261209-01', 'BAI-1']]) });
    expect(html).toContain('issue-goi-y-tuan-nay');
    expect(html).not.toMatch(/data-testid="issue-action-approve"[^>]*disabled/);
  });

  it('dang_tai', () => {
    expect(ve(null)).toContain('Đang tải…');
  });

  it('nut_phan_quyet_tien_to', () => {
    const html = renderToStaticMarkup(
      <NutPhanQuyet ma="261209-01" trangThaiGoc="awaiting_ceo" tienTo="inbox-261209-01" onDone={NOOP} />,
    );
    expect(html).toContain('inbox-261209-01-action-approve');
    expect(html).toContain('inbox-261209-01-action-reject');
    expect(html).toContain('inbox-261209-01-revise-note');
  });

  it('dong_phu_va_diem', () => {
    const html = ve(phieu({ bi_tra_ve: true, buoc_con: null, loai_viec: 'Viết bài' }));
    expect(html).toContain('Bị trả về');
    expect(html).toContain('Tự chấm 8 · Chấm chéo 9/10 · Vòng 1');
    expect(html).toContain('1.500.000 ₫');
    expect(html).toContain('Viết bài');
    expect(ve(phieu({ loai_viec: null }))).toContain('Chưa có');
  });
});
