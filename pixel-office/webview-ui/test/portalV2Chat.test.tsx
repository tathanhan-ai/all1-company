// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Chat.test.tsx / vitest
import {
  type ChatMessage,
  chatUrl,
  mergeChatMessages,
  parseSseChunk,
  sendChatMessage,
  sendErrorText,
} from '@v2/features/chat/chatApi.js';
import { nextConnectionState } from '@v2/features/chat/useChatThread.js';
import { describe, expect, it } from 'vitest';

function msg(id: number, content: string): ChatMessage {
  return {
    id,
    thread_key: 'agent:seo',
    sender_type: 'agent',
    sender_slug: 'seo',
    lane: 'cli_stream',
    kind: 'text',
    content,
    meta: {},
    created_at: '2026-12-08T00:00:00',
  };
}

describe('portal v2 chat api', () => {
  it('chatUrl encodes the thread key', () => {
    expect(chatUrl('agent:seo', 'messages', { after_id: 5, limit: undefined })).toBe(
      '/api/v5/chats/agent%3Aseo/messages?after_id=5',
    );
    expect(chatUrl('agent:seo', 'stop')).toBe('/api/v5/chats/agent%3Aseo/stop');
  });

  it('parseSseChunk handles partial and multi-line data', () => {
    const out = parseSseChunk('id: 3\nevent: tin\ndata: {"a":\ndata: 1}\n\n: ping\n\nevent: trang');
    expect(out.events).toEqual([{ event: 'tin', id: '3', data: '{"a":\n1}' }]);
    expect(out.rest).toBe('event: trang');
    const crlf = parseSseChunk('event: tin\r\ndata: x\r\n\r\n');
    expect(crlf.events).toEqual([{ event: 'tin', id: null, data: 'x' }]);
    expect(crlf.rest).toBe('');
  });

  it('mergeChatMessages dedupes and sorts', () => {
    const merged = mergeChatMessages([msg(2, 'cu'), msg(1, 'a')], [msg(3, 'c'), msg(2, 'moi')]);
    expect(merged.map((m) => m.id)).toEqual([1, 2, 3]);
    expect(merged[1].content).toBe('moi');
  });

  it('sendErrorText maps statuses', () => {
    expect(sendErrorText(409, 'x')).toBe('Luồng này đang chạy, bấm Dừng rồi gửi lại.');
    expect(sendErrorText(403, 'x')).toBe('Chỉ chủ shop gửi được: mở trang bằng link có mã.');
    expect(sendErrorText(0, '')).toBe('Không kết nối được máy chủ.');
    expect(sendErrorText(400, 'Nội dung trống')).toBe('Nội dung trống');
    expect(sendErrorText(500, '')).toBe('Gửi chưa được, thử lại sau.');
  });

  it('sendChatMessage normalizes NFC and posts lane', async () => {
    const calls: { url: string; body: string }[] = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({ url, body: String(init?.body) });
      return new Response(JSON.stringify({ ok: true, message_id: 1 }), { status: 200 });
    }) as unknown as typeof fetch;
    const decomposed = 'Tiếng Việt'.normalize('NFD');
    const res = await sendChatMessage(
      'issue:T1',
      { content: decomposed, lane: 'desktop_chrome' },
      fake,
    );
    expect(res.ok).toBe(true);
    expect(calls[0].url).toBe('/api/v5/chats/issue%3AT1/send');
    const body = JSON.parse(calls[0].body);
    expect(body.content).toBe('Tiếng Việt'.normalize('NFC'));
    expect(body.content).not.toBe(decomposed);
    expect(body.lane).toBe('desktop_chrome');
  });

  it('parseSseChunk holds back a trailing lone CR', () => {
    const first = parseSseChunk('event: tin\ndata: x\r\n\r');
    expect(first.events).toEqual([]);
    const second = parseSseChunk(first.rest + '\n');
    expect(second.events).toEqual([{ event: 'tin', id: null, data: 'x' }]);
  });

  it('nextConnectionState maps events', () => {
    expect(nextConnectionState('offline', 'stream_data')).toBe('live');
    expect(nextConnectionState('live', 'poll_ok')).toBe('polling');
    expect(nextConnectionState('polling', 'poll_fail')).toBe('offline');
  });
});
