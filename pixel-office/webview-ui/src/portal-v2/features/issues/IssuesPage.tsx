// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/IssuesList.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/IssuesPage.tsx / Danh sách phiếu: tìm, lọc, sắp xếp, gom nhóm
import { Button } from '@v2/components/ui/button.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
import { Input } from '@v2/components/ui/input.js';
import { Popover, PopoverContent, PopoverTrigger } from '@v2/components/ui/popover.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  ArrowDownUp,
  ChevronDown,
  ChevronRight,
  Filter,
  Layers,
  LayoutGrid,
  List,
  Plus,
  Radar,
  Search,
} from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';

import {
  danhSach,
  type DuAn,
  layDanhSachPhieu,
  loiGhi,
  type PhieuDto,
  suaPhieu,
  type TrangThai,
  type UuTien,
} from '../../api/phieuApi.js';
import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { KhungTrang } from '../../components/layout/KhungTrang.js';
import { BangKeoTha } from '../../components/phieu/BangKeoTha.js';
import { IssueRow } from '../../components/phieu/IssueRow.js';
import { KhoiBaiChoDuyet } from '../chu/KhoiBaiChoDuyet.js';
import { moTuanNayTheoManHinh, useChoDuyet, usePhieuCoBai } from '../chu/useMotChoDuyet.js';
import { apGhiDe, ketQuaTha } from '../phieu/keoTha.js';
import {
  type CheDoXem,
  docCheDoXem,
  ghiCheDoXem,
  type Gom,
  gomPhieu,
  locPhieu,
  type SapXep,
  sapXepPhieu,
} from '../phieu/locPhieu.js';
import {
  CAU_KHONG_KEO_TAY,
  COT_BANG,
  NHAN_TRANG_THAI,
  NHAN_UU_TIEN,
  THU_TU_UU_TIEN,
} from '../phieu/trangThai.js';
import { quetPhieuKet } from './quetPhieuKet.js';

export interface IssuesPageProps {
  phieu: readonly PhieuDto[];
  trang: 'dang_tai' | 'co' | 'chua_co' | 'loi';
  duAn: readonly DuAn[];
  coBai: ReadonlyMap<string, string>;
  soBaiChoDuyet: number;
  xemBanDau?: CheDoXem;
  onOpenIssue: (ma: string) => void;
  onNewIssue: () => void;
  onMoTuanNay: () => void;
  /** Gọi sau khi quét phiếu kẹt xong, để vỏ tải lại. */
  onDaGhi?: () => void;
}

const NHAN_GOM: Record<Gom, string> = {
  trang_thai: 'Trạng thái',
  uu_tien: 'Ưu tiên',
  nguoi_nhan: 'Người nhận',
  du_an: 'Dự án',
  khong: 'Không gom',
};
const NHAN_SAP_XEP: Record<SapXep, string> = {
  cap_nhat: 'Cập nhật gần nhất',
  tao_luc: 'Mới tạo',
  uu_tien: 'Ưu tiên',
  ma: 'Mã phiếu',
};

