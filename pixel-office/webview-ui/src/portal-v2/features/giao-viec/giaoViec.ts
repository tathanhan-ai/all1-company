// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/giaoViec.ts / Luật thuần của hộp Giao việc mới
import { normalizeNfc } from '../../../crm/crmApi.js';
import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import type { DuAn, KetQuaGiao, NhanSu, TaoPhieuBody, UuTien } from '../../api/phieuApi.js';
import { type ChonVideoGiaTri, thanVideo } from '../thu-vien/thuVienApi.js';
import { MAU_CAU, SAU_DONG_BAN_DAU } from './mauMucTieu.js';

export interface MauGiaoViec {
  nguoiNhan?: string;
  phieuCha?: string | null;
  duAnId?: number | null;
  moSauDong?: boolean;
}

export const KHOA_NGUOI_NHAN = 'vn_v2_giao_viec_nguoi_nhan';
export const KHOA_DU_AN = 'vn_v2_giao_viec_du_an';
/** Bản nháp ô giao việc, giữ trong `sessionStorage` của thẻ trình duyệt; giao xong thì xoá. */
export const KHOA_NHAP = 'vn_v2_giao_viec_nhap';
/** Dòng đầu dài hơn số này thì cắt mềm ở ranh giới từ làm tiêu đề. */
export const TIEU_DE_TOI_DA = 80;
/** Chip "Gấp" bật: mức ưu tiên cao nhất có sẵn (nhãn "Khẩn"). */
export const UU_TIEN_GAP: UuTien = 'critical';

export type HanChon = 'khong_gap' | 'hom_nay' | '3_ngay' | 'tuan_nay';
export const HAN_CHON: readonly { value: HanChon; nhan: string }[] = [
  { value: 'khong_gap', nhan: 'Không gấp' },
  { value: 'hom_nay', nhan: 'Hôm nay' },
  { value: '3_ngay', nhan: '3 ngày' },
  { value: 'tuan_nay', nhan: 'Tuần này' },
];

