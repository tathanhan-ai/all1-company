import './index.css';
// Bundled by Vite into the SPA's own CSS — the standalone server must serve
// every asset itself (no CDN).
import '@xterm/xterm/css/xterm.css';

import { ChanTrangTrang, ManHinhKhongCoQuyen } from '@v2/components/khoi-dong/ManHinhKhoiDong.js';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import { isBrowserRuntime, isE2E } from './runtime';
import { hienLoiKhoiDong, kiemQuyenTrang } from './transport/kiemQuyen.js';
import { serverToken } from './transport/serverToken.js';

const coMaTrongLink = serverToken !== null;

async function main() {
  // browserMock is for Vite dev mode only (UI prototyping without a server).
  // In standalone server mode, assets are loaded server-side and sent over WebSocket.
  if (isBrowserRuntime && import.meta.env.DEV) {
    const { initBrowserMock } = await import('./browserMock.js');
    await initBrowserMock();
  }
  const root = createRoot(document.getElementById('root')!);
  // Standalone page opened without `?token=`: the `pa_session` cookie may still carry privilege. A 401 means it
  // doesn't — say how to get back in instead of an office that can only fail (nothing privileged is unlocked here).
  if (isBrowserRuntime && !import.meta.env.DEV && !isE2E && !coMaTrongLink) {
    if ((await kiemQuyenTrang((url, init) => fetch(url, init), false)) === 'khong-co-quyen') {
      root.render(<ManHinhKhongCoQuyen />);
      return;
    }
  }
  // Loaded after the check, inside the try of `main()`: a module that throws while loading must not leave #root empty.
  const { default: App } = await import('./App.tsx');
  root.render(
    <StrictMode>
      <ChanTrangTrang coMaTrongLink={coMaTrongLink}>
        <App />
      </ChanTrangTrang>
    </StrictMode>,
  );
}

main().catch((err: unknown) => {
  console.error('[Webview] Khởi động giao diện lỗi:', err);
  hienLoiKhoiDong(document.getElementById('root'), coMaTrongLink);
});
