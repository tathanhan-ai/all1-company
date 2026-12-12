// typescript ~5.9 / pixel-office/webview-ui/test/portalV2QuangCao.test.tsx / vitest
import { type ChoDuyet,CHU_CHO_DUYET_API } from '@v2/features/chu/chuApi.js';
import { DieuKhienQuangCaoView, KhoiQuangCaoView, TheQuangCaoHomNay } from '@v2/features/chu/KhoiQuangCao.js';
import {
  batDauGui,
  CAU_DA_BO,
  CAU_TAT_HET,
  cauDangDung,
  coTheHoanTac,
  coTheHoanTacTatHet,
  doiHanhDong,
  dongHoi,
  goCau,
  gonDungCauTatHet,
  guiDung,
  guiHanhDongQc,
  guiTatHet,
  hanHoanTac,
  hetHan,
  hetHanTatHet,
  hoanTacTatHet,
  LOI_DA_GUI,
  mocHetHanKe,
  moCuaSoQuangCao,
  moHoi,
  nhanTien,
  QC_CHO_DUYET_API,
  QC_DE_NGHI_API,
  QC_DIEU_KHIEN_DAU,
  QC_DUNG_API,
  QC_TAT_HET_API,
  QC_TONG_QUAN_API,
  QC_TRANG_THAI_DAU,
  type QcDaLam,
  type QcTongQuan,
  soNhoTuO,
  taoMayGui,
  thanDung,
  tongCanDuyet,
  xongDung,
  xongHanhDong,
  xongHoanTac,
  xongHoanTacTatHet,
  xongTatHet,
} from '@v2/features/chu/quangCaoLogic.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

function chu(html: string): string {
  return html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
}

function giaFetch(status: number, body: unknown) {
  return vi.fn(async () => ({ ok: status < 400, status, json: async () => body }) as unknown as Response);
}

function bodyDau(f: ReturnType<typeof giaFetch>): unknown {
  const goi = f.mock.calls[0] as unknown as [string, RequestInit];
  return JSON.parse(String(goi[1].body));
}

const DE_NGHI = [
  { ma: 'QC-1', ma_bam: 'bam-1', cau: 'Tăng ngân sách chiến dịch Trà lên 360.000đ', het_han: '2026-12-10T09:00:00+07:00' },
];

const KHONG_LAM = { dangGui: false, bayGio: 1000, onHanhDong: vi.fn(), onHoanTac: vi.fn() };

