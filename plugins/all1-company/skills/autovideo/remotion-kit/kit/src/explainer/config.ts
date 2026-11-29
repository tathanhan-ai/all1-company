import { VO_SECONDS } from "./voiceoverDurations";
import { CAPTIONS } from "./captions";
import { SCRIPT } from "./script";
import { buildTimeline } from "../timeline";

// SCENE_IDS tự lấy theo kịch bản → luôn khớp SEGMENTS trong gen_voice.py (cùng id, cùng thứ tự).
export const SCENE_IDS = SCRIPT.map((b) => b.id);
export const { DURS, STARTS, TOTAL, wordF } = buildTimeline(SCENE_IDS, VO_SECONDS, CAPTIONS, { pad: 0.5 });
