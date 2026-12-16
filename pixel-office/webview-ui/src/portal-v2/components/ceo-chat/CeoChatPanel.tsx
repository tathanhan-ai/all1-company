// typescript ~5.9 / src/portal-v2/components/ceo-chat/CeoChatPanel.tsx / "Trò chuyện với CEO": send directives, read the whole history (docs/24)
import { useHoSoChoDuyet } from '@v2/components/onboarding/interviewApi.js';
import { KhungDuyetHoSo } from '@v2/components/onboarding/TheDeXuat.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import { cn } from '@v2/lib/utils.js';
import { MessagesSquare, Send } from 'lucide-react';
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';

import {
  CEO_CHAT_PIN_PX,
  CEO_CHAT_POLL_MS,
  CEO_CHAT_PRESETS,
  CEO_CHAT_TOP_PX,
  type CeoChatItem,
  cleanSystemText,
  fetchCeoChatPage,
  formatChatTime,
  MAX_NEWER_ROUNDS,
  mergeChatItems,
  OPEN_APPROVALS_PRESET,
  outboxPollFloor,
  replyKindLabel,
  sendCeoDirective,
  systemKindLabel,
} from './ceoChatApi.js';
import { chonGoiY, GOI_Y_CHU, loiChoChuDoc, tinChoChu } from './tinChoChu.js';

export function CeoChatMessage({
  item,
  now,
  chiTinNguoi = false,
}: {
  item: CeoChatItem;
  now?: Date;
  /** Trang chủ shop: ẩn nhật ký máy, chữ to, xưng "em" và "anh/chị". */
  chiTinNguoi?: boolean;
}) {
  const time = formatChatTime(item.luc, now);
  if (chiTinNguoi) {
    const loi = loiChoChuDoc(item);
    if (loi === null) return null;
    const cuaChu = item.nguon === 'chu';
    return (
      <div
        className={cn('flex', cuaChu ? 'justify-end' : 'justify-start')}
        data-testid={cuaChu ? 'ceo-chat-msg-owner' : 'ceo-chat-msg-ceo'}
      >
        <div
          className={cn(
            'max-w-[90%] rounded-xl px-3 py-2 text-[17px] text-foreground',
            cuaChu ? 'bg-primary/10' : 'border bg-background',
          )}
        >
          <p className="text-[16px] text-muted-foreground">
            <span className="font-semibold text-foreground">{cuaChu ? 'Anh/chị' : 'Em'}</span>
            {time ? ` · ${time}` : ''}
          </p>
          <p className="whitespace-pre-wrap break-words">{loi}</p>
          {cuaChu ? (
            <p className="mt-1 text-right text-[16px] text-muted-foreground">
              {item.da_nhan_luc
                ? `Em đã nhận lúc ${formatChatTime(item.da_nhan_luc, now)}`
                : 'Đang chờ em nhận'}
            </p>
          ) : null}
        </div>
      </div>
    );
  }
  if (item.nguon === 'he_thong') {
    return (
      <div className="flex justify-center" data-testid="ceo-chat-msg-system">
        <p className="line-clamp-2 max-w-[85%] text-center text-[11px] text-muted-foreground">
          <span className="font-medium">{systemKindLabel(item.loai)}</span>
          {' · '}
          {cleanSystemText(item.noi_dung)}
          {time ? ` · ${time}` : ''}
        </p>
      </div>
    );
  }
  const mine = item.nguon === 'chu';
  return (
    <div className={cn('flex', mine ? 'justify-end' : 'justify-start')} data-testid={mine ? 'ceo-chat-msg-owner' : 'ceo-chat-msg-ceo'}>
      <div
        className={cn(
          'max-w-[85%] rounded-xl px-3 py-2 text-sm',
          mine ? 'bg-primary/10 text-foreground' : 'border bg-background text-foreground',
        )}
      >
        <div className="mb-1 flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
          <span className="font-semibold text-foreground">{mine ? 'Bạn' : 'CEO'}</span>
          {!mine ? (
            <Badge variant="secondary" className="h-4 px-1.5 text-[10px]">
              {replyKindLabel(item.loai)}
            </Badge>
          ) : item.loai === 'web_phong_van' ? (
            <Badge variant="outline" className="h-4 px-1.5 text-[10px]">
              Phỏng vấn
            </Badge>
          ) : null}
          {time ? <span>{time}</span> : null}
        </div>
        <p className="whitespace-pre-wrap break-words">{item.noi_dung}</p>
        {mine ? (
          <p className="mt-1 text-right text-[11px] text-muted-foreground">
            {item.da_nhan_luc ? `CEO đã nhận lúc ${formatChatTime(item.da_nhan_luc, now)}` : 'Đang chờ CEO nhận'}
          </p>
        ) : null}
      </div>
    </div>
  );
}

