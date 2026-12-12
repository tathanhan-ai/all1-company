// typescript ~5.9 / pixel-office/webview-ui/test/portalV2CauHoiChu.test.tsx / vitest
import { cauHoiBatLen } from '@v2/features/chu/cauHoiChu.js';
import { describe, expect, it } from 'vitest';

import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';

describe('Câu hỏi của nhân sự AI tự bật lên', () => {
  it('bật câu đầu tiên, trừ lúc khởi tạo công ty hoặc chủ đã thu gọn', () => {
    const cau = { question_id: 'q-1' } as VnPendingQuestionBatch;
    expect(cauHoiBatLen(false, false, [cau])).toBe(cau);
    expect(cauHoiBatLen(true, false, [cau])).toBeNull();
    expect(cauHoiBatLen(false, true, [cau])).toBeNull();
    expect(cauHoiBatLen(false, false, [])).toBeNull();
  });
});
