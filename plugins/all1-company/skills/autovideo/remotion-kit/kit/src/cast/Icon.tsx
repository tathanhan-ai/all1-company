import React from "react";
import { C } from "./lib";

// Bộ icon line-art tự vẽ (path/shape tường minh). viewBox 0 0 100 100. KHÔNG dùng emoji.
const PATHS: Record<string, React.ReactNode> = {
  chat: (<>
    <path d="M18 26 h64 a6 6 0 0 1 6 6 v30 a6 6 0 0 1 -6 6 H44 l-16 14 v-14 H18 a6 6 0 0 1 -6 -6 V32 a6 6 0 0 1 6 -6 Z" />
    <line x1="28" y1="42" x2="72" y2="42" /><line x1="28" y1="54" x2="60" y2="54" />
  </>),
  cart: (<>
    <path d="M14 20 h12 l10 42 h36 l10 -28 H32" /><circle cx="40" cy="78" r="6" /><circle cx="72" cy="78" r="6" />
  </>),
  megaphone: (<>
    <path d="M20 44 v12 l44 18 V26 Z" /><path d="M64 34 a16 16 0 0 1 0 32" /><line x1="30" y1="60" x2="34" y2="82" />
  </>),
  receipt: (<>
    <path d="M28 14 h44 v72 l-9 -7 -9 7 -9 -7 -8 7 -9 -7 Z" /><line x1="38" y1="34" x2="62" y2="34" /><line x1="38" y1="48" x2="62" y2="48" /><line x1="38" y1="62" x2="54" y2="62" />
  </>),
  plan: (<>
    <rect x="24" y="18" width="52" height="66" rx="6" /><rect x="40" y="12" width="20" height="12" rx="4" />
    <line x1="36" y1="40" x2="64" y2="40" /><line x1="36" y1="54" x2="64" y2="54" /><line x1="36" y1="68" x2="52" y2="68" />
  </>),
  pen: (<>
    <path d="M24 76 l8 -2 40 -40 -6 -6 -40 40 Z" /><line x1="64" y1="28" x2="74" y2="38" /><line x1="24" y1="84" x2="70" y2="84" />
  </>),
  bot: (<>
    <rect x="26" y="34" width="48" height="40" rx="10" /><line x1="50" y1="22" x2="50" y2="34" /><circle cx="50" cy="18" r="5" />
    <circle cx="40" cy="52" r="5" fill="currentColor" stroke="none" /><circle cx="60" cy="52" r="5" fill="currentColor" stroke="none" />
    <line x1="20" y1="50" x2="26" y2="50" /><line x1="74" y1="50" x2="80" y2="50" />
  </>),
  moon: (<path d="M62 18 a34 34 0 1 0 22 56 A28 28 0 0 1 62 18 Z" />),
  kanban: (<>
    <rect x="16" y="20" width="20" height="60" rx="4" /><rect x="42" y="20" width="20" height="40" rx="4" /><rect x="68" y="20" width="16" height="52" rx="4" />
  </>),
  box: (<>
    <path d="M50 14 L82 30 V66 L50 84 L18 66 V30 Z" /><path d="M18 30 L50 46 L82 30" /><line x1="50" y1="46" x2="50" y2="84" />
  </>),
  code: (<>
    <polyline points="36,32 18,50 36,68" /><polyline points="64,32 82,50 64,68" /><line x1="56" y1="26" x2="44" y2="74" />
  </>),
  clock: (<>
    <circle cx="50" cy="52" r="32" /><line x1="50" y1="52" x2="50" y2="32" /><line x1="50" y1="52" x2="66" y2="58" />
  </>),
  coin: (<>
    <ellipse cx="50" cy="50" rx="30" ry="30" /><path d="M42 40 h14 a6 6 0 0 1 0 12 h-12 a6 6 0 0 0 0 12 h14" />
  </>),
  check: (<polyline points="22,52 42,72 80,28" />),
  question: (<>
    <path d="M36 38 a14 14 0 1 1 22 11 c-6 4 -8 8 -8 14" /><circle cx="50" cy="78" r="4" fill="currentColor" stroke="none" />
  </>),
  refresh: (<>
    <path d="M76 40 a30 30 0 1 0 4 20" /><polyline points="78,18 78,40 56,40" />
  </>),
  /* ===== icon MỚI cho kịch bản #2 ===== */
  // cân thăng bằng
  scale: (<>
    <line x1="50" y1="20" x2="50" y2="80" /><line x1="34" y1="82" x2="66" y2="82" /><circle cx="50" cy="18" r="4" fill="currentColor" stroke="none" />
    <line x1="20" y1="32" x2="80" y2="32" />
    <line x1="20" y1="32" x2="12" y2="52" /><line x1="20" y1="32" x2="28" y2="52" /><path d="M10 52 a10 7 0 0 0 20 0" />
    <line x1="80" y1="32" x2="72" y2="52" /><line x1="80" y1="32" x2="88" y2="52" /><path d="M70 52 a10 7 0 0 0 20 0" />
  </>),
  // ví tiền
  wallet: (<>
    <rect x="16" y="30" width="68" height="46" rx="9" /><path d="M16 44 h68" /><circle cx="70" cy="55" r="5" fill="currentColor" stroke="none" />
    <rect x="52" y="22" width="26" height="14" rx="3" />
  </>),
  // xấp tiền
  money: (<>
    <rect x="22" y="26" width="60" height="12" rx="4" /><rect x="16" y="40" width="68" height="38" rx="6" />
    <circle cx="50" cy="59" r="11" /><line x1="50" y1="50" x2="50" y2="68" />
  </>),
  // người (nhân viên)
  user: (<>
    <circle cx="50" cy="34" r="15" /><path d="M22 82 a28 26 0 0 1 56 0" />
  </>),
  // tuyển người (user + dấu cộng)
  userplus: (<>
    <circle cx="42" cy="34" r="14" /><path d="M16 82 a26 24 0 0 1 52 0" />
    <line x1="80" y1="26" x2="80" y2="44" /><line x1="71" y1="35" x2="89" y2="35" />
  </>),
  // dấu X (loại bỏ)
  xmark: (<><line x1="28" y1="28" x2="72" y2="72" /><line x1="72" y1="28" x2="28" y2="72" /></>),
  // mũi tên phải
  arrow: (<><line x1="18" y1="50" x2="78" y2="50" /><polyline points="60,32 82,50 60,68" /></>),
  // tia sáng / ý tưởng (bóng đèn)
  bulb: (<>
    <path d="M36 60 a18 18 0 1 1 28 0 c-4 4 -6 8 -6 12 H42 c0 -4 -2 -8 -6 -12 Z" /><line x1="42" y1="80" x2="58" y2="80" /><line x1="45" y1="88" x2="55" y2="88" />
  </>),
  // bong bong hoi (Q&A)
  ask: (<>
    <path d="M18 24 h64 a6 6 0 0 1 6 6 v28 a6 6 0 0 1 -6 6 H46 l-14 14 v-14 H18 a6 6 0 0 1 -6 -6 V30 a6 6 0 0 1 6 -6 Z" />
    <path d="M42 40 a8 8 0 1 1 13 6 c-3 2 -5 4 -5 7" /><circle cx="50" cy="60" r="3" fill="currentColor" stroke="none" />
  </>),
  // phieu giao viec (checklist)
  tasklist: (<>
    <rect x="24" y="18" width="52" height="66" rx="6" /><rect x="40" y="12" width="20" height="12" rx="4" />
    <polyline points="33,38 38,43 47,33" /><line x1="54" y1="40" x2="68" y2="40" />
    <polyline points="33,58 38,63 47,53" /><line x1="54" y1="60" x2="68" y2="60" />
  </>),
  // thanh pham (app)
  app: (<>
    <rect x="24" y="16" width="52" height="68" rx="9" /><line x1="24" y1="32" x2="76" y2="32" />
    <rect x="34" y="42" width="32" height="10" rx="3" /><rect x="34" y="58" width="22" height="8" rx="3" />
  </>),
  // khoa hoc (man hinh + nut play)
  course: (<>
    <rect x="18" y="22" width="64" height="44" rx="6" /><path d="M43 34 L43 54 L60 44 Z" fill="currentColor" stroke="none" />
    <line x1="38" y1="78" x2="62" y2="78" /><line x1="50" y1="66" x2="50" y2="78" />
  </>),
  // o khoa (bao mat / cam ket)
  lock: (<>
    <rect x="26" y="46" width="48" height="40" rx="8" /><path d="M36 46 v-9 a14 14 0 0 1 28 0 v9" />
    <circle cx="50" cy="62" r="5" fill="currentColor" stroke="none" /><line x1="50" y1="64" x2="50" y2="74" />
  </>),
};

export const Icon: React.FC<{ name: keyof typeof PATHS; size?: number; color?: string; sw?: number }> = ({
  name, size = 90, color = C.teal, sw = 6,
}) => (
  <svg width={size} height={size} viewBox="0 0 100 100" fill="none" stroke={color} strokeWidth={sw}
       strokeLinecap="round" strokeLinejoin="round" style={{ color, overflow: "visible" }}>
    {PATHS[name]}
  </svg>
);
