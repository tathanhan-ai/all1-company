import React from "react";
import { useCurrentFrame } from "remotion";
import { faceSVG, Expr } from "./face";
const DK="#1B2335",CREAM="#F6E7C9",SHIRT="#7E8B45",PANTS="#5C6470",SHOE="#F4F6F8",SOLE="#C7CDD6";
export type CPose="stand"|"tired"|"happy"|"talk"|"point"|"cheer"|"overwhelm"|"worried"|"relieved"|"think"|"walk";
const P:Record<CPose,{hL:[number,number];hR:[number,number];lean:number;fixed?:boolean}>={
  stand:{hL:[64,300],hR:[196,300],lean:0},
  tired:{hL:[78,308],hR:[182,308],lean:8},
  happy:{hL:[54,248],hR:[206,248],lean:0},
  talk:{hL:[70,300],hR:[204,250],lean:0},
  point:{hL:[74,300],hR:[226,184],lean:0,fixed:true},
  cheer:{hL:[50,150],hR:[210,150],lean:0,fixed:true},
  overwhelm:{hL:[88,86],hR:[172,86],lean:0,fixed:true},
  worried:{hL:[66,300],hR:[176,250],lean:3},
  relieved:{hL:[56,292],hR:[204,292],lean:0},
  think:{hL:[70,300],hR:[150,156],lean:-3,fixed:true},
  walk:{hL:[82,252],hR:[150,330],lean:0},
};
const limb=(x1:number,y1:number,x2:number,y2:number,w:number,col:string)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${DK}" stroke-width="${w+8}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`;
const hand=(x:number,y:number)=>`<circle cx="${x}" cy="${y}" r="13" fill="${DK}"/><circle cx="${x}" cy="${y}" r="9" fill="${CREAM}"/>`;
const shoe=(x:number,y:number)=>`<rect x="${x-26}" y="${y-4}" width="52" height="30" rx="14" fill="${SHOE}" stroke="${DK}" stroke-width="5"/><line x1="${x-22}" y1="${y+18}" x2="${x+22}" y2="${y+18}" stroke="${SOLE}" stroke-width="6" stroke-linecap="round"/>`;
export const CartoonChar:React.FC<{pose?:CPose;expr?:Expr;shirt?:string;size?:number;bob?:boolean;lean?:number;head?:number}>=
({pose="stand",expr="neutral",shirt=SHIRT,size=1,bob=true,lean,head=0})=>{
  const frame=useCurrentFrame();
  const p=P[pose];
  const bobY=bob?Math.sin(frame/8)*7:0;
  const talkRy=expr==="talk"?11+Math.abs(Math.sin(frame/3))*9:16;
  const sway=p.fixed?0:Math.sin(frame/6)*5;
  const cheerDx=pose==="cheer"?Math.sin(frame/5)*12:0;
  const HL:[number,number]=[p.hL[0]-sway,p.hL[1]];
  const HR:[number,number]=[p.hR[0]+sway+cheerDx,p.hR[1]];
  const walk=pose==="walk"; const ws=walk?Math.sin(frame/6)*16:0;
  const fLx=112+ws, fRx=148-ws;
  const headTilt=head + (pose==="think"?-6:0);
  const inner=
    `<ellipse cx="130" cy="402" rx="78" ry="14" fill="#000000" opacity="0.25"/>`+
    limb(116,300,fLx,372,22,PANTS)+limb(144,300,fRx,372,22,PANTS)+shoe(fLx,372)+shoe(fRx,372)+
    `<rect x="116" y="158" width="28" height="34" rx="10" fill="${CREAM}" stroke="${DK}" stroke-width="5"/>`+
    limb(92,196,HL[0],HL[1],15,CREAM)+hand(HL[0],HL[1])+
    limb(168,196,HR[0],HR[1],15,CREAM)+hand(HR[0],HR[1])+
    `<path d="M 92 196 Q 92 172 116 168 L 144 168 Q 168 172 168 196 L 176 290 Q 176 306 158 306 L 102 306 Q 84 306 84 290 Z" fill="${shirt}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 92 196 q -18 4 -20 30 q 14 6 26 2 Z" fill="${shirt}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 168 196 q 18 4 20 30 q -14 6 -26 2 Z" fill="${shirt}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 116 170 q 14 14 28 0" stroke="${DK}" stroke-width="5" fill="none"/>`+
    `<g transform="rotate(${headTilt} 130 170)">`+
    `<circle cx="130" cy="96" r="72" fill="${CREAM}" stroke="${DK}" stroke-width="7"/>`+
    faceSVG(expr,talkRy,130,96)+
    `</g>`;
  return <svg width={300*size} height={460*size} viewBox="-20 0 300 460" style={{transform:`translateY(${bobY}px) rotate(${(lean??p.lean)}deg)`,transformOrigin:"130px 300px",overflow:"visible"}} dangerouslySetInnerHTML={{__html:inner}}/>;
};
