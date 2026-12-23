// typescript ~5.9 / src/portal-v2/api/portalApi.ts / Typed API client for VanPhongAI Portal v2 (:8080 via :3100)
import type { WorkspaceSummaryItem } from '@v2/components/layout/CompanySwitcher.js';

import {
  answerPendingQuestionApi,
  buildStandaloneAuthHeaders,
  daXongCauHoi,
  fetchBackupHubStatus,
  fetchFullRoster,
  fetchOverviewData,
  fetchV4State,
  fetchWikiPageContent,
  fetchWorkflowRetrospective,
  getJson,
  normalizeNfc,
  postJson,
  putJson,
  recallMemoriesApi,
} from '../../crm/crmApi.js';
import type { WikiContentState, WikiPageStatusItem } from '../../vn/vnOfficeDrawerHelpers.js';

export {
  answerPendingQuestionApi,
  buildStandaloneAuthHeaders,
  daXongCauHoi,
  fetchBackupHubStatus,
  fetchFullRoster,
  fetchOverviewData,
  fetchV4State,
  fetchWikiPageContent,
  fetchWorkflowRetrospective,
  getJson,
  normalizeNfc,
  postJson,
  putJson,
  recallMemoriesApi,
};

const LIVING_WIKI_SET = new Set(['ngan-hang-hook.md', 'bang-chung.md', 'so-bai-hoc.md']);

export function resolveWikiContentState(item: WikiPageStatusItem): WikiContentState {
  if (item.content_state) return item.content_state;
  if (item.approval_status === 'VERIFIED' || item.approval_status === 'ĐÃ DUYỆT') {
    return 'approved';
  }
  if (item.active_task_code) return 'drafting';
  if (item.has_substantive_content === false) {
    return item.is_living_log || LIVING_WIKI_SET.has(item.page_name)
      ? 'living_empty'
      : 'empty_template';
  }
  return 'pending_review';
}

