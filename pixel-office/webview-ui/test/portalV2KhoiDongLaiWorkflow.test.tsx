// typescript ~5.9 / pixel-office/webview-ui/test/portalV2KhoiDongLaiWorkflow.test.tsx / vitest
import { CHU_KHOI_DONG_LAI_API, khoiDongLaiWorkflow } from '@v2/features/chu/chuApi.js';
import { hanhDongTuViec } from '@v2/features/chu/useTheParam.js';
import { describe, expect, it, vi } from 'vitest';

describe('Nút mở lại ứng dụng làm video', () => {
  it('hanhDongTuViec nhận khoi-dong-lai-workflow', () => {
    expect(hanhDongTuViec('khoi-dong-lai-workflow')).toEqual({ loai: 'khoi-dong-lai' });
    expect(hanhDongTuViec('chay-lai')).toEqual({ loai: 'chay-lai' });
  });

  it('gọi đường khởi động lại bằng POST thân rỗng', async () => {
    const fetchMock = vi.fn(
      async () =>
        new Response(
          JSON.stringify({ ok: true, cau: 'Em đang mở lại ứng dụng, khoảng 2–3 phút là xong.' }),
          { status: 200 },
        ),
    );
    const res = await khoiDongLaiWorkflow(fetchMock as unknown as typeof fetch);
    expect(CHU_KHOI_DONG_LAI_API).toBe('/api/v5/chu/khoi-dong-lai-workflow');
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v5/chu/khoi-dong-lai-workflow',
      expect.objectContaining({ method: 'POST', body: '{}' }),
    );
    expect(res.ok).toBe(true);
  });

  it('429 trả lời từ máy chủ ở detail', async () => {
    const fetchMock = vi.fn(
      async () =>
        new Response(
          JSON.stringify({ detail: 'Em vừa mở lại lúc 09:00, anh/chị chờ vài phút rồi bấm lại giúp em.' }),
          { status: 429 },
        ),
    );
    const res = await khoiDongLaiWorkflow(fetchMock as unknown as typeof fetch);
    expect(res.ok).toBe(false);
    expect(res.data.detail).toMatch(/chờ vài phút/);
  });
});
