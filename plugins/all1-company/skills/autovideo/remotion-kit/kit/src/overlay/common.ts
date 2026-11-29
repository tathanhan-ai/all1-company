// Phần dùng chung của các composition LỚP CHỮ NỀN TRONG SUỐT (Subtitles, KeywordCards, EndCard, LogoBug, OverlayAll)
// và Montage. Không chứa chữ/nhãn/logo cụ thể nào: mọi nội dung đến từ JSON.
import {useEffect, useState} from "react";
import {cancelRender, continueRender, delayRender, staticFile} from "remotion";
import type {CalculateMetadataFunction} from "remotion";
import * as BeVietnamPro from "@remotion/google-fonts/BeVietnamPro";
import * as Montserrat from "@remotion/google-fonts/Montserrat";
import * as Roboto from "@remotion/google-fonts/Roboto";
import * as Nunito from "@remotion/google-fonts/Nunito";
import * as Oswald from "@remotion/google-fonts/Oswald";
import * as Lexend from "@remotion/google-fonts/Lexend";
import * as Anton from "@remotion/google-fonts/Anton";

/* ---------- 4 trường nền: LUÔN khai báo trong JSON, khớp video gốc ---------- */
export type Meta = {
  fps: number;          // phải bằng fps của video gốc (đọc bằng ffprobe), nếu không chữ sẽ lệch dần
  width: number;        // khớp video gốc
  height: number;
  durationSec?: number; // bỏ trống thì tính theo phần tử cuối cùng + đuôi ngắn
};

/** Đơn vị kích cỡ: mọi `size`/độ dày viền trong JSON tính theo khung có CẠNH NGẮN = 1080 px,
 *  rồi tự co theo độ phân giải thật (720×1280 → ×0.667). */
export const unit = (w: number, h: number) => Math.min(w, h) / 1080;
export const isPortrait = (w: number, h: number) => h > w;

export const CL = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

/* ---------- Mốc từ ---------- */
export type WordIn = {w?: string; word?: string; t?: number; start?: number; d?: number; end?: number};
export type Word = {w: string; t: number; d: number}; // t, d tính bằng giây từ đầu video

/** Nhận cả dạng {w,t,d} (kit) lẫn {word,start,end} (đầu ra của whisper/faster-whisper). */
export function normWords(raw: WordIn[] | undefined): Word[] {
  const tmp = (raw ?? [])
    .map((r) => {
      const t = Number(r.t ?? r.start ?? 0);
      const d = r.d !== undefined ? Number(r.d) : r.end !== undefined ? Number(r.end) - t : undefined;
      return {w: String(r.w ?? r.word ?? "").trim(), t, d};
    })
    .filter((x) => x.w.length > 0 && isFinite(x.t))
    .sort((a, b) => a.t - b.t);
  return tmp.map((x, i) => {
    const next = tmp[i + 1];
    let d = x.d;
    if (d === undefined || !isFinite(d) || d <= 0) d = next ? Math.min(0.6, Math.max(0.08, next.t - x.t)) : 0.4;
    return {w: x.w, t: x.t, d};
  });
}

/* ---------- Font ---------- */
const GOOGLE: Record<string, any> = {
  "Be Vietnam Pro": BeVietnamPro,
  Montserrat,
  Roboto,
  Nunito,
  Oswald,
  Lexend,
  Anton,
};
export const GOOGLE_FONT_NAMES = Object.keys(GOOGLE);

/** Nạp font theo tên (Google Fonts, subset latin+vietnamese) hoặc từ file trong public/ (`fontFile`).
 *  Trả về chuỗi font-family dùng cho CSS. Font không có trong danh sách và không có `fontFile` thì coi là font hệ thống. */
export function useFont(family: string, weight: number, fontFile?: string): string {
  const [handle] = useState(() => (fontFile ? delayRender("nap-font-" + fontFile) : null));
  useEffect(() => {
    if (!fontFile || handle === null) return;
    const fam = family || "AutovideoFont";
    const face = new FontFace(fam, `url(${staticFile(fontFile)})`, {weight: String(weight)});
    face
      .load()
      .then((f) => {
        (document.fonts as any).add(f);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [family, weight, fontFile, handle]);

  if (fontFile) return `"${family || "AutovideoFont"}", "Be Vietnam Pro", sans-serif`;
  const mod = GOOGLE[family];
  if (!mod) return `"${family}", "Be Vietnam Pro", sans-serif`;
  const avail = Object.keys(mod.getInfo().fonts.normal).map(Number);
  const w = avail.reduce((best, x) => (Math.abs(x - weight) < Math.abs(best - weight) ? x : best), avail[0]);
  const {fontFamily} = mod.loadFont("normal", {weights: [String(w)], subsets: ["latin", "vietnamese"]});
  return `${fontFamily}, "Be Vietnam Pro", sans-serif`;
}

/* ---------- Thời lượng composition tính từ dữ liệu ---------- */
export const metaFromProps =
  <P extends Meta>(endOf: (p: P) => number, tail = 0.5): CalculateMetadataFunction<P> =>
  ({props}) => {
    const sec = props.durationSec && props.durationSec > 0 ? props.durationSec : endOf(props) + tail;
    return {
      durationInFrames: Math.max(1, Math.ceil(sec * props.fps)),
      fps: props.fps,
      width: props.width,
      height: props.height,
    };
  };

/* ---------- Hình học dùng cho vùng cấm ---------- */
export type Rect = {x0: number; y0: number; x1: number; y1: number};
export const overlaps = (a: Rect, b: Rect) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

/** "#RRGGBB" + độ đục -> "rgba(r,g,b,a)". Chuỗi không phải hex thì trả nguyên (bỏ qua độ đục). */
export const hexA = (hex: string, a: number) => {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return hex;
  const n = parseInt(m[1], 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};
