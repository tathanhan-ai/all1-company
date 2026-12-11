// typescript ~5.9 / pixel-office/webview-ui/test/portalV2GithubBackup.test.tsx / vitest TDD suite for Per-Company GitHub Cloud Backup UI & API
import {
  saveBackupConfigApi,
  testGithubBackupConnectionApi,
} from '@v2/api/portalApi.js';
import { KnowledgeBackupPage } from '@v2/features/knowledge-backup/KnowledgeBackupPage.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import { buildWikiLifecycleContext } from './portalV2WikiLifecycle.test.js';

describe('Portal v2 — Per-Company GitHub Cloud Backup & Token Expiry Alert', () => {
  it('renders GitHub Private Repo setup card, 3-step guide, synced links, and amber warning when token expires within 14 days', () => {
    const ctx = buildWikiLifecycleContext('wiki/ho-so-doanh-nghiep.md');
    ctx.backupStatus = {
      ok: true,
      company_slug: 'cty-demo',
      hub_url: '',
      hub_configured: false,
      token_configured: false,
      token_masked: '',
      github: {
        configured: true,
        repo: 'khach-hang/bo-nho-cty',
        repo_url: 'https://github.com/khach-hang/bo-nho-cty',
        branch: 'main',
        token_configured: true,
        token_masked: '••••••••',
        token_expires_at: '2026-12-10T00:00:00+00:00',
        token_days_remaining: 6,
        token_expiring_soon: true,
        last_status: 'synced',
        last_commit_sha: 'a1b2c3d4e5f6',
        last_commit_url: 'https://github.com/khach-hang/bo-nho-cty/commit/a1b2c3d4e5f6',
        last_release_url: 'https://github.com/khach-hang/bo-nho-cty/releases/tag/latest-backup',
        last_release_asset: 'vps-migrate-cty-demo-20261204.zip',
        last_synced_at: '2026-12-04T03:00:00+00:00',
        last_error: '',
      },
      snapshots: [],
    };

    const html = renderToStaticMarkup(
      <KnowledgeBackupPage ctx={ctx} defaultTab="backup_hub" />,
    );

    expect(html).toContain('Kho GitHub riêng');
    expect(html).toContain('Kiểm tra kết nối');
    expect(html).toContain('Sao lưu lên GitHub ngay');
    expect(html).toContain('khach-hang/bo-nho-cty');
    expect(html).toContain('còn 6 ngày');
    expect(html).toContain('Collaborators');
    expect(html).toContain('03:00 mỗi đêm');
    expect(html).toContain('https://github.com/khach-hang/bo-nho-cty/releases/tag/latest-backup');
  });

  it('sends typed requests to /api/v4/backup/github/test and /api/v4/backup/config', async () => {
    const fetchMock = vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
      const u = String(url);
      const parsedBody = init?.body ? JSON.parse(String(init.body)) : {};
      if (u === '/api/v4/backup/github/test') {
        return new Response(
          JSON.stringify({
            ok: true,
            repo: 'khach-hang/bo-nho-cty',
            can_push: true,
            token_days_remaining: 88,
            token_expiring_soon: false,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response(
        JSON.stringify({
          ok: true,
          github_configured: Boolean(parsedBody.github_repo),
          github_repo: parsedBody.github_repo,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const testRes = await testGithubBackupConnectionApi(
      {
        github_repo: 'https://github.com/khach-hang/bo-nho-cty',
        github_token: 'github_pat_test1234567890123456789012',
      },
      fetchMock as unknown as typeof fetch,
    );
    expect(testRes.ok).toBe(true);
    expect(testRes.data.repo).toBe('khach-hang/bo-nho-cty');

    const saveRes = await saveBackupConfigApi(
      {
        github_repo: 'khach-hang/bo-nho-cty',
        github_token: 'github_pat_test1234567890123456789012',
        github_branch: 'main',
      },
      fetchMock as unknown as typeof fetch,
    );
    expect(saveRes.ok).toBe(true);
    expect(saveRes.data.github_configured).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
