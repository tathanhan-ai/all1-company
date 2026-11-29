// LOGO GÓC (bug) nền trong suốt. Logo là file PNG của NGƯỜI DÙNG đặt trong public/ (ví dụ public/logo/logo.png),
// gói không kèm logo nào. `src` trống thì không vẽ gì khi render (trong Studio hiện khung gợi ý để canh vị trí).
// Dùng được cả để che một góc hình: đặt đúng góc đó, bật `plate` (tấm nền đặc bo tròn) cho kín.
// Render ra PNG có alpha:  npx remotion render src/index.ts LogoBug out/logo --sequence --image-format=png --props=<file.json>
import React from "react";
import {AbsoluteFill, Img, getRemotionEnvironment, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {CL, Meta, isPortrait, unit} from "./common";

export type Corner = "tl" | "tr" | "bl" | "br" | "tc" | "bc" | "center";
export type LogoConfig = {
  src: string;              // đường dẫn trong public/ (hoặc URL https). Để "" nếu chưa có logo
  corner?: Corner;          // mặc định "tl"
  x?: number;               // tâm logo, 0..1; nếu có cả x và y thì bỏ qua corner
  y?: number;
  margin?: {x: number; y: number}; // khoảng cách mép khi dùng corner, 0..1 của khung (mặc định x .05, y .07)
  logoWidth?: number;       // bề ngang logo, 0..1 của bề ngang khung (mặc định .2 dọc / .12 ngang)
  opacity?: number;         // 0..1, mặc định 1
  t0?: number;              // hiện từ giây (mặc định 0)
  t1?: number;              // tới giây (mặc định hết video)
  fade?: number;            // giây mờ vào/ra (mặc định 0.4)
  plate?: {bg: string; pad: number; radius: number; border?: string} | null; // tấm nền sau logo (pad, radius: px cạnh ngắn 1080)
  shadow?: boolean;         // đổ bóng nhẹ cho logo (mặc định true)
};
export type LogoBugProps = Meta & LogoConfig;

export const LogoBugLayer: React.FC<{cfg: LogoConfig}> = ({cfg}) => {
  const frame = useCurrentFrame();
  const {fps, width, height, durationInFrames} = useVideoConfig();
  const u = unit(width, height);
  const studio = getRemotionEnvironment().isStudio;
  if (!cfg.src && !studio) return null;

  const a = Math.round((cfg.t0 ?? 0) * fps);
  const z = cfg.t1 !== undefined ? Math.round(cfg.t1 * fps) : durationInFrames;
  if (frame < a || frame > z) return null;
  const fade = Math.max(1, Math.round((cfg.fade ?? 0.4) * fps));
  const op = (cfg.opacity ?? 1) * Math.min(interpolate(frame, [a, a + fade], [0, 1], CL), interpolate(frame, [z - fade, z], [1, 0], CL));

  const w = (cfg.logoWidth ?? (isPortrait(width, height) ? 0.2 : 0.12)) * width;
  const m = cfg.margin ?? {x: 0.05, y: 0.07};
  const pos: React.CSSProperties = {};
  let tx = "0";
  let ty = "0";
  if (cfg.x !== undefined && cfg.y !== undefined) {
    pos.left = cfg.x * width;
    pos.top = cfg.y * height;
    tx = ty = "-50%";
  } else {
    const c = cfg.corner ?? "tl";
    if (c === "tl" || c === "bl") pos.left = m.x * width;
    else if (c === "tr" || c === "br") pos.right = m.x * width;
    else {
      pos.left = width / 2;
      tx = "-50%";
    }
    if (c === "tl" || c === "tr" || c === "tc") pos.top = m.y * height;
    else if (c === "bl" || c === "br" || c === "bc") pos.bottom = m.y * height;
    else {
      pos.top = height / 2;
      ty = "-50%";
    }
  }
  pos.transform = `translate(${tx}, ${ty})`;
  const plate = cfg.plate;
  const src = cfg.src ? (/^https?:\/\//.test(cfg.src) ? cfg.src : staticFile(cfg.src)) : "";

  return (
    <div
      style={{
        position: "absolute",
        ...pos,
        width: w + (plate ? plate.pad * 2 * u : 0),
        boxSizing: "border-box",
        padding: plate ? plate.pad * u : 0,
        background: plate ? plate.bg : undefined,
        borderRadius: plate ? plate.radius * u : undefined,
        border: plate?.border ? `${3 * u}px solid ${plate.border}` : undefined,
        opacity: op,
        filter: cfg.shadow === false ? undefined : "drop-shadow(0 4px 10px rgba(0,0,0,0.35))",
      }}
    >
      {src ? (
        <Img src={src} style={{width: "100%", height: "auto", display: "block"}} />
      ) : (
        <div style={{width: "100%", aspectRatio: "2 / 1", border: "3px dashed #ff2a2a", color: "#ff2a2a", fontFamily: "sans-serif", fontWeight: 700, fontSize: 22, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center"}}>
          chua co logo: ghi "src" trong JSON
        </div>
      )}
    </div>
  );
};

export const LogoBug: React.FC<LogoBugProps> = (props) => (
  <AbsoluteFill style={{background: "transparent"}}>
    <LogoBugLayer cfg={props} />
  </AbsoluteFill>
);
