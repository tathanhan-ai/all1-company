// typescript ~5.9 / src/portal-v2/components/onboarding/interviewApi.ts / Types + calls for the Claude-led interview (docs/21 §6.2)
import { danhSach, type KetQuaDoc } from '@v2/api/phieuApi.js';
import { getJson, postJson } from '@v2/api/portalApi.js';
import { lamMoiV6, useV6 } from '@v2/api/useV6.js';

export type InterviewTopicStatus = 'chua' | 'dang_hoi' | 'cho_duyet' | 'da_duyet';

export interface InterviewTopic {
  chu_de: string;
  nhan: string;
  trang_thai: InterviewTopicStatus;
}

export interface InterviewMessage {
  khoa: string;
  tu: 'chu' | 'claude' | 'he_thong';
  loai: string;
  noi_dung: string;
  da_nhan: boolean;
  luc: string;
  de_xuat_id: number | null;
}

export interface InterviewProposal {
  id: number;
  chu_de: string;
  nhan_chu_de: string;
  tieu_de: string;
  noi_dung: string;
  trang_thai: string;
  ghi_chu_chu: string;
}

export interface TrucBanStatus {
  online: boolean;
  state: string;
  pending: number;
}

export interface InterviewSnapshot {
  ok: boolean;
  chu_de: InterviewTopic[];
  da_duyet: number;
  tong_chu_de: number;
  de_xuat: InterviewProposal[];
  tin_nhan: InterviewMessage[];
  truc_ban: TrucBanStatus;
}

export const INTERVIEW_POLL_MS = 2000;
export const INTERVIEW_API = '/api/v5/phong-van';

/** Claude owes a reply when the newest message is the owner's (or a decision) and nothing came back yet. */
export function isAwaitingClaude(messages: InterviewMessage[]): boolean {
  const last = messages[messages.length - 1];
  return last !== undefined && last.tu !== 'claude';
}

export function fetchInterviewSnapshot(fetchImpl: typeof fetch = fetch) {
  return getJson<InterviewSnapshot>(INTERVIEW_API, fetchImpl);
}

export const FINAL_TOPIC = 'tong_ket';

export const PROPOSAL_STATUS_LABEL: Record<string, string> = {
  cho_duyet: 'Chờ duyệt',
  da_duyet: 'Đã duyệt',
  can_sua: 'Đã yêu cầu sửa',
  tu_choi: 'Đã từ chối',
  thay_the: 'Đã có bản mới',
};

export type QuyetDinhDeXuat = 'duyet' | 'sua' | 'tu_choi';

/** Phần hồ sơ đang chờ chủ duyệt (`GET /api/v5/phong-van/cho-duyet`). */
export async function layHoSoChoDuyet(
  fetchImpl: typeof fetch = fetch,
): Promise<KetQuaDoc<InterviewProposal[]>> {
  const kq = await getJson<{ ok?: boolean; de_xuat?: InterviewProposal[] }>(
    `${INTERVIEW_API}/cho-duyet`,
    fetchImpl,
  );
  return kq?.ok && Array.isArray(kq.de_xuat)
    ? { trang: 'co', data: kq.de_xuat }
    : { trang: 'loi', status: 0 };
}

/** Danh sách chờ duyệt tự làm mới; mọi chỗ hiện thẻ cùng đổi ngay sau khi chủ bấm. */
export function useHoSoChoDuyet(): InterviewProposal[] {
  return danhSach(useV6('ho-so-cho-duyet', layHoSoChoDuyet));
}

/** Gửi quyết định của chủ. Trả câu lỗi để hiện, hoặc null khi xong. */
export async function quyetDinhDeXuat(
  id: number,
  quyetDinh: QuyetDinhDeXuat,
  ghiChu = '',
): Promise<string | null> {
  const res = await postJson<{ ok?: boolean; detail?: string }>(`/api/v5/de-xuat/${id}/quyet-dinh`, {
    quyet_dinh: quyetDinh,
    ghi_chu: ghiChu,
  });
  if (!res.ok) return typeof res.data.detail === 'string' ? res.data.detail : 'Chưa gửi được, thử lại.';
  lamMoiV6();
  return null;
}
