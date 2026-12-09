// Kỹ năng: danh mục kỹ năng và đề xuất rieng-cong-ty.md đang chờ duyệt.
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

export function SkillsPage({ ctx }: { ctx: PortalV2Context }) {
  const pending = (ctx.skillProposals ?? []).filter((p) => p.status === 'pending');
  const rolesOf = (slug: string): string =>
    ctx.fullRoster
      .filter((r) => (r.default_skills ?? []).includes(slug))
      .map((r) => r.display_name)
      .join(', ') || '—';
  return (
    <KhungTrang testId="skills-page" tieuDe="Kỹ năng">
      {pending.length > 0 ? (
        <section aria-label="Đề xuất chờ duyệt" className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold">Đề xuất rieng-cong-ty.md đang chờ ({pending.length})</h2>
          <ul className="flex flex-col gap-1">
            {pending.map((p) => (
              <li
                key={p.proposal_code}
                className="flex items-center justify-between gap-3 rounded-lg border px-3 py-2 text-sm"
              >
                <span className="truncate">
                  {p.skill_slug}: {p.summary_title}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => ctx.onNavigateSection('approvals')}
                >
                  Xem ở Hộp thư
                </Button>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {ctx.skillsCatalog.length === 0 ? (
        <p className="text-sm text-muted-foreground">Chưa có kỹ năng nào.</p>
      ) : (
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs text-muted-foreground">
              <th className="py-1.5 pr-3">Kỹ năng</th>
              <th className="py-1.5 pr-3">Mô tả</th>
              <th className="py-1.5 pr-3">Vai</th>
              <th className="py-1.5" />
            </tr>
          </thead>
          <tbody>
            {ctx.skillsCatalog.map((s) => (
              <tr key={s.slug} data-testid={`skill-${s.slug}`} className="border-b align-top">
                <td className="py-1.5 pr-3 font-medium">{s.name}</td>
                <td className="py-1.5 pr-3">{s.description}</td>
                <td className="py-1.5 pr-3">{rolesOf(s.slug)}</td>
                <td className="py-1.5">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => ctx.onOpenSkillDoc?.(s.slug)}
                  >
                    Mở tài liệu
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </KhungTrang>
  );
}
