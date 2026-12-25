// typescript ~5.9 / src/portal-v2/features/chu/baiLogic.ts / Luật hiển thị một bài trong thẻ Tuần này (hàm thuần)
import type { BaiTuan } from './chuApi.js';

export const HOAN_TAC_MS = 10_000;
export const SO_DONG_XEM_TRUOC = 3;
export const SO_CHU_XEM_TRUOC = 160;

export interface DoanChu {
  chu: string;
  ruiRo: boolean;
}

/** Bài đã hẹn trên Facebook: Sửa, Bỏ hay Tạm dừng không tự gỡ nó; Tạm dừng báo người cài đặt gỡ tay. */
export const CAU_GO_BAI_DANG_HEN =
  'Bản đang hẹn vẫn lên đúng giờ. Muốn gỡ, anh/chị bấm Tạm dừng: em sẽ báo người cài đặt gỡ bài trên Facebook.';

/** "Tạm dừng đăng bài" hỏi lại một lần rồi mới gửi. */
export function buocTamDung(
  dangHoi: boolean,
  suKien: 'bam' | 'xac-nhan' | 'thoi',
): { dangHoi: boolean; gui: boolean } {
  if (suKien === 'bam') return { dangHoi: true, gui: false };
  return { dangHoi: false, gui: suKien === 'xac-nhan' && dangHoi };
}

/** Bài đã nằm trong tay bước đăng: không đổi lời đồng ý trên web được nữa. */
export function daVaoLich(bai: BaiTuan): boolean {
  return ['dang_hen', 'da_hen', 'da_len', 'gui_chu_tu_dang'].includes(bai.trang_thai_dang ?? '');
}

/** Lô gửi kèm lời duyệt: lô của chính bài (Chủ nhật tối trang hiện hai lô), máy chủ cũ không ghi thì lấy lô của trang. */
export function tuanGuiDuyet(bai: BaiTuan, tuanTrang?: string): string | undefined {
  return bai.tuan ?? tuanTrang;
}

export function canRutDongY(bai: BaiTuan): boolean {
  return bai.trang_thai === 'dong_y' && !daVaoLich(bai);
}

/** Đếm thời gian thẻ hiện trên màn hình (gửi kèm lời đồng ý). */
export class DemGiayXem {
  private tongMs = 0;
  private tu: number | null = null;

  batDau(now: number): void {
    if (this.tu === null) this.tu = now;
  }

  dung(now: number): void {
    if (this.tu === null) return;
    this.tongMs += now - this.tu;
    this.tu = null;
  }

  giay(now: number): number {
    const dangChay = this.tu === null ? 0 : now - this.tu;
    return Math.round((this.tongMs + dangChay) / 1000);
  }
}

export function duocDongY(bai: BaiTuan, giaDung: boolean, ngayDung: boolean): boolean {
  return !bai.can_xac_nhan_gia || (giaDung && ngayDung);
}

/** Giờ:phút theo giờ Việt Nam; chuỗi không kèm múi giờ thì coi là giờ Việt Nam. */
export function gioPhut(luc: string): string {
  if (/(Z|[+-]\d{2}:?\d{2})$/.test(luc)) {
    const ms = Date.parse(luc);
    if (!Number.isNaN(ms)) return new Date(ms + 7 * 3_600_000).toISOString().slice(11, 16);
  }
  const khop = /(?:^|[T ])(\d{1,2}):(\d{2})/.exec(luc);
  return khop ? `${khop[1].padStart(2, '0')}:${khop[2]}` : '';
}

/** Ngày/tháng đăng theo giờ Việt Nam ("12/12"); chuỗi không kèm múi giờ thì coi là giờ Việt Nam. */
export function ngayThang(luc: string): string {
  const d = ngayGioVn(luc);
  return d ? `${d.ngay}/${d.thang}` : '';
}

const TEN_THU = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];

/** Đầu nhóm của lịch tuần: "Thứ Bảy, 12/12". */
export function thuNgay(luc: string): string {
  const d = ngayGioVn(luc);
  return d ? `${TEN_THU[d.thu]}, ${d.ngay}/${d.thang}` : '';
}

