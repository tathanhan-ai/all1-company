// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/phieu/locPhieu.ts / Luật lọc, sắp xếp, gom nhóm danh sách phiếu
import type { PhieuDto, TrangThai, UuTien } from '../../api/phieuApi.js';
import { NHAN_TRANG_THAI, NHAN_UU_TIEN, THU_TU_NHOM, THU_TU_UU_TIEN } from './trangThai.js';

export type Gom = 'trang_thai' | 'uu_tien' | 'nguoi_nhan' | 'du_an' | 'khong';
export type SapXep = 'cap_nhat' | 'tao_luc' | 'uu_tien' | 'ma';

export interface CheDoXem {
  cheDo: 'danh_sach' | 'bang';
  gom: Gom;
  sapXep: SapXep;
  loc: {
    trangThai: TrangThai[];
    uuTien: UuTien[];
    nguoiNhan: string[];
    duAn: (number | 'khong')[];
  };
  tim: string;
  thuGon: string[];
}

export const XEM_MAC_DINH: CheDoXem = {
  cheDo: 'danh_sach',
  gom: 'trang_thai',
  sapXep: 'cap_nhat',
  loc: { trangThai: [], uuTien: [], nguoiNhan: [], duAn: [] },
  tim: '',
  thuGon: ['done', 'cancelled'],
};

export const KHOA_XEM = 'vn_v2_phieu_xem';

function macDinh(): CheDoXem {
  return { ...XEM_MAC_DINH, loc: { ...XEM_MAC_DINH.loc }, thuGon: [...XEM_MAC_DINH.thuGon] };
}

const laMang = <T>(v: unknown, mac: T[]): T[] => (Array.isArray(v) ? (v as T[]) : mac);

export function docCheDoXem(storage: Pick<Storage, 'getItem'> | null): CheDoXem {
  const mac = macDinh();
  if (!storage) return mac;
  try {
    const tho = storage.getItem(KHOA_XEM);
    if (!tho) return mac;
    const v = JSON.parse(tho) as Partial<CheDoXem> | null;
    if (!v || typeof v !== 'object') return mac;
    const loc = (v.loc ?? {}) as Partial<CheDoXem['loc']>;
    return {
      cheDo: v.cheDo === 'bang' ? 'bang' : 'danh_sach',
      gom: (['trang_thai', 'uu_tien', 'nguoi_nhan', 'du_an', 'khong'] as const).includes(v.gom as Gom)
        ? (v.gom as Gom)
        : mac.gom,
      sapXep: (['cap_nhat', 'tao_luc', 'uu_tien', 'ma'] as const).includes(v.sapXep as SapXep)
        ? (v.sapXep as SapXep)
        : mac.sapXep,
      loc: {
        trangThai: laMang(loc.trangThai, []),
        uuTien: laMang(loc.uuTien, []),
        nguoiNhan: laMang(loc.nguoiNhan, []),
        duAn: laMang(loc.duAn, []),
      },
      tim: typeof v.tim === 'string' ? v.tim : '',
      thuGon: laMang(v.thuGon, mac.thuGon),
    };
  } catch {
    return mac;
  }
}

export function ghiCheDoXem(storage: Pick<Storage, 'setItem'> | null, x: CheDoXem): void {
  try {
    storage?.setItem(KHOA_XEM, JSON.stringify(x));
  } catch {
    // Kho đầy hoặc bị chặn: bỏ qua, cách xem chỉ không được nhớ.
  }
}

/** NFD, bỏ dấu, đ thành d, chữ thường. */
export function boDau(s: string): string {
  return s
    .toLowerCase()
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .replace(/đ/g, 'd');
}

export function locPhieu(ds: readonly PhieuDto[], x: CheDoXem): PhieuDto[] {
  const tim = boDau(x.tim.trim());
  const { trangThai, uuTien, nguoiNhan, duAn } = x.loc;
  return ds.filter((p) => {
    if (trangThai.length && !trangThai.includes(p.trang_thai)) return false;
    if (uuTien.length && !uuTien.includes(p.uu_tien)) return false;
    if (nguoiNhan.length && !nguoiNhan.includes(p.nguoi_nhan)) return false;
    if (duAn.length && !duAn.includes(p.du_an_id ?? 'khong')) return false;
    if (tim && !boDau(`${p.ma} ${p.tieu_de}`).includes(tim)) return false;
    return true;
  });
}

function thoiGian(iso: string | null): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  return Number.isNaN(t) ? null : t;
}

/** Mới trước; giá trị trống xuống cuối. */
function moiTruoc(a: string | null, b: string | null): number {
  const ta = thoiGian(a);
  const tb = thoiGian(b);
  if (ta === null && tb === null) return 0;
  if (ta === null) return 1;
  if (tb === null) return -1;
  return tb - ta;
}

