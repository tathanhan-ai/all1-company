// typescript ~5.9 / src/portal-v2/features/chu/useTheParam.ts / Thẻ trong link tin nhắn (?the=) và việc của nút trên đèn trạng thái
const CAC_THE = ['tuan-nay', 'ket-qua', 'nhan-ai'] as const;
export type TheId = (typeof CAC_THE)[number];

/** Nút trên đèn: "chay-lai" là bỏ tạm dừng, còn lại là mở một thẻ. */
export function hanhDongTuViec(
  the: string,
): { loai: 'chay-lai' } | { loai: 'khoi-dong-lai' } | { loai: 'mo-the'; the: TheId } {
  if (the === 'chay-lai') return { loai: 'chay-lai' };
  if (the === 'khoi-dong-lai-workflow') return { loai: 'khoi-dong-lai' };
  return { loai: 'mo-the', the: CAC_THE.find((t) => t === the) ?? 'tuan-nay' };
}

/** Đã sang trang khác: bỏ `the` khỏi địa chỉ để tải lại trang không kéo về trang của link (giữ mã đăng nhập). */
export function xoaTheTrenDiaChi(): void {
  if (typeof window === 'undefined') return;
  const { pathname, search, hash } = window.location;
  const params = new URLSearchParams(search);
  if (!params.has('the')) return;
  params.delete('the');
  const con = params.toString();
  window.history.replaceState(window.history.state, '', `${pathname}${con ? `?${con}` : ''}${hash}`);
}
