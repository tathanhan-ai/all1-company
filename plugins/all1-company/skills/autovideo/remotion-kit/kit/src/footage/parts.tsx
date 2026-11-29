// Bộ phận RÁP FOOTAGE (clip quay màn hình / clip ngang 16:9) vào khung dọc 9:16.
// Chuẩn bị clip: cắt sẵn bằng ffmpeg vào public/<comp>/*.mp4 (-an, 30fps) rồi dùng <Shot>.
import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, interpolate, spring, useVideoConfig } from "remotion";
import { FONT } from "../cast";
import { FPS } from "../timeline";
import type { CapLine } from "../timeline";

export const FC = { bg: "#070A0F", cyan: "#3BE3FF", gold: "#FFC83D", ink: "#FFFFFF", red: "#FF5D6C", dim: "#7C8A99" };

/* Nền tối + lưới chấm mờ */
export const Grid: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: FC.bg, backgroundImage: `radial-gradient(${FC.cyan}14 1.5px, transparent 1.6px)`, backgroundSize: "46px 46px" }} />
);

export const Vignette: React.FC<{ strength?: number }> = ({ strength = 0.75 }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 45%, transparent 32%, rgba(0,0,0,${strength}) 100%)` }} />
);

/* Khung footage. `fx/fy` = điểm trong ảnh NGUỒN muốn đưa vào GIỮA khung; zoom=1 → bề ngang nguồn vừa khung.
   Ken Burns: zoomTo/fxTo/fyTo nội suy trong `dur` frame. Clip nguồn ngắn hơn cảnh → hạ `rate` (vd 0.83), đừng loop. */
export const Shot: React.FC<{
  src: string; cardW: number; cardH: number;
  fx: number; fy: number; zoom: number;
  zoomTo?: number; fxTo?: number; fyTo?: number;
  srcW?: number; srcH?: number;
  rate?: number; opacity?: number; blur?: number; dur?: number;
  children?: React.ReactNode;
}> = ({ src, cardW, cardH, fx, fy, zoom, zoomTo, fxTo, fyTo, srcW = 1920, srcH = 1080, rate = 1, opacity = 1, blur = 0, dur = 300, children }) => {
  const f = useCurrentFrame();
  const { width } = useVideoConfig();
  const p = interpolate(f, [0, dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const z = zoom + ((zoomTo ?? zoom) - zoom) * p;
  const cx = fx + ((fxTo ?? fx) - fx) * p;
  const cy = fy + ((fyTo ?? fy) - fy) * p;
  const scale = (cardW / srcW) * z;
  return (
    <div style={{ position: "absolute", width: cardW, height: cardH, overflow: "hidden", left: (width - cardW) / 2 }}>
      <div style={{ position: "absolute", inset: 0, opacity, filter: blur ? `blur(${blur}px)` : undefined }}>
        <OffthreadVideo src={staticFile(src)} muted playbackRate={rate}
          style={{ position: "absolute", width: srcW * scale, height: srcH * scale, left: cardW / 2 - cx * scale, top: cardH / 2 - cy * scale }} />
      </div>
      {children}
    </div>
  );
};

/** Toạ độ trong ảnh nguồn → toạ độ trong khung Shot (để đặt Ring ĐÚNG chỗ trên UI thật). */
export const toCard = (nx: number, ny: number, cardW: number, cardH: number, fx: number, fy: number, zoom: number, srcW = 1920) => {
  const scale = (cardW / srcW) * zoom;
  return { x: cardW / 2 + (nx - fx) * scale, y: cardH / 2 + (ny - fy) * scale, scale };
};

/* Vòng highlight bám vùng đang thao tác trên footage */
export const Ring: React.FC<{ x: number; y: number; w: number; h: number; from: number; life?: number; color?: string }> = ({ x, y, w, h, from, life = 60, color = FC.cyan }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (f < from || f > from + life) return null;
  const s = spring({ frame: f - from, fps, config: { damping: 16, mass: 0.5 } });
  const o = interpolate(f, [from, from + 6, from + life - 8, from + life], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h, border: `3px solid ${color}`, borderRadius: 16, boxShadow: `0 0 26px ${color}88, inset 0 0 22px ${color}33`, opacity: o, transform: `scale(${0.9 + s * 0.1})` }} />
  );
};

/* Chữ bật TỪNG TỪ đúng mốc giọng: text hiển thị map vào khoảng từ [a..b] của lời đọc.
   wordAt = (i) => wordF(sceneId, i) lấy từ buildTimeline. */
export const PopWords: React.FC<{
  a: number; b: number; text: string; wordAt: (i: number) => number;
  size: number; color?: string; weight?: number; glow?: boolean; letter?: number;
}> = ({ a, b, text, wordAt, size, color = FC.ink, weight = 800, glow, letter = 0 }) => {
  const f = useCurrentFrame();
  const ws = text.split(" ");
  const n = b - a + 1;
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: `0 ${size * 0.24}px` }}>
      {ws.map((w, i) => {
        const at = wordAt(a + Math.min(n - 1, Math.round((i * n) / ws.length)));
        const t = interpolate(f, [at, at + 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <span key={i} style={{ fontFamily: FONT, fontSize: size, fontWeight: weight, color, letterSpacing: letter, lineHeight: 1.1, opacity: t, display: "inline-block", transform: `scale(${1.2 - 0.2 * t})`, textShadow: glow ? `0 0 34px ${color}aa, 0 0 8px ${color}66` : undefined }}>
            {w}
          </span>
        );
      })}
    </div>
  );
};

/* Caption karaoke trong 1 cảnh (đặt trong <Sequence> của cảnh đó). */
export const SceneCaptions: React.FC<{ lines: CapLine[]; bottom?: number; hi?: string }> = ({ lines, bottom = 430, hi = FC.gold }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const ln = lines.find((l) => t >= l.t0 && t <= l.t1) ?? (t < (lines[0]?.t0 ?? 0) ? lines[0] : lines[lines.length - 1]);
  if (!ln) return null;
  return (
    <div style={{ position: "absolute", left: 70, right: 70, bottom, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "6px 14px" }}>
      {ln.words.map((w, i) => {
        const on = t >= w.t && t <= w.t + w.d;
        const done = t > w.t + w.d;
        return (
          <span key={i} style={{ fontFamily: FONT, fontSize: 50, fontWeight: 700, color: on ? hi : done ? FC.ink : "#ffffff66", transform: `scale(${on ? 1.08 : 1})`, display: "inline-block", textShadow: "0 3px 18px rgba(0,0,0,.85)" }}>
            {w.w}
          </span>
        );
      })}
    </div>
  );
};

/* Mũi tên SVG (tránh ký tự → trong text: headless có thể thiếu glyph) */
export const ArrowR: React.FC<{ size?: number; color?: string }> = ({ size = 34, color = FC.red }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={{ flexShrink: 0 }}>
    <path d="M3 12h15M13 6l6 6-6 6" fill="none" stroke={color} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
export const ArrowDown: React.FC<{ size?: number; color?: string }> = ({ size = 70, color = FC.cyan }) => (
  <svg width={size} height={size} viewBox="0 0 24 24">
    <path d="M12 4v14M6 13l6 6 6-6" fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
