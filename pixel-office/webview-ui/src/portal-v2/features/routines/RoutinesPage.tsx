// Lịch tự chạy: việc văn phòng tự làm theo giờ (mỗi ngày, theo tuần) và vòng đăng bài Fanpage mỗi tuần (chỉ đọc).
import { getJson } from '@v2/api/portalApi.js';
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { Bot, CalendarClock, CalendarDays, Megaphone } from 'lucide-react';
import { type ReactNode, useEffect, useState } from 'react';

import { boGioCuoi, buocVongTuan, chiaLich, gioTuMoTa, type LichRow } from './lichLogic.js';

interface LichPayload {
  ok?: boolean;
  lich?: LichRow[];
  vong_tuan?: string[];
}

interface KetQuaTaiLich {
  data: LichPayload | null;
  failed: boolean;
}

/** `getJson` trả `null` khi lỗi (không ném): coi là tải hỏng thay vì "Đang tải…" mãi. */
// eslint-disable-next-line react-refresh/only-export-components
export function trangThaiTaiLich(d: LichPayload | null): KetQuaTaiLich {
  return d ? { data: d, failed: false } : { data: null, failed: true };
}

// eslint-disable-next-line react-refresh/only-export-components
export { gioTuMoTa };

function DongViec({ r, gio, tenVai }: { r: LichRow; gio: string | null; tenVai: string }) {
  return (
    <li data-testid={`routine-${r.ma}`} className="flex items-start gap-4 px-4 py-3">
      <div className="w-16 shrink-0 pt-0.5">
        {gio ? (
          <span className="font-mono text-base font-semibold tabular-nums">{gio}</span>
        ) : (
          <CalendarDays className="size-5 text-muted-foreground" aria-hidden="true" />
        )}
      </div>
      <div className="min-w-0 flex-1 space-y-1">
        <p className="text-[15px] leading-snug">{boGioCuoi(r.mo_ta)}</p>
        <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <Bot className="size-3.5" aria-hidden="true" />
            {tenVai}
          </span>
          <span className="rounded border bg-muted/40 px-1.5 py-px font-mono text-[11px]">{r.ky_nang}</span>
        </p>
      </div>
    </li>
  );
}

function Nhom({
  tieuDe,
  icon,
  children,
}: {
  tieuDe: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <section aria-label={tieuDe} className="space-y-2">
      <h2 className="flex items-center gap-2 text-sm font-semibold">
        {icon}
        {tieuDe}
      </h2>
      <ul className="divide-y overflow-hidden rounded-xl border bg-card">{children}</ul>
    </section>
  );
}

export function RoutinesPage({ ctx }: { ctx: PortalV2Context }) {
  const [data, setData] = useState<LichPayload | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    getJson<LichPayload>('/api/v5/lich-tu-chay')
      .then((d) => {
        if (!alive) return;
        const kq = trangThaiTaiLich(d);
        setData(kq.data);
        setFailed(kq.failed);
      })
      .catch(() => alive && setFailed(true));
    return () => {
      alive = false;
    };
  }, []);

  const tenVai = (slug: string): string =>
    ctx.fullRoster?.find((r) => r.slug === slug)?.display_name ?? slug;
  const { hangNgay, khac } = chiaLich(data?.lich ?? []);
  const vong = data?.vong_tuan ?? [];

  return (
    <KhungTrang
      testId="routines-page"
      tieuDe="Lịch tự chạy"
      moTa="Việc văn phòng tự làm theo giờ, kể cả khi anh/chị không mở máy"
      hanhDong={
        <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
          Chạy 24/7
        </span>
      }
    >
      <div className="mx-auto w-full max-w-3xl space-y-6">
        {failed ? (
          <p className="text-sm text-destructive">Không tải được lịch tự chạy.</p>
        ) : data === null ? (
          <p className="text-sm text-muted-foreground">Đang tải lịch tự chạy…</p>
        ) : (
          <>
            {hangNgay.length === 0 && khac.length === 0 ? (
              <p className="text-sm text-muted-foreground">Chưa có lịch tự chạy nào.</p>
            ) : null}
            {hangNgay.length > 0 ? (
              <Nhom tieuDe="Mỗi ngày" icon={<CalendarClock className="size-4 text-primary" aria-hidden="true" />}>
                {hangNgay.map((r) => (
                  <DongViec key={r.ma} r={r} gio={gioTuMoTa(r.mo_ta)} tenVai={tenVai(r.vai)} />
                ))}
              </Nhom>
            ) : null}
            {khac.length > 0 ? (
              <Nhom tieuDe="Theo tuần và khi cần" icon={<CalendarDays className="size-4 text-primary" aria-hidden="true" />}>
                {khac.map((r) => (
                  <DongViec key={r.ma} r={r} gio={null} tenVai={tenVai(r.vai)} />
                ))}
              </Nhom>
            ) : null}
            <section aria-label="Vòng đăng bài Fanpage mỗi tuần" className="space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold">
                <Megaphone className="size-4 text-primary" aria-hidden="true" />
                Vòng đăng bài Fanpage mỗi tuần
              </h2>
              {vong.length === 0 ? (
                <p className="text-sm text-muted-foreground">Chưa có bước nào.</p>
              ) : (
                <ol className="space-y-0 rounded-xl border bg-card px-4 py-2">
                  {vong.map((ma, i) => {
                    const b = buocVongTuan(ma);
                    return (
                      <li key={ma} data-testid={`vong-tuan-${ma}`} className="relative flex gap-3 py-2.5">
                        <span className="relative flex flex-col items-center">
                          <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
                            {i + 1}
                          </span>
                          {i < vong.length - 1 ? (
                            <span className="mt-1 w-px flex-1 bg-border" aria-hidden="true" />
                          ) : null}
                        </span>
                        <span className="min-w-0 space-y-0.5 pb-1">
                          <span className="block text-[15px] leading-snug">{b.ten}</span>
                          {b.khi ? <span className="block text-xs text-muted-foreground">{b.khi}</span> : null}
                        </span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </section>
            <p className="text-xs text-muted-foreground">
              Muốn đổi giờ một việc, anh/chị nhắn người cài đặt. Bài đăng vẫn chỉ lên Facebook khi anh/chị đã bấm Đồng ý.
            </p>
          </>
        )}
      </div>
    </KhungTrang>
  );
}
