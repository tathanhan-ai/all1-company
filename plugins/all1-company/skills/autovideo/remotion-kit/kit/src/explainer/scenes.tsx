import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring } from "remotion";
import {
  C, FONT, Chip, sceneOpacity, Icon,
  CartoonChar, AiBot, Marketer, Support, Customer,
} from "../cast";
import { HOOK_CUE } from "./cues";
import { META } from "./script";
import type { Beat, CharKey, Tone } from "./script";

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const ACCENT = META.accent === "teal" ? C.teal : C.amber;
const SECOND = META.accent === "teal" ? C.amber : C.teal;
const toneOf = (c: Tone) => (c === "amber" ? C.amber : c === "teal" ? C.teal : C.white);

const Scene: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ opacity: sceneOpacity(f, dur) }}>{children}</AbsoluteFill>;
};

/* Camera zoom/pan chạy SUỐT cảnh → không bao giờ đứng hình. */
const Cam: React.FC<{ children: React.ReactNode; sc?: [number[], number[]]; tx?: [number[], number[]]; ty?: [number[], number[]]; origin?: string }>
  = ({ children, sc, tx, ty, origin = "50% 50%" }) => {
  const f = useCurrentFrame();
  const s = sc ? interpolate(f, sc[0], sc[1], cl) : 1;
  const X = tx ? interpolate(f, tx[0], tx[1], cl) : 0;
  const Y = ty ? interpolate(f, ty[0], ty[1], cl) : 0;
  return <AbsoluteFill style={{ transform: `translate(${X}px,${Y}px) scale(${s})`, transformOrigin: origin }}>{children}</AbsoluteFill>;
};

const Enter: React.FC<{ delay: number; from?: number; children: React.ReactNode; style?: React.CSSProperties }>
  = ({ delay, from = 60, children, style }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = spring({ frame: f - delay, fps, config: { damping: 12, mass: 0.7, stiffness: 150 } });
  const o = interpolate(f - delay, [0, 8], [0, 1], cl);
  return <div style={{ opacity: o, transform: `translateY(${(1 - s) * from}px) scale(${0.6 + s * 0.4})`, ...style }}>{children}</div>;
};

const PopText: React.FC<{ delay: number; size: number; color: string; weight?: number; style?: React.CSSProperties; children: React.ReactNode }>
  = ({ delay, size, color, weight = 900, style, children }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = spring({ frame: f - delay, fps, config: { damping: 13, mass: 0.6, stiffness: 160 } });
  const o = interpolate(f - delay, [0, 8], [0, 1], cl);
  return <div style={{ opacity: o, transform: `translateY(${(1 - s) * 26}px) scale(${0.85 + s * 0.15})`, fontFamily: FONT, fontWeight: weight, fontSize: size, color, lineHeight: 1.08, ...style }}>{children}</div>;
};

const TagChip: React.FC<{ children: React.ReactNode; color?: string }> = ({ children, color = C.amber }) => (
  <div style={{ display: "inline-flex", alignItems: "center", gap: 12, padding: "12px 24px", borderRadius: 12, background: `${color}22`, border: `2px solid ${color}`, color, fontFamily: FONT, fontWeight: 900, fontSize: 38, letterSpacing: 1 }}>
    <span style={{ width: 16, height: 16, borderRadius: "50%", background: color, boxShadow: `0 0 16px ${color}` }} />
    {children}
  </div>
);

const a2 = (x: number) => Math.round(Math.min(1, Math.max(0, x)) * 255).toString(16).padStart(2, "0");

/* Chip hook: bật + lóe sáng đúng lúc giọng tới. */
const HookChip: React.FC<{ delay: number; color: string; children: React.ReactNode }>
  = ({ delay, color, children }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const lf = f - delay;
  const o = interpolate(lf, [0, 6], [0, 1], cl);
  const s = spring({ frame: lf, fps, config: { damping: 9, mass: 0.6, stiffness: 170 } });
  const flash = interpolate(lf, [0, 5, 24], [0, 1, 0], cl);
  return (
    <div style={{
      display: "inline-flex", alignItems: "center", gap: 14, padding: "18px 32px", borderRadius: 999,
      color, fontFamily: FONT, fontWeight: 800, fontSize: 46,
      background: `${color}${a2(0.11 + flash * 0.1)}`,
      border: `3px solid ${color}${a2(0.33 + flash * 0.67)}`,
      boxShadow: `0 0 ${12 + flash * 58}px ${color}${a2(0.18 + flash * 0.5)}, inset 0 0 ${flash * 26}px ${color}33`,
      opacity: o, transform: `translateY(${(1 - s) * 24}px) scale(${(0.6 + s * 0.4) * (1 + flash * 0.05)})`,
    }}>
      <Icon name="check" size={46} color={color} /> {children}
    </div>
  );
};