function ngayGioVn(luc: string): { ngay: number; thang: number; thu: number } | null {
  let nam: number;
  let thang: number;
  let ngay: number;
  if (/(Z|[+-]\d{2}:?\d{2})$/.test(luc)) {
    const ms = Date.parse(luc);
    if (Number.isNaN(ms)) return null;
    const vn = new Date(ms + 7 * 3_600_000);
    nam = vn.getUTCFullYear();
    thang = vn.getUTCMonth() + 1;
    ngay = vn.getUTCDate();
  } else {
    const khop = /^(\d{4})-(\d{2})-(\d{2})/.exec(luc);
    if (!khop) return null;
    nam = Number(khop[1]);
    thang = Number(khop[2]);
    ngay = Number(khop[3]);
  }
  const thu = new Date(Date.UTC(nam, thang - 1, ngay)).getUTCDay();
  return { ngay, thang, thu };
}

/** Loại bài theo tệp đính kèm (mã loại của AI như "video-lai" không dành cho chủ đọc). */
export function nhanLoaiBai(bai: Pick<BaiTuan, 'tep'>): string {
  if (bai.tep.some(laVideo)) return 'Video';
  const anh = bai.tep.filter(xemDuocTep).length;
  if (anh > 1) return `${anh} ảnh`;
  return anh === 1 ? 'Ảnh' : 'Chỉ chữ';
}

export function loiGuiDuyet(status: number, detail: unknown): string {
  if (status === 409) return 'Bài vừa được sửa. Đây là bản mới, anh/chị xem lại rồi bấm nhé.';
  // Lỗi phía máy (5xx, cả lỗi cầu nối 502): không đưa chữ kỹ thuật của máy chủ cho chủ shop.
  if (status >= 500) return 'Máy văn phòng đang bận, anh/chị thử lại sau ít phút';
  if (typeof detail === 'string' && detail) return detail;
  return 'Chưa gửi được, anh/chị bấm lại giúp em.';
}

/** Ba dòng đầu, dòng dài quá thì cắt ở khoảng trắng, như Facebook trước khi bấm "Xem thêm". */
export function rutGon(text: string): { hien: string; conNua: boolean } {
  const dong = text.split('\n');
  let hien = dong.slice(0, SO_DONG_XEM_TRUOC).join('\n');
  let conNua = dong.length > SO_DONG_XEM_TRUOC;
  if (hien.length > SO_CHU_XEM_TRUOC) {
    const cat = hien.slice(0, SO_CHU_XEM_TRUOC);
    const khoang = cat.lastIndexOf(' ');
    hien = `${(khoang > 0 ? cat.slice(0, khoang) : cat).trimEnd()}…`;
    conNua = true;
  }
  return { hien, conNua };
}

export function suaPrefill(bai: BaiTuan): string {
  return `Sửa bài ${bai.gio_chu}: `;
}

/** Tách chữ thành đoạn thường và đoạn rủi ro, khớp theo cùng luật với rui_ro.py. */
export function toTuRuiRo(text: string, tu: readonly string[]): DoanChu[] {
  const mau = [...tu]
    .filter(Boolean)
    .sort((a, b) => b.length - a.length)
    .map((t) => {
      const than = t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+');
      const sau = /\p{L}$/u.test(t) ? '(?!\\p{L})' : '';
      return `${than}${sau}`;
    });
  if (mau.length === 0) return [{ chu: text, ruiRo: false }];
  const khop = new RegExp(mau.join('|'), 'giu');
  const doan: DoanChu[] = [];
  let daLay = 0;
  for (let m = khop.exec(text); m; m = khop.exec(text)) {
    // Không dùng kiểu khớp "nhìn lùi" (iPhone cũ không mở được trang): tự xem chữ đứng trước.
    if (/^\p{L}/u.test(m[0]) && /\p{L}$/u.test(text.slice(0, m.index))) {
      khop.lastIndex = m.index + 1;
      continue;
    }
    doan.push({ chu: text.slice(daLay, m.index), ruiRo: false }, { chu: m[0], ruiRo: true });
    daLay = m.index + m[0].length;
  }
  doan.push({ chu: text.slice(daLay), ruiRo: false });
  return doan.filter((d) => d.chu !== '');
}

/** Ghi lại mã bản đầu tiên chủ thấy của mỗi bài trong lúc đang mở trang. */
export function ghiBanDaXem(
  daXem: Record<string, string>,
  bai: readonly BaiTuan[],
): Record<string, string> {
  const moi = bai.filter((b) => daXem[b.ma_bai] === undefined);
  if (moi.length === 0) return daXem;
  return { ...daXem, ...Object.fromEntries(moi.map((b) => [b.ma_bai, b.ma_bam])) };
}

