// PHỤ ĐỀ NGẮN MỘT DÒNG, nền trong suốt. Dữ liệu = mốc từ (word timestamps) từ JSON.
// - Mỗi dòng ≤ maxWords từ (mặc định 4), ngắt thêm ở khoảng lặng và dấu câu.
// - Từ đang nói: đổi màu nhấn + to nhẹ. Từ đã/chưa nói giữ màu thường.
// - Không ghi cứng font/màu/vị trí: tất cả là tham số (style, layout).
// Render ra PNG có alpha:  npx remotion render src/index.ts Subtitles out/sub --sequence --image-format=png --props=<file.json>
import React, {useMemo} from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {CL, Meta, Word, WordIn, normWords, unit, useFont} from "./common";

export type SubtitleStyle = {
  font: string;            // tên font trong GOOGLE_FONT_NAMES, hoặc tên tự đặt nếu có fontFile
  fontFile: string;        // (tùy chọn) font riêng đặt trong public/, ví dụ "fonts/ten-font.ttf"
  weight: number;
  size: number;            // px, tính theo khung cạnh ngắn 1080
  uppercase: boolean;
  letterSpacing: number;   // px
  color: string;           // màu chữ thường
  activeColor: string;     // màu từ đang nói
  pastColor: string;       // màu từ đã nói ("" = giống color)
  activeScale: number;     // độ phóng của từ đang nói, 1.13 = to hơn 13%
  strokeWidth: number;     // độ dày viền, px
  strokeColor: string;
  shadow: string;          // text-shadow CSS, "none" để tắt
  stripPunct: boolean;     // bỏ dấu , . ; : ở cuối từ khi hiển thị
  box: {color: string; padX: number; padY: number; radius: number} | null; // nền mờ sau dòng chữ (tùy chọn)
};
export type SubtitleLayout = {
  x: number;               // tâm ngang, 0..1 của khung
  y: number;               // tâm dọc, 0..1 của khung (xem bảng vùng an toàn trong references/overlay-workflow.md)
  maxWords: number;        // số từ tối đa mỗi dòng
  maxChars: number;        // số ký tự tối đa mỗi dòng
  breakGap: number;        // khoảng lặng (giây) giữa 2 từ thì ngắt dòng
  breakOnPunct: boolean;   // ngắt dòng sau , . ! ? ; :
  hold: number;            // giữ dòng thêm sau từ cuối (giây)
  maxWidth: number;        // chiều ngang chữ tối đa, 0..1 của khung (quá thì tự co cỡ chữ)
  lead: number;            // từ sáng lên sớm hơn mốc (giây)
};
export type SubtitlesConfig = {
  words: WordIn[];
  style?: Partial<SubtitleStyle>;
  layout?: Partial<SubtitleLayout>;
  hide?: [number, number][]; // các khoảng giây không hiện phụ đề (ví dụ lúc end-card)
};
export type SubtitlesProps = Meta & SubtitlesConfig;

export const DEFAULT_SUB_STYLE: SubtitleStyle = {
  font: "Be Vietnam Pro",
  fontFile: "",
  weight: 800,
  size: 56,
  uppercase: true,
  letterSpacing: 0.5,
  color: "#FFFFFF",
  activeColor: "#FFD83D",
  pastColor: "",
  activeScale: 1.13,
  strokeWidth: 9,
  strokeColor: "rgba(0,0,0,0.88)",
  shadow: "0 4px 12px rgba(0,0,0,0.5)",
  stripPunct: true,
  box: null,
};
export const DEFAULT_SUB_LAYOUT: SubtitleLayout = {
  x: 0.5,
  y: 0.76,
  maxWords: 4,
  maxChars: 26,
  breakGap: 0.35,
  breakOnPunct: true,
  hold: 0.25,
  maxWidth: 0.92,
  lead: 0.02,
};

type Line = {words: Word[]; t0: number; t1: number};

export function groupLines(ws: Word[], L: SubtitleLayout): Line[] {
  const lines: Line[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (!cur.length) return;
    const last = cur[cur.length - 1];
    lines.push({words: cur, t0: cur[0].t, t1: last.t + last.d + L.hold});
    cur = [];
  };
  for (const w of ws) {
    if (cur.length) {
      const prev = cur[cur.length - 1];
      const gap = w.t - (prev.t + prev.d);
      const chars = cur.reduce((a, x) => a + x.w.length + 1, 0) + w.w.length;
      if (cur.length >= L.maxWords || chars > L.maxChars || gap > L.breakGap || (L.breakOnPunct && /[.,!?…;:]$/.test(prev.w))) flush();
    }
    cur.push(w);
  }
  flush();
  // dòng sau bắt đầu thì dòng trước phải tắt (không chồng nhau)
  for (let i = 0; i < lines.length - 1; i++) lines[i].t1 = Math.min(lines[i].t1, lines[i + 1].t0);
  return lines;
}

