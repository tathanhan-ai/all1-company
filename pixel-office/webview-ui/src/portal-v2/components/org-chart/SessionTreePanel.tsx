// typescript ~5.9 / src/portal-v2/components/org-chart/SessionTreePanel.tsx / Live tree of Claude Desktop chats: CEO → Phòng → thành viên
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { cn } from '@v2/lib/utils.js';
import { FolderOpen, MessagesSquare, RadioTower } from 'lucide-react';
import { useEffect, useState } from 'react';

import {
  AUTOMATIC_STEPS,
  countSessions,
  type DesktopConnection,
  fetchSessionTree,
  SESSION_TREE_POLL_MS,
  sessionStateMeta,
  type SessionStateTone,
  type SessionTreeNode,
  type SessionTreePayload,
} from './sessionTreeApi.js';

const TONE_DOT: Record<SessionStateTone, string> = {
  busy: 'bg-amber-500 animate-pulse',
  waiting: 'bg-emerald-500',
  idle: 'bg-sky-500',
  off: 'bg-muted-foreground/50',
  unknown: 'bg-muted-foreground/30',
};

function SessionRow({ node, depth }: { node: SessionTreeNode; depth: number }) {
  const meta = sessionStateMeta(node.trang_thai);
  return (
    <li data-testid={`session-node-${node.vai || node.ten}`}>
      <div
        className="flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-muted/40"
        style={{ paddingLeft: `${0.5 + depth * 1.25}rem` }}
      >
        <span className={cn('size-2 shrink-0 rounded-full', TONE_DOT[meta.tone])} />
        <span className="truncate text-sm font-medium text-foreground">{node.ten}</span>
        {node.truc_ban ? (
          <Badge className="h-5 gap-1 px-1.5 text-[10px]" data-testid="session-node-truc-ban">
            <RadioTower className="size-3" />
            Trực ban
          </Badge>
        ) : null}
        <span className="ml-auto shrink-0 text-[11px] text-muted-foreground">{meta.label}</span>
        {node.bo_nao ? (
          <Badge variant="outline" className="hidden h-5 px-1.5 text-[10px] sm:inline-flex">
            {node.bo_nao}
          </Badge>
        ) : null}
        {!node.local_id ? (
          <span className="hidden text-[10px] text-muted-foreground/70 md:inline">chưa có địa chỉ nhắn</span>
        ) : null}
      </div>
      {node.children.length > 0 ? (
        <ul>
          {node.children.map((child) => (
            <SessionRow key={child.local_id || child.ten} node={child} depth={depth + 1} />
          ))}
        </ul>
      ) : null}
    </li>
  );
}

function ConnectionNotice({ conn }: { conn: DesktopConnection }) {
  const automatic = AUTOMATIC_STEPS.has(conn.viec);
  const href = conn.viec === 'chua_nhan_ca' || !conn.link ? conn.mo_doan_chat_moi : conn.link;
  const label = conn.viec === 'chua_nhan_ca' || !conn.link ? 'Mở Claude Desktop (/truc-ban điền sẵn)' : 'Mở đoạn chat Trực ban';
  return (
    <div
      className={cn(
        'space-y-2 rounded-md border px-3 py-2 text-xs text-foreground',
        automatic ? 'border-sky-500/40 bg-sky-500/10' : 'border-amber-500/40 bg-amber-500/10',
      )}
      data-testid="desktop-connection-notice"
    >
      <p className="font-medium">{conn.ghi_chu}</p>
      {conn.watchdog?.lan_cuoi ? (
        <p className="text-muted-foreground">Watchdog kiểm lần cuối: {conn.watchdog.lan_cuoi.replace('T', ' ').replace('Z', ' UTC')}</p>
      ) : null}
      {href && conn.viec !== 'can_dang_nhap' ? (
        <div className="flex flex-wrap items-center gap-2">
          <Button asChild size="sm" variant={automatic ? 'outline' : 'default'} data-testid="desktop-connection-open">
            <a href={href}>{label}</a>
          </Button>
          <span className="text-muted-foreground">Nút chỉ mở được khi xem web ngay trên máy chạy Claude Desktop.</span>
        </div>
      ) : null}
    </div>
  );
}

export function SessionTreePanel() {
  const [data, setData] = useState<SessionTreePayload | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    const load = async () => {
      const res = await fetchSessionTree();
      if (!alive) return;
      if (res?.ok) {
        setData(res);
        setFailed(false);
      } else {
        setFailed(true);
      }
    };
    void load();
    const timer = setInterval(() => void load(), SESSION_TREE_POLL_MS);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, []);

  const total = data ? countSessions(data.cay) : 0;

  return (
    <Card className="py-4" data-testid="session-tree-panel">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm font-semibold">
          <MessagesSquare className="size-4 text-primary" />
          Đoạn chat trên Claude Desktop ({total})
        </CardTitle>
        <CardDescription className="flex flex-wrap items-center gap-1.5 text-xs">
          <FolderOpen className="size-3.5" />
          <span className="font-mono">{data?.thu_muc || '…'}</span>
          <span>· CEO và đoạn chat phòng nằm ngay dưới thư mục, thành viên nằm dưới phòng.</span>
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {data && !data.truc_ban.online && data.ket_noi && data.ket_noi.viec !== 'on' ? (
          <ConnectionNotice conn={data.ket_noi} />
        ) : null}
        {data && !data.truc_ban.online && !data.ket_noi ? (
          <p className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-foreground">
            Trực ban chưa online: mở đoạn chat CEO trong thư mục này trên Claude Desktop và gõ /truc-ban.
          </p>
        ) : null}
        {failed && !data ? (
          <p className="text-xs text-muted-foreground">Chưa đọc được sổ phiên. Thử lại sau vài giây.</p>
        ) : null}
        {data && total === 0 ? (
          <p className="text-xs text-muted-foreground">
            Chưa có đoạn chat nào trong sổ phiên. CEO tự ghi mình khi nhận ca; các phòng được mở sau khi chủ duyệt
            đội hình.
          </p>
        ) : null}
        {data && total > 0 ? (
          <ul className="space-y-0.5">
            {data.cay.map((node) => (
              <SessionRow key={node.local_id || node.ten} node={node} depth={0} />
            ))}
          </ul>
        ) : null}
      </CardContent>
    </Card>
  );
}
