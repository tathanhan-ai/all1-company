// typescript ~5.9 / pixel-office/webview-ui/src/crm/views/DepartmentsRosterView.tsx / Module 2: Departments & AI Roster
/* eslint-disable react-refresh/only-export-components */
import { useState } from 'react';

import { confirmRoleToggle } from '../../portal-v2/features/workforce/roleToggleCopy.js';
import {
  canDisableRosterRole,
  formatModelTierLabel,
  getSkillChipName,
  resolveSkillTrustLevel,
} from '../../vn/vnOfficeDrawerHelpers.js';
import { postJson } from '../crmApi.js';
import type { CrmSectionRenderContext } from '../CrmAppShell.js';
import {
  CANONICAL_SIX_DEPARTMENTS,
  type RosterRoleItem,
  type TrustRosterItem,
} from '../crmTypes.js';

export interface DepartmentRosterGroup {
  departmentName: string;
  headRole: RosterRoleItem | null;
  members: RosterRoleItem[];
}

export function groupRosterByCanonicalDepartments(
  roster: readonly RosterRoleItem[],
): DepartmentRosterGroup[] {
  const map = new Map<string, RosterRoleItem[]>();
  for (const dept of CANONICAL_SIX_DEPARTMENTS) {
    map.set(dept, []);
  }
  for (const role of roster) {
    const deptName = (role.department_name || 'Kỹ thuật').normalize('NFC').trim();
    const bucket = map.get(deptName);
    if (bucket) {
      bucket.push(role);
    } else {
      map.set(deptName, [role]);
    }
  }
  const out: DepartmentRosterGroup[] = [];
  for (const [departmentName, members] of map.entries()) {
    const headRole = members.find((m) => Boolean(m.is_department_head)) ?? members[0] ?? null;
    out.push({ departmentName, headRole, members });
  }
  return out;
}

