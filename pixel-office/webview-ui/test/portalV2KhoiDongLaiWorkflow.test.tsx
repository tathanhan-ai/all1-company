// typescript ~5.9 / pixel-office/webview-ui/test/portalV2KhoiDongLaiWorkflow.test.tsx / vitest
import { CHU_KHOI_DONG_LAI_API, khoiDongLaiWorkflow } from '@v2/features/chu/chuApi.js';
import { hanhDongTuViec } from '@v2/features/chu/useTheParam.js';
import { xuLyKhoiDongLai } from '@v2/features/chu/xuLyKhoiDongLai.js';
import { describe, expect, it, vi } from 'vitest';

type KetQua = Awaited<ReturnType<typeof khoiDongLaiWorkflow>>;

function dung(ketQua: KetQua, taiLaiLoi = false) {
  const nhat: string[] = [];
  const goi = vi.fn(async () => {
    nhat.push('goi');
    return ketQua;
  });
  const setGhiChu = vi.fn((s: string) => void nhat.push(`ghiChu:${s}`));
  const taiLai = vi.fn(async () => {
    nhat.push('taiLai');
    if (taiLaiLoi) throw new Error('mạng đứt');
  });
  const setDangBan = vi.fn((b: boolean) => void nhat.push(`dangBan:${b}`));
  return { nhat, goi, setGhiChu, taiLai, setDangBan };
}

describe('xuLyKhoiDongLai (nhánh nút trên đèn)', () => {
  it('200: hiện câu `cau`, đúng thứ tự gọi', async () => {
    const d = dung({ ok: true, status: 200, data: { ok: true, cau: 'Em đang mở lại ứng dụng.' } });
    await xuLyKhoiDongLai(d.goi, d.setGhiChu, d.taiLai, d.setDangBan);
    expect(d.nhat).toEqual([
      'dangBan:true',
      'ghiChu:',
      'goi',
      'ghiChu:Em đang mở lại ứng dụng.',
      'taiLai',
      'dangBan:false',
    ]);
  });

  it('429: hiện `detail` của máy chủ, không dùng `cau`', async () => {
    const d = dung({
      ok: false,
      status: 429,
      data: { detail: 'Em vừa mở lại lúc 09:00, anh/chị chờ vài phút rồi bấm lại giúp em.', cau: 'SAI' },
    });
    await xuLyKhoiDongLai(d.goi, d.setGhiChu, d.taiLai, d.setDangBan);
    expect(d.setGhiChu).toHaveBeenLastCalledWith(
      'Em vừa mở lại lúc 09:00, anh/chị chờ vài phút rồi bấm lại giúp em.',
    );
    expect(d.nhat.at(-2)).toBe('taiLai');
    expect(d.nhat.at(-1)).toBe('dangBan:false');
  });

  it('mất kết nối (status 0, thân rỗng): hiện câu dự phòng', async () => {
    const d = dung({ ok: false, status: 0, data: {} });
    await xuLyKhoiDongLai(d.goi, d.setGhiChu, d.taiLai, d.setDangBan);
    expect(d.setGhiChu).toHaveBeenLastCalledWith('Chưa mở lại được, anh/chị bấm lại giúp em.');
    expect(d.taiLai).toHaveBeenCalledTimes(1);
    expect(d.setDangBan).toHaveBeenLastCalledWith(false);
  });

  it('taiLai ném lỗi vẫn bỏ trạng thái bận', async () => {
    const d = dung({ ok: true, status: 200, data: { ok: true, cau: 'ok' } }, true);
    await expect(xuLyKhoiDongLai(d.goi, d.setGhiChu, d.taiLai, d.setDangBan)).rejects.toThrow();
    expect(d.setDangBan).toHaveBeenLastCalledWith(false);
  });
});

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
