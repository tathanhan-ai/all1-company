// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/ActivityCharts.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/BieuDo14Ngay.tsx / Bốn biểu đồ cột 14 ngày (cột CSS)
import type { ReactNode } from 'react';

import type { NgayThongKe, TrangThai, UuTien } from '../../api/phieuApi.js';
import { coLuotChay, nhanNgay, tiLeNgay, tiLeTong } from '../../features/phieu/bieuDo.js';
import {
  COT_BANG,
  NHAN_TRANG_THAI,
  NHAN_UU_TIEN,
  THU_TU_UU_TIEN,
} from '../../features/phieu/trangThai.js';

interface Doan {
  mau: string;
  nhan: string;
  so: number;
}

const MAU_UU_TIEN: Record<UuTien, string> = {
  critical: '#dc2626',
  high: '#f97316',
  medium: '#eab308',
  low: '#3b82f6',
};

const MAU_TRANG_THAI: Record<TrangThai, string> = {
  backlog: '#a3a3a3',
  todo: '#3b82f6',
  in_progress: '#eab308',
  in_review: '#8b5cf6',
  blocked: '#f97316',
  done: '#22c55e',
  cancelled: '#737373',
};

const MAU_THANH_CONG = '#22c55e';
const MAU_LOI = '#ef4444';

function NhanNgayHang({ ngay }: { ngay: readonly NgayThongKe[] }) {
  return (
    <div className='mt-1.5 flex gap-[3px]'>
      {ngay.map((n, i) => (
        <div key={n.ngay} className='flex-1 text-center'>
          {i === 0 || i === 6 || i === 13 ? (
            <span className='text-[10px] tabular-nums text-muted-foreground'>{nhanNgay(n.ngay)}</span>
          ) : null}
        </div>
      ))}
    </div>
  );
}

function ChuThich({ muc }: { muc: { mau: string; nhan: string }[] }) {
  return (
    <div className='mt-2 flex flex-wrap gap-x-2.5 gap-y-0.5'>
      {muc.map((m) => (
        <span key={m.nhan} className='flex items-center gap-1 text-[10px] text-muted-foreground'>
          <span className='h-1.5 w-1.5 shrink-0 rounded-full' style={{ backgroundColor: m.mau }} />
          {m.nhan}
        </span>
      ))}
    </div>
  );
}

export function ChartCard({
  tieuDe,
  phuDe,
  children,
}: {
  tieuDe: string;
  phuDe?: string;
  children: ReactNode;
}) {
  return (
    <div className='space-y-3 rounded-lg border border-border p-4'>
      <div>
        <h3 className='text-xs font-medium text-muted-foreground'>{tieuDe}</h3>
        {phuDe ? <span className='text-[10px] text-muted-foreground/60'>{phuDe}</span> : null}
      </div>
      {children}
    </div>
  );
}