export const SubtitlesLayer: React.FC<{cfg: SubtitlesConfig}> = ({cfg}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const st: SubtitleStyle = {...DEFAULT_SUB_STYLE, ...cfg.style};
  const L: SubtitleLayout = {...DEFAULT_SUB_LAYOUT, ...cfg.layout};
  const family = useFont(st.font, st.weight, st.fontFile || undefined);
  const lines = useMemo(() => groupLines(normWords(cfg.words), L), [cfg.words, L.maxWords, L.maxChars, L.breakGap, L.breakOnPunct, L.hold]); // eslint-disable-line react-hooks/exhaustive-deps

  const t = frame / fps;
  if ((cfg.hide ?? []).some(([a, b]) => t >= a && t < b)) return null;
  const k = lines.findIndex((l) => t >= l.t0 - 0.03 && t < l.t1);
  if (k < 0) return null;
  const line = lines[k];

  const u = unit(width, height);
  const text = (w: string) => {
    let s = st.stripPunct ? w.replace(/[,.;:]+$/, "") : w;
    if (st.uppercase) s = s.toLocaleUpperCase("vi-VN");
    return s;
  };
  const shown = line.words.map((w) => text(w.w));
  // ước lượng bề ngang để tự co cỡ chữ khi dòng quá dài (một dòng, không xuống hàng)
  const glyph = st.uppercase ? 0.66 : 0.57;
  const chars = shown.reduce((a, s) => a + s.length, 0) + (shown.length - 1) * 0.5;
  const est = chars * st.size * u * glyph * st.activeScale;
  const fit = Math.min(1, (L.maxWidth * width) / Math.max(1, est));
  const size = st.size * u * fit;

  const lf = frame - Math.round(line.t0 * fps);
  const op = Math.min(
    interpolate(lf, [0, 2], [0, 1], CL),
    interpolate(t, [line.t1 - 2 / fps, line.t1], [1, 0], CL),
  );

  const act = (i: number) => {
    const w = line.words[i];
    const nx = line.words[i + 1];
    const s = w.t - L.lead;
    const e = nx ? nx.t - L.lead : w.t + Math.max(w.d, 0.18);
    if (t < s || t >= e) return 0;
    return interpolate(t, [s, s + 0.08], [0, 1], CL);
  };

  return (
    <div
      style={{
        position: "absolute",
        left: L.x * width,
        top: L.y * height,
        transform: "translate(-50%, -50%)",
        opacity: op,
        whiteSpace: "nowrap",
        textAlign: "center",
        fontFamily: family,
        fontWeight: st.weight,
        fontSize: size,
        lineHeight: 1.1,
        letterSpacing: st.letterSpacing * u,
        WebkitTextStroke: st.strokeWidth > 0 ? `${st.strokeWidth * u * fit}px ${st.strokeColor}` : undefined,
        paintOrder: "stroke fill",
        textShadow: st.shadow === "none" ? undefined : st.shadow,
        background: st.box ? st.box.color : undefined,
        padding: st.box ? `${st.box.padY * u}px ${st.box.padX * u}px` : undefined,
        borderRadius: st.box ? st.box.radius * u : undefined,
      }}
    >
      {shown.map((s, i) => {
        const a = act(i);
        const past = t >= line.words[i].t + line.words[i].d && a === 0;
        return (
          <React.Fragment key={i}>
            {i > 0 ? " " : ""}
            <span
              style={{
                display: "inline-block",
                margin: `0 ${6 * u}px`,
                transformOrigin: "50% 85%",
                transform: `scale(${1 + (st.activeScale - 1) * a})`,
                color: a > 0 ? st.activeColor : past && st.pastColor ? st.pastColor : st.color,
              }}
            >
              {s}
            </span>
          </React.Fragment>
        );
      })}
    </div>
  );
};

export const Subtitles: React.FC<SubtitlesProps> = (props) => (
  <AbsoluteFill style={{background: "transparent"}}>
    <SubtitlesLayer cfg={props} />
  </AbsoluteFill>
);

export const subtitlesEnd = (c: SubtitlesConfig) => {
  const ws = normWords(c.words);
  const last = ws[ws.length - 1];
  return last ? last.t + last.d + (c.layout?.hold ?? DEFAULT_SUB_LAYOUT.hold) : 0;
};
