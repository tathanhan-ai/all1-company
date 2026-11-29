import React from "react";
import {
  AbsoluteFill,
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  Easing,
  spring,
} from "remotion";

/* ============ THEME (tươi, tương phản cao, trẻ trung) ============ */
export const C = {
  bg0: "#070B14",
  bg1: "#10243A",
  teal: "#22E0C8",
  tealDeep: "#0FA5A0",
  amber: "#FFC83D",
  pink: "#FF4D88",
  violet: "#8B5CFF",
  white: "#FFFFFF",
  muted: "#9FB6CC",
  red: "#FF5D6C",
  ink: "#070B14",
};
export const FONT = '"Be Vietnam Pro","Montserrat","Segoe UI",Arial,sans-serif';
const EASE = Easing.bezier(0.16, 1, 0.3, 1);

export const ease = (frame: number, a: [number, number], b: [number, number]) =>
  interpolate(frame, a, b, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASE });

export const sceneOpacity = (frame: number, dur: number, fin = 7, fout = 7) =>
  interpolate(frame, [0, fin, dur - fout, dur], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

/* ============ BACKGROUND ============ */
export const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const t = frame / 30;
  const b1x = width * 0.3 + Math.sin(t * 0.5) * 120;
  const b1y = height * 0.25 + Math.cos(t * 0.4) * 120;
  const b2x = width * 0.7 + Math.cos(t * 0.45) * 140;
  const b2y = height * 0.78 + Math.sin(t * 0.5) * 140;
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg0 }}>
      <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 0%, ${C.bg1} 0%, ${C.bg0} 60%)` }} />
      <div style={{ position: "absolute", left: b1x, top: b1y, width: 520, height: 520, borderRadius: "50%", transform: "translate(-50%,-50%)", background: `radial-gradient(circle, ${C.tealDeep}66 0%, transparent 70%)`, filter: "blur(20px)" }} />
      <div style={{ position: "absolute", left: b2x, top: b2y, width: 560, height: 560, borderRadius: "50%", transform: "translate(-50%,-50%)", background: `radial-gradient(circle, ${C.pink}33 0%, transparent 70%)`, filter: "blur(24px)" }} />
      <div style={{ position: "absolute", left: width * 0.85 + Math.sin(t * 0.6) * 100, top: height * 0.18 + Math.cos(t * 0.55) * 100, width: 360, height: 360, borderRadius: "50%", transform: "translate(-50%,-50%)", background: `radial-gradient(circle, ${C.violet}33 0%, transparent 70%)`, filter: "blur(22px)" }} />
      <AbsoluteFill style={{ opacity: 0.06, backgroundImage: "radial-gradient(#ffffff 1.4px, transparent 1.4px)", backgroundSize: "46px 46px" }} />
    </AbsoluteFill>
  );
};

/* ============ STICK FIGURE (toạ độ tường minh) ============
   Khung 220 x 400. Đầu tròn trên; thân dọc; 2 tay tách 2 bên; 2 chân xòe xuống. */
type Pose = "overwhelmed" | "tired" | "confused" | "happy" | "point" | "stand" | "cheer" | "shrug" | "walk" | "hold" | "sit" | "rise";

// hL/hR = bàn tay trái/phải; fL/fR = bàn chân trái/phải; lean = nghiêng người (độ)
const POSES: Record<Pose, { hL: [number, number]; hR: [number, number]; fL: [number, number]; fR: [number, number]; mouth: "smile" | "frown" | "open" | "neutral"; lean: number }> = {
  stand:       { hL: [60, 168],  hR: [160, 168], fL: [76, 360],  fR: [144, 360], mouth: "neutral", lean: 0 },
  overwhelmed: { hL: [46, 64],   hR: [174, 64],  fL: [84, 358],  fR: [136, 358], mouth: "open",    lean: 0 },
  tired:       { hL: [84, 240],  hR: [136, 240], fL: [92, 358],  fR: [128, 358], mouth: "frown",   lean: 10 },
  confused:    { hL: [70, 206],  hR: [128, 66],  fL: [84, 358],  fR: [142, 358], mouth: "frown",   lean: -4 },
  happy:       { hL: [52, 74],   hR: [168, 74],  fL: [78, 358],  fR: [142, 358], mouth: "smile",   lean: 0 },
  cheer:       { hL: [42, 56],   hR: [178, 56],  fL: [70, 360],  fR: [150, 360], mouth: "smile",   lean: 0 },
  shrug:       { hL: [40, 150],  hR: [180, 150], fL: [80, 358],  fR: [140, 358], mouth: "frown",   lean: 0 },
  walk:        { hL: [82, 152],  hR: [142, 176], fL: [70, 360],  fR: [156, 326], mouth: "neutral", lean: 0 },
  hold:        { hL: [78, 204],  hR: [150, 150], fL: [80, 358],  fR: [140, 358], mouth: "neutral", lean: 0 },
  sit:         { hL: [70, 198],  hR: [128, 70],  fL: [52, 250],  fR: [160, 250], mouth: "frown",   lean: 0 },
  rise:        { hL: [78, 198],  hR: [166, 48],  fL: [82, 342],  fR: [142, 358], mouth: "open",    lean: 6 },
  point:       { hL: [78, 206],  hR: [182, 60],  fL: [86, 358],  fR: [134, 358], mouth: "smile",   lean: 0 },
};

export const StickFigure: React.FC<{
  pose: Pose;
  color?: string;
  robot?: boolean;
  size?: number;
  bob?: boolean;
}> = ({ pose, color = C.white, robot = false, size = 1, bob = true }) => {
  const frame = useCurrentFrame();
  const bobY = bob ? Math.sin(frame / 7) * 8 : 0;
  const p = POSES[pose];
  const sw = 11;                 // nét dày, mượt hơn
  const headCx = 110, headCy = 62, headR = 38;   // đầu to/cân hơn
  const shoulder: [number, number] = [110, 120];
  const hip: [number, number] = [110, 250];
  const neckBottom = robot ? headCy + 34 : headCy + headR;
  const BIG = 1.22;              // phóng to ~22%

  return (
    <svg width={220 * size * BIG} height={410 * size * BIG} viewBox="0 0 220 410" style={{ transform: `translateY(${bobY}px)`, overflow: "visible" }}>
      {/* bóng đổ dưới chân cho có chiều sâu */}
      <ellipse cx={110} cy={388} rx={66} ry={12} fill={C.ink} opacity={0.0} />
      <ellipse cx={110} cy={388} rx={64} ry={11} fill="#000000" opacity={0.28} />
      <g style={{ transform: `rotate(${p.lean}deg)`, transformOrigin: "110px 250px" }}
         stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" fill="none">
        {/* đầu */}
        {robot ? (
          <>
            <rect x={headCx - 34} y={headCy - 32} width={68} height={62} rx={15} fill={C.bg1} />
            <line x1={headCx} y1={headCy - 32} x2={headCx} y2={headCy - 50} />
            <circle cx={headCx} cy={headCy - 54} r={5.5} fill={color} stroke="none" />
          </>
        ) : (
          <circle cx={headCx} cy={headCy} r={headR} fill={C.bg1} />
        )}
        {/* mắt */}
        <circle cx={headCx - 13} cy={headCy - 4} r={4.6} fill={color} stroke="none" />
        <circle cx={headCx + 13} cy={headCy - 4} r={4.6} fill={color} stroke="none" />
        {/* miệng */}
        {p.mouth === "smile" && <path d={`M ${headCx - 14} ${headCy + 12} Q ${headCx} ${headCy + 26} ${headCx + 14} ${headCy + 12}`} strokeWidth={5} />}
        {p.mouth === "frown" && <path d={`M ${headCx - 13} ${headCy + 20} Q ${headCx} ${headCy + 9} ${headCx + 13} ${headCy + 20}`} strokeWidth={5} />}
        {p.mouth === "open" && <ellipse cx={headCx} cy={headCy + 15} rx={7.5} ry={8.5} strokeWidth={4} />}
        {p.mouth === "neutral" && <line x1={headCx - 11} y1={headCy + 15} x2={headCx + 11} y2={headCy + 15} strokeWidth={5} />}
        {/* thân */}
        <line x1={110} y1={neckBottom} x2={hip[0]} y2={hip[1]} />
        {/* tay */}
        <line x1={shoulder[0]} y1={shoulder[1]} x2={p.hL[0]} y2={p.hL[1]} />
        <line x1={shoulder[0]} y1={shoulder[1]} x2={p.hR[0]} y2={p.hR[1]} />
        {/* chân */}
        <line x1={hip[0]} y1={hip[1]} x2={p.fL[0]} y2={p.fL[1]} />
        <line x1={hip[0]} y1={hip[1]} x2={p.fR[0]} y2={p.fR[1]} />
        {/* bàn tay/chân chấm tròn cho mượt */}
        <circle cx={p.hL[0]} cy={p.hL[1]} r={2} fill={color} stroke="none" />
        <circle cx={p.hR[0]} cy={p.hR[1]} r={2} fill={color} stroke="none" />
      </g>
    </svg>
  );
};

/* ============ KINETIC TEXT (spring pop) ============ */
export const PopText: React.FC<{
  children: React.ReactNode; delay?: number; size?: number; color?: string;
  weight?: number; letterSpacing?: number; style?: React.CSSProperties;
}> = ({ children, delay = 0, size = 96, color = C.white, weight = 900, letterSpacing = 0, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = frame - delay;
  const o = interpolate(f, [0, 5], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s = spring({ frame: f, fps, config: { damping: 9, mass: 0.6, stiffness: 150 } });
  const sc = 0.55 + s * 0.45;
  const ty = interpolate(f, [0, 12], [40, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASE });
  return (
    <div style={{ fontFamily: FONT, fontWeight: weight, fontSize: size, color, letterSpacing, lineHeight: 1.04, textAlign: "center", opacity: o, transform: `translateY(${ty}px) scale(${sc})`, textShadow: "0 6px 34px rgba(0,0,0,0.5)", ...style }}>
      {children}
    </div>
  );
};

export const Chip: React.FC<{
  children: React.ReactNode; delay?: number; color?: string; bg?: string; size?: number;
}> = ({ children, delay = 0, color = C.white, bg = "#ffffff14", size = 36 }) => {
  const frame = useCurrentFrame();
  const f = frame - delay;
  const o = interpolate(f, [0, 6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ty = interpolate(f, [0, 9], [18, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASE });
  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: 12, padding: "16px 26px", borderRadius: 999, background: bg, border: `2px solid ${color}55`, color, fontFamily: FONT, fontWeight: 700, fontSize: size, opacity: o, transform: `translateY(${ty}px)`, backdropFilter: "blur(2px)" }}>
      {children}
    </div>
  );
};

export const AICard: React.FC<{ icon: string; label: string; delay: number }> = ({ icon, label, delay }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = frame - delay;
  const o = interpolate(f, [0, 6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s = spring({ frame: f, fps, config: { damping: 10, mass: 0.6, stiffness: 160 } });
  const sc = 0.5 + s * 0.5;
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 12, width: 280, height: 220, borderRadius: 28, background: "#ffffff10", border: `2px solid ${C.teal}66`, boxShadow: `0 10px 40px #0008, inset 0 0 30px ${C.tealDeep}22`, opacity: o, transform: `scale(${sc})` }}>
      <div style={{ fontSize: 76, lineHeight: 1 }}>{icon}</div>
      <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 33, color: C.white, textAlign: "center", padding: "0 10px" }}>{label}</div>
    </div>
  );
};
