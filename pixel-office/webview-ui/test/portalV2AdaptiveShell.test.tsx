// typescript ~5.9 / pixel-office/webview-ui/test/portalV2AdaptiveShell.test.tsx / vitest
import fs from 'node:fs';
import path from 'node:path';

import { PortalSidebar } from '@v2/components/layout/PortalSidebar.js';
import { OnboardingModalV2 } from '@v2/components/onboarding/OnboardingModalV2.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import {
  classifyViewportTier,
  resolveAutoSidebarOpen,
} from '@v2/hooks/useAdaptiveViewport.js';
import { PortalV2App } from '@v2/PortalV2App.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import { mauNganhBanDau } from '../src/crm/questions/OnboardingWizard.js';

describe('Stage 1 — Adaptive 4-tier Shell, Auto-collapse Sidebar, @container & Credenza', () => {
  it('classifies viewport widths into 4 canonical tiers (mobile, compact, desktop, wide)', () => {
    expect(classifyViewportTier(360)).toBe('mobile');
    expect(classifyViewportTier(639)).toBe('mobile');
    expect(classifyViewportTier(640)).toBe('compact');
    expect(classifyViewportTier(820)).toBe('compact');
    expect(classifyViewportTier(1079)).toBe('compact');
    expect(classifyViewportTier(1080)).toBe('desktop');
    expect(classifyViewportTier(1366)).toBe('desktop');
    expect(classifyViewportTier(1440)).toBe('wide');
    expect(classifyViewportTier(1920)).toBe('wide');
  });

  it('auto-collapses Sidebar to 48px icon rail in compact split-screen windows while respecting manual toggle', () => {
    expect(resolveAutoSidebarOpen('compact', null)).toBe(false);
    expect(resolveAutoSidebarOpen('desktop', null)).toBe(true);
    expect(resolveAutoSidebarOpen('wide', null)).toBe(true);
    expect(resolveAutoSidebarOpen('compact', true)).toBe(true);
    expect(resolveAutoSidebarOpen('desktop', false)).toBe(false);
  });

  it('switches Credenza cleanly between Desktop Dialog/Sheet and Mobile Vaul Bottom Drawer', () => {
    const desktopHtml = renderToStaticMarkup(
      <Credenza open forceMode="desktop" renderInlineForSsr>
        <CredenzaContent>
          <CredenzaHeader>
            <CredenzaTitle>Hộp thoại Máy tính</CredenzaTitle>
            <CredenzaDescription>Mô tả kiểm thử desktop</CredenzaDescription>
          </CredenzaHeader>
          <CredenzaBody>Nội dung thân hộp thoại</CredenzaBody>
          <CredenzaFooter>Chân nút bấm</CredenzaFooter>
        </CredenzaContent>
      </Credenza>,
    );
    expect(desktopHtml).toContain('data-credenza-mode="desktop"');
    expect(desktopHtml).toContain('Hộp thoại Máy tính');

    const mobileHtml = renderToStaticMarkup(
      <Credenza open forceMode="mobile" renderInlineForSsr>
        <CredenzaContent>
          <CredenzaHeader>
            <CredenzaTitle>Ngăn kéo Điện thoại</CredenzaTitle>
            <CredenzaDescription>Mô tả kiểm thử mobile</CredenzaDescription>
          </CredenzaHeader>
          <CredenzaBody>Nội dung vuốt ngón cái</CredenzaBody>
          <CredenzaFooter>Nút bấm đáy</CredenzaFooter>
        </CredenzaContent>
      </Credenza>,
    );
    expect(mobileHtml).toContain('data-credenza-mode="mobile"');
    expect(mobileHtml).toContain('Ngăn kéo Điện thoại');
    expect(mobileHtml).toContain('data-slot="drawer-handle"');
  });

  it('renders OnboardingModalV2 inside Credenza without legacy v1 .crm-modal classes', () => {
    const html = renderToStaticMarkup(
      <OnboardingModalV2
        open
        forceMode="mobile"
        renderInlineForSsr
        onComplete={vi.fn()}
        onSkip={vi.fn()}
      />,
    );
    expect(html).toContain('Thiết lập Doanh nghiệp AI');
    expect(html).toContain('Ăn uống &amp; Chuỗi F&amp;B');
    expect(html).not.toContain('crm-modal-backdrop');
    expect(html).not.toContain('crm-picker-dialog');
  });

  it('opens the industry step on the industry the company was created with', () => {
    const html = renderToStaticMarkup(
      <OnboardingModalV2
        open
        forceMode="mobile"
        renderInlineForSsr
        nganhMacDinh="phan-mem-ung-dung"
        onComplete={vi.fn()}
        onSkip={vi.fn()}
      />,
    );
    expect(html).toMatch(/data-nganh="phan-mem-ung-dung" data-selected="true"/);
    expect(html).toMatch(/data-nganh="an-uong" data-selected="false"/);
  });

  it('falls back to the first industry when the saved one is unknown', () => {
    expect(mauNganhBanDau('chua-chon').slug).toBe('an-uong');
    expect(mauNganhBanDau(undefined).slug).toBe('an-uong');
    expect(mauNganhBanDau('ban-hang-online').suggestedModules).toContain('tmdt');
  });

  it('marks PortalV2App main content region as a Tailwind v4 @container/main', () => {
    const html = renderToStaticMarkup(
      <PortalV2App
        activeSection="overview"
        viewLayout="crm"
        onViewLayoutChange={vi.fn()}
        onJumpToAgentDesk={vi.fn()}
      />,
    );
    expect(html).toContain('@container/main');
  });

  it('scopes mobile Sidebar Sheet portal with v2 tokens, bounded mobile width, and explicit close button', () => {
    const cssPath = path.resolve(
      import.meta.dirname,
      '../src/portal-v2/styles/portal-v2.css',
    );
    const css = fs.readFileSync(cssPath, 'utf8');
    expect(css).toContain("body[data-vn-v2='true'] [data-sidebar='sidebar']");
    expect(css).toContain(
      "body[data-vn-v2='true'][data-vn-v2-theme='dark'] [data-sidebar='sidebar']",
    );

    const sidebarHtml = renderToStaticMarkup(
      <SidebarProvider>
        <PortalSidebar
          activeView={{ kind: 'page', page: 'issues' }}
          onNavigate={vi.fn()}
          onNewIssue={vi.fn()}
          onOpenCommand={vi.fn()}
          viewLayout="crm"
          onViewLayoutChange={vi.fn()}
          onOpenOnboarding={vi.fn()}
          workspaces={[]}
          activeCompanySlug="vanphong-ai"
          onSwitchCompany={vi.fn()}
          roster={[]}
          duAn={[]}
          chatThreads={{}}
          onAddAgent={vi.fn()}
          onAddProject={vi.fn()}
          nhanSu={[]}
          badges={{ inboxCount: 2, openTasksCount: 2, dangChay: 0 }}
        />
      </SidebarProvider>,
    );
    expect(sidebarHtml).toContain('data-testid="mobile-sidebar-close-btn"');
    expect(sidebarHtml).toContain('data-testid="v2-portal-sidebar"');
  });
});
