// typescript ~5.9 / pixel-office/webview-ui/test/portalV2BaiBatLen.test.tsx / vitest
// Máy tính: bài Fanpage chờ duyệt bật lên từng bài một (như Làn Đỏ), giữ nguyên mọi chốt duyệt của thẻ bài.
import { BreadcrumbBar, type BreadcrumbBarProps } from '@v2/components/layout/BreadcrumbBar.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import { BaiBatLen, type BaiBatLenProps } from '@v2/features/chu/BaiBatLen.js';
import {
  baiChoDuyet,
  baiTiepTheo,
  chonBaiBatLen,
  type DieuKienBatLen,
  docBaiDeSau,
  ghiBaiDeSau,
  khoaDeSau,
  moBaiTuDauTrang,
  viTriCho,
} from '@v2/features/chu/baiBatLenLogic.js';
import {
  baiConHien,
  baiTrongNgay,
  cacTuanCoBai,
  congNgay,
  khoaNgay,
  ngayMoTuan,
  ngayThang,
  nhanLoaiBai,
  thuHaiCua,
  trangThaiBai,
} from '@v2/features/chu/baiLogic.js';
import type { BaiTuan, TuanNay } from '@v2/features/chu/chuApi.js';
import { LichTuanGon } from '@v2/features/chu/LichTuanGon.js';
import { guiDuyet } from '@v2/features/chu/useDuyetBai.js';
import { isValidElement, type ReactElement, type ReactNode } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const NOW = Date.parse('2026-12-10T09:00:00+07:00');
// Thẻ bài so giờ đăng với đồng hồ thật: ghim đồng hồ theo NOW, nếu không qua 12/12/2026 bài mẫu thành "quá giờ đăng".
beforeEach(() => {
  vi.useFakeTimers({ now: NOW, toFake: ['Date'] });
});
afterEach(() => {
  vi.useRealTimers();
});

function bai(partial: Partial<BaiTuan> = {}): BaiTuan {
  return {
    ma_bai: 'T1207-01',
    tuan: '2026-12-07',
    gio_dang: '2026-12-12T20:00:00+07:00',
    gio_chu: 'Thứ Bảy, 8 giờ tối',
    loai: 'video-lai',
    mau: 'xanh',
    vi_sao: 'Khách hỏi nhiều buổi tối',
    chu_thich: 'Tối em mở tin nhắn, khách hỏi từ chiều',
    tep: ['campaigns/tuan-2026-12-07/a.mp4'],
    tep_url: ['/api/v5/phieu/tep?duong=a.mp4'],
    co_ai: false,
    ma_bam: 'bam-1',
    trang_thai: 'cho',
    trang_thai_dang: null,
    tu_rui_ro: [],
    luc_dang: null,
    link_dang: null,
    can_xac_nhan_gia: false,
    ...partial,
  };
}

const b1 = bai({ ma_bai: 'B1', gio_dang: '2026-12-11T09:00:00+07:00' });
const b2 = bai({ ma_bai: 'B2', gio_dang: '2026-12-12T20:00:00+07:00', ma_bam: 'bam-2' });
const b3 = bai({ ma_bai: 'B3', gio_dang: '2026-12-13T09:00:00+07:00', ma_bam: 'bam-3' });
const daDongY = bai({ ma_bai: 'D1', trang_thai: 'dong_y' });
const daBo = bai({ ma_bai: 'D2', trang_thai: 'bo' });
const dangSua = bai({ ma_bai: 'D3', trang_thai: 'sua' });
const quaGioRoi = bai({ ma_bai: 'D4', gio_dang: '2026-12-09T20:00:00+07:00' });
const daHen = bai({ ma_bai: 'D5', trang_thai_dang: 'da_hen' });

function dk(partial: Partial<DieuKienBatLen> = {}): DieuKienBatLen {
  return {
    dangKhoiTao: false,
    coCauHoiDangBat: false,
    coLanDoDangBat: false,
    daDeSau: new Set(),
    dangMo: null,
    vuaDongY: null,
    now: NOW,
    ...partial,
  };
}

describe('baiChoDuyet', () => {
  it('chỉ giữ bài còn chờ đồng ý, chưa vào lịch, chưa quá giờ; theo giờ đăng', () => {
    const ds = [b3, daDongY, b1, daBo, dangSua, quaGioRoi, daHen, b2];
    expect(baiChoDuyet(ds, NOW).map((b) => b.ma_bai)).toEqual(['B1', 'B2', 'B3']);
  });
});