/** Các cột chồng; chiều cao theo tổng lớn nhất trong 14 ngày. */
function CotChong({
  ngay,
  doanCuaNgay,
  tooltip,
}: {
  ngay: readonly NgayThongKe[];
  doanCuaNgay: (n: NgayThongKe) => Doan[];
  tooltip: (n: NgayThongKe, doan: Doan[]) => string;
}) {
  const cot = ngay.map((n) => ({ n, doan: doanCuaNgay(n) }));
  const lonNhat = Math.max(1, ...cot.map((c) => c.doan.reduce((t, d) => t + d.so, 0)));
  return (
    <div>
      <div className='flex h-20 items-end gap-[3px]'>
        {cot.map(({ n, doan }) => {
          const tong = doan.reduce((t, d) => t + d.so, 0);
          return (
            <div
              key={n.ngay}
              data-testid='bieu-do-cot'
              title={tooltip(n, doan)}
              className='flex h-full flex-1 flex-col justify-end'
            >
              {tong === 0 ? (
                <div className='min-h-[2px] w-full rounded-sm bg-muted/60' style={{ height: '2px' }} />
              ) : (
                <div
                  className='flex w-full flex-col-reverse overflow-hidden rounded-sm'
                  style={{ height: `${(tong / lonNhat) * 100}%` }}
                >
                  {doan
                    .filter((d) => d.so > 0)
                    .map((d) => (
                      <div
                        key={d.nhan}
                        style={{ backgroundColor: d.mau, height: `${(d.so / tong) * 100}%` }}
                      />
                    ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
      <NhanNgayHang ngay={ngay} />
    </div>
  );
}

function tooltipChung(n: NgayThongKe, doan: Doan[]): string {
  const dong = doan.filter((d) => d.so > 0).map((d) => `  ${d.nhan}: ${d.so}`);
  return [`${nhanNgay(n.ngay)}`, ...dong].join('\n');
}

export function BieuDoLuotChay({ ngay }: { ngay: readonly NgayThongKe[] }) {
  if (!coLuotChay(ngay) || ngay.every((n) => (n.luot_chay?.thanh_cong ?? 0) + (n.luot_chay?.loi ?? 0) === 0)) {
    return <p className='py-6 text-center text-xs text-muted-foreground'>Chưa có lượt chạy nào.</p>;
  }
  return (
    <div>
      <CotChong
        ngay={ngay}
        doanCuaNgay={(n) => [
          { mau: MAU_THANH_CONG, nhan: 'Thành công', so: n.luot_chay?.thanh_cong ?? 0 },
          { mau: MAU_LOI, nhan: 'Lỗi', so: n.luot_chay?.loi ?? 0 },
        ]}
        tooltip={tooltipChung}
      />
      <ChuThich
        muc={[
          { mau: MAU_THANH_CONG, nhan: 'Thành công' },
          { mau: MAU_LOI, nhan: 'Lỗi' },
        ]}
      />
    </div>
  );
}

function khongCoPhieu(ngay: readonly NgayThongKe[], lay: (n: NgayThongKe) => number): boolean {
  return ngay.every((n) => lay(n) === 0);
}

const tongMap = (m: Partial<Record<string, number>>): number =>
  Object.values(m).reduce<number>((t, v) => t + (v ?? 0), 0);

export function BieuDoUuTien({ ngay }: { ngay: readonly NgayThongKe[] }) {
  if (khongCoPhieu(ngay, (n) => tongMap(n.theo_uu_tien))) {
    return <p className='py-6 text-center text-xs text-muted-foreground'>Chưa có phiếu nào.</p>;
  }
  const muc = THU_TU_UU_TIEN.map((u) => ({ mau: MAU_UU_TIEN[u], nhan: NHAN_UU_TIEN[u] }));
  return (
    <div>
      <CotChong
        ngay={ngay}
        doanCuaNgay={(n) =>
          THU_TU_UU_TIEN.map((u) => ({
            mau: MAU_UU_TIEN[u],
            nhan: NHAN_UU_TIEN[u],
            so: n.theo_uu_tien[u] ?? 0,
          }))
        }
        tooltip={tooltipChung}
      />
      <ChuThich muc={muc} />
    </div>
  );
}

export function BieuDoTrangThai({ ngay }: { ngay: readonly NgayThongKe[] }) {
  if (khongCoPhieu(ngay, (n) => tongMap(n.theo_trang_thai))) {
    return <p className='py-6 text-center text-xs text-muted-foreground'>Chưa có phiếu nào.</p>;
  }
  const muc = COT_BANG.map((t) => ({ mau: MAU_TRANG_THAI[t], nhan: NHAN_TRANG_THAI[t] }));
  return (
    <div>
      <CotChong
        ngay={ngay}
        doanCuaNgay={(n) =>
          COT_BANG.map((t) => ({
            mau: MAU_TRANG_THAI[t],
            nhan: NHAN_TRANG_THAI[t],
            so: n.theo_trang_thai[t] ?? 0,
          }))
        }
        tooltip={tooltipChung}
      />
      <ChuThich muc={muc} />
    </div>
  );
}

export function BieuDoTiLe({ ngay }: { ngay: readonly NgayThongKe[] }) {
  if (tiLeTong(ngay) === null) {
    return <p className='py-6 text-center text-xs text-muted-foreground'>Chưa có lượt chạy nào.</p>;
  }
  return (
    <div>
      <div className='flex h-20 items-end gap-[3px]'>
        {ngay.map((n) => {
          const t = tiLeNgay(n);
          return (
            <div
              key={n.ngay}
              data-testid='bieu-do-cot'
              title={`${nhanNgay(n.ngay)}: ${t === null ? 'chưa có lượt chạy' : `${t}%`}`}
              className='flex h-full flex-1 flex-col justify-end'
            >
              {t === null ? (
                <div className='w-full rounded-sm bg-muted/60' style={{ height: '2px' }} />
              ) : (
                <div
                  className='w-full rounded-sm'
                  style={{ height: `${Math.max(t, 2)}%`, backgroundColor: MAU_THANH_CONG }}
                />
              )}
            </div>
          );
        })}
      </div>
      <NhanNgayHang ngay={ngay} />
      <p className='mt-2 text-xs text-muted-foreground'>
        Trung bình <span className='font-medium text-foreground'>{tiLeTong(ngay)}%</span> thành công
      </p>
    </div>
  );
}

export function BonBieuDo({ ngay }: { ngay: readonly NgayThongKe[] | null }) {
  const d = ngay ?? [];
  return (
    <div className='grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4' data-testid='tong-quan-bon-bieu-do'>
      <ChartCard tieuDe='Lượt chạy theo ngày' phuDe='14 ngày qua'>
        <BieuDoLuotChay ngay={d} />
      </ChartCard>
      <ChartCard tieuDe='Phiếu theo ưu tiên' phuDe='14 ngày qua'>
        <BieuDoUuTien ngay={d} />
      </ChartCard>
      <ChartCard tieuDe='Phiếu theo trạng thái' phuDe='14 ngày qua'>
        <BieuDoTrangThai ngay={d} />
      </ChartCard>
      <ChartCard tieuDe='Tỉ lệ lượt chạy thành công' phuDe='14 ngày qua'>
        <BieuDoTiLe ngay={d} />
      </ChartCard>
    </div>
  );
}