/** Bài bị đổi bản trong lúc chủ đang xem: chưa cho đồng ý ngay, tránh bấm nhầm bản mới. */
export function vuaDoiBan(daXem: Record<string, string>, bai: BaiTuan): boolean {
  const cu = daXem[bai.ma_bai];
  return cu !== undefined && cu !== bai.ma_bam;
}

/** Web chỉ mở được các loại này (khớp FILE_KINDS phía máy chủ). */
export function xemDuocTep(duong: string): boolean {
  return /\.(png|jpe?g|webp|gif)$/i.test(duong) || laVideo(duong);
}

/** Kèm mã bản vào địa chỉ tệp, để trình duyệt không hiện tệp cũ đã lưu tạm. */
export function urlBan(url: string, maBam: string): string {
  return `${url}${url.includes('?') ? '&' : '?'}v=${encodeURIComponent(maBam)}`;
}

/** Quá giờ đăng mà chưa vào lịch: đồng ý nữa cũng không đăng được. */
export function quaGio(bai: BaiTuan, now: number): boolean {
  const gio = Date.parse(bai.gio_dang);
  return !bai.trang_thai_dang && !Number.isNaN(gio) && gio < now;
}

export function linkAnToan(link: string | null | undefined): string | null {
  return link && /^https:\/\//i.test(link) ? link : null;
}

export function laVideo(duong: string): boolean {
  return /\.(mp4|mov|m4v|webm)$/i.test(duong);
}

export type KieuTrangThai = 'cho' | 'xong' | 'dang' | 'tat' | 'loi';

/** Huy hiệu một dòng của lịch tuần: một nhãn ngắn, cùng nghĩa với các dòng tình trạng trong thẻ bài. */
export function trangThaiBai(
  bai: BaiTuan,
  now: number,
): { nhan: string; kieu: KieuTrangThai; link: string | null } {
  const dang = bai.trang_thai_dang;
  const banCu = daVaoLich(bai) && bai.trang_thai !== 'dong_y';
  const ra = (nhan: string, kieu: KieuTrangThai, link: string | null = null) => ({ nhan, kieu, link });
  if (dang === 'da_len') return ra(banCu ? 'Đã đăng (bản cũ)' : 'Đã đăng', 'xong', linkAnToan(bai.link_dang));
  // Chủ bấm Gỡ khỏi lịch: bài vẫn trong Đã lên lịch tới khi Đăng bài xoá xong.
  if ((dang === 'da_hen' || dang === 'dang_hen') && bai.trang_thai === 'bo') return ra('Đang gỡ khỏi lịch', 'dang');
  // Gỡ để đăng bản khác: bài còn chờ duyệt hay chờ hẹn lại thì xét tiếp như bài chưa vào lịch.
  if (dang === 'go_khoi_lich' && (bai.trang_thai === 'bo' || Date.parse(bai.gio_dang) < now)) {
    return ra('Đã gỡ khỏi lịch', 'tat');
  }
  if (dang === 'da_hen') return banCu ? ra('Facebook giữ bản cũ', 'loi') : ra('Đã hẹn trên Facebook', 'xong');
  if (dang === 'dang_hen') return banCu ? ra('Facebook giữ bản cũ', 'loi') : ra('Đang hẹn giờ', 'dang');
  if (dang === 'gui_chu_tu_dang') return banCu ? ra('Bài đã đổi, đừng đăng', 'loi') : ra('Chờ anh/chị tự đăng', 'dang');
  if (dang === 'loi') return ra('Chưa lên được', 'loi');
  if (quaGio(bai, now)) return ra('Quá giờ đăng', 'tat');
  if (bai.trang_thai === 'dong_y') return bai.bai_giu_gio ? ra('Chưa vào lịch', 'cho') : ra('Đã đồng ý', 'xong');
  if (bai.trang_thai === 'bo') return ra('Đã bỏ', 'tat');
  if (bai.trang_thai === 'sua') return ra('Đang sửa', 'dang');
  return ra('Chờ duyệt', 'cho');
}

/** Vì sao bài đã đồng ý vẫn chưa vào lịch: bài cũ cùng giờ còn trên Facebook. Rỗng khi không bị giữ giờ. */
export function cauGiuGio(bai: BaiTuan, now: number): string {
  const cu = bai.bai_giu_gio;
  if (!cu || bai.trang_thai !== 'dong_y' || quaGio(bai, now)) return '';
  return cu.dang_go
    ? 'Đang gỡ bài cũ cùng giờ. Gỡ xong, bài này tự vào lịch.'
    : 'Bài cũ cùng giờ còn trên Facebook. Gỡ bài cũ khỏi lịch, bài này tự vào lịch.';
}