const CharView: React.FC<{ who: CharKey; pose?: any; expr?: any; size?: number; head?: number }> = ({ who, pose, expr, size = 1.12, head }) => {
  if (who === "aibot") return <AiBot expr={expr ?? "happy"} size={size * 0.85} />;
  if (who === "marketer") return <Marketer expr={expr ?? "happy"} size={size * 0.78} />;
  if (who === "support") return <Support expr={expr ?? "happy"} size={size * 0.8} />;
  if (who === "customer") return <Customer expr={expr ?? "happy"} size={size * 0.8} />;
  return <CartoonChar pose={pose ?? "stand"} expr={expr ?? "happy"} size={size} head={head} />;
};

/* ===== HERO — frame 0 đã đẹp (KHÔNG fade từ đen), ~3s sau tiêu đề thu nhỏ lên đầu + lộ 3 chip ===== */
export const NHero: React.FC<{ beat: Extract<Beat, { kind: "hero" }>; dur: number }> = ({ beat, dur }) => {
  const f = useCurrentFrame();
  const settle = (start: number) => interpolate(f, [start, start + 10], [1, 0], cl);
  const t = interpolate(f, [84, 104], [0, 1], cl); // 2.8s → 3.5s: thu nhỏ tiêu đề
  const orbit = (i: number, name: "check" | "bulb") => {
    const a = f / 24 + (i * Math.PI * 2) / 4;
    const R = 250 + Math.sin(f / 18) * 16;
    return <div key={i} style={{ position: "absolute", left: 540 + Math.cos(a) * R, top: 1120 + Math.sin(a) * R * 0.5, transform: "translate(-50%,-50%)", opacity: 0.8 }}><Icon name={name} size={62} color={SECOND} /></div>;
  };
  return (
    <AbsoluteFill style={{ opacity: interpolate(f, [dur - 7, dur], [1, 0], cl) }}>
      <div style={{ position: "absolute", left: "50%", top: 470, width: 1100, height: 760, transform: "translate(-50%,-50%)", borderRadius: "50%", background: `radial-gradient(circle, ${ACCENT}22 0%, transparent 66%)`, filter: "blur(40px)", opacity: 1 - t * 0.5 }} />
      <Cam sc={[[0, dur], [1.02, 1.12]]} origin="50% 52%">
        {(["check", "bulb", "check", "bulb"] as const).map((ic, i) => orbit(i, ic))}
        <div style={{ position: "absolute", left: "50%", top: 1080, transform: "translateX(-50%)" }}>
          <CartoonChar pose="cheer" expr="excited" size={1.18} head={Math.sin(f / 8) * 3} />
        </div>
      </Cam>
      <div style={{ position: "absolute", top: 150 - t * 26, width: "100%", textAlign: "center", transform: `scale(${1 - t * 0.4})`, transformOrigin: "50% 0%", padding: "0 40px" }}>
        <div style={{ display: "flex", justifyContent: "center", marginBottom: 30 }}>
          <TagChip color={ACCENT}>{beat.tag}</TagChip>
        </div>
        {beat.titleLines.map((ln, i) => (
          <div key={i} style={{ fontFamily: FONT, fontWeight: 900, fontSize: ln.size, color: toneOf(ln.c), lineHeight: 1.02, marginTop: i === 0 ? 0 : 4, transform: `translateY(${settle(i * 3) * 16}px)`, textShadow: "0 6px 30px rgba(0,0,0,0.5)" }}>{ln.t}</div>
        ))}
        {beat.sub && <div style={{ fontFamily: FONT, fontWeight: 900, fontSize: 48, color: SECOND, marginTop: 12, textShadow: "0 6px 30px rgba(0,0,0,0.5)" }}>{beat.sub}</div>}
      </div>
      <div style={{ position: "absolute", top: 580, width: "100%", display: "flex", flexDirection: "column", gap: 24, alignItems: "center", padding: "0 40px" }}>
        {beat.chips.map((cp, i) => (
          <HookChip key={i} delay={HOOK_CUE[i] ?? HOOK_CUE[HOOK_CUE.length - 1] + (i - 2) * 20} color={i === beat.chips.length - 1 ? ACCENT : SECOND}>{cp}</HookChip>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ===== POINT — chip TRẢI ĐỀU theo độ dài cảnh (chống đứng hình khi lời đọc dài) ===== */
export const NPoint: React.FC<{ beat: Extract<Beat, { kind: "point" }>; dur: number }> = ({ beat, dur }) => {
  const f = useCurrentFrame();
  const n = beat.chips.length;
  const lastDelay = Math.max(60, Math.round(dur * 0.62)); // chip đầu ~frame 22, chip cuối ~62% cảnh
  const delayAt = (i: number) => (n <= 1 ? 24 : Math.round(22 + (lastDelay - 22) * (i / (n - 1))));
  return (
    <Scene dur={dur}>
      <Cam sc={[[0, dur], [1.05, 1.12]]} tx={[[0, dur], [8, -8]]} origin="50% 58%">
        <div style={{ position: "absolute", left: "50%", top: 1000, transform: "translateX(-50%)" }}>
          <CharView who={beat.char?.who ?? "cartoon"} pose={beat.char?.pose} expr={beat.char?.expr} size={1.14} head={Math.sin(f / 8) * 3} />
        </div>
        {beat.side && (
          <Enter delay={30} from={80} style={{ position: "absolute", left: 80, top: 1050 }}>
            <CharView who={beat.side.who} expr={beat.side.expr} />
          </Enter>
        )}
        {beat.bot && (
          <Enter delay={34} from={80} style={{ position: "absolute", right: 90, top: 1040 }}>
            <AiBot expr={beat.bot} size={0.9} />
          </Enter>
        )}
      </Cam>
      <div style={{ position: "absolute", top: 172, width: "100%", textAlign: "center", padding: "0 60px" }}>
        {beat.tag && <PopText delay={2} size={48} color={C.muted} weight={800}>{beat.tag}</PopText>}
        <PopText delay={12} size={62} color={ACCENT} style={{ marginTop: 8 }}>{beat.title}</PopText>
        {beat.sub && <PopText delay={20} size={44} color={C.white} weight={800} style={{ marginTop: 8 }}>{beat.sub}</PopText>}
      </div>
      <div style={{ position: "absolute", top: 470, width: "100%", display: "flex", flexDirection: "column", gap: 22, alignItems: "center", padding: "0 40px" }}>
        {beat.chips.map((cp, i) => {
          const col = i % 2 === 0 ? SECOND : ACCENT;
          return (
            <Chip key={i} delay={delayAt(i)} color={col} size={40}>
              <Icon name="check" size={42} color={col} /> {cp}
            </Chip>
          );
        })}
      </div>
    </Scene>
  );
};

/* ===== CTA ===== */
export const NCta: React.FC<{ beat: Extract<Beat, { kind: "cta" }>; dur: number }> = ({ beat, dur }) => {
  const f = useCurrentFrame();
  const pulse = 1 + Math.sin(f / 6) * 0.035;
  const btnO = interpolate(f, [16, 28], [0, 1], cl);
  return (
    <Scene dur={dur}>
      <Cam sc={[[0, dur], [1.06, 1]]}>
        <div style={{ position: "absolute", left: "50%", top: 1060, transform: "translateX(-94%)" }}>
          <CartoonChar pose="cheer" expr="excited" size={0.92} />
        </div>
        <div style={{ position: "absolute", left: "50%", top: 1085, transform: "translateX(14%)" }}>
          <AiBot expr="happy" size={0.82} />
        </div>
      </Cam>
      <div style={{ position: "absolute", top: 200, width: "100%", textAlign: "center" }}>
        <PopText delay={2} size={52} color={C.muted} weight={800}>{beat.topA}</PopText>
        <PopText delay={12} size={58} color={C.white} style={{ marginTop: 8 }}>{beat.topB}</PopText>
      </div>
      <div style={{ position: "absolute", top: 520, width: "100%", display: "flex", justifyContent: "center" }}>
        <div style={{ opacity: btnO, transform: `scale(${pulse})`, background: `linear-gradient(90deg, ${SECOND}, ${ACCENT})`, color: C.ink, fontFamily: FONT, fontWeight: 900, fontSize: 52, padding: "30px 54px", borderRadius: 24, boxShadow: `0 14px 50px ${SECOND}66`, display: "flex", alignItems: "center", gap: 16 }}>
          {beat.btn}
          <span style={{ transform: `translateX(${Math.sin(f / 7) * 8}px)`, display: "inline-flex" }}><Icon name="arrow" size={50} color={C.ink} sw={9} /></span>
        </div>
      </div>
      <div style={{ position: "absolute", bottom: 150, width: "100%", textAlign: "center" }}>
        <PopText delay={50} size={60} color={ACCENT} weight={900}>{beat.label}</PopText>
        <PopText delay={56} size={34} color={C.muted} weight={600} style={{ marginTop: 6 }}>{beat.sub}</PopText>
      </div>
    </Scene>
  );
};
