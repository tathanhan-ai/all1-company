// THẺ CHỮ HIGHLIGHT KEYWORD, nền trong suốt. Mỗi thẻ: {t,d,text,sub,x,y,ax,size,tilt,hero}.
// - Tọa độ x,y là TỈ LỆ khung (0..1): x = mép trái/phải/tâm tùy `ax`, y = mép trên của thẻ.
// - `zones` = vùng cấm (ví dụ vùng mặt nhân vật theo thời gian). Thẻ nào chạm vùng cấm sẽ tự dạt sang vị trí dự phòng
//   (alt của thẻ, rồi bản đối xứng trái-phải, rồi các ô góc trên). Không còn chỗ trống thì giữ nguyên + báo cảnh báo trong log.
// - `debug: true` vẽ vùng cấm và khung ước lượng của thẻ (chỉ để soi bằng still/Studio, tắt khi render thật).
// Render ra PNG có alpha:  npx remotion render src/index.ts KeywordCards out/cards --sequence --image-format=png --props=<file.json>
import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {CL, Meta, Rect, overlaps, unit, useFont} from "./common";

export type Anchor = "l" | "c" | "r";
export type Slot = {x: number; y: number; ax?: Anchor};
export type Card = {
  t: number;              // giây bắt đầu
  d: number;              // thời lượng (giây)
  text: string;           // "\n" để xuống dòng
  sub?: string;           // dòng phụ (viên thuốc tối bên dưới)
  x: number;              // 0..1
  y: number;              // 0..1 (mép trên thẻ)
  ax?: Anchor;            // neo ngang: l (mặc định) | c | r
  size?: number;          // cỡ chữ riêng của thẻ (px, cạnh ngắn 1080)
  tilt?: number;          // độ nghiêng; mặc định -2 nếu neo trái, +2 nếu neo phải, 0 nếu giữa
  hero?: boolean;         // thẻ chính: thêm viền đậm
  alt?: Slot[];           // vị trí dự phòng ưu tiên khi vị trí gốc chạm vùng cấm
  fixed?: boolean;        // true = không bao giờ tự dạt
};
export type Zone = {x0: number; y0: number; x1: number; y1: number; t0?: number; t1?: number; label?: string};
export type CardStyle = {
  font: string;
  fontFile: string;
  weight: number;
  size: number;           // cỡ chữ mặc định (px, cạnh ngắn 1080)
  uppercase: boolean;
  bg: string;             // nền thẻ chính (màu highlight)
  ink: string;            // màu chữ thẻ chính
  subBg: string;          // nền viên thuốc phụ
  subInk: string;
  border: string;         // màu viền thẻ hero ("" = giống ink)
  shadow: string;         // box-shadow CSS của thẻ chính
};
export type KeywordCardsConfig = {
  items: Card[];
  style?: Partial<CardStyle>;
  zones?: Zone[];
  debug?: boolean;
};
export type KeywordCardsProps = Meta & KeywordCardsConfig;

export const DEFAULT_CARD_STYLE: CardStyle = {
  font: "Be Vietnam Pro",
  fontFile: "",
  weight: 800,
  size: 58,
  uppercase: true,
  bg: "#FFD83D",
  ink: "#1B1814",
  subBg: "rgba(24,20,16,0.82)",
  subInk: "#FFFFFF",
  border: "",
  shadow: "0 10px 28px rgba(0,0,0,0.35), 0 2px 6px rgba(0,0,0,0.25)",
};

/* ---- ước lượng khung của thẻ (đủ để né vùng cấm, không cần chính xác từng pixel) ---- */
const estBox = (c: Card, slot: Required<Slot>, size: number, st: CardStyle, W: number, H: number): Rect => {
  const lines = c.text.split("\n");
  const chars = Math.max(...lines.map((l) => l.length), 1);
  const glyph = st.uppercase ? 0.66 : 0.57;
  const w = chars * size * glyph + size * 0.72;
  const subH = c.sub ? size * 0.58 * 1.1 + size * 0.2 + 10 : 0;
  const subW = c.sub ? c.sub.length * size * 0.58 * 0.6 + size * 0.6 : 0;
  const ww = Math.max(w, subW);
  const h = lines.length * size * 1.08 + size * 0.32 + subH;
  const slack = 1.05; // chừa cho độ nghiêng
  const px = slot.x * W;
  const x0 = slot.ax === "l" ? px : slot.ax === "r" ? px - ww * slack : px - (ww * slack) / 2;
  const y0 = slot.y * H;
  return {x0: x0 / W, y0: y0 / H, x1: (x0 + ww * slack) / W, y1: (y0 + h * slack) / H};
};

