// typescript ~5.9 / src/portal-v2/features/chu/xuLyKhoiDongLai.ts / Nút "Mở lại ứng dụng làm video" trên đèn: gọi, báo kết quả, tải lại đèn
import type { khoiDongLaiWorkflow } from './chuApi.js';

const CAU_DU_PHONG = 'Chưa mở lại được, anh/chị bấm lại giúp em.';

export async function xuLyKhoiDongLai(
  goi: () => ReturnType<typeof khoiDongLaiWorkflow>,
  setGhiChu: (s: string) => void,
  taiLai: () => Promise<void>,
  setDangBan: (b: boolean) => void,
): Promise<void> {
  setDangBan(true);
  try {
    setGhiChu('');
    const kq = await goi();
    setGhiChu(kq.ok ? (kq.data.cau ?? '') : kq.data.detail || CAU_DU_PHONG);
    await taiLai();
  } finally {
    setDangBan(false);
  }
}
