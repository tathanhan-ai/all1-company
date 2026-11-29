// TẤT CẢ LỚP CHỮ TRONG MỘT LẦN RENDER (phụ đề + thẻ keyword + logo + end-card), nền trong suốt.
// Một JSON, một chuỗi PNG, một lệnh ffmpeg ghép. Khoá nào vắng mặt thì lớp đó không vẽ.
// Thứ tự chồng lớp từ dưới lên: cards -> subtitles -> logo -> endcard.
// Vùng cấm `zones` ở gốc JSON dùng chung cho thẻ keyword.
import React from "react";
import {AbsoluteFill} from "remotion";
import {Meta} from "./common";
import {SubtitlesConfig, SubtitlesLayer, subtitlesEnd} from "./Subtitles";
import {KeywordCardsConfig, KeywordCardsLayer, Zone, cardsEnd} from "./KeywordCards";
import {EndCardConfig, EndCardLayer, endcardEnd} from "./EndCard";
import {LogoBugLayer, LogoConfig} from "./LogoBug";

export type OverlayAllProps = Meta & {
  subtitles?: SubtitlesConfig;
  cards?: KeywordCardsConfig;
  endcard?: EndCardConfig;
  logo?: LogoConfig;
  zones?: Zone[];
};

export const OverlayAll: React.FC<OverlayAllProps> = (p) => (
  <AbsoluteFill style={{background: "transparent"}}>
    {p.cards ? <KeywordCardsLayer cfg={p.cards} zones={p.zones} /> : null}
    {p.subtitles ? <SubtitlesLayer cfg={p.subtitles} /> : null}
    {p.logo ? <LogoBugLayer cfg={p.logo} /> : null}
    {p.endcard ? <EndCardLayer cfg={p.endcard} /> : null}
  </AbsoluteFill>
);

export const overlayAllEnd = (p: OverlayAllProps) =>
  Math.max(0, p.subtitles ? subtitlesEnd(p.subtitles) : 0, p.cards ? cardsEnd(p.cards) : 0, p.endcard ? endcardEnd(p.endcard) : 0);
