// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/AgentDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/agents/AgentPage.tsx / Trang một nhân sự AI: lượt chạy cuối, biểu đồ, việc gần đây, lượt chạy, trò chuyện
import { Button } from '@v2/components/ui/button.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { Pause, Play, Plus, Zap } from 'lucide-react';
import { useState } from 'react';

import type { RosterRoleItem } from '../../../crm/crmTypes.js';
import {
  chayNgay,
  danhSach,
  layDanhSachPhieu,
  layMotNhanSu,
  layThongKe,
  type LuotChay,
  type NgayThongKe,
  type NhanSu,
  type PhieuDto,
  tamDungNhanSu,
} from '../../api/phieuApi.js';
import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { CeoChatPanel } from '../../components/ceo-chat/CeoChatPanel.js';
import { BonBieuDo } from '../../components/phieu/BieuDo14Ngay.js';
import { IssueRow } from '../../components/phieu/IssueRow.js';
import { AgentChatView } from '../chat/AgentChatView.js';
import type { ChatThread } from '../chat/chatApi.js';
import { DoanChatVai } from '../chat/DoanChatVai.js';
import { ngayGioVn } from '../phieu/locPhieu.js';
import {
  cauChayNgay,
  cauTamDung,
  chamTrangThai,
  linkDoanChat,
  luotChayNoiBat,
  NHAN_TRANG_THAI_NHAN_SU,
} from './nhanSu.js';

export type TheNhanSu = 'tong_quan' | 'luot_chay' | 'tro_chuyen';

export interface AgentPageProps {
  slug: string;
  nhanSu: NhanSu | null;
  role?: RosterRoleItem;
  phieuGanDay: readonly PhieuDto[];
  luotChay: readonly LuotChay[] | null;
  ngay: readonly NgayThongKe[] | null;
  thread?: ChatThread | null;
  /** Radix chỉ vẽ thẻ đang mở, nên test chọn thẻ qua prop này. */
  theMacDinh?: TheNhanSu;
  dangBan: boolean;
  thongBao: string | null;
  onGiaoViec: () => void;
  onChayNgay: () => void;
  onTamDung: (tamDung: boolean) => void;
  onOpenIssue: (ma: string) => void;
  /** Vai CEO: thẻ Trò chuyện là đoạn hội thoại với Trực ban (cùng chỗ CEO trả lời web). */
  onOpenApprovals?: () => void;
}

const CHU_TRONG = 'Chưa có lượt chạy nào.';

function mauKetQua(kq: LuotChay['ket_qua']): string {
  switch (kq) {
    case 'thanh_cong':
      return 'text-emerald-600 dark:text-emerald-400';
    case 'loi':
      return 'text-red-600 dark:text-red-400';
    case 'dang_chay':
      return 'text-blue-600 dark:text-blue-400';
    default:
      return 'text-muted-foreground';
  }
}

