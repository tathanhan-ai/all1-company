// "Dòng chảy công việc": the newest steps between the team's Claude Desktop chats, beside the org chart.
import { Activity, ChevronDown, ChevronUp } from 'lucide-react';

import {
  endName,
  type FlowChartIndex,
  type FlowEvent,
  flowTone,
  flowToneColor,
  flowVerbBeforeReceiver,
  formatFlowTime,
  isBusy,
  type LiveRoleState,
  OWNER_SLUG,
  routeOf,
} from './workFlowApi.js';

export function WorkFlowFeed({
  events,
  states,
  index,
  open,
  onToggle,
  onReplay,
}: {
  events: readonly FlowEvent[];
  states: Readonly<Record<string, LiveRoleState>>;
  index: FlowChartIndex;
  open: boolean;
  onToggle: () => void;
  onReplay: (ev: FlowEvent) => void;
}) {
  const busy = Object.entries(states)
    .filter(([, s]) => isBusy(s))
    .map(([slug, s]) => s.ten || endName({ vai: slug, ten: '' }, index));
  const rows = [...events].reverse();

  return (
    <div
      data-org-overlay="feed"
      data-testid="org-flow-feed"
      className="absolute top-2 right-2 z-30 flex max-h-[62%] w-80 max-w-[calc(100%-1rem)] flex-col overflow-hidden rounded-xl border bg-card/95 shadow-md backdrop-blur"
    >
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex items-center justify-between gap-2 px-3 py-2 text-left text-xs font-semibold"
      >
        <span className="inline-flex items-center gap-1.5">
          <Activity className="size-3.5 text-primary" aria-hidden="true" />
          Dòng chảy công việc
        </span>
        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
          {busy.length > 0 ? (
            <span className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-400">
              <span
                className="vn-org-live-dot size-1.5 rounded-full bg-emerald-500"
                aria-hidden="true"
              />
              {busy.length} đang làm
            </span>
          ) : (
            'Chưa ai đang làm'
          )}
          {open ? (
            <ChevronUp className="size-3.5" aria-hidden="true" />
          ) : (
            <ChevronDown className="size-3.5" aria-hidden="true" />
          )}
        </span>
      </button>

      {/* Đóng hay mở đều thấy ai đang làm. */}
      {busy.length > 0 ? (
        <p
          className={`border-t px-3 py-1.5 text-[11px] leading-snug text-muted-foreground ${open ? '' : 'truncate'}`}
          data-testid="org-flow-busy"
        >
          Đang làm: <span className="font-medium text-foreground">{busy.join(', ')}</span>
        </p>
      ) : null}

      {open ? (
        <>
          <ol className="min-h-0 flex-1 overflow-y-auto border-t" data-testid="org-flow-feed-list">
            {rows.length === 0 ? (
              <li className="px-3 py-3 text-[11.5px] leading-snug text-muted-foreground">
                Chưa có bước nào. Khi chủ giao việc cho CEO, CEO giao cho phòng hay thành viên báo lại,
                từng bước hiện ở đây và chạy trên sơ đồ.
              </li>
            ) : (
              rows.map((ev) => {
                const tone = flowTone(routeOf(ev, index));
                return (
                  <li key={ev.id}>
                    <button
                      type="button"
                      onClick={() => onReplay(ev)}
                      title="Chạy lại bước này trên sơ đồ"
                      className="flex w-full gap-2 px-3 py-1.5 text-left hover:bg-muted/60"
                    >
                      <span
                        className="mt-1 size-2 shrink-0 rounded-full"
                        style={{ backgroundColor: flowToneColor(tone) }}
                        aria-hidden="true"
                      />
                      <span className="min-w-0 flex-1">
                        <span className="block text-[11.5px] leading-snug">
                          <span className="font-semibold">{endName(ev.tu, index)}</span>{' '}
                          {flowVerbBeforeReceiver(ev, tone)}{' '}
                          <span className="font-semibold">
                            {ev.den.vai === OWNER_SLUG ? 'chủ' : endName(ev.den, index)}
                          </span>
                          {ev.ma_phieu ? (
                            <span className="text-muted-foreground"> · {ev.ma_phieu}</span>
                          ) : null}
                        </span>
                        {ev.noi_dung ? (
                          <span className="line-clamp-2 block text-[11px] leading-snug text-muted-foreground">
                            {ev.noi_dung}
                          </span>
                        ) : null}
                      </span>
                      <span className="shrink-0 text-[10.5px] text-muted-foreground tabular-nums">
                        {formatFlowTime(ev.luc)}
                      </span>
                    </button>
                  </li>
                );
              })
            )}
          </ol>
        </>
      ) : null}
    </div>
  );
}
