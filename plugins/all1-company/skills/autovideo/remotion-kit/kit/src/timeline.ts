// Timeline dựng THEO ĐỘ DÀI GIỌNG ĐỌC THẬT (không canh tay).
// Mỗi cảnh = thời lượng audio (đo bằng ffprobe trong gen_voice.py) + đệm PAD.
export const FPS = 30;

export type CapWord = { w: string; t: number; d: number };            // từ + mốc (giây, tính từ đầu cảnh)
export type CapLine = { t0: number; t1: number; words: CapWord[] };   // 1 dòng caption ≤5 từ

export function buildTimeline(
  ids: readonly string[],
  voSeconds: Record<string, number>,
  captions: Record<string, CapLine[]>,
  opts?: { pad?: number; padLast?: number }
) {
  const pad = opts?.pad ?? 0.5;               // ad nhịp nhanh: 0.3 · video giải thích: 0.5
  const padLast = opts?.padLast ?? pad;       // cảnh cuối giữ thêm cho frame kết đứng
  const DURS = ids.map((id, i) =>
    Math.ceil(((voSeconds[id] ?? 4) + (i === ids.length - 1 ? padLast : pad)) * FPS)
  );
  const STARTS = DURS.reduce<number[]>((acc, _d, i) => {
    acc.push(i === 0 ? 0 : acc[i - 1] + DURS[i - 1]);
    return acc;
  }, []);
  const TOTAL = DURS.reduce((a, b) => a + b, 0);

  /** Frame THẬT (tính từ đầu cảnh) của từ thứ `i` trong lời đọc cảnh `id`.
   *  Neo mọi hiệu ứng (chip bật, vòng highlight, SFX nhấn) bằng hàm này thay vì đoán frame. */
  const wordF = (id: string, i: number): number => {
    const ws = (captions[id] ?? []).flatMap((l) => l.words);
    if (!ws.length) return 0;
    return Math.round(ws[Math.min(i, ws.length - 1)].t * FPS);
  };

  return { DURS, STARTS, TOTAL, wordF };
}
