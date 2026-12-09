// Lịch tự chạy: bảng lịch chạy nền 24/7 và vòng tuần Fanpage (chỉ đọc).
import { getJson } from '@v2/api/portalApi.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { useEffect, useState } from 'react';

interface LichRow {
  ma: string;
  vai: string;
  ky_nang: string;
  mo_ta: string;
}

interface LichPayload {
  ok?: boolean;
  lich?: LichRow[];
  vong_tuan?: string[];
}

const GIO = /\b([01]?\d|2[0-3]):[0-5]\d\b/;

// eslint-disable-next-line react-refresh/only-export-components
export function gioTuMoTa(moTa: string): string {
  return GIO.exec(moTa)?.[0] ?? '—';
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

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function RoutinesPage(_props: { ctx: PortalV2Context }) {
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

  const lich = data?.lich ?? [];
  const vong = data?.vong_tuan ?? [];
  return (
    <div data-testid="routines-page" className="flex flex-col gap-6">
      <header className="flex items-center gap-2">
        <h1 className="text-lg font-semibold">Lịch tự chạy</h1>
        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-xs font-semibold text-emerald-600">
          24/7
        </span>
      </header>
      <p className="text-sm text-muted-foreground">
        Lịch chạy bằng Windows Task Scheduler; sửa lịch chưa làm trên web.
      </p>
      {failed ? (
        <p className="text-sm text-destructive">Không tải được lịch tự chạy.</p>
      ) : data === null ? (
        <p className="text-sm text-muted-foreground">Đang tải lịch tự chạy…</p>
      ) : lich.length === 0 ? (
        <p className="text-sm text-muted-foreground">Chưa có lịch tự chạy nào.</p>
      ) : (
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs text-muted-foreground">
              <th className="py-1.5 pr-3">Giờ</th>
              <th className="py-1.5 pr-3">Vai</th>
              <th className="py-1.5 pr-3">Kỹ năng</th>
              <th className="py-1.5">Mô tả</th>
            </tr>
          </thead>
          <tbody>
            {lich.map((r) => (
              <tr key={r.ma} data-testid={`routine-${r.ma}`} className="border-b align-top">
                <td className="py-1.5 pr-3 whitespace-nowrap">{gioTuMoTa(r.mo_ta)}</td>
                <td className="py-1.5 pr-3">{r.vai}</td>
                <td className="py-1.5 pr-3">{r.ky_nang}</td>
                <td className="py-1.5">{r.mo_ta}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <section aria-label="Vòng tuần Fanpage" className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold">Vòng tuần Fanpage</h2>
        {vong.length === 0 ? (
          <p className="text-sm text-muted-foreground">Chưa có bước nào.</p>
        ) : (
          <ol className="list-decimal pl-5 text-sm">
            {vong.map((b) => (
              <li key={b}>{b}</li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
