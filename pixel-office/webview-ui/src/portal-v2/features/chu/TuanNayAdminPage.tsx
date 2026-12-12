// typescript ~5.9 / src/portal-v2/features/chu/TuanNayAdminPage.tsx / Tuần này trong bảng điều khiển (máy tính và điện thoại): lịch tuần gọn, chỉ xem; duyệt trong cửa sổ bật lên

import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { BellRing, CalendarCheck2, X } from 'lucide-react';
import { useState } from 'react';

import { khoaNgay } from './baiLogic.js';
import type { TuanNay } from './chuApi.js';
import { DenTrangThaiTuDong } from './DenTrangThai.js';
import { TheQuangCaoHomNayTuDong } from './KhoiQuangCao.js';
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
  /** Gỡ một bài đang hẹn khỏi lịch Facebook; trả lỗi để hiện (rỗng là xong). */
  onGoKhoiLich?: (maBai: string) => Promise<string>;
  /** Lời sửa điền sẵn cho ô Nhắn AI (bấm "Nhắn AI sửa" trong cửa sổ). */
  dienSan: string;
  onDongNhanAi: () => void;
}

/**
 * Mọi lối vào Tuần này (menu, link tin nhắn `?the=`, nút trên phiếu) mở trang này, cả trên điện thoại.
 * Trang chỉ xem: mỗi bài một dòng, nút "Xem & duyệt" mở cửa sổ duyệt bài. Đồng ý chỉ có một chỗ, trong cửa sổ đó.
 */
export function TuanNayAdminPage({ ctx }: { ctx: PortalV2Context }) {
  const lich = ctx.lichTuan;
  const duLieu = lich?.duLieu ?? null;
  // Chưa chọn thì theo hôm nay (qua nửa đêm tự sang ngày mới).
  const [ngayChon, setNgayChon] = useState<string | null>(null);

  return (
    <KhungTrang
      tieuDe="Tuần này"
      moTa="Bài Fanpage theo ngày"
      testId="trang-tuan-nay-quan-tri"
    >
      {/* Nút duyệt chỉ ở dải báo (trước đây lặp thêm ở đầu trang); cỡ chữ và bề ngang như các trang quản trị khác. */}
      <div className="w-full space-y-4 text-sm">
        <DenTrangThaiTuDong onDaDoi={lich?.onDaDoiTamDung} />
        <DaiBaoChoDuyet lich={lich} />
        {lich?.dienSan ? (
          <section className="space-y-2 rounded-lg border bg-card p-4" data-testid="tuan-nay-nhan-ai">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">Nhắn AI sửa bài</h2>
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
          <p className="rounded-lg border bg-card p-4 text-muted-foreground" data-testid="lich-tuan-dang-tai">
            {lich?.loiTai
              ? 'Em chưa tải được bài, em thử lại sau ít giây.'
              : 'Em đang tải bài tuần này…'}
          </p>
        ) : (
          <>
            {lich.loiTai ? (
              <p role="alert" className="text-sm text-destructive">
                Em chưa tải được bản mới nhất, em thử lại sau ít giây.
              </p>
            ) : null}
            <LichTuanGon
              duLieu={duLieu}
              now={lich.now}
              ngay={ngayChon ?? khoaNgay(new Date(lich.now).toISOString())}
              onChonNgay={setNgayChon}
              onXemBai={lich.onXemBai}
              onGoKhoiLich={lich.onGoKhoiLich}
            />
            <TamDungDangBai tamDung={duLieu.tam_dung} onDaGui={lich.onDaDoiTamDung} />
          </>
        )}
        <TheQuangCaoHomNayTuDong />
      </div>
    </KhungTrang>
  );
}

/** Bài chờ sớm nhất (theo giờ đăng) trong lô đang hiện, hoặc null. */
// eslint-disable-next-line react-refresh/only-export-components
export function baiChoSomNhat(duLieu: TuanNay | null): { gio_chu: string } | null {
  const cho = (duLieu?.bai ?? []).filter((b) => b.trang_thai === 'cho');
  if (cho.length === 0) return null;
  cho.sort((a, b) => Date.parse(a.gio_dang) - Date.parse(b.gio_dang));
  return cho[0];
}

/**
 * Dải báo to, đầu trang: còn bài chờ Đồng ý thì chủ thấy ngay số bài, hạn của bài sớm nhất và một nút duyệt.
 * Không có bài chờ thì một dòng xanh "đã duyệt hết", để chủ biết không còn gì phải làm.
 */
function DaiBaoChoDuyet({ lich }: { lich: LichTuanCtx | undefined }) {
  if (!lich || !lich.duLieu) return null;
  const som = baiChoSomNhat(lich.duLieu);
  if (lich.soCho <= 0 || !som) {
    return (
      <p
        data-testid="tuan-nay-het-cho"
        className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-800 dark:text-emerald-300"
      >
        Anh/chị đã xem hết bài của tuần. Có bài mới cần duyệt, trang này và cửa sổ duyệt sẽ báo ngay.
      </p>
    );
  }
  return (
    <section
      data-testid="tuan-nay-dai-cho-duyet"
      className="flex flex-wrap items-center gap-4 rounded-lg border border-amber-500/60 bg-amber-500/10 px-4 py-3"
    >
      <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-amber-500/20 text-amber-700 dark:text-amber-300">
        <BellRing className="size-4" aria-hidden="true" />
      </span>
      <div className="min-w-0 flex-1 space-y-0.5">
        <p className="text-base font-semibold">{`${lich.soCho} bài đang chờ anh/chị duyệt`}</p>
        <p className="text-sm text-muted-foreground">{`Bài sớm nhất đăng ${som.gio_chu}. Chưa duyệt thì bài không đăng.`}</p>
      </div>
      <Button
        type="button"
        className="w-full @2xl/main:w-auto"
        onClick={lich.onDuyetLanLuot}
        data-testid="tuan-nay-duyet-ngay"
      >
        <CalendarCheck2 />
        Duyệt ngay
      </Button>
    </section>
  );
}
