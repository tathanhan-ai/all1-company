// typescript ~5.9 / pixel-office/webview-ui/test/portalV2TeamOpen.test.tsx / vitest
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  teamOpenNotice,
  type TeamOpenStatus,
} from '@v2/components/org-chart/sessionTreeApi.js';
import { TeamOpenNotice } from '@v2/components/org-chart/TeamOpenBanner.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORTAL_APP = path.resolve(__dirname, '../src/portal-v2/PortalV2App.tsx');

function status(partial: Partial<TeamOpenStatus> = {}): TeamOpenStatus {
  return {
    doi_da_duyet: true,
    phong: [
      { phong: 'Chiến lược và Nội dung', doan_chat: 'Phòng Chiến lược và Nội dung', truong_phong: 'leader', da_mo: false },
      { phong: 'Hình ảnh và Video', doan_chat: 'Phòng Hình ảnh và Video', truong_phong: 'media', da_mo: false },
    ],
    con_thieu: ['Phòng Chiến lược và Nội dung', 'Phòng Hình ảnh và Video'],
    cho_mo_doi: true,
    nut: 'Mở đội ngay',
    ceo_local_id: 'local_abc',
    ceo_link: 'claude://claude.ai/epitaxy/local_abc',
    ...partial,
  };
}

describe('"Mở đội ngay" banner after the owner approves the team', () => {
  it('stays hidden while nothing waits for the owner', () => {
    expect(teamOpenNotice(null)).toBeNull();
    expect(teamOpenNotice(undefined)).toBeNull();
    expect(teamOpenNotice(status({ cho_mo_doi: false }))).toBeNull();
    expect(teamOpenNotice(status({ con_thieu: [] }))).toBeNull();
    expect(renderToStaticMarkup(<TeamOpenNotice status={status({ cho_mo_doi: false })} />)).toBe('');
  });

  it('names the missing department chats and the exact button of the CEO chat', () => {
    const notice = teamOpenNotice(status());
    expect(notice).not.toBeNull();
    expect(notice?.body).toContain('Phòng Chiến lược và Nội dung, Phòng Hình ảnh và Video');
    expect(notice?.body).toContain('"Mở đội ngay"');
    expect(notice?.link).toBe('claude://claude.ai/epitaxy/local_abc');
  });

  it('renders a link to the CEO chat, and no link when the CEO chat has no address yet', () => {
    const html = renderToStaticMarkup(<TeamOpenNotice status={status()} />);
    expect(html).toContain('data-testid="crm-team-open-banner"');
    expect(html).toContain('href="claude://claude.ai/epitaxy/local_abc"');
    expect(html).toContain('Mở đoạn chat CEO');

    const noLink = renderToStaticMarkup(<TeamOpenNotice status={status({ ceo_link: '', ceo_local_id: '' })} />);
    expect(noLink).toContain('data-testid="crm-team-open-banner"');
    expect(noLink).not.toContain('crm-team-open-ceo-link');
  });

  it('is mounted above every page of the portal', () => {
    const src = fs.readFileSync(PORTAL_APP, 'utf8');
    expect(src).toContain("import { TeamOpenBanner } from '@v2/components/org-chart/TeamOpenBanner.js';");
    expect(src).toMatch(/max-w-380">\s*<TeamOpenBanner \/>/);
  });
});
