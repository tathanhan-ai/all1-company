import './vn-hud.css';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import type { StationDrawerTab } from '../office/diorama/DioramaCanvas.js';
import { useClientPagination } from '../portal-v2/components/ui/pagination-bar.js';
import {
  deXuatCoBaiDang,
  GOI_Y_TUAN_NAY,
  phieuCoBaiDang,
  usePhieuCoBai,
} from '../portal-v2/features/chu/useMotChoDuyet.js';
import { confirmRoleToggle } from '../portal-v2/features/workforce/roleToggleCopy.js';
import {
  formatRoleDisplayName,
  formatRosterPresetLabel,
  formatSkillDisplayName,
  formatTaskStatusMeta,
  formatWikiDocMeta,
  parseDaily21hDigest,
  parseDecisionForOwner,
} from '../portal-v2/lib/humanizeBusinessText.js';
import {
  type BotRoiRow,
  buildOpsHandoffPayload,
  canDisableRosterRole,
  type DecisionItem,
  formatModelTierLabel,
  getSkillChipName,
  type ModelEvalRecommendation,
  nextOnboardingStatus,
  type OfficeTaskItem,
  type OnboardingStepItem,
  postV5Json,
  resolveSkillTrustLevel,
  type RosterRoleItem,
  summarizeModelDistribution,
  summarizeOnboardingProgress,
  type TrustRosterItem,
  type V4StateSnapshot,
  type WikiPageStatusItem,
} from './vnOfficeDrawerHelpers.js';

export type {
  BotRoiRow,
  DecisionItem,
  ModelEvalRecommendation,
  OfficeTaskItem,
  OnboardingStepItem,
  RosterRoleItem,
  TrustRosterItem,
  V4StateSnapshot,
  WikiPageStatusItem,
};

export interface VnOfficeDrawerProps {
  tab: StationDrawerTab;
  onTabChange: (tab: StationDrawerTab) => void;
  onClose: () => void;
  v4State: V4StateSnapshot | null;
  onRefreshState: () => Promise<void>;
  rosterSyncSeq?: number;
}

function formatQuickCommandOutput(data: Record<string, unknown>): string {
  const lines: string[] = [];
  if (typeof data.summary === 'string' && data.summary.trim()) {
    lines.push(data.summary.trim());
  }
  if (typeof data.message === 'string' && data.message.trim()) {
    lines.push(data.message.trim());
  }
  if (Array.isArray(data.lines_3)) {
    for (const row of data.lines_3) {
      if (typeof row === 'string' && row.trim()) lines.push(`• ${row.trim()}`);
    }
  }
  if (typeof data.formatted_text === 'string' && data.formatted_text.trim()) {
    lines.push(data.formatted_text.trim());
  }
  if (lines.length > 0) return lines.join('\n');

  const fallbackEntries = Object.entries(data)
    .filter(([k, v]) => k !== 'ok' && (typeof v === 'string' || typeof v === 'number'))
    .map(([k, v]) => `• ${k}: ${String(v)}`);
  return fallbackEntries.length > 0
    ? fallbackEntries.join('\n')
    : 'Đã thực hiện lệnh nhanh thành công.';
}

function trustPillTone(level: number): 'success' | 'info' | 'warning' | 'neutral' {
  if (level >= 4) return 'success';
  if (level === 3) return 'info';
  if (level === 2) return 'warning';
  return 'neutral';
}

function onboardingPillTone(status: string): 'success' | 'warning' | 'neutral' {
  const clean = status.trim().toLowerCase();
  if (clean === 'done') return 'success';
  if (clean === 'in_progress') return 'warning';
  return 'neutral';
}

function decisionStateMeta(state: string): { label: string; tone: 'success' | 'danger' | 'warning' } {
  const clean = state.trim().toLowerCase();
  if (clean === 'approved') return { label: 'Đã duyệt', tone: 'success' };
  if (clean === 'rejected') return { label: 'Đã bác bỏ', tone: 'danger' };
  if (clean === 'changes_requested') return { label: 'Yêu cầu sửa', tone: 'warning' };
  return { label: 'Chờ duyệt', tone: 'warning' };
}

function onboardingNextLabel(status: string): string {
  const clean = status.trim().toLowerCase();
  if (clean === 'pending') return 'Bắt đầu';
  if (clean === 'in_progress') return 'Đánh dấu xong';
  return 'Đặt lại';
}

const QUICK_COMMANDS = [
  'Báo cáo nhanh',
  'Ai đang kẹt?',
  'Duyệt gì hôm nay?',
  'Tổng kết tuần',
] as const;

