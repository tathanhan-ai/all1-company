/* THƯ VIỆN CẢM XÚC dùng chung cho mọi nhân vật cartoon.
   faceSVG(expr): trả chuỗi SVG (mắt+lông mày+miệng+má+phụ trợ) tại tâm đầu (cx,cy).
   faceRobot(expr): biến thể cho ai_bot (mắt LED + miệng đơn giản). */
const DK = "#1B2335", BL = "#7A2E2E", TEAR = "#6FC3E8", SWEAT = "#6FC3E8";

export type Expr =
  | "neutral" | "happy" | "tired" | "sad" | "angry" | "surprised"
  | "worried" | "thinking" | "confused" | "excited" | "talk" | "relieved" | "determined";

const dotEye = (x: number, y: number, r = 9) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${DK}"/><circle cx="${x - 3}" cy="${y - 3}" r="${Math.max(2, r / 3)}" fill="#fff"/>`;
const bigEye = (x: number, y: number) =>
  `<circle cx="${x}" cy="${y}" r="14" fill="#fff" stroke="${DK}" stroke-width="4"/><circle cx="${x}" cy="${y}" r="6" fill="${DK}"/>`;
const sleepyEye = (x: number, y: number) =>
  `<path d="M ${x - 11} ${y - 2} q 11 9 22 0" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
const sparkEye = (x: number, y: number) =>
  `<circle cx="${x}" cy="${y}" r="12" fill="#fff" stroke="${DK}" stroke-width="4"/><circle cx="${x}" cy="${y}" r="6" fill="${DK}"/><circle cx="${x - 4}" cy="${y - 4}" r="3" fill="#fff"/><circle cx="${x + 4}" cy="${y + 3}" r="2" fill="#fff"/>`;

const browDown = (cx: number, cy: number) =>
  `<line x1="${cx - 32}" y1="${cy - 24}" x2="${cx - 12}" y2="${cy - 14}" stroke="${DK}" stroke-width="7" stroke-linecap="round"/>` +
  `<line x1="${cx + 12}" y1="${cy - 14}" x2="${cx + 32}" y2="${cy - 24}" stroke="${DK}" stroke-width="7" stroke-linecap="round"/>`;
const browUpInner = (cx: number, cy: number) =>
  `<line x1="${cx - 32}" y1="${cy - 16}" x2="${cx - 12}" y2="${cy - 24}" stroke="${DK}" stroke-width="6" stroke-linecap="round"/>` +
  `<line x1="${cx + 12}" y1="${cy - 24}" x2="${cx + 32}" y2="${cy - 16}" stroke="${DK}" stroke-width="6" stroke-linecap="round"/>`;
const browRaise = (cx: number, cy: number) =>
  `<path d="M ${cx + 10} ${cy - 24} q 12 -8 24 -2" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>` +
  `<line x1="${cx - 30}" y1="${cy - 18}" x2="${cx - 12}" y2="${cy - 18}" stroke="${DK}" stroke-width="6" stroke-linecap="round"/>`;
const browUp = (cx: number, cy: number) =>
  `<path d="M ${cx - 32} ${cy - 22} q 10 -8 22 -2" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>` +
  `<path d="M ${cx + 10} ${cy - 24} q 12 -6 22 2" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;

const cheeks = (cx: number, cy: number, op = 0.55) =>
  `<circle cx="${cx - 40}" cy="${cy + 22}" r="9" fill="#F4A6A6" opacity="${op}"/><circle cx="${cx + 40}" cy="${cy + 22}" r="9" fill="#F4A6A6" opacity="${op}"/>`;
const tear = (cx: number, cy: number) =>
  `<path d="M ${cx - 20} ${cy + 6} q -7 16 0 22 q 7 -6 0 -22 Z" fill="${TEAR}" stroke="${DK}" stroke-width="2"/>`;
