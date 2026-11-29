// SFX TỰ ĐỘNG, KHỚP GIỌNG ĐỌC — dùng chung cho mọi video có caption (captions.ts do gen_voice.py sinh).
// Ý tưởng: lấy mốc thời gian THẬT của từng câu trong caption (đo theo audio) rồi đánh
// tiếng đúng lúc giọng đọc tới ĐẦU MỖI CÂU → tiếng và hình luôn ăn khớp, không kêu trước.
//   • đầu câu thường         -> ting
//   • câu nói về tiền        -> coin
//   • câu chốt cuối (muộn nhất) -> sparkle (cao trào)
//   • chuyển cảnh            -> whoosh
//   • cảnh CTA               -> ding
//   • điểm nhấn riêng (vd chip) -> truyền qua opts.overrides
// File âm thanh nằm ở public/sfx/<file>.mp3.

export type CapWordLite = { w: string };
export type CapLineLite = { t0: number; t1: number; words: CapWordLite[] };
export type SfxCue = { key: string; from: number; file: string; vol: number; dur: number };

const FPS = 30;
// volume mặc định — đủ nghe, luôn DƯỚI giọng đọc (verify mean ~−22dB, max < −4dB)
export const SFX_VOL = { whoosh: 0.2, ting: 0.26, coin: 0.24, sparkle: 0.32, ding: 0.32, pop: 0.16 };
const MONEY = ["triệu", "đồng", " tiền", "thu nhập", "kiếm từ", "doanh thu", "$"];
const endsSentence = (w: string) => /[.!?…]$/.test(w);

/** Lên lịch SFX cho cả video từ caption từng cảnh. */
export function planSfx(
  sceneIds: readonly string[],
  starts: number[],
  captions: Record<string, CapLineLite[]>,
  opts?: { gap?: number; overrides?: SfxCue[] }
): SfxCue[] {
  const gap = opts?.gap ?? 12;          // tối thiểu giữa 2 tiếng cùng cảnh (~0.4s)
  const cues: SfxCue[] = [];

  sceneIds.forEach((id, si) => {
    const start = starts[si];
    if (si > 0) cues.push({ key: `wh${si}`, from: start - 5, file: "whoosh", vol: SFX_VOL.whoosh, dur: 20 });
    if (id === "cta") {                  // CTA: 1 tiếng ding gọn lúc bắt đầu kêu gọi
      cues.push({ key: "ding", from: start + 8, file: "ding", vol: SFX_VOL.ding, dur: 30 });
      return;
    }
    const lines = captions[id] ?? [];
    let last = -999;
    lines.forEach((ln, li) => {
      if (li === 0) return;              // câu đầu cảnh đã có whoosh chuyển cảnh
      const prev = lines[li - 1].words;
      if (!endsSentence(prev[prev.length - 1].w)) return;   // CHỈ đánh ở ĐẦU CÂU mới
      const rel = Math.round(ln.t0 * FPS);
      if (rel - last < gap) return;
      // ghép trọn câu (từ li tới hết câu) để dò chủ đề tiền
      let txt = ln.words.map((w) => w.w).join(" ");
      for (let k = li + 1; k < lines.length; k++) {
        txt += " " + lines[k].words.map((w) => w.w).join(" ");
        if (endsSentence(lines[k].words[lines[k].words.length - 1].w)) break;
      }
      const money = MONEY.some((m) => txt.toLowerCase().includes(m));
      cues.push({
        key: `${id}${li}`,
        from: start + rel,
        file: money ? "coin" : "ting",
        vol: money ? SFX_VOL.coin : SFX_VOL.ting,
        dur: money ? 24 : 16,
      });
      last = rel;
    });
  });

  // cao trào: tiếng "ting" MUỘN NHẤT -> đổi thành sparkle
  let bestI = -1, bestFrom = -1;
  cues.forEach((c, i) => { if (c.file === "ting" && c.from > bestFrom) { bestFrom = c.from; bestI = i; } });
  if (bestI >= 0) cues[bestI] = { ...cues[bestI], file: "sparkle", vol: SFX_VOL.sparkle, dur: 24 };

  // điểm nhấn riêng (vd 3 chip hook): thay tiếng gần frame nhất, hoặc thêm mới
  (opts?.overrides ?? []).forEach((ov) => {
    const j = cues.findIndex((c) => Math.abs(c.from - ov.from) <= 6);
    if (j >= 0) cues[j] = ov; else cues.push(ov);
  });

  return cues;
}
