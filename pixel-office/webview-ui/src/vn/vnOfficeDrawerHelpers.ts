export interface SkillTrustChipItem {
  skill_name: string;
  trust_level: number;
}

export interface TrustRosterItem {
  agent_slug: string;
  legacy_alias?: string | null;
  display_name: string;
  block_name: string;
  trust_level: number;
  trust_label: string;
  consecutive_pass_streak: number;
  clean_days_streak: number;
  total_done_tasks: number;
  total_demotions: number;
  last_demotion_reason?: string | null;
  eligible_promotion_to?: number | null;
  peer_reviewer: string;
  model?: string;
  skills?: Array<string | SkillTrustChipItem>;
  skill_levels?: Record<string, number>;
  /** Kỹ năng từ 3 phiếu liền đạt: lời cho lên Lv.4, Lv.5 của chủ áp cho các kỹ năng này. */
  ky_nang_vung?: string[];
  skills_in_training_count?: number;
  /** EXP toward the next trust level (server `trust_exp.level_progress`). */
  len_cap?: TrustLevelProgress;
}

export interface TrustLevelProgress {
  cap: number;
  /** Next level; null at the top. */
  toi: number | null;
  exp: number;
  chuoi_dat: number;
  ngay_sach: number;
  /** Share of the bar, 0..1 (the furthest-behind condition). */
  ty_le: number;
  du_dieu_kien: boolean;
  /** The next level needs the owner's click (Lv.4, Lv.5). */
  chu_duyet: boolean;
  dieu_kien: string;
  /** Short label, e.g. "2/3 EXP" or "6/6 EXP · liền 2/3". */
  nhan: string;
}

export interface OfficeTaskItem {
  task_code: string;
  goal_title: string;
  title: string;
  assignee_slug: string;
  assignee_name: string;
  reviewer_slug: string;
  status: string;
  review_score?: number | null;
  requires_ceo_approval: number;
  ticket_type?: string;
  parent_task_code?: string | null;
  delegated_by?: string;
  skill_name?: string | null;
  requires_ops_handoff?: number | boolean;
  ops_evidence_url?: string | null;
  handoff_note?: string | null;
  decision_id?: string | null;
  depends_on_code?: string | null;
  draft_output?: string | null;
  blocked_reason?: string | null;
  review_fixes?: string[];
  /** JSON nhân vật, sản phẩm chủ chọn cho video; '' là phiếu không có. */
  video_chon?: string;
}

export interface DecisionItem {
  id: string;
  department: string;
  proposal: string;
  state: string;
  lane?: string;
}

export interface BotRoiRow {
  agent_slug: string;
  display_name: string;
  allocated_cost_vnd: number;
  done_tasks: number;
  cost_per_task_vnd: number | string;
  hours_saved: number;
  value_saved_vnd: number;
  needs_optimization: boolean;
}

export interface RosterRoleItem {
  slug: string;
  legacy_alias?: string | null;
  display_name: string;
  tier: string;
  department_name: string;
  is_department_head?: boolean;
  model: string;
  reviewer_slug?: string;
  active: boolean;
  /** false: vai chưa được gọi việc lần nào, chưa hiện trên sơ đồ và thanh bên. Máy chủ cũ chưa gửi thì coi như đã gọi. */
  da_goi?: boolean;
  allowed_tools?: string[];
  default_skills?: string[];
  visual_profile?: Record<string, unknown>;
}

export interface OnboardingStepItem {
  step_number: number;
  title: string;
  owner_role: string;
  status: 'pending' | 'in_progress' | 'done' | string;
  status_label?: string;
  evidence?: string;
  updated_at?: string;
}

export type WikiContentState =
  | 'approved'
  | 'drafting'
  | 'pending_review'
  | 'empty_template'
  | 'living_empty';

export interface WikiPageStatusItem {
  page_name: string;
  title_vi?: string;
  owner_role: string;
  effective_assignee?: string;
  skill_name?: string | null;
  exists: boolean;
  approval_status: string;
  missing_data_count: number;
  has_substantive_content?: boolean;
  is_living_log?: boolean;
  active_task_code?: string | null;
  content_state?: WikiContentState;
  /** Mã bản nội dung (máy chủ cũ chưa gửi). */
  ma_ban?: string;
}