const sweat = (cx: number, cy: number) =>
  `<path d="M ${cx + 52} ${cy - 16} q -8 16 0 22 q 8 -6 0 -22 Z" fill="${SWEAT}" stroke="${DK}" stroke-width="2"/>`;
const qmark = (cx: number, cy: number) =>
  `<path d="M ${cx + 44} ${cy - 46} a9 9 0 1 1 14 7 c-4 3 -5 5 -5 9" stroke="#FFC83D" stroke-width="5" fill="none" stroke-linecap="round"/><circle cx="${cx + 51}" cy="${cy - 22}" r="3.2" fill="#FFC83D"/>`;
const dots3 = (cx: number, cy: number) =>
  `<g><circle cx="${cx + 44}" cy="${cy - 36}" r="4" fill="#9FB6CC"/><circle cx="${cx + 56}" cy="${cy - 36}" r="4" fill="#9FB6CC"/><circle cx="${cx + 68}" cy="${cy - 36}" r="4" fill="#9FB6CC"/></g>`;

export const faceSVG = (expr: Expr, talkRy = 18, cx = 130, cy = 96): string => {
  const my = cy + 32, eL = cx - 20, eR = cx + 20;
  const smile = (w = 22) => `<path d="M ${cx - w} ${my} q ${w} ${w >= 22 ? 24 : 14} ${w * 2} 0" stroke="${DK}" stroke-width="6" fill="${BL}" stroke-linecap="round"/>`;
  const frownDown = `<path d="M ${cx - 16} ${my + 8} Q ${cx} ${my - 8} ${cx + 16} ${my + 8}" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
  const flat = `<line x1="${cx - 14}" y1="${my}" x2="${cx + 14}" y2="${my}" stroke="${DK}" stroke-width="6" stroke-linecap="round"/>`;
  const openO = (ry: number) => `<ellipse cx="${cx}" cy="${my + 2}" rx="14" ry="${ry}" fill="${BL}" stroke="${DK}" stroke-width="5"/>`;
  const gentle = `<path d="M ${cx - 12} ${my} q 12 9 24 0" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
  const ch = cheeks(cx, cy);
  switch (expr) {
    case "happy": return ch + dotEye(eL, cy) + dotEye(eR, cy) + smile(22);
    case "tired": return cheeks(cx, cy, 0.35) + sleepyEye(eL, cy) + sleepyEye(eR, cy) +
      `<path d="M ${eL - 8} ${cy + 9} q 8 4 16 0" stroke="${DK}" stroke-width="2" opacity="0.4" fill="none"/><path d="M ${eR - 8} ${cy + 9} q 8 4 16 0" stroke="${DK}" stroke-width="2" opacity="0.4" fill="none"/>` +
      `<path d="M ${cx - 14} ${my + 4} q 14 -10 28 0" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
    case "sad": return ch + browUpInner(cx, cy) + dotEye(eL, cy) + dotEye(eR, cy) + tear(cx, cy) + frownDown;
    case "angry": return ch + browDown(cx, cy) + dotEye(eL, cy) + dotEye(eR, cy) +
      `<path d="M ${cx - 16} ${my + 4} q 16 -10 32 0" stroke="${DK}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
    case "surprised": return ch + browUp(cx, cy) + bigEye(eL, cy) + bigEye(eR, cy) + openO(15);
    case "worried": return ch + browUpInner(cx, cy) + dotEye(eL, cy) + dotEye(eR, cy) + sweat(cx, cy) +
      `<path d="M ${cx - 14} ${my + 2} q 7 -8 14 0 q 7 8 14 0" stroke="${DK}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
    case "thinking": return ch + browRaise(cx, cy) + dotEye(eL, cy - 4) + dotEye(eR, cy - 4) + dots3(cx, cy) +
      `<line x1="${cx - 8}" y1="${my}" x2="${cx + 14}" y2="${my}" stroke="${DK}" stroke-width="6" stroke-linecap="round"/>`;
    case "confused": return ch + browRaise(cx, cy) + dotEye(eL, cy) + dotEye(eR, cy) + qmark(cx, cy) +
      `<path d="M ${cx - 14} ${my} q 7 8 14 0 q 7 -8 14 0" stroke="${DK}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
    case "excited": return ch + browUp(cx, cy) + sparkEye(eL, cy) + sparkEye(eR, cy) + smile(24);
    case "talk": return ch + dotEye(eL, cy) + dotEye(eR, cy) + openO(talkRy);
    case "relieved": return cheeks(cx, cy, 0.5) + sleepyEye(eL, cy) + sleepyEye(eR, cy) + gentle;
    case "determined": return ch + browDown(cx, cy) +
      `<g>${dotEye(eL, cy)}${dotEye(eR, cy)}<line x1="${eL - 11}" y1="${cy - 6}" x2="${eL + 11}" y2="${cy - 6}" stroke="${DK}" stroke-width="5" stroke-linecap="round"/><line x1="${eR - 11}" y1="${cy - 6}" x2="${eR + 11}" y2="${cy - 6}" stroke="${DK}" stroke-width="5" stroke-linecap="round"/></g>` + flat;
    default: return ch + dotEye(eL, cy) + dotEye(eR, cy) + flat;
  }
};

