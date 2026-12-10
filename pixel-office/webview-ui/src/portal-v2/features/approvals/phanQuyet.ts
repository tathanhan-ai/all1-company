// typescript ~5.9 / src/portal-v2/features/approvals/phanQuyet.ts / Đề xuất Làn Đỏ đang chờ và ghi phán quyết của chủ: một chỗ cho Hộp thư và cửa sổ bật lên

import { normalizeNfc, postJson } from '@v2/api/portalApi.js';

import type { CrmSectionId } from '../../../crm/crmTypes.js';
import type { DecisionItem } from '../../../vn/vnOfficeDrawerHelpers.js';

export type HanhDongPhanQuyet = 'approve' | 'revise' | 'reject';

/** Đề xuất còn chờ chủ, trừ đề xuất đã nằm trong mục "Tinh chỉnh kỹ năng" (duyệt ở đó, không duyệt hai chỗ). */
export function deXuatChoDuyet(
  decisions: readonly DecisionItem[],
  skillProposals: readonly { status?: string; decision_id?: string | null }[],
): DecisionItem[] {
  const daCo = new Set(
    skillProposals
      .filter((p) => p.status === 'pending')
      .map((p) => p.decision_id?.trim().toUpperCase())
      .filter((id): id is string => Boolean(id)),
  );
  return decisions.filter(
    (d) => (d.state || 'pending') === 'pending' && !daCo.has(d.id.trim().toUpperCase()),
  );
}

/**
 * Đề xuất bật lên giữa màn hình: cái đầu tiên chủ chưa thu gọn. Không bật trên trang chủ shop (trang đó có thẻ riêng),
 * không bật khi đang khởi tạo công ty, và nhường cho câu hỏi của nhân sự AI khi có câu hỏi đang bật.
 */
export function chonDeXuatBatLen(
  section: CrmSectionId,
  dangKhoiTao: boolean,
  coCauHoiDangBat: boolean,
  daThuGon: ReadonlySet<string>,
  ds: readonly DecisionItem[],
): DecisionItem | null {
  if (section === 'chu' || dangKhoiTao || coCauHoiDangBat) return null;
  return ds.find((d) => !daThuGon.has(d.id.trim().toUpperCase())) ?? null;
}

/**
 * Nút Làn Đỏ trên thanh đầu trang: còn đề xuất chờ thì mở lại cửa sổ bật lên (bỏ hết "Thu gọn", đề xuất đầu tiên hiện
 * ngay), không còn đề xuất nào bật lên được (chỉ có trang wiki chờ xem) thì mới sang Hộp thư.
 */
export function moLanDoTuDauTrang(ds: readonly DecisionItem[]): 'bat-len' | 'hop-thu' {
  return ds.length > 0 ? 'bat-len' : 'hop-thu';
}

/**
 * Ghi phán quyết qua đúng đường của nút trên Hộp thư (`/api/decisions/verdict`, nguồn web). Trả câu báo cho chủ,
 * hoặc null khi đã báo qua lệnh cho CEO (`onNotifyCeoCommand`). Luôn tải lại dữ liệu sau khi ghi.
 */
export async function ghiPhanQuyet(
  ctx: {
    onNotifyCeoCommand: (cmd: string, message?: string) => void;
    onRefresh: () => Promise<void>;
  },
  decisionId: string,
  action: HanhDongPhanQuyet,
  note: string,
): Promise<string | null> {
  const res = await postJson<{
    ok?: boolean;
    ceo_command?: string;
    verdict_label?: string;
    bao_truc_ban?: { inbox_id: number | null; online: boolean } | null;
    idempotent_noop?: boolean;
    detail?: unknown;
  }>('/api/decisions/verdict', {
    decision_id: decisionId,
    action,
    actor_name: 'CEO',
    note: normalizeNfc(note),
    nguon: 'web',
  });
  let thongBao: string | null = null;
  const report = res.data.bao_truc_ban;
  if (!res.ok) {
    // Never say "Đã phê duyệt" for a verdict the server did not write (2026-12-08, DEC-261207-14I).
    const detail = typeof res.data.detail === 'string' ? res.data.detail : '';
    thongBao =
      `Chưa ghi được phán quyết cho ${decisionId}` +
      (detail ? `: ${detail}` : res.status ? ` (máy chủ trả mã ${res.status}).` : ': máy chủ không trả lời.');
  } else if (res.data.idempotent_noop) {
    thongBao = `${decisionId} đã có phán quyết từ trước; không ghi lại.`;
  } else if (report?.inbox_id) {
    // Giai đoạn 5: the server already queued the verdict for the Trực ban — nothing to paste.
    thongBao =
      `Đã ghi ${res.data.verdict_label ?? action} cho ${decisionId}. ` +
      (report.online
        ? `Đã báo Trực ban (#${report.inbox_id}) làm bước tiếp.`
        : `Trực ban chưa online: lệnh #${report.inbox_id} đã xếp hàng, sẽ chạy khi Claude Desktop sẵn sàng.`);
  } else if (action === 'approve') {
    ctx.onNotifyCeoCommand(
      res.data.ceo_command || `＠[CEO] Đã phê duyệt đề xuất ${decisionId} ${note}`.trim(),
      `Đã phê duyệt đề xuất ${decisionId}`,
    );
  } else if (action === 'revise') {
    ctx.onNotifyCeoCommand(
      res.data.ceo_command || `＠[CEO] Yêu cầu chỉnh sửa đề xuất ${decisionId}: ${note}`.trim(),
      `Đã gửi yêu cầu chỉnh sửa cho ${decisionId}`,
    );
  }
  await ctx.onRefresh();
  return thongBao;
}

const KHOA_THU_GON = 'vn_v2_lan_do_thu_gon';

/** Đề xuất chủ đã "Thu gọn" trong phiên trình duyệt này (không bật lại tới khi mở lại tab). */
export function docLanDoThuGon(kho: Pick<Storage, 'getItem'> | null = phienTrinhDuyet()): Set<string> {
  try {
    const raw = kho?.getItem(KHOA_THU_GON);
    const ds: unknown = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(ds) ? ds.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    return new Set();
  }
}

export function ghiLanDoThuGon(ds: ReadonlySet<string>, kho: Pick<Storage, 'setItem'> | null = phienTrinhDuyet()): void {
  try {
    kho?.setItem(KHOA_THU_GON, JSON.stringify([...ds]));
  } catch {
    /* hết chỗ hay bị chặn: chỉ mất phần nhớ, cửa sổ vẫn thu gọn trong lần này */
  }
}

function phienTrinhDuyet(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage : null;
  } catch {
    return null;
  }
}
