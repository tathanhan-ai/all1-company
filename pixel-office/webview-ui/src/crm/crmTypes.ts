// typescript ~5.9 / pixel-office/webview-ui/src/crm/crmTypes.ts / CRM domain types
import type { VnPendingQuestionBatch } from '../hooks/useExtensionMessages.js';
import type {
  DecisionItem,
  ModelEvalRecommendation,
  OfficeTaskItem,
  OnboardingStepItem,
  RosterRoleItem,
  TrustRosterItem,
  V4StateSnapshot,
  WikiPageStatusItem,
} from '../vn/vnOfficeDrawerHelpers.js';

export type CrmSectionId =
  | 'overview'
  | 'departments'
  | 'tasks'
  | 'approvals'
  | 'reports'
  | 'knowledge_sales';

export type CrmViewLayout = 'crm' | 'crm_pip' | 'spatial';

export type CrmThemeMode = 'light' | 'dark';

export const CANONICAL_SIX_DEPARTMENTS: readonly string[] = [
  'Ban Điều Hành',
  'Chiến lược & Nội dung',
  'Hình ảnh & Video',
  'Quảng cáo & Số liệu',
  'Kinh doanh',
  'Kỹ thuật',
];

export interface ExtendedV4State extends V4StateSnapshot {
  pending_questions?: VnPendingQuestionBatch[];
  /** Câu hỏi vừa đóng ở nơi khác (chủ trả lời trong chat): gỡ thẻ đang mở mà không cần tải lại trang. */
  closed_question_ids?: string[];
  pending_questions_count?: number;
  inbox_playbook?: Array<{
    code: string;
    customer_says: string;
    hidden_meaning: string;
    reply_template: string;
  }>;
}

export interface RenderedCampaignAsset {
  name: string;
  campaign_path: string;
  url: string;
}

export interface CoachingLessonRow {
  id: number;
  department: string;
  rule_summary: string;
  wrong_pattern?: string | null;
  right_pattern?: string | null;
  created_at: string;
}

export interface CoachingCandidateRow {
  pattern_hash?: string;
  department: string;
  rule_summary: string;
  occurrences: number;
  updated_at: string;
}

export interface OverviewApiPayload {
  ok: boolean;
  stats?: {
    active_memories?: number;
    superseded_memories?: number;
    neural_vec_enabled?: boolean;
  };
  lessons?: CoachingLessonRow[];
  candidates?: CoachingCandidateRow[];
  rendered_assets?: RenderedCampaignAsset[];
  handoffs?: Array<{
    department: string;
    working_on: string;
    completed?: string;
    blocked_by?: string;
    next_steps: string;
    updated_at: string;
  }>;
}

export interface MemoryRecallItem {
  id: number;
  department: string;
  category: string;
  title: string;
  content: string;
  valid_from: string;
  valid_until?: string | null;
  confidence_tier?: string;
  source_ref?: string | null;
}

export interface WorkflowRetrospectivePayload {
  ok: boolean;
  company_slug: string;
  display_name: string;
  industry_template: string;
  schema_version: string;
  skill_bottlenecks: Array<{
    skill_name: string;
    reviews_count: number;
    pass_rate_pct: number;
    avg_score: number;
    weakest_axis: string;
  }>;
  top_peer_review_fixes: Array<{ fix_text: string; count: number }>;
  coaching_lessons: CoachingLessonRow[];
  coaching_candidates: CoachingCandidateRow[];
  trust_demotions: Array<{
    agent_slug: string;
    display_name: string;
    trust_level: number;
    total_demotions: number;
    last_demotion_reason: string;
  }>;
  customized_skills: string[];
  report_markdown: string;
}

export interface BackupSnapshotItem {
  snapshot_id: string;
  company_slug: string;
  bundle_filename: string;
  bundle_sha256: string;
  size_bytes: number;
  sync_status: 'local_only' | 'synced' | 'failed_retry' | string;
  hub_url?: string | null;
  created_at: string;
  synced_at?: string | null;
  last_error?: string | null;
}

export interface GithubBackupStatusInfo {
  configured: boolean;
  repo: string;
  repo_url: string;
  branch: string;
  token_configured: boolean;
  token_masked: string;
  token_expires_at?: string | null;
  token_days_remaining?: number | null;
  token_expiring_soon?: boolean;
  last_status: string;
  last_commit_sha?: string;
  last_commit_url?: string;
  last_release_url?: string;
  last_release_asset?: string;
  last_synced_at?: string;
  last_error?: string;
}

export interface BackupHubStatusPayload {
  ok: boolean;
  company_slug: string;
  hub_url: string;
  hub_configured: boolean;
  token_configured: boolean;
  token_masked: string;
  github?: GithubBackupStatusInfo;
  snapshots: BackupSnapshotItem[];
}

export type {
  DecisionItem,
  ModelEvalRecommendation,
  OfficeTaskItem,
  OnboardingStepItem,
  RosterRoleItem,
  TrustRosterItem,
  WikiPageStatusItem,
};
