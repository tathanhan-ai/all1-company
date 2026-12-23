// Tạo công ty mới xong thì trang tải lại ở web của công ty đó: lời nhắn "mở đoạn chat CEO" phải đi theo qua lần tải lại.
const KHOA = 'vp.sauKhiVaoCongTy';

export interface SauKhiVao {
  thuMuc: string;
  ten: string;
  cach: 'truc_ban' | 'thu_cong';
  deeplink?: string;
  /** Tự mở Claude Desktop ngay (chủ ngồi ở máy chủ), không đợi bấm nút. */
  tuMo?: boolean;
}

/** Chỉ mở đúng một loại liên kết: đoạn chat mới của Claude Desktop trên máy này. */
export function lienKetTuMo(viec: SauKhiVao): string | null {
  return viec.tuMo && viec.deeplink?.startsWith('claude://code/new?') ? viec.deeplink : null;
}

export function nhoSauKhiVao(viec: SauKhiVao): void {
  try {
    sessionStorage.setItem(KHOA, JSON.stringify(viec));
  } catch {
    // Trình duyệt chặn bộ nhớ phiên: chỉ mất lời nhắn, công ty mới vẫn mở được.
  }
}

/** Đọc một lần rồi xoá. */
export function laySauKhiVao(): SauKhiVao | null {
  try {
    const raw = sessionStorage.getItem(KHOA);
    sessionStorage.removeItem(KHOA);
    const v = raw ? (JSON.parse(raw) as Partial<SauKhiVao>) : null;
    if (!v || typeof v.thuMuc !== 'string' || typeof v.ten !== 'string') return null;
    return {
      thuMuc: v.thuMuc,
      ten: v.ten,
      cach: v.cach === 'truc_ban' ? 'truc_ban' : 'thu_cong',
      deeplink: typeof v.deeplink === 'string' ? v.deeplink : undefined,
      tuMo: v.tuMo === true,
    };
  } catch {
    return null;
  }
}