export interface FormGiaoViec {
  /** Ô nhập duy nhất: dòng đầu thành tiêu đề, cả nội dung thành mô tả. */
  noiDung: string;
  nguoiNhan: string;
  han: HanChon;
  gap: boolean;
  /** CEO hỏi lại chủ cho rõ trước khi chia việc. */
  hoiLai: boolean;
  /** Chủ đã tự bấm ô hỏi lại: thôi tự bật/tắt theo nội dung. */
  hoiLaiTay: boolean;
  tuyChonMo: boolean;
  duAnId: number | null;
  phieuCha: string | null;
  trangThai: 'todo' | 'backlog';
  sauDongMo: boolean;
  /** Chip "Video AI" bật: nhân vật, sản phẩm đã chọn; null là việc không chọn gì. */
  video: ChonVideoGiaTri | null;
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

function docKho(storage: Pick<Storage, 'getItem'> | null | undefined, k: string): string | null {
  try {
    return storage?.getItem(k) ?? null;
  } catch {
    return null;
  }
}

export function formBanDau(
  roster: readonly RosterRoleItem[],
  duAn: readonly DuAn[],
  storage: Pick<Storage, 'getItem'> | null,
  mau?: MauGiaoViec,
  phien?: Pick<Storage, 'getItem'> | null,
): FormGiaoViec {
  const nguoiNhan = nguoiNhanMacDinh(roster, docKho(storage, KHOA_NGUOI_NHAN), mau?.nguoiNhan);
  const noiDung = docKho(phien, KHOA_NHAP) ?? '';
  return {
    noiDung,
    nguoiNhan,
    han: 'khong_gap',
    gap: false,
    hoiLai: nenHoiLai(noiDung),
    hoiLaiTay: false,
    tuyChonMo: Boolean(mau?.moSauDong),
    duAnId: duAnMacDinh(duAn, docKho(storage, KHOA_DU_AN), mau?.duAnId),
    phieuCha: mau?.phieuCha ?? null,
    trangThai: 'todo',
    sauDongMo: Boolean(mau?.moSauDong) && nguoiNhan === 'ceo',
    video: null,
    sauDong: { ...SAU_DONG_BAN_DAU },
  };
}

/** Ghi bản nháp; ô rỗng thì xoá. Bộ nhớ bị chặn hay đầy thì bỏ qua. */
export function luuNhap(phien: Pick<Storage, 'setItem' | 'removeItem'> | null, noiDung: string): void {
  try {
    if (noiDung.trim()) phien?.setItem(KHOA_NHAP, noiDung);
    else phien?.removeItem(KHOA_NHAP);
  } catch {
    // Chỉ mất bản nháp.
  }
}

function catMem(dong: string): string {
  if (dong.length <= TIEU_DE_TOI_DA) return dong;
  const cuaSo = dong.slice(0, TIEU_DE_TOI_DA + 1);
  const cach = cuaSo.lastIndexOf(' ');
  const cat = cach >= TIEU_DE_TOI_DA / 2 ? dong.slice(0, cach) : dong.slice(0, TIEU_DE_TOI_DA);
  return cat.replace(/[\s,.;:–-]+$/u, '') + '…';
}

/** Dòng đầu (bỏ khoảng trắng, cắt mềm ~80 ký tự) thành tiêu đề; cả nội dung thành mô tả. Một dòng ngắn: mô tả rỗng. */
export function tachTieuDe(text: string): { tieuDe: string; moTa: string } {
  const dong = normalizeNfc(text)
    .replace(/\r\n?/g, '\n')
    .split('\n')
    .map((d) => d.trimEnd());
  const moTa = dong.join('\n').trim();
  const dau = dong.find((d) => d.trim() !== '');
  if (dau === undefined) return { tieuDe: '', moTa: '' };
  const goc = dau.split(/\s+/u).filter(Boolean).join(' ');
  const tieuDe = catMem(goc);
  const motDongNgan = !moTa.includes('\n') && tieuDe === goc;
  return { tieuDe, moTa: motDongNgan ? '' : moTa };
}

/** Khớp cả từ (không khớp "để" trong "đểu"); chữ đã NFC và viết thường. */
function coTu(chu: string, tu: readonly string[]): boolean {
  return tu.some((t) => new RegExp(`(?<![\\p{L}\\p{N}])${t}(?![\\p{L}\\p{N}])`, 'u').test(chu));
}

function chuanHoa(text: string): string {
  return normalizeNfc(text).toLocaleLowerCase('vi');
}

const TU_MUC_DICH = ['để', 'nhằm', 'mục đích', 'mục tiêu', 'ra đơn'] as const;
const TU_HAN_SO_LUONG = ['ngày', 'tuần', 'tháng', 'trước', 'hôm nay', 'hạn'] as const;
const TU_CHO_AI = [
  'cho', 'khách', 'khách hàng', 'người', 'đối tượng', 'học viên', 'sinh viên', 'chị em', 'phụ huynh', 'mẹ',
  'doanh nghiệp', 'fan', 'fanpage', 'facebook', 'reels', 'tiktok', 'zalo', 'youtube', 'shorts', 'instagram',
  'shopee', 'kênh',
] as const;
const TU_KHI_NAO = ['trước', 'hạn', 'hôm nay', 'ngày mai', 'tuần', 'tháng', 'chủ nhật', 'cuối'] as const;
const CHO_TRONG = /\[[^\]\n]*\]/gu;

/** Nội dung mơ hồ: dưới 60 ký tự, hoặc không có dấu hiệu mục đích lẫn dấu hiệu hạn hay số lượng. */
export function nenHoiLai(text: string): boolean {
  const chu = chuanHoa(text).trim();
  if (chu.length < 60) return true;
  return !coTu(chu, TU_MUC_DICH) && !/\d/u.test(chu) && !coTu(chu, TU_HAN_SO_LUONG);
}

/** Mục còn thiếu trong "để làm gì? / cho ai? / khi nào xong?". Ô rỗng: không nhắc gì. */
export function thieuY(text: string, coHan = false): string[] {
  const chu = chuanHoa(text).replace(CHO_TRONG, ' ').trim();
  if (!chu) return [];
  const thieu: string[] = [];
  if (!coTu(chu, TU_MUC_DICH)) thieu.push('để làm gì?');
  if (!coTu(chu, TU_CHO_AI)) thieu.push('cho ai?');
  const coKhiNao =
    coHan || coTu(chu, TU_KHI_NAO) || /\d+\s*(ngày|giờ|h)(?![\p{L}])/u.test(chu) || /\d{1,2}\/\d{1,2}/u.test(chu) || /thứ\s*[2-7]/u.test(chu);
  if (!coKhiNao) thieu.push('khi nào xong?');
  return thieu;
}

/** Dòng gợi ý xám dưới ô nhập; null thì ẩn. Câu mẫu còn chỗ trống thì nhắc sửa trước. */
export function cauGoiY(text: string, coHan: boolean): string | null {
  if (!text.trim()) return null;
  if (new RegExp(CHO_TRONG.source, 'u').test(text)) return 'Sửa các chỗ trong [ ] thành nội dung thật.';
  const thieu = thieuY(text, coHan);
  return thieu.length > 0 ? `Nên thêm: ${thieu.join(' ')}` : null;
}

