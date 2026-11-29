import React from "react";
import { AbsoluteFill, Sequence, Audio, staticFile, useCurrentFrame, interpolate } from "remotion";
import { Background, C, FONT, planSfx } from "../cast";
import { SCENE_IDS, DURS, STARTS, TOTAL } from "./config";
import { NHero, NPoint, NCta } from "./scenes";
import { SCRIPT, META } from "./script";
import { CAPTIONS } from "./captions";

// Thư mục asset của comp này trong public/ (khớp TARGET trong scripts/gen_voice.py).
const DIR = "explainer";
const ACCENT = META.accent === "teal" ? C.teal : C.amber;

const Sfx: React.FC<{ from: number; file: string; vol: number; dur?: number }> = ({ from, file, vol, dur = 24 }) => (
  <Sequence from={Math.max(0, Math.round(from))} durationInFrames={dur} layout="none">
    <Audio src={staticFile(`sfx/${file}.mp3`)} volume={vol} />
  </Sequence>
);

/* Thanh nhận diện kênh trên cùng. */
const TopBar: React.FC = () => {
  const f = useCurrentFrame();
  const blink = 0.5 + 0.5 * Math.sin(f / 6);
  return (
    <div style={{ position: "absolute", top: 46, left: 40, right: 40, display: "flex", alignItems: "center" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14, padding: "12px 22px", borderRadius: 14, background: "#ffffff10", border: `2px solid ${ACCENT}66` }}>
        <span style={{ width: 14, height: 14, borderRadius: "50%", background: C.red, opacity: blink, boxShadow: `0 0 14px ${C.red}` }} />
        <span style={{ fontFamily: FONT, fontWeight: 900, fontSize: 40, color: ACCENT, letterSpacing: 1 }}>{META.label}</span>
      </div>
    </div>
  );
};

/* Caption karaoke bám giọng: từ đang đọc = màu nhấn + phóng to, đã đọc = trắng, chưa đọc = mờ.
   bottom 430px ≈ 22% đáy = VÙNG AN TOÀN (Reels/TikTok không che). Đừng hạ sát đáy. */
const Captions: React.FC = () => {
  const f = useCurrentFrame();
  let si = 0;
  for (let i = 0; i < STARTS.length; i++) if (f >= STARTS[i]) si = i;
  const id = SCENE_IDS[si];
  if (id === "cta") return null;
  const tScene = (f - STARTS[si]) / 30;
  const lines = CAPTIONS[id] ?? [];
  const line = lines.find((l) => tScene >= l.t0 && tScene < l.t1) ?? (tScene < (lines[0]?.t0 ?? 99) ? lines[0] : undefined);
  if (!line) return null;
  const appear = interpolate(tScene - line.t0, [0, 0.18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", bottom: 430, left: 0, right: 0, display: "flex", justifyContent: "center", padding: "0 56px" }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "center", columnGap: 16, rowGap: 6, maxWidth: 980, background: "#070b14e0", border: `1px solid ${ACCENT}33`, borderRadius: 20, padding: "20px 32px", opacity: appear, transform: `translateY(${(1 - appear) * 16}px)` }}>
        {line.words.map((w, i) => {
          const active = tScene >= w.t && tScene < w.t + w.d;
          const past = tScene >= w.t + w.d;
          return (
            <span key={i} style={{ fontFamily: FONT, fontWeight: 900, fontSize: 52, lineHeight: 1.1, color: active ? ACCENT : past ? C.white : C.muted, transform: active ? "scale(1.08)" : "scale(1)", display: "inline-block", textShadow: active ? `0 4px 22px ${ACCENT}55` : "0 3px 14px rgba(0,0,0,0.6)" }}>
              {w.w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

const Progress: React.FC = () => {
  const f = useCurrentFrame();
  const w = interpolate(f, [0, TOTAL], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 8, background: "#ffffff14" }}>
      <div style={{ height: "100%", width: `${w}%`, background: `linear-gradient(90deg, ${C.teal}, ${C.amber})` }} />
    </div>
  );
};

export const Explainer: React.FC = () => {
  const scenes = SCRIPT.map((beat, i) => {
    const dur = DURS[i];
    let body: React.ReactNode;
    if (beat.kind === "hero") body = <NHero beat={beat} dur={dur} />;
    else if (beat.kind === "cta") body = <NCta beat={beat} dur={dur} />;
    else body = <NPoint beat={beat} dur={dur} />;
    return (
      <Sequence key={beat.id} from={STARTS[i]} durationInFrames={dur} name={beat.id}>
        {body}
        <Audio src={staticFile(`${DIR}/voiceover/${beat.id}.mp3`)} volume={1} />
      </Sequence>
    );
  });

  // SFX tự khớp giọng. Điểm nhấn riêng → truyền overrides: [{ key, from, file, vol, dur }]
  const sfx = planSfx(SCENE_IDS, STARTS, CAPTIONS).map((c) => (
    <Sfx key={c.key} from={c.from} file={c.file} vol={c.vol} dur={c.dur} />
  ));

  return (
    <AbsoluteFill style={{ backgroundColor: C.bg0 }}>
      <Background />
      {scenes}
      <Captions />
      <TopBar />
      <Progress />
      <Audio src={staticFile("bgm.mp3")} volume={0.14} loop />
      {sfx}
    </AbsoluteFill>
  );
};
