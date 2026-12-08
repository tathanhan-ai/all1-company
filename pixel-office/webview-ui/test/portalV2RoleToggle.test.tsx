// typescript ~5.9 / pixel-office/webview-ui/test/portalV2RoleToggle.test.tsx / vitest
// Turning a role on or off asks first: a stray tap once added a role to the team unnoticed (2026-12-06).
import { RoleToggleConfirm } from '@v2/features/workforce/RoleToggleConfirm.js';
import { roleToggleCopy } from '@v2/features/workforce/roleToggleCopy.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

describe('Role on/off confirmation', () => {
  it('says what changes and what the owner still has to do', () => {
    const on = roleToggleCopy('Sản xuất video', true);
    expect(on.title).toBe('Bật vai Sản xuất video?');
    expect(on.body).toContain('Làn Đỏ');
    expect(on.body).toContain('Mở đội ngay');
    expect(on.confirm).toBe('Bật vai');
    const off = roleToggleCopy('Sale', false);
    expect(off.confirm).toBe('Tắt vai');
    expect(off.body).toContain('không bị xoá');
  });

  it('renders nothing until a toggle is requested, then the question and two buttons', () => {
    const closed = renderToStaticMarkup(
      <RoleToggleConfirm request={null} renderInlineForSsr onConfirm={() => {}} onCancel={() => {}} />,
    );
    expect(closed).toBe('');
    const open = renderToStaticMarkup(
      <RoleToggleConfirm
        request={{ slug: 'san-xuat', name: 'Sản xuất video', nextActive: true }}
        renderInlineForSsr
        onConfirm={() => {}}
        onCancel={() => {}}
      />,
    );
    expect(open).toContain('Bật vai Sản xuất video?');
    expect(open).toContain('Huỷ');
    expect(open).toContain('data-testid="v2-role-toggle-confirm-btn"');
  });
});
