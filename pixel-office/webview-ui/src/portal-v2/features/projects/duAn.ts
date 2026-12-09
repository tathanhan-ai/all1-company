// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/duAn.ts / Luật thuần của Dự án và Mục tiêu
import type { DuAn, PhieuDto } from '../../api/phieuApi.js';

export const NHAN_TRANG_THAI_DU_AN: Readonly<Record<string, string>> = {
  backlog: 'Chờ xếp',
  planned: 'Đã lên kế hoạch',
  in_progress: 'Đang làm',
  completed: 'Hoàn thành',
  cancelled: 'Huỷ',
};

export const NHAN_TRANG_THAI_MUC_TIEU: Readonly<Record<string, string>> = {
  planned: 'Đã lên kế hoạch',
  active: 'Đang theo',
  achieved: 'Đã đạt',
  cancelled: 'Huỷ',
};

/** Đúng bộ màu của máy chủ. */
export const MAU_DU_AN: readonly string[] = [
  '#ec4899',
  '#3b82f6',
  '#22c55e',
  '#8b5cf6',
  '#f59e0b',
  '#06b6d4',
];

export function tienDo(soXong?: number, soPhieu?: number): number {
  if (!soPhieu || soPhieu <= 0) return 0;
  return Math.round(((soXong ?? 0) / soPhieu) * 100);
}

/** Các dự án khác nhau mà phiếu của mục tiêu nằm trong, theo thứ tự `duAn`. */
export function duAnCuaMucTieu(phieu: readonly PhieuDto[], duAn: readonly DuAn[]): DuAn[] {
  const co = new Set<number>();
  for (const p of phieu) if (p.du_an_id !== null && p.du_an_id !== undefined) co.add(p.du_an_id);
  return duAn.filter((d) => co.has(d.id));
}

export function loiThuMuc(s: string): string | null {
  const t = s.trim();
  if (!t) return null;
  const tuyetDoi = t.startsWith('/') || t.startsWith('\\') || /^[A-Za-z]:/.test(t);
  const coLenCha = t.split(/[\\/]+/).includes('..');
  return tuyetDoi || coLenCha ? 'Thư mục phải là đường dẫn trong công ty, không có ..' : null;
}
