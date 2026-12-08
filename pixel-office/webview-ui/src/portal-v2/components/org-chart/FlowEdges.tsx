// typescript ~5.9 / src/portal-v2/components/org-chart/FlowEdges.tsx
// The org chart's edges as a flow (2026-12-07: "trước tôi có design để nó làm như 1 dòng chảy ... hiện tại nhìn hơi
// xấu và chưa trực quan"). One look per state, the same with or without motion:
//   dispatch  blue    new work going down, quick dots
//   working   green   work on the role's desk, dots drifting down
//   review    violet  handed in, dots going back UP to the reviewer
//   blocked   amber   no dots, a "!" on the drop into the stuck card
// Every edge carries a soft channel, a thin core line and a direction chevron above the child card, so the
// direction reads even when motion is off.
import { cn } from '@v2/lib/utils.js';

import { FLOW_COLOR_VAR, FLOW_LEGEND, FLOW_MOTION } from './flowStyle.js';
import { type ActiveTaskFlowEdge, edgeArrowAnchor } from './orgChartLayout.js';

function Chevron({ x, y, up, color }: { x: number; y: number; up: boolean; color: string }) {
  const d = up
    ? `M ${x - 5} ${y + 3} L ${x} ${y - 3} L ${x + 5} ${y + 3}`
    : `M ${x - 5} ${y - 3} L ${x} ${y + 3} L ${x + 5} ${y - 3}`;
  return (
    <path
      d={d}
      fill="none"
      stroke={color}
      strokeWidth={2.2}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  );
}

export function FlowEdge({ edge, motionOff }: { edge: ActiveTaskFlowEdge; motionOff: boolean }) {
  const color = FLOW_COLOR_VAR[edge.state];
  const motion = FLOW_MOTION[edge.state];
  const anchor = edgeArrowAnchor(edge.d);
  return (
    <g data-testid={`org-flow-edge-${edge.childId}`} data-flow-state={edge.state}>
      <path
        d={edge.d}
        fill="none"
        stroke={color}
        strokeOpacity={0.14}
        strokeWidth={9}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d={edge.d}
        fill="none"
        stroke={color}
        strokeOpacity={0.9}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {!motionOff && motion.dots > 0
        ? Array.from({ length: motion.dots }, (_, i) => (
            <circle
              key={i}
              r={edge.state === 'dispatch' ? 3.8 : 3.2}
              fill={color}
              stroke="var(--card)"
              strokeWidth={1.2}
              data-flow-dot
            >
              {/* A negative begin spreads the dots along the edge from the first frame. */}
              <animateMotion
                dur={`${motion.dur}s`}
                begin={`-${((i * motion.dur) / motion.dots).toFixed(2)}s`}
                repeatCount="indefinite"
                path={edge.d}
                {...(motion.upward ? { keyPoints: '1;0', keyTimes: '0;1', calcMode: 'linear' } : {})}
              />
            </circle>
          ))
        : null}
      {anchor && edge.state !== 'blocked' ? (
        <Chevron x={anchor.x} y={anchor.y} up={motion.upward} color={color} />
      ) : null}
      {anchor && edge.state === 'blocked' ? (
        <g data-flow-blocked-mark>
          <circle cx={anchor.x} cy={anchor.y} r={7.5} fill={color} stroke="var(--card)" strokeWidth={1.5} />
          <text
            x={anchor.x}
            y={anchor.y + 3.6}
            textAnchor="middle"
            fontSize={10.5}
            fontWeight={700}
            fill="var(--card)"
          >
            !
          </text>
        </g>
      ) : null}
    </g>
  );
}

/** What each colour means, in the chart's corner. */
export function FlowLegend({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        'pointer-events-none flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg border bg-card/90 px-2.5 py-1.5 text-[11px] text-muted-foreground shadow-sm backdrop-blur',
        className,
      )}
      data-testid="org-flow-legend"
    >
      {FLOW_LEGEND.map((item) => (
        <span key={item.state} className="inline-flex items-center gap-1.5" title={item.hint}>
          <svg width="22" height="12" aria-hidden="true" className="shrink-0">
            <line
              x1="1"
              y1="6"
              x2="21"
              y2="6"
              stroke={FLOW_COLOR_VAR[item.state]}
              strokeOpacity={0.2}
              strokeWidth={7}
              strokeLinecap="round"
            />
            <line x1="1" y1="6" x2="21" y2="6" stroke={FLOW_COLOR_VAR[item.state]} strokeWidth={2} />
            {item.state === 'blocked' ? (
              <circle cx="11" cy="6" r="4" fill={FLOW_COLOR_VAR[item.state]} />
            ) : (
              <path
                d={FLOW_MOTION[item.state].upward ? 'M 7 9 L 11 4 L 15 9' : 'M 7 3 L 11 8 L 15 3'}
                fill="none"
                stroke={FLOW_COLOR_VAR[item.state]}
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            )}
          </svg>
          {item.label}
        </span>
      ))}
    </div>
  );
}
