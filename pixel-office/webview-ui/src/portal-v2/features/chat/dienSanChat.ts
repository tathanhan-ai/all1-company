// typescript ~5.9 / src/portal-v2/features/chat/dienSanChat.ts / Chữ điền sẵn vào ô nhắn của một luồng chat (nút "Nhắn CEO" của thẻ "Cần anh/chị")

const choDien = new Map<string, string>();
const nguoiNghe = new Set<(threadKey: string) => void>();

/** Đặt chữ điền sẵn cho luồng `threadKey`; ô nhắn đang mở của luồng đó nhận ngay, chưa mở thì nhận khi mở. */
export function datDienSan(threadKey: string, chu: string): void {
  choDien.set(threadKey, chu);
  for (const cb of [...nguoiNghe]) cb(threadKey);
}

/** Lấy (và xoá) chữ điền sẵn của luồng; không có thì null. */
export function layDienSan(threadKey: string): string | null {
  const chu = choDien.get(threadKey);
  if (chu === undefined) return null;
  choDien.delete(threadKey);
  return chu;
}

/** Xem chữ điền sẵn mà không xoá (hàm khởi tạo `useState` chạy hai lần ở StrictMode); xoá bằng `boDienSan`. */
export function xemDienSan(threadKey: string): string | null {
  return choDien.get(threadKey) ?? null;
}

export function boDienSan(threadKey: string): void {
  choDien.delete(threadKey);
}

export function ngheDienSan(cb: (threadKey: string) => void): () => void {
  nguoiNghe.add(cb);
  return () => {
    nguoiNghe.delete(cb);
  };
}

/** Chữ điền sẵn của nút "Nhắn CEO" trên thẻ phiếu cần chủ. */
export function loiNhanCeoVePhieu(ma: string): string {
  return `Về phiếu ${ma}: `;
}