export function DepartmentsRosterView({ ctx }: { ctx: CrmSectionRenderContext }) {
  const [busySlug, setBusySlug] = useState<string | null>(null);
  const groups = groupRosterByCanonicalDepartments(ctx.fullRoster);

  const trustBySlug = new Map<string, TrustRosterItem>();
  for (const tr of ctx.v4State?.trust_roster ?? []) {
    trustBySlug.set(tr.agent_slug, tr);
    if (tr.legacy_alias) {
      trustBySlug.set(tr.legacy_alias, tr);
    }
  }

  const toggleRoleActive = async (role: RosterRoleItem) => {
    if (!confirmRoleToggle(role.display_name || role.slug, !role.active)) return;
    setBusySlug(role.slug);
    if (role.active) {
      await postJson('/api/v4/roster/disable', { slug: role.slug });
    } else {
      await postJson('/api/v4/roster/enable', { slug: role.slug });
    }
    setBusySlug(null);
    await ctx.onRefresh();
  };

  const promoteRole = async (roleSlug: string, currentLevel: number) => {
    const target = Math.min(5, currentLevel + 1);
    setBusySlug(roleSlug);
    await postJson('/api/v4/trust/promote', {
      agent_slug: roleSlug,
      target_level: target,
      action_type: 'standard_work',
      ceo_override: true,
    });
    setBusySlug(null);
    await ctx.onRefresh();
  };

  const triggerCircuitBreaker = async (roleSlug: string) => {
    setBusySlug(roleSlug);
    await postJson('/api/v4/trust/incident', {
      agent_slug: roleSlug,
      incident_summary: 'Kiểm thử ngắt cầu chì tự chủ trên CRM',
      root_cause_type: 'skill_gap',
      proposed_fix: 'Bổ sung điều kiện kiểm tra vào SKILL.md',
    });
    setBusySlug(null);
    await ctx.onRefresh();
  };

  return (
    <div data-testid="crm-departments-view">
      <h2 className="crm-page-title">Sơ đồ 6 Phòng ban &amp; Nhân sự AI</h2>
      <p className="crm-page-desc">
        Quản trị cấu trúc phòng ban, bật/tắt vai module theo ngành, bậc tự chủ Lv.1–Lv.5 và nhảy
        thẳng tới bàn làm việc 2D/3D của từng nhân sự.
      </p>

      <div className="crm-grid-2">
        {groups.map((grp) => (
          <section
            key={grp.departmentName}
            className="crm-card"
            data-testid={`crm-dept-card-${grp.departmentName}`}
          >
            <div className="crm-card-header">
              <div>
                <h3 className="crm-card-title">{grp.departmentName}</h3>
                {grp.headRole ? (
                  <div style={{ fontSize: 12, opacity: 0.78, marginTop: 2 }}>
                    Trưởng phòng phụ trách: <strong>{grp.headRole.display_name}</strong>
                  </div>
                ) : null}
              </div>
              <span className="crm-badge" data-tone="primary">
                {grp.members.filter((m) => m.active).length}/{grp.members.length} đang bật
              </span>
            </div>

            {grp.members.map((role) => {
              const trust = trustBySlug.get(role.slug);
              const level = trust?.trust_level ?? 3;
              const seatUid =
                typeof role.visual_profile?.seat_uid === 'string'
                  ? role.visual_profile.seat_uid
                  : undefined;
              const skills = role.default_skills ?? [];

              return (
                <div
                  key={role.slug}
                  style={{
                    padding: '12px 0',
                    borderTop: '1px solid var(--crm-border)',
                    opacity: role.active ? 1 : 0.62,
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 8,
                      flexWrap: 'wrap',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                      <strong>{role.display_name}</strong>
                      {role.is_department_head ? (
                        <span className="crm-badge" data-tone="primary">
                          Trưởng phòng
                        </span>
                      ) : null}
                      <span className="crm-badge">{formatModelTierLabel(role.model)}</span>
                      <span
                        className="crm-badge"
                        data-tone={level >= 4 ? 'success' : level <= 2 ? 'warning' : 'primary'}
                      >
                        Lv.{level}
                      </span>
                    </div>

                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      {role.active ? (
                        <button
                          type="button"
                          className="crm-btn crm-btn-sm"
                          onClick={() => ctx.onJumpToAgentDesk(role.slug, seatUid)}
                        >
                          Xem bàn 2D/3D
                        </button>
                      ) : null}

                      {role.active && level < 5 ? (
                        <button
                          type="button"
                          className="crm-btn crm-btn-sm"
                          disabled={busySlug === role.slug}
                          onClick={() => void promoteRole(role.slug, level)}
                        >
                          Nâng Lv.{level + 1}
                        </button>
                      ) : null}

                      {role.active ? (
                        <button
                          type="button"
                          className="crm-btn crm-btn-sm"
                          disabled={busySlug === role.slug}
                          onClick={() => void triggerCircuitBreaker(role.slug)}
                        >
                          Ngắt cầu chì
                        </button>
                      ) : null}

                      {!role.active || canDisableRosterRole(role) ? (
                        <button
                          type="button"
                          className="crm-btn crm-btn-sm"
                          data-variant={role.active ? undefined : 'primary'}
                          disabled={busySlug === role.slug}
                          onClick={() => void toggleRoleActive(role)}
                        >
                          {role.active ? 'Tắt module' : 'Bật module'}
                        </button>
                      ) : (
                        <span className="crm-badge" data-tone="success">
                          Vai lõi
                        </span>
                      )}
                    </div>
                  </div>

                  {skills.length > 0 ? (
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 8 }}>
                      {skills.map((sk) => {
                        const skName = getSkillChipName(sk);
                        const skLv = resolveSkillTrustLevel(trust, sk);
                        return (
                          <span key={skName} className="crm-badge">
                            {skName} · Lv.{skLv}
                          </span>
                        );
                      })}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </section>
        ))}
      </div>
    </div>
  );
}
