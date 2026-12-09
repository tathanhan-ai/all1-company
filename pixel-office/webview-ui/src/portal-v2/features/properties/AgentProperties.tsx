// typescript ~5.9 / src/portal-v2/features/properties/AgentProperties.tsx / Cột thuộc tính của một nhân sự AI
import { extractSeatUid } from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import type { ReactNode } from 'react';

import type { RosterRoleItem, TrustRosterItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import type { ChatThread } from '../chat/chatApi.js';

function runStatusLabel(status: ChatThread['run_status'] | undefined): string {
  if (status === 'running') return 'Đang chạy';
  if (status === 'awaiting_desktop_chrome') return 'Chờ Desktop';
  if (status === 'error') return 'Lỗi';
  return 'Rảnh';
}

function modelLabel(model: string | undefined): string {
  const raw = (model ?? '').trim();
  if (!raw) return 'Chưa rõ';
  const lower = raw.toLowerCase();
  if (lower.includes('opus')) return 'Opus';
  if (lower.includes('sonnet')) return 'Sonnet';
  if (lower.includes('haiku')) return 'Haiku';
  return raw;
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 py-2 text-sm">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd className="min-w-0 text-right text-foreground">{children}</dd>
    </div>
  );
}

export interface AgentPropertiesProps {
  roleSlug: string;
  role?: RosterRoleItem;
  trust?: TrustRosterItem;
  thread?: ChatThread | null;
  desktopOnline: boolean;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
}

export function AgentProperties({
  roleSlug,
  role,
  trust,
  thread,
  desktopOnline,
  onJumpToAgentDesk,
}: AgentPropertiesProps) {
  const skills = role?.default_skills ?? [];
  return (
    <div data-testid="agent-properties" className="space-y-3 p-3">
      <dl className="divide-y">
        <Row label="Trạng thái trực">{runStatusLabel(thread?.run_status)}</Row>
        <Row label="Kết nối Claude Desktop">{desktopOnline ? 'Đang mở' : 'Chờ bật'}</Row>
        <Row label="Phòng ban">{role?.department_name || 'Chưa rõ'}</Row>
        <Row label="Mô hình">{modelLabel(role?.model)}</Row>
        <Row label="Thang tin cậy">
          {trust ? `Lv.${trust.trust_level} ${trust.trust_label}` : 'Chưa có'}
        </Row>
      </dl>
      <div>
        <p className="mb-1.5 text-sm text-muted-foreground">Kỹ năng</p>
        {skills.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            {skills.map((s) => (
              <Badge key={s} variant="outline" className="font-normal">
                {s}
              </Badge>
            ))}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">Chưa có kỹ năng mặc định.</p>
        )}
      </div>
      <Button
        type="button"
        variant="outline"
        size="sm"
        className="w-full"
        data-testid="agent-jump-desk-btn"
        onClick={() => onJumpToAgentDesk(roleSlug, extractSeatUid(role?.visual_profile))}
      >
        Xem bàn làm việc 2D/3D ↗
      </Button>
    </div>
  );
}