const zonesAt = (zones: Zone[], t0: number, t1: number): Rect[] =>
  zones
    .filter((z) => (z.t0 === undefined || z.t0 < t1) && (z.t1 === undefined || z.t1 > t0))
    .map((z) => ({x0: z.x0, y0: z.y0, x1: z.x1, y1: z.y1}));

const mirror = (s: Slot): Required<Slot> => ({x: 1 - s.x, y: s.y, ax: s.ax === "r" ? "l" : s.ax === "c" ? "c" : "r"});
const FALLBACK: Required<Slot>[] = [
  {x: 0.04, y: 0.05, ax: "l"},
  {x: 0.96, y: 0.05, ax: "r"},
  {x: 0.5, y: 0.05, ax: "c"},
  {x: 0.04, y: 0.14, ax: "l"},
  {x: 0.96, y: 0.14, ax: "r"},
];

export type Placed = {slot: Required<Slot>; box: Rect; moved: boolean; blocked: boolean};

export function placeCard(c: Card, st: CardStyle, zones: Zone[], W: number, H: number, u: number): Placed {
  const size = (c.size ?? st.size) * u;
  const own: Required<Slot> = {x: c.x, y: c.y, ax: c.ax ?? "l"};
  const zs = zonesAt(zones, c.t, c.t + c.d);
  const free = (s: Required<Slot>) => {
    const b = estBox(c, s, size, st, W, H);
    const inFrame = b.x0 >= -0.01 && b.x1 <= 1.01 && b.y0 >= -0.01 && b.y1 <= 1.01;
    return {b, ok: inFrame && !zs.some((z) => overlaps(b, z))};
  };
  const first = free(own);
  if (first.ok || c.fixed || !zs.length) return {slot: own, box: first.b, moved: false, blocked: false};
  const cands: Required<Slot>[] = [
    ...(c.alt ?? []).map((s) => ({x: s.x, y: s.y, ax: s.ax ?? "l"}) as Required<Slot>),
    mirror(own),
    ...FALLBACK,
  ];
  for (const s of cands) {
    const r = free(s);
    if (r.ok) return {slot: s, box: r.b, moved: true, blocked: false};
  }
  return {slot: own, box: first.b, moved: false, blocked: true};
}

const CardView: React.FC<{c: Card; p: Placed; st: CardStyle; family: string}> = ({c, p, st, family}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const u = unit(width, height);
  const lf = frame - Math.round(c.t * fps);
  const dur = Math.round(c.d * fps);
  if (lf < 0 || lf > dur) return null;
  const ax = p.slot.ax;
  const pop = spring({frame: lf, fps, config: {damping: 11, stiffness: 190, mass: 0.55}});
  const sweep = interpolate(lf, [0, 8], [0, 100], CL);
  const out = interpolate(lf, [dur - 7, dur], [1, 0], CL);
  const subA = interpolate(lf, [6, 12], [0, 1], CL);
  const size = (c.size ?? st.size) * u;
  const tilt = c.tilt ?? (ax === "l" ? -2 : ax === "r" ? 2 : 0);
  const tx = ax === "c" ? "-50%" : ax === "r" ? "-100%" : "0";
  const text = st.uppercase ? c.text.toLocaleUpperCase("vi-VN") : c.text;
  const sub = c.sub && st.uppercase ? c.sub.toLocaleUpperCase("vi-VN") : c.sub;
  return (
    <div
      style={{
        position: "absolute",
        left: p.slot.x * width,
        top: p.slot.y * height,
        transform: `translateX(${tx}) translateY(${(1 - out) * -14 * u}px) scale(${0.55 + 0.45 * pop}) rotate(${tilt}deg)`,
        transformOrigin: ax === "r" ? "100% 50%" : ax === "c" ? "50% 50%" : "0% 50%",
        opacity: out,
        fontFamily: family,
        display: "flex",
        flexDirection: "column",
        alignItems: ax === "r" ? "flex-end" : ax === "c" ? "center" : "flex-start",
        gap: 10 * u,
      }}
    >
      <div
        style={{
          background: st.bg,
          color: st.ink,
          fontWeight: st.weight,
          fontSize: size,
          lineHeight: 1.08,
          letterSpacing: -0.5 * u,
          padding: `${size * 0.16}px ${size * 0.36}px`,
          borderRadius: size * 0.3,
          boxShadow: st.shadow === "none" ? undefined : st.shadow,
          clipPath: `inset(-20px ${100 - sweep}% -20px -20px)`,
          whiteSpace: "pre",
          textAlign: ax === "r" ? "right" : ax === "c" ? "center" : "left",
          border: c.hero ? `${size * 0.06}px solid ${st.border || st.ink}` : undefined,
        }}
      >
        {text}
      </div>
      {sub ? (
        <div
          style={{
            opacity: subA,
            background: st.subBg,
            color: st.subInk,
            fontWeight: Math.max(400, st.weight - 200),
            fontSize: size * 0.58,
            padding: `${size * 0.1}px ${size * 0.3}px`,
            borderRadius: size * 0.22,
            whiteSpace: "nowrap",
            boxShadow: "0 6px 16px rgba(0,0,0,0.28)",
          }}
        >
          {sub}
        </div>
      ) : null}
    </div>
  );
};

