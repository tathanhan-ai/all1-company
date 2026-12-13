// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/IssueDetail.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/IssueDetailView.tsx / Trang một phiếu: mô tả, kết quả, lượt chạy và bốn thẻ Bình luận, Việc con, Hoạt động, Trò chuyện
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { Button } from '@v2/components/ui/button.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { Plus } from 'lucide-react';
import { useEffect, useState } from 'react';

import {
  type BinhLuan,
  guiBinhLuan,
  type HoatDong,
  layBinhLuan,
  layHoatDong,
  layLuotChay,
  loiGhi,
  type LuotChay,
  type NhanSu,
  type PhieuDto,
} from '../../api/phieuApi.js';
import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { IssueRow } from '../../components/phieu/IssueRow.js';
import { StatusIcon } from '../../components/phieu/StatusIcon.js';
import { guiChoChayLai } from '../canChu/canChuLogic.js';
import { type IssueMeta, issueThreadKey } from '../chat/chatApi.js';
import { ChatThreadView } from '../chat/ChatThreadView.js';
import { nutMoDoanChat } from '../giao-viec/giaoViec.js';
import { ngayGioVn } from '../phieu/locPhieu.js';
import { fetchTaskFiles, type TaskFiles } from '../tasks/taskFilesApi.js';
import { TaskFilesPanel } from '../tasks/TaskFilesPanel.js';
import { VideoCuaPhieu } from '../thu-vien/VideoCuaPhieu.js';
import { cauSauBinhLuan } from './binhLuan.js';
import { BinhLuanTab } from './BinhLuanTab.js';
import { dongHoatDong } from './hoatDong.js';

type TheTrang = 'binh_luan' | 'viec_con' | 'hoat_dong' | 'tro_chuyen';

export interface IssueDetailViewProps {
  ma: string;
  phieu: PhieuDto | null;
  viecCon: readonly PhieuDto[];
  issue: IssueMeta | null;
  binhLuan: readonly BinhLuan[] | null;
  hoatDong: readonly HoatDong[] | null;
  luotChay: readonly LuotChay[] | null;
  nhanSuNhan?: NhanSu | null;
  /** Test truyền sẵn; không truyền thì không vẽ khối tệp đang tải. */
  files?: TaskFiles | null;
  tenVai: (slug: string) => string;
  /** Radix chỉ vẽ thẻ đang mở, nên test chọn thẻ qua prop này. */
  theMacDinh?: TheTrang;
  onOpenIssue: (ma: string) => void;
  onThemViecCon: (ma: string) => void;
  onGuiBinhLuan: (noiDung: string, moLai: boolean) => Promise<{ ok: boolean; cau: string }>;
  /** Phiếu đang Kẹt: nút "Cho chạy lại" (bình luận "Cho chạy lại" của chủ kèm mở lại). */
  onChoChayLai?: () => Promise<{ ok: boolean; cau: string }>;
}

