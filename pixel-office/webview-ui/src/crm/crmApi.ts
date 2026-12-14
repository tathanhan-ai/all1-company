// typescript ~5.9 / pixel-office/webview-ui/src/crm/crmApi.ts / Typed REST client for :8080 via :3100 proxy
import { serverToken } from '../transport/serverToken.js';
import type {
  BackupHubStatusPayload,
  ExtendedV4State,
  MemoryRecallItem,
  OverviewApiPayload,
  RosterRoleItem,
  WorkflowRetrospectivePayload,
} from './crmTypes.js';

export function normalizeNfc(value: string): string {
  return value.normalize('NFC');
}

export function buildStandaloneAuthHeaders(
  extra?: Record<string, string>,
): Record<string, string> | undefined {
  if (!serverToken && !extra) return undefined;
  const headers: Record<string, string> = { ...(extra ?? {}) };
  if (serverToken && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${serverToken}`;
  }
  return headers;
}

export async function getJson<T>(url: string, fetchImpl: typeof fetch = fetch): Promise<T | null> {
  try {
    const headers = buildStandaloneAuthHeaders();
    const res = await fetchImpl(url, headers ? { method: 'GET', headers } : { method: 'GET' });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

async function sendJson<T extends Record<string, unknown>>(
  method: 'POST' | 'PATCH',
  url: string,
  payload: unknown,
  fetchImpl: typeof fetch,
): Promise<{ ok: boolean; status: number; data: T }> {
  try {
    const res = await fetchImpl(url, {
      method,
      headers: buildStandaloneAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload),
    });
    const data = (await res.json().catch(() => ({}))) as T;
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: {} as T };
  }
}

export function postJson<T extends Record<string, unknown>>(
  url: string,
  payload: unknown,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; status: number; data: T }> {
  return sendJson<T>('POST', url, payload, fetchImpl);
}

export function patchJson<T extends Record<string, unknown>>(
  url: string,
  payload: unknown,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; status: number; data: T }> {
  return sendJson<T>('PATCH', url, payload, fetchImpl);
}

export async function putJson<T extends Record<string, unknown>>(
  url: string,
  payload: unknown,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; status: number; data: T }> {
  try {
    const res = await fetchImpl(url, {
      method: 'PUT',
      headers: buildStandaloneAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload),
    });
    const data = (await res.json().catch(() => ({}))) as T;
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: {} as T };
  }
}

export async function fetchV4State(fetchImpl: typeof fetch = fetch): Promise<ExtendedV4State | null> {
  return getJson<ExtendedV4State>('/api/v4/state', fetchImpl);
}

export async function fetchOverviewData(
  fetchImpl: typeof fetch = fetch,
): Promise<OverviewApiPayload | null> {
  return getJson<OverviewApiPayload>('/api/overview', fetchImpl);
}

export async function fetchFullRoster(
  fetchImpl: typeof fetch = fetch,
): Promise<RosterRoleItem[]> {
  const res = await getJson<{ ok: boolean; roster?: RosterRoleItem[] }>(
    '/api/v4/roster?active_only=false',
    fetchImpl,
  );
  return Array.isArray(res?.roster) ? res.roster : [];
}

export async function answerPendingQuestionApi(
  questionId: string,
  action: 'answer' | 'delegate_to_claude' | 'claude_tu_quyet' | 'skip',
  answers: Record<string, string>,
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{ ok?: boolean; question?: unknown }>(
    `/api/v4/questions/${encodeURIComponent(questionId)}/answer`,
    { action, answers },
    fetchImpl,
  );
}

/** Câu trả lời đã tới nơi, câu hỏi không còn (404) hay vừa được trả lời ở nơi khác như Telegram (409): cất thẻ. Gửi hỏng thì thẻ phải ở lại để chủ gửi lại. */
export function daXongCauHoi(res: { ok: boolean; status: number }): boolean {
  return res.ok || res.status === 404 || res.status === 409;
}

export async function fetchWikiPageContent(
  pageName: string,
  fetchImpl: typeof fetch = fetch,
): Promise<{ ok: boolean; page_name: string; owner_role: string; status: string; content: string; ma_ban?: string } | null> {
  return getJson(
    `/api/v4/wiki/page?name=${encodeURIComponent(normalizeNfc(pageName))}`,
    fetchImpl,
  );
}

export async function fetchWorkflowRetrospective(
  fetchImpl: typeof fetch = fetch,
): Promise<WorkflowRetrospectivePayload | null> {
  return getJson<WorkflowRetrospectivePayload>('/api/v4/backup/retrospective', fetchImpl);
}

export async function fetchBackupHubStatus(
  fetchImpl: typeof fetch = fetch,
): Promise<BackupHubStatusPayload | null> {
  return getJson<BackupHubStatusPayload>('/api/v4/backup/status', fetchImpl);
}

export async function recallMemoriesApi(
  params: {
    query: string;
    department?: string;
    as_of?: string;
    verified_only?: boolean;
  },
  fetchImpl: typeof fetch = fetch,
): Promise<MemoryRecallItem[]> {
  const res = await postJson<{ ok?: boolean; results?: MemoryRecallItem[] }>(
    '/api/memory/recall',
    {
      query: normalizeNfc(params.query),
      department: params.department || null,
      as_of: params.as_of || null,
      verified_only: Boolean(params.verified_only),
      limit: 12,
    },
    fetchImpl,
  );
  return Array.isArray(res.data.results) ? res.data.results : [];
}
