// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/agents/nhanSu.ts / Luật thuần của trang Nhân sự AI
import type { RosterRoleItem } from '../../../crm/crmTypes.js';
import { type KetQuaDoc, loiGhi, type LuotChay, type NhanSu } from '../../api/phieuApi.js';
import { agentThreadKey, type ChatThread } from '../chat/chatApi.js';

export const NHAN_TRANG_THAI_NHAN_SU: Record<NhanSu['trang_thai'], string> = {
  dang_chay: 'Đang chạy',
  ranh: 'Rảnh',
  tam_dung: 'Đang tạm dừng',
  chua_co_doan_chat: 'Chưa có đoạn chat',
};

const laCeo = (r: RosterRoleItem): boolean => r.slug === 'ceo' || r.slug === 'chief-of-staff';

/** Dự phòng khi máy chủ chưa có `/api/v6/nhan-su`: dựng từ danh bạ vai đang bật và các luồng chat. */
export function nhanSuTuRoster(
  roster: readonly RosterRoleItem[],
  threads: Readonly<Record<string, ChatThread>>,
): NhanSu[] {
  const bat = roster.filter((r) => r.active !== false);
  const ceo = bat.filter(laCeo);
  const truong = bat.filter((r) => !laCeo(r) && r.is_department_head);
  const chuyenVien = bat.filter((r) => !laCeo(r) && !r.is_department_head);
  const truongCuaPhong = (phong: string): string =>
    truong.find((t) => t.department_name === phong)?.slug ?? 'ceo';
  const tao = (r: RosterRoleItem, chucDanh: string, baoCao: string | null, laTruong: boolean): NhanSu => {
    const trangThai: NhanSu['trang_thai'] =
      threads[agentThreadKey(r.slug)]?.run_status === 'running' ? 'dang_chay' : 'ranh';
    return {
      slug: r.slug,
      ten: r.display_name,
      chuc_danh: chucDanh,
      phong: r.department_name,
      la_truong_phong: laTruong,
      bao_cao_cho: baoCao,
      trang_thai: trangThai,
      nhan_trang_thai: NHAN_TRANG_THAI_NHAN_SU[trangThai],
      luot_chay_cuoi: null,
      so_phieu_dang_lam: 0,
      so_phieu_cho_cham: 0,
      local_id: null,
    };
  };
  return [
    ...ceo.map((r) => tao(r, 'Điều hành', null, false)),
    ...truong.map((r) => tao(r, 'Trưởng phòng', 'ceo', true)),
    ...chuyenVien.map((r) => tao(r, 'Chuyên viên', truongCuaPhong(r.department_name), false)),
  ];
}

export function nhanSuHienCo(
  kq: KetQuaDoc<NhanSu[]> | null,
  roster: readonly RosterRoleItem[],
  threads: Readonly<Record<string, ChatThread>>,
): NhanSu[] {
  return kq && kq.trang === 'co' ? kq.data : nhanSuTuRoster(roster, threads);
}

/** Vai đang chạy: nhân sự `dang_chay` hoặc luồng chat của vai đang `running`. */
export function dangChayVai(slug: string, nhanSu: readonly NhanSu[], thread?: ChatThread): boolean {
  return thread?.run_status === 'running' || nhanSu.some((n) => n.slug === slug && n.trang_thai === 'dang_chay');
}

export function linkDoanChat(localId: string | null): string | null {
  return localId ? `claude://claude.ai/epitaxy/${localId}` : null;
}

/** Lượt đang chạy thì lấy, không thì lượt mới nhất. */
export function luotChayNoiBat(ds: readonly LuotChay[]): LuotChay | null {
  const dang = ds.find((l) => l.ket_qua === 'dang_chay');
  if (dang) return dang;
  let moi: LuotChay | null = null;
  for (const l of ds) {
    if (!moi || Date.parse(l.bat_dau_luc) > Date.parse(moi.bat_dau_luc)) moi = l;
  }
  return moi;
}

export function cauChayNgay(
  status: number,
  data: { da_gui?: boolean; ly_do_khong_gui?: string | null; detail?: unknown },
  ten: string,
): string {
  if (status === 200) {
    return data.da_gui ? `Đã gọi ${ten} chạy ngay.` : (data.ly_do_khong_gui || 'Chưa gọi được.');
  }
  if (status === 409) return 'Nhân sự đang tạm dừng: bỏ tạm dừng trước.';
  if (status === 404) return 'Máy chủ chưa có nút Chạy ngay (cần bản cập nhật).';
  return loiGhi(status, data.detail, 'Chưa gọi được.');
}

export function cauTamDung(status: number, data: { detail?: unknown }, ten: string, tamDung: boolean): string {
  if (status >= 200 && status < 300) return tamDung ? `Đã tạm dừng ${ten}.` : `Đã bỏ tạm dừng ${ten}.`;
  if (status === 404) return 'Máy chủ chưa có nút Tạm dừng (cần bản cập nhật).';
  return loiGhi(status, data.detail, 'Chưa đổi được, thử lại.');
}

export function chamTrangThai(t: NhanSu['trang_thai']): string {
  switch (t) {
    case 'dang_chay':
      return 'bg-emerald-500';
    case 'tam_dung':
      return 'bg-amber-500';
    case 'chua_co_doan_chat':
      return 'bg-red-500/70';
    default:
      return 'bg-muted-foreground/50';
  }
}

/** Nhân sự có lượt chạy cuối bị lỗi, lượt bắt đầu mới trước. */
export function loiGanDay(nhanSu: readonly NhanSu[]): NhanSu[] {
  return nhanSu
    .filter((n) => n.luot_chay_cuoi?.ket_qua === 'loi')
    .sort((a, b) => Date.parse(b.luot_chay_cuoi?.bat_dau_luc ?? '') - Date.parse(a.luot_chay_cuoi?.bat_dau_luc ?? ''));
}