function luuTru(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

function bat<T>(ds: readonly T[], v: T): T[] {
  return ds.includes(v) ? ds.filter((x) => x !== v) : [...ds, v];
}

function MucLoc<T extends string | number>({
  tieuDe,
  muc,
  chon,
  onDoi,
}: {
  tieuDe: string;
  muc: { gia: T; nhan: string }[];
  chon: readonly T[];
  onDoi: (gia: T) => void;
}) {
  if (muc.length === 0) return null;
  return (
    <div className='space-y-1'>
      <p className='text-xs font-medium text-muted-foreground'>{tieuDe}</p>
      {muc.map((m) => (
        <label key={String(m.gia)} className='flex cursor-pointer items-center gap-2 text-sm'>
          <Checkbox checked={chon.includes(m.gia)} onCheckedChange={() => onDoi(m.gia)} />
          {m.nhan}
        </label>
      ))}
    </div>
  );
}

function ChonMot<T extends string>({
  gia,
  nhan,
  chon,
  onChon,
}: {
  gia: T;
  nhan: string;
  chon: boolean;
  onChon: (g: T) => void;
}) {
  return (
    <Button
      type='button'
      variant='ghost'
      size='sm'
      className={`w-full justify-start text-xs ${chon ? 'bg-accent' : ''}`}
      onClick={() => onChon(gia)}
    >
      {nhan}
    </Button>
  );
}

export function IssuesPage({
  phieu,
  trang,
  duAn,
  coBai,
  soBaiChoDuyet,
  xemBanDau,
  onOpenIssue,
  onNewIssue,
  onMoTuanNay,
  onDaGhi,
}: IssuesPageProps) {
  const [xem, datXem] = useState<CheDoXem>(() => xemBanDau ?? docCheDoXem(luuTru()));
  const [dangQuet, setDangQuet] = useState(false);
  const [thongBaoQuet, setThongBaoQuet] = useState<{ ok: boolean; cau: string } | null>(null);
  const [ghiDe, setGhiDe] = useState<Record<string, TrangThai>>({});
  const [thongBaoBang, setThongBaoBang] = useState<string | null>(null);
  const dangGui = useRef(new Set<string>());

  // Danh sách mới về thì bỏ các ghi đè đã gửi xong; ghi đè còn đang chờ máy chủ thì giữ.
  useEffect(() => {
    setGhiDe((g) => {
      const giu = Object.entries(g).filter(([ma]) => dangGui.current.has(ma));
      return giu.length === Object.keys(g).length ? g : Object.fromEntries(giu);
    });
  }, [phieu]);

  const thaThe = async (ma: string, den: TrangThai): Promise<void> => {
    const goc = phieu.find((p) => p.ma === ma);
    if (!goc) return;
    const kq = ketQuaTha(apGhiDe([goc], ghiDe)[0] ?? goc, den);
    if (kq.loai === 'bo_qua') return;
    if (kq.loai === 'bat_ve') {
      setThongBaoBang(kq.cau);
      return;
    }
    setThongBaoBang(null);
    dangGui.current.add(ma);
    setGhiDe((g) => ({ ...g, [ma]: den }));
    try {
      const r = await suaPhieu(ma, kq.than);
      if (r.ok) {
        lamMoiV6();
        onDaGhi?.();
      } else {
        setGhiDe((g) => Object.fromEntries(Object.entries(g).filter(([k]) => k !== ma)));
        setThongBaoBang(loiGhi(r.status, r.data?.detail, CAU_KHONG_KEO_TAY));
      }
    } finally {
      dangGui.current.delete(ma);
    }
  };

  const doi = (moi: CheDoXem): void => {
    datXem(moi);
    ghiCheDoXem(luuTru(), moi);
  };

  const tenDuAn = (id: number): string => duAn.find((d) => d.id === id)?.ten ?? `Dự án ${id}`;
  const phieuBang = useMemo(
    () => sapXepPhieu(locPhieu(apGhiDe(phieu, ghiDe), xem), xem.sapXep),
    [phieu, ghiDe, xem],
  );
  const nhom = useMemo(
    () =>
      gomPhieu(sapXepPhieu(locPhieu(phieu, xem), xem.sapXep), xem.gom, (id) =>
        duAn.find((d) => d.id === id)?.ten ?? `Dự án ${id}`,
      ),
    [phieu, xem, duAn],
  );
  const nguoiNhan = useMemo(() => {
    const m = new Map<string, string>();
    for (const p of phieu) m.set(p.nguoi_nhan, p.ten_nguoi_nhan || p.nguoi_nhan);
    return [...m.entries()].map(([gia, nhan]) => ({ gia, nhan }));
  }, [phieu]);

  const soLoc =
    xem.loc.trangThai.length + xem.loc.uuTien.length + xem.loc.nguoiNhan.length + xem.loc.duAn.length;

  const quetKet = async (): Promise<void> => {
    setDangQuet(true);
    try {
      const kq = await quetPhieuKet();
      setThongBaoQuet(kq);
      if (kq.ok) onDaGhi?.();
    } finally {
      setDangQuet(false);
    }
  };

  const thuGonNhom = (khoa: string): void =>
    doi({ ...xem, thuGon: bat(xem.thuGon, khoa) });

  let noiDung;
  if (trang === 'dang_tai') {
    noiDung = <p className='px-3 py-6 text-sm text-muted-foreground'>Đang tải…</p>;
  } else if (trang === 'loi') {
    noiDung = <p className='px-3 py-6 text-sm text-red-600 dark:text-red-400'>Không tải được danh sách phiếu.</p>;
  } else if (phieu.length === 0) {
    noiDung = (
      <p className='px-3 py-6 text-sm text-muted-foreground'>Chưa có phiếu nào. Bấm Giao việc mới để bắt đầu.</p>
    );
  } else if (nhom.length === 0) {
    noiDung = <p className='px-3 py-6 text-sm text-muted-foreground'>Không có phiếu nào khớp bộ lọc.</p>;
  } else if (xem.cheDo === 'bang') {
    noiDung = (
      <BangKeoTha
        phieu={phieuBang}
        coBai={coBai}
        thongBao={thongBaoBang}
        onTha={(ma, den) => void thaThe(ma, den)}
        onOpen={onOpenIssue}
      />
    );
  } else {
    noiDung = nhom.map((n) => {
      const dong = xem.gom === 'khong' ? false : xem.thuGon.includes(n.khoa);
      return (
        <section key={n.khoa}>
          {xem.gom !== 'khong' ? (
            <button
              type='button'
              data-testid={`issue-group-${n.khoa}`}
              aria-expanded={!dong}
              onClick={() => thuGonNhom(n.khoa)}
              className='flex w-full cursor-pointer items-center gap-1.5 rounded-lg py-1.5 pl-1 pr-3 text-left hover:bg-accent/50'
            >
              {dong ? (
                <ChevronRight className='size-4' aria-hidden='true' />
              ) : (
                <ChevronDown className='size-4' aria-hidden='true' />
              )}
              <span className='text-xs font-semibold uppercase tracking-wide'>{n.nhan}</span>
              <span className='text-xs font-normal text-muted-foreground'>{n.phieu.length}</span>
            </button>
          ) : null}
          {dong
            ? null
            : n.phieu.map((p) => (
                <IssueRow
                  key={p.ma}
                  phieu={p}
                  coBai={coBai.has(p.ma)}
                  {...(p.du_an_id !== null && xem.gom !== 'du_an' ? { tenDuAn: tenDuAn(p.du_an_id) } : {})}
                  onOpen={onOpenIssue}
                />
              ))}
        </section>
      );
    });
  }

  return (
    <KhungTrang tieuDe='Phiếu việc' moTa='Mọi việc đã giao cho đội AI, theo trạng thái' testId='v2-issues-page'>
      {soBaiChoDuyet > 0 ? <KhoiBaiChoDuyet soBai={soBaiChoDuyet} onMo={onMoTuanNay} /> : null}

      <div className='flex flex-wrap items-center gap-2'>
        <div className='relative min-w-40 flex-1'>
          <Search
            className='pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground'
            aria-hidden='true'
          />
          <Input
            value={xem.tim}
            onChange={(e) => doi({ ...xem, tim: e.target.value })}
            placeholder='Tìm phiếu theo mã hoặc tiêu đề'
            aria-label='Tìm phiếu'
            data-testid='issues-search'
            className='h-8 pl-8 text-sm'
          />
        </div>

        <Popover>
          <PopoverTrigger asChild>
            <Button type='button' variant='outline' size='sm' className='h-8 gap-1.5 text-xs'>
              <Filter className='size-3.5' aria-hidden='true' />
              Lọc{soLoc > 0 ? ` (${soLoc})` : ''}
            </Button>
          </PopoverTrigger>
          <PopoverContent align='end' className='max-h-96 w-64 space-y-3 overflow-y-auto'>
            <MucLoc<TrangThai>
              tieuDe='Trạng thái'
              muc={COT_BANG.map((t) => ({ gia: t, nhan: NHAN_TRANG_THAI[t] }))}
              chon={xem.loc.trangThai}
              onDoi={(g) => doi({ ...xem, loc: { ...xem.loc, trangThai: bat(xem.loc.trangThai, g) } })}
            />
            <MucLoc<UuTien>
              tieuDe='Ưu tiên'
              muc={THU_TU_UU_TIEN.map((u) => ({ gia: u, nhan: NHAN_UU_TIEN[u] }))}
              chon={xem.loc.uuTien}
              onDoi={(g) => doi({ ...xem, loc: { ...xem.loc, uuTien: bat(xem.loc.uuTien, g) } })}
            />
            <MucLoc<string>
              tieuDe='Người nhận'
              muc={nguoiNhan}
              chon={xem.loc.nguoiNhan}
              onDoi={(g) => doi({ ...xem, loc: { ...xem.loc, nguoiNhan: bat(xem.loc.nguoiNhan, g) } })}
            />
            <MucLoc<number | 'khong'>
              tieuDe='Dự án'
              muc={[
                ...duAn.map((d) => ({ gia: d.id as number | 'khong', nhan: d.ten })),
                { gia: 'khong' as const, nhan: 'Không thuộc dự án' },
              ]}
              chon={xem.loc.duAn}
              onDoi={(g) => doi({ ...xem, loc: { ...xem.loc, duAn: bat(xem.loc.duAn, g) } })}
            />
            {soLoc > 0 ? (
              <Button
                type='button'
                variant='ghost'
                size='sm'
                className='w-full text-xs'
                onClick={() => doi({ ...xem, loc: { trangThai: [], uuTien: [], nguoiNhan: [], duAn: [] } })}
              >
                Xoá bộ lọc
              </Button>
            ) : null}
          </PopoverContent>
        </Popover>

        <Popover>
          <PopoverTrigger asChild>
            <Button type='button' variant='outline' size='sm' className='h-8 gap-1.5 text-xs'>
              <ArrowDownUp className='size-3.5' aria-hidden='true' />
              Sắp xếp
            </Button>
          </PopoverTrigger>
          <PopoverContent align='end' className='w-52 p-1'>
            {(Object.keys(NHAN_SAP_XEP) as SapXep[]).map((s) => (
              <ChonMot
                key={s}
                gia={s}
                nhan={NHAN_SAP_XEP[s]}
                chon={xem.sapXep === s}
                onChon={(g) => doi({ ...xem, sapXep: g })}
              />
            ))}
          </PopoverContent>
        </Popover>

        {xem.cheDo === 'danh_sach' ? (
        <Popover>
          <PopoverTrigger asChild>
            <Button type='button' variant='outline' size='sm' className='h-8 gap-1.5 text-xs'>
              <Layers className='size-3.5' aria-hidden='true' />
              Gom nhóm
            </Button>
          </PopoverTrigger>
          <PopoverContent align='end' className='w-48 p-1'>
            {(Object.keys(NHAN_GOM) as Gom[]).map((g) => (
              <ChonMot
                key={g}
                gia={g}
                nhan={NHAN_GOM[g]}
                chon={xem.gom === g}
                onChon={(v) => doi({ ...xem, gom: v })}
              />
            ))}
          </PopoverContent>
        </Popover>
        ) : null}

        <div className='flex items-center rounded-md border' role='group' aria-label='Cách xem'>
          <Button
            type='button'
            variant='ghost'
            size='sm'
            data-testid='issues-view-list'
            aria-label='Xem dạng danh sách'
            aria-pressed={xem.cheDo === 'danh_sach'}
            title='Danh sách'
            className={`h-8 rounded-r-none px-2 ${xem.cheDo === 'danh_sach' ? 'bg-accent' : ''}`}
            onClick={() => doi({ ...xem, cheDo: 'danh_sach' })}
          >
            <List className='size-3.5' aria-hidden='true' />
          </Button>
          <Button
            type='button'
            variant='ghost'
            size='sm'
            data-testid='issues-view-board'
            aria-label='Xem dạng bảng'
            aria-pressed={xem.cheDo === 'bang'}
            title='Bảng'
            className={`h-8 rounded-l-none px-2 ${xem.cheDo === 'bang' ? 'bg-accent' : ''}`}
            onClick={() => doi({ ...xem, cheDo: 'bang' })}
          >
            <LayoutGrid className='size-3.5' aria-hidden='true' />
          </Button>
        </div>

        <Button
          type='button'
          variant='outline'
          size='sm'
          className='h-8 gap-1.5 text-xs'
          data-testid='issues-quet-ket'
          disabled={dangQuet}
          onClick={() => void quetKet()}
        >
          <Radar className='size-3.5' aria-hidden='true' />
          Quét phiếu kẹt quá 3 giờ
        </Button>
        <Button
          type='button'
          size='sm'
          className='h-8 gap-1.5 text-xs'
          data-testid='issues-new-issue'
          onClick={onNewIssue}
        >
          <Plus className='size-3.5' aria-hidden='true' />
          Giao việc mới
        </Button>
      </div>

      {thongBaoQuet ? (
        <p
          role='status'
          data-testid='issues-quet-ket-thong-bao'
          className={`rounded-md border px-3 py-1.5 text-xs ${
            thongBaoQuet.ok ? 'text-muted-foreground' : 'border-red-500/40 text-red-600 dark:text-red-400'
          }`}
        >
          {thongBaoQuet.cau}
        </p>
      ) : null}

      <div className='space-y-2'>{noiDung}</div>
    </KhungTrang>
  );
}

export function IssuesPageLive({ ctx }: { ctx: PortalV2Context }) {
  const ketQua = useV6('phieu-danh-sach', (f) => layDanhSachPhieu(undefined, f));
  const choDuyet = useChoDuyet();
  const coBai = usePhieuCoBai();
  return (
    <IssuesPage
      phieu={danhSach(ketQua)}
      trang={ketQua === null ? 'dang_tai' : ketQua.trang}
      duAn={ctx.duAn ?? []}
      coBai={coBai}
      soBaiChoDuyet={choDuyet?.bai ?? 0}
      onOpenIssue={(ma) => ctx.onOpenIssue?.(ma)}
      onNewIssue={() => ctx.onNewIssue?.()}
      onMoTuanNay={() => moTuanNayTheoManHinh(ctx)}
      onDaGhi={() => void ctx.onRefresh()}
    />
  );
}
