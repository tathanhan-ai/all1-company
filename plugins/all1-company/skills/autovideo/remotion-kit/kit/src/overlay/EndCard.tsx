// CHỮ CHỐT / KÊU GỌI HÀNH ĐỘNG Ở CUỐI VIDEO, nền trong suốt. Tùy chọn: lớp mờ tối phía sau chữ, nút CTA,
// dòng chú thích nhỏ, và TEM tròn (nhãn + số, ví dụ "TẬP" / "3") đặt ở vị trí tùy ý, hiện suốt video hoặc theo khoảng giây.
// Không ghi cứng chữ nào: lines/button/note/badge đều từ JSON.
// Render ra PNG có alpha:  npx remotion render src/index.ts EndCard out/end --sequence --image-format=png --props=<file.json>
import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {CL, Meta, hexA, unit, useFont} from "./common";

export type EndLine = {text: string; size?: number; color?: string; weight?: number; uppercase?: boolean; stroke?: boolean};
export type Badge = {
  label?: string;       // dòng nhỏ phía trên, ví dụ "TẬP"
  value: string;        // dòng lớn, ví dụ "3"
  x: number;            // tâm tem, 0..1
  y: number;
  size?: number;        // đường kính (px, cạnh ngắn 1080), mặc định 112
  bg?: string;
  ink?: string;
  ring?: string;
  t?: number;           // bắt đầu hiện (giây), mặc định 0
  d?: number;           // thời lượng (giây), mặc định tới hết video
};
export type EndCardConfig = {
  t: number;                 // giây bắt đầu hiện chữ chốt
  d?: number;                // thời lượng; bỏ trống = tới hết video
  y?: number;                // tâm khối chữ, 0..1 theo chiều dọc (mặc định 0.64)
  lines: EndLine[];
  button?: {text: string; bg: string; ink: string; size?: number} | null;
  note?: {text: string; size?: number; opacity?: number} | null;
  scrim?: {color: string; from: number; to: number; maxOpacity: number} | null; // lớp mờ tối: color dạng #RRGGBB, chạy từ y=from tới y=to (0..1), đậm nhất = maxOpacity
  style?: {font?: string; fontFile?: string; weight?: number; color?: string; strokeWidth?: number; strokeColor?: string; shadow?: string; gap?: number};
  badge?: Badge | null;
};
export type EndCardProps = Meta & EndCardConfig;

const S_DEF = {font: "Be Vietnam Pro", fontFile: "", weight: 800, color: "#FFFFFF", strokeWidth: 6, strokeColor: "#000000", shadow: "0 6px 18px rgba(0,0,0,0.45)", gap: 18};

const BadgeView: React.FC<{b: Badge; family: string}> = ({b, family}) => {
  const frame = useCurrentFrame();
  const {fps, width, height, durationInFrames} = useVideoConfig();
  const u = unit(width, height);
  const a = Math.round((b.t ?? 0) * fps);
  const z = b.d !== undefined ? a + Math.round(b.d * fps) : durationInFrames;
  if (frame < a || frame > z) return null;
  const S = (b.size ?? 112) * u;
  const op = Math.min(interpolate(frame, [a, a + 6], [0, 1], CL), interpolate(frame, [z - 6, z], [1, 0], CL));
  return (
    <div
      style={{
        position: "absolute",
        left: b.x * width - S / 2,
        top: b.y * height - S / 2,
        width: S,
        height: S,
        borderRadius: S / 2,
        background: b.bg ?? "rgba(10,10,10,0.93)",
        border: `${Math.max(2, S * 0.05)}px solid ${b.ring ?? "rgba(255,255,255,0.9)"}`,
        boxSizing: "border-box",
        color: b.ink ?? "#FFFFFF",
        fontFamily: family,
        fontWeight: 900,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        opacity: op,
        lineHeight: 1,
      }}
    >
      {b.label ? <div style={{fontSize: S * 0.22, letterSpacing: S * 0.02}}>{b.label}</div> : null}
      <div style={{fontSize: S * (b.label ? 0.5 : 0.62)}}>{b.value}</div>
    </div>
  );
};