describe('Quảng cáo trên trang của chủ (Task 15b)', () => {
  it('địa chỉ đúng', () => {
    expect(QC_CHO_DUYET_API).toBe('/api/v5/qc/cho-duyet');
    expect(QC_TONG_QUAN_API).toBe('/api/v5/qc/tong-quan');
    expect(QC_DE_NGHI_API).toBe('/api/v5/qc/de-nghi');
    expect(CHU_CHO_DUYET_API).toBe('/api/v5/chu/cho-duyet');
  });

  it('thẻ hiện câu đề nghị và ba nút Duyệt, Bỏ, Sửa số', () => {
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={DE_NGHI} daLam={[]} loi="" {...KHONG_LAM} />));
    expect(html).toContain('Tăng ngân sách chiến dịch Trà lên 360.000đ');
    for (const nut of ['Duyệt', 'Bỏ', 'Sửa số']) expect(html).toContain(nut);
    expect(html).toContain('Quảng cáo');
  });

  it('quảng cáo mới hiện đủ hình, lời, người xem, tiền; không có nút Sửa số (12/12/2026)', () => {
    const qc = {
      ten: 'Reel nỗi đau',
      trang: 'All1',
      tep: 'thanh-pham/261212-07/reel 1.mp4',
      la_video: true,
      loi_chinh: 'Khách nhắn mà không ai trả lời?',
      tieu_de: 'Nhắn cho All1',
      ai_xem: '25–45 tuổi, toàn quốc',
      ngan_sach_viet: '100.000đ',
    };
    const ve = (la_video: boolean) =>
      renderToStaticMarkup(
        <KhoiQuangCaoView
          deNghi={[{ ...DE_NGHI[0], sua_duoc: false, quang_cao_moi: { ...qc, la_video } }]}
          daLam={[]}
          loi=""
          {...KHONG_LAM}
        />,
      );
    const html = ve(true);
    for (const t of [qc.ten, qc.loi_chinh, qc.tieu_de, qc.ai_xem, '100.000đ mỗi ngày', 'Trang All1', 'để tắt', 'Duyệt', 'Bỏ']) {
      expect(chu(html)).toContain(t);
    }
    expect(chu(html)).not.toContain('Sửa số');
    expect(html).toContain('/api/v5/phieu/tep?duong=thanh-pham%2F261212-07%2Freel%201.mp4');
    expect(html).toContain('<video');
    expect(ve(false)).toContain('<img');
  });

  it('cửa sổ bật lên: nhường việc gấp, "Để sau" thì thôi, còn Hoàn tác thì giữ mở', () => {
    const ds = [{ ma_bam: 'a' }, { ma_bam: 'b' }];
    expect(moCuaSoQuangCao(false, ds, new Set(), false)).toBe(true);
    expect(moCuaSoQuangCao(true, ds, new Set(), true)).toBe(false);
    expect(moCuaSoQuangCao(false, ds, new Set(['a']), false)).toBe(true);
    expect(moCuaSoQuangCao(false, ds, new Set(['a', 'b']), false)).toBe(false);
    expect(moCuaSoQuangCao(false, [], new Set(), true)).toBe(true);
    expect(moCuaSoQuangCao(false, [], new Set(), false)).toBe(false);
  });

  it('Duyệt gửi đúng mã và ma_bam', async () => {
    const f = giaFetch(200, { ok: true });
    const kq = await guiHanhDongQc('QC-1', { hanh_dong: 'dong_y', ma_bam: 'bam-1' }, f as unknown as typeof fetch);
    expect(kq.ok).toBe(true);
    const goi = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(goi[0]).toBe('/api/v5/qc/de-nghi/QC-1');
    expect(goi[1].method).toBe('POST');
    expect(bodyDau(f)).toEqual({ hanh_dong: 'dong_y', ma_bam: 'bam-1' });
  });

  it('Sửa số gửi gia_tri_moi nguyên; hoàn tác dùng ma_moi và ma_bam_moi', async () => {
    const f = giaFetch(200, { ok: true, ma_moi: 'QC-2', ma_bam_moi: 'bam-2' });
    const kq = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'sua', ma_bam: 'bam-1', gia_tri_moi: soNhoTuO('350000', 0) as number },
      f as unknown as typeof fetch,
    );
    expect(bodyDau(f)).toEqual({ hanh_dong: 'sua', ma_bam: 'bam-1', gia_tri_moi: 350000 });
    const da = doiHanhDong(DE_NGHI[0], 'sua', kq, 1000);
    expect(da).toMatchObject({ ma: 'QC-2', ma_bam: 'bam-2', loai: 'sua' });
    expect(soNhoTuO('350.000', 0)).toBe(350000);
    expect(soNhoTuO('3,5', 0)).toBeNull();
    expect(soNhoTuO('0', 0)).toBeNull();
    expect(soNhoTuO('', 0)).toBeNull();
    expect(soNhoTuO('-5', 0)).toBeNull();
    expect(soNhoTuO('abc', 0)).toBeNull();
  });

  it('Sửa số đổi đúng đơn vị nhỏ nhất theo tiền tệ: VND và USD', () => {
    expect(soNhoTuO('360.000', 0)).toBe(360000);
    expect(soNhoTuO('360000', 0)).toBe(360000);
    expect(soNhoTuO('12,50', 2)).toBe(1250);
    expect(soNhoTuO('12,5', 2)).toBe(1250);
    expect(soNhoTuO('12', 2)).toBe(1200);
    expect(soNhoTuO('1.250,05', 2)).toBe(125005);
    expect(soNhoTuO('12,505', 2)).toBeNull();
    expect(soNhoTuO('0,00', 2)).toBeNull();
    expect(soNhoTuO('12.5', 2)).toBeNull();
    expect(soNhoTuO('-12,50', 2)).toBeNull();
    const usd = { ...DE_NGHI[0], tien_te: 'USD', so_mu: 2 };
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={[usd, DE_NGHI[0]]} daLam={[]} loi="" {...KHONG_LAM} />));
    expect(nhanTien('USD')).toBe('USD');
    expect(nhanTien('VND')).toBe('đ');
    expect(nhanTien(undefined)).toBe('đ');
    expect(html).toContain('Sửa số');
  });

  it('Hoàn tác hiện trong 10 giây rồi hết, và gửi hoan_tac cùng mã', async () => {
    const da: QcDaLam = doiHanhDong(DE_NGHI[0], 'dong_y', { ok: true, status: 200, data: {} }, 1000);
    expect(hanHoanTac(da, 1000 + 9_999)).toBe(true);
    expect(hanHoanTac(da, 1000 + 10_000)).toBe(false);
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={[]} daLam={[da]} loi="" {...KHONG_LAM} />));
    expect(html).toContain('Hoàn tác');
    const f = giaFetch(200, { ok: true });
    await guiHanhDongQc(da.ma, { hanh_dong: 'hoan_tac', ma_bam: da.ma_bam }, f as unknown as typeof fetch);
    expect(bodyDau(f)).toEqual({ hanh_dong: 'hoan_tac', ma_bam: 'bam-1' });
  });

  it('lỗi 400 hiện đúng lời của máy chủ; 401 và 409 có lời dễ hiểu', async () => {
    const kq400 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'sua', ma_bam: 'x', gia_tri_moi: 9 },
      giaFetch(400, { detail: 'Mức này vượt trần 300.000đ mỗi ngày.' }) as unknown as typeof fetch,
    );
    expect(kq400.ok).toBe(false);
    expect(kq400.loi).toBe('Mức này vượt trần 300.000đ mỗi ngày.');
    const kq401 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'dong_y', ma_bam: 'x' },
      giaFetch(401, { detail: 'Yêu cầu không có chữ ký' }) as unknown as typeof fetch,
    );
    expect(kq401.loi).toMatch(/anh\/chị/);
    expect(kq401.loi).not.toMatch(/chữ ký/);
    const kq409 = await guiHanhDongQc(
      'QC-1',
      { hanh_dong: 'dong_y', ma_bam: 'x' },
      giaFetch(409, { detail: 'Đề nghị đã thay đổi, anh/chị xem lại rồi duyệt lại' }) as unknown as typeof fetch,
    );
    expect(kq409.loi).toContain('Đề nghị đã thay đổi');
    const html = chu(renderToStaticMarkup(<KhoiQuangCaoView deNghi={DE_NGHI} daLam={[]} loi={kq400.loi} {...KHONG_LAM} />));
    expect(html).toContain('Mức này vượt trần 300.000đ mỗi ngày.');
  });

  it('huy hiệu cộng cả đề nghị quảng cáo, không đổi nghĩa các số kia', () => {
    const cd: ChoDuyet = { bai: 2, quang_cao: 3, de_xuat: 1, cau_hoi: 1, tam_dung: false, ly_do_tam_dung: '' };
    expect(tongCanDuyet(cd)).toBe(5);
    expect(tongCanDuyet({ ...cd, quang_cao: undefined })).toBe(2);
    expect(tongCanDuyet(null)).toBe(0);
  });

  it('thẻ Quảng cáo hôm nay: tiền chi, trần, việc em tự làm, và không dùng chữ cấm', () => {
    const tq: QcTongQuan = {
      ngay: '2026-12-09',
      tien_te: [
        { tien_te: 'VND', chi_hom_nay: 120000, chi_hom_nay_viet: '120.000đ', tran: 300000, tran_viet: '300.000đ' },
      ],
      nhan_su: [
        {
          ma: 'facebook-ads',
          ten: 'Quảng cáo Facebook',
          cap: 2,
          tien_do: { cap: 2, duyet_khong_sua: 6, chuoi: 3, su_co_14_ngay: 0, ngay_o_cap: 1, du_dieu_kien_len: null, can_chu_cho_phep: false },
        },
      ],
      so_viec_tu_lam_hom_nay: 2,
      so_cho_duyet: 1,
    };
    const html = chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={tq} />));
    expect(html).toContain('Quảng cáo hôm nay');
    expect(html).toContain('120.000đ');
    expect(html).toContain('300.000đ');
    expect(html).toContain('2 việc');
    expect(html).not.toMatch(/(?<!\p{L})(vai|phiếu|Lv|token|API)(?!\p{L})/iu);
    expect(chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={null} />))).toBe('');
  });
});

