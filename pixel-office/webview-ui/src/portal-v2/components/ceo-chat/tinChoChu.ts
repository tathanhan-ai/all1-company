// typescript ~5.9 / src/portal-v2/components/ceo-chat/tinChoChu.ts / Khung chat trên trang chủ shop: chỉ lời người đọc được (docs/27)
import type { CeoChatItem } from './ceoChatApi.js';

/** Ghi chú máy chèn khi chủ bấm "Sửa" một bài đã đồng ý, trước khi chủ kịp gõ nội dung. */
export const GHI_CHU_CHO_SUA = 'chờ chủ nhắn nội dung cần sửa ở khung chat';

export const GOI_Y_ANH = 'Gửi ảnh sản phẩm mới';
export const GOI_Y_CHU = [
  'Tuần sau đẩy sản phẩm…',
  'Đăng ít bài hơn',
  'Đổi giờ đăng',
  'Tạm nghỉ 1 tuần',
  GOI_Y_ANH,
] as const;

// Không dùng kiểu khớp "nhìn lùi": iPhone cũ gặp nó thì không mở được cả trang.
const MA_CAU_HOI = /(?:^|[^\w-])q-[0-9a-f]{6,}(?![\w-])/i;

/** Lời hiện cho chủ shop, hoặc null nếu là nhật ký máy. */
export function loiChoChuDoc(item: CeoChatItem): string | null {
  if (item.nguon === 'he_thong') return null;
  const chu = item.noi_dung;
  if (MA_CAU_HOI.test(chu)) return null;
  if (item.nguon !== 'chu') return chu;
  const sua = /^Chủ muốn sửa bài \S+:\s*([\s\S]*)$/.exec(chu);
  if (sua) return !sua[1] || sua[1] === GHI_CHU_CHO_SUA ? null : `Sửa một bài: ${sua[1]}`;
  const anh = /^Chủ gửi (\d+) ảnh mới:/.exec(chu);
  return anh ? `Đã gửi ${anh[1]} ảnh mới` : chu;
}

export function tinChoChu(items: readonly CeoChatItem[]): CeoChatItem[] {
  return items.filter((item) => loiChoChuDoc(item) !== null);
}

/** Gợi ý chỉ điền sẵn ô nhắn (chủ tự bấm gửi); riêng gửi ảnh thì mở chọn ảnh. */
export function chonGoiY(nhan: string): { loai: 'anh' } | { loai: 'dien'; chu: string } {
  if (nhan === GOI_Y_ANH) return { loai: 'anh' };
  return { loai: 'dien', chu: nhan.endsWith('…') ? `${nhan.slice(0, -1)} ` : nhan };
}