export interface ModelEvalRecommendation {
  agent_slug: string;
  skill_name: string;
  current_model: string;
  recommended_model: string;
  action: 'upgrade' | 'trial_downgrade' | string;
  sample_size: number;
  pass_round1_count?: number;
  fail_round1_count?: number;
  severe_error_count?: number;
  avg_round1_score?: number;
  trial_tickets?: number;
  max_score_drop?: number;
  task_codes?: string[];
  reason: string;
}

export interface V4StateSnapshot {
  roster_preset?: string;
  roster?: RosterRoleItem[];
  onboarding?: OnboardingStepItem[];
  wiki_status?: WikiPageStatusItem[];
  desktop_sessions?: {
    exists: boolean;
    active_count: number;
    roles: string[];
  };
  model_eval_recommendations?: ModelEvalRecommendation[];
  trust_roster: TrustRosterItem[];
  tasks: OfficeTaskItem[];
  decisions: DecisionItem[];
  pending_decisions_count: number;
  daily_21h_report?: {
    sections: Record<string, string[]>;
    formatted_text: string;
  };
  finance_roi?: {
    verified_paid_orders: number;
    net_revenue_vnd: number;
    total_cost_vnd: number;
    net_profit_vnd: number;
    aov_vnd: number | string;
    cpa_ads_vnd: number | string;
    monthly_roi_pct: number | string;
    per_bot_roi: BotRoiRow[];
  };
  knowledge_audit?: {
    line_6_diagnosis: string;
    total_active_memories: number;
  };
}

export interface OnboardingProgressSummary {
  total: number;
  done: number;
  inProgress: number;
  pending: number;
  percent: number;
}

export interface ModelDistributionSummary {
  opus: number;
  sonnet: number;
  haiku: number;
  other: number;
}

export interface OpsHandoffPayload {
  evidence_url: string;
  operator_note: string;
}

const PROTECTED_CORE_SLUGS = new Set<string>(['ceo', 'chief-of-staff']);

export function summarizeOnboardingProgress(
  steps: readonly OnboardingStepItem[],
): OnboardingProgressSummary {
  const total = steps.length;
  let done = 0;
  let inProgress = 0;
  let pending = 0;

  for (const step of steps) {
    const status = (step.status ?? '').trim().toLowerCase();
    if (status === 'done') {
      done++;
    } else if (status === 'in_progress') {
      inProgress++;
    } else {
      pending++;
    }
  }

  const percent = total > 0 ? Math.round((done / total) * 100) : 0;
  return { total, done, inProgress, pending, percent };
}

export function nextOnboardingStatus(currentStatus: string): 'pending' | 'in_progress' | 'done' {
  const normalized = currentStatus.trim().toLowerCase();
  if (normalized === 'pending') return 'in_progress';
  if (normalized === 'in_progress') return 'done';
  return 'pending';
}

export function canDisableRosterRole(role: RosterRoleItem): boolean {
  if (!role.active) return false;
  const normalizedTier = (role.tier ?? '').trim().toLowerCase();
  const normalizedSlug = (role.slug ?? '').trim().toLowerCase();
  if (normalizedTier === 'core') return false;
  if (PROTECTED_CORE_SLUGS.has(normalizedSlug)) return false;
  return true;
}

export function getSkillChipName(skill: string | SkillTrustChipItem): string {
  return typeof skill === 'string' ? skill : skill.skill_name;
}

/**
 * Resolve the per-skill trust level for a skill chip without stamping the role's
 * aggregate max `trust_level` onto every skill. Checks explicit skill item level,
 * then `trust.skill_levels[skillName]`, falling back to `1` (`Lv.1`) when absent.
 */
export function resolveSkillTrustLevel(
  trust: TrustRosterItem | undefined,
  skill: string | SkillTrustChipItem,
): number {
  if (typeof skill !== 'string' && Number.isInteger(skill.trust_level) && skill.trust_level >= 1) {
    return skill.trust_level;
  }
  const skillName = getSkillChipName(skill);
  const perSkill = trust?.skill_levels?.[skillName];
  if (typeof perSkill === 'number' && Number.isInteger(perSkill) && perSkill >= 1) {
    return perSkill;
  }
  if (Array.isArray(trust?.skills)) {
    for (const entry of trust.skills) {
      if (
        typeof entry !== 'string' &&
        entry.skill_name === skillName &&
        Number.isInteger(entry.trust_level) &&
        entry.trust_level >= 1
      ) {
        return entry.trust_level;
      }
    }
  }
  return 1;
}