describe('chonBaiBatLen', () => {
  const ds = [b2, b1, daDongY, b3];

  it('bật bài chờ sớm nhất chưa "Để sau"', () => {
    expect(chonBaiBatLen(dk(), ds)?.ma_bai).toBe('B1');
    expect(chonBaiBatLen(dk({ daDeSau: new Set([khoaDeSau(b1)]) }), ds)?.ma_bai).toBe('B2');
    const het = new Set([b1, b2, b3].map(khoaDeSau));
    expect(chonBaiBatLen(dk({ daDeSau: het }), ds)).toBeNull();
  });

  it('không bật bài đã đồng ý, đã bỏ, đang sửa, đã hẹn hay quá giờ', () => {
    expect(chonBaiBatLen(dk(), [daDongY, daBo, dangSua, daHen, quaGioRoi])).toBeNull();
  });

  it('"Để sau" nhớ theo bản: bài bị sửa (đổi mã bản) thì bật lại', () => {
    const daSua = { ...b1, ma_bam: 'bam-1-moi' };
    expect(chonBaiBatLen(dk({ daDeSau: new Set([khoaDeSau(b1)]) }), [daSua])?.ma_bai).toBe('B1');
  });

  it('nhường câu hỏi của AI rồi tới Làn Đỏ; không bật lúc khởi tạo', () => {
    expect(chonBaiBatLen(dk({ coCauHoiDangBat: true }), ds)).toBeNull();
    expect(chonBaiBatLen(dk({ coLanDoDangBat: true }), ds)).toBeNull();
    expect(chonBaiBatLen(dk({ dangKhoiTao: true }), ds)).toBeNull();
    expect(chonBaiBatLen(dk({ coLanDoDangBat: true, dangMo: 'B2' }), ds)).toBeNull();
  });

  it('bài chủ tự mở (Xem & duyệt, Bài tiếp) hiện đúng bài đó, kể cả bài đã đồng ý', () => {
    expect(chonBaiBatLen(dk({ dangMo: 'B3' }), ds)?.ma_bai).toBe('B3');
    expect(chonBaiBatLen(dk({ dangMo: 'D1' }), ds)?.ma_bai).toBe('D1');
    expect(chonBaiBatLen(dk({ dangMo: 'KHONG-CO' }), ds)?.ma_bai).toBe('B1');
  });

  it('vừa đồng ý bài cuối: giữ bài đó trên cửa sổ trong lúc còn Hoàn tác, hết hạn thì đóng', () => {
    const conLai = [{ ...b1, trang_thai: 'dong_y' as const }];
    const vuaDongY = { maBai: 'B1', maBam: 'bam-1', den: NOW + 5_000 };
    expect(chonBaiBatLen(dk({ vuaDongY }), conLai)?.ma_bai).toBe('B1');
    expect(chonBaiBatLen(dk({ vuaDongY, now: NOW + 6_000 }), conLai)).toBeNull();
    // Còn bài chờ thì sang bài đó luôn (nút Hoàn tác của bài trước nằm trên đầu cửa sổ).
    expect(chonBaiBatLen(dk({ vuaDongY }), [...conLai, b2])?.ma_bai).toBe('B2');
  });
});

describe('Bài tiếp và vị trí', () => {
  const ds = [b1, b2, b3, daDongY];

  it('bài tiếp là bài chờ sau bài đang xem, hết thì vòng lại; bỏ bài đã "Để sau"', () => {
    expect(baiTiepTheo(ds, b1, new Set(), NOW)?.ma_bai).toBe('B2');
    expect(baiTiepTheo(ds, b3, new Set(), NOW)?.ma_bai).toBe('B1');
    expect(baiTiepTheo(ds, b1, new Set([khoaDeSau(b2)]), NOW)?.ma_bai).toBe('B3');
    expect(baiTiepTheo([b1], b1, new Set(), NOW)).toBeNull();
    expect(baiTiepTheo(ds, daDongY, new Set(), NOW)?.ma_bai).toBe('B1');
  });

  it('thứ tự 1/3 tính trong các bài chờ; bài không chờ thì không có thứ tự', () => {
    expect(viTriCho(ds, b2, NOW)).toEqual({ thuTu: 2, tong: 3 });
    expect(viTriCho(ds, daDongY, NOW)).toBeNull();
  });
});

