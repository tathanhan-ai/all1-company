// Hộp thư: phiếu chờ chủ duyệt + trang duyệt cũ (Làn Đỏ và câu hỏi) trong một màn.
import { lamMoiV6 } from '@v2/api/useV6.js';
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { OTrong } from '@v2/components/layout/OTrong.js';
import { KhungDuyetHoSo } from '@v2/components/onboarding/TheDeXuat.js';
import { loiGanDay } from '@v2/features/agents/nhanSu.js';
import { NutPhanQuyet } from '@v2/features/properties/NutPhanQuyet.js';
import { formatTaskStatusMeta } from '@v2/lib/humanizeBusinessText.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

import type { WikiPageStatusItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { ApprovalsPage } from '../approvals/ApprovalsPage.js';
import { soTayChoXacNhan } from '../approvals/soTayBatLen.js';
import { TheCanChu } from '../canChu/TheCanChu.js';
import { useHanhDongCanChu } from '../canChu/useHanhDongCanChu.js';
import { VideoChoDuyet } from '../thu-vien/VideoCuaPhieu.js';

interface InboxCountSource {
  v4State: {
    tasks?: readonly { status: string; decision_id?: string | null }[];
    decisions?: readonly { id: string; state?: string }[];
    pending_decisions_count?: number;
    wiki_status?: readonly WikiPageStatusItem[];
  } | null;
  pendingQuestions: readonly unknown[];
  /** Phiếu Kẹt cần chủ (`GET /api/v6/can-chu`). */
  canChu?: readonly unknown[];
  /** Phần hồ sơ doanh nghiệp chờ duyệt (`GET /api/v5/phong-van/cho-duyet`). */
  hoSoCho?: readonly unknown[];
}

const idKey = (v: string | null | undefined): string => (v ?? '').trim().toUpperCase();

/** Một công thức chung cho tổng Hộp thư và huy hiệu thanh bên (không đếm trùng phiếu đã có quyết định chờ). */
// eslint-disable-next-line react-refresh/only-export-components
export function inboxCountOf(ctx: InboxCountSource): number {
  const st = ctx.v4State;
  const decisions = st?.decisions;
  const pendingIds = new Set(
    (decisions ?? []).filter((d) => (d.state || 'pending') === 'pending').map((d) => idKey(d.id)),
  );
  const pendingDecisions = decisions ? pendingIds.size : (st?.pending_decisions_count ?? 0);
  const awaiting = (st?.tasks ?? []).filter(
    (t) => t.status === 'awaiting_ceo' && !(t.decision_id && pendingIds.has(idKey(t.decision_id))),
  ).length;
  const wiki = soTayChoXacNhan(st?.wiki_status).length;
  return (
    awaiting +
    pendingDecisions +
    wiki +
    ctx.pendingQuestions.length +
    (ctx.canChu?.length ?? 0) +
    (ctx.hoSoCho?.length ?? 0)
  );
}

export function InboxPage({ ctx }: { ctx: PortalV2Context }) {
  const awaiting = (ctx.v4State?.tasks ?? []).filter((t) => t.status === 'awaiting_ceo');
  const loi = loiGanDay(ctx.nhanSu ?? []);
  const canChu = ctx.canChu ?? [];
  const lamMoi = () => {
    lamMoiV6();
    void ctx.onRefresh?.();
  };
  const hanhDong = useHanhDongCanChu({
    onDaGhi: () => void ctx.onRefresh?.(),
    onMoChatCeo: (slug) => ctx.onOpenAgentChat?.(slug),
  });
  return (
    <KhungTrang
      testId="inbox-page"
      tieuDe="Hộp thư"
      hanhDong={
        <span
          data-testid="inbox-total"
          className="rounded-full bg-primary/15 px-2 py-0.5 text-xs font-semibold text-primary"
        >
          {inboxCountOf(ctx)}
        </span>
      }
    >
      <KhungDuyetHoSo ds={ctx.hoSoCho ?? []} />
      <section aria-label="Cần anh/chị" data-testid="inbox-can-chu" className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold">Cần anh/chị</h2>
        {canChu.length === 0 ? (
          <OTrong>Không có việc nào đang dừng chờ anh/chị.</OTrong>
        ) : (
          <ul className="flex flex-col gap-2">
            {canChu.map((p) => (
              <li key={p.ma}>
                <TheCanChu
                  phieu={p}
                  busy={hanhDong.dangGui === p.ma}
                  thongBao={hanhDong.thongBao?.ma === p.ma ? hanhDong.thongBao.cau : undefined}
                  onChoChayLai={(ma) => void hanhDong.choChayLai(ma)}
                  onHuy={(ma) => void hanhDong.huy(ma)}
                  onNhanCeo={hanhDong.nhanCeo}
                  onMoPhieu={(ma) => ctx.onOpenIssue?.(ma)}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
      <section aria-label="Phiếu chờ anh/chị duyệt" className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold">Phiếu chờ anh/chị duyệt</h2>
        {awaiting.length === 0 ? (
          <OTrong>Chưa có phiếu nào chờ anh/chị duyệt.</OTrong>
        ) : (
          <ul className="flex flex-col gap-2">
            {awaiting.map((t) => (
              <li key={t.task_code} className="flex flex-col gap-2 rounded-lg border px-3 py-2">
                <button
                  type="button"
                  data-testid={`inbox-task-${t.task_code}`}
                  onClick={() => ctx.onOpenIssue?.(t.task_code)}
                  className="flex w-full items-center justify-between gap-3 text-left text-sm hover:underline"
                >
                  <span className="truncate">
                    [{t.task_code}] {t.title}
                  </span>
                  <span className="shrink-0 text-xs text-muted-foreground">
                    {formatTaskStatusMeta(t.status).label}
                  </span>
                </button>
                {t.video_chon ? <VideoChoDuyet ma={t.task_code} /> : null}
                <NutPhanQuyet
                  ma={t.task_code}
                  trangThaiGoc={t.status}
                  tienTo={`inbox-${t.task_code}`}
                  onDone={lamMoi}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
      {loi.length > 0 ? (
        <section aria-label="Lượt chạy lỗi gần đây" className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold">Lượt chạy lỗi gần đây</h2>
          <ul className="flex flex-col gap-1">
            {loi.map((n) => (
              <li key={n.slug}>
                <button
                  type="button"
                  data-testid={`inbox-loi-${n.slug}`}
                  onClick={() => ctx.onOpenAgentChat?.(n.slug)}
                  className="w-full truncate rounded-lg border px-3 py-2 text-left text-sm hover:bg-accent"
                >
                  {n.ten}: {n.luot_chay_cuoi?.tom_tat || 'Lượt chạy lỗi'}
                </button>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <ApprovalsPage ctx={ctx} />
    </KhungTrang>
  );
}