/* Robot: mắt LED + miệng đơn giản. Tâm đầu robot mặc định (130,104). */
export const faceRobot = (expr: Expr, talkRy = 14, cx = 130, cy = 104): string => {
  const GL = "#22E0C8", RED = "#FF6B6B", my = cy + 26, eL = cx - 22, eR = cx + 22;
  const led = (x: number, col = GL) => `<circle cx="${x}" cy="${cy}" r="13" fill="${col}" stroke="${DK}" stroke-width="4"/><circle cx="${x - 4}" cy="${cy - 4}" r="3.5" fill="#fff"/>`;
  const dash = (x: number) => `<line x1="${x - 12}" y1="${cy}" x2="${x + 12}" y2="${cy}" stroke="${GL}" stroke-width="7" stroke-linecap="round"/>`;
  const arcDown = (x: number) => `<path d="M ${x - 12} ${cy + 4} q 12 -12 24 0" stroke="${GL}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  const smile = `<path d="M ${cx - 18} ${my} q 18 16 36 0" stroke="${DK}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
  const flat = `<line x1="${cx - 16}" y1="${my}" x2="${cx + 16}" y2="${my}" stroke="${DK}" stroke-width="5" stroke-linecap="round"/>`;
  const openO = (ry: number) => `<ellipse cx="${cx}" cy="${my}" rx="12" ry="${ry}" fill="#0E2A2A" stroke="${DK}" stroke-width="4"/>`;
  switch (expr) {
    case "happy": case "excited": case "relieved": return arcDown(eL) + arcDown(eR) + smile;
    case "tired": return dash(eL) + dash(eR) + flat;
    case "sad": case "worried": return `<path d="M ${eL - 12} ${cy - 4} q 12 12 24 0" stroke="${GL}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M ${eR - 12} ${cy - 4} q 12 12 24 0" stroke="${GL}" stroke-width="7" fill="none" stroke-linecap="round"/>` + `<path d="M ${cx - 16} ${my + 6} q 16 -12 32 0" stroke="${DK}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
    case "angry": case "determined": return led(eL, RED) + led(eR, RED) + flat;
    case "surprised": return `<circle cx="${eL}" cy="${cy}" r="16" fill="${GL}" stroke="${DK}" stroke-width="4"/><circle cx="${eR}" cy="${cy}" r="16" fill="${GL}" stroke="${DK}" stroke-width="4"/>` + openO(13);
    case "talk": return led(eL) + led(eR) + openO(talkRy);
    case "confused": case "thinking": return led(eL) + dash(eR) + flat;
    default: return led(eL) + led(eR) + flat;
  }
};