export async function saveWikiPageApi(
  payload: {
    page_name: string;
    content: string;
    approve_immediately?: boolean;
    note?: string;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return putJson<{
    ok?: boolean;
    page_name?: string;
    approval_status?: string;
    confidence_tier?: string;
    detail?: string;
  }>(
    '/api/v4/wiki/page',
    {
      page_name: normalizeNfc(payload.page_name.trim()),
      content: normalizeNfc(payload.content),
      approve_immediately: Boolean(payload.approve_immediately),
      note: normalizeNfc(payload.note ?? ''),
    },
    fetchImpl,
  );
}

export async function requestWikiDraftApi(
  payload: {
    page_name?: string;
    batch_empty_core?: boolean;
    instruction_note?: string;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    reused_existing?: boolean;
    tasks?: Array<{ task_code: string; title: string; assignee_slug: string; status: string }>;
    desktop_sessions?: { exists: boolean; active_count: number; roles: string[] };
    detail?: string;
  }>(
    '/api/v4/wiki/request-draft',
    {
      page_name: payload.page_name ? normalizeNfc(payload.page_name.trim()) : undefined,
      batch_empty_core: Boolean(payload.batch_empty_core),
      instruction_note: normalizeNfc(payload.instruction_note ?? ''),
    },
    fetchImpl,
  );
}

export async function testGithubBackupConnectionApi(
  payload: {
    github_repo?: string;
    github_token?: string;
    github_branch?: string;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    repo?: string;
    private?: boolean;
    default_branch?: string;
    can_push?: boolean;
    token_expires_at?: string | null;
    token_days_remaining?: number | null;
    token_expiring_soon?: boolean;
    detail?: string;
  }>(
    '/api/v4/backup/github/test',
    {
      github_repo: payload.github_repo ? normalizeNfc(payload.github_repo.trim()) : undefined,
      github_token: payload.github_token ? normalizeNfc(payload.github_token.trim()) : undefined,
      github_branch: payload.github_branch ? normalizeNfc(payload.github_branch.trim()) : undefined,
    },
    fetchImpl,
  );
}

export async function saveBackupConfigApi(
  payload: {
    github_repo?: string;
    github_token?: string | null;
    github_branch?: string;
    clear_github_token?: boolean;
    hub_url?: string;
    hub_token?: string | null;
    clear_hub_token?: boolean;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    company_slug?: string;
    github_repo?: string;
    github_branch?: string;
    github_configured?: boolean;
    hub_configured?: boolean;
    detail?: string;
  }>(
    '/api/v4/backup/config',
    {
      github_repo:
        payload.github_repo !== undefined ? normalizeNfc(payload.github_repo.trim()) : undefined,
      github_token:
        payload.github_token && payload.github_token.trim()
          ? normalizeNfc(payload.github_token.trim())
          : null,
      github_branch: payload.github_branch ? normalizeNfc(payload.github_branch.trim()) : 'main',
      clear_github_token: Boolean(payload.clear_github_token),
      hub_url: payload.hub_url ? normalizeNfc(payload.hub_url.trim()) : '',
      hub_token:
        payload.hub_token && payload.hub_token.trim()
          ? normalizeNfc(payload.hub_token.trim())
          : null,
      clear_hub_token: Boolean(payload.clear_hub_token),
    },
    fetchImpl,
  );
}

export interface SkillCatalogItem {
  slug: string;
  name: string;
  description: string;
  customized: boolean;
  has_overlay?: boolean;
  base_modified?: boolean;
  overlay_version?: number;
  reviews_count?: number;
  pass_rate_pct?: number | null;
  avg_score?: number | null;
  weakest_axis?: string | null;
  golden_count?: number;
  last_used_at?: string | null;
  days_since_used?: number | null;
  is_stale_30d?: boolean;
  source: 'workspace' | 'engine_template' | string;
}

export interface SkillOverlayProposalItem {
  id: number;
  proposal_code: string;
  skill_slug: string;
  agent_slug: string;
  trigger_source:
    | 'gold_disagreement'
    | 'repeated_peer_fix'
    | 'incident_breaker'
    | 'owner_manual'
    | 'coaching_rule'
    | string;
  root_cause_type: string;
  target_section: 'workflow_notes' | 'extra_checks' | string;
  axis_label: string;
  summary_title: string;
  proposed_bullet: string;
  reason_evidence: string;
  source_task_codes?: string[];
  before_markdown: string;
  after_markdown: string;
  occurrences: number;
  status: 'staged' | 'pending' | 'applied' | 'rejected' | 'rolled_back' | string;
  decision_id?: string | null;
  actor_name?: string | null;
  created_at: string;
  updated_at: string;
}

export interface SkillGoldenExampleItem {
  task_code: string;
  total_score: number;
  excerpt_markdown: string;
  agent_slug?: string;
  created_at?: string;
}

export interface SkillMutationLedgerItem {
  id: number;
  version_no: number;
  action_type: 'apply_proposal' | 'rollback' | string;
  proposal_code?: string | null;
  actor_name: string;
  summary_note: string;
  archive_rel_path?: string | null;
  reverted?: number;
  created_at: string;
}

export interface SkillDetailPayload {
  ok: boolean;
  slug: string;
  name: string;
  description: string;
  has_overlay: boolean;
  base_modified: boolean;
  overlay_version: number;
  can_rollback: boolean;
  skill_markdown: string;
  overlay_markdown: string;
  golden_examples: SkillGoldenExampleItem[];
  ledger_history: SkillMutationLedgerItem[];
  pending_proposals: SkillOverlayProposalItem[];
}

export interface WorkspacesPayload {
  ok: boolean;
  active_company: string;
  current: {
    company_slug: string;
    display_name: string;
    industry_template: string;
    schema_version?: string;
  };
  workspaces: WorkspaceSummaryItem[];
}

export interface SafetyAuditPayload {
  ok?: boolean;
  passed?: boolean;
  score?: number;
  checks?: Array<{
    name?: string;
    check_id?: string;
    passed: boolean;
    detail?: string;
  }>;
}

export function formatVnd(amount: number | undefined | null): string {
  const safe = typeof amount === 'number' && Number.isFinite(amount) ? Math.round(amount) : 0;
  return `${safe.toLocaleString('vi-VN')}đ`;
}

export function formatRoiPct(val: number | string | undefined | null): string {
  if (typeof val === 'number' && Number.isFinite(val)) {
    return `${val}%`;
  }
  const text = String(val ?? '0').trim();
  if (!text) return '0%';
  return /^\d+(\.\d+)?$/.test(text) ? `${text}%` : text;
}

export function extractSeatUid(vp?: Record<string, unknown>): string | undefined {
  const raw = vp?.['seat_uid'] ?? vp?.['seatUid'];
  return typeof raw === 'string' && raw.trim() ? raw.trim() : undefined;
}

export function suggestCompanySlug(rawName: string): string {
  const s = normalizeNfc(rawName ?? '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
  return s
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48)
    .replace(/-+$/g, '');
}

export async function fetchWorkspacesApi(
  fetchImpl: typeof fetch = fetch,
): Promise<WorkspacesPayload | null> {
  return getJson<WorkspacesPayload>('/api/v4/workspaces', fetchImpl);
}

export async function switchWorkspaceApi(slug: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; active_company?: string }>(
    '/api/v4/workspaces/switch',
    { slug: normalizeNfc(slug) },
    fetchImpl,
  );
}

