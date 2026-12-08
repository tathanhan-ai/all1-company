// typescript ~5.9 / src/portal-v2/features/chat/chatComposer.ts / Hàm thuần của khung nhập chat: chọn làn và phím gửi
import type { ChatLane } from './chatApi.js';

export type LaneChoice = 'auto' | ChatLane;

/** Bấm nút làn: bấm lại nút đang chọn thì quay về `auto`. */
export function nextLaneChoice(current: LaneChoice, clicked: ChatLane): LaneChoice {
  return current === clicked ? 'auto' : clicked;
}

/** Giá trị `lane` gửi lên máy chủ: đúng lựa chọn của chủ. */
export function laneForSend(choice: LaneChoice): LaneChoice {
  return choice;
}

export interface ComposerKeyInput {
  key: string;
  shiftKey: boolean;
  isComposing?: boolean;
  keyCode?: number;
}

/** Enter gửi, Shift+Enter xuống dòng; đang gõ dấu (IME/Telex, keyCode 229) thì không làm gì. */
export function composerKeyAction(e: ComposerKeyInput): 'send' | 'newline' | 'none' {
  if (e.isComposing || e.keyCode === 229) return 'none';
  if (e.key !== 'Enter') return 'none';
  return e.shiftKey ? 'newline' : 'send';
}
