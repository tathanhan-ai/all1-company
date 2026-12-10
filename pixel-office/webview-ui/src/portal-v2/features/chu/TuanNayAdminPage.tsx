// typescript ~5.9 / src/portal-v2/features/chu/TuanNayAdminPage.tsx / Tuần này trong khung quản trị (máy tính): cùng thẻ bài như trang chủ shop, còn thanh bên

import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { useState } from 'react';

import { NhanAiTab } from './NhanAiTab.js';
import { TuanNayTab } from './TuanNayTab.js';

/**
 * Trên máy tính, "Mở Tuần này" mở trang này thay vì sang trang chủ shop (một cột hẹp dành cho điện thoại, không thanh bên).
 * Bấm "Sửa" một bài thì ô Nhắn AI hiện ngay bên dưới, điền sẵn lời sửa, không rời trang.
 */
export function TuanNayAdminPage({ ctx }: { ctx: PortalV2Context }) {
  const [dienSan, setDienSan] = useState('');
  const tenTrang =
    ctx.workspaces?.find((w) => w.slug === ctx.activeCompanySlug)?.display_name ?? 'Trang của anh/chị';

  return (
    <KhungTrang
      tieuDe="Tuần này"
      moTa="Bài Fanpage của tuần: xem kỹ từng bài và bấm Đồng ý"
      testId="trang-tuan-nay-quan-tri"
    >
      <div className="mx-auto w-full max-w-3xl space-y-4 text-[16px] leading-relaxed">
        <TuanNayTab tenTrang={tenTrang} onSua={setDienSan} onThayDoi={() => void ctx.onRefresh()} />
        {dienSan ? (
          <section className="space-y-2 rounded-xl border bg-card p-4" data-testid="tuan-nay-nhan-ai">
            <h2 className="text-[16px] font-semibold">Nhắn AI sửa bài</h2>
            <NhanAiTab key={dienSan} ctx={ctx} prefill={dienSan} />
          </section>
        ) : null}
      </div>
    </KhungTrang>
  );
}