function VnDrawerPager({
  page,
  totalPages,
  rangeStart,
  rangeEnd,
  totalItems,
  unitLabel,
  testId,
  onPageChange,
}: {
  page: number;
  totalPages: number;
  rangeStart: number;
  rangeEnd: number;
  totalItems: number;
  unitLabel: string;
  testId: string;
  onPageChange: (nextPage: number) => void;
}) {
  if (totalPages <= 1) return null;
  return (
    <div
      data-testid={testId}
      className="vn-card"
      style={{
        marginTop: 8,
        padding: '6px 8px',
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}
    >
      <span className="vn-muted">
        {rangeStart}–{rangeEnd} / {totalItems} {unitLabel}
      </span>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <button
          type="button"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="vn-btn"
        >
          Trước
        </button>
        <span className="vn-muted">
          {page}/{totalPages}
        </span>
        <button
          type="button"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          className="vn-btn"
        >
          Sau
        </button>
      </div>
    </div>
  );
}

export function VnOfficeDrawer({
  tab,
  onTabChange,
  onClose,
  v4State,
  onRefreshState,
  rosterSyncSeq = 0,
}: VnOfficeDrawerProps) {
  const [statusBanner, setStatusBanner] = useState<string>('');
  const [quickCmdResult, setQuickCmdResult] = useState<string>('');

  // 6-Line Goal state
  const [goalMucTieu, setGoalMucTieu] = useState(
    'Ra 3 video ngắn về 3 nỗi đau lớn nhất của khách tuần này',
  );
  const [goalHan, setGoalHan] = useState('3 ngày');
  const [goalBudget, setGoalBudget] = useState('0');
  const [goalRangBuoc, setGoalRangBuoc] = useState('Video faceless 1080x1920, đúng bộ nhận diện');
  const [goalXongKhi, setGoalXongKhi] = useState('Đạt >= 8/10 điểm chấm chéo, lên Content Calendar');
  const [goalCanDuyet, setGoalCanDuyet] = useState('Kịch bản và video cuối cùng');
  const [goalSubmitError, setGoalSubmitError] = useState<string>('');

  // Memory recall/remember state
  const [memQuery, setMemQuery] = useState('bang gia goi Growth Da Nang');
  const [verifiedOnly, setVerifiedOnly] = useState(true);
  const [memResults, setMemResults] = useState<
    Array<{ id: number; title: string; content: string; department: string; confidence_tier?: string }>
  >([]);
  const [newFactTitle, setNewFactTitle] = useState('');
  const [newFactContent, setNewFactContent] = useState('');

  // Order / SePay demo state
  const [orderCode, setOrderCode] = useState('DH8899');
  const [orderAmount, setOrderAmount] = useState('490000');
  const [createdQrUrl, setCreatedQrUrl] = useState<string>('');

  // v5 Modular Roster (active + inactive), awaiting_ops live URL inputs, & Model Routing state
  const [allRosterRoles, setAllRosterRoles] = useState<RosterRoleItem[] | null>(null);
  const [opsUrlByTask, setOpsUrlByTask] = useState<Record<string, string>>({});
  const [opsNoteByTask, setOpsNoteByTask] = useState<Record<string, string>>({});
  const [modelEvalRecs, setModelEvalRecs] = useState<ModelEvalRecommendation[] | null>(null);
  const [modelEvalRoster, setModelEvalRoster] = useState<RosterRoleItem[] | null>(null);
  const [decisionIdByRec, setDecisionIdByRec] = useState<Record<string, string>>({});
  const [busyModelRecKey, setBusyModelRecKey] = useState<string | null>(null);

  const rosterPreset = v4State?.roster_preset ?? '';
  const syncEpochRef = useRef(0);
  const prevSyncKeyRef = useRef(`${rosterSyncSeq}:${rosterPreset}`);

  useEffect(() => {
    const nextKey = `${rosterSyncSeq}:${rosterPreset}`;
    if (prevSyncKeyRef.current !== nextKey) {
      prevSyncKeyRef.current = nextKey;
      syncEpochRef.current += 1;
      setAllRosterRoles(null);
      setModelEvalRecs(null);
      setModelEvalRoster(null);
      setOpsUrlByTask({});
      setOpsNoteByTask({});
      setDecisionIdByRec({});
      setBusyModelRecKey(null);
      setGoalSubmitError('');
      setQuickCmdResult('');
      setMemResults([]);
    }
  }, [rosterSyncSeq, rosterPreset]);

  const fetchFullRoster = useCallback(async () => {
    const reqEpoch = syncEpochRef.current;
    try {
      const res = await fetch('/api/v4/roster?active_only=false');
      if (!res.ok) return;
      const data = (await res.json().catch(() => ({}))) as { roster?: RosterRoleItem[] };
      if (reqEpoch === syncEpochRef.current && Array.isArray(data.roster)) {
        setAllRosterRoles(data.roster);
      }
    } catch {
      // Fall back to v4State.roster when standalone without Python Core
    }
  }, []);

  const fetchModelEval = useCallback(async () => {
    const reqEpoch = syncEpochRef.current;
    try {
      const res = await fetch('/api/v4/model-eval');
      if (!res.ok) return;
      const data = (await res.json().catch(() => ({}))) as {
        recommendations?: ModelEvalRecommendation[];
        roster?: RosterRoleItem[];
      };
      if (reqEpoch !== syncEpochRef.current) return;
      if (Array.isArray(data.recommendations)) {
        setModelEvalRecs(data.recommendations);
      }
      if (Array.isArray(data.roster)) {
        setModelEvalRoster(data.roster);
      }
    } catch {
      // Fall back to v4State.model_eval_recommendations
    }
  }, []);

  useEffect(() => {
    if (tab === 'ceo') {
      void fetchFullRoster();
    } else if (tab === 'finance') {
      void fetchModelEval();
    }
  }, [tab, rosterSyncSeq, rosterPreset, fetchFullRoster, fetchModelEval]);

  const handleDecisionVerdict = async (decisionId: string, action: 'approve' | 'reject') => {
    const res = await fetch('/api/decisions/verdict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision_id: decisionId, action, actor_name: 'CEO' }),
    });
    if (res.ok) {
      setStatusBanner(`Đã cập nhật quyết định ${decisionId} -> ${action.toUpperCase()}`);
      await onRefreshState();
    }
  };

  const handlePromoteTrust = async (slug: string, nextLevel: number) => {
    const res = await fetch('/api/v4/trust/promote', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        agent_slug: slug,
        target_level: Math.min(5, nextLevel),
        ceo_override: true,
      }),
    });
    const data = (await res.json()) as { ok?: boolean; detail?: string; error?: string };
    if (res.ok && data.ok) {
      setStatusBanner(`Đã nâng quyền ${slug} lên Lv.${Math.min(5, nextLevel)}`);
      await onRefreshState();
    } else {
      setStatusBanner(data.detail ?? data.error ?? 'Không thể nâng quyền');
    }
  };

  const handleTriggerIncident = async (slug: string) => {
    const res = await fetch('/api/v4/trust/incident', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        agent_slug: slug,
        incident_summary: 'Phát hiện lệch thông tin ca đêm -> kích hoạt cầu chì tự ngắt',
      }),
    });
    if (res.ok) {
      setStatusBanner(`Cầu chì tự ngắt: đã hạ ${slug} về Lv.3 (Duyệt 100%) và ghi Sổ bài học!`);
      await onRefreshState();
    }
  };

  const handleToggleOnboardingStep = async (step: OnboardingStepItem) => {
    const nextStatus = nextOnboardingStatus(step.status);
    try {
      const result = await postV5Json<{
        ok?: boolean;
        status_label?: string;
        detail?: string;
        error?: string;
      }>('/api/v4/onboarding/step', {
        step_number: step.step_number,
        status: nextStatus,
        evidence: step.evidence ?? '',
      });
      if (result.networkError) {
        setStatusBanner(
          `Không kết nối được Python Core (:8080) khi cập nhật Onboarding Bước ${step.step_number}.`,
        );
        return;
      }
      if (result.ok && result.data.ok) {
        setStatusBanner(
          `Onboarding Bước ${step.step_number} -> ${result.data.status_label ?? nextStatus.toUpperCase()}`,
        );
        await onRefreshState();
      } else {
        setStatusBanner(
          result.data.detail ??
            result.data.error ??
            `Không thể cập nhật tiến độ Onboarding (HTTP ${result.status})`,
        );
      }
    } catch {
      setStatusBanner(
        `Lỗi kết nối Python Core (:8080) khi cập nhật Onboarding Bước ${step.step_number}.`,
      );
    }
  };

  const handleToggleRosterRole = async (role: RosterRoleItem) => {
    if (!confirmRoleToggle(role.display_name || role.slug, !role.active)) return;
    const endpoint = role.active ? '/api/v4/roster/disable' : '/api/v4/roster/enable';
    try {
      const result = await postV5Json<{ ok?: boolean; detail?: string; error?: string }>(endpoint, {
        slug: role.slug,
      });
      if (result.networkError) {
        setStatusBanner(
          `Không kết nối được Python Core (:8080) khi cập nhật vai [${role.slug}].`,
        );
        return;
      }
      if (result.ok && result.data.ok) {
        setStatusBanner(
          role.active
            ? `Đã tắt vai [${role.slug}] khỏi đội hình hoạt động`
            : `Đã bật vai [${role.slug}] vào đội hình & đồng bộ bàn làm việc!`,
        );
        await fetchFullRoster();
        await onRefreshState();
      } else {
        setStatusBanner(
          result.data.detail ??
            result.data.error ??
            `Không thể cập nhật đội hình modular (HTTP ${result.status})`,
        );
      }
    } catch {
      setStatusBanner(
        `Lỗi kết nối Python Core (:8080) khi cập nhật vai [${role.slug}].`,
      );
    }
  };

  const handleRunQuickCmd = async (cmdText: string) => {
    const res = await fetch('/api/v4/commands/quick', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command_text: cmdText }),
    });
    const data = (await res.json()) as Record<string, unknown>;
    setQuickCmdResult(formatQuickCommandOutput(data));
  };

  const handleSubmitSixLineGoal = async () => {
    setGoalSubmitError('');
    try {
      const result = await postV5Json<{
        ok?: boolean;
        premortem_top_risk?: string;
        detail?: string;
        error?: string;
      }>('/api/v4/goals/submit', {
        muc_tieu: goalMucTieu,
        han: goalHan,
        ngan_sach_vnd: Number(goalBudget) || 0,
        rang_buoc: goalRangBuoc,
        xong_khi: goalXongKhi,
        can_toi_duyet: goalCanDuyet,
      });
      if (result.networkError) {
        const errMsg = 'Không kết nối được Python Core (:8080) khi gửi mục tiêu 6 dòng.';
        setGoalSubmitError(errMsg);
        setStatusBanner(errMsg);
        return;
      }
      if (!result.ok || !result.data.ok) {
        const errMsg =
          result.data.detail ??
          result.data.error ??
          `Không thể tạo chuỗi việc từ mục tiêu 6 dòng (HTTP ${result.status})`;
        setGoalSubmitError(errMsg);
        setStatusBanner(errMsg);
        return;
      }
      setGoalSubmitError('');
      setStatusBanner(
        `Đã họp 1 vòng & tạo chuỗi việc! Rủi ro cần canh: ${result.data.premortem_top_risk ?? ''}`,
      );
      await onRefreshState();
    } catch {
      const errMsg = 'Lỗi kết nối Python Core (:8080) khi gửi mục tiêu 6 dòng.';
      setGoalSubmitError(errMsg);
      setStatusBanner(errMsg);
    }
  };

  const handleQuickPeerPass = async (taskCode: string) => {
    await fetch('/api/v4/tasks/submit-draft', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        task_code: taskCode,
        draft_text: '3 giây đầu gọi thẳng nỗi đau quên việc của chủ doanh nghiệp kèm 3 bước xử lý.',
      }),
    });
    const rev = await fetch('/api/v4/tasks/peer-review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        task_code: taskCode,
        yeu_cau: 2,
        du_kien: 2,
        thuong_hieu: 2,
        dung_duoc_ngay: 2,
        trong_quyen_han: 1,
      }),
    });
    if (rev.ok) {
      setStatusBanner(`Nhiệm vụ ${taskCode} đạt 9/10 điểm chấm chéo ngược chiều!`);
      await onRefreshState();
    }
  };

  const handleCompleteOpsHandoff = async (taskCode: string) => {
    const payload = buildOpsHandoffPayload(
      opsUrlByTask[taskCode] ?? '',
      opsNoteByTask[taskCode] ?? '',
    );
    if (!payload) {
      setStatusBanner(
        `Vui lòng nhập URL xuất bản hợp lệ (bắt đầu bằng http:// hoặc https://) trước khi hoàn tất Ops [${taskCode}]!`,
      );
      return;
    }
    try {
      const result = await postV5Json<{
        ok?: boolean;
        unlocked_next_tasks?: number;
        detail?: string;
        error?: string;
      }>(`/api/v4/tasks/${encodeURIComponent(taskCode)}/complete-ops`, payload);
      if (result.networkError) {
        setStatusBanner(
          `Không kết nối được Python Core (:8080) khi hoàn tất Ops [${taskCode}].`,
        );
        return;
      }
      if (result.ok && result.data.ok) {
        setOpsUrlByTask((prev) => {
          const next = { ...prev };
          delete next[taskCode];
          return next;
        });
        setOpsNoteByTask((prev) => {
          const next = { ...prev };
          delete next[taskCode];
          return next;
        });
        setStatusBanner(
          `Đã hoàn tất Ops [${taskCode}] với link live (mở khóa ${result.data.unlocked_next_tasks ?? 0} việc tiếp theo)!`,
        );
        await onRefreshState();
      } else {
        setStatusBanner(
          result.data.detail ??
            result.data.error ??
            `Không thể xác nhận hoàn tất Ops (HTTP ${result.status})`,
        );
      }
    } catch {
      setStatusBanner(
        `Lỗi kết nối Python Core (:8080) khi xác nhận hoàn tất Ops [${taskCode}].`,
      );
    }
  };

  const runMemorySearch = useCallback(async () => {
    if (!memQuery.trim()) return;
    const reqEpoch = syncEpochRef.current;
    try {
      const res = await fetch('/api/memory/recall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: memQuery, verified_only: verifiedOnly, limit: 6 }),
      });
      if (res.ok) {
        const data = (await res.json().catch(() => ({}))) as {
          results?: Array<{
            id: number;
            title: string;
            content: string;
            department: string;
            confidence_tier?: string;
          }>;
        };
        if (reqEpoch === syncEpochRef.current) {
          setMemResults(data.results ?? []);
        }
      }
    } catch {
      // Python Core (:8080) optional when running standalone UI only
    }
  }, [memQuery, verifiedOnly]);

  useEffect(() => {
    if (tab === 'memory') {
      void runMemorySearch();
    }
  }, [tab, rosterSyncSeq, rosterPreset, runMemorySearch]);

  const handleSaveMemory = async () => {
    if (!newFactTitle.trim() || !newFactContent.trim()) return;
    const res = await fetch('/api/memory/remember', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: newFactTitle,
        content: newFactContent,
        department: 'global',
        confidence_tier: 'VERIFIED',
        pinned: true,
      }),
    });
    if (res.ok) {
      setNewFactTitle('');
      setNewFactContent('');
      setStatusBanner('Đã lưu sự thật VERIFIED vào office_brain.db và đồng bộ wiki/!');
      await runMemorySearch();
      await onRefreshState();
    }
  };

  const handleApproveWikiPage = async (pageName: string) => {
    try {
      const result = await postV5Json<{ ok?: boolean; detail?: string; error?: string }>(
        '/api/v4/wiki/approve',
        { page_name: pageName, approver: 'CEO' },
      );
      if (result.networkError) {
        setStatusBanner(
          `Không kết nối được Python Core (:8080) khi duyệt wiki/${pageName}.`,
        );
        return;
      }
      if (result.ok && result.data.ok) {
        setStatusBanner(`Đã duyệt trang chuẩn wiki/${pageName} -> VERIFIED!`);
        await onRefreshState();
      } else {
        setStatusBanner(
          result.data.detail ??
            result.data.error ??
            `Không thể duyệt wiki/${pageName} (HTTP ${result.status})`,
        );
      }
    } catch {
      setStatusBanner(
        `Lỗi kết nối Python Core (:8080) khi duyệt trang wiki/${pageName}.`,
      );
    }
  };

  const handleCreateVietQrOrder = async () => {
    const res = await fetch('/api/v4/orders/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        order_code: orderCode,
        product_name: 'Gói Văn Phòng AI Tinh Gọn',
        amount_vnd: Number(orderAmount) || 490000,
      }),
    });
    if (res.ok) {
      const data = (await res.json()) as { qr_image_url?: string; order_code?: string };
      setCreatedQrUrl(data.qr_image_url ?? '');
      setStatusBanner(
        `Đã tạo đơn ${data.order_code ?? orderCode} (chờ chuyển khoản -> Luật Kế toán chưa tính doanh thu!)`,
      );
      await onRefreshState();
    }
  };

  const handleApplyModelEval = async (rec: ModelEvalRecommendation) => {
    const recKey = `${rec.agent_slug}:${rec.skill_name}`;
    if (busyModelRecKey === recKey) return;
    const decisionId = (decisionIdByRec[recKey] ?? '').trim().toUpperCase();
    if (!decisionId) {
      setStatusBanner(
        `Làn Đỏ: Nhập mã quyết định CEO đã duyệt (VD: DEC-001) để áp dụng đổi model cho ${rec.agent_slug}.`,
      );
      return;
    }
    setBusyModelRecKey(recKey);
    try {
      const result = await postV5Json<{ ok?: boolean; detail?: string; error?: string }>(
        '/api/v4/model-eval/apply',
        {
          agent_slug: rec.agent_slug,
          new_model: rec.recommended_model,
          decision_id: decisionId,
          skill_name: rec.skill_name,
        },
      );
      if (result.networkError) {
        setStatusBanner(
          `Không kết nối được Python Core (:8080) khi áp dụng đổi model cho ${rec.agent_slug}.`,
        );
        return;
      }
      if (result.ok && result.data.ok) {
        setDecisionIdByRec((prev) => {
          const next = { ...prev };
          delete next[recKey];
          return next;
        });
        setStatusBanner(
          `Đã đổi model vai [${rec.agent_slug}] -> ${formatModelTierLabel(rec.recommended_model)} theo ${decisionId}!`,
        );
        await fetchModelEval();
        await onRefreshState();
      } else {
        setStatusBanner(
          result.data.detail ??
            result.data.error ??
            `Làn Đỏ chặn đổi model chưa có CEO duyệt (HTTP ${result.status})`,
        );
      }
    } catch {
      setStatusBanner(
        `Lỗi kết nối Python Core (:8080) khi áp dụng đổi model cho ${rec.agent_slug}.`,
      );
    } finally {
      setBusyModelRecKey((prev) => (prev === recKey ? null : prev));
    }
  };

  const onboardingSteps = v4State?.onboarding ?? [];
  const onboardingSummary = summarizeOnboardingProgress(onboardingSteps);
  const effectiveRoster = allRosterRoles ?? v4State?.roster ?? [];
  const activeRosterCount = effectiveRoster.filter((r) => r.active).length;
  const trustBySlug = new Map<string, TrustRosterItem>();
  for (const row of v4State?.trust_roster ?? []) {
    trustBySlug.set(row.agent_slug, row);
  }
  const effectiveModelRecs = modelEvalRecs ?? v4State?.model_eval_recommendations ?? [];
  const effectiveModelRoster = modelEvalRoster ?? v4State?.roster ?? [];
  const modelDist = summarizeModelDistribution(effectiveModelRoster);
  const wikiPages = v4State?.wiki_status ?? [];
  const approvedWikiCount = wikiPages.filter((w) => w.approval_status === 'ĐÃ DUYỆT').length;
  const drawerDecisions = useMemo(() => v4State?.decisions ?? [], [v4State?.decisions]);
  const drawerTasks = useMemo(() => v4State?.tasks ?? [], [v4State?.tasks]);
  // Phiếu và đề xuất có bài đăng vẫn duyệt như mọi phiếu; chỉ kèm lời nhắc: bài xem và đồng ý ở Tuần này.
  const phieuBai = usePhieuCoBai();
  const deXuatBaiDang = deXuatCoBaiDang(drawerTasks, phieuBai);
  const decisionsPager = useClientPagination(drawerDecisions, 5);
  const tasksPager = useClientPagination(drawerTasks, 8);
  const memPager = useClientPagination(memResults, 6);

  return (
    <div data-testid="vn-office-drawer" className="vn-drawer-shell">
      {/* Header & Single-Row Segmented Tabs */}
      <div className="vn-drawer-top">
        <div className="vn-drawer-title-row">
          <span className="vn-drawer-title">Bảng Điều Hành Không Gian</span>
          <button
            type="button"
            data-testid="btn-close-vn-drawer"
            onClick={onClose}
            title="Đóng bảng điều hành"
            aria-label="Đóng bảng điều hành"
            className="vn-drawer-close"
          >
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
        </div>
        <div className="vn-drawer-tabs" role="tablist">
          {(
            [
              ['ceo', 'Bàn CEO'],
              ['tasks', 'Giao việc'],
              ['memory', 'Tủ Hồ Sơ'],
              ['finance', 'Tài chính'],
            ] as const
          ).map(([tId, label]) => (
            <button
              key={tId}
              type="button"
              data-testid={`drawer-tab-${tId}`}
              data-active={tab === tId ? 'true' : 'false'}
              onClick={() => onTabChange(tId)}
              className="vn-drawer-tab"
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {statusBanner && <div className="vn-drawer-banner">{statusBanner}</div>}

      {/* Body */}
      <div className="vn-drawer-body">
        {tab === 'ceo' && (
          <>
            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">1. Hàng Đợi Phê Duyệt Làn Đỏ</h3>
                <span className="vn-pill" data-tone="danger">
                  {(v4State?.decisions ?? []).filter((d) => d.state === 'pending').length} chờ duyệt
                </span>
              </div>
              <div className="vn-stack">
                {drawerDecisions.length === 0 && (
                  <p className="vn-muted" style={{ margin: 0 }}>
                    Hiện không có tờ trình Làn Đỏ nào chờ duyệt.
                  </p>
                )}
                {decisionsPager.pageItems.map((d) => {
                  const stMeta = decisionStateMeta(d.state);
                  const parsed = parseDecisionForOwner(d);
                  return (
                    <div key={d.id} className="vn-card">
                      <div className="vn-card-row">
                        <span className="vn-card-title">
                          {parsed.departmentLabel} · <span className="vn-muted">{d.id}</span>
                        </span>
                        <span className="vn-pill" data-tone={stMeta.tone}>
                          {stMeta.label}
                        </span>
                      </div>
                      <p style={{ margin: 0 }}>{parsed.cleanTitle}</p>
                      {(parsed.budgetAmount || parsed.stopLossAmount) && (
                        <div className="vn-chip-list">
                          {parsed.budgetAmount && (
                            <span className="vn-chip">Mức đề xuất: {parsed.budgetAmount}</span>
                          )}
                          {parsed.stopLossAmount && (
                            <span className="vn-chip">Ngưỡng cắt lỗ: {parsed.stopLossAmount}</span>
                          )}
                        </div>
                      )}
                      {deXuatBaiDang.has(d.id.trim().toUpperCase()) ? (
                        <p className="vn-muted" style={{ margin: 0 }}>
                          {GOI_Y_TUAN_NAY}
                        </p>
                      ) : null}
                      {d.state === 'pending' ? (
                        <div className="vn-btn-row">
                          <button
                            type="button"
                            data-testid={`approve-${d.id}`}
                            data-variant="success"
                            onClick={() => void handleDecisionVerdict(d.id, 'approve')}
                            className="vn-btn"
                          >
                            Duyệt ngay
                          </button>
                          <button
                            type="button"
                            data-variant="danger"
                            onClick={() => void handleDecisionVerdict(d.id, 'reject')}
                            className="vn-btn"
                          >
                            Bác bỏ
                          </button>
                        </div>
                      ) : null}
                    </div>
                  );
                })}
              </div>
              <VnDrawerPager
                page={decisionsPager.page}
                totalPages={decisionsPager.totalPages}
                rangeStart={decisionsPager.rangeStart}
                rangeEnd={decisionsPager.rangeEnd}
                totalItems={decisionsPager.totalItems}
                unitLabel="đề xuất"
                testId="vn-drawer-decisions-pager"
                onPageChange={decisionsPager.setPage}
              />
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">2. Thang Tin Cậy 5 Nấc &amp; Cầu Chì</h3>
                <span className="vn-pill" data-tone="info">
                  {(v4State?.trust_roster ?? []).length || 9} nhân sự
                </span>
              </div>
              <div className="vn-stack">
                {(v4State?.trust_roster ?? []).map((r) => (
                  <div
                    key={r.agent_slug}
                    data-testid={`trust-row-${r.agent_slug}`}
                    className="vn-card"
                  >
                    <div className="vn-card-row">
                      <span className="vn-card-title">
                        {formatRoleDisplayName(r.agent_slug, r.display_name)}
                      </span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                        {r.model && (
                          <span className="vn-pill">{formatModelTierLabel(r.model)}</span>
                        )}
                        <span className="vn-pill" data-tone={trustPillTone(r.trust_level)}>
                          {r.trust_label}
                        </span>
                      </div>
                    </div>
                    <div className="vn-card-row vn-muted">
                      <span>Chuỗi đạt chuẩn: {r.consecutive_pass_streak}/10</span>
                      <span>Chấm chéo: {formatRoleDisplayName(r.peer_reviewer)}</span>
                    </div>
                    {((r.skills && r.skills.length > 0) ||
                      (r.skills_in_training_count ?? 0) > 0) && (
                      <div className="vn-chip-list">
                        {(r.skills ?? []).slice(0, 4).map((skill) => {
                          const skillName = getSkillChipName(skill);
                          const skillLevel = resolveSkillTrustLevel(r, skill);
                          return (
                            <span key={skillName} className="vn-chip">
                              {formatSkillDisplayName(skillName)} · Lv.{skillLevel}
                            </span>
                          );
                        })}
                        {(r.skills_in_training_count ?? 0) > 0 && (
                          <span className="vn-pill" data-tone="warning">
                            {r.skills_in_training_count} kỹ năng luyện Lv.1–2
                          </span>
                        )}
                      </div>
                    )}
                    <div className="vn-btn-row">
                      {r.trust_level < 5 && (
                        <button
                          type="button"
                          data-testid={`btn-promote-${r.agent_slug}`}
                          onClick={() => void handlePromoteTrust(r.agent_slug, r.trust_level + 1)}
                          className="vn-btn"
                        >
                          Nâng lên Lv.{r.trust_level + 1}
                        </button>
                      )}
                      {r.trust_level >= 4 && (
                        <button
                          type="button"
                          data-testid={`btn-demote-${r.agent_slug}`}
                          data-variant="danger"
                          onClick={() => void handleTriggerIncident(r.agent_slug)}
                          className="vn-btn"
                        >
                          Test Cầu Chì Hạ Lv.3
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {onboardingSteps.length > 0 && (
              <div data-testid="v5-onboarding-panel">
                <div className="vn-section-head">
                  <h3 className="vn-section-title">3. Tiến Độ Triển Khai 10 Bước</h3>
                  <span className="vn-pill" data-tone="info">
                    {onboardingSummary.done}/{onboardingSummary.total} ({onboardingSummary.percent}%)
                  </span>
                </div>
                <div className="vn-progress-track">
                  <div
                    data-testid="v5-onboarding-progress-fill"
                    className="vn-progress-fill"
                    style={{ width: `${onboardingSummary.percent}%` }}
                  />
                </div>
                <div className="vn-stack">
                  {onboardingSteps.map((step) => (
                    <div
                      key={step.step_number}
                      data-testid={`onboarding-step-${step.step_number}`}
                      className="vn-card"
                    >
                      <div className="vn-card-row">
                        <div style={{ minWidth: 0, flex: 1 }}>
                          <div className="vn-card-title">
                            B{step.step_number}. {step.title}
                          </div>
                          <div
                            className="vn-muted"
                            style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}
                          >
                            <span>Phụ trách: {formatRoleDisplayName(step.owner_role)}</span>
                            <span
                              className="vn-pill"
                              data-tone={onboardingPillTone(step.status)}
                            >
                              {step.status_label ?? step.status}
                            </span>
                          </div>
                        </div>
                        <button
                          type="button"
                          data-testid={`btn-onboarding-step-${step.step_number}`}
                          onClick={() => void handleToggleOnboardingStep(step)}
                          className="vn-btn"
                        >
                          {onboardingNextLabel(step.status)}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {effectiveRoster.length > 0 && (
              <div data-testid="v5-modular-roster-panel">
                <div className="vn-section-head">
                  <h3 className="vn-section-title">
                    4. Đội Hình Mô-đun ({activeRosterCount}/{effectiveRoster.length} Vai)
                  </h3>
                  {v4State?.roster_preset && (
                    <span className="vn-pill">
                      {formatRosterPresetLabel(v4State.roster_preset)}
                    </span>
                  )}
                </div>
                <div className="vn-stack">
                  {effectiveRoster.map((role) => {
                    const matchedTrust =
                      trustBySlug.get(role.slug) ??
                      (role.legacy_alias ? trustBySlug.get(role.legacy_alias) : undefined);
                    const disableAllowed = canDisableRosterRole(role);
                    const isLockedCore = role.active && !disableAllowed;
                    return (
                      <div
                        key={role.slug}
                        data-testid={`roster-role-${role.slug}`}
                        className="vn-card"
                      >
                        <div className="vn-card-row">
                          <div style={{ minWidth: 0, flex: 1 }}>
                            <div className="vn-card-title">
                              {formatRoleDisplayName(role.slug, role.display_name)}
                            </div>
                            <div className="vn-muted" style={{ marginTop: 2 }}>
                              {role.department_name} ·{' '}
                              {role.tier === 'core' ? 'Vai lõi' : 'Vai mở rộng'} ·{' '}
                              {formatModelTierLabel(role.model)}
                            </div>
                          </div>
                          <button
                            type="button"
                            data-testid={`btn-toggle-role-${role.slug}`}
                            disabled={isLockedCore}
                            data-variant={
                              isLockedCore ? undefined : role.active ? 'success' : 'primary'
                            }
                            title={
                              isLockedCore
                                ? 'Vai lõi mặc định luôn bật'
                                : role.active
                                  ? 'Tắt vai khỏi đội hình'
                                  : 'Bật vai vào đội hình'
                            }
                            onClick={() => void handleToggleRosterRole(role)}
                            className="vn-btn"
                          >
                            {isLockedCore ? 'Vai lõi' : role.active ? 'Đang bật · Tắt' : 'Bật vai'}
                          </button>
                        </div>
                        {(role.default_skills ?? []).length > 0 && (
                          <div className="vn-chip-list">
                            {(role.default_skills ?? []).slice(0, 4).map((skill) => (
                              <span key={skill} className="vn-chip">
                                {formatSkillDisplayName(skill)} · Lv.
                                {resolveSkillTrustLevel(matchedTrust, skill)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </>
        )}

        {tab === 'tasks' && (
          <>
            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">1. Lệnh Nhanh Hằng Ngày (1 Chạm)</h3>
              </div>
              <div className="vn-btn-row">
                {QUICK_COMMANDS.map((cmd) => (
                  <button
                    key={cmd}
                    type="button"
                    onClick={() => void handleRunQuickCmd(cmd)}
                    className="vn-btn"
                  >
                    {cmd}
                  </button>
                ))}
              </div>
              {quickCmdResult && (
                <pre className="vn-pre" style={{ marginTop: 10 }}>
                  {quickCmdResult}
                </pre>
              )}
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">2. Giao Mục Tiêu Chuẩn 6 Dòng</h3>
              </div>
              <div className="vn-card">
                <input
                  value={goalMucTieu}
                  onChange={(e) => setGoalMucTieu(e.target.value)}
                  placeholder="1. MỤC TIÊU"
                  className="vn-input"
                />
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                  <input
                    value={goalHan}
                    onChange={(e) => setGoalHan(e.target.value)}
                    placeholder="2. HẠN"
                    className="vn-input"
                  />
                  <input
                    value={goalBudget}
                    onChange={(e) => setGoalBudget(e.target.value)}
                    placeholder="3. NGÂN SÁCH (đ)"
                    className="vn-input"
                  />
                </div>
                <input
                  value={goalRangBuoc}
                  onChange={(e) => setGoalRangBuoc(e.target.value)}
                  placeholder="4. RÀNG BUỘC"
                  className="vn-input"
                />
                <input
                  value={goalXongKhi}
                  onChange={(e) => setGoalXongKhi(e.target.value)}
                  placeholder="5. XONG KHI"
                  className="vn-input"
                />
                <input
                  value={goalCanDuyet}
                  onChange={(e) => setGoalCanDuyet(e.target.value)}
                  placeholder="6. CẦN TÔI DUYỆT"
                  className="vn-input"
                />
                {goalSubmitError && (
                  <div
                    data-testid="goal-submit-error"
                    className="vn-pill"
                    data-tone="danger"
                    style={{ borderRadius: 8, padding: '8px 10px', whiteSpace: 'normal' }}
                  >
                    {goalSubmitError}
                  </div>
                )}
                <button
                  type="button"
                  data-testid="btn-submit-6line-goal"
                  data-variant="primary"
                  onClick={() => void handleSubmitSixLineGoal()}
                  className="vn-btn"
                >
                  Họp 1 Vòng &amp; Phân Việc Cho Phòng Ban
                </button>
              </div>
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">3. Bảng Việc &amp; Chấm Chéo (&gt;= 8/10)</h3>
                <span className="vn-pill" data-tone="info">
                  {drawerTasks.length} phiếu
                </span>
              </div>
              <div className="vn-stack">
                {tasksPager.pageItems.map((t) => (
                  <div key={t.task_code} className="vn-card">
                    <div className="vn-card-row" style={{ alignItems: 'flex-start' }}>
                      <span className="vn-card-title">
                        [{t.task_code}] {t.title}
                      </span>
                      <span
                        className="vn-pill"
                        data-tone={
                          t.status === 'done'
                            ? 'success'
                            : t.status === 'awaiting_ops' || t.status === 'awaiting_ceo'
                              ? 'warning'
                              : 'info'
                        }
                      >
                        {formatTaskStatusMeta(t.status).label}
                      </span>
                    </div>
                    <div className="vn-card-row vn-muted" style={{ flexWrap: 'wrap' }}>
                      <span>
                        Làm: {formatRoleDisplayName(t.assignee_slug, t.assignee_name)}
                      </span>
                      <span>
                        Kiểm tra: {formatRoleDisplayName(t.reviewer_slug)} ({t.review_score ?? '—'}/10)
                      </span>
                    </div>
                    {t.ops_evidence_url && (
                      <div className="vn-muted" style={{ wordBreak: 'break-all' }}>
                        Bằng chứng Ops: {t.ops_evidence_url}
                      </div>
                    )}
                    {t.status === 'awaiting_ops' ? (
                      <div
                        data-testid={`ops-handoff-form-${t.task_code}`}
                        className="vn-card"
                      >
                        <span className="vn-pill" data-tone="warning">
                          Chờ xác nhận URL xuất bản thực tế (Bàn giao Ops)
                        </span>
                        <input
                          data-testid={`input-ops-url-${t.task_code}`}
                          value={opsUrlByTask[t.task_code] ?? ''}
                          onChange={(e) =>
                            setOpsUrlByTask((prev) => ({
                              ...prev,
                              [t.task_code]: e.target.value,
                            }))
                          }
                          placeholder="https://... (Link bài/video/trang đã lên sóng)"
                          className="vn-input"
                        />
                        <input
                          data-testid={`input-ops-note-${t.task_code}`}
                          value={opsNoteByTask[t.task_code] ?? ''}
                          onChange={(e) =>
                            setOpsNoteByTask((prev) => ({
                              ...prev,
                              [t.task_code]: e.target.value,
                            }))
                          }
                          placeholder="Ghi chú vận hành (tùy chọn)"
                          className="vn-input"
                        />
                        <button
                          type="button"
                          data-testid={`btn-complete-ops-${t.task_code}`}
                          data-variant="success"
                          onClick={() => void handleCompleteOpsHandoff(t.task_code)}
                          className="vn-btn"
                          style={{ alignSelf: 'flex-start' }}
                        >
                          Xác nhận URL Live &amp; Hoàn tất Ops
                        </button>
                      </div>
                    ) : (
                      t.status !== 'done' && (
                        <button
                          type="button"
                          onClick={() => void handleQuickPeerPass(t.task_code)}
                          className="vn-btn"
                          style={{ alignSelf: 'flex-start' }}
                        >
                          Nộp &amp; Chấm Chéo (9/10)
                        </button>
                      )
                    )}
                    {phieuCoBaiDang(t, phieuBai) ? (
                      <span className="vn-muted">{GOI_Y_TUAN_NAY}</span>
                    ) : null}
                  </div>
                ))}
              </div>
              <VnDrawerPager
                page={tasksPager.page}
                totalPages={tasksPager.totalPages}
                rangeStart={tasksPager.rangeStart}
                rangeEnd={tasksPager.rangeEnd}
                totalItems={tasksPager.totalItems}
                unitLabel="phiếu"
                testId="vn-drawer-tasks-pager"
                onPageChange={tasksPager.setPage}
              />
            </div>

            {v4State?.daily_21h_report && (() => {
              const digest = parseDaily21hDigest(v4State.daily_21h_report);
              return (
                <div className="vn-card">
                  <div className="vn-card-title">Bản Tin Tổng Kết 21:00</div>
                  <div className="vn-stack" style={{ gap: 6, marginTop: 6 }}>
                    <div className="vn-muted">
                      <strong>Hoàn thành hôm nay:</strong>{' '}
                      {digest.doneToday.length > 0 ? digest.doneToday.join(' · ') : 'Đang triển khai'}
                    </div>
                    <div className="vn-muted">
                      <strong>Đang vướng:</strong>{' '}
                      {digest.blockers.length > 0 ? digest.blockers.join(' · ') : 'Không có'}
                    </div>
                    <div className="vn-muted">
                      <strong>Chờ Chủ duyệt:</strong>{' '}
                      {digest.awaitingApproval.length > 0
                        ? digest.awaitingApproval.join(' · ')
                        : 'Không có'}
                    </div>
                    <div className="vn-muted">
                      <strong>Ưu tiên tiếp theo:</strong>{' '}
                      {digest.tomorrowPlan.length > 0
                        ? digest.tomorrowPlan.join(' · ')
                        : 'Chưa có đầu việc'}
                    </div>
                  </div>
                </div>
              );
            })()}
          </>
        )}

        {tab === 'memory' && (
          <>
            {v4State?.knowledge_audit && (
              <div className="vn-card">
                <div className="vn-card-title">Kiểm toán Tri thức</div>
                <div className="vn-muted">
                  {v4State.knowledge_audit.line_6_diagnosis} · Đang hiệu lực:{' '}
                  <strong>{v4State.knowledge_audit.total_active_memories}</strong> bản ghi
                </div>
              </div>
            )}

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">1. Tra Cứu Bộ Nhớ Đa Thời Gian</h3>
              </div>
              <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
                <input
                  data-testid="input-memory-query"
                  value={memQuery}
                  onChange={(e) => setMemQuery(e.target.value)}
                  className="vn-input"
                  placeholder="Nhập từ khóa có dấu hoặc không dấu đ/Đ..."
                />
                <button
                  type="button"
                  data-testid="btn-memory-search"
                  data-variant="primary"
                  onClick={() => void runMemorySearch()}
                  className="vn-btn"
                >
                  Tìm
                </button>
              </div>
              <label
                className="vn-muted"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  marginBottom: 12,
                  cursor: 'pointer',
                }}
              >
                <input
                  type="checkbox"
                  checked={verifiedOnly}
                  onChange={(e) => setVerifiedOnly(e.target.checked)}
                />
                Chỉ lấy sự thật đã kiểm chứng (VERIFIED)
              </label>

              <div className="vn-stack">
                {memPager.pageItems.map((m) => (
                  <div key={m.id} className="vn-card">
                    <div className="vn-card-row">
                      <span className="vn-card-title">
                        #{m.id} {m.title}
                      </span>
                      <span className="vn-pill" data-tone="success">
                        {m.confidence_tier ?? 'VERIFIED'}
                      </span>
                    </div>
                    <p className="vn-muted" style={{ margin: 0 }}>
                      {m.content}
                    </p>
                  </div>
                ))}
              </div>
              <VnDrawerPager
                page={memPager.page}
                totalPages={memPager.totalPages}
                rangeStart={memPager.rangeStart}
                rangeEnd={memPager.rangeEnd}
                totalItems={memPager.totalItems}
                unitLabel="bản ghi"
                testId="vn-drawer-memory-pager"
                onPageChange={memPager.setPage}
              />
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">2. Ghi Sự Thật Mới (Đồng bộ wiki/*.md)</h3>
              </div>
              <div className="vn-card">
                <input
                  value={newFactTitle}
                  onChange={(e) => setNewFactTitle(e.target.value)}
                  placeholder="Tiêu đề sự thật / chính sách..."
                  className="vn-input"
                />
                <textarea
                  value={newFactContent}
                  onChange={(e) => setNewFactContent(e.target.value)}
                  rows={3}
                  placeholder="Nội dung chi tiết đã chốt..."
                  className="vn-textarea"
                />
                <button
                  type="button"
                  data-variant="primary"
                  onClick={() => void handleSaveMemory()}
                  className="vn-btn"
                >
                  Lưu Vào Kho VERIFIED
                </button>
              </div>
            </div>

            {wikiPages.length > 0 && (
              <div data-testid="v5-wiki-status-panel">
                <div className="vn-section-head">
                  <h3 className="vn-section-title">3. 13 Trang Wiki Chuẩn</h3>
                  <span className="vn-pill" data-tone="info">
                    {approvedWikiCount}/{wikiPages.length} đã duyệt
                  </span>
                </div>
                <div className="vn-stack">
                  {wikiPages.map((w) => {
                    const isApproved = w.approval_status === 'ĐÃ DUYỆT';
                    return (
                      <div
                        key={w.page_name}
                        data-testid={`wiki-status-row-${w.page_name}`}
                        className="vn-card"
                      >
                        <div className="vn-card-row">
                          <div style={{ minWidth: 0, flex: 1 }}>
                            <div className="vn-card-title">
                              {formatWikiDocMeta(w.page_name).title}
                            </div>
                            <div className="vn-muted" style={{ marginTop: 2 }}>
                              Chủ trang: {formatRoleDisplayName(w.owner_role)}
                              {w.missing_data_count > 0
                                ? ` · Thiếu ${w.missing_data_count} mục`
                                : ''}
                            </div>
                          </div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <span
                              className="vn-pill"
                              data-tone={isApproved ? 'success' : 'warning'}
                            >
                              {w.approval_status}
                            </span>
                            {w.exists && !isApproved && (
                              <button
                                type="button"
                                data-testid={`btn-approve-wiki-${w.page_name}`}
                                data-variant="success"
                                onClick={() => void handleApproveWikiPage(w.page_name)}
                                className="vn-btn"
                              >
                                Duyệt
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </>
        )}

        {tab === 'finance' && (
          <>
            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">1. Đối Soát 22:00 (VietQR / SePay)</h3>
              </div>
              <div className="vn-kpi-grid">
                <div className="vn-kpi-cell">
                  <span className="vn-muted">Đơn Đã Vào Tiền Thật</span>
                  <strong className="vn-kpi-val">
                    {v4State?.finance_roi?.verified_paid_orders ?? 0} đơn
                  </strong>
                </div>
                <div className="vn-kpi-cell">
                  <span className="vn-muted">Doanh Thu Thuần</span>
                  <strong className="vn-kpi-val">
                    {(v4State?.finance_roi?.net_revenue_vnd ?? 0).toLocaleString('vi-VN')} đ
                  </strong>
                </div>
                <div className="vn-kpi-cell">
                  <span className="vn-muted">Tổng Chi Phí Tháng</span>
                  <strong className="vn-kpi-val">
                    {(v4State?.finance_roi?.total_cost_vnd ?? 0).toLocaleString('vi-VN')} đ
                  </strong>
                </div>
                <div className="vn-kpi-cell">
                  <span className="vn-muted">ROI Tháng (Luật Thép #3)</span>
                  <strong className="vn-kpi-val">
                    {String(v4State?.finance_roi?.monthly_roi_pct ?? '—')}
                  </strong>
                </div>
              </div>
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">2. Tạo Mã Thanh Toán VietQR 24/7</h3>
              </div>
              <div className="vn-card">
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    value={orderCode}
                    onChange={(e) => setOrderCode(e.target.value)}
                    className="vn-input"
                    style={{ width: 120, flexShrink: 0 }}
                    placeholder="Mã DH..."
                  />
                  <input
                    value={orderAmount}
                    onChange={(e) => setOrderAmount(e.target.value)}
                    className="vn-input"
                    placeholder="Số tiền (đ)"
                  />
                  <button
                    type="button"
                    data-variant="primary"
                    onClick={() => void handleCreateVietQrOrder()}
                    className="vn-btn"
                  >
                    Tạo QR
                  </button>
                </div>
                {createdQrUrl && (
                  <p className="vn-muted" style={{ margin: 0, wordBreak: 'break-all' }}>
                    Link VietQR tự động: {createdQrUrl}
                  </p>
                )}
              </div>
            </div>

            <div>
              <div className="vn-section-head">
                <h3 className="vn-section-title">3. Chi Phí &amp; Giờ Tiết Kiệm Từng Nhân Sự AI</h3>
              </div>
              <div className="vn-stack">
                {(v4State?.finance_roi?.per_bot_roi ?? []).map((b) => (
                  <div key={b.agent_slug} className="vn-card">
                    <div className="vn-card-row">
                      <div>
                        <div className="vn-card-title">
                          {formatRoleDisplayName(b.agent_slug, b.display_name)}
                        </div>
                        <div className="vn-muted">
                          Xong: {b.done_tasks} việc · Tiết kiệm: {b.hours_saved}h
                        </div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <div className="vn-card-title">
                          {b.allocated_cost_vnd.toLocaleString('vi-VN')} đ
                        </div>
                        <div className="vn-muted">Chi phí/việc: {b.cost_per_task_vnd}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div data-testid="v5-model-eval-panel">
              <div className="vn-section-head">
                <h3 className="vn-section-title">4. Định Tuyến Model (Opus / Sonnet / Haiku)</h3>
                <button
                  type="button"
                  data-testid="btn-refresh-model-eval"
                  onClick={() => void fetchModelEval()}
                  className="vn-btn"
                >
                  Cập nhật
                </button>
              </div>

              <div className="vn-card" style={{ marginBottom: 10 }}>
                <div className="vn-muted">
                  <strong>Cổng Làn Đỏ CEO:</strong> Đổi model vai/kỹ năng chỉ áp dụng khi có mã đã
                  DUYỆT trong <code>ops/DECISIONS.md</code>.
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                  <div className="vn-kpi-cell" style={{ textAlign: 'center', padding: 8 }}>
                    <span className="vn-muted">Opus</span>
                    <strong className="vn-kpi-val" style={{ fontSize: 14 }}>
                      {modelDist.opus} vai
                    </strong>
                  </div>
                  <div className="vn-kpi-cell" style={{ textAlign: 'center', padding: 8 }}>
                    <span className="vn-muted">Sonnet</span>
                    <strong className="vn-kpi-val" style={{ fontSize: 14 }}>
                      {modelDist.sonnet} vai
                    </strong>
                  </div>
                  <div className="vn-kpi-cell" style={{ textAlign: 'center', padding: 8 }}>
                    <span className="vn-muted">Haiku</span>
                    <strong className="vn-kpi-val" style={{ fontSize: 14 }}>
                      {modelDist.haiku} vai
                    </strong>
                  </div>
                </div>
              </div>

              <div data-testid="v5-model-eval-table" className="vn-stack">
                {effectiveModelRecs.length === 0 ? (
                  <div className="vn-card vn-muted">
                    Chưa có đề xuất điều chỉnh gói AI (cần từ 5 phiếu chấm chéo/kỹ năng để đề xuất
                    nâng bậc hoặc từ 10 phiếu đạt 9/10 trở lên để chạy thử hạ bậc).
                  </div>
                ) : (
                  effectiveModelRecs.map((rec) => {
                    const recKey = `${rec.agent_slug}:${rec.skill_name}`;
                    const isUpgrade = rec.action === 'upgrade';
                    return (
                      <div
                        key={recKey}
                        data-testid={`model-eval-row-${rec.agent_slug}-${rec.skill_name}`}
                        className="vn-card"
                      >
                        <div className="vn-card-row">
                          <span className="vn-card-title">
                            {formatRoleDisplayName(rec.agent_slug)} ·{' '}
                            {formatSkillDisplayName(rec.skill_name)}
                          </span>
                          <span className="vn-pill" data-tone={isUpgrade ? 'warning' : 'success'}>
                            {isUpgrade ? 'Nâng bậc' : 'Thử hạ bậc'}
                          </span>
                        </div>
                        <div className="vn-card-row vn-muted">
                          <span>
                            {formatModelTierLabel(rec.current_model)} →{' '}
                            <strong>{formatModelTierLabel(rec.recommended_model)}</strong>
                          </span>
                          <span>
                            Mẫu: {rec.sample_size} phiếu
                            {rec.avg_round1_score !== undefined
                              ? ` · TB ${rec.avg_round1_score}/10`
                              : ''}
                          </span>
                        </div>
                        <p className="vn-muted" style={{ margin: 0 }}>
                          {rec.reason}
                        </p>
                        <div style={{ display: 'flex', gap: 8 }}>
                          <input
                            data-testid={`input-model-dec-${rec.agent_slug}-${rec.skill_name}`}
                            value={decisionIdByRec[recKey] ?? ''}
                            onChange={(e) =>
                              setDecisionIdByRec((prev) => ({
                                ...prev,
                                [recKey]: e.target.value,
                              }))
                            }
                            placeholder="Mã DEC đã duyệt (VD: DEC-001)"
                            className="vn-input"
                          />
                          <button
                            type="button"
                            data-testid={`btn-apply-model-${rec.agent_slug}-${rec.skill_name}`}
                            data-variant="primary"
                            disabled={busyModelRecKey === recKey}
                            onClick={() => void handleApplyModelEval(rec)}
                            className="vn-btn"
                          >
                            {busyModelRecKey === recKey ? 'Đang áp dụng...' : 'Áp dụng'}
                          </button>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
