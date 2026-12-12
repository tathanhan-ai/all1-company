// typescript ~5.9 / pixel-office/webview-ui/test/portalV2HangThe.test.tsx / vitest
import { Tabs, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { expect, it } from 'vitest';

it('hàng thẻ thiếu chỗ thì xuống hàng, không giấu thẻ sau vuốt ngang', () => {
  // 12/12/2026: trên điện thoại, thẻ "Truy cập từ xa" của Cài đặt bị khuất bên phải, người mới không biết là có.
  const html = renderToStaticMarkup(
    <Tabs defaultValue="a">
      <TabsList>
        <TabsTrigger value="a">A</TabsTrigger>
      </TabsList>
    </Tabs>,
  );
  const hang = /data-slot="tabs-list"[^>]*class="([^"]*)"|class="([^"]*)"[^>]*data-slot="tabs-list"/.exec(html);
  const lop = hang?.[1] ?? hang?.[2] ?? '';
  expect(lop).toContain('flex-wrap');
  expect(lop).not.toContain('overflow-x-auto');
});
