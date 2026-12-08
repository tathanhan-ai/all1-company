// typescript ~5.9 / src/portal-v2/features/chu/baiLogic.ts / Luật hiển thị một bài trong thẻ Tuần này (hàm thuần)
import type { BaiTuan } from './chuApi.js';

export const HOAN_TAC_MS = 10_000;
export const SO_DONG_XEM_TRUOC = 3;
export const SO_CHU_XEM_TRUOC = 160;

export interface DoanChu {
  chu: string;
  ruiRo: boolean;
}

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
      const truoc = /^\p{L}/u.test(t) ? '(?<!\\p{L})' : '';
      const sau = /\p{L}$/u.test(t) ? '(?!\\p{L})' : '';
      return `${truoc}${than}${sau}`;
    });
  if (mau.length === 0) return [{ chu: text, ruiRo: false }];
  return text
    .split(new RegExp(`(${mau.join('|')})`, 'giu'))
    .map((chu, i) => ({ chu, ruiRo: i % 2 === 1 }))
    .filter((doan) => doan.chu !== '');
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
