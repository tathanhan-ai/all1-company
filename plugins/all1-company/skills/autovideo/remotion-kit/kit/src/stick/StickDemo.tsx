// Demo rig người que: đổi động tác mỗi 1.5s. Dùng làm mẫu khi dựng cảnh người que cho từng câu thoại.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { StickFigure, Pose } from "./StickFigure";
import { mStand, mJuggle, mThink, mCheer, mSad, mPoint, mShrug, jump } from "./motions";
import { Background, C, FONT } from "../cast";

const SEQ: { name: string; m: (f: number) => Pose; hop?: boolean }[] = [
  { name: "mStand", m: mStand },
  { name: "mJuggle", m: mJuggle },
  { name: "mThink", m: mThink },
  { name: "mSad", m: mSad },
  { name: "mShrug", m: mShrug },
  { name: "mPoint", m: mPoint },
  { name: "mCheer + jump", m: mCheer, hop: true },
];
const STEP = 45;
export const STICK_DEMO_FRAMES = SEQ.length * STEP;

export const StickDemo: React.FC = () => {
  const f = useCurrentFrame();
  const cur = SEQ[Math.min(SEQ.length - 1, Math.floor(f / STEP))];
  const dy = cur.hop ? jump(f) : 0;
  return (
    <AbsoluteFill>
      <Background />
      <div style={{ position: "absolute", top: 260, width: "100%", textAlign: "center", fontFamily: FONT, fontWeight: 900, fontSize: 72, color: C.amber }}>{cur.name}</div>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <g transform={`translate(0 ${dy})`}>
          <StickFigure x={540} y={1150} scale={4} pose={cur.m(f)} style={{ stroke: C.white, strokeWidth: 5 }} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
