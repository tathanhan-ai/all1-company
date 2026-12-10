// typescript ~5.9 / pixel-office/webview-ui/test/orgFlowChamChay.test.tsx / vitest
// Sơ đồ tổ chức: chấm chạy trên đường "Đang làm" chỉ khi đoạn chat của vai đó đang làm thật; phiếu mở mà chưa ai làm
// (chờ tới giờ đăng, chờ người khác) thì đường đứng yên.
import { laBamThe, tatChamChay } from '@v2/components/org-chart/flowStyle.js';
import { describe, expect, it } from 'vitest';

describe('tatChamChay', () => {
  const dangLam = new Set(['node-dang-bai']);

  it('đường Đang làm chỉ chạy khi đoạn chat của vai đó đang làm', () => {
    expect(tatChamChay('working', 'node-dang-bai', dangLam, false)).toBe(false);
    expect(tatChamChay('working', 'node-leader', dangLam, false)).toBe(true);
  });

  it('giao việc và nộp chấm vẫn chạy như cũ, Kẹt không có chấm', () => {
    expect(tatChamChay('dispatch', 'node-leader', dangLam, false)).toBe(false);
    expect(tatChamChay('review', 'node-leader', dangLam, false)).toBe(false);
  });

  it('người dùng tắt chuyển động thì không chạy gì', () => {
    expect(tatChamChay('working', 'node-dang-bai', dangLam, true)).toBe(true);
    expect(tatChamChay('dispatch', 'node-dang-bai', dangLam, true)).toBe(true);
  });
});

describe('laBamThe', () => {
  it('nhả gần chỗ nhấn là bấm vào ô, kéo xa là kéo sơ đồ', () => {
    expect(laBamThe({ x: 100, y: 100 }, 103, 102)).toBe(true);
    expect(laBamThe({ x: 100, y: 100 }, 130, 100)).toBe(false);
  });
});
