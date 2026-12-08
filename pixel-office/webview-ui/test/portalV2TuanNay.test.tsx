// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TuanNay.test.tsx / vitest
import { BaiFacebookCard } from '@v2/features/chu/BaiFacebookCard.js';
import {
  buocTamDung,
  canRutDongY,
  CAU_GO_BAI_DANG_HEN,
  DemGiayXem,
  duocDongY,
  ghiBanDaXem,
  gioPhut,
  loiGuiDuyet,
  rutGon,
  suaPrefill,
  toTuRuiRo,
  tuanGuiDuyet,
  vuaDoiBan,
  xemDuocTep,
} from '@v2/features/chu/baiLogic.js';
import { type BaiTuan, duyetBai, fetchTuanNay, type TuanNay } from '@v2/features/chu/chuApi.js';
import { TuanNayTab } from '@v2/features/chu/TuanNayTab.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function bai(partial: Partial<BaiTuan> = {}): BaiTuan {
  return {
    ma_bai: 'T1214-01',
    gio_dang: '2099-12-17T20:00:00+07:00',
    gio_chu: 'Thứ Năm, 8 giờ tối',
    loai: 'video',
    mau: 'xanh',
    vi_sao: 'Khách hỏi nhiều về trà gừng',
    chu_thich: 'Dòng một\nDòng hai\nDòng ba\nDòng bốn',
    tep: ['campaigns/tuan-2026-12-14/ban-dang.mp4'],
    tep_url: ['/api/v5/phieu/tep?duong=campaigns%2Ftuan-2026-12-14%2Fban-dang.mp4'],
    co_ai: true,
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

const baiGia = bai({
  mau: 'do',
  chu_thich: 'Giá chỉ 199k, giảm 20% tới 31/12',
  tu_rui_ro: ['giá', 'giảm', '%'],
  can_xac_nhan_gia: true,
});

function the(partial: Partial<BaiTuan> = {}, hoanTacDen?: number): string {
  return renderToStaticMarkup(
    <BaiFacebookCard
      bai={bai(partial)}
      tenTrang="Trà An"
      hoanTacDen={hoanTacDen}
      onDongY={vi.fn()}
      onSua={vi.fn()}
      onBo={vi.fn()}
      onHoanTac={vi.fn()}
    />,
  );
}

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

function nut(html: string, nhan: string): string | undefined {
  return [...html.matchAll(/<button\b[^>]*>(?:(?!<\/button>).)*<\/button>/gs)]
    .map((m) => m[0])
    .find((b) => chu(b).trim() === nhan);
}

const TU_CAM = /(?<!\p{L})(vai|phiếu|Làn Đỏ|Lv|OPUS|token|session|viral|bùng nổ)(?!\p{L})/iu;
const CHU_NHO = /(?<![\w-])text-(2xs|xs|sm|base)(?![\w-])/;

describe('Thẻ bài xem trước giống Facebook (Task 10)', () => {
  it('có tên Trang, 3 dòng đầu, video phát tại chỗ, giờ bằng chữ và lý do', () => {
    const html = the();
    const text = chu(html);
    expect(text).toContain('Trà An');
    expect(text).toContain('Dòng ba');
    expect(text).not.toContain('Dòng bốn');
    expect(text).toContain('Xem thêm');
    expect(html).toMatch(/<video[^>]*playsinline/i);
    expect(html).toContain('duong=campaigns%2Ftuan-2026-12-14%2Fban-dang.mp4');
    expect(text).toContain('Video có sử dụng AI');
    expect(text).toContain('Thứ Năm, 8 giờ tối');
    expect(text).toContain('Vì sao có bài này: Khách hỏi nhiều về trà gừng');
    expect(text).toContain('Nếu anh/chị chưa bấm, bài này sẽ không đăng');
    for (const nhan of ['Đồng ý', 'Sửa', 'Bỏ bài này']) expect(nut(html, nhan), nhan).toBeDefined();
    expect(nut(html, 'Đồng ý')).not.toContain('disabled=""');
  });

  it('ảnh thì hiện ảnh, không có AI thì không ghi dòng AI', () => {
    const html = the({
      loai: 'bai',
      co_ai: false,
      tep: ['thanh-pham/a.jpg'],
      tep_url: ['/api/v5/phieu/tep?duong=thanh-pham%2Fa.jpg'],
    });
    // Kèm mã bản để trình duyệt không hiện ảnh cũ đã lưu tạm khi tệp bị sửa.
    expect(html).toMatch(
      /<img[^>]*src="\/api\/v5\/phieu\/tep\?duong=thanh-pham%2Fa\.jpg&amp;v=bam-1"/,
    );
    expect(html).not.toContain('<video');
    expect(chu(html)).not.toContain('Video có sử dụng AI');
  });

  it('bài có giá hoặc ngày: tô từ rủi ro, phải đánh dấu đúng mới đồng ý được', () => {
    const html = the(baiGia);
    expect(html).toMatch(/<mark[^>]*>Giá<\/mark>/);
    expect(html).toMatch(/<mark[^>]*>giảm<\/mark>/);
    expect(html).toMatch(/<mark[^>]*>%<\/mark>/);
    expect(chu(html)).toContain('Giá đúng');
    expect(chu(html)).toContain('Ngày đúng');
    expect(nut(html, 'Đồng ý')).toContain('disabled=""');
    expect(duocDongY(baiGia, false, false)).toBe(false);
    expect(duocDongY(baiGia, true, false)).toBe(false);
    expect(duocDongY(baiGia, false, true)).toBe(false);
    expect(duocDongY(baiGia, true, true)).toBe(true);
  });

  it('bài đỏ không có giá (ảnh trẻ em) thì không bắt đánh dấu giá', () => {
    const html = the({ mau: 'do', chu_thich: 'Bé thích trà', tu_rui_ro: ['bé'] });
    expect(chu(html)).not.toContain('Giá đúng');
    expect(chu(html)).toContain('Cần xem kỹ');
    expect(nut(html, 'Đồng ý')).not.toContain('disabled=""');
  });

  it('từ rủi ro nằm sau "Xem thêm" thì mở sẵn cả bài', () => {
    const html = the({
      mau: 'do',
      chu_thich: 'Một\nHai\nBa\nCam kết hoàn tiền',
      tu_rui_ro: ['cam kết'],
    });
    expect(html).toMatch(/<mark[^>]*>Cam kết<\/mark>/);
  });

  it('chỉ tô đúng từ, không tô một phần chữ khác', () => {
    const doan = toTuRuiRo('Giáo viên: Giá199k, số  1 chợ', ['giá', 'số 1']);
    expect(doan.filter((d) => d.ruiRo).map((d) => d.chu)).toEqual(['Giá', 'số  1']);
    expect(doan.map((d) => d.chu).join('')).toBe('Giáo viên: Giá199k, số  1 chợ');
    expect(toTuRuiRo('Không có gì', [])).toEqual([{ chu: 'Không có gì', ruiRo: false }]);
  });

  it('rút gọn theo dòng và theo độ dài', () => {
    expect(rutGon('ngắn')).toEqual({ hien: 'ngắn', conNua: false });
    expect(rutGon('a\nb\nc\nd')).toEqual({ hien: 'a\nb\nc', conNua: true });
    const dai = rutGon('chữ '.repeat(100));
    expect(dai.conNua).toBe(true);
    expect(dai.hien.length).toBeLessThanOrEqual(161);
  });

  it('vừa đồng ý thì hoàn tác được, sau đó chờ hẹn giờ', () => {
    const moi = the({ trang_thai: 'dong_y' }, Date.now() + 5_000);
    expect(chu(moi)).toContain('Đã đồng ý');
    expect(nut(moi, 'Hoàn tác')).toBeDefined();
    expect(chu(moi)).not.toContain('Chờ hẹn giờ');

    const sau = the({ trang_thai: 'dong_y' }, Date.now() - 1);
    expect(nut(sau, 'Hoàn tác')).toBeUndefined();
    expect(chu(sau)).toContain('Chờ hẹn giờ');
    expect(nut(sau, 'Đồng ý')).toBeUndefined();
    expect(nut(sau, 'Bỏ bài này')).toBeDefined();
  });

  it('hiện đúng tình trạng đăng', () => {
    const daHen = the({ trang_thai: 'dong_y', trang_thai_dang: 'da_hen' });
    expect(chu(daHen)).toContain('Đã hẹn giờ trên Facebook');
    expect(daHen).toContain('data-testid="dau-da-hen"');
    expect(nut(daHen, 'Bỏ bài này')).toBeUndefined();
    expect(chu(daHen)).not.toContain('Chờ hẹn giờ');

    const daLen = the({
      trang_thai: 'dong_y',
      trang_thai_dang: 'da_len',
      luc_dang: '2026-12-17T20:02:00+07:00',
      link_dang: 'https://www.facebook.com/traan/posts/1',
    });
    expect(chu(daLen)).toContain('Đã lên lúc 20:02');
    expect(daLen).toMatch(
      /<a[^>]*href="https:\/\/www\.facebook\.com\/traan\/posts\/1"[^>]*>Xem trên Facebook<\/a>/,
    );
    expect(nut(daLen, 'Sửa')).toBeUndefined();

    expect(chu(the({ trang_thai: 'dong_y', trang_thai_dang: 'dang_hen' }))).toContain(
      'Đang hẹn giờ…',
    );
    expect(chu(the({ trang_thai_dang: 'loi' }))).toContain(
      'Chưa lên được, em đã báo người cài đặt',
    );
    const go = chu(the({ trang_thai: 'dong_y', trang_thai_dang: 'go_khoi_lich' }));
    expect(go).toContain('Chờ hẹn giờ');
    expect(go).not.toContain('Đã hẹn giờ trên Facebook');
  });

  it('không mở link lạ thay cho link Facebook', () => {
    const html = the({ trang_thai_dang: 'da_len', link_dang: 'javascript:alert(1)' });
    expect(html).not.toContain('javascript:');
  });

  it('gửi chủ tự đăng: có nút lưu video và chép chữ', () => {
    const html = the({ trang_thai: 'dong_y', trang_thai_dang: 'gui_chu_tu_dang' });
    expect(chu(html)).toContain('Gửi bài để tôi tự đăng');
    expect(html).toMatch(/<a[^>]*download=""[^>]*>Lưu video<\/a>/);
    expect(nut(html, 'Chép chữ')).toBeDefined();
  });

  it('quá giờ đăng mà chưa hẹn thì không mời đồng ý nữa', () => {
    const html = the({ gio_dang: '2020-12-17T20:00:00+07:00' });
    expect(chu(html)).toContain('Đã quá giờ đăng');
    expect(nut(html, 'Đồng ý')).toBeUndefined();
  });

  it('đọc giờ lên bài theo giờ Việt Nam', () => {
    expect(gioPhut('2026-12-17T13:02:00Z')).toBe('20:02');
    expect(gioPhut('2026-12-17T20:02:00+07:00')).toBe('20:02');
    expect(gioPhut('2026-12-17 9:05')).toBe('09:05');
    expect(gioPhut('')).toBe('');
  });

  it('Sửa: điền sẵn tên bài; bài đã đồng ý chưa vào lịch thì rút lời đồng ý', () => {
    expect(suaPrefill(bai())).toBe('Sửa bài Thứ Năm, 8 giờ tối: ');
    expect(canRutDongY(bai({ trang_thai: 'dong_y' }))).toBe(true);
    expect(canRutDongY(bai({ trang_thai: 'dong_y', trang_thai_dang: 'loi' }))).toBe(true);
    expect(canRutDongY(bai({ trang_thai: 'cho' }))).toBe(false);
    expect(canRutDongY(bai({ trang_thai: 'dong_y', trang_thai_dang: 'da_hen' }))).toBe(false);
  });

  it('đếm số giây thẻ hiện trên màn hình', () => {
    const dem = new DemGiayXem();
    expect(dem.giay(100)).toBe(0);
    dem.batDau(0);
    dem.batDau(2_000);
    dem.dung(5_000);
    dem.dung(9_000);
    dem.batDau(10_000);
    expect(dem.giay(12_400)).toBe(7);
  });

  it('tạm dừng phải hỏi lại một lần rồi mới gửi', () => {
    expect(buocTamDung(false, 'bam')).toEqual({ dangHoi: true, gui: false });
    expect(buocTamDung(true, 'xac-nhan')).toEqual({ dangHoi: false, gui: true });
    expect(buocTamDung(true, 'thoi')).toEqual({ dangHoi: false, gui: false });
    expect(buocTamDung(false, 'xac-nhan')).toEqual({ dangHoi: false, gui: false });
  });

  it('báo lỗi gửi bằng lời dễ hiểu', () => {
    expect(loiGuiDuyet(409, 'x')).toContain('bản mới');
    expect(loiGuiDuyet(400, 'Anh/chị đánh dấu đúng giá và ngày trước khi đồng ý')).toBe(
      'Anh/chị đánh dấu đúng giá và ngày trước khi đồng ý',
    );
    expect(loiGuiDuyet(0, undefined)).toContain('bấm lại');
    expect(loiGuiDuyet(422, [{ msg: 'x' }])).toContain('bấm lại');
    // Lỗi phía máy: câu chung, không lộ chữ kỹ thuật của máy chủ.
    for (const status of [500, 502, 503]) {
      expect(loiGuiDuyet(status, 'Python AI Office Core (:8080) unavailable')).toBe(
        'Máy văn phòng đang bận, anh/chị thử lại sau ít phút',
      );
    }
  });

  it('lời duyệt gửi kèm lô của chính bài (Chủ nhật tối trang hiện hai lô)', () => {
    const bai = { ma_bai: 'T1214-06', tuan: '2026-12-14' } as BaiTuan;
    expect(tuanGuiDuyet(bai, '2026-12-21')).toBe('2026-12-14');
    expect(tuanGuiDuyet({ ma_bai: 'T1221-01' } as BaiTuan, '2026-12-21')).toBe('2026-12-21');
  });

  it('gọi đúng API lô tuần và API duyệt', async () => {
    const calls: Array<{ url: string; method?: string; body?: unknown }> = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({
        url,
        method: init?.method,
        body: init?.body ? JSON.parse(String(init.body)) : undefined,
      });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }) as unknown as typeof fetch;
    await fetchTuanNay(fake);
    await duyetBai(
      'T1214-01',
      {
        hanh_dong: 'dong_y',
        ma_bam: 'bam-1',
        giay_xem: 12,
        da_xac_nhan_gia: true,
        tuan: '2026-12-14',
      },
      fake,
    );
    expect(calls).toEqual([
      { url: '/api/v5/chu/tuan-nay', method: 'GET', body: undefined },
      {
        url: '/api/v5/chu/bai/T1214-01',
        method: 'POST',
        body: {
          hanh_dong: 'dong_y',
          ma_bam: 'bam-1',
          ghi_chu: '',
          giay_xem: 12,
          da_xac_nhan_gia: true,
          tuan: '2026-12-14',
        },
      },
    ]);
  });
});

