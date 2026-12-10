// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/giaoViec.ts / Luật thuần của hộp Giao việc mới
import { normalizeNfc } from '../../../crm/crmApi.js';
import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import type { DuAn, KetQuaGiao, NhanSu, TaoPhieuBody, UuTien } from '../../api/phieuApi.js';
import { SAU_DONG_BAN_DAU } from './mauMucTieu.js';

export interface MauGiaoViec {
  nguoiNhan?: string;
  phieuCha?: string | null;
  duAnId?: number | null;
  moSauDong?: boolean;
}

export const KHOA_NGUOI_NHAN = 'vn_v2_giao_viec_nguoi_nhan';
export const KHOA_DU_AN = 'vn_v2_giao_viec_du_an';

export interface FormGiaoViec {
  tieuDe: string;
  moTa: string;
  nguoiNhan: string;
  uuTien: UuTien;
  duAnId: number | null;
  phieuCha: string | null;
  trangThai: 'todo' | 'backlog';
  sauDongMo: boolean;
  sauDong: { han: string; nganSach: string; rangBuoc: string; xongKhi: string; canDuyet: string };
}

/** Vai đang bật đầu tiên trong thứ tự: mẫu, đã lưu, CEO, rồi vai bật đầu danh sách. Không có thì ''. */
export function nguoiNhanMacDinh(
  roster: readonly RosterRoleItem[],
  daLuu: string | null,
  mau?: string,
): string {
  const bat = (slug: string | null | undefined): string | null =>
    slug && roster.some((r) => r.slug === slug && r.active) ? slug : null;
  return bat(mau) ?? bat(daLuu) ?? bat('ceo') ?? roster.find((r) => r.active)?.slug ?? '';
}

export function duAnMacDinh(
  duAn: readonly DuAn[],
  daLuu: string | null,
  mau?: number | null,
): number | null {
  if (mau !== undefined) {
    return mau !== null && duAn.some((d) => d.id === mau) ? mau : null;
  }
  if (daLuu === null || !/^\d+$/.test(daLuu)) return null;
  const id = Number(daLuu);
  const d = duAn.find((x) => x.id === id);
  return d && d.dac_biet !== 'khoi_tao' ? id : null;
}

export function formBanDau(
  roster: readonly RosterRoleItem[],
  duAn: readonly DuAn[],
  storage: Pick<Storage, 'getItem'> | null,
  mau?: MauGiaoViec,
): FormGiaoViec {
  const doc = (k: string): string | null => {
    try {
      return storage?.getItem(k) ?? null;
    } catch {
      return null;
    }
  };
  const nguoiNhan = nguoiNhanMacDinh(roster, doc(KHOA_NGUOI_NHAN), mau?.nguoiNhan);
  return {
    tieuDe: '',
    moTa: '',
    nguoiNhan,
    uuTien: 'medium',
    duAnId: duAnMacDinh(duAn, doc(KHOA_DU_AN), mau?.duAnId),
    phieuCha: mau?.phieuCha ?? null,
    trangThai: 'todo',
    sauDongMo: Boolean(mau?.moSauDong) && nguoiNhan === 'ceo',
    sauDong: { ...SAU_DONG_BAN_DAU },
  };
}

function nganSachHopLe(s: string): boolean {
  return /^\d+$/.test(s.trim());
}

export function loiForm(f: FormGiaoViec): string | null {
  const tieuDe = f.tieuDe.trim();
  if (!tieuDe) return 'Cần tiêu đề';
  if (tieuDe.length > 200) return 'Tiêu đề tối đa 200 ký tự';
  if (f.nguoiNhan === 'ceo' && f.sauDongMo && !nganSachHopLe(f.sauDong.nganSach)) {
    return 'Ngân sách phải là số không âm';
  }
  return null;
}

export function thanGiao(f: FormGiaoViec): TaoPhieuBody {
  const tieuDe = normalizeNfc(f.tieuDe.trim());
  const than: TaoPhieuBody = {
    tieu_de: tieuDe,
    mo_ta: normalizeNfc(f.moTa),
    nguoi_nhan: f.nguoiNhan,
    uu_tien: f.uuTien,
    du_an_id: f.duAnId,
    phieu_cha: f.phieuCha,
    trang_thai: f.trangThai,
  };
  if (f.nguoiNhan === 'ceo' && f.sauDongMo) {
    than.mo_ta = '';
    than.sau_dong = {
      muc_tieu: tieuDe,
      han: normalizeNfc(f.sauDong.han),
      ngan_sach_vnd: Number(f.sauDong.nganSach),
      rang_buoc: normalizeNfc(f.sauDong.rangBuoc),
      xong_khi: normalizeNfc(f.sauDong.xongKhi),
      can_toi_duyet: normalizeNfc(f.sauDong.canDuyet),
    };
  }
  return than;
}

const LINK_DOAN_CHAT = /^claude:\/\/claude\.ai\/epitaxy\/local_[A-Za-z0-9_-]+$/;

export interface NutMoDoanChat {
  nhan: string;
  href: string;
}

/** Nút "Mở đoạn chat <tên>" khi việc chưa ai nhận vì đoạn chat của người nhận đang tắt; link do máy chủ trả. */
export function nutMoDoanChat(nhanSu?: NhanSu | null): NutMoDoanChat | null {
  if (nhanSu?.trang_thai !== 'chua_co_doan_chat') return null;
  const href = nhanSu.link_doan_chat ?? '';
  if (!LINK_DOAN_CHAT.test(href)) return null;
  return { nhan: `Mở đoạn chat ${nhanSu.ten}`, href };
}

export function cauSauKhiGiao(kq: KetQuaGiao, f: FormGiaoViec, nhanSu?: NhanSu | null): string[] {
  const ma = kq.loai === 'phieu' ? [kq.phieu.ma] : kq.ma_phieu;
  const dong = [ma.length > 0 ? `Đã giao ${ma.join(', ')}` : 'Đã giao mục tiêu cho CEO'];
  if (f.trangThai === 'backlog') dong.push('Chờ xếp: chưa đánh thức ai.');
  if (nhanSu?.trang_thai === 'tam_dung') {
    dong.push(`${nhanSu.ten} đang tạm dừng: việc bắt đầu khi bỏ tạm dừng.`);
  }
  if (nhanSu?.trang_thai === 'chua_co_doan_chat') {
    dong.push(`Chưa ai nhận: ${nhanSu.ten} chưa có đoạn chat đang mở.`);
  }
  return dong;
}