export function AgentPage({
  slug,
  nhanSu,
  role,
  phieuGanDay,
  luotChay,
  ngay,
  thread,
  theMacDinh = 'tong_quan',
  dangBan,
  thongBao,
  onGiaoViec,
  onChayNgay,
  onTamDung,
  onOpenIssue,
  onOpenApprovals,
}: AgentPageProps) {
  const ten = nhanSu?.ten ?? role?.display_name ?? slug;
  const tamDung = nhanSu?.trang_thai === 'tam_dung';
  const trangThai = nhanSu?.trang_thai ?? (thread?.run_status === 'running' ? 'dang_chay' : 'ranh');
  const cuoi = luotChayNoiBat(luotChay ?? []) ?? nhanSu?.luot_chay_cuoi ?? null;
  const link = linkDoanChat(cuoi?.local_id ?? null);

  return (
    <div data-testid='agent-page' className='mx-auto w-full max-w-5xl space-y-4 p-1'>
      <header className='flex flex-wrap items-start justify-between gap-3'>
        <div className='min-w-0 space-y-1'>
          <div className='flex flex-wrap items-center gap-2'>
            <span className={cn('size-2.5 rounded-full', chamTrangThai(trangThai))} aria-hidden='true' />
            <h2 className='text-lg font-semibold'>{ten}</h2>
            <span className='rounded-full border border-border px-2 py-0.5 text-xs'>
              {nhanSu?.nhan_trang_thai ?? NHAN_TRANG_THAI_NHAN_SU[trangThai]}
            </span>
            {tamDung ? (
              <span
                data-testid='agent-tam-dung-nhan'
                className='rounded-full border border-amber-500/50 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-800 dark:text-amber-300'
              >
                Đang tạm dừng
              </span>
            ) : null}
          </div>
          <p className='text-sm text-muted-foreground'>
            {[nhanSu?.chuc_danh, nhanSu?.phong ?? role?.department_name].filter(Boolean).join(' · ')}
          </p>
        </div>
        <div className='flex flex-wrap gap-2'>
          <Button type='button' size='sm' data-testid='agent-giao-viec' onClick={onGiaoViec}>
            <Plus className='size-4' />
            Giao việc
          </Button>
          <Button
            type='button'
            size='sm'
            variant='outline'
            data-testid='agent-chay-ngay'
            disabled={dangBan}
            onClick={onChayNgay}
          >
            <Zap className='size-4' />
            Chạy ngay
          </Button>
          <Button
            type='button'
            size='sm'
            variant='outline'
            data-testid='agent-tam-dung'
            disabled={dangBan}
            onClick={() => onTamDung(!tamDung)}
          >
            {tamDung ? <Play className='size-4' /> : <Pause className='size-4' />}
            {tamDung ? 'Bỏ tạm dừng' : 'Tạm dừng'}
          </Button>
        </div>
      </header>

      {thongBao ? (
        <p
          data-testid='agent-thong-bao'
          role='status'
          className='rounded-lg border border-border bg-muted/40 px-3 py-2 text-sm'
        >
          {thongBao}
        </p>
      ) : null}

      <Tabs defaultValue={theMacDinh}>
        <TabsList>
          <TabsTrigger value='tong_quan'>Tổng quan</TabsTrigger>
          <TabsTrigger value='luot_chay'>Lượt chạy</TabsTrigger>
          <TabsTrigger value='tro_chuyen'>Trò chuyện</TabsTrigger>
        </TabsList>
        <TabsContent value='tong_quan' className='space-y-4'>
          <section data-testid='agent-luot-chay-cuoi' className='space-y-1.5 rounded-lg border border-border p-3'>
            <h3 className='text-sm font-semibold'>
              Lượt chạy cuối
            </h3>
            {cuoi ? (
              <>
                <p className='text-sm'>
                  <span className={cn('font-medium', mauKetQua(cuoi.ket_qua))}>{cuoi.nhan_ket_qua}</span>
                  {' · '}
                  {cuoi.nhan_ly_do}
                  {' · '}
                  {ngayGioVn(cuoi.bat_dau_luc)}
                  {cuoi.ma_phieu ? ` · ${cuoi.ma_phieu}` : ''}
                </p>
                {cuoi.tom_tat ? <p className='text-sm text-muted-foreground'>{cuoi.tom_tat}</p> : null}
                {link ? (
                  <a className='text-xs text-primary underline underline-offset-2' href={link}>
                    Mở đoạn chat
                  </a>
                ) : null}
              </>
            ) : (
              <p className='text-sm text-muted-foreground'>{CHU_TRONG}</p>
            )}
          </section>

          <BonBieuDo ngay={ngay} />

          <section aria-label='Việc gần đây' className='rounded-lg border border-border'>
            <h3 className='border-b border-border px-3 py-2 text-sm font-semibold'>Việc gần đây</h3>
            {phieuGanDay.length === 0 ? (
              <p className='px-3 py-4 text-sm text-muted-foreground'>Chưa có việc nào.</p>
            ) : (
              phieuGanDay
                .slice(0, 10)
                .map((p) => <IssueRow key={p.ma} phieu={p} onOpen={onOpenIssue} />)
            )}
          </section>
        </TabsContent>
        <TabsContent value='luot_chay'>
          {luotChay && luotChay.length > 0 ? (
            <ul className='divide-y divide-border rounded-lg border border-border'>
              {luotChay.map((l) => (
                <li key={l.id} data-testid={`agent-run-${l.id}`} className='space-y-0.5 px-3 py-2 text-sm'>
                  <div className='flex flex-wrap items-center gap-x-2'>
                    <span className='text-xs text-muted-foreground'>{ngayGioVn(l.bat_dau_luc)}</span>
                    <span>{l.nhan_ly_do}</span>
                    {l.ma_phieu ? <span className='font-mono text-xs'>{l.ma_phieu}</span> : null}
                    <span className={cn('font-medium', mauKetQua(l.ket_qua))}>{l.nhan_ket_qua}</span>
                    <span className='text-xs text-muted-foreground'>{l.so_cong_cu} công cụ</span>
                  </div>
                  {l.tom_tat ? <p className='text-xs text-muted-foreground'>{l.tom_tat}</p> : null}
                </li>
              ))}
            </ul>
          ) : (
            <p className='text-sm text-muted-foreground'>{CHU_TRONG}</p>
          )}
        </TabsContent>
        <TabsContent value='tro_chuyen'>
          {slug === 'ceo' ? (
            <CeoChatPanel onOpenApprovals={onOpenApprovals ?? (() => undefined)} />
          ) : (
            <div className='space-y-3'>
              <DoanChatVai key={slug} slug={slug} ten={ten} phong={nhanSu?.phong ?? role?.department_name} />
              {thread?.last_message_at ? (
                <details className='rounded-lg border border-border px-3 py-2 text-sm'>
                  <summary className='cursor-pointer'>Tin nhắn cũ trên web (hai làn)</summary>
                  <div className='pt-3'>
                    <AgentChatView roleSlug={slug} role={role} thread={thread} />
                  </div>
                </details>
              ) : null}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

export interface AgentPageLiveProps {
  slug: string;
  ctx: PortalV2Context;
  thread?: ChatThread | null;
  /** Thẻ mở sẵn: 'tro_chuyen' khi tới từ nút/ô "nhắn" (sơ đồ, Hộp thư). */
  the?: TheNhanSu;
}

/** Tự tải nhân sự, phiếu, lượt chạy và thống kê của một vai rồi đưa vào `AgentPage`. */
export function AgentPageLive({ slug, ctx, thread, the }: AgentPageLiveProps) {
  const chiTiet = useV6(`nhan-su:${slug}`, (f) => layMotNhanSu(slug, f));
  const phieuRieng = useV6(`nhan-su-phieu:${slug}`, (f) => layDanhSachPhieu({ nguoi_nhan: slug }, f));
  const thongKe = useV6(`thong-ke:${slug}`, (f) => layThongKe(slug, f));
  const [dangBan, datDangBan] = useState(false);
  const [thongBao, datThongBao] = useState<string | null>(null);

  const co = chiTiet && chiTiet.trang === 'co' ? chiTiet.data : null;
  const nhanSu = co?.nhan_su ?? ctx.nhanSu?.find((n) => n.slug === slug) ?? null;
  const phieu = co ? co.phieu_gan_day : danhSach(phieuRieng).slice(0, 10);
  const luot = co ? co.luot_chay : null;
  const role = ctx.fullRoster.find((r) => r.slug === slug);
  const ten = nhanSu?.ten ?? role?.display_name ?? slug;

  const xong = (cau: string): void => {
    datThongBao(cau);
    datDangBan(false);
    lamMoiV6();
    void ctx.onRefresh?.();
  };
  const chay = async (): Promise<void> => {
    datDangBan(true);
    const kq = await chayNgay(slug);
    xong(cauChayNgay(kq.status, kq.data ?? {}, ten));
  };
  const doiTamDung = async (tamDung: boolean): Promise<void> => {
    datDangBan(true);
    const kq = await tamDungNhanSu(slug, tamDung);
    xong(cauTamDung(kq.status, kq.data ?? {}, ten, tamDung));
  };

  return (
    <AgentPage
      key={`${slug}:${the ?? ''}`}
      slug={slug}
      theMacDinh={the}
      nhanSu={nhanSu}
      role={role}
      phieuGanDay={phieu}
      luotChay={luot}
      ngay={thongKe && thongKe.trang === 'co' ? thongKe.data : null}
      thread={thread ?? null}
      dangBan={dangBan}
      thongBao={thongBao}
      onGiaoViec={() => ctx.onNewIssue?.({ nguoiNhan: slug })}
      onChayNgay={() => void chay()}
      onTamDung={(t) => void doiTamDung(t)}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onOpenApprovals={() => ctx.onNavigateSection('approvals')}
    />
  );
}

