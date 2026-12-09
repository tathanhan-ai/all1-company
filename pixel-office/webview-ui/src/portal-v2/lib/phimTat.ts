// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/lib/keyboardShortcuts.ts@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/lib/phimTat.ts / Luật phím tắt (chỉ phím C: Giao việc mới)
import type { CrmSectionId, CrmViewLayout } from '../../crm/crmTypes.js';

const O_GO_CHU = "input, textarea, select, [contenteditable='true'], [contenteditable='plaintext-only']";

export interface PhimGiaoViec {
  key: string;
  metaKey: boolean;
  ctrlKey: boolean;
  altKey: boolean;
  dangGo: boolean;
  coHopThoai: boolean;
}

export function lamPhimGiaoViec(e: PhimGiaoViec): boolean {
  if (e.metaKey || e.ctrlKey || e.altKey || e.dangGo || e.coHopThoai) return false;
  return e.key === 'c' || e.key === 'C';
}

/** Đang gõ trong ô input, textarea, select hoặc vùng contenteditable. */
export function dangGoChu(target: EventTarget | null): boolean {
  if (typeof HTMLElement === 'undefined' || !(target instanceof HTMLElement)) return false;
  if (target.isContentEditable) return true;
  return target.closest(O_GO_CHU) !== null;
}

export function coHopThoaiMo(root?: ParentNode): boolean {
  const goc = root ?? (typeof document !== 'undefined' ? document : null);
  return goc ? goc.querySelector('[role="dialog"], [role="alertdialog"]') !== null : false;
}

export function phimTatBat(section: CrmSectionId, viewLayout: CrmViewLayout): boolean {
  return section !== 'chu' && viewLayout !== 'spatial';
}
