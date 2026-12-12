// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Dashboard.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/overview/TongQuanPage.tsx / Tổng quan: 4 ô số, 4 biểu đồ, phiếu gần đây
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { Button } from '@v2/components/ui/button.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { CircleDollarSign, CloudUpload, Inbox, ListChecks, Users } from 'lucide-react';

import {
  danhSach,
  type KetQuaDoc,
  layDanhSachPhieu,
  layThongKe,
  layTongQuan,
  type NgayThongKe,
  type PhieuDto,
  type TongQuan,
} from '../../api/phieuApi.js';
import { useV6 } from '../../api/useV6.js';
import { BonBieuDo } from '../../components/phieu/BieuDo14Ngay.js';
import { IssueRow } from '../../components/phieu/IssueRow.js';
import { MetricCard } from '../../components/phieu/MetricCard.js';
import { DenTrangThaiTuDong } from '../chu/DenTrangThai.js';
import { inboxCountOf } from '../inbox/InboxPage.js';
import { sapXepPhieu } from '../phieu/locPhieu.js';
import { nhacSaoLuu } from './nhacSaoLuu.js';
import { demViecDangLam, soTongQuan } from './tongQuan.js';

export interface TongQuanPageProps {
  ctx: PortalV2Context;
  tongQuan: KetQuaDoc<TongQuan> | null;
  ngay: readonly NgayThongKe[] | null;
  phieuGanDay: readonly PhieuDto[];
}

export function TongQuanPage({ ctx, tongQuan, ngay, phieuGanDay }: TongQuanPageProps) {
  const so = soTongQuan(tongQuan, {
    nhanSuDangBat: ctx.fullRoster.filter((r) => r.active !== false).length,
    viecDangLam: demViecDangLam(ctx.v4State?.tasks),
    choDuyet: inboxCountOf(ctx),
    dangChay: (ctx.nhanSu ?? []).filter((n) => n.trang_thai === 'dang_chay').length,
  });
  const ganDay = sapXepPhieu(phieuGanDay, 'cap_nhat').slice(0, 5);
  const nhac = nhacSaoLuu(ctx.backupStatus);
  const tenDuAn = (id: number | null): string | undefined =>
    id === null ? undefined : ctx.duAn?.find((d) => d.id === id)?.ten;

  // 10/12/2026: bỏ bản tin cũ (OverviewPage) bên dưới: ô số lặp lại, trò chuyện CEO đã có ở Nhắn CEO, việc chờ duyệt
  // đã có ở Hộp thư, và khối bàn giao hiện chữ kỹ thuật nội bộ cho chủ.
  return (
    <KhungTrang tieuDe='Tổng quan' moTa='Việc của đội AI trong 14 ngày qua' testId='v2-tong-quan-page'>
      {/* Link trong tin báo mở trang này: sự cố đăng bài phải thấy ngay, kèm nút xử lý. */}
      <DenTrangThaiTuDong onDaDoi={ctx.lichTuan?.onDaDoiTamDung} />
      {nhac ? (
        <div
          data-testid='tong-quan-nhac-sao-luu'
          data-loai={nhac.loai}
          className={
            nhac.loai === 'loi'
              ? 'flex flex-wrap items-center gap-2 rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm'
              : 'flex flex-wrap items-center gap-2 rounded-lg border border-border bg-muted/40 px-3 py-2 text-sm'
          }
        >
          <CloudUpload className='size-4 shrink-0 text-muted-foreground' aria-hidden='true' />
          <span className='min-w-0 flex-1'>{nhac.cau}</span>
          <Button type='button' size='sm' variant='outline' onClick={() => ctx.onOpenBackupSettings?.()}>
            {nhac.nut}
          </Button>
        </div>
      ) : null}
      <div className='grid auto-rows-fr grid-cols-2 gap-2 xl:grid-cols-4'>
        <MetricCard
          testId='tong-quan-o-nhan-su'
          icon={Users}
          giaTri={so.nhanSuDangBat}
          nhan='Nhân sự đang bật'
          moTa={`${so.dangChay} đang chạy`}
          onClick={() => ctx.onNavigateSection('departments')}
        />
        <MetricCard
          testId='tong-quan-o-dang-lam'
          icon={ListChecks}
          giaTri={so.viecDangLam}
          nhan='Việc đang làm'
          onClick={() => ctx.onNavigateSection('tasks')}
        />
        <MetricCard
          testId='tong-quan-o-chi-tieu'
          icon={CircleDollarSign}
          giaTri={so.chiTieu}
          nhan='Chi tiêu tháng'
          onClick={() => ctx.onNavigateSection('reports')}
        />
        <MetricCard
          testId='tong-quan-o-cho-duyet'
          icon={Inbox}
          giaTri={so.choDuyet}
          nhan='Chờ duyệt'
          onClick={() => ctx.onNavigateSection('approvals')}
        />
      </div>

      <BonBieuDo ngay={ngay} />

      <section aria-label='Phiếu gần đây' className='rounded-lg border border-border'>
        <h2 className='border-b border-border px-3 py-2 text-sm font-semibold'>Phiếu gần đây</h2>
        {ganDay.length === 0 ? (
          <p className='px-3 py-4 text-sm text-muted-foreground'>Chưa có phiếu nào.</p>
        ) : (
          ganDay.map((p) => (
            <IssueRow
              key={p.ma}
              phieu={p}
              tenDuAn={tenDuAn(p.du_an_id)}
              onOpen={(ma) => ctx.onOpenIssue?.(ma)}
            />
          ))
        )}
      </section>
    </KhungTrang>
  );
}

export function TongQuanLive({ ctx }: { ctx: PortalV2Context }) {
  const tongQuan = useV6('tong-quan', (f) => layTongQuan(f));
  const thongKe = useV6('thong-ke', (f) => layThongKe(undefined, f));
  const phieu = useV6('phieu-danh-sach', (f) => layDanhSachPhieu(undefined, f));
  return (
    <TongQuanPage
      ctx={ctx}
      tongQuan={tongQuan}
      ngay={thongKe && thongKe.trang === 'co' ? thongKe.data : null}
      phieuGanDay={danhSach(phieu)}
    />
  );
}
