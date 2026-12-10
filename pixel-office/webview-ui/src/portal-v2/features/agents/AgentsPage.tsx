// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Agents.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/agents/AgentsPage.tsx / Danh sách nhân sự AI
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { cn } from '@v2/lib/utils.js';
import { Plus } from 'lucide-react';

import type { NhanSu } from '../../api/phieuApi.js';
import { Button } from '../../components/ui/button.js';
import { chamTrangThai } from './nhanSu.js';

export interface AgentsPageProps {
  nhanSu: readonly NhanSu[];
  onOpenAgent: (slug: string) => void;
  onNewIssue: () => void;
}

const cat = (s: string, n: number): string => (s.length > n ? `${s.slice(0, n).trimEnd()}…` : s);

/** Tóm tắt lượt chạy là markdown do AI viết: bỏ dấu đậm, đường dẫn [chữ](tệp) và mã để chủ đọc chữ thường. */
// eslint-disable-next-line react-refresh/only-export-components
export function chuThuong(s: string): string {
  return s
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/\*\*|__|`/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

export function AgentsPage({ nhanSu, onOpenAgent, onNewIssue }: AgentsPageProps) {
  return (
    <KhungTrang
      testId='agents-page'
      tieuDe={`Nhân sự AI (${nhanSu.length})`}
      moTa='Bấm một người để xem việc, lượt chạy và nhắn trực tiếp'
      hanhDong={
        <Button type='button' size='sm' onClick={onNewIssue}>
          <Plus />
          Giao việc
        </Button>
      }
    >
      {nhanSu.length === 0 ? (
        <p className='rounded-lg border border-dashed px-3 py-6 text-center text-sm text-muted-foreground'>
          Chưa có nhân sự AI nào đang bật.
        </p>
      ) : (
        <div className='overflow-hidden rounded-lg border border-border'>
          {nhanSu.map((n) => (
            <button
              key={n.slug}
              type='button'
              data-testid={`agents-row-${n.slug}`}
              onClick={() => onOpenAgent(n.slug)}
              className='flex w-full min-w-0 cursor-pointer items-start gap-3 border-b border-border px-3 py-2.5 text-left text-sm last:border-b-0 hover:bg-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
            >
              <span
                className={cn('mt-1.5 size-2.5 shrink-0 rounded-full', chamTrangThai(n.trang_thai))}
                aria-hidden='true'
              />
              <span className='min-w-0 flex-1'>
                <span className='flex flex-wrap items-baseline gap-x-2'>
                  <span className='font-medium'>{n.ten}</span>
                  <span className='text-xs text-muted-foreground'>
                    {n.chuc_danh}
                    {n.phong ? ` · ${n.phong}` : ''}
                  </span>
                </span>
                {n.luot_chay_cuoi?.tom_tat ? (
                  <span className='mt-0.5 block truncate text-xs text-muted-foreground'>
                    {cat(chuThuong(n.luot_chay_cuoi.tom_tat), 120)}
                  </span>
                ) : null}
              </span>
              <span className='flex shrink-0 flex-col items-end gap-0.5 text-xs'>
                <span className='rounded-full border border-border px-2 py-0.5'>{n.nhan_trang_thai}</span>
                <span className='text-muted-foreground'>
                  {n.so_phieu_dang_lam} đang làm · {n.so_phieu_cho_cham} chờ chấm
                </span>
              </span>
            </button>
          ))}
        </div>
      )}
    </KhungTrang>
  );
}
