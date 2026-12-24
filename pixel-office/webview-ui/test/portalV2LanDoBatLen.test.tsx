// typescript ~5.9 / pixel-office/webview-ui/test/portalV2LanDoBatLen.test.tsx / vitest
// Làn Đỏ chờ duyệt bật lên giữa màn hình như câu hỏi của nhân sự AI; cùng bộ lọc và cùng đường ghi với Hộp thư.
import { LanDoBatLen, tieuDeLan } from '@v2/components/decisions/LanDoBatLen.js';
import {
  chonDeXuatBatLen,
  deXuatChoDuyet,
  docLanDoThuGon,
  ghiLanDoThuGon,
  moLanDoTuDauTrang,
} from '@v2/features/approvals/phanQuyet.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { DecisionItem } from '../src/vn/vnOfficeDrawerHelpers.js';

function dx(id: string, state = 'pending'): DecisionItem {
  return { id, department: 'Quảng cáo', proposal: `Tăng ngân sách chiến dịch ${id}`, state, lane: 'red' };
}

describe('deXuatChoDuyet', () => {
  it('chỉ giữ đề xuất đang chờ, bỏ đề xuất đã nằm ở mục tinh chỉnh kỹ năng', () => {
    const ds = [dx('RED-1'), dx('RED-2', 'approved'), dx('DEC-3'), dx('RED-4', '')];
    const kyNang = [
      { status: 'pending', decision_id: 'dec-3' },
      { status: 'approved', decision_id: 'RED-4' },
    ];
    expect(deXuatChoDuyet(ds, kyNang).map((d) => d.id)).toEqual(['RED-1', 'RED-4']);
  });
});

describe('chonDeXuatBatLen', () => {
  const ds = [dx('RED-1'), dx('RED-2')];

  it('bật đề xuất đầu tiên chưa thu gọn', () => {
    expect(chonDeXuatBatLen(false, false, new Set(), ds)?.id).toBe('RED-1');
    expect(chonDeXuatBatLen(false, false, new Set(['RED-1']), ds)?.id).toBe('RED-2');
    expect(chonDeXuatBatLen(false, false, new Set(['RED-1', 'RED-2']), ds)).toBeNull();
  });

  it('không bật trên trang chủ shop, lúc khởi tạo công ty, hay khi câu hỏi của AI đang bật', () => {
    expect(chonDeXuatBatLen(true, false, new Set(), ds)).toBeNull();
    expect(chonDeXuatBatLen(false, true, new Set(), ds)).toBeNull();
  });
});

describe('nhớ đề xuất đã thu gọn trong phiên', () => {
  it('ghi rồi đọc lại được, dữ liệu hỏng thì coi như chưa thu gọn gì', () => {
    const kho = new Map<string, string>();
    const storage = {
      getItem: (k: string) => kho.get(k) ?? null,
      setItem: (k: string, v: string) => void kho.set(k, v),
    };
    ghiLanDoThuGon(new Set(['RED-1']), storage);
    expect([...docLanDoThuGon(storage)]).toEqual(['RED-1']);
    kho.set('vn_v2_lan_do_thu_gon', '{hỏng');
    expect(docLanDoThuGon(storage).size).toBe(0);
    expect(docLanDoThuGon(null).size).toBe(0);
  });
});

describe('LanDoBatLen', () => {
  it('hiện mã, thứ tự, ba nút duyệt và hai nút Thu gọn / Mở Hộp thư', () => {
    const html = renderToStaticMarkup(
      <LanDoBatLen
        deXuat={dx('RED-261210-01')}
        thuTu={1}
        tong={2}
        thongBao="Chưa ghi được phán quyết cho RED-261210-01: máy chủ không trả lời."
        onDuyet={() => {}}
        onSua={() => {}}
        onBacBo={() => {}}
        onThuGon={() => {}}
        onMoHopThu={() => {}}
      />,
    );
    expect(html).toContain('data-testid="lan-do-bat-len"');
    expect(html).toContain('Làn Đỏ chờ anh/chị duyệt');
    expect(html).toContain('1/2');
    expect(html).toContain('RED-261210-01');
    expect(html).toContain('Thu gọn');
    expect(html).toContain('Mở Hộp thư');
    expect(html).toContain('máy chủ không trả lời');
  });
});

describe('tieuDeLan', () => {
  it('ghi đúng làn, không gọi phiếu Làn Vàng là Làn Đỏ', () => {
    expect(tieuDeLan({ ...dx('DEC-261223-01'), lane: 'Làn Vàng' })).toBe('Làn Vàng chờ anh/chị duyệt');
    expect(tieuDeLan({ ...dx('RED-1'), lane: '🔴 Làn Đỏ' })).toBe('Làn Đỏ chờ anh/chị duyệt');
    expect(tieuDeLan({ ...dx('RED-2'), lane: '' })).toBe('Làn Đỏ chờ anh/chị duyệt'); // không rõ làn: coi là đỏ
  });
});

describe('nút Làn Đỏ trên thanh đầu trang', () => {
  it('còn đề xuất chờ thì bật cửa sổ lên, không còn thì sang Hộp thư', () => {
    expect(moLanDoTuDauTrang([{ id: 'RED-1', state: 'pending' } as DecisionItem])).toBe('bat-len');
    expect(moLanDoTuDauTrang([])).toBe('hop-thu');
  });
});
