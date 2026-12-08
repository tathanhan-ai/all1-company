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
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const stateRef = useRef(state);
  stateRef.current = state;
  const keyRef = useRef(threadKey);
  keyRef.current = threadKey;
  const initialRef = useRef(initialPage ?? null);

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
    initialRef.current = null;
    const seeded = seed !== null && seed.thread.thread_key === key;
    if (seeded) {
      setState(fromPage(seed));
      setLoading(false);
    } else {
      setState(EMPTY);
      setLoading(true);
    }
    setError(null);

    const apply = (msgs: ChatMessage[]) => {
      if (signal.aborted || msgs.length === 0) return;
      setState((s) => ({ ...s, messages: mergeChatMessages(s.messages, msgs) }));
    };
    const lastId = () => {
      const list = stateRef.current.messages;
      return list.length ? list[list.length - 1].id : undefined;
    };
    const poll = async () => {
      const page = await fetchChatPage(key, { afterId: lastId() });
      if (signal.aborted || !page) return;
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
      const res = await fetch(chatUrl(key, 'stream', { after_id: lastId() }), {
        headers: buildStandaloneAuthHeaders({ Accept: 'text/event-stream' }),
        signal,
      });
      if (!res.ok || !res.body) throw new Error(`stream ${res.status}`);
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const out = parseSseChunk(buf);
        buf = out.rest;
        out.events.forEach(onEvent);
      }
    };

    void (async () => {
      if (!seeded) {
        const page = await fetchChatPage(key, { limit: 50 });
        if (signal.aborted) return;
        if (page) {
          setState(fromPage(page));
        } else {
          setError('Không tải được cuộc trò chuyện.');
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
      setError(null);
      const res = await sendChatMessage(key, {
        content,
        lane,
        ...(decisionId ? { decision_id: decisionId } : {}),
      });
      setSending(false);
      if (!res.ok) {
        setError(sendErrorText(res.status, res.detail));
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
    error,
    sending,
    loadOlder,
    send,
    stop,
  };
}