/** Cách mở đoạn chat CEO cho công ty vừa tạo (giai đoạn 3, docs/21). */
export interface CeoSessionInfo {
  cach: 'truc_ban' | 'thu_cong';
  deeplink?: string;
  thu_muc?: string;
  ghi_chu?: string;
  inbox_id?: number;
}

export async function createWorkspaceApi(
  payload: {
    display_name: string;
    slug?: string;
    industry_template: string;
    /** Chủ đang ngồi ở máy chủ: trang này tự mở Claude Desktop, không nhờ CEO của công ty đang mở. */
    mo_tai_may?: boolean;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    created?: boolean;
    active_company?: string;
    workspace_path?: string;
    ceo_session?: CeoSessionInfo;
    chay_rieng?: boolean;
    detail?: string;
  }>(
    '/api/v4/workspaces/create',
    {
      display_name: normalizeNfc(payload.display_name.trim()),
      slug: payload.slug ? suggestCompanySlug(payload.slug) : '',
      industry_template: normalizeNfc(payload.industry_template.trim() || 'ban-hang-online'),
      mo_tai_may: payload.mo_tai_may === true,
    },
    fetchImpl,
  );
}

export async function fetchSkillsCatalogApi(
  fetchImpl: typeof fetch = fetch,
): Promise<SkillCatalogItem[]> {
  const data = await getJson<{ ok?: boolean; skills?: SkillCatalogItem[] }>(
    '/api/v4/skills',
    fetchImpl,
  );
  return Array.isArray(data?.skills) ? data.skills : [];
}

export async function fetchSkillProposalsApi(
  status?: string,
  fetchImpl: typeof fetch = fetch,
): Promise<SkillOverlayProposalItem[]> {
  const qs = status ? `?status=${encodeURIComponent(status)}` : '';
  const data = await getJson<{ ok?: boolean; proposals?: SkillOverlayProposalItem[] }>(
    `/api/v4/skills/proposals${qs}`,
    fetchImpl,
  );
  return Array.isArray(data?.proposals) ? data.proposals : [];
}

export async function createSkillProposalApi(
  payload: {
    skill_slug: string;
    proposed_bullet: string;
    target_section?: 'workflow_notes' | 'extra_checks';
    axis_label?: string;
    agent_slug?: string;
    reason_evidence?: string;
  },
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    route?: string;
    status?: string;
    proposal_code?: string;
    decision_id?: string;
    suggested_wiki_page?: string | null;
    message?: string;
  }>(
    '/api/v4/skills/proposals',
    {
      skill_slug: normalizeNfc(payload.skill_slug.trim()),
      proposed_bullet: normalizeNfc(payload.proposed_bullet.trim()),
      target_section: payload.target_section ?? 'workflow_notes',
      axis_label: normalizeNfc(payload.axis_label ?? 'Đúng đề'),
      agent_slug: normalizeNfc(payload.agent_slug ?? ''),
      reason_evidence: normalizeNfc(payload.reason_evidence ?? ''),
    },
    fetchImpl,
  );
}

