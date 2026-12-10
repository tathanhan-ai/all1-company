// typescript ~5.9 / src/portal-v2/features/chu/useTheParam.ts / Thẻ đang mở nằm trên địa chỉ trang (?the=), để tin nhắn mở thẳng đúng chỗ
import { useCallback, useEffect, useState } from 'react';

export const CAC_THE = ['tuan-nay', 'ket-qua', 'nhan-ai'] as const;
export type TheId = (typeof CAC_THE)[number];

export function docThe(search: string): TheId {
  const value = new URLSearchParams(search).get('the');
  return CAC_THE.find((the) => the === value) ?? 'tuan-nay';
}

/** Chỉ đổi `the`, giữ nguyên mã đăng nhập và các tham số khác. */
export function ghiThe(search: string, the: TheId): string {
  const params = new URLSearchParams(search);
  params.set('the', the);
  return `?${params.toString()}`;
}

/** Nút trên đèn: "chay-lai" là bỏ tạm dừng, còn lại là mở một thẻ. */
export function hanhDongTuViec(
  the: string,
): { loai: 'chay-lai' } | { loai: 'khoi-dong-lai' } | { loai: 'mo-the'; the: TheId } {
  if (the === 'chay-lai') return { loai: 'chay-lai' };
  if (the === 'khoi-dong-lai-workflow') return { loai: 'khoi-dong-lai' };
  return { loai: 'mo-the', the: CAC_THE.find((t) => t === the) ?? 'tuan-nay' };
}

function diaChiHienTai(): string {
  return typeof window === 'undefined' ? '' : window.location.search;
}

export function datTheTrenDiaChi(the: TheId): void {
  if (typeof window === 'undefined') return;
  const { pathname, search, hash } = window.location;
  window.history.replaceState(window.history.state, '', `${pathname}${ghiThe(search, the)}${hash}`);
}

/** Rời trang chủ shop: bỏ `the` khỏi địa chỉ để tải lại trang không kéo về trang chủ shop (giữ mã đăng nhập). */
export function xoaTheTrenDiaChi(): void {
  if (typeof window === 'undefined') return;
  const { pathname, search, hash } = window.location;
  const params = new URLSearchParams(search);
  if (!params.has('the')) return;
  params.delete('the');
  const con = params.toString();
  window.history.replaceState(window.history.state, '', `${pathname}${con ? `?${con}` : ''}${hash}`);
}

export function useTheParam(): [TheId, (the: TheId) => void] {
  const [the, setThe] = useState<TheId>(() => docThe(diaChiHienTai()));

  useEffect(() => {
    const onPopState = () => setThe(docThe(window.location.search));
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const chon = useCallback((next: TheId) => {
    setThe(next);
    datTheTrenDiaChi(next);
  }, []);

  return [the, chon];
}
