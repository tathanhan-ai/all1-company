// typescript ~5.9 / src/portal-v2/features/approvals/kyNangBatLen.ts / Đề xuất chỉnh kỹ năng chờ chủ duyệt: cái nào bật lên, gửi Duyệt hay Bỏ qua
import { resolveSkillProposalApi, type SkillOverlayProposalItem } from '@v2/api/portalApi.js';

/** Một bộ lọc cho Hộp thư, nút đầu trang và cửa sổ bật lên. `staged` là đang gom thêm bằng chứng, chưa trình chủ. */
export function kyNangChoDuyet(ds: readonly SkillOverlayProposalItem[] | undefined): SkillOverlayProposalItem[] {
  return (ds ?? []).filter((p) => p.status === 'pending');
}

/** Xếp sau câu hỏi của AI, Làn Đỏ, bài chờ duyệt và việc cần chủ: những việc đó đang có người đợi. */
export function chonKyNangBatLen(
  coCuaSoKhac: boolean,
  daDeSau: ReadonlySet<string>,
  ds: readonly SkillOverlayProposalItem[],
): SkillOverlayProposalItem | null {
  return coCuaSoKhac ? null : (ds.find((p) => !daDeSau.has(p.proposal_code)) ?? null);
}

/** Trả câu lỗi cho chủ, rỗng là xong. */
export async function ghiPhanQuyetKyNang(
  ma: string,
  action: 'approve' | 'reject',
  fetchImpl: typeof fetch = fetch,
): Promise<string> {
  const res = await resolveSkillProposalApi(ma, action, '', fetchImpl);
  if (res.ok) return '';
  const chiTiet = (res.data as { detail?: unknown }).detail;
  return res.status < 500 && typeof chiTiet === 'string' && chiTiet
    ? chiTiet
    : 'Chưa gửi được, anh/chị bấm lại giúp em.';
}

export const KHOA_KY_NANG_DE_SAU = 'vn_v2_ky_nang_de_sau';
