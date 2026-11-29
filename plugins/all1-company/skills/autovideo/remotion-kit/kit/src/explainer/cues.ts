// Mốc (frame) cho 3 chip ở cảnh hook. TỰ trải theo ĐỘ DÀI hook thật (đo từ captions.ts)
// → không cần canh tay, đổi lời đọc vẫn khớp.
import { CAPTIONS } from "./captions";
import { FPS } from "../timeline";

const hookLines = CAPTIONS["hook"] ?? [];
const hookDur = hookLines.length ? hookLines[hookLines.length - 1].t1 : 12; // giây

// 3 chip trải trong ~55% đầu hook (kịp lộ hết trước khi chuyển cảnh)
export const HOOK_CUE: number[] = [0.12, 0.3, 0.5].map((r) => Math.round(hookDur * r * FPS));
