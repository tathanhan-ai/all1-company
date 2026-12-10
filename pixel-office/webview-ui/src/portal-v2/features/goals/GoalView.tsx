// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/GoalDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/goals/GoalView.tsx / Trang một mục tiêu: phiếu và dự án liên quan
import { DongThucThe } from '@v2/components/phieu/DongThucThe.js';
import { IssueRow } from '@v2/components/phieu/IssueRow.js';
import { NhanTrangThai } from '@v2/components/phieu/NhanTrangThai.js';
import { ThanhTienDo } from '@v2/components/phieu/ThanhTienDo.js';
import { TrangThaiRong } from '@v2/components/phieu/TrangThaiRong.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { Hexagon, ListChecks } from 'lucide-react';

import { type DuAn, layDanhSachPhieu, type MucTieu, type PhieuDto } from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';
import { duAnCuaMucTieu, NHAN_TRANG_THAI_DU_AN, NHAN_TRANG_THAI_MUC_TIEU, tienDo } from '../projects/duAn.js';

export interface GoalViewProps {
  mucTieu: MucTieu | null;
  phieu: readonly PhieuDto[];
  duAn: readonly DuAn[];
  onOpenIssue: (ma: string) => void;
  onOpenProject: (id: number) => void;
  theMacDinh?: 'phieu' | 'du_an';
}

export function GoalView({ mucTieu, phieu, duAn, onOpenIssue, onOpenProject, theMacDinh = 'phieu' }: GoalViewProps) {
  if (!mucTieu) {
    return (
      <div data-testid='goal-view' className='text-sm text-muted-foreground'>
        Không tìm thấy mục tiêu này.
      </div>
    );
  }
  const tenDuAn = new Map(duAn.map((d) => [d.id, d.ten]));
  const cuaMucTieu = duAnCuaMucTieu(phieu, duAn);
  const xong = phieu.filter((p) => p.trang_thai === 'done').length;
  return (
    <div data-testid='goal-view' className='space-y-6'>
      <div className='space-y-3'>
        <div className='flex items-center gap-2'>
          <NhanTrangThai
            trangThai={mucTieu.trang_thai}
            nhan={NHAN_TRANG_THAI_MUC_TIEU[mucTieu.trang_thai] ?? mucTieu.trang_thai}
          />
          <span className='ml-auto text-xs tabular-nums text-muted-foreground'>
            {xong}/{phieu.length}
          </span>
        </div>
        <h1 className='text-lg font-semibold'>{mucTieu.ten}</h1>
        {mucTieu.mo_ta ? <p className='text-sm text-muted-foreground'>{mucTieu.mo_ta}</p> : null}
        <div className='w-40'>
          <ThanhTienDo phanTram={tienDo(xong, phieu.length)} />
        </div>
      </div>
      <Tabs defaultValue={theMacDinh}>
        <TabsList>
          <TabsTrigger value='phieu'>Phiếu việc ({phieu.length})</TabsTrigger>
          <TabsTrigger value='du_an'>Dự án ({cuaMucTieu.length})</TabsTrigger>
        </TabsList>
        <TabsContent value='phieu' className='mt-4'>
          {phieu.length === 0 ? (
            <TrangThaiRong icon={ListChecks} message='Mục tiêu này chưa có phiếu việc.' />
          ) : (
            <div className='overflow-hidden rounded-lg border border-border'>
              {phieu.map((p) => (
                <IssueRow
                  key={p.ma}
                  phieu={p}
                  tenDuAn={p.du_an_id !== null ? tenDuAn.get(p.du_an_id) : undefined}
                  onOpen={onOpenIssue}
                />
              ))}
            </div>
          )}
        </TabsContent>
        <TabsContent value='du_an' className='mt-4'>
          {cuaMucTieu.length === 0 ? (
            <TrangThaiRong icon={Hexagon} message='Chưa có dự án nào gắn với mục tiêu này.' />
          ) : (
            <div className='overflow-hidden rounded-lg border border-border'>
              {cuaMucTieu.map((d) => (
                <DongThucThe
                  key={d.id}
                  testId={`goal-project-${d.id}`}
                  leading={<span className='size-2.5 rounded-full' style={{ backgroundColor: d.mau }} aria-hidden='true' />}
                  title={d.ten}
                  subtitle={d.mo_ta.trim() || undefined}
                  onClick={() => onOpenProject(d.id)}
                  trailing={
                    <NhanTrangThai trangThai={d.trang_thai} nhan={NHAN_TRANG_THAI_DU_AN[d.trang_thai] ?? d.trang_thai} />
                  }
                />
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

export function GoalViewLive({ mucTieuId, ctx }: { mucTieuId: number; ctx: PortalV2Context }) {
  const kq = useV6(`giao-viec-muc-tieu-${mucTieuId}`, (f) => layDanhSachPhieu({ muc_tieu_id: mucTieuId }, f));
  const phieu = kq && kq.trang === 'co' ? kq.data : [];
  return (
    <GoalView
      mucTieu={(ctx.mucTieu ?? []).find((m) => m.id === mucTieuId) ?? null}
      phieu={phieu}
      duAn={ctx.duAn ?? []}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onOpenProject={(id) => ctx.onOpenProject?.(id)}
    />
  );
}
