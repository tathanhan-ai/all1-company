// MONTAGE: ghép nhiều clip thành một video, nối bằng chuyển cảnh cut / whip / zoom_blur / flash, tùy chọn khớp nhịp nhạc.
// KHÁC các composition lớp chữ: cái này ra VIDEO (mp4), không phải PNG trong suốt. Chỉ dùng khi cần chuyển cảnh có hiệu ứng;
// ghép thẳng các clip không cần hiệu ứng thì dùng ffmpeg (references/ffmpeg-montage.md) để khỏi re-encode hai lần.
// Dữ liệu từ JSON (public/data/montage.sample.json). Hai cách khai thời điểm:
//   - mỗi clip có `dur` (giây)               -> clip nối tiếp nhau;
//   - mỗi clip có `at` (giây trên timeline)  -> cắt đúng mốc (ví dụ mốc beat); `beat.snap` kéo mốc về beat gần nhất.
// `transition` của clip i = cách RỜI clip i sang clip i+1 (clip cuối bỏ qua).
// Render: npx remotion render src/index.ts Montage out/montage.mp4 --props=<file.json> --color-space=bt709
import React from "react";
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, getRemotionEnvironment, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {CL, Meta} from "./common";

export type Transition = "cut" | "whip" | "zoom_blur" | "flash";
export type MontageClip = {
  src: string;              // đường dẫn trong public/
  dur?: number;             // giây (chế độ nối tiếp)
  at?: number;              // giây trên timeline (chế độ mốc)
  transition?: Transition;  // mặc định "cut"
  trimStart?: number;       // giây bỏ ở đầu clip nguồn
  rate?: number;            // tốc độ phát (1.2 = nhanh 1.2 lần)
  zoom?: number;            // độ phồng chậm riêng cho clip này (ghi đè slowZoom)
  fit?: "cover" | "contain";
};
export type MontageConfig = {
  clips: MontageClip[];
  transitionSec?: number;   // độ dài whip/zoom_blur, mặc định 0.3
  flashSec?: number;        // độ dài chớp trắng, mặc định 0.2
  slowZoom?: number;        // phồng nhẹ mỗi clip để có chuyển động, mặc định 0.04
  keepClipAudio?: boolean;  // mặc định false: tắt tiếng clip
  music?: {src: string; volume?: number; start?: number} | null;
  beat?: {bpm: number; firstBeat: number; punch?: number; punchFrom?: number; snap?: boolean; snapEvery?: number} | null;
  flashes?: number[];       // các giây chớp trắng (ví dụ lúc drop nhạc)
  transitionSfx?: Partial<Record<Transition, string>>; // tiếng đặt ở mỗi chuyển cảnh: tên file trong public/sfx không đuôi, ví dụ {"whip":"whoosh"}
  sfxVolume?: number;       // mặc định 0.3
  background?: string;
};
export type MontageProps = Meta & MontageConfig;

const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

export function planMontage(cfg: MontageConfig, fps: number, durationSec?: number) {
  const tsec = cfg.transitionSec ?? 0.3;
  const ovOf = (tr: Transition | undefined) => (!tr || tr === "cut" ? 0 : tr === "flash" ? Math.round((cfg.flashSec ?? 0.2) * fps) : Math.round(tsec * fps));
  const clips = cfg.clips;
  const byAt = clips.some((c) => c.at !== undefined);

  // 1) mốc bắt đầu danh nghĩa của từng clip (frame)
  let S: number[] = [];
  if (byAt) S = clips.map((c, i) => (i === 0 ? 0 : Math.round((c.at ?? 0) * fps)));
  else {
    let cur = 0;
    clips.forEach((c) => {
      S.push(cur);
      cur += Math.round((c.dur ?? 3) * fps);
    });
  }
  // 2) khớp beat (tùy chọn)
  const b = cfg.beat;
  if (b?.snap) {
    const grid = (60 / b.bpm) * (b.snapEvery ?? 1);
    S = S.map((f, i) => {
      if (i === 0) return 0;
      const t = f / fps;
      return Math.round((b.firstBeat + Math.round((t - b.firstBeat) / grid) * grid) * fps);
    });
  }
  for (let i = 1; i < S.length; i++) S[i] = Math.max(S[i], S[i - 1] + 3); // mỗi clip dài ít nhất 3 frame

  // 3) độ dài danh nghĩa + phần chồng chuyển cảnh
  const lastDur = byAt
    ? Math.max(3, Math.round((durationSec ?? (clips[clips.length - 1]?.at ?? 0) + (clips[clips.length - 1]?.dur ?? 3)) * fps) - (S[S.length - 1] ?? 0))
    : Math.round((clips[clips.length - 1]?.dur ?? 3) * fps);
  const items = clips.map((spec, i) => {
    const nominal = i < clips.length - 1 ? S[i + 1] - S[i] : lastDur;
    const ovOut = i < clips.length - 1 ? ovOf(spec.transition) : 0;
    const ovIn = i === 0 ? 0 : ovOf(clips[i - 1].transition);
    return {spec, from: S[i], dur: nominal + ovOut, ovIn, ovOut, inKind: i === 0 ? undefined : clips[i - 1].transition};
  });
  const total = items.length ? items[items.length - 1].from + items[items.length - 1].dur : fps;
  return {items, total};
}

