// typescript ~5.9 / src/portal-v2/features/chu/ChuHomePage.tsx / Một trang cho chủ shop trên điện thoại: đèn trạng thái và ba thẻ (docs/27)
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { Menu } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { laCauHoiCuaChu } from './cauHoiChu.js';
import { CauHoiCuaEm } from './CauHoiCuaEm.js';
import {
  type ChoDuyet,
  datTamDung,
  type DenData,
  type DenViec,
  fetchChoDuyet,
  fetchDen,
  khoiDongLaiWorkflow,
  type NguoiGoi,
} from './chuApi.js';
import { DenTrangThai } from './DenTrangThai.js';
import { KetQuaTab } from './KetQuaTab.js';
import { TheQuangCaoHomNayTuDong } from './KhoiQuangCao.js';
import { NhanAiTab } from './NhanAiTab.js';
import { soHuyHieuTuanNay } from './quangCaoLogic.js';
import { TuanNayTab } from './TuanNayTab.js';
import { hanhDongTuViec, type TheId, useTheParam, xoaTheTrenDiaChi } from './useTheParam.js';
import { xuLyKhoiDongLai } from './xuLyKhoiDongLai.js';

const CHU_POLL_MS = 15_000;

/** Mất liên lạc thì nói thẳng, không giữ đèn xanh cũ. */
const DEN_MAT_KET_NOI: DenData = {
  mau: 'vang',
  cau: 'Em chưa kết nối được máy văn phòng. Anh/chị thử lại sau ít phút.',
  viec: null,
  goi: null,
};

const TEN_THE: ReadonlyArray<{ id: TheId; ten: string }> = [
  { id: 'tuan-nay', ten: 'Tuần này' },
  { id: 'ket-qua', ten: 'Kết quả' },
  { id: 'nhan-ai', ten: 'Nhắn AI' },
];

export interface ChuHomePageProps {
  ctx: PortalV2Context;
  denBanDau?: DenData;
  choDuyetBanDau?: ChoDuyet;
}

