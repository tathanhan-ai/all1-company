import "./font"; // nạp Be Vietnam Pro (đủ dấu tiếng Việt) trước khi render
import React from "react";
import { Composition, getRemotionEnvironment } from "remotion";
import { Explainer } from "./explainer/Explainer";
import { TOTAL } from "./explainer/config";
import { StickDemo, STICK_DEMO_FRAMES } from "./stick/StickDemo";
import {
  Subtitles, SubtitlesProps, subtitlesEnd,
  KeywordCards, KeywordCardsProps, cardsEnd,
  EndCard, EndCardProps, endcardEnd,
  LogoBug, LogoBugProps,
  OverlayAll, OverlayAllProps, overlayAllEnd,
  Montage, MontageProps, montageEnd,
  metaFromProps,
} from "./overlay";
import subSample from "../public/data/subtitles.sample.json";
import kwSample from "../public/data/keywords.sample.json";
import endSample from "../public/data/endcard.sample.json";
import logoSample from "../public/data/logo.sample.json";
import allSample from "../public/data/overlay-all.sample.json";

// Khổ chuẩn video ngắn: 9:16 1080×1920 @30fps. Feed vuông-dọc 4:5 = 1080×1350.
// Các composition lớp chữ (Subtitles, KeywordCards, EndCard, LogoBug, OverlayAll) lấy fps/khung/độ dài từ JSON
// (--props=<file.json>), nên số durationInFrames/fps/width/height bên dưới chỉ là giá trị tạm; xem references/overlay-workflow.md.
// defaultProps: trong Studio dùng dữ liệu mẫu để xem ngay; khi render bằng dòng lệnh dùng bản TRỐNG, vì Remotion trộn
// defaultProps với --props, nếu để dữ liệu mẫu thì chữ mẫu sẽ lọt vào video thật khi JSON của bạn thiếu một khóa.
// Montage luôn trống; dữ liệu thật: public/data/montage.sample.json.
const BASE = { fps: 30, width: 1080, height: 1920 };
const EMPTY = {
  subtitles: { ...BASE, words: [] } as unknown as SubtitlesProps,
  cards: { ...BASE, items: [] } as unknown as KeywordCardsProps,
  endcard: { ...BASE, t: 0, lines: [] } as unknown as EndCardProps,
  logo: { ...BASE, src: "" } as unknown as LogoBugProps,
  all: { ...BASE } as unknown as OverlayAllProps,
  montage: { ...BASE, clips: [] } as unknown as MontageProps,
};
const noDur = <T,>(sample: unknown) => ({ ...(sample as object), durationSec: undefined }) as unknown as T; // độ dài tính theo nội dung

export const RemotionRoot: React.FC = () => {
  const studio = getRemotionEnvironment().isStudio;
  return (
  <>
    <Composition id="Explainer" component={Explainer} durationInFrames={Math.max(30, TOTAL)} fps={30} width={1080} height={1920} />
    <Composition id="StickDemo" component={StickDemo} durationInFrames={STICK_DEMO_FRAMES} fps={30} width={1080} height={1920} />

    {/* ---- LỚP CHỮ NỀN TRONG SUỐT: render ra PNG sequence có alpha rồi ghép bằng ffmpeg ---- */}
    <Composition id="Subtitles" component={Subtitles} defaultProps={studio ? noDur<SubtitlesProps>(subSample) : EMPTY.subtitles} durationInFrames={30} fps={30} width={1080} height={1920} calculateMetadata={metaFromProps<SubtitlesProps>(subtitlesEnd)} />
    <Composition id="KeywordCards" component={KeywordCards} defaultProps={studio ? noDur<KeywordCardsProps>(kwSample) : EMPTY.cards} durationInFrames={30} fps={30} width={1080} height={1920} calculateMetadata={metaFromProps<KeywordCardsProps>(cardsEnd)} />
    <Composition id="EndCard" component={EndCard} defaultProps={studio ? noDur<EndCardProps>(endSample) : EMPTY.endcard} durationInFrames={30} fps={30} width={1080} height={1920} calculateMetadata={metaFromProps<EndCardProps>(endcardEnd)} />
    <Composition id="LogoBug" component={LogoBug} defaultProps={studio ? noDur<LogoBugProps>(logoSample) : EMPTY.logo} durationInFrames={30} fps={30} width={1080} height={1920} calculateMetadata={metaFromProps<LogoBugProps>(() => 3)} />
    <Composition id="OverlayAll" component={OverlayAll} defaultProps={studio ? noDur<OverlayAllProps>(allSample) : EMPTY.all} durationInFrames={30} fps={30} width={1080} height={1920} calculateMetadata={metaFromProps<OverlayAllProps>(overlayAllEnd)} />

    {/* ---- GHÉP CLIP có chuyển cảnh (ra VIDEO mp4, không phải PNG trong suốt) ---- */}
    <Composition
      id="Montage"
      component={Montage}
      defaultProps={EMPTY.montage}
      durationInFrames={30}
      fps={30}
      width={1080}
      height={1920}
      calculateMetadata={({ props }) => {
        const sec = props.durationSec && props.durationSec > 0 ? props.durationSec : montageEnd(props, props.fps, undefined);
        return { durationInFrames: Math.max(1, Math.ceil(sec * props.fps)), fps: props.fps, width: props.width, height: props.height };
      }}
    />
  </>
  );
};
