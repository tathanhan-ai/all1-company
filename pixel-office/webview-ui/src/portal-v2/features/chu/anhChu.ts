// typescript ~5.9 / src/portal-v2/features/chu/anhChu.ts / Gửi ảnh sản phẩm của chủ shop (POST /api/v5/chu/anh)
import { postJson } from '@v2/api/portalApi.js';

export const CHU_ANH_API = '/api/v5/chu/anh';
export const SO_ANH_TOI_DA = 5;
export const ANH_TOI_DA_BYTE = 10 * 1024 * 1024;

/**
 * Loại tệp cho qua ở điện thoại. Máy chủ mới là nơi kiểm thật (đọc mấy byte đầu, chỉ nhận JPG/PNG), nên ở đây
 * không chặn tệp trình duyệt không ghi loại (chuỗi rỗng) hay ảnh HEIC/HEIF của iPhone: máy chủ trả lời rõ nếu không nhận.
 */
const LOAI_NHAN = new Set(['image/jpeg', 'image/png', 'image/heic', 'image/heif', '']);

/** Lời nhắc khi ảnh chọn không gửi được; rỗng là gửi được. */
export function kiemAnh(tep: readonly File[]): string {
  if (tep.length === 0) return 'Anh/chị chưa chọn ảnh nào.';
  if (tep.length > SO_ANH_TOI_DA) {
    return `Mỗi lần gửi tối đa ${SO_ANH_TOI_DA} ảnh, anh/chị chọn bớt giúp em.`;
  }
  if (tep.some((f) => !LOAI_NHAN.has(f.type))) {
    return 'Anh/chị chỉ gửi ảnh JPG hoặc PNG giúp em.';
  }
  if (tep.some((f) => f.size > ANH_TOI_DA_BYTE)) {
    return 'Có ảnh nặng quá 10 MB, anh/chị chọn ảnh nhỏ hơn giúp em.';
  }
  return '';
}

export async function thanhBase64(tep: File): Promise<string> {
  const byte = new Uint8Array(await tep.arrayBuffer());
  let chuoi = '';
  // Từng khúc 32 KB: đưa cả triệu byte vào một lời gọi là tràn ngăn xếp.
  for (let i = 0; i < byte.length; i += 0x8000) {
    chuoi += String.fromCharCode(...byte.subarray(i, i + 0x8000));
  }
  return btoa(chuoi);
}

export async function guiAnh(tep: readonly File[], fetchImpl: typeof fetch = fetch) {
  const anh = await Promise.all(
    tep.map(async (f) => ({ ten: f.name, du_lieu: await thanhBase64(f) })),
  );
  return postJson<{ ok?: boolean; tep?: string[]; detail?: unknown }>(
    CHU_ANH_API,
    { anh },
    fetchImpl,
  );
}
