// typescript ~5.9 / src/portal-v2/features/chu/chuApi.ts / API của trang điện thoại cho chủ shop (/api/v5/chu/*)
import { getJson, normalizeNfc, postJson } from '@v2/api/portalApi.js';

export const CHU_DEN_API = '/api/v5/chu/den';
export const CHU_CHO_DUYET_API = '/api/v5/chu/cho-duyet';
export const CHU_TAM_DUNG_API = '/api/v5/chu/tam-dung';
export const CHU_TUAN_NAY_API = '/api/v5/chu/tuan-nay';
export const CHU_BAI_API = '/api/v5/chu/bai';
export const CHU_KHOI_DONG_LAI_API = '/api/v5/chu/khoi-dong-lai-workflow';

export function khoiDongLaiWorkflow(fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; cau?: string; detail?: string }>(CHU_KHOI_DONG_LAI_API, {}, fetchImpl);
}

export type MauDen = 'xanh' | 'vang' | 'do';

export interface DenViec {
  nhan: string;
  the: string;
}

export interface NguoiGoi {
  ten: string;
  dien_thoai: string;
}

export interface DenData {
  mau: MauDen;
  cau: string;
  viec: DenViec | null;
  goi: NguoiGoi | null;
}

export interface ChoDuyet {
  bai: number;
  /** Đề nghị quảng cáo đang chờ chủ (máy cũ chưa gửi số này). */
  quang_cao?: number;
  de_xuat: number;
  cau_hoi: number;
  tam_dung: boolean;
  ly_do_tam_dung: string;
}

export interface BaiTuan {
  ma_bai: string;
  /** Thứ Hai của lô chứa bài: Chủ nhật tối trang hiện cả bài còn lại của tuần này lẫn lô tuần sau. */
  tuan?: string;
  gio_dang: string;
  loai: string;
  mau: string;
  vi_sao: string;
  chu_thich: string;
  tep: string[];
  tep_url: string[];
  /** Ảnh bìa nhẹ của tệp video (null với ảnh). */
  bia_url?: (string | null)[];
  /** Tệp còn trên máy chủ; video của bài đã đăng hay đã bỏ bị dọn mỗi đêm. */
  tep_con?: boolean[];
  co_ai: boolean;
  /** Có người do AI tạo (bài luôn đỏ); máy chủ đã gửi sẵn trường này. */
  co_nguoi_ai?: boolean;
  /** Phiếu việc đã làm ra bài này (nếu có). */
  ma_phieu?: string;
  ma_bam: string;
  trang_thai: 'cho' | 'dong_y' | 'bo' | 'sua';
  trang_thai_dang: string | null;
  tu_rui_ro: string[];
  gio_chu: string;
  luc_dang: string | null;
  link_dang: string | null;
  can_xac_nhan_gia: boolean;
  /** Bài đã đồng ý mà bài khác còn giữ đúng giờ này trên Facebook: chưa vào lịch được tới khi gỡ bài đó. */
  bai_giu_gio?: { ma_bai: string; dang_go: boolean } | null;
}

export interface TuanNay {
  tuan: string;
  tieu_de: string;
  bai: BaiTuan[];
  tam_dung: boolean;
  ly_do_tam_dung: string;
}

export interface LoiDuyet {
  hanh_dong: 'dong_y' | 'bo' | 'sua' | 'hoan_tac';
  ma_bam: string;
  ghi_chu?: string;
  giay_xem?: number;
  da_xac_nhan_gia?: boolean;
  tuan?: string;
}

/** Bỏ trống `tuan` (thứ Hai, năm-tháng-ngày) thì máy chủ trả tuần đang hiện. */
export function fetchTuanNay(fetchImpl: typeof fetch = fetch, tuan?: string) {
  const duong = tuan ? `${CHU_TUAN_NAY_API}?tuan=${tuan}` : CHU_TUAN_NAY_API;
  return getJson<TuanNay>(duong, fetchImpl);
}

export function duyetBai(maBai: string, loi: LoiDuyet, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: unknown }>(
    `${CHU_BAI_API}/${encodeURIComponent(maBai)}`,
    {
      hanh_dong: loi.hanh_dong,
      ma_bam: loi.ma_bam,
      ghi_chu: normalizeNfc(loi.ghi_chu ?? ''),
      giay_xem: loi.giay_xem ?? 0,
      da_xac_nhan_gia: loi.da_xac_nhan_gia ?? false,
      tuan: loi.tuan ?? '',
    },
    fetchImpl,
  );
}

/** Chủ gỡ một bài đang hẹn trên Facebook: máy chủ ghi bỏ bài và giao vai Đăng bài xoá trong Đã lên lịch. */
export function goKhoiLich(maBai: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: string; inbox_id?: number }>(
    `${CHU_BAI_API}/${encodeURIComponent(maBai)}/go-khoi-lich`,
    {},
    fetchImpl,
  );
}

export function fetchDen(fetchImpl: typeof fetch = fetch) {
  return getJson<DenData>(CHU_DEN_API, fetchImpl);
}

export function fetchChoDuyet(fetchImpl: typeof fetch = fetch) {
  return getJson<ChoDuyet>(CHU_CHO_DUYET_API, fetchImpl);
}

export function datTamDung(bat: boolean, lyDo = '', fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: string }>(
    CHU_TAM_DUNG_API,
    { bat, ly_do: normalizeNfc(lyDo) },
    fetchImpl,
  );
}
