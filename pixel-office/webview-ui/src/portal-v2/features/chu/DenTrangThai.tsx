// typescript ~5.9 / src/portal-v2/features/chu/DenTrangThai.tsx / Đèn trạng thái đăng bài: chỉ hiện (trên mọi trang) khi có sự cố cần chủ biết
import { Button } from '@v2/components/ui/button.js';
import { cn } from '@v2/lib/utils.js';
import { TriangleAlert } from 'lucide-react';
import { useState } from 'react';

import { datTamDung, type DenData, type DenViec, fetchDen, khoiDongLaiWorkflow, type NguoiGoi } from './chuApi.js';
import { useHoiDinhKyCoTai } from './useMotChoDuyet.js';
import { hanhDongTuViec } from './useTheParam.js';
import { xuLyKhoiDongLai } from './xuLyKhoiDongLai.js';

const NHIP_DEN_MS = 15_000;

/** Mất liên lạc thì nói thẳng, không im lặng như đang ổn. */
const DEN_MAT_KET_NOI: DenData = {
  mau: 'vang',
  cau: 'Em chưa kết nối được máy văn phòng. Anh/chị thử lại sau ít phút.',
  viec: null,
  goi: null,
};

/** Một lần hỏi trượt (máy đang bận) thì giữ đèn cũ; trượt hai lần liền mới nói mất kết nối. */
// eslint-disable-next-line react-refresh/only-export-components
export function taoHoiDen(hoi: () => Promise<DenData | null> = fetchDen): () => Promise<DenData | null> {
  let truot = 0;
  return async () => {
    const den = await hoi();
    truot = den ? 0 : truot + 1;
    return den ?? (truot >= 2 ? DEN_MAT_KET_NOI : null);
  };
}

const hoiDen = taoHoiDen();

/** Đèn xanh thì không chiếm chỗ; "còn bài chờ" đã có dải báo duyệt bài ngay dưới. */
// eslint-disable-next-line react-refresh/only-export-components
export function denCanHien(den: DenData | null): den is DenData {
  if (!den || den.mau === 'xanh') return false;
  return !(den.viec && hanhDongTuViec(den.viec.the).loai === 'mo-the');
}

export interface DenTrangThaiProps {
  den: DenData;
  onViec: (viec: DenViec) => void;
  onGoi: (goi: NguoiGoi) => void;
  dangBan?: boolean;
  ghiChu?: string;
}

export function DenTrangThai({ den, onViec, onGoi, dangBan = false, ghiChu = '' }: DenTrangThaiProps) {
  const do_ = den.mau === 'do';
  const soDienThoai = den.goi?.dien_thoai.replace(/[^\d+]/g, '') ?? '';
  return (
    <section
      className={cn(
        'mb-3.5 flex flex-wrap items-center gap-3 rounded-lg border px-4 py-3',
        do_ ? 'border-destructive/60 bg-destructive/10' : 'border-amber-500/60 bg-amber-500/10',
      )}
      data-testid="den-trang-thai"
      data-mau={den.mau}
      role="status"
    >
      <span
        className={cn(
          'flex size-9 shrink-0 items-center justify-center rounded-full',
          do_ ? 'bg-destructive/20 text-destructive' : 'bg-amber-500/20 text-amber-700 dark:text-amber-300',
        )}
      >
        <TriangleAlert className="size-4" aria-hidden="true" />
      </span>
      <p className="min-w-0 flex-1 text-sm font-semibold">{den.cau}</p>
      {den.viec || den.goi ? (
        <div className="flex w-full flex-wrap gap-2 @2xl/main:w-auto">
          {den.viec ? (
            <Button
              type="button"
              className="flex-1"
              disabled={dangBan}
              onClick={() => den.viec && onViec(den.viec)}
            >
              {den.viec.nhan}
            </Button>
          ) : null}
          {den.goi ? (
            <Button asChild variant="outline" className="flex-1">
              <a
                href={soDienThoai ? `tel:${soDienThoai}` : undefined}
                role="button"
                onClick={() => den.goi && onGoi(den.goi)}
              >
                Gọi anh {den.goi.ten}
              </a>
            </Button>
          ) : null}
        </div>
      ) : null}
      {ghiChu ? (
        <p className="w-full text-sm" role="alert">
          {ghiChu}
        </p>
      ) : null}
    </section>
  );
}

/** Đèn tự hỏi máy chủ mỗi 15 giây và tự làm việc của nút. `onDaDoi`: tải lại lô tuần sau khi chạy lại đăng bài. */
export function DenTrangThaiTuDong({ onDaDoi }: { onDaDoi?: () => Promise<void> }) {
  const { duLieu: den, taiLai } = useHoiDinhKyCoTai(hoiDen, NHIP_DEN_MS);
  const [dangBan, setDangBan] = useState(false);
  const [ghiChu, setGhiChu] = useState('');
  if (!denCanHien(den)) return null;

  const onViec = async (viec: DenViec) => {
    if (hanhDongTuViec(viec.the).loai === 'khoi-dong-lai') {
      await xuLyKhoiDongLai(() => khoiDongLaiWorkflow(), setGhiChu, taiLai, setDangBan);
      return;
    }
    setDangBan(true);
    setGhiChu('');
    const res = await datTamDung(false);
    if (!res.ok) setGhiChu(res.data.detail || 'Chưa chạy lại được, anh/chị bấm lại giúp em.');
    await Promise.all([taiLai(), onDaDoi?.()]);
    setDangBan(false);
  };

  return (
    <DenTrangThai
      den={den}
      dangBan={dangBan}
      ghiChu={ghiChu}
      onViec={(v) => void onViec(v)}
      onGoi={(goi) => {
        if (!goi.dien_thoai) setGhiChu(`Em chưa có số điện thoại của anh ${goi.ten}.`);
      }}
    />
  );
}