describe('Luồng duyệt, Hoàn tác, hết hạn (trạng thái thuần mà khối thật dùng)', () => {
  const OK = { ok: true, status: 200, data: {} };
  const T0 = 5_000;

  it('Duyệt rồi Hoàn tác trong 10 giây gửi hoan_tac, rồi thẻ được hiện lại', async () => {
    let st = xongHanhDong(batDauGui(QC_TRANG_THAI_DAU), DE_NGHI[0], 'dong_y', OK, T0);
    expect(st.an.has('QC-1')).toBe(true);
    expect(st.daLam).toHaveLength(1);
    expect(coTheHoanTac(st.daLam[0], T0 + 9_000)).toBe(true);
    const f = giaFetch(200, { ok: true });
    const may = taoMayGui(f as unknown as typeof fetch);
    const kq = await may.gui(st.daLam[0].ma, { hanh_dong: 'hoan_tac', ma_bam: st.daLam[0].ma_bam });
    expect(bodyDau(f)).toEqual({ hanh_dong: 'hoan_tac', ma_bam: 'bam-1' });
    st = xongHoanTac(st, st.daLam[0], kq!);
    expect(st.daLam).toHaveLength(0);
    expect(st.an.has('QC-1')).toBe(false);
  });

  it('hết 10 giây thì hàng Hoàn tác biến mất, thẻ vẫn ẩn', () => {
    const st = xongHanhDong(QC_TRANG_THAI_DAU, DE_NGHI[0], 'dong_y', OK, T0);
    expect(mocHetHanKe(st)).toBe(T0 + 10_000);
    expect(hetHan(st, T0 + 9_999).daLam).toHaveLength(1);
    const sau = hetHan(st, T0 + 10_000);
    expect(sau.daLam).toHaveLength(0);
    expect(sau.an.has('QC-1')).toBe(true);
    expect(mocHetHanKe(sau)).toBeNull();
  });

  it('Bỏ: không có nút Hoàn tác, chỉ một dòng nói em đã bỏ', () => {
    const st = xongHanhDong(QC_TRANG_THAI_DAU, DE_NGHI[0], 'bo', OK, T0);
    expect(coTheHoanTac(st.daLam[0], T0 + 1)).toBe(false);
    const html = chu(
      renderToStaticMarkup(
        <KhoiQuangCaoView deNghi={[]} daLam={st.daLam} loi="" dangGui={false} bayGio={T0 + 1} onHanhDong={vi.fn()} onHoanTac={vi.fn()} />,
      ),
    );
    expect(html).toContain(CAU_DA_BO);
    expect(html).not.toContain('Hoàn tác');
    const duyet = xongHanhDong(QC_TRANG_THAI_DAU, DE_NGHI[0], 'dong_y', OK, T0);
    const htmlDuyet = chu(
      renderToStaticMarkup(
        <KhoiQuangCaoView deNghi={[]} daLam={duyet.daLam} loi="" dangGui={false} bayGio={T0 + 1} onHanhDong={vi.fn()} onHoanTac={vi.fn()} />,
      ),
    );
    expect(htmlDuyet).toContain('Hoàn tác');
    const htmlHet = chu(
      renderToStaticMarkup(
        <KhoiQuangCaoView deNghi={[]} daLam={duyet.daLam} loi="" dangGui={false} bayGio={T0 + 10_000} onHanhDong={vi.fn()} onHoanTac={vi.fn()} />,
      ),
    );
    expect(htmlHet).not.toContain('Hoàn tác');
  });

  it('bấm đúp chỉ gửi một yêu cầu', async () => {
    let xong: (v: unknown) => void = () => undefined;
    const f = vi.fn(
      () => new Promise((giai) => { xong = giai; }),
    );
    const may = taoMayGui(f as unknown as typeof fetch);
    const thu = { hanh_dong: 'dong_y' as const, ma_bam: 'bam-1' };
    const lan1 = may.gui('QC-1', thu);
    const lan2 = await may.gui('QC-1', thu);
    expect(lan2).toBeNull();
    expect(f).toHaveBeenCalledTimes(1);
    xong({ ok: true, status: 200, json: async () => ({ ok: true }) });
    expect((await lan1)?.ok).toBe(true);
    const lan3 = may.gui('QC-1', thu);
    expect(f).toHaveBeenCalledTimes(2);
    xong({ ok: true, status: 200, json: async () => ({}) });
    await lan3;
  });

  it('401 "đã được dùng" nói lần trước đã tới nơi; 401 khác giữ lời cũ; mọi kết quả lỗi để lại lời cho chủ', async () => {
    const dung = await guiHanhDongQc('QC-1', { hanh_dong: 'dong_y', ma_bam: 'x' }, giaFetch(401, { detail: 'Yêu cầu này đã được dùng' }) as unknown as typeof fetch);
    expect(dung.loi).toBe(LOI_DA_GUI);
    const khac = await guiHanhDongQc('QC-1', { hanh_dong: 'dong_y', ma_bam: 'x' }, giaFetch(401, { detail: 'Yêu cầu không có chữ ký' }) as unknown as typeof fetch);
    expect(khac.loi).not.toBe(LOI_DA_GUI);
    const st = xongHanhDong(batDauGui(QC_TRANG_THAI_DAU), DE_NGHI[0], 'dong_y', dung, T0);
    expect(st.loi).toBe(LOI_DA_GUI);
    expect(st.dangGui).toBe(false);
    expect(st.an.has('QC-1')).toBe(false);
  });
});


