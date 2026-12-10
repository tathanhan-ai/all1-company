// typescript ~5.9 / src/portal-v2/features/chat/ChatThreadView.tsx / Danh sách tin, trạng thái chạy và khung nhập của một luồng chat (hai làn)
import { Button } from '@v2/components/ui/button.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Send, Square } from 'lucide-react';
import { type KeyboardEvent, useEffect, useRef, useState } from 'react';

import type { ChatLane, ChatMessage, ChatPage, ChatRunStatus } from './chatApi.js';
import { composerKeyAction, type LaneChoice, laneForSend, nextLaneChoice } from './chatComposer.js';
import { boDienSan, layDienSan, ngheDienSan, xemDienSan } from './dienSanChat.js';
import { type ConnectionState, useChatThread } from './useChatThread.js';

const LANE_CHROME_LABEL = 'Làn 2 · Chrome';
const LANE_CLI_LABEL = 'Làn 1 · CLI';
const RESULT_MAX_CHARS = 2000;

function runStatusText(status: ChatRunStatus | undefined): string | null {
  if (status === 'running') return 'Đang chạy…';
  if (status === 'awaiting_desktop_chrome') return 'Chờ Claude Desktop làm trong Chrome';
  if (status === 'error') return 'Lượt trước lỗi';
  return null;
}

