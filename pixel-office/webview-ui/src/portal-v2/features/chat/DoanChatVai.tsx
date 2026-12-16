// typescript ~5.9 / src/portal-v2/features/chat/DoanChatVai.tsx / Thẻ Trò chuyện của một nhân sự: đoạn chat thật trong Claude Desktop
import { formatChatTime } from '@v2/components/ceo-chat/ceoChatApi.js';
import { Button } from '@v2/components/ui/button.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Send } from 'lucide-react';
import { Fragment, type ReactNode, useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';

import { agentThreadKey } from './chatApi.js';
import { composerKeyAction } from './chatComposer.js';
import { boDienSan, layDienSan, ngheDienSan, xemDienSan } from './dienSanChat.js';
import {
  cauTrangThai,
  gopTin,
  layTrangDoanChat,
  nhanVai,
  NHIP_HOI_DOAN_CHAT_MS,
  type TinChoNhan,
  type TinDoanChat,
  type TrangDoanChat,
} from './doanChatApi.js';

const GHIM_DUOI_PX = 80;
/** Lướt tới cách đầu khung chừng này thì tải tiếp tin cũ, để chữ đã có sẵn khi chủ lướt tới. */
const TAI_TRUOC_PX = 160;
/** Đoạn máy chạy dài có thể không có tin nào để hiện: lùi thêm tối đa chừng này trang mỗi lần lướt. */
const LUI_TOI_DA = 4;
const DINH_DANG_RE = /\*\*([^*\n]+)\*\*|`([^`\n]+)`|\[([^\]\n]+)\]\([^)\n]+\)/g;

/** Chữ đậm, mã ngắn và liên kết tệp trong câu trả lời. Liên kết chỉ mở được trong Claude Desktop nên hiện tên thôi. */
function chuCoDinhDang(chu: string): ReactNode[] {
  const ra: ReactNode[] = [];
  let tu = 0;
  for (const m of chu.matchAll(DINH_DANG_RE)) {
    if (m.index > tu) ra.push(chu.slice(tu, m.index));
    if (m[1] !== undefined) ra.push(<strong key={m.index}>{chuCoDinhDang(m[1])}</strong>);
    else if (m[2] !== undefined)
      ra.push(
        <code key={m.index} className="rounded bg-muted px-1 text-[0.9em]">
          {m[2]}
        </code>,
      );
    else ra.push(<Fragment key={m.index}>{m[3]}</Fragment>);
    tu = m.index + m[0].length;
  }
  if (tu < chu.length) ra.push(chu.slice(tu));
  return ra;
}

export function ChuCauTraLoi({ chu }: { chu: string }) {
  return <>{chuCoDinhDang(chu)}</>;
}

export function TinCuaDoan({ tin, ten, now }: { tin: TinDoanChat; ten: string; now?: Date }) {
  const gio = formatChatTime(tin.luc, now);
  if (tin.loai === 'danh_thuc' || tin.loai === 'loi') {
    return (
      <div className="flex justify-center" data-testid={`doan-chat-${tin.loai}`}>
        <p
          className={cn(
            'line-clamp-3 max-w-[85%] text-center text-xs',
            tin.loai === 'loi' ? 'text-red-600 dark:text-red-400' : 'text-muted-foreground',
          )}
        >
          {tin.loai === 'loi' ? 'Lượt này lỗi: ' : tin.tu ? <span className="font-medium">{tin.tu}: </span> : null}
          {tin.noi_dung}
          {gio ? ` · ${gio}` : ''}
        </p>
      </div>
    );
  }
  const cuaChu = tin.loai === 'chu';
  const cuaVai = tin.loai === 'vai';
  return (
    <div
      className={cn('flex', cuaVai ? 'justify-start' : 'justify-end')}
      data-testid={`doan-chat-${tin.loai}`}
    >
      <div
        className={cn(
          'max-w-[85%] rounded-xl px-3 py-2 text-sm text-foreground',
          cuaChu ? 'bg-primary/15' : cuaVai ? 'border bg-background' : 'border border-dashed bg-muted/40',
        )}
      >
        <p className="mb-0.5 text-xs text-muted-foreground">
          <span className="font-semibold text-foreground">
            {cuaChu ? 'Bạn' : cuaVai ? ten : tin.tu || 'Đồng nghiệp'}
          </span>
          {gio ? ` · ${gio}` : ''}
        </p>
        <p className="whitespace-pre-wrap break-words">{cuaVai ? <ChuCauTraLoi chu={tin.noi_dung} /> : tin.noi_dung}</p>
      </div>
    </div>
  );
}

export function TinDangCho({ tin, now }: { tin: TinChoNhan; now?: Date }) {
  return (
    <div className="flex justify-end" data-testid="doan-chat-cho-nhan">
      <div className="max-w-[85%] rounded-xl bg-primary/10 px-3 py-2 text-sm text-foreground">
        <p className="whitespace-pre-wrap break-words">{tin.noi_dung}</p>
        <p className="mt-1 text-right text-xs text-muted-foreground">
          Đang chờ nhận · {formatChatTime(tin.luc, now)}
        </p>
      </div>
    </div>
  );
}

export interface DoanChatVaiProps {
  slug: string;
  ten: string;
  phong?: string;
}

export function DoanChatVai({ slug, ten, phong }: DoanChatVaiProps) {
  const khoa = agentThreadKey(slug);
  const [tin, datTin] = useState<TinDoanChat[]>([]);
  const [trang, datTrang] = useState<TrangDoanChat | null>(null);
  const [matKetNoi, datMatKetNoi] = useState(false);
  const [conCu, datConCu] = useState(false);
  const [dangTaiCu, datDangTaiCu] = useState(false);
  const [nhap, datNhap] = useState(() => xemDienSan(khoa) ?? '');
  const [dangGui, datDangGui] = useState(false);
  const [loi, datLoi] = useState('');

  const khung = useRef<HTMLDivElement | null>(null);
  const moc = useRef<{ phien: string; truoc: number | null; sau: number | null }>({ phien: '', truoc: null, sau: null });
  const ghim = useRef(true);
  const giuCho = useRef<{ cao: number; tren: number } | null>(null);
  const dangHoi = useRef(false);
  const dangTai = useRef(false);

  // Nút "nhắn" ở nơi khác điền sẵn chữ: nhận lúc mở ô nhắn, hay khi ô nhắn đã đang mở.
  useEffect(() => {
    boDienSan(khoa);
    return ngheDienSan((k) => {
      if (k !== khoa) return;
      const chu = layDienSan(k);
      if (chu !== null) datNhap(chu);
    });
  }, [khoa]);

  const hoi = useCallback(async () => {
    if (dangHoi.current) return;
    dangHoi.current = true;
    try {
      const { phien, sau } = moc.current;
      const t = await layTrangDoanChat(slug, sau === null ? {} : { phien, sau });
      datMatKetNoi(!t?.ok);
      if (!t?.ok) return;
      datTrang(t);
      const tuDau = sau === null || t.lam_lai;
      if (tuDau) {
        moc.current = { phien: t.phien, truoc: t.truoc, sau: t.sau };
        datConCu(Boolean(t.con_cu));
        datTin(t.tin);
      } else {
        moc.current.sau = t.sau ?? sau;
        if (t.tin.length > 0) datTin((cu) => gopTin(cu, t.tin));
      }
    } finally {
      dangHoi.current = false;
    }
  }, [slug]);

  useEffect(() => {
    void hoi();
    const hen = setInterval(() => void hoi(), NHIP_HOI_DOAN_CHAT_MS);
    return () => clearInterval(hen);
  }, [hoi]);

  const choNhan = trang?.cho_nhan ?? [];
  const soCho = choNhan.length;
  // Tin cũ chèn lên trên không làm nhảy chỗ đang đọc; tin mới chỉ kéo xuống khi đang ở cuối.
  useLayoutEffect(() => {
    const el = khung.current;
    if (!el) return;
    const giu = giuCho.current;
    if (giu) {
      el.scrollTop = el.scrollHeight - giu.cao + giu.tren;
      giuCho.current = null;
    } else if (ghim.current) {
      el.scrollTop = el.scrollHeight;
    }
  }, [tin, soCho]);

  const taiCu = useCallback(async () => {
    if (dangTai.current || moc.current.truoc === null) return;
    dangTai.current = true;
    datDangTaiCu(true);
    try {
      for (let lan = 0; lan < LUI_TOI_DA; lan += 1) {
        const { phien, truoc } = moc.current;
        if (truoc === null) return;
        const t = await layTrangDoanChat(slug, { phien, truoc });
        if (!t?.ok || t.lam_lai) return;
        moc.current.truoc = t.truoc;
        datConCu(Boolean(t.con_cu));
        if (t.tin.length > 0) {
          const el = khung.current;
          if (el) giuCho.current = { cao: el.scrollHeight, tren: el.scrollTop };
          datTin((cu) => gopTin(cu, t.tin));
          return;
        }
        if (!t.con_cu) return;
      }
    } finally {
      dangTai.current = false;
      datDangTaiCu(false);
    }
  }, [slug]);

  // Trang đầu chưa đầy khung thì không có gì để lướt: tải tiếp cho tới khi đầy hoặc hết.
  useEffect(() => {
    const el = khung.current;
    if (el && conCu && el.clientHeight > 0 && el.scrollHeight <= el.clientHeight) void taiCu();
  }, [tin, conCu, taiCu]);

  const gui = async () => {
    const chu = nhap.trim();
    if (!chu || dangGui) return;
    datDangGui(true);
    try {
      const kq = await nhanVai(slug, chu);
      if (kq.ok) {
        datNhap((cu) => (cu.trim() === chu ? '' : cu));
        datLoi('');
        ghim.current = true;
        await hoi();
      } else {
        datLoi(
          kq.status === 403
            ? 'Chỉ chủ mới nhắn được. Mở lại trang bằng đường dẫn có mã của chủ.'
            : (typeof kq.data.detail === 'string' && kq.data.detail) || 'Chưa gửi được, thử lại.',
        );
      }
    } finally {
      datDangGui(false);
    }
  };

  const trangThai = trang?.trang_thai ?? 'nghi';
  return (
    <div
      data-testid="doan-chat-vai"
      className="flex h-[calc(100dvh-15rem)] min-h-96 flex-col overflow-hidden rounded-xl border bg-card text-card-foreground"
    >
      <header className="flex shrink-0 flex-wrap items-center gap-x-2 gap-y-1 border-b px-4 py-2.5">
        <span
          className={cn(
            'size-2.5 rounded-full',
            trangThai === 'dang_lam' ? 'bg-emerald-500' : trangThai === 'cho_lenh' ? 'bg-sky-500' : 'bg-muted-foreground/50',
          )}
          aria-hidden="true"
        />
        <h2 className="truncate text-sm font-semibold text-foreground">{ten}</h2>
        {phong ? <span className="truncate text-xs text-muted-foreground">· {phong}</span> : null}
        {trang?.link ? (
          <a className="ml-auto text-xs text-primary underline underline-offset-2" href={trang.link}>
            Mở trong Claude Desktop
          </a>
        ) : null}
      </header>

      <div
        ref={khung}
        onScroll={(e) => {
          const el = e.currentTarget;
          ghim.current = el.scrollHeight - el.scrollTop - el.clientHeight < GHIM_DUOI_PX;
          if (conCu && el.scrollTop < TAI_TRUOC_PX) void taiCu();
        }}
        className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4"
        data-testid="doan-chat-danh-sach"
      >
        {conCu ? (
          <p className="text-center text-xs text-muted-foreground" data-testid="doan-chat-con-cu">
            {dangTaiCu ? 'Đang tải tin cũ hơn…' : 'Lướt lên để xem tin cũ hơn'}
          </p>
        ) : null}
        {trang === null ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            {matKetNoi ? 'Chưa đọc được đoạn chat, đang thử lại.' : 'Đang tải đoạn chat…'}
          </p>
        ) : tin.length === 0 && soCho === 0 ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            {ten} chưa có tin nào. Nhắn việc cần nhờ ở ô bên dưới.
          </p>
        ) : null}
        {tin.map((t) => (
          <TinCuaDoan key={t.id} tin={t} ten={ten} />
        ))}
        {choNhan.map((t) => (
          <TinDangCho key={t.id} tin={t} />
        ))}
      </div>

      <div className="shrink-0 space-y-2 border-t bg-muted/40 p-3">
        <p className="text-xs text-muted-foreground" data-testid="doan-chat-trang-thai">
          {trang === null ? '' : matKetNoi ? 'Mất kết nối máy chủ, đang thử lại.' : cauTrangThai(trang, ten)}
        </p>
        {loi ? (
          <p role="alert" className="text-xs text-red-600 dark:text-red-400" data-testid="doan-chat-loi-gui">
            {loi}
          </p>
        ) : null}
        <div className="flex items-end gap-2">
          <Textarea
            data-testid="doan-chat-o-nhap"
            value={nhap}
            rows={2}
            aria-label={`Nhắn cho ${ten}`}
            placeholder={`Nhắn cho ${ten}… (Enter gửi, Shift+Enter xuống dòng)`}
            onChange={(e) => datNhap(e.target.value)}
            onKeyDown={(e) => {
              const viec = composerKeyAction({
                key: e.key,
                shiftKey: e.shiftKey,
                isComposing: e.nativeEvent.isComposing,
                keyCode: e.keyCode,
              });
              if (viec === 'send') {
                e.preventDefault();
                void gui();
              }
            }}
            className="max-h-40 min-h-[52px] flex-1 resize-none"
          />
          <Button
            type="button"
            size="sm"
            data-testid="doan-chat-gui"
            disabled={dangGui || !nhap.trim()}
            onClick={() => void gui()}
          >
            <Send className="size-3.5" />
            {dangGui ? 'Đang gửi…' : 'Gửi'}
          </Button>
        </div>
      </div>
    </div>
  );
}