export function IssueDetailView({
  ma,
  phieu,
  viecCon,
  issue,
  binhLuan,
  hoatDong,
  luotChay,
  nhanSuNhan,
  files,
  tenVai,
  theMacDinh = 'binh_luan',
  onOpenIssue,
  onThemViecCon,
  onGuiBinhLuan,
  onChoChayLai,
}: IssueDetailViewProps) {
  const [chayLai, setChayLai] = useState<{ dangGui: boolean; cau: string }>({ dangGui: false, cau: '' });
  const tieuDe = phieu?.tieu_de ?? issue?.title ?? '';
  const trangThai = phieu?.trang_thai ?? 'in_progress';
  const moTa = (phieu?.mo_ta ?? '').trim();
  const nhap = (issue?.draft_output ?? '').trim();
  const dangChay = (luotChay ?? []).find((l) => l.ket_qua === 'dang_chay') ?? null;
  const chuaAiNhan = phieu?.trang_thai === 'todo' && nhanSuNhan?.trang_thai === 'chua_co_doan_chat';
  const moDoanChat = chuaAiNhan ? nutMoDoanChat(nhanSuNhan) : null;
  const dong = dongHoatDong(hoatDong ?? [], issue, luotChay ?? [], tenVai);

  return (
    <div data-testid='issue-detail' className='mx-auto w-full max-w-3xl space-y-5 p-4'>
      <header className='space-y-2'>
        <div className='flex flex-wrap items-center gap-2'>
          {phieu ? <StatusIcon trangThai={phieu.trang_thai} /> : null}
          <span className='font-mono text-xs text-muted-foreground'>[{ma}]</span>
          {phieu?.dang_chay ? (
            <span className='rounded-full border border-blue-500/40 px-2 py-0.5 text-xs text-blue-600 dark:text-blue-400'>
              Đang chạy
            </span>
          ) : null}
        </div>
        <h2 className='text-lg font-semibold text-foreground'>{tieuDe || 'Đang tải phiếu…'}</h2>
        {phieu ? (
          <span
            data-testid='issue-status-chip'
            className='inline-flex rounded-full border border-border px-2 py-0.5 text-xs'
          >
            {phieu.nhan_trang_thai}
            {phieu.buoc_con ? ` · ${phieu.buoc_con}` : ''}
          </span>
        ) : null}
      </header>

      {chuaAiNhan ? (
        <p
          data-testid='issue-chua-ai-nhan'
          role='alert'
          className='rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-700 dark:text-amber-300'
        >
          Chưa ai nhận: {nhanSuNhan?.ten ?? tenVai(phieu?.nguoi_nhan ?? '')} chưa có đoạn chat đang mở
          {moDoanChat ? (
            <>
              {' · '}
              <a
                data-testid='issue-mo-doan-chat'
                className='font-medium underline underline-offset-2'
                href={moDoanChat.href}
              >
                {moDoanChat.nhan}
              </a>
            </>
          ) : null}
        </p>
      ) : null}

      {phieu?.trang_thai === 'blocked' && onChoChayLai ? (
        <section
          data-testid='issue-cho-chay-lai'
          className='flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/40 bg-amber-500/5 px-3 py-2 text-sm'
        >
          <p>{chayLai.cau || 'Phiếu đang Kẹt. Xong việc cần anh/chị thì bấm Cho chạy lại để nhân sự làm tiếp.'}</p>
          <Button
            type='button'
            size='sm'
            disabled={chayLai.dangGui}
            data-testid='issue-nut-cho-chay-lai'
            onClick={() => {
              setChayLai({ dangGui: true, cau: '' });
              void onChoChayLai()
                .then((kq) => setChayLai({ dangGui: false, cau: kq.cau }))
                .catch(() => setChayLai({ dangGui: false, cau: 'Chưa gửi được, thử lại.' }));
            }}
          >
            Cho chạy lại
          </Button>
        </section>
      ) : null}

      {dangChay ? (
        <section
          data-testid='issue-live-run'
          className='flex flex-wrap items-center justify-between gap-2 rounded-lg border border-blue-500/40 bg-blue-500/5 px-3 py-2 text-sm'
        >
          <div>
            <p className='font-medium'>{dangChay.ten_vai} đang chạy</p>
            <p className='text-xs text-muted-foreground'>
              {dangChay.nhan_ly_do} · bắt đầu {ngayGioVn(dangChay.bat_dau_luc)}
            </p>
          </div>
          {dangChay.local_id ? (
            <a
              className='text-xs text-primary underline underline-offset-2'
              href={`claude://claude.ai/epitaxy/${dangChay.local_id}`}
            >
              Mở đoạn chat
            </a>
          ) : null}
        </section>
      ) : null}

      <section className='space-y-1.5'>
        <h3 className='text-sm font-semibold'>Mô tả</h3>
        {moTa ? (
          <ExecutiveMarkdownReader markdown={moTa} />
        ) : (
          <p className='text-sm text-muted-foreground'>Chưa có mô tả.</p>
        )}
      </section>

      {phieu ? <VideoCuaPhieu phieu={phieu} /> : null}

      <section data-testid='issue-doc' className='space-y-2'>
        <h3 className='text-sm font-semibold'>Kết quả</h3>
        {nhap ? (
          <ExecutiveMarkdownReader markdown={nhap} />
        ) : (
          <p className='text-sm text-muted-foreground'>Phiếu chưa có bản nháp.</p>
        )}
        {files !== undefined ? <TaskFilesPanel files={files} /> : null}
      </section>

      <Tabs defaultValue={theMacDinh}>
        <TabsList>
          <TabsTrigger value='binh_luan'>Bình luận ({binhLuan?.length ?? phieu?.so_binh_luan ?? 0})</TabsTrigger>
          <TabsTrigger value='viec_con'>Việc con ({viecCon.length})</TabsTrigger>
          <TabsTrigger value='hoat_dong'>Hoạt động</TabsTrigger>
          <TabsTrigger value='tro_chuyen'>Trò chuyện</TabsTrigger>
        </TabsList>
        <TabsContent value='binh_luan'>
          <BinhLuanTab
            ma={ma}
            trangThai={trangThai}
            binhLuan={binhLuan}
            tenVai={tenVai}
            onGui={onGuiBinhLuan}
          />
        </TabsContent>
        <TabsContent value='viec_con' className='space-y-3'>
          {viecCon.length > 0 ? (
            <div className='overflow-hidden rounded-lg border border-border'>
              {viecCon.map((v) => (
                <IssueRow key={v.ma} phieu={v} onOpen={onOpenIssue} />
              ))}
            </div>
          ) : (
            <p className='text-sm text-muted-foreground'>Chưa có việc con nào.</p>
          )}
          <Button
            type='button'
            size='sm'
            variant='outline'
            data-testid='issue-them-viec-con'
            onClick={() => onThemViecCon(ma)}
          >
            <Plus className='size-4' />
            Thêm việc con
          </Button>
        </TabsContent>
        <TabsContent value='hoat_dong'>
          {dong.length > 0 ? (
            <ul data-testid='issue-hoat-dong' className='space-y-1.5 text-sm'>
              {dong.map((d) => (
                <li key={d.khoa} className='flex flex-wrap justify-between gap-2'>
                  <span>{d.chu}</span>
                  <span className='text-xs text-muted-foreground'>{ngayGioVn(d.luc)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className='text-sm text-muted-foreground'>Chưa có hoạt động nào.</p>
          )}
        </TabsContent>
        <TabsContent value='tro_chuyen'>
          <div className='flex h-96 flex-col overflow-hidden rounded-lg border border-border'>
            <ChatThreadView
              key={ma}
              threadKey={issueThreadKey(ma)}
              emptyHint='Chưa có tin nào trên phiếu này. Gõ ở khung bên dưới để nhờ nhân sự.'
            />
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

export interface IssueDetailLiveProps {
  ma: string;
  ctx: PortalV2Context;
  phieu: PhieuDto | null;
  viecCon: readonly PhieuDto[];
  issueMeta: IssueMeta | null;
}

/** Tự tải bình luận, hoạt động, lượt chạy và tệp của phiếu rồi đưa vào `IssueDetailView`. */
export function IssueDetailLive({ ma, ctx, phieu, viecCon, issueMeta }: IssueDetailLiveProps) {
  const bl = useV6(`phieu-bl:${ma}`, (f) => layBinhLuan(ma, f));
  const hd = useV6(`phieu-hd:${ma}`, (f) => layHoatDong(ma, f));
  const luot = useV6(`phieu-luot:${ma}`, (f) => layLuotChay({ ma_phieu: ma, gioi_han: 20 }, f));
  const [tep, setTep] = useState<TaskFiles | null>(null);
  useEffect(() => {
    const ctrl = new AbortController();
    setTep(null);
    fetchTaskFiles(ma, ctrl.signal)
      .then(setTep)
      .catch(() => undefined);
    return () => ctrl.abort();
  }, [ma]);

  const tenVai = (slug: string): string =>
    ctx.fullRoster.find((r) => r.slug === slug)?.display_name ??
    ctx.nhanSu?.find((n) => n.slug === slug)?.ten ??
    slug;

  const gui = async (noiDung: string, moLai: boolean): Promise<{ ok: boolean; cau: string }> => {
    const kq = await guiBinhLuan(ma, noiDung, moLai);
    if (!kq.ok) {
      return { ok: false, cau: loiGhi(kq.status, kq.data?.detail, 'Không gửi được bình luận, thử lại.') };
    }
    lamMoiV6();
    void ctx.onRefresh?.();
    return { ok: true, cau: cauSauBinhLuan(kq.data) };
  };

  return (
    <IssueDetailView
      key={ma}
      ma={ma}
      phieu={phieu}
      viecCon={viecCon}
      issue={issueMeta}
      binhLuan={bl === null ? null : bl.trang === 'co' ? bl.data : []}
      hoatDong={hd === null ? null : hd.trang === 'co' ? hd.data : []}
      luotChay={luot !== null && luot.trang === 'co' ? luot.data : null}
      nhanSuNhan={ctx.nhanSu?.find((n) => n.slug === phieu?.nguoi_nhan) ?? null}
      files={tep}
      tenVai={tenVai}
      onOpenIssue={(m) => ctx.onOpenIssue?.(m)}
      onThemViecCon={(m) => ctx.onNewIssue?.({ phieuCha: m })}
      onGuiBinhLuan={gui}
      onChoChayLai={async () => {
        const kq = await guiChoChayLai(ma);
        if (kq.ok) {
          lamMoiV6();
          void ctx.onRefresh?.();
        }
        return kq;
      }}
    />
  );
}
