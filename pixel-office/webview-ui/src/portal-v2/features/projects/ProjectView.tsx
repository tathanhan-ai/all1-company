// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/ProjectDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/ProjectView.tsx / Trang một dự án và các phiếu của nó
import { IssueRow } from '@v2/components/phieu/IssueRow.js';
import { NhanTrangThai } from '@v2/components/phieu/NhanTrangThai.js';
import { ThanhTienDo } from '@v2/components/phieu/ThanhTienDo.js';
import { TrangThaiRong } from '@v2/components/phieu/TrangThaiRong.js';
import { Button } from '@v2/components/ui/button.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { ListChecks } from 'lucide-react';

import { type DuAn, layMotDuAn, type PhieuDto } from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';
import type { MauGiaoViec } from '../giao-viec/giaoViec.js';
import { NHAN_TRANG_THAI_DU_AN, tienDo } from './duAn.js';

export type TheDuAn = 'phieu' | 'tong_quan';

export interface ProjectViewProps {
  duAn: DuAn | null;
  phieu: readonly PhieuDto[];
  onOpenIssue: (ma: string) => void;
  onNewIssue: (mau: MauGiaoViec) => void;
  theMacDinh?: TheDuAn;
}

export function ProjectView({ duAn, phieu, onOpenIssue, onNewIssue, theMacDinh = 'phieu' }: ProjectViewProps) {
  if (!duAn) {
    return (
      <div data-testid='project-view' className='text-sm text-muted-foreground'>
        Không tìm thấy dự án này.
      </div>
    );
  }
  const xong = phieu.filter((p) => p.trang_thai === 'done').length;
  return (
    <div data-testid='project-view' className='space-y-6'>
      <header className='space-y-3'>
        <div className='flex items-center gap-2'>
          <span className='size-3 shrink-0 rounded-full' style={{ backgroundColor: duAn.mau }} aria-hidden='true' />
          <h1 className='min-w-0 flex-1 truncate text-lg font-semibold'>{duAn.ten}</h1>
          <NhanTrangThai trangThai={duAn.trang_thai} nhan={NHAN_TRANG_THAI_DU_AN[duAn.trang_thai] ?? duAn.trang_thai} />
        </div>
        <div className='flex items-center gap-2'>
          <span className='w-40'>
            <ThanhTienDo phanTram={tienDo(xong, phieu.length)} />
          </span>
          <span className='text-xs tabular-nums text-muted-foreground'>
            {xong}/{phieu.length}
          </span>
        </div>
      </header>
      <Tabs defaultValue={theMacDinh}>
        <TabsList>
          <TabsTrigger value='phieu'>Phiếu việc ({phieu.length})</TabsTrigger>
          <TabsTrigger value='tong_quan'>Tổng quan</TabsTrigger>
        </TabsList>
        <TabsContent value='phieu' className='mt-4 space-y-3'>
          <div className='flex items-center justify-start'>
            <Button
              type='button'
              size='sm'
              variant='outline'
              data-testid='project-giao-viec'
              onClick={() => onNewIssue({ duAnId: duAn.id })}
            >
              Giao việc mới
            </Button>
          </div>
          {phieu.length === 0 ? (
            <TrangThaiRong icon={ListChecks} message='Dự án này chưa có phiếu việc.' />
          ) : (
            <div className='overflow-hidden rounded-lg border border-border'>
              {phieu.map((p) => (
                <div key={p.ma} data-testid={`project-task-${p.ma}`}>
                  <IssueRow phieu={p} onOpen={onOpenIssue} />
                </div>
              ))}
            </div>
          )}
        </TabsContent>
        <TabsContent value='tong_quan' className='mt-4 space-y-4'>
          <dl className='grid grid-cols-[8rem_1fr] gap-x-4 gap-y-2 text-sm'>
            <dt className='text-muted-foreground'>Trạng thái</dt>
            <dd>{NHAN_TRANG_THAI_DU_AN[duAn.trang_thai] ?? duAn.trang_thai}</dd>
            <dt className='text-muted-foreground'>Màu</dt>
            <dd className='flex items-center gap-2'>
              <span className='size-3 rounded-full' style={{ backgroundColor: duAn.mau }} aria-hidden='true' />
              <code className='text-xs'>{duAn.mau}</code>
            </dd>
            <dt className='text-muted-foreground'>Mô tả</dt>
            <dd>{duAn.mo_ta || 'Chưa có mô tả.'}</dd>
            {duAn.thu_muc ? (
              <>
                <dt className='text-muted-foreground'>Thư mục</dt>
                <dd>
                  <code data-testid='project-thu-muc' className='rounded bg-muted px-1 py-0.5 text-xs'>
                    {duAn.thu_muc}
                  </code>
                </dd>
              </>
            ) : null}
          </dl>
        </TabsContent>
      </Tabs>
    </div>
  );
}

export function ProjectViewLive({ duAnId, ctx }: { duAnId: number; ctx: PortalV2Context }) {
  const kq = useV6(`giao-viec-du-an-${duAnId}`, (f) => layMotDuAn(duAnId, f));
  const data = kq && kq.trang === 'co' ? kq.data : null;
  const tuDanhSach = (ctx.duAn ?? []).find((d) => d.id === duAnId) ?? null;
  return (
    <ProjectView
      duAn={data?.du_an ?? tuDanhSach}
      phieu={data?.phieu ?? []}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onNewIssue={(mau) => ctx.onNewIssue?.(mau)}
    />
  );
}
