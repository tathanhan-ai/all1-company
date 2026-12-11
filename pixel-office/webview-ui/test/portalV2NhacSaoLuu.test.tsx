// typescript ~5.9 / pixel-office/webview-ui/test/portalV2NhacSaoLuu.test.tsx / vitest
import { describe, expect, it } from 'vitest';

import type { BackupHubStatusPayload } from '../src/crm/crmTypes.js';
import { nhacSaoLuu } from '../src/portal-v2/features/overview/nhacSaoLuu.js';

function trangThai(github?: Partial<NonNullable<BackupHubStatusPayload['github']>>): BackupHubStatusPayload {
  return {
    ok: true,
    company_slug: 'all1',
    hub_url: '',
    hub_configured: false,
    token_configured: false,
    token_masked: '',
    snapshots: [],
    github: github
      ? {
          configured: true,
          repo: 'khach/bo-nho-ai',
          repo_url: 'https://github.com/khach/bo-nho-ai',
          branch: 'main',
          token_configured: true,
          token_masked: '••••',
          last_status: 'synced',
          ...github,
        }
      : undefined,
  };
}

describe('nhắc gắn kho sao lưu trên Tổng quan', () => {
  it('im khi chưa tải được trạng thái', () => {
    expect(nhacSaoLuu(null)).toBeNull();
  });

  it('nhắc gắn kho khi chưa gắn', () => {
    expect(nhacSaoLuu(trangThai())?.loai).toBe('chua_gan');
    expect(nhacSaoLuu(trangThai({ configured: false }))?.nut).toBe('Gắn kho sao lưu');
  });

  it('báo lỗi khi lần sao lưu gần nhất hỏng', () => {
    expect(nhacSaoLuu(trangThai({ last_status: 'failed' }))?.loai).toBe('loi');
    expect(nhacSaoLuu(trangThai({ last_status: 'partial_warning' }))?.loai).toBe('loi');
  });

  it('im khi đã gắn và sao lưu ổn', () => {
    expect(nhacSaoLuu(trangThai({ last_status: 'synced' }))).toBeNull();
    expect(nhacSaoLuu(trangThai({ last_status: 'never_synced' }))).toBeNull();
  });
});