describe('nhớ "Để sau" trong phiên tab', () => {
  it('ghi rồi đọc lại được; dữ liệu hỏng hay không có kho thì coi như rỗng', () => {
    const kho = new Map<string, string>();
    const storage = {
      getItem: (k: string) => kho.get(k) ?? null,
      setItem: (k: string, v: string) => void kho.set(k, v),
    };
    ghiBaiDeSau(new Set(['B1:bam-1']), storage);
    expect([...docBaiDeSau(storage)]).toEqual(['B1:bam-1']);
    // Khoá riêng, không lẫn với "Thu gọn" của Làn Đỏ.
    expect(kho.has('vn_v2_lan_do_thu_gon')).toBe(false);
    kho.set('vn_v2_bai_de_sau', '{hỏng');
    expect(docBaiDeSau(storage).size).toBe(0);
    kho.set('vn_v2_bai_de_sau', '{"a":1}');
    expect(docBaiDeSau(storage).size).toBe(0);
    expect(docBaiDeSau(null).size).toBe(0);
    expect(() => ghiBaiDeSau(new Set(['x']), null)).not.toThrow();
  });
});

describe('nút "Bài chờ duyệt" trên thanh đầu trang', () => {
  it('còn bài chờ thì bật cửa sổ, không còn thì mở trang Tuần này', () => {
    expect(moBaiTuDauTrang(1)).toBe('bat-len');
    expect(moBaiTuDauTrang(0)).toBe('trang-tuan-nay');
  });
});

describe('ngày và loại bài', () => {
  it('ngày/tháng theo giờ Việt Nam', () => {
    expect(ngayThang('2026-12-12T20:00:00+07:00')).toBe('12/12');
    expect(ngayThang('2026-12-12T18:30:00Z')).toBe('13/12');
    expect(ngayThang('2026-12-05T08:00:00')).toBe('5/12');
    expect(ngayThang('')).toBe('');
  });

  it('loại bài đọc từ tệp, không dùng mã loại của AI', () => {
    expect(nhanLoaiBai(bai())).toBe('Video');
    expect(nhanLoaiBai(bai({ tep: ['a.jpg'] }))).toBe('Ảnh');
    expect(nhanLoaiBai(bai({ tep: ['a.jpg', 'b.png'] }))).toBe('2 ảnh');
    expect(nhanLoaiBai(bai({ tep: [] }))).toBe('Chỉ chữ');
  });
});

describe('guiDuyet', () => {
  it('Đồng ý gửi đúng mã bản đang xem, số giây đã xem, dấu đã kiểm giá và lô của bài', async () => {
    const calls: Array<{ url: string; body: unknown }> = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({ url, body: JSON.parse(String(init?.body)) });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }) as unknown as typeof fetch;
    const kq = await guiDuyet(
      bai({ ma_bai: 'T1207-02', ma_bam: 'bam-xem', tuan: '2026-12-07' }),
      { hanh_dong: 'dong_y', giay_xem: 14, da_xac_nhan_gia: true },
      '2026-12-14',
      fake,
    );
    expect(kq).toEqual({ ok: true, loi: '' });
    expect(calls).toEqual([
      {
        url: '/api/v5/chu/bai/T1207-02',
        body: {
          hanh_dong: 'dong_y',
          ma_bam: 'bam-xem',
          ghi_chu: '',
          giay_xem: 14,
          da_xac_nhan_gia: true,
          tuan: '2026-12-07',
        },
      },
    ]);
  });

  it('máy chủ từ chối thì trả câu lỗi dễ hiểu (bài vừa đổi bản, máy bận)', async () => {
    const tra = (status: number) =>
      (async () => new Response(JSON.stringify({ detail: 'x' }), { status })) as unknown as typeof fetch;
    expect((await guiDuyet(bai(), { hanh_dong: 'dong_y' }, undefined, tra(409))).loi).toContain(
      'Bài vừa được sửa',
    );
    expect((await guiDuyet(bai(), { hanh_dong: 'dong_y' }, undefined, tra(502))).loi).toContain(
      'Máy văn phòng đang bận',
    );
  });
});