const ClipLayer: React.FC<{
  spec: MontageClip; dur: number; ovIn: number; ovOut: number; inKind?: Transition; keepAudio: boolean; slowZoom: number; bg: string;
}> = ({spec, dur, ovIn, ovOut, inKind, keepAudio, slowZoom, bg}) => {
  const f = useCurrentFrame();
  const {fps, width: W} = useVideoConfig();
  let tx = 0;
  let scale = 1 + (spec.zoom ?? slowZoom) * (f / Math.max(1, dur));
  let blur = 0;
  let opacity = 1;
  if (inKind && ovIn > 0 && f < ovIn) {
    const p = ease(f / ovIn);
    if (inKind === "whip") {
      tx = (1 - p) * W;
      blur = (1 - p) * 40;
    } else if (inKind === "zoom_blur") {
      scale *= 1 + (1 - p) * 0.7;
      blur = (1 - p) * 28;
      opacity = p;
    } else if (inKind === "flash") opacity = p >= 0.5 ? 1 : 0;
  }
  if (ovOut > 0 && f >= dur - ovOut) {
    const p = ease((f - (dur - ovOut)) / ovOut);
    if (spec.transition === "whip") {
      tx = -p * W;
      blur = Math.max(blur, p * 40);
    } else if (spec.transition === "zoom_blur") {
      scale *= 1 + p * 0.5;
      blur = Math.max(blur, p * 20);
    } else if (spec.transition === "flash") opacity = p < 0.5 ? 1 : 0;
  }
  const src = /^https?:\/\//.test(spec.src) ? spec.src : staticFile(spec.src);
  return (
    <AbsoluteFill style={{opacity, transform: `translateX(${tx}px) scale(${scale})`, filter: blur > 0.5 ? `blur(${blur}px)` : undefined, background: bg}}>
      <OffthreadVideo
        src={src}
        trimBefore={Math.round((spec.trimStart ?? 0) * fps)}
        playbackRate={spec.rate ?? 1}
        muted={!keepAudio}
        style={{width: "100%", height: "100%", objectFit: spec.fit ?? "cover"}}
      />
    </AbsoluteFill>
  );
};

const FlashLayer: React.FC<{ov: number}> = ({ov}) => {
  const f = useCurrentFrame();
  const p = Math.min(1, Math.max(0, f / Math.max(1, ov)));
  return <AbsoluteFill style={{background: "#fff", opacity: Math.sin(Math.PI * p) * 0.95}} />;
};

const FlashAt: React.FC<{at: number}> = ({at}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const d = f / fps - at;
  const o = d < 0 || d > 0.35 ? 0 : (d < 0.04 ? d / 0.04 : Math.exp(-(d - 0.04) * 9)) * 0.85;
  return o > 0.001 ? <AbsoluteFill style={{background: "#fff", opacity: o}} /> : null;
};

export const Montage: React.FC<MontageProps> = (props) => {
  const {fps, durationInFrames} = useVideoConfig();
  const frame = useCurrentFrame();
  const {items, total} = planMontage(props, fps, props.durationSec);
  const bg = props.background ?? "#000";
  let pulse = 1;
  if (props.beat) {
    const t = frame / fps;
    const period = 60 / props.beat.bpm;
    if (t >= (props.beat.punchFrom ?? 0)) {
      const ph = ((((t - props.beat.firstBeat) % period) + period) % period) / period;
      pulse = 1 + (props.beat.punch ?? 0.012) * (0.5 + 0.5 * Math.cos(2 * Math.PI * ph)); // nhấp mượt, không xung gắt
    }
  }
  if (!items.length) {
    return (
      <AbsoluteFill style={{background: bg, alignItems: "center", justifyContent: "center", color: "#fff", fontFamily: "sans-serif", fontSize: 34, textAlign: "center", padding: 60}}>
        {getRemotionEnvironment().isStudio ? "Montage trong: them clips vao JSON (xem public/data/montage.sample.json)" : null}
      </AbsoluteFill>
    );
  }
  const m = props.music;
  return (
    <AbsoluteFill style={{background: bg}}>
      <AbsoluteFill style={{transform: `scale(${pulse})`}}>
        {items.map((it, i) => (
          <Sequence key={i} from={it.from} durationInFrames={it.dur}>
            <ClipLayer spec={it.spec} dur={it.dur} ovIn={it.ovIn} ovOut={it.ovOut} inKind={it.inKind} keepAudio={props.keepClipAudio ?? false} slowZoom={props.slowZoom ?? 0.04} bg={bg} />
          </Sequence>
        ))}
      </AbsoluteFill>
      {(props.flashes ?? []).map((s, i) => (
        <FlashAt key={"ff" + i} at={s} />
      ))}
      {items.map((it, i) =>
        it.inKind === "flash" && it.ovIn > 0 ? (
          <Sequence key={"fl" + i} from={it.from} durationInFrames={it.ovIn}>
            <FlashLayer ov={it.ovIn} />
          </Sequence>
        ) : null,
      )}
      {items.map((it, i) => {
        const name = it.inKind && it.inKind !== "cut" ? props.transitionSfx?.[it.inKind] : undefined;
        return name ? (
          <Sequence key={"sf" + i} from={Math.max(0, it.from - 2)} durationInFrames={Math.round(fps * 1.2)} layout="none">
            <Audio src={staticFile(`sfx/${name}.mp3`)} volume={props.sfxVolume ?? 0.3} />
          </Sequence>
        ) : null;
      })}
      {m ? (
        <Audio
          src={staticFile(m.src)}
          trimBefore={Math.round((m.start ?? 0) * fps)}
          volume={(fr) => (m.volume ?? 1) * interpolate(fr, [0, 4], [0, 1], CL) * interpolate(fr, [durationInFrames - fps, durationInFrames], [1, 0], CL)}
        />
      ) : null}
    </AbsoluteFill>
  );
};

export const montageEnd = (c: MontageConfig, fps: number, durationSec?: number) => planMontage(c, fps, durationSec).total / fps;
