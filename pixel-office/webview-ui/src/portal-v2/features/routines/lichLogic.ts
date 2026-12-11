// typescript ~5.9 / src/portal-v2/features/routines/lichLogic.ts / Luật thuần của trang Lịch tự chạy

export interface LichRow {
  ma: string;
  vai: string;
  ky_nang: string;
  mo_ta: string;
}

const GIO = /\b([01]?\d|2[0-3]):[0-5]\d\b/;

/** Giờ chạy đọc từ mô tả ("… 08:00"), '—' khi mô tả không ghi giờ. */
export function gioTuMoTa(moTa: string): string {
  return GIO.exec(moTa)?.[0] ?? '—';
}

/** Mô tả không lặp lại giờ ở cuối câu (giờ đã có cột riêng). */
export function boGioCuoi(moTa: string): string {
  return moTa.replace(/\s*\b([01]?\d|2[0-3]):[0-5]\d\b\s*$/, '').trim();
}

function phut(gio: string): number {
  const [h, m] = gio.split(':').map(Number);
  return h * 60 + m;
}

/** Việc có giờ trong ngày (xếp theo giờ) và việc theo tuần hay khi cần (giữ thứ tự máy chủ trả). */
export function chiaLich(lich: readonly LichRow[]): { hangNgay: LichRow[]; khac: LichRow[] } {
  const hangNgay = lich.filter((r) => gioTuMoTa(r.mo_ta) !== '—');
  hangNgay.sort((a, b) => phut(gioTuMoTa(a.mo_ta)) - phut(gioTuMoTa(b.mo_ta)));
  return { hangNgay, khac: lich.filter((r) => gioTuMoTa(r.mo_ta) === '—') };
}

export interface BuocVongTuan {
  ten: string;
  khi: string;
}

/**
 * Các bước vòng đăng bài Fanpage bằng lời dễ hiểu, giờ theo lịch cài sẵn (`deploy/windows-vps/register-tasks.ps1`).
 * Bước lạ (bản sau thêm) hiện đúng mã, không bịa giờ.
 */
export const BUOC_VONG_TUAN: Record<string, BuocVongTuan> = {
  'lap-ke-hoach': { ten: 'Lập kế hoạch 6 bài cho tuần sau', khi: 'Thứ Sáu, 7 giờ sáng' },
  'san-xuat': { ten: 'Làm ảnh, video còn thiếu của lô bài', khi: 'Thứ Sáu đến Chủ nhật, 7 giờ sáng' },
  'gui-lo': { ten: 'Gửi anh/chị xem và duyệt lô bài tuần sau', khi: 'Chủ nhật, 5 giờ chiều' },
  'hen-gio': { ten: 'Hẹn giờ trên Facebook các bài đã duyệt', khi: '5 phút một lần, 6 giờ 30 sáng đến 10 giờ tối' },
  'kiem-da-len': { ten: 'Kiểm bài đã lên Facebook, ghi đường link', khi: '8 giờ 30 sáng và 9 giờ tối mỗi ngày' },
  nhac: { ten: 'Nhắc anh/chị bài chưa duyệt khi còn 4 tiếng tới giờ đăng', khi: '30 phút một lần' },
  gac: { ten: 'Người gác: báo khi có bước trễ hay bài hẹn giờ bị kẹt', khi: '30 phút một lần' },
  'tin-khach': {
    ten: 'Nhắc vai Sale kiểm và trả lời tin khách trên ALL1 Chat',
    khi: '24/24: 1 phút một lần khi đang có khách, 5 phút ban ngày, 15 phút ban đêm',
  },
  'so-lieu-kenh': {
    ten: 'Vai Social thu số liệu Fanpage; thứ Năm đọc thêm bình luận',
    khi: '9 giờ 30 tối mỗi ngày; thứ Năm 9 giờ sáng',
  },
  'pheu-tu-khoa': {
    ten: 'Vai Leader rút phễu khách và từ khoá để chọn bài tuần sau',
    khi: 'Thứ Năm, 3 giờ chiều',
  },
};

export function buocVongTuan(ma: string): BuocVongTuan {
  return BUOC_VONG_TUAN[ma] ?? { ten: ma, khi: '' };
}