export function ChuHomePage({ ctx, denBanDau, choDuyetBanDau }: ChuHomePageProps) {
  const [the, chonThe] = useTheParam();
  const [den, setDen] = useState<DenData | null>(denBanDau ?? null);
  const [choDuyet, setChoDuyet] = useState<ChoDuyet | null>(choDuyetBanDau ?? null);
  const [dangBan, setDangBan] = useState(false);
  const [ghiChu, setGhiChu] = useState('');
  const [moCauHoi, setMoCauHoi] = useState(false);
  const [dangGuiTraLoi, setDangGuiTraLoi] = useState(false);
  const cauHoi = (ctx.pendingQuestions ?? []).filter(laCauHoiCuaChu);
  const [dienSan, setDienSan] = useState('');
  const tenTrang =
    ctx.workspaces?.find((w) => w.slug === ctx.activeCompanySlug)?.display_name ??
    'Trang của anh/chị';

  const taiLai = useCallback(async () => {
    const [denMoi, choMoi] = await Promise.all([fetchDen(), fetchChoDuyet()]);
    setDen(denMoi ?? DEN_MAT_KET_NOI);
    if (choMoi) setChoDuyet(choMoi);
  }, []);

  useEffect(() => {
    void taiLai();
    const timer = setInterval(() => void taiLai(), CHU_POLL_MS);
    return () => clearInterval(timer);
  }, [taiLai]);

  const onViec = async (viec: DenViec) => {
    const hanhDong = hanhDongTuViec(viec.the);
    if (hanhDong.loai === 'mo-the') {
      chonThe(hanhDong.the);
      return;
    }
    if (hanhDong.loai === 'khoi-dong-lai') {
      await xuLyKhoiDongLai(() => khoiDongLaiWorkflow(), setGhiChu, taiLai, setDangBan);
      return;
    }
    setDangBan(true);
    setGhiChu('');
    const res = await datTamDung(false);
    if (!res.ok) setGhiChu(res.data.detail || 'Chưa chạy lại được, anh/chị bấm lại giúp em.');
    await taiLai();
    setDangBan(false);
  };

  const onGoi = (goi: NguoiGoi) => {
    if (!goi.dien_thoai) setGhiChu(`Em chưa có số điện thoại của anh ${goi.ten}.`);
  };

  const traLoi = async (questionId: string, answers: Record<string, string>) => {
    setDangGuiTraLoi(true);
    await ctx.onAnswerQuestion(questionId, 'answer', answers);
    setDangGuiTraLoi(false);
    setMoCauHoi(false);
    await taiLai();
  };

  // Huy hiệu "Tuần này" chỉ đếm bài: đề nghị quảng cáo hiện ngay trong thẻ "Quảng cáo hôm nay".
  const soBaiCho = soHuyHieuTuanNay(choDuyet);
  const veBangDieuKhien = (): void => {
    xoaTheTrenDiaChi();
    ctx.onNavigateSection('overview');
  };

  return (
    <div
      data-testid="chu-home"
      className="mx-auto flex w-full max-w-xl flex-col gap-3 px-3 pb-6 text-[17px] leading-relaxed"
    >
      <div className="sticky top-0 z-10 space-y-2 bg-background pt-3 pb-2">
        <button
          type="button"
          data-testid="chu-ve-bang-dieu-khien"
          onClick={veBangDieuKhien}
          className="flex min-h-12 w-full items-center gap-2 rounded-xl border bg-card px-3 text-start font-semibold"
        >
          <Menu aria-hidden="true" className="size-5 shrink-0" />
          <span className="flex-1">Bảng điều khiển</span>
          <span className="text-[16px] font-normal text-muted-foreground">Tổng quan, giao việc, nhân sự</span>
        </button>
        <DenTrangThai den={den} dangBan={dangBan} onViec={(v) => void onViec(v)} onGoi={onGoi} />
        {ghiChu ? (
          <p className="text-[16px] text-destructive" role="alert">
            {ghiChu}
          </p>
        ) : null}
        <div className="flex gap-1.5" role="tablist" aria-label="Các mục">
          {TEN_THE.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={the === item.id}
              onClick={() => {
                setDienSan('');
                chonThe(item.id);
              }}
              className={cn(
                'flex min-h-12 flex-1 items-center justify-center gap-1.5 rounded-xl border px-1 font-semibold',
                the === item.id ? 'border-primary bg-primary text-primary-foreground' : 'bg-card',
              )}
            >
              <span>{item.ten}</span>
              {item.id === 'tuan-nay' && soBaiCho > 0 ? (
                <span
                  className="inline-flex min-w-6 items-center justify-center rounded-full bg-amber-500 px-1.5 text-[16px] font-bold text-amber-950"
                  data-testid="chu-so-cho"
                >
                  {soBaiCho}
                </span>
              ) : null}
            </button>
          ))}
        </div>
      </div>

      {cauHoi.length > 0 ? (
        <div className="space-y-2">
          <button
            type="button"
            aria-expanded={moCauHoi}
            onClick={() => setMoCauHoi((mo) => !mo)}
            className="min-h-14 w-full rounded-xl border-2 border-amber-500 bg-amber-500/10 px-4 py-2 text-start font-semibold"
          >
            {`Em có ${cauHoi.length} câu muốn hỏi anh/chị · ${moCauHoi ? 'Đóng lại' : 'Bấm để trả lời'}`}
          </button>
          {moCauHoi ? (
            <CauHoiCuaEm
              key={cauHoi[0].question_id}
              batch={cauHoi[0]}
              dangGui={dangGuiTraLoi}
              onTraLoi={(id, answers) => void traLoi(id, answers)}
            />
          ) : null}
        </div>
      ) : null}

      <TheQuangCaoHomNayTuDong />

      <div role="tabpanel">
        {the === 'tuan-nay' ? (
          <TuanNayTab
            tenTrang={tenTrang}
            onSua={(prefill) => {
              setDienSan(prefill);
              chonThe('nhan-ai');
            }}
            onThayDoi={() => void taiLai()}
          />
        ) : the === 'ket-qua' ? (
          <KetQuaTab />
        ) : (
          <NhanAiTab ctx={ctx} prefill={dienSan} />
        )}
      </div>

      <button
        type="button"
        onClick={veBangDieuKhien}
        className="mt-3 min-h-12 rounded-xl border bg-card px-4 font-medium"
      >
        Xem văn phòng AI
      </button>
    </div>
  );
}
