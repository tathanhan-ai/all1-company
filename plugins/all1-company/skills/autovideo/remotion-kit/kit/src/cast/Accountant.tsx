import React from "react";
import { useCurrentFrame } from "remotion";
import { faceSVG, Expr } from "./face";
const DK="#1B2335",CREAM="#F6E7C9",SHIRTB="#8FB0D6",HAIR="#3A2E26",GLASS="#1B2335",PANTS="#5C6470",SHOE="#F4F6F8",SOLE="#C7CDD6";
const limb=(x1:number,y1:number,x2:number,y2:number,w:number,col:string)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${DK}" stroke-width="${w+8}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`;
const hand=(x:number,y:number)=>`<circle cx="${x}" cy="${y}" r="13" fill="${DK}"/><circle cx="${x}" cy="${y}" r="9" fill="${CREAM}"/>`;
const shoe=(x:number,y:number)=>`<rect x="${x-26}" y="${y-4}" width="52" height="30" rx="14" fill="${SHOE}" stroke="${DK}" stroke-width="5"/><line x1="${x-22}" y1="${y+18}" x2="${x+22}" y2="${y+18}" stroke="${SOLE}" stroke-width="6" stroke-linecap="round"/>`;
export const Accountant:React.FC<{pose?:"stand"|"talk";expr?:Expr;size?:number;bob?:boolean}>=({pose="stand",expr="neutral",size=1,bob=true})=>{
  const frame=useCurrentFrame();
  const bobY=bob?Math.sin(frame/8)*7:0;
  const hL:[number,number]=[64,300]; const hR:[number,number]=pose==="talk"?[206,266]:[196,300];
  const talkRy=expr==="talk"?11+Math.abs(Math.sin(frame/3))*8:16;
  const inner=
    `<ellipse cx="130" cy="402" rx="78" ry="14" fill="#000000" opacity="0.25"/>`+
    limb(116,300,112,372,22,PANTS)+limb(144,300,148,372,22,PANTS)+shoe(112,372)+shoe(148,372)+
    `<rect x="116" y="158" width="28" height="34" rx="10" fill="${CREAM}" stroke="${DK}" stroke-width="5"/>`+
    limb(92,196,hL[0],hL[1],15,CREAM)+hand(hL[0],hL[1])+limb(168,196,hR[0],hR[1],15,CREAM)+hand(hR[0],hR[1])+
    `<g><rect x="${hL[0]-22}" y="${hL[1]-30}" width="44" height="58" rx="7" fill="${DK}"/><rect x="${hL[0]-16}" y="${hL[1]-24}" width="32" height="14" rx="3" fill="#B9F5E6"/></g>`+
    `<path d="M 92 196 Q 92 172 116 168 L 144 168 Q 168 172 168 196 L 176 290 Q 176 306 158 306 L 102 306 Q 84 306 84 290 Z" fill="${SHIRTB}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 92 196 q -18 4 -20 30 q 14 6 26 2 Z" fill="${SHIRTB}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 168 196 q 18 4 20 30 q -14 6 -26 2 Z" fill="${SHIRTB}" stroke="${DK}" stroke-width="6"/>`+
    `<path d="M 116 168 L 130 190 L 144 168" stroke="${DK}" stroke-width="4" fill="none"/>`+
    `<rect x="142" y="210" width="22" height="26" rx="3" fill="none" stroke="${DK}" stroke-width="3"/>`+
    `<circle cx="130" cy="96" r="72" fill="${CREAM}" stroke="${DK}" stroke-width="7"/>`+
    `<path d="M 62 78 q 10 -56 70 -54 q 58 0 66 50 q -30 -28 -70 -22 q -40 6 -66 26 Z" fill="${HAIR}" stroke="${DK}" stroke-width="5"/>`+
    faceSVG(expr,talkRy,130,96)+
    `<circle cx="110" cy="96" r="20" fill="none" stroke="${GLASS}" stroke-width="6"/><circle cx="150" cy="96" r="20" fill="none" stroke="${GLASS}" stroke-width="6"/><line x1="126" y1="94" x2="134" y2="94" stroke="${GLASS}" stroke-width="5"/>`;
  return <svg width={300*size} height={460*size} viewBox="-20 0 300 460" style={{transform:`translateY(${bobY}px)`,overflow:"visible"}} dangerouslySetInnerHTML={{__html:inner}}/>;
};