describe('Dừng AI quảng cáo, Cho chạy lại, Tắt hết (Task 16b)', () => {
  const CHUA_DUNG = { bat: false, ly_do: '', luc: null };
  const DANG_DUNG = { bat: true, ly_do: 'Anh/chị bấm Dừng', luc: '2026-12-09T08:30:00+07:00' };
  const vh = (dung: typeof CHUA_DUNG, st = QC_DIEU_KHIEN_DAU, bayGio = 0) =>
    chu(
      renderToStaticMarkup(
        <DieuKhienQuangCaoView
          dung={dung}
          st={st}
          bayGio={bayGio}
          onHoi={vi.fn()}
          onThoi={vi.fn()}
          onGo={vi.fn()}
          onDung={vi.fn()}
          onTatHet={vi.fn()}
          onHoanTac={vi.fn()}
        />,
      ),
    );

  it('địa chỉ và thân yêu cầu của Dừng và Cho chạy lại', async () => {
    expect(QC_DUNG_API).toBe('/api/v5/qc/dung');
    expect(QC_TAT_HET_API).toBe('/api/v5/qc/tat-het');
    expect(thanDung(true)).toEqual({ bat: true, ly_do: 'Anh/chị bấm Dừng' });
    expect(thanDung(false)).toEqual({ bat: false, ly_do: '' });
    const f = giaFetch(200, { ok: true, bat: true });
    await guiDung(true, f as unknown as typeof fetch);
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe('/api/v5/qc/dung');
    expect(bodyDau(f)).toEqual({ bat: true, ly_do: 'Anh/chị bấm Dừng' });
    const g = giaFetch(200, { ok: true, bat: false });
    await guiDung(false, g as unknown as typeof fetch);
    expect(bodyDau(g)).toEqual({ bat: false, ly_do: '' });
  });

  it('chưa dừng: nút Dừng AI quảng cáo và Tắt hết; đang dừng: dòng báo kèm giờ và nút Cho chạy lại', () => {
    const chua = vh(CHUA_DUNG);
    expect(chua).toContain('Dừng AI quảng cáo');
    expect(chua).toContain('Tắt hết quảng cáo');
    expect(chua).not.toContain('Cho chạy lại');
    const dang = vh(DANG_DUNG);
    expect(dang).toContain('Em đang dừng mọi việc tự làm với quảng cáo (từ 08:30 ngày 09/12)');
    expect(dang).toContain('Cho chạy lại');
    expect(dang).not.toContain('Dừng AI quảng cáo');
    expect(cauDangDung({ bat: true, ly_do: '', luc: null })).toBe('Em đang dừng mọi việc tự làm với quảng cáo');
  });

  it('bấm Dừng thì hỏi lại đúng câu, chưa gửi gì', () => {
    const st = moHoi(QC_DIEU_KHIEN_DAU, 'dung');
    const html = vh(CHUA_DUNG, st);
    expect(html).toContain('Em sẽ dừng mọi việc em tự làm với quảng cáo. Quảng cáo đang chạy vẫn chạy. Anh/chị chắc chứ?');
    expect(html).toContain('Đồng ý dừng');
    expect(vh(CHUA_DUNG, dongHoi(st))).toContain('Dừng AI quảng cáo');
  });

  it('Tắt hết chỉ gửi khi gõ đúng cụm TẮT HẾT', async () => {
    const f = giaFetch(200, { ok: true, so_luong: 0, de_nghi: [] });
    for (const sai of ['', 'tat het', 'TẮT', 'TẮT HẾT NHÉ']) {
      expect(gonDungCauTatHet(sai)).toBe(false);
      expect(await guiTatHet(sai, f as unknown as typeof fetch)).toBeNull();
    }
    expect(f).not.toHaveBeenCalled();
    expect(gonDungCauTatHet(' tắt  hết ')).toBe(true);
    const kq = await guiTatHet('TẮT HẾT', f as unknown as typeof fetch);
    expect(kq?.ok).toBe(true);
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe('/api/v5/qc/tat-het');
    expect(bodyDau(f)).toEqual({ xac_nhan: CAU_TAT_HET });
    // nút chỉ bật khi gõ đúng
    const st = moHoi(QC_DIEU_KHIEN_DAU, 'tat_het');
    const htmlRaw = (go: string) =>
      renderToStaticMarkup(
        <DieuKhienQuangCaoView dung={CHUA_DUNG} st={goCau(st, go)} bayGio={0} onHoi={vi.fn()} onThoi={vi.fn()} onGo={vi.fn()} onDung={vi.fn()} onTatHet={vi.fn()} onHoanTac={vi.fn()} />,
      );
    expect(htmlRaw('TẮT')).toMatch(/disabled=""[^>]*>Tắt hết quảng cáo/);
    expect(htmlRaw('TẮT HẾT')).not.toMatch(/disabled=""[^>]*>Tắt hết quảng cáo/);
  });

  it('Tắt hết xong: "Em đang tắt N mục", Hoàn tác 10 giây gửi hoan_tac cho từng mục, rồi hết hạn', async () => {
    const T0 = 7_000;
    const kq = { ok: true, status: 200, data: { so_luong: 2, de_nghi: [{ ma: 'QC-A', ma_bam: 'ba' }, { ma: 'QC-B', ma_bam: 'bb' }] } };
    let st = xongTatHet(moHoi(QC_DIEU_KHIEN_DAU, 'tat_het'), kq, T0);
    expect(st.bao).toBe('Em đang tắt 2 mục');
    const html = vh(CHUA_DUNG, st, T0 + 9_000);
    expect(html).toContain('Em đang tắt 2 mục');
    expect(html).toContain('Hoàn tác');
    expect(coTheHoanTacTatHet(st, T0 + 9_999)).toBe(true);
    expect(vh(CHUA_DUNG, st, T0 + 10_000)).not.toContain('Hoàn tác');
    expect(hetHanTatHet(st, T0 + 10_000).tatHet).toBeNull();
    const f = giaFetch(200, { ok: true });
    const { loi, soLanGui } = await hoanTacTatHet(st.tatHet!, f as unknown as typeof fetch);
    expect(loi).toBeNull();
    expect(soLanGui).toBe(2);
    const goi = f.mock.calls as unknown as [string, RequestInit][];
    expect(goi.map((g) => g[0])).toEqual(['/api/v5/qc/de-nghi/QC-A', '/api/v5/qc/de-nghi/QC-B']);
    expect(goi.map((g) => JSON.parse(String(g[1].body)))).toEqual([
      { hanh_dong: 'hoan_tac', ma_bam: 'ba' },
      { hanh_dong: 'hoan_tac', ma_bam: 'bb' },
    ]);
    st = xongHoanTacTatHet(st, loi);
    expect(st.tatHet).toBeNull();
  });

  it('lỗi 400, 401, 409 đều trả lời dễ hiểu, đóng câu hỏi và không mất lời; 401 đã dùng nói đã gửi rồi', async () => {
    const st0 = moHoi(QC_DIEU_KHIEN_DAU, 'dung');
    const bad = await guiDung(true, giaFetch(409, { detail: 'Việc này không còn hợp lệ' }) as unknown as typeof fetch);
    const st1 = xongDung(st0, bad);
    expect(st1.loi).toBe('Việc này không còn hợp lệ');
    expect(st1.hoi).toBe('khong');
    expect(st1.dangGui).toBe(false);
    const dung = await guiDung(true, giaFetch(401, { detail: 'Yêu cầu này đã được dùng' }) as unknown as typeof fetch);
    expect(xongDung(st0, dung).loi).toBe(LOI_DA_GUI);
    const tatSai = await guiTatHet('TẮT HẾT', giaFetch(400, { detail: 'Anh/chị gõ đúng chữ TẮT HẾT để xác nhận' }) as unknown as typeof fetch);
    const st2 = xongTatHet(goCau(moHoi(QC_DIEU_KHIEN_DAU, 'tat_het'), 'TẮT HẾT'), tatSai!, 1);
    expect(st2.loi).toContain('gõ đúng chữ');
    expect(st2.tatHet).toBeNull();
    const loiHT = xongHoanTacTatHet(st2, { ok: false, status: 409, data: {}, loi: 'Đã quá 10 giây' });
    expect(loiHT.loi).toBe('Đã quá 10 giây');
  });

  it('không dùng chữ cấm trong lời cho chủ', () => {
    const tat = xongTatHet(moHoi(QC_DIEU_KHIEN_DAU, 'tat_het'), { ok: true, status: 200, data: { so_luong: 1, de_nghi: [{ ma: 'x', ma_bam: 'y' }] } }, 0);
    for (const html of [vh(CHUA_DUNG), vh(DANG_DUNG), vh(CHUA_DUNG, moHoi(QC_DIEU_KHIEN_DAU, 'dung')), vh(CHUA_DUNG, moHoi(QC_DIEU_KHIEN_DAU, 'tat_het')), vh(CHUA_DUNG, tat, 1)]) {
      expect(html).not.toMatch(/(?<!\p{L})(vai|phiếu|Lv|token|API)(?!\p{L})/iu);
    }
  });

  it('thẻ Quảng cáo hôm nay hiện phần điều khiển được truyền vào, kể cả khi chỉ có trạng thái dừng', () => {
    const tq: QcTongQuan = { ngay: '2026-12-09', tien_te: [], nhan_su: [], so_viec_tu_lam_hom_nay: 0, so_cho_duyet: 0, dung_khan_cap: DANG_DUNG };
    const html = chu(renderToStaticMarkup(<TheQuangCaoHomNay tongQuan={tq} dieuKhien={<b>NUT-DIEU-KHIEN</b>} />));
    expect(html).toContain('NUT-DIEU-KHIEN');
  });
});
