// typescript ~5.9 / pixel-office/webview-ui/test/portalV2CauHoiChu.test.tsx / vitest
import {
  cauHoiBatLen,
  hienKhoiTao,
  laCauHoiCuaChu,
} from '@v2/features/chu/cauHoiChu.js';
import { CauHoiCuaEm } from '@v2/features/chu/CauHoiCuaEm.js';
import { ChuHomePage } from '@v2/features/chu/ChuHomePage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';

function cau(partial: Partial<VnPendingQuestionBatch> = {}): VnPendingQuestionBatch {
  return {
    question_id: 'q-3ba3d5e65ae6',
    session_id: 's1',
    role_slug: 'ceo',
    role_title: 'CEO',
    status: 'pending',
    questions: [
      {
        question: 'Anh/chị ưng phong cách ảnh này không?',
        header: 'Phong cách',
        options: [{ label: 'Ưng' }, { label: 'Chưa ưng', description: 'Em làm lại tông sáng hơn' }],
      },
    ],
    ...partial,
  };
}

const cauKyThuat = cau({
  question_id: 'q-ky-thuat',
  nguoi_nhan: 'nguoi_cai_dat',
  questions: [{ question: 'Chạy lệnh tải logo', header: 'Cài đặt', options: [{ label: 'Rồi' }] }],
});

const xinQuyen = cau({
  question_id: 'q-xin-quyen',
  questions: [
    {
      question: 'CEO xin chạy lệnh trên máy\nai-office enable-role san-xuat',
      header: 'Xin quyền',
      options: [{ label: 'Cho phép một lần' }, { label: 'Từ chối' }],
    },
  ],
});

const bieuMau = cau({
  question_id: 'q-bieu-mau',
  questions: [
    { question: 'Máy chủ x xin thông tin', header: 'Biểu mẫu', options: [{ label: 'Gửi' }] },
  ],
});

function chu(html: string): string {
  return html.replace(/<[^>]*>/g, ' ');
}

const TU_CAM = /(?<!\p{L})(vai|phiếu|Làn Đỏ|Lv|OPUS|token|session|viral|bùng nổ)(?!\p{L})/iu;
const CHU_NHO = /(?<![\w-])text-(2xs|xs|sm|base|\[1[0-5]px\])(?![\w-])/;

const ctxCo = (pendingQuestions: VnPendingQuestionBatch[]) =>
  ({
    workspaces: [],
    activeCompanySlug: '',
    pendingQuestions,
    onNavigateSection: vi.fn(),
    onAnswerQuestion: vi.fn(),
  }) as unknown as PortalV2Context;

describe('Câu hỏi trên trang chủ shop (sửa lỗi soát Task 9)', () => {
  it('chỉ câu dành cho chủ shop: bỏ việc kỹ thuật, xin quyền và biểu mẫu máy', () => {
    expect(laCauHoiCuaChu(cau())).toBe(true);
    expect(laCauHoiCuaChu(cau({ nguoi_nhan: 'chu' }))).toBe(true);
    expect(laCauHoiCuaChu(cauKyThuat)).toBe(false);
    expect(laCauHoiCuaChu(xinQuyen)).toBe(false);
    expect(laCauHoiCuaChu(bieuMau)).toBe(false);
  });

  it('trang chủ shop không tự bật hộp hỏi và không bật màn khởi tạo', () => {
    expect(cauHoiBatLen('chu', false, false, [xinQuyen, cau()])).toBeNull();
    expect(cauHoiBatLen('overview', false, false, [xinQuyen])).toBe(xinQuyen);
    expect(cauHoiBatLen('overview', true, false, [xinQuyen])).toBeNull();
    expect(cauHoiBatLen('overview', false, true, [xinQuyen])).toBeNull();
    expect(cauHoiBatLen('overview', false, false, [])).toBeNull();
    expect(hienKhoiTao(true, 'chu')).toBe(false);
    expect(hienKhoiTao(true, 'overview')).toBe(true);
  });

  it('có câu hỏi thì trang chủ hiện nút trả lời, không lộ việc kỹ thuật', () => {
    const html = renderToStaticMarkup(
      <ChuHomePage ctx={ctxCo([cauKyThuat, xinQuyen, cau()])} />,
    );
    expect(chu(html)).toContain('Em có 1 câu muốn hỏi anh/chị');
    expect(chu(html)).not.toContain('ai-office');
    expect(chu(html)).not.toContain('tải logo');
    expect(html).not.toContain('q-xin-quyen');
  });

  it('không có câu của chủ thì không hiện nút', () => {
    const html = renderToStaticMarkup(<ChuHomePage ctx={ctxCo([cauKyThuat, xinQuyen])} />);
    expect(chu(html)).not.toContain('muốn hỏi anh/chị');
  });

  it('khung hỏi: lời thường, chữ to, chưa chọn sẵn, không mã câu hỏi', () => {
    const html = renderToStaticMarkup(
      <CauHoiCuaEm
        batch={cau({
          tep_kem: [{ ten: 'mau-1.jpg', loai: 'hinh', url: '/api/v4/tep/mau-1.jpg' }],
          loi_kem: 'Ba mẫu ảnh',
        })}
        onTraLoi={vi.fn()}
      />,
    );
    const text = chu(html);
    expect(text).toContain('Anh/chị ưng phong cách ảnh này không?');
    expect(text).toContain('Chưa ưng');
    expect(text).toContain('Em làm lại tông sáng hơn');
    expect(text).toContain('Ba mẫu ảnh');
    expect(html).toContain('src="/api/v4/tep/mau-1.jpg"');
    expect(html).not.toContain('aria-checked="true"');
    expect(text).not.toContain('q-3ba3d5e65ae6');
    expect(text).not.toContain('Claude');
    expect(text).not.toMatch(TU_CAM);
    expect(html).not.toMatch(CHU_NHO);
    for (const nut of html.match(/<(button|a)\b[^>]*>/g) ?? []) {
      expect(nut, nut).toMatch(/min-h-(12|14|16)/);
    }
    expect(html).toMatch(/<button[^>]*disabled[^>]*data-testid="chu-gui-tra-loi"/);
  });
});