function connectionText(connection: ConnectionState): string {
  if (connection === 'live') return 'Đang cập nhật trực tiếp';
  if (connection === 'polling') return 'Đang hỏi lại mỗi 3 giây';
  return 'Mất kết nối máy chủ';
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

function clip(text: string): string {
  return text.length > RESULT_MAX_CHARS ? `${text.slice(0, RESULT_MAX_CHARS)}…` : text;
}

export function ChatMessageItem({ message }: { message: ChatMessage }) {
  const isChrome = message.lane === 'desktop_chrome';
  const laneBadge = isChrome ? (
    <span className="rounded border border-amber-500/40 px-1 py-px text-[10px] text-amber-700 dark:text-amber-400">
      {LANE_CHROME_LABEL}
    </span>
  ) : null;
  const time = formatTime(message.created_at);

  if (message.sender_type === 'tool') {
    return (
      <div data-testid="chat-msg-tool" className="flex justify-start">
        <details className="max-w-[90%] rounded-md border bg-muted/30 px-2 py-1 text-xs text-muted-foreground">
          <summary className="cursor-pointer select-none">
            {message.kind === 'tool_result' ? 'Kết quả công cụ' : 'Gọi công cụ'}
            {laneBadge ? <span className="ml-2">{laneBadge}</span> : null}
          </summary>
          <pre className="mt-1 max-h-64 overflow-auto whitespace-pre-wrap break-words">
            {clip(message.content)}
          </pre>
        </details>
      </div>
    );
  }

  if (message.sender_type === 'system') {
    const isError = message.kind === 'error';
    const isHandoff = message.kind === 'chrome_handoff';
    return (
      <div
        data-testid="chat-msg-system"
        className="flex justify-center"
      >
        <div
          data-testid={isHandoff ? 'chat-msg-chrome' : undefined}
          className={cn(
            'max-w-[90%] whitespace-pre-wrap break-words rounded-md px-3 py-1.5 text-center text-xs',
            isError
              ? 'border border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-400'
              : isHandoff
                ? 'border border-amber-500/40 bg-amber-500/10 text-amber-500'
                : 'bg-muted/40 text-muted-foreground',
          )}
        >
          {laneBadge ? <div className="mb-0.5">{laneBadge}</div> : null}
          {message.content}
        </div>
      </div>
    );
  }

  const mine = message.sender_type === 'owner';
  return (
    <div
      data-testid={mine ? 'chat-msg-owner' : 'chat-msg-agent'}
      className={cn('flex', mine ? 'justify-end' : 'justify-start')}
    >
      <div
        className={cn(
          'max-w-[85%] rounded-xl px-3 py-2 text-sm',
          mine ? 'bg-primary/15 text-foreground' : 'border bg-muted/40 text-foreground',
        )}
      >
        <div className="mb-0.5 flex items-center gap-2 text-[11px] text-muted-foreground">
          <span>{mine ? 'Chủ shop' : message.sender_slug}</span>
          {laneBadge}
          {time ? <span>{time}</span> : null}
        </div>
        <p className="whitespace-pre-wrap break-words">{message.content}</p>
      </div>
    </div>
  );
}

export interface ChatThreadViewProps {
  threadKey: string;
  initialPage?: ChatPage | null;
  emptyHint?: string;
  className?: string;
}

export function ChatThreadView({
  threadKey,
  initialPage,
  emptyHint = 'Chưa có tin nào. Gõ tin đầu tiên bên dưới.',
  className,
}: ChatThreadViewProps) {
  const chat = useChatThread(threadKey, initialPage);
  const [draft, setDraft] = useState(() => xemDienSan(threadKey) ?? '');
  // Nút "Nhắn CEO" của thẻ "Cần anh/chị" điền sẵn "Về phiếu <mã>: ": nhận lúc mở ô nhắn, hay khi ô nhắn đã đang mở.
  useEffect(() => {
    boDienSan(threadKey);
    return ngheDienSan((k) => {
      if (k !== threadKey) return;
      const chu = layDienSan(k);
      if (chu !== null) setDraft(chu);
    });
  }, [threadKey]);
  const [lane, setLane] = useState<LaneChoice>('auto');
  const endRef = useRef<HTMLDivElement | null>(null);
  const lastId = chat.messages.length ? chat.messages[chat.messages.length - 1].id : 0;

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: 'end' });
  }, [lastId]);

  const status = chat.thread?.run_status;
  const running = status === 'running';
  const statusText = runStatusText(status);
  const canSend = !running && !chat.sending && draft.trim().length > 0;

  const submit = async () => {
    if (!canSend) return;
    const text = draft;
    const ok = await chat.send(text, laneForSend(lane));
    // Chỉ xóa khi ô vẫn đúng là tin vừa gửi (không xóa chữ chủ gõ thêm lúc đang gửi).
    if (ok) setDraft((cur) => (cur === text ? '' : cur));
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    const action = composerKeyAction({
      key: e.key,
      shiftKey: e.shiftKey,
      isComposing: e.nativeEvent.isComposing,
      keyCode: e.keyCode,
    });
    if (action === 'send') {
      e.preventDefault();
      void submit();
    }
  };

  const pickLane = (clicked: ChatLane) => setLane((cur) => nextLaneChoice(cur, clicked));

  return (
    <div className={cn('flex min-h-0 flex-1 flex-col', className)} data-testid="chat-thread-view">
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {chat.hasMore ? (
          <div className="flex justify-center">
            <Button
              type="button"
              variant="outline"
              size="sm"
              data-testid="chat-load-older"
              onClick={() => void chat.loadOlder()}
            >
              Xem tin cũ hơn
            </Button>
          </div>
        ) : null}
        {chat.loading ? (
          <p className="text-center text-xs text-muted-foreground">Đang tải cuộc trò chuyện…</p>
        ) : null}
        {!chat.loading && chat.messages.length === 0 ? (
          <p className="py-8 text-center text-sm text-muted-foreground">{emptyHint}</p>
        ) : null}
        {chat.messages.map((m) => (
          <ChatMessageItem key={m.id} message={m} />
        ))}
        <div ref={endRef} />
      </div>

      <div className="flex shrink-0 items-center justify-between gap-2 px-4 pb-1 text-[11px] text-muted-foreground">
        <span
          data-testid="chat-run-status"
          className={cn(status === 'error' && 'text-red-600 dark:text-red-400', running && 'text-emerald-600 dark:text-emerald-400')}
        >
          {statusText ?? ''}
        </span>
        <span data-testid="chat-connection">{connectionText(chat.connection)}</span>
      </div>

      <div data-testid="chat-composer" className="shrink-0 space-y-2 border-t bg-muted/40 p-3">
        {chat.error ? (
          <p data-testid="chat-send-error" role="alert" className="text-xs text-red-600 dark:text-red-400">
            {chat.error}
          </p>
        ) : null}
        <Textarea
          data-testid="chat-input"
          value={draft}
          rows={2}
          placeholder="Nhắn tin… (Enter gửi, Shift+Enter xuống dòng)"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          className="max-h-40 min-h-[52px] resize-none"
        />
        <div className="flex items-center justify-between gap-2">
          <div
            data-testid="chat-lane-toggle"
            role="group"
            aria-label="Chọn làn gửi"
            className="inline-flex overflow-hidden rounded-md border"
          >
            <button
              type="button"
              data-testid="chat-lane-cli"
              aria-pressed={lane === 'cli_stream'}
              onClick={() => pickLane('cli_stream')}
              className={cn(
                'px-2.5 py-1 text-xs',
                lane === 'cli_stream' ? 'bg-primary/20 text-foreground' : 'text-muted-foreground',
              )}
            >
              {LANE_CLI_LABEL}
            </button>
            <button
              type="button"
              data-testid="chat-lane-desktop"
              aria-pressed={lane === 'desktop_chrome'}
              onClick={() => pickLane('desktop_chrome')}
              className={cn(
                'border-l px-2.5 py-1 text-xs',
                lane === 'desktop_chrome'
                  ? 'bg-amber-500/20 text-foreground'
                  : 'text-muted-foreground',
              )}
            >
              {LANE_CHROME_LABEL}
            </button>
            {lane === 'auto' ? (
              <span
                data-testid="chat-lane-auto-hint"
                title="/dang-da-kenh-tu-dong sẽ đi Làn 2"
                className="border-l px-2 py-1 text-[11px] text-muted-foreground"
              >
                Tự chọn làn
              </span>
            ) : null}
          </div>
          <div className="flex items-center gap-2">
            {running ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                data-testid="chat-stop-btn"
                onClick={() => void chat.stop()}
              >
                <Square className="size-3.5" />
                Dừng
              </Button>
            ) : null}
            <Button
              type="button"
              size="sm"
              data-testid="chat-send-btn"
              disabled={!canSend}
              onClick={() => void submit()}
            >
              <Send className="size-3.5" />
              Gửi
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