export interface CeoChatPanelProps {
  onOpenApprovals: () => void;
  /** Trang chủ shop: chỉ lời người đọc được, gợi ý của chủ shop, nút to. */
  chiTinNguoi?: boolean;
  /** Ô nhắn điền sẵn (trang chủ shop). */
  prefill?: string;
  /** Mở chọn ảnh khi chủ bấm gợi ý gửi ảnh. */
  onGuiAnh?: () => void;
  /** Đang gửi ảnh: khóa gợi ý gửi ảnh để không gửi trùng. */
  dangGuiAnh?: boolean;
  /** Kết quả gửi ảnh chọn từ gợi ý, hiện ngay cạnh nút chủ vừa bấm. */
  thongBaoAnh?: { ok: boolean; chu: string } | null;
}

export function CeoChatPanel({
  onOpenApprovals,
  chiTinNguoi = false,
  prefill = '',
  onGuiAnh,
  dangGuiAnh = false,
  thongBaoAnh,
}: CeoChatPanelProps) {
  const hoSoCho = useHoSoChoDuyet();
  const [items, setItems] = useState<CeoChatItem[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [hasOlder, setHasOlder] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [online, setOnline] = useState<boolean | null>(null);
  const [draft, setDraft] = useState(prefill);
  const [sending, setSending] = useState(false);
  const [note, setNote] = useState('');

  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);
  const itemsRef = useRef<CeoChatItem[]>([]);
  const olderRef = useRef<{ truoc_o: number | null; truoc_r: number | null }>({ truoc_o: null, truoc_r: null });
  const newestRef = useRef<{ sau_o: number; sau_r: number }>({ sau_o: 0, sau_r: 0 });
  const pinnedRef = useRef(true);
  const restoreRef = useRef<{ height: number; top: number } | null>(null);
  const pollingRef = useRef(false);

  const apply = useCallback((incoming: CeoChatItem[]) => {
    const next = mergeChatItems(itemsRef.current, incoming);
    itemsRef.current = next;
    setItems(next);
  }, []);

  const pollNewer = useCallback(async () => {
    if (pollingRef.current) return;
    pollingRef.current = true;
    try {
      for (let round = 0; round < MAX_NEWER_ROUNDS; round += 1) {
        const page = await fetchCeoChatPage({
          sau_o: outboxPollFloor(itemsRef.current, newestRef.current.sau_o),
          sau_r: newestRef.current.sau_r,
        });
        if (!page?.ok) return;
        if (page.truc_ban) setOnline(page.truc_ban.online);
        if (page.tin.length > 0) apply(page.tin);
        newestRef.current = {
          sau_o: Math.max(newestRef.current.sau_o, page.con_tro.sau_o ?? 0),
          sau_r: Math.max(newestRef.current.sau_r, page.con_tro.sau_r ?? 0),
        };
        if (!page.con_moi) return;
      }
    } finally {
      pollingRef.current = false;
    }
  }, [apply]);

  useEffect(() => {
    let alive = true;
    void (async () => {
      const page = await fetchCeoChatPage({});
      if (!alive) return;
      setLoaded(true);
      if (!page?.ok) return;
      if (page.truc_ban) setOnline(page.truc_ban.online);
      olderRef.current = { truoc_o: page.con_tro.truoc_o, truoc_r: page.con_tro.truoc_r };
      newestRef.current = { sau_o: page.con_tro.sau_o ?? 0, sau_r: page.con_tro.sau_r ?? 0 };
      setHasOlder(Boolean(page.con_cu));
      apply(page.tin);
    })();
    const timer = setInterval(() => void pollNewer(), CEO_CHAT_POLL_MS);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [apply, pollNewer]);

  // Older messages go on top without moving what the owner is reading; new ones follow only when pinned.
  useLayoutEffect(() => {
    const el = listRef.current;
    if (!el) return;
    const restore = restoreRef.current;
    if (restore) {
      el.scrollTop = el.scrollHeight - restore.height + restore.top;
      restoreRef.current = null;
    } else if (pinnedRef.current) {
      el.scrollTop = el.scrollHeight;
    }
  }, [items]);

  const loadOlder = async () => {
    const el = listRef.current;
    if (loadingOlder || !hasOlder) return;
    setLoadingOlder(true);
    try {
      const page = await fetchCeoChatPage(olderRef.current);
      if (!page?.ok) return;
      olderRef.current = { truoc_o: page.con_tro.truoc_o, truoc_r: page.con_tro.truoc_r };
      setHasOlder(Boolean(page.con_cu));
      if (el) restoreRef.current = { height: el.scrollHeight, top: el.scrollTop };
      apply(page.tin);
    } finally {
      setLoadingOlder(false);
    }
  };

  const send = async (raw: string) => {
    const text = raw.trim();
    if (!text || sending) return;
    if (!chiTinNguoi && text === OPEN_APPROVALS_PRESET) {
      onOpenApprovals();
      return;
    }
    setSending(true);
    try {
      const res = await sendCeoDirective(text);
      if (res.ok) {
        // The header already says whether the Trực ban is on duty; the note is only for failures.
        setDraft('');
        setNote('');
        pinnedRef.current = true;
        await pollNewer();
      } else {
        setNote(
          chiTinNguoi
            ? 'Chưa gửi được, anh/chị bấm lại giúp em.'
            : res.data.detail || 'Chưa gửi được, thử lại.',
        );
      }
    } finally {
      setSending(false);
    }
  };

  // Ô điền sẵn: đặt con trỏ ở cuối để chủ gõ tiếp ngay.
  useEffect(() => {
    const el = inputRef.current;
    if (!el || !prefill) return;
    el.focus();
    el.setSelectionRange(prefill.length, prefill.length);
  }, [prefill]);

  if (chiTinNguoi) {
    const hienThi = tinChoChu(items);
    // Mới có phần điền sẵn, chưa gõ gì thêm thì chưa cho gửi.
    const chuaGo = !draft.trim() || draft.trim() === prefill.trim();
    return (
      <div className="space-y-3 rounded-xl border bg-card p-3" data-testid="ceo-chat-panel">
        <h2 className="text-lg font-bold">Nhắn cho em</h2>
        {online === null ? null : (
          <p className="text-[16px] text-muted-foreground">
            {online
              ? 'Em đang trực, anh/chị nhắn là em nhận ngay.'
              : 'Em đang bận. Tin của anh/chị được giữ lại, em đọc ngay khi rảnh.'}
          </p>
        )}
        <KhungDuyetHoSo ds={hoSoCho} tieuDe="Chờ anh/chị duyệt" lon />
        <div
          ref={listRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < CEO_CHAT_PIN_PX;
            if (el.scrollTop < CEO_CHAT_TOP_PX) void loadOlder();
          }}
          className="max-h-[50dvh] min-h-40 space-y-2 overflow-y-auto rounded-lg border bg-muted/20 p-2"
          data-testid="ceo-chat-list"
        >
          {hasOlder ? (
            <button
              type="button"
              disabled={loadingOlder}
              onClick={() => void loadOlder()}
              className="min-h-12 w-full text-[16px] underline"
              data-testid="ceo-chat-older"
            >
              {loadingOlder ? 'Đang tải…' : 'Xem tin cũ hơn'}
            </button>
          ) : null}
          {loaded && hienThi.length === 0 ? (
            <p className="py-6 text-center text-[16px] text-muted-foreground">
              Chưa có tin nào. Anh/chị nhắn cho em ở ô dưới.
            </p>
          ) : null}
          {hienThi.map((item) => (
            <CeoChatMessage key={item.khoa} item={item} chiTinNguoi />
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          {GOI_Y_CHU.map((nhan) => (
            <button
              key={nhan}
              type="button"
              disabled={sending || (dangGuiAnh && chonGoiY(nhan).loai === 'anh')}
              onClick={() => {
                const goiY = chonGoiY(nhan);
                if (goiY.loai === 'anh') {
                  onGuiAnh?.();
                  return;
                }
                setDraft(goiY.chu);
                inputRef.current?.focus();
              }}
              className="min-h-12 rounded-full border bg-muted/35 px-4 text-[16px] font-medium"
            >
              {nhan}
            </button>
          ))}
        </div>
        {dangGuiAnh ? (
          <p role="status" className="font-semibold">
            Đang gửi ảnh…
          </p>
        ) : thongBaoAnh ? (
          <p
            role={thongBaoAnh.ok ? 'status' : 'alert'}
            className={thongBaoAnh.ok ? 'font-semibold' : 'font-semibold text-destructive'}
          >
            {thongBaoAnh.chu}
          </p>
        ) : null}
        <textarea
          ref={inputRef}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          rows={3}
          aria-label="Lời nhắn cho em"
          placeholder="Anh/chị nhắn cho em ở đây…"
          className="w-full rounded-xl border bg-background px-3 py-2 text-[17px]"
          data-testid="ceo-chat-input"
        />
        <button
          type="button"
          disabled={sending || chuaGo}
          onClick={() => void send(draft)}
          className="min-h-12 w-full rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-50"
          data-testid="ceo-chat-send"
        >
          {sending ? 'Đang gửi…' : 'Gửi cho em'}
        </button>
        {note ? (
          <p role="alert" className="font-semibold text-destructive" data-testid="ceo-chat-note">
            {note}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <Card className="py-3.5" data-testid="ceo-chat-panel">
      <CardHeader className="pb-1.5">
        <CardTitle className="flex items-center gap-2 text-sm font-semibold">
          <MessagesSquare className="size-4 text-primary" aria-hidden="true" />
          Trò chuyện với CEO
        </CardTitle>
        <CardDescription className="text-xs">
          {online === null
            ? 'Mọi chỉ đạo và câu trả lời của CEO được lưu lại ở đây.'
            : online
              ? 'Trực ban đang trực: CEO nhận tin trong vài giây.'
              : 'Trực ban chưa online: tin được xếp hàng, CEO nhận khi Claude Desktop sẵn sàng.'}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2.5">
        <KhungDuyetHoSo ds={hoSoCho} tieuDe="Chờ anh/chị duyệt" />
        <div
          ref={listRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < CEO_CHAT_PIN_PX;
            if (el.scrollTop < CEO_CHAT_TOP_PX) void loadOlder();
          }}
          className="h-72 space-y-2 overflow-y-auto rounded-lg border bg-muted/20 p-3"
          data-testid="ceo-chat-list"
        >
          {hasOlder ? (
            <div className="flex justify-center">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-7 text-xs"
                disabled={loadingOlder}
                onClick={() => void loadOlder()}
                data-testid="ceo-chat-older"
              >
                {loadingOlder ? 'Đang tải…' : 'Xem tin cũ hơn'}
              </Button>
            </div>
          ) : null}
          {loaded && items.length === 0 ? (
            <p className="py-8 text-center text-xs text-muted-foreground">
              Chưa có tin nào. Gõ chỉ đạo đầu tiên cho CEO ở dưới.
            </p>
          ) : null}
          {items.map((item) => (
            <CeoChatMessage key={item.khoa} item={item} />
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.nativeEvent.isComposing) void send(draft);
            }}
            placeholder="Gõ chỉ đạo cho CEO (VD: Dồn lực 3 bài mở bán cuối tuần)…"
            className="h-9 min-w-60 flex-1 text-sm"
            data-testid="ceo-chat-input"
          />
          <Button
            type="button"
            size="sm"
            disabled={sending || !draft.trim()}
            onClick={() => void send(draft)}
            className="h-9 gap-1.5"
            data-testid="ceo-chat-send"
          >
            <Send className="size-3.5" aria-hidden="true" />
            <span>Gửi CEO</span>
          </Button>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-muted-foreground">Hỏi nhanh 1 chạm:</span>
          {CEO_CHAT_PRESETS.map((label) => (
            <button
              key={label}
              type="button"
              disabled={sending}
              onClick={() => void send(label)}
              className="rounded-full border bg-muted/35 px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:border-primary/40 hover:bg-primary/8"
            >
              {label}
            </button>
          ))}
        </div>
        {note ? <p className="text-xs text-muted-foreground" data-testid="ceo-chat-note">{note}</p> : null}
      </CardContent>
    </Card>
  );
}