export function buildOpsHandoffPayload(
  rawUrl: string,
  rawNote = '',
): OpsHandoffPayload | null {
  const evidenceUrl = rawUrl.trim();
  if (!evidenceUrl) return null;
  if (!/^https?:\/\//i.test(evidenceUrl)) return null;
  try {
    const parsed = new URL(evidenceUrl);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return null;
    }
  } catch {
    return null;
  }
  return {
    evidence_url: evidenceUrl,
    operator_note: rawNote.trim(),
  };
}

export function formatModelTierLabel(model: string | undefined): string {
  const clean = (model ?? '').trim().toLowerCase();
  if (clean.includes('opus')) return 'Opus';
  if (clean.includes('sonnet')) return 'Sonnet';
  if (clean.includes('haiku')) return 'Haiku';
  return model?.trim() || 'Sonnet';
}

export function summarizeModelDistribution(
  roster: readonly RosterRoleItem[],
): ModelDistributionSummary {
  const counts: ModelDistributionSummary = { opus: 0, sonnet: 0, haiku: 0, other: 0 };
  for (const role of roster) {
    if (!role.active) continue;
    const clean = (role.model ?? '').trim().toLowerCase();
    if (clean.includes('opus')) {
      counts.opus++;
    } else if (clean.includes('sonnet')) {
      counts.sonnet++;
    } else if (clean.includes('haiku')) {
      counts.haiku++;
    } else {
      counts.other++;
    }
  }
  return counts;
}

export interface V5PostResult<T extends Record<string, unknown>> {
  ok: boolean;
  status: number;
  data: T;
  networkError: boolean;
}

export async function postV5Json<T extends Record<string, unknown>>(
  url: string,
  payload: unknown,
  fetchImpl: typeof fetch = fetch,
): Promise<V5PostResult<T>> {
  try {
    const res = await fetchImpl(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = (await res.json().catch(() => ({}))) as T;
    return {
      ok: res.ok,
      status: res.status,
      data: data ?? ({} as T),
      networkError: false,
    };
  } catch {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      networkError: true,
    };
  }
}

export interface TrustSyncCharacterLike {
  roleSlug?: string;
  trustLevel?: number;
}

/**
 * Synchronizes `trust_roster` levels onto live OfficeState characters without
 * corrupting active characters when disabled roles remain in `trust_ladder`.
 */
export function applyTrustRosterToCharacters(
  trustRoster: readonly TrustRosterItem[],
  characters: ReadonlyMap<number, TrustSyncCharacterLike>,
  roster?: readonly RosterRoleItem[],
): void {
  const charsBySlug = new Map<string, TrustSyncCharacterLike>();
  for (const ch of characters.values()) {
    const cleanSlug = ch.roleSlug?.trim().toLowerCase();
    if (cleanSlug) {
      charsBySlug.set(cleanSlug, ch);
    }
  }
  if (Array.isArray(roster)) {
    for (const role of roster) {
      const slug = role.slug?.trim().toLowerCase();
      const alias = role.legacy_alias?.trim().toLowerCase();
      if (!slug || !alias) continue;
      const ch = charsBySlug.get(slug) ?? charsBySlug.get(alias);
      if (ch) {
        if (!charsBySlug.has(slug)) charsBySlug.set(slug, ch);
        if (!charsBySlug.has(alias)) charsBySlug.set(alias, ch);
      }
    }
  }
  trustRoster.forEach((row, idx) => {
    const slugKey = row.agent_slug?.trim().toLowerCase();
    const aliasKey = row.legacy_alias?.trim().toLowerCase();
    const matchedBySlug = slugKey ? charsBySlug.get(slugKey) : undefined;
    const matchedByAlias = !matchedBySlug && aliasKey ? charsBySlug.get(aliasKey) : undefined;
    let ch = matchedBySlug ?? matchedByAlias;
    if (!ch) {
      const positional = characters.get(idx + 1);
      if (positional && (charsBySlug.size === 0 || !positional.roleSlug?.trim())) {
        ch = positional;
      }
    }
    if (ch) {
      ch.trustLevel = row.trust_level;
    }
  });
}
