// Packets of the live work flow on the org chart: a dot that travels the tree's edges from the sender to the
// receiver, the edges lighting up as it passes, and a chip on the receiving card when it lands.
import { useEffect, useRef, useState } from 'react';

import { FLOW_HOP_MS, FLOW_LINGER_MS, type ResolvedFlowLaunch } from './workFlowApi.js';

const TRAIL_OPACITY = 0.9;

function ease(t: number): number {
  return t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
}

function hopsSignature(hops: ResolvedFlowLaunch['hops']): string {
  return hops.map((h) => `${h.reverse ? '<' : '>'}${h.d}`).join('|');
}

function hopsFromSignature(signature: string): { reverse: boolean }[] {
  return signature.split('|').map((s) => ({ reverse: s.startsWith('<') }));
}

export function FlowPacket({
  launch,
  reducedMotion,
}: {
  launch: ResolvedFlowLaunch;
  reducedMotion: boolean;
}) {
  const pathRefs = useRef<Array<SVGPathElement | null>>([]);
  const dotRef = useRef<SVGCircleElement | null>(null);
  const haloRef = useRef<SVGCircleElement | null>(null);
  const signature = hopsSignature(launch.hops);
  const startAt = launch.startAt;

  useEffect(() => {
    if (reducedMotion || typeof requestAnimationFrame !== 'function') return;
    const hops = hopsFromSignature(signature);
    const paths = pathRefs.current.slice(0, hops.length);
    const lengths = paths.map((p) =>
      p && typeof p.getTotalLength === 'function' ? p.getTotalLength() : 0,
    );
    const travel = hops.length * FLOW_HOP_MS;
    let raf = 0;
    const frame = () => {
      const t = Date.now() - startAt;
      paths.forEach((p, i) => {
        if (!p) return;
        let o = 0;
        if (t >= i * FLOW_HOP_MS) {
          o =
            t < travel
              ? TRAIL_OPACITY
              : TRAIL_OPACITY * Math.max(0, 1 - (t - travel) / FLOW_LINGER_MS);
        }
        p.setAttribute('opacity', o.toFixed(3));
      });
      const dot = dotRef.current;
      const halo = haloRef.current;
      if (dot && halo) {
        const idx = Math.min(hops.length - 1, Math.floor(t / FLOW_HOP_MS));
        const path = idx >= 0 ? paths[idx] : null;
        const len = idx >= 0 ? lengths[idx] : 0;
        if (t < 0 || t >= travel || !path || len <= 0) {
          dot.setAttribute('opacity', '0');
          halo.setAttribute('opacity', '0');
        } else {
          const local = ease((t - idx * FLOW_HOP_MS) / FLOW_HOP_MS);
          const pt = path.getPointAtLength(hops[idx].reverse ? len * (1 - local) : len * local);
          for (const c of [dot, halo]) {
            c.setAttribute('cx', pt.x.toFixed(1));
            c.setAttribute('cy', pt.y.toFixed(1));
            c.setAttribute('opacity', '1');
          }
        }
      }
      if (t < travel + FLOW_LINGER_MS) raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [reducedMotion, signature, startAt]);

  return (
    <g
      data-testid={`org-flow-packet-${launch.key}`}
      data-flow-tone={launch.tone}
      pointerEvents="none"
    >
      {launch.hops.map((hop, i) => (
        <path
          key={`${i}-${hop.d}`}
          ref={(el) => {
            pathRefs.current[i] = el;
          }}
          d={hop.d}
          fill="none"
          stroke={launch.color}
          strokeWidth={2.8}
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity={reducedMotion ? 0.55 : 0}
        />
      ))}
      {reducedMotion ? null : (
        <>
          <circle ref={haloRef} r={10} fill={launch.color} fillOpacity={0.22} opacity={0} />
          <circle
            ref={dotRef}
            r={5}
            fill={launch.color}
            stroke="var(--card)"
            strokeWidth={1.6}
            opacity={0}
          />
        </>
      )}
    </g>
  );
}

/** The chip on the receiving card ("CEO giao việc · 261207-02"), shown when the packet lands. */
export function FlowChip({
  launch,
  box,
}: {
  launch: ResolvedFlowLaunch;
  box: { x: number; y: number; width: number };
}) {
  const [landed, setLanded] = useState(false);
  const arrival = launch.startAt + launch.hops.length * FLOW_HOP_MS;

  useEffect(() => {
    const timer = setTimeout(() => setLanded(true), Math.max(0, arrival - Date.now()));
    return () => clearTimeout(timer);
  }, [arrival]);

  if (!landed) return null;
  return (
    <div
      data-testid={`org-flow-chip-${launch.key}`}
      className="vn-org-flow-chip pointer-events-none absolute z-30 truncate rounded-full border bg-card px-2 py-0.5 text-[11px] font-medium text-foreground shadow-sm"
      style={{
        left: box.x + 10,
        top: Math.max(0, box.y - (launch.toOwner ? 50 : 26)),
        maxWidth: Math.max(160, box.width - 20),
        borderColor: launch.color,
      }}
    >
      <span
        className="mr-1.5 inline-block size-1.5 rounded-full align-middle"
        style={{ backgroundColor: launch.color }}
        aria-hidden="true"
      />
      {launch.label}
    </div>
  );
}