/** Bấm nút gợi ý: ô rỗng hoặc đang là câu mẫu khác thì thay; đang có chữ của chủ thì nối xuống dòng dưới. */
export function dienMau(hienTai: string, cau: string): string {
  const t = hienTai.trim();
  if (!t || MAU_CAU.some((m) => m.cau === t)) return cau;
  return `${hienTai.trimEnd()}\n${cau}`;
}

function ngayVn(d: Date): string {
  const hai = (n: number) => String(n).padStart(2, '0');
  return `${hai(d.getDate())}/${hai(d.getMonth() + 1)}/${d.getFullYear()}`;
}

function congNgay(d: Date, n: number): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
}

/** Chữ hạn gửi máy chủ, kèm ngày thật để đọc lại sau vẫn hiểu. "Không gấp": rỗng. */
export function chuHan(han: HanChon, now: Date): string {
  switch (han) {
    case 'hom_nay':
      return `Hôm nay (${ngayVn(now)})`;
    case '3_ngay':
      return `3 ngày (đến ${ngayVn(congNgay(now, 3))})`;
    case 'tuan_nay':
      return `Tuần này (đến Chủ nhật ${ngayVn(congNgay(now, (7 - now.getDay()) % 7))})`;
    default:
      return '';
  }
}

export function datNoiDung(f: FormGiaoViec, noiDung: string): FormGiaoViec {
  return { ...f, noiDung, hoiLai: f.hoiLaiTay ? f.hoiLai : nenHoiLai(noiDung) };
}

export function datHoiLai(f: FormGiaoViec, hoiLai: boolean): FormGiaoViec {
  return { ...f, hoiLai, hoiLaiTay: true };
}

/** Chip Hạn ghi luôn ô hạn của phần 6 dòng; "Không gấp" trả ô đó về mặc định. */
export function datHan(f: FormGiaoViec, han: HanChon, now: Date): FormGiaoViec {
  const chu = han === 'khong_gap' ? SAU_DONG_BAN_DAU.han : chuHan(han, now);
  return { ...f, han, sauDong: { ...f.sauDong, han: chu } };
}

function nganSachHopLe(s: string): boolean {
  return /^\d+$/.test(s.trim());
}

function laSauDong(f: FormGiaoViec): boolean {
  return f.nguoiNhan === 'ceo' && f.sauDongMo;
}

/** Nút Giao bấm được khi có chữ; ô rỗng chỉ làm nút mờ, không báo lỗi. */
export function coTheGiao(f: FormGiaoViec): boolean {
  return tachTieuDe(f.noiDung).tieuDe !== '';
}

export function loiForm(f: FormGiaoViec): string | null {
  if (laSauDong(f) && !nganSachHopLe(f.sauDong.nganSach)) {
    return 'Ngân sách phải là số không âm';
  }
  return null;
}

/** Tuỳ chọn khác mặc định, hiện cạnh nút "Thêm tuỳ chọn" khi đang thu gọn. */
export function tomTatTuyChon(f: FormGiaoViec, duAn: readonly DuAn[]): string[] {
  const ds: string[] = [];
  const da = f.duAnId === null ? undefined : duAn.find((d) => d.id === f.duAnId);
  if (da) ds.push(`Dự án ${da.ten}`);
  if (f.trangThai === 'backlog') ds.push('Chờ xếp');
  if (laSauDong(f)) ds.push('Mục tiêu 6 dòng');
  return ds;
}

export function thanGiao(f: FormGiaoViec, now: Date = new Date()): TaoPhieuBody {
  const { tieuDe, moTa } = tachTieuDe(f.noiDung);
  const than: TaoPhieuBody = {
    tieu_de: tieuDe,
    mo_ta: moTa,
    nguoi_nhan: f.nguoiNhan,
    uu_tien: f.gap ? UU_TIEN_GAP : 'medium',
    du_an_id: f.duAnId,
    phieu_cha: f.phieuCha,
    trang_thai: f.trangThai,
  };
  if (f.video) than.video = thanVideo(f.video);
  if (laSauDong(f)) {
    than.mo_ta = '';
    than.sau_dong = {
      muc_tieu: normalizeNfc(f.noiDung).split(/\s+/u).filter(Boolean).join(' '),
      han: normalizeNfc(f.sauDong.han),
      ngan_sach_vnd: Number(f.sauDong.nganSach),
      rang_buoc: normalizeNfc(f.sauDong.rangBuoc),
      xong_khi: normalizeNfc(f.sauDong.xongKhi),
      can_toi_duyet: normalizeNfc(f.sauDong.canDuyet),
    };
    return than;
  }
  const han = chuHan(f.han, now);
  if (han) than.han = han;
  if (f.nguoiNhan === 'ceo' && f.hoiLai) than.hoi_lai = true;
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
