// typescript ~5.9 / src/portal-v2/features/chu/TuanNayAdminPage.tsx / Tuần này trong khung quản trị (máy tính): lịch tuần gọn, chỉ xem; duyệt trong cửa sổ bật lên

import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { CalendarCheck2, X } from 'lucide-react';

import { tomTatTuan } from './baiLogic.js';
import type { TuanNay } from './chuApi.js';
import { LichTuanGon } from './LichTuanGon.js';
import { NhanAiTab } from './NhanAiTab.js';
import { TamDungDangBai } from './TamDungDangBai.js';

/** Phần vỏ quản trị đưa xuống trang Tuần này: cùng lô tuần và cùng cửa sổ duyệt bài với thanh đầu trang. */
export interface LichTuanCtx {
  duLieu: TuanNay | null;
  loiTai: boolean;
  /** Mốc giờ của vỏ (quá giờ đăng, "Hôm nay"). */
  now: number;
  soCho: number;
  /** Mở cửa sổ duyệt bài đúng bài này. */
  onXemBai: (maBai: string) => void;
  /** Mở cửa sổ duyệt từ bài chờ sớm nhất (bỏ hết "Để sau"). */
  onDuyetLanLuot: () => void;
  onDaDoiTamDung: () => Promise<void>;
  /** Lời sửa điền sẵn cho ô Nhắn AI (bấm "Nhắn AI sửa" trong cửa sổ). */
  dienSan: string;
  onDongNhanAi: () => void;
}

/**
 * Trên máy tính, "Mở Tuần này" mở trang này thay vì sang trang chủ shop (một cột hẹp dành cho điện thoại, không thanh bên).
 * Trang chỉ xem: mỗi bài một dòng, nút "Xem & duyệt" mở cửa sổ duyệt bài. Đồng ý chỉ có một chỗ, trong cửa sổ đó.
 */
export function TuanNayAdminPage({ ctx }: { ctx: PortalV2Context }) {
  const lich = ctx.lichTuan;
  const duLieu = lich?.duLieu ?? null;

  return (
    <KhungTrang
      tieuDe="Tuần này"
      moTa="Bài Fanpage của tuần. Bấm Xem & duyệt để xem từng bài và đồng ý."
      testId="trang-tuan-nay-quan-tri"
      hanhDong={
        lich && lich.soCho > 0 ? (
          <Button type="button" onClick={lich.onDuyetLanLuot} data-testid="tuan-nay-duyet-lan-luot">
            <CalendarCheck2 />
            {`Duyệt lần lượt (${lich.soCho})`}
          </Button>
        ) : null
      }
    >
      <div className="w-full max-w-5xl space-y-5 text-[15px] leading-relaxed">
        {lich?.dienSan ? (
          <section className="space-y-2 rounded-xl border bg-card p-4" data-testid="tuan-nay-nhan-ai">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-[16px] font-semibold">Nhắn AI sửa bài</h2>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="size-8"
                aria-label="Đóng ô Nhắn AI"
                onClick={lich.onDongNhanAi}
              >
                <X className="size-4" />
              </Button>
            </div>
            <NhanAiTab key={lich.dienSan} ctx={ctx} prefill={lich.dienSan} />
          </section>
        ) : null}

        {!lich || !duLieu ? (
          <p className="rounded-xl border bg-card p-4 text-muted-foreground" data-testid="lich-tuan-dang-tai">
            {lich?.loiTai
              ? 'Em chưa tải được bài, em thử lại sau ít giây.'
              : 'Em đang tải bài tuần này…'}
          </p>
        ) : (
          <>
            <h2 className="text-[16px] font-semibold" data-testid="lich-tuan-tom-tat">
              {tomTatTuan(duLieu, lich.soCho)}
            </h2>
            {lich.loiTai ? (
              <p role="alert" className="text-sm text-destructive">
                Em chưa tải được bản mới nhất, em thử lại sau ít giây.
              </p>
            ) : null}
            <LichTuanGon duLieu={duLieu} now={lich.now} onXemBai={lich.onXemBai} />
            <TamDungDangBai gon tamDung={duLieu.tam_dung} onDaGui={lich.onDaDoiTamDung} />
          </>
        )}
      </div>
    </KhungTrang>
  );
}