const Debug: React.FC<{zones: Zone[]; placed: {c: Card; p: Placed}[]}> = ({zones, placed}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const box = (r: Rect, color: string, key: string, label?: string) => (
    <div key={key} style={{position: "absolute", left: r.x0 * width, top: r.y0 * height, width: (r.x1 - r.x0) * width, height: (r.y1 - r.y0) * height, border: `3px dashed ${color}`, background: color + "22", color, fontSize: 22, fontFamily: "sans-serif", fontWeight: 700}}>
      {label}
    </div>
  );
  return (
    <>
      {zones.filter((z) => (z.t0 === undefined || t >= z.t0) && (z.t1 === undefined || t <= z.t1)).map((z, i) => box(z, "#ff2a2a", "z" + i, z.label ?? "vung cam"))}
      {placed.filter(({c}) => t >= c.t && t <= c.t + c.d).map(({c, p}, i) => box(p.box, p.blocked ? "#ff9d00" : p.moved ? "#00b3ff" : "#22c55e", "c" + i, p.blocked ? "KHONG CON CHO TRONG" : p.moved ? "da dat sang cho khac" : undefined))}
    </>
  );
};

const warned = new Set<string>();

export const KeywordCardsLayer: React.FC<{cfg: KeywordCardsConfig; zones?: Zone[]}> = ({cfg, zones}) => {
  const {width, height} = useVideoConfig();
  const st: CardStyle = {...DEFAULT_CARD_STYLE, ...cfg.style};
  const family = useFont(st.font, st.weight, st.fontFile || undefined);
  const u = unit(width, height);
  const allZones = [...(zones ?? []), ...(cfg.zones ?? [])];
  const placed = (cfg.items ?? []).map((c) => ({c, p: placeCard(c, st, allZones, width, height, u)}));
  placed.forEach(({c, p}) => {
    if (p.blocked && !warned.has(c.text + c.t)) {
      warned.add(c.text + c.t);
      console.warn(`[KeywordCards] thẻ "${c.text.replace(/\n/g, " ")}" (t=${c.t}s) chạm vùng cấm mà không còn vị trí trống, hãy thêm alt hoặc đổi vị trí.`);
    }
  });
  return (
    <>
      {placed.map(({c, p}, i) => (
        <CardView key={i} c={c} p={p} st={st} family={family} />
      ))}
      {cfg.debug ? <Debug zones={allZones} placed={placed} /> : null}
    </>
  );
};

export const KeywordCards: React.FC<KeywordCardsProps> = (props) => (
  <AbsoluteFill style={{background: "transparent"}}>
    <KeywordCardsLayer cfg={props} />
  </AbsoluteFill>
);

export const cardsEnd = (c: KeywordCardsConfig) => Math.max(0, ...(c.items ?? []).map((i) => i.t + i.d));
