// typescript ~5.9 / src/portal-v2/features/chat/useChatThread.ts / Hook một luồng chat: trang đầu, SSE bằng fetch, tự hỏi lại khi đứt
import { buildStandaloneAuthHeaders } from '@v2/api/portalApi.js';
import { useCallback, useEffect, useRef, useState } from 'react';

import {
  type ChatLane,
  type ChatMessage,
  type ChatPage,
  type ChatThread,
  chatUrl,
  fetchChatPage,
  type IssueMeta,
  mergeChatMessages,
  parseSseChunk,
  sendChatMessage,
  sendErrorText,
  type SseEvent,
  stopChat,
} from './chatApi.js';

const POLL_MS = 3000;
/** Không có byte nào trong chừng này thì coi luồng đã chết (máy chủ gửi `: ping` mỗi ~15 giây). */
export const STREAM_IDLE_MS = 25_000;
/** Chưa có tiêu đề phản hồi trong chừng này thì hủy kết nối, chuyển sang hỏi lại. */
export const STREAM_HEADERS_MS = 10_000;

/** Luồng SSE đưa tin mới vào luồng đang mở: đánh dấu đã đọc qua GET `/messages`, tối đa một lần mỗi chừng này. */
export const MARK_READ_MIN_MS = 5000;

/**
 * Nhịp hãm của việc đánh dấu đã đọc: 0 = gọi ngay; số dương = hẹn gọi sau chừng ấy ms (lần gọi đuôi, để tin cuối
 * của một loạt cũng được tính là đã đọc).
 */
export function markReadDelay(
  lastAt: number | null,
  now: number,
  minMs: number = MARK_READ_MIN_MS,
): number {
  if (lastAt === null) return 0;
  const wait = lastAt + minMs - now;
  return wait > 0 ? wait : 0;
}

export type ConnectionState = 'live' | 'polling' | 'offline';
export type ConnectionEvent = 'stream_data' | 'poll_ok' | 'poll_fail';

export function nextConnectionState(_prev: ConnectionState, event: ConnectionEvent): ConnectionState {
  if (event === 'stream_data') return 'live';
  if (event === 'poll_ok') return 'polling';
  return 'offline';
}

interface ThreadState {
  thread: ChatThread | null;
  messages: ChatMessage[];
  issue: IssueMeta | null;
  desktopOnline: boolean;
  hasMore: boolean;
}

const EMPTY: ThreadState = {
  thread: null,
  messages: [],
  issue: null,
  desktopOnline: false,
  hasMore: false,
};

function fromPage(page: ChatPage): ThreadState {
  return {
    thread: page.thread,
    messages: mergeChatMessages([], page.messages),
    issue: page.issue,
    desktopOnline: page.desktop_online,
    hasMore: page.has_more,
  };
}

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    if (signal.aborted) return resolve();
    const timer = setTimeout(done, ms);
    function done() {
      clearTimeout(timer);
      signal.removeEventListener('abort', done);
      resolve();
    }
    signal.addEventListener('abort', done);
  });
}