export function sapXepPhieu(ds: readonly PhieuDto[], s: SapXep): PhieuDto[] {
  const ban = [...ds];
  switch (s) {
    case 'cap_nhat':
      return ban.sort((a, b) => moiTruoc(a.cap_nhat_luc, b.cap_nhat_luc));
    case 'tao_luc':
      return ban.sort((a, b) => moiTruoc(a.tao_luc, b.tao_luc));
    case 'uu_tien':
      return ban.sort(
        (a, b) =>
          THU_TU_UU_TIEN.indexOf(a.uu_tien) - THU_TU_UU_TIEN.indexOf(b.uu_tien) ||
          moiTruoc(a.cap_nhat_luc, b.cap_nhat_luc),
      );
    case 'ma':
      return ban.sort((a, b) => (a.ma < b.ma ? -1 : a.ma > b.ma ? 1 : 0));
  }
}

export interface NhomPhieu {
  khoa: string;
  nhan: string;
  phieu: PhieuDto[];
}

const soSanhTen = (a: string, b: string) => a.localeCompare(b, 'vi');

export function gomPhieu(
  ds: readonly PhieuDto[],
  gom: Gom,
  tenDuAn: (id: number) => string,
): NhomPhieu[] {
  if (gom === 'khong') return [{ khoa: 'tat_ca', nhan: 'Tất cả', phieu: [...ds] }];

  const theo = (khoaCua: (p: PhieuDto) => string, nhanCua: (p: PhieuDto) => string) => {
    const nhom = new Map<string, NhomPhieu>();
    for (const p of ds) {
      const k = khoaCua(p);
      const n = nhom.get(k);
      if (n) n.phieu.push(p);
      else nhom.set(k, { khoa: k, nhan: nhanCua(p), phieu: [p] });
    }
    return nhom;
  };

  if (gom === 'trang_thai') {
    const nhom = theo(
      (p) => p.trang_thai,
      (p) => NHAN_TRANG_THAI[p.trang_thai],
    );
    return THU_TU_NHOM.flatMap((t) => nhom.get(t) ?? []);
  }
  if (gom === 'uu_tien') {
    const nhom = theo(
      (p) => p.uu_tien,
      (p) => NHAN_UU_TIEN[p.uu_tien],
    );
    return THU_TU_UU_TIEN.flatMap((u) => nhom.get(u) ?? []);
  }
  if (gom === 'nguoi_nhan') {
    const nhom = theo(
      (p) => p.nguoi_nhan,
      (p) => p.ten_nguoi_nhan || p.nguoi_nhan,
    );
    return [...nhom.values()].sort((a, b) => soSanhTen(a.nhan, b.nhan));
  }
  const nhom = theo(
    (p) => (p.du_an_id === null ? 'khong' : String(p.du_an_id)),
    (p) => (p.du_an_id === null ? 'Không thuộc dự án' : tenDuAn(p.du_an_id)),
  );
  const khong = nhom.get('khong');
  nhom.delete('khong');
  const ra = [...nhom.values()].sort((a, b) => soSanhTen(a.nhan, b.nhan));
  return khong ? [...ra, khong] : ra;
}

const MUI_GIO_VN = 'Asia/Ho_Chi_Minh';

function phanNgay(iso: string, kieu: Intl.DateTimeFormatOptions): Record<string, string> {
  const parts = new Intl.DateTimeFormat('en-GB', { timeZone: MUI_GIO_VN, hourCycle: 'h23', ...kieu })
    .formatToParts(new Date(iso));
  return Object.fromEntries(parts.map((p) => [p.type, p.value]));
}

function hopLe(iso: string | null): iso is string {
  return !!iso && !Number.isNaN(Date.parse(iso));
}

export function ngayNgan(iso: string | null): string {
  if (!hopLe(iso)) return '';
  const p = phanNgay(iso, { day: '2-digit', month: '2-digit' });
  return `${p['day']}/${p['month']}`;
}

/** Hạn của phiếu có thể là ngày, ISO đủ giờ hoặc chữ tự do ("3 ngày", "24h", "today"). */
export function hienHan(han: string | null | undefined): string {
  const t = (han ?? '').trim();
  if (!t) return 'Chưa có';
  const ngay = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t);
  if (ngay) return `${ngay[3]}/${ngay[2]}/${ngay[1]}`;
  if (/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(t) && hopLe(t.replace(' ', 'T'))) {
    return ngayGioVn(t.replace(' ', 'T'));
  }
  const thuong = t.toLowerCase();
  if (thuong === 'today') return 'Trong ngày';
  if (thuong === '24h') return '24 giờ';
  return t;
}

export function ngayGioVn(iso: string | null): string {
  if (!hopLe(iso)) return 'Chưa có';
  const p = phanNgay(iso, {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
  return `${p['day']}/${p['month']}/${p['year']} ${p['hour']}:${p['minute']}`;
}