function chu(html: string): string {
  return html
    .replace(/<!-- -->/g, '')
    .replace(/<[^>]*>/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ');
}

function nut(html: string, nhan: string): string | undefined {
  return [...html.matchAll(/<button\b[^>]*>(?:(?!<\/button>).)*<\/button>/gs)]
    .map((m) => m[0])
    .find((b) => chu(b).trim() === nhan);
}

function cuaSo(partial: Partial<BaiBatLenProps> = {}, baiRieng: Partial<BaiTuan> = {}): string {
  return renderToStaticMarkup(
    <BaiBatLen
      bai={bai(baiRieng)}
      viTri={{ thuTu: 1, tong: 3 }}
      canh={{ dangGui: false, vuaDoi: false }}
      coBaiTiep
      onDongY={vi.fn()}
      onSua={vi.fn()}
      onBo={vi.fn()}
      onHoanTac={vi.fn()}
      onDaXemBanMoi={vi.fn()}
      onDeSau={vi.fn()}
      onBaiTiep={vi.fn()}
      {...partial}
    />,
  );
}

describe('cửa sổ "Bài Fanpage chờ duyệt"', () => {
  it('có tiêu đề cho trình đọc màn hình, thứ tự 1/3, video, giờ, ngày, loại bài và bốn nút', () => {
    const html = cuaSo();
    const text = chu(html);
    expect(html).toContain('data-testid="bai-bat-len"');
    expect(html).toMatch(/<article[^>]*aria-labelledby="bai-bat-len-tieu-de-T1207-01"/);
    expect(html).toMatch(/<h2 id="bai-bat-len-tieu-de-T1207-01"[^>]*>Bài Fanpage chờ duyệt</);
    expect(text).toContain('1/3');
    expect(html).toMatch(/<video[^>]*src="\/api\/v5\/phieu\/tep\?duong=a\.mp4&amp;v=bam-1"/);
    expect(html).toMatch(/aspect-\[9\/16\]/);
    expect(text).toContain('Thứ Bảy, 8 giờ tối · 12/12 · Video');
    expect(text).toContain('Vì sao có bài này: Khách hỏi nhiều buổi tối');
    for (const nhan of ['Đồng ý', 'Nhắn AI sửa', 'Để sau', 'Bài tiếp']) {
      expect(nut(html, nhan), nhan).toBeDefined();
    }
    expect(nut(html, 'Đồng ý')).not.toContain('disabled=""');
  });

  it('ảnh thì hiện ảnh; hết bài kế tiếp thì không có nút Bài tiếp', () => {
    const html = cuaSo({ coBaiTiep: false }, { tep: ['a.jpg'], tep_url: ['/tep/a.jpg'] });
    expect(html).toMatch(/<img[^>]*src="\/tep\/a\.jpg\?v=bam-1"/);
    expect(html).not.toContain('<video');
    expect(nut(html, 'Bài tiếp')).toBeUndefined();
  });

  it('bài có giá hoặc ngày: tô từ rủi ro, phải đánh dấu Giá đúng và Ngày đúng mới đồng ý được', () => {
    const html = cuaSo(
      {},
      {
        mau: 'do',
        co_nguoi_ai: true,
        chu_thich: 'Giá chỉ 199k, giảm 20% tới 31/12',
        tu_rui_ro: ['giá', 'giảm'],
        can_xac_nhan_gia: true,
      },
    );
    expect(html).toMatch(/<mark[^>]*>Giá<\/mark>/);
    expect(html).toMatch(/<mark[^>]*>giảm<\/mark>/);
    expect(chu(html)).toContain('Giá đúng');
    expect(chu(html)).toContain('Ngày đúng');
    expect(chu(html)).toContain('Có nhân vật AI: xem kỹ');
    expect(nut(html, 'Đồng ý')).toContain('disabled=""');
  });

  it('bài vừa đổi bản: phải bấm "Tôi đã xem bản mới" trước; đang gửi thì khoá Đồng ý', () => {
    const doi = cuaSo({ canh: { dangGui: false, vuaDoi: true } });
    expect(nut(doi, 'Tôi đã xem bản mới')).toBeDefined();
    expect(nut(doi, 'Đồng ý')).toContain('disabled=""');
    expect(nut(cuaSo({ canh: { dangGui: true, vuaDoi: false } }), 'Đồng ý')).toContain('disabled=""');
  });

  it('tệp web không mở được thì chưa cho đồng ý', () => {
    const html = cuaSo({}, { tep: ['a.pdf'], tep_url: ['/tep/a.pdf'] });
    expect(chu(html)).toContain('chưa đồng ý được');
    expect(nut(html, 'Đồng ý')).toContain('disabled=""');
  });

  it('vừa đồng ý: Hoàn tác 10 giây ngay trong cửa sổ; bài trước đó thì Hoàn tác ở dòng trên đầu', () => {
    const vua = cuaSo(
      { viTri: null, canh: { dangGui: false, vuaDoi: false, hoanTacDen: Date.now() + 5_000 } },
      { trang_thai: 'dong_y' },
    );
    expect(nut(vua, 'Hoàn tác')).toBeDefined();
    expect(nut(vua, 'Đồng ý')).toBeUndefined();
    expect(nut(vua, 'Đóng')).toBeDefined();
    expect(chu(vua)).not.toContain('chờ duyệt');

    const truoc = cuaSo({
      vuaDongYTruoc: { bai: bai({ ma_bai: 'B0', gio_chu: 'Thứ Sáu, 9 giờ sáng' }), dangGui: false },
    });
    expect(truoc).toContain('data-testid="bai-bat-len-vua-dong-y"');
    expect(chu(truoc)).toContain('Đã đồng ý bài Thứ Sáu, 9 giờ sáng');
    expect(nut(truoc, 'Hoàn tác')).toBeDefined();
  });

  it('bài đã hẹn trên Facebook: không mời đồng ý, nói rõ bản đang hẹn vẫn lên', () => {
    const html = cuaSo({ viTri: null }, { trang_thai: 'dong_y', trang_thai_dang: 'da_hen' });
    expect(nut(html, 'Đồng ý')).toBeUndefined();
    expect(chu(html)).toContain('Đã hẹn giờ trên Facebook');
  });
});

const NGAY: TuanNay = {
  tuan: '2026-12-07',
  tieu_de: 'Tuần 7–13/12 · 4 bài · 1 bài cần anh/chị xem kỹ',
  tam_dung: false,
  ly_do_tam_dung: '',
  bai: [
    bai({ ma_bai: 'L3', gio_dang: '2026-12-13T09:00:00+07:00', tep: ['b.jpg'], tep_url: ['/tep/b.jpg'], trang_thai: 'dong_y', trang_thai_dang: 'da_hen', chu_thich: 'Shop mở cửa sớm' }),
    bai({ ma_bai: 'L1', gio_dang: '2026-12-12T20:00:00+07:00', mau: 'do' }),
    bai({ ma_bai: 'L2', gio_dang: '2026-12-12T09:00:00+07:00', trang_thai_dang: 'da_len', link_dang: 'https://facebook.com/p/1', trang_thai: 'dong_y' }),
    bai({ ma_bai: 'L4', gio_dang: '2026-12-13T19:00:00+07:00', tep: [], tep_url: [], trang_thai: 'dong_y' }),
  ],
};

/** Dựng cây phần tử của component không dùng hook (lịch tuần), để bấm thử nút mà không cần trình duyệt. */
function moRong(nut: ReactNode): ReactElement[] {
  if (Array.isArray(nut)) return nut.flatMap(moRong);
  if (!isValidElement(nut)) return [];
  const el = nut as ReactElement<{ children?: ReactNode }>;
  if (typeof el.type === 'function') {
    return moRong((el.type as (p: unknown) => ReactNode)(el.props));
  }
  return [el, ...moRong(el.props.children)];
}

describe('lịch theo ngày', () => {
  const T7 = '2026-12-12';
  const CN = '2026-12-13';
  const ve = (ngay: string, duLieu = NGAY) =>
    renderToStaticMarkup(
      <LichTuanGon duLieu={duLieu} now={NOW} ngay={ngay} onChonNgay={vi.fn()} onXemBai={vi.fn()} />,
    );
  const coTuanSau: TuanNay = {
    ...NGAY,
    bai: [...NGAY.bai, bai({ ma_bai: 'S1', gio_dang: '2026-12-16T11:30:00+07:00', gio_chu: 'Thứ Tư, 11 giờ 30 trưa' })],
  };

  it('tính ngày theo giờ Việt Nam; tuần bắt đầu thứ Hai', () => {
    expect(khoaNgay('2026-12-12T18:00:00Z')).toBe('2026-12-13');
    expect(khoaNgay('2026-12-12T23:59:00+07:00')).toBe('2026-12-12');
    expect(thuHaiCua('2026-12-13')).toBe('2026-12-07');
    expect(thuHaiCua('2026-12-14')).toBe('2026-12-14');
    expect(congNgay('2026-12-31', 1)).toBe('2027-01-01');
    expect(baiTrongNgay(NGAY.bai, T7).map((b) => b.ma_bai)).toEqual(['L2', 'L1']);
    expect(baiTrongNgay(NGAY.bai, CN).map((b) => b.ma_bai)).toEqual(['L3', 'L4']);
  });

  it('chọn được tuần có hôm nay và tuần có bài; sang tuần sau mở ngày đầu có bài, về tuần này mở hôm nay', () => {
    expect(cacTuanCoBai([], T7)).toEqual(['2026-12-07']);
    expect(cacTuanCoBai(coTuanSau.bai, T7)).toEqual(['2026-12-07', '2026-12-14']);
    expect(ngayMoTuan(coTuanSau.bai, '2026-12-14', T7)).toBe('2026-12-16');
    expect(ngayMoTuan(coTuanSau.bai, '2026-12-07', T7)).toBe(T7);
  });

  it('chỉ hiện bài của ngày đang xem; thanh ngày báo ngày còn bài chờ', () => {
    const html = ve(T7, coTuanSau);
    expect(html).toContain('data-testid="lich-bai-L1"');
    expect(html).toContain('data-testid="lich-bai-L2"');
    for (const ma of ['L3', 'L4', 'S1']) expect(html).not.toContain(`data-testid="lich-bai-${ma}"`);
    expect(html.match(/data-testid="lich-ngay-2026-/g)).toHaveLength(7);
    expect(html).toMatch(/aria-pressed="true" aria-label="Thứ Bảy, 12\/12, (hôm nay, )?2 bài, 1 chờ duyệt"/);
  });

  it('bài không còn đăng (đã gỡ, đã bỏ, quá giờ) không hiện; bài lỗi, bài chờ duyệt lại vẫn hiện', () => {
    const qua = '2026-12-09T08:00:00+07:00';
    const ds = [
      bai({ ma_bai: 'go', trang_thai: 'bo', trang_thai_dang: 'go_khoi_lich' }),
      bai({ ma_bai: 'bo', trang_thai: 'bo' }),
      bai({ ma_bai: 'qua', gio_dang: qua }),
      bai({ ma_bai: 'dong-y-qua', gio_dang: qua, trang_thai: 'dong_y' }),
      bai({ ma_bai: 'loi', gio_dang: qua, trang_thai: 'dong_y', trang_thai_dang: 'loi' }),
      bai({ ma_bai: 'da-len', gio_dang: qua, trang_thai: 'dong_y', trang_thai_dang: 'da_len' }),
      bai({ ma_bai: 'dang-go', trang_thai: 'bo', trang_thai_dang: 'da_hen' }),
      bai({ ma_bai: 'duyet-lai', trang_thai: 'cho', trang_thai_dang: 'go_khoi_lich' }),
    ];
    expect(baiConHien(ds, NOW).map((b) => b.ma_bai)).toEqual(['loi', 'da-len', 'dang-go', 'duyet-lai']);
    expect(trangThaiBai(ds[7], NOW).nhan).toBe('Chờ duyệt');
  });

  it('ngày không có bài: nói rõ và chỉ tới bài kế tiếp', () => {
    const html = ve('2026-12-14', coTuanSau);
    expect(html).toContain('data-testid="lich-ngay-rong"');
    expect(chu(html)).toContain('Bài tiếp theo: Thứ Tư, 11 giờ 30 trưa');
  });

  it('mỗi dòng đúng trạng thái; chỉ bài chưa đồng ý có "Xem & duyệt", không có nút Đồng ý', () => {
    const html = ve(T7) + ve(CN);
    const dong = (ma: string) => {
      const dau = html.indexOf(`data-testid="lich-bai-${ma}"`);
      return chu(html.slice(dau, html.indexOf('</li>', dau)));
    };
    expect(dong('L1')).toContain('20:00');
    expect(dong('L1')).toContain('Video');
    expect(dong('L1')).toContain('Tối em mở tin nhắn');
    expect(dong('L1')).toContain('Chờ duyệt');
    expect(dong('L1')).toContain('Cần xem kỹ');
    expect(dong('L1')).toContain('Xem & duyệt');
    expect(dong('L2')).toContain('Đã đăng');
    expect(dong('L2')).toContain('Xem bài');
    expect(html).toContain('href="https://facebook.com/p/1"');
    expect(dong('L3')).toContain('Đã hẹn trên Facebook');
    expect(dong('L3')).toContain('Ảnh');
    expect(dong('L4')).toContain('Đã đồng ý');
    expect(dong('L4')).toContain('Chỉ chữ');
    for (const ma of ['L2', 'L3', 'L4']) expect(dong(ma)).not.toContain('Xem & duyệt');
    expect(nut(html, 'Đồng ý')).toBeUndefined();
    // Video thu nhỏ: chỉ khung đầu, không tiếng, không nút điều khiển.
    expect(html).not.toContain("<video"); // dòng lịch chỉ dùng ảnh bìa, không tải video
    expect(html).not.toMatch(/<video[^>]*controls/);
    expect(html).toMatch(/<img[^>]*src="\/tep\/b\.jpg\?v=bam-1"/);
    expect(html).not.toMatch(/border-red-500(?!\/)/);
  });

  it('bấm "Xem & duyệt" hay "Xem" mở cửa sổ đúng bài đó', () => {
    const onXemBai = vi.fn();
    const cay = [T7, CN].flatMap((ngay) =>
      moRong(<LichTuanGon duLieu={NGAY} now={NOW} ngay={ngay} onChonNgay={vi.fn()} onXemBai={onXemBai} />),
    );
    const bam = (ma: string) => {
      const el = cay.find(
        (e) => (e.props as { 'data-testid'?: string })['data-testid'] === `lich-xem-${ma}`,
      );
      (el?.props as { onClick: () => void }).onClick();
    };
    bam('L1');
    bam('L3');
    expect(onXemBai.mock.calls).toEqual([['L1'], ['L3']]);
  });

  it('nhãn trạng thái: bản cũ trên Facebook, quá giờ, đã bỏ, đang sửa', () => {
    expect(trangThaiBai(bai({ trang_thai_dang: 'da_hen' }), NOW)).toMatchObject({ nhan: 'Facebook giữ bản cũ', kieu: 'loi' });
    expect(trangThaiBai(bai({ gio_dang: '2026-12-09T08:00:00+07:00' }), NOW).nhan).toBe('Quá giờ đăng');
    expect(trangThaiBai(bai({ trang_thai: 'bo' }), NOW).nhan).toBe('Đã bỏ');
    expect(trangThaiBai(bai({ trang_thai: 'sua' }), NOW).nhan).toBe('Đang sửa');
    expect(trangThaiBai(bai({ trang_thai_dang: 'da_len', link_dang: 'javascript:alert(1)', trang_thai: 'dong_y' }), NOW).link).toBeNull();
  });
});

describe('thanh đầu trang', () => {
  const base: BreadcrumbBarProps = {
    crumbs: [{ label: 'Tổng quan' }],
    onNavigate: vi.fn(),
    propertiesAvailable: false,
    propertiesOpen: false,
    onToggleProperties: vi.fn(),
    viewLayout: 'crm',
    onViewLayoutChange: vi.fn(),
    theme: 'light',
    onToggleTheme: vi.fn(),
    loading: false,
    onRefresh: vi.fn(),
    pendingQuestionsCount: 0,
    onOpenQuestionModal: vi.fn(),
    pendingDecisionsCount: 0,
    onOpenApprovals: vi.fn(),
    commandOpen: false,
    onCommandOpenChange: vi.fn(),
    roster: [],
    tasks: [],
    wikiPages: [],
    onNavigateSection: vi.fn(),
    onJumpToAgentDesk: vi.fn(),
  };
  const ve = (p: Partial<BreadcrumbBarProps>) =>
    renderToStaticMarkup(
      <SidebarProvider>
        <BreadcrumbBar {...base} {...p} />
      </SidebarProvider>,
    );

  it('có nút "Bài chờ duyệt N" khi còn bài chờ; nút không đỏ như Làn Đỏ', () => {
    const html = ve({ pendingPostsCount: 3, onOpenPosts: vi.fn() });
    const m = /<button[^>]*data-testid="crm-bai-cho-duyet-btn"[^>]*>.*?<\/button>/s.exec(html);
    expect(m).not.toBeNull();
    expect(chu(m?.[0] ?? '')).toContain('Bài chờ duyệt 3');
    expect(m?.[0]).not.toContain('bg-destructive');
    expect(ve({ pendingPostsCount: 0, onOpenPosts: vi.fn() })).not.toContain('crm-bai-cho-duyet-btn');
  });
});
