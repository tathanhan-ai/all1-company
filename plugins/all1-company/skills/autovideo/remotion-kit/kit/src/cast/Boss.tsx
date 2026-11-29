import React from "react";
import { useCurrentFrame } from "remotion";
import { faceSVG, Expr } from "./face";
const DK="#1B2335",CREAM="#F6E7C9",VEST="#2B2F3C",SHIRTW="#EAEFF5",TIE="#C0455A",BEARD="#4A3A2E",PANTS="#5C6470",SHOE="#F4F6F8",SOLE="#C7CDD6";
const limb=(x1:number,y1:number,x2:number,y2:number,w:number,col:string)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${DK}" stroke-width="${w+8}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`;
const hand=(x:number,y:number)=>`<circle cx="${x}" cy="${y}" r="13" fill="${DK}"/><circle cx="${x}" cy="${y}" r="9" fill="${CREAM}"/>`;
const shoe=(x:number,y:number)=>`<rect x="${x-26}" y="${y-4}" width="52" height="30" rx="14" fill="${SHOE}" stroke="${DK}" stroke-width="5"/><line x1="${x-22}" y1="${y+18}" x2="${x+22}" y2="${y+18}" stroke="${SOLE}" stroke-width="6" stroke-linecap="round"/>`;
export const Boss:React.FC<{pose?:"stand"|"talk";expr?:Expr;size?:number;bob?:boolean}>=({pose="talk",expr="talk",size=1,bob=true})=>{
  const frame=useCurrentFrame();
  const bobY=bob?Math.sin(frame/8)*7:0;
  const hL:[number,number]=[58,308]; const hR:[number,number]=pose==="talk"?[206,256]:[202,308];
  const talkRy=expr==="talk"?11+Math.abs(Math.sin(frame/3))*8:16;
  const inner=
    `<ellipse cx="130" cy="402" rx="80" ry="14" fill="#000000" opacity="0.25"/>`+
    limb(116,300,112,372,22,PANTS)+limb(144,300,148,372,22,PANTS)+shoe(112,372)+shoe(148,372)+
    `<rect x="116" y="158" width="28" height="34" rx="10" fill="${CREAM}" stroke="${DK}" stroke-width="5"/>`+
    limb(86,200,hL[0],hL[1],16,CREAM)+hand(hL[0],hL[1])+limb(174,200,hR[0],hR[1],16,CREAM)+hand(hR[0],hR[1])+
    `<path d="M 84 200 Q 84 172 116 166 L 144 166 Q 176 172 176 200 Q 196 250 188 300 Q 184 312 158 312 L 102 312 Q 76 312 72 300 Q 64 250 84 200 Z" fill="${VEST}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 116 168 L 130 196 L 144 168 Z" fill="${SHIRTW}" stroke="${DK}" stroke-width="4"/>`+
    `<path d="M 130 184 L 122 200 L 130 250 L 138 200 Z" fill="${TIE}" stroke="${DK}" stroke-width="4"/>`+
    `<path d="M 84 200 q -18 6 -20 34 q 14 6 26 2 Z" fill="${VEST}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 176 200 q 18 6 20 34 q -14 6 -26 2 Z" fill="${VEST}" stroke="${DK}" stroke-width="6"/>`+
    `<circle cx="130" cy="96" r="72" fill="${CREAM}" stroke="${DK}" stroke-width="7"/>`+
    `<path d="M 78 104 q 8 70 52 70 q 44 0 52 -70 q -22 26 -52 26 q -30 0 -52 -26 Z" fill="${BEARD}" stroke="${DK}" stroke-width="5"/>`+
    faceSVG(expr,talkRy,130,96)+
    `<path d="M 108 128 q 22 14 44 0 q -10 12 -22 12 q -12 0 -22 -12 Z" fill="${BEARD}" stroke="${DK}" stroke-width="3"/>`;
  return <svg width={300*size} height={460*size} viewBox="-20 0 300 460" style={{transform:`translateY(${bobY}px)`,overflow:"visible"}} dangerouslySetInnerHTML={{__html:inner}}/>;
};