export async function resolveSkillProposalApi(
  proposalCode: string,
  action: 'approve' | 'reject',
  note = '',
  fetchImpl: typeof fetch = fetch,
) {
  return postJson<{
    ok?: boolean;
    status?: string;
    proposal_code?: string;
    skill_slug?: string;
    version_no?: number;
    idempotent_noop?: boolean;
  }>(
    `/api/v4/skills/proposals/${encodeURIComponent(proposalCode)}/verdict`,
    {
      action,
      actor_name: 'CEO',
      note: normalizeNfc(note),
    },
    fetchImpl,
  );
}

export async function fetchSkillDetailApi(
  slug: string,
  fetchImpl: typeof fetch = fetch,
): Promise<SkillDetailPayload | null> {
  return getJson<SkillDetailPayload>(`/api/v4/skills/${encodeURIComponent(slug)}`, fetchImpl);
}

export async function rollbackSkillOverlayApi(slug: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{
    ok?: boolean;
    skill_slug?: string;
    version_no?: number;
    restored_has_overlay?: boolean;
    overlay_markdown?: string;
  }>(`/api/v4/skills/${encodeURIComponent(slug)}/rollback`, { actor_name: 'CEO' }, fetchImpl);
}

export async function fetchSafetyAuditApi(
  fetchImpl: typeof fetch = fetch,
): Promise<SafetyAuditPayload | null> {
  return getJson<SafetyAuditPayload>('/api/v4/audit/safety', fetchImpl);
}

export interface BankStatementLineItem {
  id: number;
  ref: string;
  tx_ref: string;
  tx_date: string;
  direction: 'in' | 'out' | string;
  amount_vnd: number;
  description: string;
  counterparty: string;
  bank_code: string;
  source: string;
  reconcile_status: 'matched' | 'partial_matched' | 'unmatched' | 'ignored' | string;
  matched_order_code?: string | null;
  matched_cost_id?: number | null;
  accountant_note: string;
  created_at: string;
}

export interface FinanceOrderItem {
  id: number;
  ref: string;
  order_code: string;
  customer_name: string;
  product_name: string;
  amount_vnd: number;
  paid_amount_vnd: number;
  payment_status: 'pending' | 'partial_deposit' | 'paid_verified' | 'voided' | string;
  source_channel: string;
  sepay_tx_id?: string | null;
  accountant_note: string;
  paid_at?: string | null;
  created_at: string;
}

export interface FinanceCostItem {
  id: number;
  ref: string;
  cost_date: string;
  title: string;
  cost_group: string;
  agent_slug: string;
  amount_vnd: number;
  cost_type: string;
  status: 'active' | 'voided' | string;
  note: string;
  accountant_note: string;
  evidence_ref: string;
  created_at: string;
}

export interface LedgerAdjustmentItem {
  id: number;
  target_type: string;
  target_ref: string;
  action_type: string;
  before: Record<string, unknown>;
  after: Record<string, unknown>;
  reason: string;
  actor_name: string;
  decision_id?: string | null;
  created_at: string;
}

export interface AccountantProposalPayload {
  target_type: string;
  target_ref: string;
  action_type: string;
  title: string;
  before_summary: string;
  after_summary: string;
  new_amount_vnd?: number;
  matched_order_code?: string;
  reason: string;
}

export interface AccountantChatMessageItem {
  id: number;
  sender_role: 'owner' | 'accountant_human' | 'so-lieu' | string;
  sender_name: string;
  message_text: string;
  linked_ref?: string | null;
  proposal?: AccountantProposalPayload | null;
  proposal_status: 'none' | 'pending' | 'applied' | 'rejected' | string;
  created_at: string;
}

export interface FinanceLedgerSnapshot {
  ok: boolean;
  summary: {
    net_revenue_vnd: number;
    deposit_received_vnd: number;
    total_cost_vnd: number;
    net_profit_vnd: number;
    unmatched_count: number;
    unmatched_inflow_vnd: number;
    pending_orders_count: number;
    adjustments_count: number;
  };
  statement_lines: BankStatementLineItem[];
  orders: FinanceOrderItem[];
  costs: FinanceCostItem[];
  adjustments: LedgerAdjustmentItem[];
  messages: AccountantChatMessageItem[];
}

export async function fetchFinanceLedgerApi(
  fetchImpl: typeof fetch = fetch,
): Promise<FinanceLedgerSnapshot | null> {
  return getJson<FinanceLedgerSnapshot>('/api/v4/finance/ledger', fetchImpl);
}
