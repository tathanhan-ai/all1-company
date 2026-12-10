/**
 * Trang mở không có `?token=`: trước khi dựng giao diện, hỏi máy chủ xem trình duyệt này có quyền không.
 *
 * Quyền đến từ mã đăng nhập trong đường link (`?token=`) hoặc từ cookie `pa_session` mà lần mở link có mã để lại.
 * Cookie còn hợp lệ thì trang hiện bình thường. Không có quyền thì trang nói rõ cách vào lại, thay vì một giao diện
 * rỗng (hay một trang trắng) mà chủ không biết vì sao. Thao tác đặc quyền vẫn do máy chủ chặn như cũ: đây chỉ là
 * câu báo, không mở thêm quyền nào.
 */

/** Câu cho người mở trang khi trình duyệt chưa có quyền (không có mã, cookie đã mất hoặc hết hạn). */
export const CAU_MO_LAI_LINK =
  'Mở lại đường link có mã đăng nhập (ai-office tunnel url --print-token trong PowerShell)';

/** Câu khi giao diện gặp lỗi lúc hiện: không bao giờ để trang trắng. */
export const CAU_LOI_HIEN_TRANG = 'Trang văn phòng gặp lỗi khi hiện. Anh/chị tải lại trang.';

export type KetQuaQuyen = 'co-quyen' | 'khong-co-quyen' | 'chua-ro';

/** Đường hỏi quyền: cùng API trang chính gọi mỗi 8 giây, máy chủ web trả 401 khi không có mã hay cookie hợp lệ. */
export const DUONG_HOI_QUYEN = '/api/v4/state';

type FetchFn = (input: string, init?: RequestInit) => Promise<Pick<Response, 'status'>>;

/**
 * `co-quyen`: có mã trong link, hoặc máy chủ nhận cookie. `khong-co-quyen`: máy chủ trả 401.
 * `chua-ro`: máy văn phòng chưa trả lời được (mất mạng, lõi Python đang khởi động): cứ hiện giao diện như cũ.
 */
export async function kiemQuyenTrang(fetchFn: FetchFn, coMaTrongLink: boolean): Promise<KetQuaQuyen> {
  if (coMaTrongLink) return 'co-quyen';
  try {
    const resp = await fetchFn(DUONG_HOI_QUYEN, { credentials: 'same-origin', cache: 'no-store' });
    if (resp.status === 401) return 'khong-co-quyen';
    if (resp.status >= 200 && resp.status < 300) return 'co-quyen';
    return 'chua-ro';
  } catch {
    return 'chua-ro';
  }
}

/** Các dòng chữ hiện khi giao diện không dựng được; không có mã trong link thì kèm câu mở lại link. */
export function dongLoiHienTrang(coMaTrongLink: boolean): string[] {
  return coMaTrongLink ? [CAU_LOI_HIEN_TRANG] : [CAU_LOI_HIEN_TRANG, `Nếu vẫn trắng: ${CAU_MO_LAI_LINK}.`];
}

/**
 * Lỗi lúc khởi động (tải mã giao diện hỏng, React chưa kịp dựng): ghi chữ thẳng vào `#root`, không cần React.
 * Chỉ dùng `textContent` nên không chèn được mã HTML nào.
 */
export function hienLoiKhoiDong(
  root: { replaceChildren: (...nodes: Node[]) => void } | null,
  coMaTrongLink: boolean,
  taoDoan: (text: string) => Node = (text) => {
    const p = document.createElement('p');
    p.textContent = text;
    p.style.cssText = 'margin:16px;font:16px/1.5 system-ui,sans-serif';
    return p;
  },
): void {
  if (!root) return;
  root.replaceChildren(...dongLoiHienTrang(coMaTrongLink).map(taoDoan));
}
