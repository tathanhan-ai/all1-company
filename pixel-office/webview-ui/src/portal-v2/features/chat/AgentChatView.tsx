// typescript ~5.9 / src/portal-v2/features/chat/AgentChatView.tsx / Màn chat 1-1 với một nhân sự AI
import { cn } from '@v2/lib/utils.js';

import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { agentThreadKey, type ChatPage, type ChatThread } from './chatApi.js';
import { ChatThreadView } from './ChatThreadView.js';

export interface AgentChatViewProps {
  roleSlug: string;
  role?: RosterRoleItem;
  thread?: ChatThread | null;
  initialPage?: ChatPage | null;
}

export function AgentChatView({ roleSlug, role, thread, initialPage }: AgentChatViewProps) {
  const status = thread?.run_status ?? initialPage?.thread.run_status ?? 'idle';
  const dot =
    status === 'running'
      ? 'bg-emerald-400'
      : status === 'awaiting_desktop_chrome'
        ? 'bg-amber-400'
        : status === 'error'
          ? 'bg-red-400'
          : 'bg-muted-foreground/50';
  const name = role?.display_name ?? roleSlug;
  return (
    <div
      data-testid="agent-chat-view"
      className="flex h-[calc(100dvh-15rem)] min-h-96 flex-col overflow-hidden rounded-xl border bg-card text-card-foreground"
    >
      <header className="flex shrink-0 items-center gap-2 border-b px-4 py-2.5">
        <span className={cn('size-2.5 rounded-full', dot)} aria-hidden="true" />
        <h2 className="truncate text-sm font-semibold text-foreground">{name}</h2>
        {role?.department_name ? (
          <span className="truncate text-xs text-muted-foreground">· {role.department_name}</span>
        ) : null}
      </header>
      <ChatThreadView
        key={roleSlug}
        threadKey={agentThreadKey(roleSlug)}
        initialPage={initialPage}
        emptyHint={`Chưa có tin nào với ${name}. Gõ việc cần nhờ ở khung bên dưới.`}
      />
    </div>
  );
}
