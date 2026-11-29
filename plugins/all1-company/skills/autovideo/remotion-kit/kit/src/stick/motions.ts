// Động tác người que theo FRAME (nhân vật luôn chuyển động, không đứng im).
// Mỗi hàm nhận frame hiện tại → trả Pose cho <StickFigure>. Kết hợp `jump(f)` làm dy khi reo/nhảy.
import type { Pose } from "./StickFigure";

export const osc = (f: number, sp: number, amp: number, ph = 0) => Math.sin(f * sp + ph) * amp;
export const jump = (f: number) => -Math.abs(Math.sin(f * 0.32)) * 30;

export const mStand = (f: number): Pose => ({ head: -2 + osc(f, 0.05, 2), armL: 22 + osc(f, 0.09, 5), armR: 22 + osc(f, 0.09, 5, Math.PI), legL: 11, legR: 11, mood: 1, drop: 0 });
/** tung hứng nhiều việc (quá tải) */
export const mJuggle = (f: number): Pose => ({ head: -2 + osc(f, 0.1, 3), armL: 46 + osc(f, 0.5, 44), armR: 46 + osc(f, 0.5, 44, Math.PI), legL: 12, legR: 12, mood: 1, drop: 0 });
/** chống cằm suy nghĩ / thở dài */
export const mThink = (f: number): Pose => ({ head: 12 + osc(f, 0.07, 3), armL: 10, armR: 66 + osc(f, 0.12, 6), legL: 10, legR: 10, mood: 0, drop: 3 });
/** ngước lên (lóe ý tưởng) */
export const mLookUp = (f: number): Pose => ({ head: -13 + osc(f, 0.06, 2), armL: 24 + osc(f, 0.08, 4), armR: 24 + osc(f, 0.08, 4, Math.PI), legL: 11, legR: 11, mood: 1, drop: 0 });
/** dang tay giới thiệu */
export const mPresent = (f: number): Pose => ({ head: -3 + osc(f, 0.06, 2), armL: 52 + osc(f, 0.1, 9), armR: 52 + osc(f, 0.1, 9, Math.PI), legL: 11, legR: 11, mood: 1, drop: 0 });
/** reo mừng (dùng kèm jump) */
export const mCheer = (f: number): Pose => ({ head: -8, armL: 150 + osc(f, 0.5, 12), armR: 150 + osc(f, 0.5, 12, Math.PI), legL: 15, legR: 15, mood: 1, drop: 0 });
/** nhún vai "biết làm sao" */
export const mShrug = (f: number): Pose => {
  const s = (Math.sin(f * 0.16) + 1) / 2;
  return { head: 5 + s * 9, armL: 98 + s * 34, armR: 98 + s * 34, legL: 11, legR: 11, mood: 0, drop: 1 + s * 2 };
};
/** gục, buồn */
export const mSad = (f: number): Pose => ({ head: 18 + osc(f, 0.05, 2), armL: 8, armR: 8, legL: 9, legR: 9, mood: -1, drop: 7 + osc(f, 0.06, 1.5) });
/** chỉ tay lên (vào chip/thẻ) */
export const mPoint = (f: number): Pose => ({ head: -5, armL: 18, armR: 164 + osc(f, 0.55, 10), legL: 11, legR: 11, mood: 1, drop: 0 });
/** gật gù đồng ý */
export const mNod = (f: number): Pose => ({ head: 4 + Math.abs(Math.sin(f * 0.16)) * 14, armL: 22, armR: 22, legL: 11, legR: 11, mood: 1, drop: 0 });
/** vẫy tay (đám đông: truyền i khác nhau cho từng người) */
export const mWave = (f: number, i: number): Pose => ({ head: 0, armL: 18, armR: i % 2 === 0 ? 150 + osc(f, 0.45, 16) : 18, legL: 11, legR: 11, mood: 1, drop: osc(f, 0.45, 2, i) });
/** ném / vứt bỏ */
export const mThrow = (f: number): Pose => {
  const s = (Math.sin(f * 0.4) + 1) / 2;
  return { head: 2, armL: 18, armR: 30 + s * 130, legL: 11, legR: 11, mood: 0, drop: 0 };
};
