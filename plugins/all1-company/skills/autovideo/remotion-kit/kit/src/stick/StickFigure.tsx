import React from "react";

// Người que vẽ bằng forward-kinematics: pose = các góc khớp (độ).
export interface Pose {
  head: number; // độ cúi đầu (+ = cúi xuống)
  armL: number; // góc tay trái từ phương thẳng đứng xuống (+ = giơ ra ngoài)
  armR: number;
  legL: number; // góc chân (+ = xòe ra)
  legR: number;
  mood: number; // -1 buồn (méo) .. 1 vui (cười)
  drop: number; // sụp vai (px local)
}

export interface FigureStyle {
  stroke: string;
  strokeWidth: number;
}

const L = {torso: 64, neck: 8, headR: 20, arm: 50, leg: 62};
const rad = (d: number) => (d * Math.PI) / 180;

export const StickFigure: React.FC<{
  x: number;
  y: number; // vị trí HÔNG (gốc)
  scale?: number;
  pose: Pose;
  facing?: "front" | "back";
  style: FigureStyle;
  opacity?: number;
}> = ({x, y, scale = 1, pose, facing = "front", style, opacity = 1}) => {
  const sw = style.strokeWidth;
  const shoulderY = -L.torso + pose.drop;
  const shoulder = {x: 0, y: shoulderY};
  const hip = {x: 0, y: 0};
  const neckBase = {x: 0, y: shoulderY};
  const headCenter = {x: 0, y: shoulderY - L.neck - L.headR};

  const handL = {x: -L.arm * Math.sin(rad(pose.armL)), y: shoulderY + L.arm * Math.cos(rad(pose.armL))};
  const handR = {x: L.arm * Math.sin(rad(pose.armR)), y: shoulderY + L.arm * Math.cos(rad(pose.armR))};
  const footL = {x: -L.leg * Math.sin(rad(pose.legL)), y: L.leg * Math.cos(rad(pose.legL))};
  const footR = {x: L.leg * Math.sin(rad(pose.legR)), y: L.leg * Math.cos(rad(pose.legR))};

  const seg = (a: {x: number; y: number}, b: {x: number; y: number}, key: string) => (
    <line key={key} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={style.stroke} strokeWidth={sw} strokeLinecap="round" />
  );

  const eyeY = headCenter.y - 3;
  const mouthY = headCenter.y + 8;
  const mouth = `M -7 ${mouthY} Q 0 ${mouthY + pose.mood * 7} 7 ${mouthY}`;

  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity} fill="none">
      {seg(hip, shoulder, "torso")}
      {seg(neckBase, {x: 0, y: shoulderY - L.neck}, "neck")}
      {seg(shoulder, handL, "armL")}
      {seg(shoulder, handR, "armR")}
      {seg(hip, footL, "legL")}
      {seg(hip, footR, "legR")}
      <g transform={`rotate(${pose.head} ${neckBase.x} ${neckBase.y})`}>
        <circle cx={headCenter.x} cy={headCenter.y} r={L.headR} stroke={style.stroke} strokeWidth={sw} fill="none" />
        {facing === "front" && (
          <>
            <circle cx={-7} cy={eyeY} r={sw * 0.9} fill={style.stroke} stroke="none" />
            <circle cx={7} cy={eyeY} r={sw * 0.9} fill={style.stroke} stroke="none" />
            <path d={mouth} stroke={style.stroke} strokeWidth={sw} fill="none" strokeLinecap="round" />
          </>
        )}
      </g>
    </g>
  );
};
