// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/phieu/keoTha.ts / Luật thả thẻ trên bảng phiếu
import type { PhieuDto, TrangThai } from '../../api/phieuApi.js';
import { buocChu, CAU_KHONG_KEO_TAY, NHAN_TRANG_THAI } from './trangThai.js';

export type KetQuaTha =
  | { loai: 'bo_qua' }
  | { loai: 'gui'; than: { trang_thai: TrangThai } }
  | { loai: 'bat_ve'; cau: string };

/** Một lần thả thẻ vào cột `den`: bỏ qua, gửi PATCH, hoặc bật về kèm câu giải thích. */
export function ketQuaTha(phieu: PhieuDto, den: TrangThai): KetQuaTha {
  switch (buocChu(phieu.trang_thai, den)) {
    case 'giu_nguyen':
      return { loai: 'bo_qua' };
    case 'duoc':
      return { loai: 'gui', than: { trang_thai: den } };
    case 'khong_duoc':
      return { loai: 'bat_ve', cau: CAU_KHONG_KEO_TAY };
  }
}

/** Đặt tạm trạng thái mới cho các mã có trong `ghiDe` (chưa đợi máy chủ). */
export function apGhiDe(
  ds: readonly PhieuDto[],
  ghiDe: Readonly<Record<string, TrangThai>>,
): PhieuDto[] {
  return ds.map((p) => {
    const moi = ghiDe[p.ma];
    return moi === undefined ? p : { ...p, trang_thai: moi, nhan_trang_thai: NHAN_TRANG_THAI[moi] };
  });
}