/** Bài không còn đăng nữa (đã gỡ, đã bỏ, quá giờ mà chưa lên) không hiện trên lịch; bài lỗi vẫn hiện để chủ biết. */
export function baiConHien(ds: readonly BaiTuan[], now: number): BaiTuan[] {
  return ds.filter((b) => trangThaiBai(b, now).kieu !== 'tat');
}

/** Chủ đã bấm gỡ mà bài vẫn còn trong lịch, chưa tới giờ: hiện nút "Nhắc gỡ lại" (gửi lại lệnh, không ghi thêm gì). */
export function nhacGoDuoc(bai: BaiTuan, now: number): boolean {
  const gio = Date.parse(bai.gio_dang);
  return (
    (bai.trang_thai_dang === 'da_hen' || bai.trang_thai_dang === 'dang_hen') &&
    bai.trang_thai === 'bo' &&
    !Number.isNaN(gio) &&
    gio > now
  );
}

/** Bài đang hẹn trên Facebook, chưa tới giờ, chủ chưa bấm gỡ: hiện nút "Gỡ khỏi lịch". */
export function goDuoc(bai: BaiTuan, now: number): boolean {
  const gio = Date.parse(bai.gio_dang);
  return (
    (bai.trang_thai_dang === 'da_hen' || bai.trang_thai_dang === 'dang_hen') &&
    bai.trang_thai !== 'bo' &&
    !Number.isNaN(gio) &&
    gio > now
  );
}

/** Bài còn bấm Đồng ý được (nút "Xem & duyệt"); còn lại chỉ "Xem". Cùng điều kiện với nút Đồng ý của thẻ bài. */
export function conDuyetDuoc(bai: BaiTuan, now: number): boolean {
  // Bài chủ đã gỡ khỏi lịch Facebook thì chỉ còn xem (10/12/2026: trước đây vẫn hiện "Xem & duyệt").
  if (bai.trang_thai_dang === 'go_khoi_lich' && bai.trang_thai === 'bo') return false;
  return !daVaoLich(bai) && !quaGio(bai, now) && bai.trang_thai !== 'dong_y';
}

const MS_NGAY = 24 * 3600 * 1000;

/** Khoá ngày theo giờ Việt Nam ("2026-12-12"), để chọn ngày trên lịch. */
export function khoaNgay(luc: string): string {
  if (/(Z|[+-]\d{2}:?\d{2})$/.test(luc)) {
    const ms = Date.parse(luc);
    return Number.isNaN(ms) ? '' : new Date(ms + 7 * 3_600_000).toISOString().slice(0, 10);
  }
  return /^\d{4}-\d{2}-\d{2}/.exec(luc)?.[0] ?? '';
}

export function congNgay(khoa: string, them: number): string {
  return new Date(Date.parse(`${khoa}T00:00:00Z`) + them * MS_NGAY).toISOString().slice(0, 10);
}

/** Thứ Hai của tuần chứa ngày này. */
export function thuHaiCua(khoa: string): string {
  const thu = new Date(`${khoa}T00:00:00Z`).getUTCDay();
  return congNgay(khoa, -((thu + 6) % 7));
}

/** Bài của một ngày, theo giờ đăng. */
export function baiTrongNgay(ds: readonly BaiTuan[], khoa: string): BaiTuan[] {
  return ds
    .filter((b) => khoaNgay(b.gio_dang) === khoa)
    .sort((a, b) => Date.parse(a.gio_dang) - Date.parse(b.gio_dang));
}

/** Các tuần chọn được (thứ Hai): tuần có hôm nay và mọi tuần có bài đang hiện, theo thứ tự. */
export function cacTuanCoBai(ds: readonly BaiTuan[], homNay: string): string[] {
  const tuan = new Set([thuHaiCua(homNay)]);
  for (const b of ds) {
    const k = khoaNgay(b.gio_dang);
    if (k) tuan.add(thuHaiCua(k));
  }
  return [...tuan].sort();
}

/** Sang một tuần thì mở hôm nay nếu tuần đó có hôm nay, không thì ngày đầu tiên có bài. */
export function ngayMoTuan(ds: readonly BaiTuan[], thuHai: string, homNay: string): string {
  if (thuHaiCua(homNay) === thuHai) return homNay;
  const ngay = Array.from({ length: 7 }, (_, i) => congNgay(thuHai, i));
  return ngay.find((k) => baiTrongNgay(ds, k).length > 0) ?? thuHai;
}