export const EndCardLayer: React.FC<{cfg: EndCardConfig}> = ({cfg}) => {
  const frame = useCurrentFrame();
  const {fps, width, height, durationInFrames} = useVideoConfig();
  const u = unit(width, height);
  const s = {...S_DEF, ...cfg.style};
  const family = useFont(s.font, s.weight, s.fontFile || undefined);

  const a = Math.round(cfg.t * fps);
  const z = cfg.d !== undefined ? a + Math.round(cfg.d * fps) : durationInFrames;
  const lf = frame - a;
  const show = frame >= a && frame <= z;
  const op = show ? Math.min(interpolate(lf, [0, 10], [0, 1], CL), interpolate(frame, [z - 6, z], [1, 0], CL)) : 0;
  const pop = spring({frame: Math.max(0, lf), fps, config: {damping: 13, stiffness: 140}});
  const sc = cfg.scrim;

  return (
    <>
      {show && sc ? (
        <AbsoluteFill
          style={{
            opacity: op,
            background: `linear-gradient(180deg, ${hexA(sc.color, 0)} ${sc.from * 100}%, ${hexA(sc.color, sc.maxOpacity)} ${sc.to * 100}%)`,
          }}
        />
      ) : null}
      {show ? (
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: (cfg.y ?? 0.64) * height,
            transform: `translateY(-50%) translateY(${(1 - pop) * 36 * u}px)`,
            opacity: op,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: s.gap * u,
            fontFamily: family,
            textAlign: "center",
          }}
        >
          {(cfg.lines ?? []).map((ln, i) => {
            const size = (ln.size ?? (i === 0 ? 70 : 52)) * u;
            const stroke = ln.stroke !== false && s.strokeWidth > 0;
            return (
              <div
                key={i}
                style={{
                  fontWeight: ln.weight ?? s.weight,
                  fontSize: size,
                  lineHeight: 1.08,
                  color: ln.color ?? s.color,
                  textTransform: ln.uppercase === false ? "none" : "uppercase",
                  whiteSpace: "pre",
                  WebkitTextStroke: stroke ? `${s.strokeWidth * u}px ${s.strokeColor}` : undefined,
                  paintOrder: "stroke fill",
                  textShadow: s.shadow === "none" ? undefined : s.shadow,
                }}
              >
                {ln.text}
              </div>
            );
          })}
          {cfg.button ? (
            <div
              style={{
                marginTop: 10 * u,
                background: cfg.button.bg,
                color: cfg.button.ink,
                fontWeight: 800,
                fontSize: (cfg.button.size ?? 48) * u,
                padding: `${0.42 * (cfg.button.size ?? 48) * u}px ${1.05 * (cfg.button.size ?? 48) * u}px`,
                borderRadius: 999,
                boxShadow: "0 10px 30px rgba(0,0,0,0.45)",
              }}
            >
              {cfg.button.text}
            </div>
          ) : null}
          {cfg.note ? (
            <div style={{marginTop: 8 * u, fontWeight: 500, fontSize: (cfg.note.size ?? 28) * u, color: s.color, opacity: cfg.note.opacity ?? 0.8, textShadow: "0 2px 8px rgba(0,0,0,0.6)"}}>{cfg.note.text}</div>
          ) : null}
        </div>
      ) : null}
      {cfg.badge ? <BadgeView b={cfg.badge} family={family} /> : null}
    </>
  );
};

export const EndCard: React.FC<EndCardProps> = (props) => (
  <AbsoluteFill style={{background: "transparent"}}>
    <EndCardLayer cfg={props} />
  </AbsoluteFill>
);

export const endcardEnd = (c: EndCardConfig) => (c.t ?? 0) + (c.d ?? 3);
