// typescript ~5.9 / src/portal-v2/components/onboarding/interviewApi.ts / Types + calls for the Claude-led interview (docs/21 §6.2)
import { getJson } from '@v2/api/portalApi.js';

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
