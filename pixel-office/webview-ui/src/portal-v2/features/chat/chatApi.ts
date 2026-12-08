// typescript ~5.9 / src/portal-v2/features/chat/chatApi.ts / API chat hai làn (/api/v5/chats/*) và bộ tách SSE
import { getJson, normalizeNfc, postJson } from '@v2/api/portalApi.js';

export const CHATS_API = '/api/v5/chats';

export type ChatLane = 'cli_stream' | 'desktop_chrome';
export type ChatRunStatus = 'idle' | 'running' | 'awaiting_desktop_chrome' | 'error';

export interface ChatThread {
  thread_key: string;
  thread_type: 'agent' | 'issue';
  role_slug: string;
  task_code: string | null;
  title: string;
  active_lane: ChatLane;
  run_status: ChatRunStatus;
  unread_count: number;
  last_message_at: string;
  has_session: boolean;
}

export interface ChatMessage {
  id: number;
  thread_key: string;
  sender_type: 'owner' | 'agent' | 'tool' | 'system';
  sender_slug: string;
  lane: ChatLane;
  kind: 'text' | 'tool_use' | 'tool_result' | 'status' | 'chrome_handoff' | 'error';
  content: string;
  meta: Record<string, unknown>;
  created_at: string;
}

export interface PeerReviewRow {
  reviewer_slug: string;
  review_round: number;
  total_score: number;
  passed: number | boolean;
  created_at: string;
}

export interface IssueMeta {
  task_code: string;
  title?: string | null;
  goal_title?: string | null;
  status?: string | null;
  assignee_slug?: string | null;
  reviewer_slug?: string | null;
  delegated_by?: string | null;
  skill_name?: string | null;
  budget_vnd?: number | null;
  deadline_str?: string | null;
  review_score?: number | null;
  review_round?: number | null;
  requires_ceo_approval?: number | boolean | null;
  ticket_type?: string | null;
  parent_task_code?: string | null;
  ops_evidence_url?: string | null;
  decision_id?: string | null;
  self_check_passed?: number | boolean | null;
  draft_output?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  peer_reviews: PeerReviewRow[];
}

export interface ChatListResponse {
  ok: boolean;
  threads: ChatThread[];
  desktop_online: boolean;
}

export interface ChatPage {
  ok: boolean;
  thread: ChatThread;
  messages: ChatMessage[];
  has_more: boolean;
  issue: IssueMeta | null;
  desktop_online: boolean;
}

export interface SseEvent {
  event: string;
  id: string | null;
  data: string;
}

export interface SendResult {
  ok: boolean;
  status: number;
  detail: string;
}

export type ChatSendBody = { content: string; lane: 'auto' | ChatLane; decision_id?: string };

export function agentThreadKey(slug: string): string {
  return `agent:${slug}`;
}

export function issueThreadKey(code: string): string {
  return `issue:${code}`;
}

export function chatUrl(
  threadKey: string,
  suffix: 'messages' | 'send' | 'stop' | 'stream',
  query?: Record<string, string | number | undefined>,
): string {
  const base = `${CHATS_API}/${encodeURIComponent(threadKey)}/${suffix}`;
  if (!query) return base;
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) {
    if (v !== undefined) params.set(k, String(v));
  }
  const qs = params.toString();
  return qs ? `${base}?${qs}` : base;
}

export function fetchChatThreads(fetchImpl: typeof fetch = fetch) {
  return getJson<ChatListResponse>(CHATS_API, fetchImpl);
}

export function fetchChatPage(
  threadKey: string,
  opts: { beforeId?: number; afterId?: number; limit?: number } = {},
  fetchImpl: typeof fetch = fetch,
): Promise<ChatPage | null> {
  return getJson<ChatPage>(
    chatUrl(threadKey, 'messages', {
      before_id: opts.beforeId,
      after_id: opts.afterId,
      limit: opts.limit,
    }),
    fetchImpl,
  );
}

export async function sendChatMessage(
  threadKey: string,
  body: ChatSendBody,
  fetchImpl: typeof fetch = fetch,
): Promise<SendResult> {
  const payload: ChatSendBody = { ...body, content: normalizeNfc(body.content) };
  const res = await postJson<{ detail?: unknown }>(chatUrl(threadKey, 'send'), payload, fetchImpl);
  const detail = typeof res.data.detail === 'string' ? res.data.detail : '';
  return { ok: res.ok, status: res.status, detail };
}

export async function stopChat(
  threadKey: string,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; stopped: boolean }> {
  const res = await postJson<{ stopped?: boolean }>(chatUrl(threadKey, 'stop'), {}, fetchImpl);
  return { ok: res.ok, stopped: res.data.stopped === true };
}

/** Tách khung SSE theo dòng trống; phần dở dang trả lại trong `rest` để nối với đoạn sau. */
export function parseSseChunk(buffer: string): { events: SseEvent[]; rest: string } {
  // Một \r đứng cuối có thể là nửa của \r\n: giữ lại cho đoạn sau thay vì chuẩn hóa.
  const tail = buffer.endsWith('\r') ? '\r' : '';
  const body = tail ? buffer.slice(0, -1) : buffer;
  const text = body.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const parts = text.split('\n\n');
  const rest = (parts.pop() ?? '') + tail;
  const events: SseEvent[] = [];
  for (const block of parts) {
    let event = 'message';
    let id: string | null = null;
    const data: string[] = [];
    let hasField = false;
    for (const line of block.split('\n')) {
      if (line === '' || line.startsWith(':')) continue;
      const idx = line.indexOf(':');
      const field = idx === -1 ? line : line.slice(0, idx);
      let value = idx === -1 ? '' : line.slice(idx + 1);
      if (value.startsWith(' ')) value = value.slice(1);
      if (field === 'event') {
        event = value;
        hasField = true;
      } else if (field === 'id') {
        id = value;
        hasField = true;
      } else if (field === 'data') {
        data.push(value);
        hasField = true;
      }
    }
    if (hasField) events.push({ event, id, data: data.join('\n') });
  }
  return { events, rest };
}

export function mergeChatMessages(prev: ChatMessage[], incoming: ChatMessage[]): ChatMessage[] {
  const byId = new Map<number, ChatMessage>();
  for (const m of prev) byId.set(m.id, m);
  for (const m of incoming) byId.set(m.id, m);
  return [...byId.values()].sort((a, b) => a.id - b.id);
}

export function sendErrorText(status: number, detail: string): string {
  if (status === 409) return 'Luồng này đang chạy, bấm Dừng rồi gửi lại.';
  if (status === 403) return 'Chỉ chủ shop gửi được: mở trang bằng link có mã.';
  if (status === 0) return 'Không kết nối được máy chủ.';
  return detail || 'Gửi chưa được, thử lại sau.';
}
