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