export function useChatThread(threadKey: string | null, initialPage?: ChatPage | null) {
  const [state, setState] = useState<ThreadState>(() =>
    initialPage ? fromPage(initialPage) : EMPTY,
  );
  const [loading, setLoading] = useState<boolean>(() => !initialPage && threadKey !== null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [connection, setConnection] = useState<ConnectionState>('polling');
  const [sending, setSending] = useState(false);
  const stateRef = useRef(state);
  stateRef.current = state;
  const keyRef = useRef(threadKey);
  keyRef.current = threadKey;
  const initialRef = useRef(initialPage ?? null);
  initialRef.current = initialPage ?? null;
  const seededKeyRef = useRef<string | null>(initialPage ? initialPage.thread.thread_key : null);

  useEffect(() => {
    if (!threadKey) {
      setState(EMPTY);
      setLoading(false);
      return;
    }
    const key = threadKey;
    const ctrl = new AbortController();
    const signal = ctrl.signal;
    const seed = initialRef.current;
    // Gieo một lần cho mỗi khóa: chạy lại hiệu ứng cùng khóa (StrictMode) giữ nguyên trạng thái.
    const seeded = seededKeyRef.current === key;
    if (seeded) {
      if (seed && seed.thread.thread_key === key && stateRef.current.thread?.thread_key !== key) {
        setState(fromPage(seed));
      }
      setLoading(false);
    } else {
      setState(EMPTY);
      setLoading(true);
    }
    setLoadError(null);
    const conn = (event: ConnectionEvent) => setConnection((p) => nextConnectionState(p, event));

    const apply = (msgs: ChatMessage[]) => {
      if (signal.aborted || msgs.length === 0) return;
      setState((s) => ({ ...s, messages: mergeChatMessages(s.messages, msgs) }));
    };
    const lastId = () => {
      const list = stateRef.current.messages;
      return list.length ? list[list.length - 1].id : undefined;
    };
    // Đang xem luồng này: tin đến qua SSE không được làm số chưa đọc tăng (GET `/messages` tự đưa về 0).
    let lastMarkAt: number | null = null;
    let markTimer: ReturnType<typeof setTimeout> | undefined;
    const markRead = () => {
      markTimer = undefined;
      if (signal.aborted) return;
      lastMarkAt = Date.now();
      void fetchChatPage(key, { afterId: lastId(), limit: 1 });
    };
    const scheduleMarkRead = () => {
      if (markTimer !== undefined) return;
      const wait = markReadDelay(lastMarkAt, Date.now());
      if (wait === 0) markRead();
      else markTimer = setTimeout(markRead, wait);
    };
    signal.addEventListener('abort', () => clearTimeout(markTimer));
    const poll = async () => {
      const page = await fetchChatPage(key, { afterId: lastId() });
      if (signal.aborted) return;
      if (!page) {
        conn('poll_fail');
        return;
      }
      conn('poll_ok');
      setLoadError(null);
      setState((s) => ({
        ...s,
        thread: page.thread,
        messages: mergeChatMessages(s.messages, page.messages),
        issue: page.issue ?? s.issue,
        desktopOnline: page.desktop_online,
      }));
    };
    const onEvent = (ev: SseEvent) => {
      if (ev.event === 'tin') {
        try {
          apply([JSON.parse(ev.data) as ChatMessage]);
          scheduleMarkRead();
        } catch {
          /* khung hỏng: bỏ qua, lần hỏi lại sẽ bù */
        }
      } else if (ev.event === 'trang_thai') {
        try {
          const patch = JSON.parse(ev.data) as Partial<ChatThread>;
          setState((s) => (s.thread ? { ...s, thread: { ...s.thread, ...patch } } : s));
        } catch {
          /* bỏ qua */
        }
      }
    };
    const readStream = async () => {
      const link = new AbortController();
      const onAbort = () => link.abort();
      signal.addEventListener('abort', onAbort);
      let timer: ReturnType<typeof setTimeout> | undefined = setTimeout(
        () => link.abort(),
        STREAM_HEADERS_MS,
      );
      const rearm = (ms: number) => {
        clearTimeout(timer);
        timer = setTimeout(() => link.abort(), ms);
      };
      try {
        const res = await fetch(chatUrl(key, 'stream', { after_id: lastId() }), {
          headers: buildStandaloneAuthHeaders({ Accept: 'text/event-stream' }),
          signal: link.signal,
        });
        if (!res.ok || !res.body) throw new Error(`stream ${res.status}`);
        rearm(STREAM_IDLE_MS);
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buf = '';
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          rearm(STREAM_IDLE_MS);
          if (!signal.aborted) {
            conn('stream_data');
            setLoadError(null);
          }
          buf += decoder.decode(value, { stream: true });
          const out = parseSseChunk(buf);
          buf = out.rest;
          out.events.forEach(onEvent);
        }
      } finally {
        clearTimeout(timer);
        signal.removeEventListener('abort', onAbort);
        link.abort();
      }
    };

    void (async () => {
      if (!seeded) {
        seededKeyRef.current = key;
        const page = await fetchChatPage(key, { limit: 50 });
        if (signal.aborted) return;
        if (page) {
          setState(fromPage(page));
          setLoadError(null);
        } else {
          setLoadError('Không tải được cuộc trò chuyện.');
          conn('poll_fail');
        }
        setLoading(false);
      }
      while (!signal.aborted) {
        try {
          await readStream();
        } catch {
          /* đứt hoặc lỗi: chuyển sang hỏi lại */
        }
        if (signal.aborted) return;
        await poll();
        await sleep(POLL_MS, signal);
      }
    })();

    return () => ctrl.abort();
  }, [threadKey]);

  const loadOlder = useCallback(async () => {
    const key = keyRef.current;
    const first = stateRef.current.messages[0];
    if (!key || !first || !stateRef.current.hasMore) return;
    const page = await fetchChatPage(key, { beforeId: first.id, limit: 50 });
    if (!page || keyRef.current !== key) return;
    setState((s) => ({
      ...s,
      messages: mergeChatMessages(s.messages, page.messages),
      hasMore: page.has_more,
    }));
  }, []);

  const send = useCallback(
    async (content: string, lane: 'auto' | ChatLane, decisionId?: string): Promise<boolean> => {
      const key = keyRef.current;
      if (!key || !content.trim()) return false;
      setSending(true);
      setSendError(null);
      const res = await sendChatMessage(key, {
        content,
        lane,
        ...(decisionId ? { decision_id: decisionId } : {}),
      });
      setSending(false);
      if (!res.ok) {
        setSendError(sendErrorText(res.status, res.detail));
        return false;
      }
      return true;
    },
    [],
  );

  const stop = useCallback(async () => {
    const key = keyRef.current;
    if (!key) return;
    await stopChat(key);
  }, []);

  return {
    thread: state.thread,
    messages: state.messages,
    issue: state.issue,
    desktopOnline: state.desktopOnline,
    hasMore: state.hasMore,
    loading,
    error: sendError ?? loadError,
    connection,
    sending,
    loadOlder,
    send,
    stop,
  };
}
