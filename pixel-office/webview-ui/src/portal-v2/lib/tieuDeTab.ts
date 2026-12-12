// typescript ~5.9 / src/portal-v2/lib/tieuDeTab.ts / Số việc đang chờ chủ trên tiêu đề tab trình duyệt

/** Tổng việc đang chờ chủ quyết: bài chờ Đồng ý, đề xuất Làn Đỏ, câu hỏi của AI, phiếu cần chủ. */
export function soViecChoChu(d: { baiCho: number; lanDo: number; cauHoi: number; canChu: number; /** Trang Sổ tay và đề xuất chỉnh kỹ năng đang chờ. */ soTay?: number }): number {
  return Math.max(0, d.baiCho) + Math.max(0, d.lanDo) + Math.max(0, d.cauHoi) + Math.max(0, d.canChu) + Math.max(0, d.soTay ?? 0);
}

/** "(3) Tên trang" khi có việc chờ; bỏ số cũ nếu tiêu đề gốc đã có. */
export function tieuDeVoiSoCho(goc: string, so: number): string {
  const sach = goc.replace(/^\(\d+\)\s*/, '');
  return so > 0 ? `(${so}) ${sach}` : sach;
}