describe('Duyệt đúng bản đã thấy (sửa lỗi soát Task 10)', () => {
  it('bài đỏ luôn mở hết chữ, để giá và ngày không bị khuất', () => {
    const text = chu(
      the({
        mau: 'do',
        chu_thich: 'Giá sốc cuối năm\nHai\nBa\nChỉ 199k tới 31/12',
        tu_rui_ro: ['giá'],
        can_xac_nhan_gia: true,
      }),
    );
    expect(text).toContain('Chỉ 199k tới 31/12');
  });

  it('ảnh hoặc video web không mở được thì chưa cho đồng ý', () => {
    expect(xemDuocTep('thanh-pham/a.webp')).toBe(true);
    expect(xemDuocTep('thanh-pham/a.MOV')).toBe(true);
    expect(xemDuocTep('thanh-pham/a.avi')).toBe(false);
    const html = the({ tep: ['thanh-pham/a.avi'], tep_url: ['/api/v5/phieu/tep?duong=a.avi'] });
    expect(chu(html)).toContain('Em chưa mở được ảnh hoặc video của bài này');
    expect(nut(html, 'Đồng ý')).toContain('disabled=""');
    expect(html).not.toContain('<img');
  });

  it('bài vừa đổi bản khi đang xem thì phải xác nhận đã xem rồi mới đồng ý được', () => {
    const daXem = ghiBanDaXem({}, [bai()]);
    expect(daXem).toEqual({ 'T1214-01': 'bam-1' });
    expect(vuaDoiBan(daXem, bai())).toBe(false);
    const moi = bai({ ma_bam: 'bam-2' });
    expect(vuaDoiBan(ghiBanDaXem(daXem, [moi]), moi)).toBe(true);
    expect(vuaDoiBan({}, moi)).toBe(false);

    const html = renderToStaticMarkup(
      <BaiFacebookCard
        bai={moi}
        tenTrang="Trà An"
        vuaDoi
        onDaXemBanMoi={vi.fn()}
        onDongY={vi.fn()}
        onSua={vi.fn()}
        onBo={vi.fn()}
        onHoanTac={vi.fn()}
      />,
    );
    expect(chu(html)).toContain('Bài vừa được sửa');
    expect(nut(html, 'Tôi đã xem bản mới')).toContain('min-h-12');
    expect(nut(html, 'Đồng ý')).toContain('disabled=""');
  });

  it('Facebook đang giữ bản cũ thì nói rõ, không đánh dấu như bản đang xem', () => {
    const daHen = the({ trang_thai: 'cho', trang_thai_dang: 'da_hen' });
    expect(chu(daHen)).toContain('Facebook đang giữ bản cũ');
    expect(chu(daHen)).toContain(CAU_GO_BAI_DANG_HEN);
    expect(chu(daHen)).not.toContain('Đã hẹn giờ trên Facebook');
    expect(daHen).not.toContain('dau-da-hen');

    const daLen = chu(the({ trang_thai: 'cho', trang_thai_dang: 'da_len' }));
    expect(daLen).toContain('Bản đã lên Facebook là bản cũ');

    const tuDang = the({ trang_thai: 'cho', trang_thai_dang: 'gui_chu_tu_dang' });
    expect(chu(tuDang)).toContain('đừng đăng bản này');
    expect(chu(tuDang)).not.toContain('Lưu video');
    expect(nut(tuDang, 'Chép chữ')).toBeUndefined();
  });

  it('bài đã hẹn giờ: nói thật là bản đang hẹn vẫn lên, Tạm dừng thì người cài đặt gỡ', () => {
    const html = chu(the({ trang_thai: 'dong_y', trang_thai_dang: 'da_hen' }));
    expect(html).toContain(
      'Bản đang hẹn vẫn lên đúng giờ. Muốn gỡ, anh/chị bấm Tạm dừng: em sẽ báo người cài đặt gỡ bài trên Facebook.',
    );
    // Không còn hứa Tạm dừng tự kéo bài về.
    expect(html).not.toContain('Muốn giữ lại thì bấm Tạm dừng');
    expect(html).not.toContain('Muốn bản cũ không lên');
  });

  it('không dùng kiểu khớp chữ làm iPhone cũ không mở được trang', async () => {
    const { readFileSync } = await import('node:fs');
    for (const duong of [
      '../src/portal-v2/features/chu/baiLogic.ts',
      '../src/portal-v2/components/ceo-chat/tinChoChu.ts',
    ]) {
      expect(readFileSync(new URL(duong, import.meta.url), 'utf8')).not.toMatch(/\(\?<[=!]/);
    }
  });
});

describe('Thẻ Tuần này (Task 10)', () => {
  const tuan: TuanNay = {
    tuan: '2026-12-14',
    tieu_de: 'Tuần 14–20/12 · 2 bài · 1 bài cần anh/chị xem kỹ',
    bai: [{ ...baiGia, ma_bai: 'T1214-02' }, bai()],
    tam_dung: false,
    ly_do_tam_dung: '',
  };
  const trang = (data?: TuanNay) =>
    renderToStaticMarkup(
      <TuanNayTab tenTrang="Trà An" duLieuBanDau={data} onSua={vi.fn()} onThayDoi={vi.fn()} />,
    );

  it('dòng tóm tắt ở đầu, các bài, nút tạm dừng ở cuối', () => {
    const html = trang(tuan);
    const text = chu(html);
    expect(html).toContain('data-testid="chu-the-tuan-nay"');
    expect(text.indexOf('Tuần 14–20/12')).toBeLessThan(text.indexOf('Giá chỉ'));
    expect(html.indexOf('bai-T1214-02')).toBeLessThan(html.indexOf('bai-T1214-01'));
    expect(nut(html, 'Tạm dừng đăng bài')).toBeDefined();
    expect(html.lastIndexOf('Tạm dừng đăng bài')).toBeGreaterThan(html.indexOf('bai-T1214-01'));
  });

  it('đang tạm dừng thì nói rõ và không mời tạm dừng nữa', () => {
    const html = trang({ ...tuan, tam_dung: true });
    expect(chu(html)).toContain('Đang tạm dừng đăng bài');
    expect(nut(html, 'Tạm dừng đăng bài')).toBeUndefined();
  });

  it('chưa có bài hoặc đang tải thì có câu trả lời rõ', () => {
    expect(chu(trang({ ...tuan, bai: [] }))).toContain('chưa có bài nào');
    expect(chu(trang())).toContain('Em đang tải bài tuần này');
  });

  it('không dùng thuật ngữ, chữ từ 16px, nút cao từ 48px', () => {
    const tatCa = [
      trang(tuan),
      the({ trang_thai: 'dong_y' }, Date.now() + 5_000),
      the({ trang_thai: 'bo' }),
      the({ trang_thai: 'sua' }),
      the({ trang_thai_dang: 'loi' }),
      the({ trang_thai_dang: 'gui_chu_tu_dang' }),
      the({
        trang_thai_dang: 'da_len',
        link_dang: 'https://www.facebook.com/x/posts/1',
      }),
    ];
    for (const html of tatCa) {
      expect(chu(html)).not.toMatch(TU_CAM);
      expect(html).not.toMatch(CHU_NHO);
      for (const bam of html.match(/<(button|a|label)\b[^>]*>/g) ?? []) {
        expect(bam, bam).toMatch(/min-h-(12|14|16)/);
      }
    }
  });
});
