// typescript ~5.9 / src/portal-v2/features/thu-vien/TaoAnhAi.tsx / Khối "Tạo bằng AI" trong biểu mẫu nhân vật
import { laTrenMayChu } from '@v2/components/tu-xa/tuXaApi.js';
import { Button } from '@v2/components/ui/button.js';
import { Input } from '@v2/components/ui/input.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Check, Copy, Loader2, Sparkles } from 'lucide-react';
import { useEffect, useId, useState } from 'react';

import {
  type AnhSanPham,
  datMaGoogle,
  giaVnd,
  type Gioi,
  layMoTa,
  layTaoAnh,
  taoAnhAi,
  type TrangThaiTaoAnh,
  type Tuoi,
  TUOI_CHON,
} from './taoAnhApi.js';

export interface TaoAnhAiProps {
  gioi: Gioi;
  toc: string;
  trangPhuc: string;
  /** Tên tệp ảnh đang chọn, để đánh dấu trong bốn ảnh. */
  dangChon: string;
  onChon: (anh: AnhSanPham) => void;
  /** Test truyền sẵn; không truyền thì tự đọc từ máy chủ. */
  banDau?: TrangThaiTaoAnh;
  hostname?: string;
}

export function TaoAnhAi({ gioi, toc, trangPhuc, dangChon, onChon, banDau, hostname }: TaoAnhAiProps) {
  const idMoTa = useId();
  const idMa = useId();
  const trenMay = laTrenMayChu(hostname ?? (typeof window === 'undefined' ? '' : window.location.hostname));
  const [tt, datTt] = useState<TrangThaiTaoAnh | null>(banDau ?? null);
  const [tuoi, datTuoi] = useState<Tuoi>('26-35');
  const [moTa, datMoTa] = useState('');
  const [anh, datAnh] = useState<AnhSanPham[]>([]);
  const [ma, datMa] = useState('');
  const [doiMa, datDoiMa] = useState(false);
  const [ban, datBan] = useState<'' | 'anh' | 'ma' | 'chep'>('');
  const [loi, datLoi] = useState('');
  const [bao, datBao] = useState('');

  useEffect(() => {
    if (banDau) return;
    let con = true;
    void layTaoAnh().then((t) => {
      if (!con) return;
      if (t) datTt(t);
      else datLoi('Chưa đọc được phần tạo ảnh, anh/chị đóng ra mở lại giúp em.');
    });
    return () => {
      con = false;
    };
  }, [banDau]);

  const du = { gioi, tuoi, mo_ta: moTa, toc, trang_phuc: trangPhuc };
  const batDau = (viec: 'anh' | 'ma' | 'chep') => {
    datBan(viec);
    datLoi('');
    datBao('');
  };

  const tao = async (): Promise<void> => {
    batDau('anh');
    const kq = await taoAnhAi(du);
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    datAnh(kq.anh);
    datTt(kq.trangThai);
  };

  const luuMa = async (giaTri: string): Promise<void> => {
    batDau('ma');
    const kq = await datMaGoogle(giaTri);
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    datTt(kq.trangThai);
    datMa('');
    datDoiMa(false);
    datBao(kq.trangThai.co_ma ? 'Đã nhận mã, anh/chị bấm tạo ảnh được rồi.' : 'Đã bỏ mã Google.');
  };

  const chep = async (): Promise<void> => {
    batDau('chep');
    const kq = await layMoTa(du);
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    try {
      await navigator.clipboard.writeText(kq.moTa);
      datBao('Đã chép mô tả. Dán vào Gemini, lưu ảnh ưng ý rồi bấm Chọn ảnh có sẵn.');
    } catch {
      // Trình duyệt không cho chép (trang không https): hiện chữ để chủ tự chép.
      datBao(kq.moTa);
    }
  };

  if (tt === null) {
    return <p className={cn('text-sm', loi ? 'text-destructive' : 'text-muted-foreground')}>{loi || 'Đang tải…'}</p>;
  }
  const hienMa = !tt.co_ma || doiMa;
  return (
    <section className="space-y-3 rounded-xl border bg-muted/25 p-3.5" data-testid="tao-anh-ai" aria-label="Tạo bằng AI">
      <div className="space-y-1">
        <p className="text-sm font-medium">Độ tuổi</p>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Độ tuổi">
          {TUOI_CHON.map((t) => (
            <button
              key={t}
              type="button"
              aria-pressed={tuoi === t}
              onClick={() => datTuoi(t)}
              className={cn(
                'h-9 rounded-full border px-3.5 text-sm outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50',
                tuoi === t
                  ? 'border-primary bg-primary/10 font-medium text-foreground'
                  : 'border-input bg-background text-muted-foreground hover:text-foreground',
              )}
            >
              {t.replace('-', '–')}
            </button>
          ))}
        </div>
      </div>
      <div className="space-y-1">
        <label htmlFor={idMoTa} className="block text-sm font-medium">
          Người này trông thế nào?
        </label>
        <Textarea
          id={idMoTa}
          value={moTa}
          maxLength={400}
          rows={2}
          placeholder="Chủ tiệm tạp hoá, mặt tròn, cười hiền, đứng ở quầy hàng"
          onChange={(e) => datMoTa(e.target.value)}
        />
        <p className="text-xs text-muted-foreground">
          Giới tính, kiểu tóc, trang phục lấy từ các ô trong biểu mẫu này. Không tả theo người có thật.
        </p>
      </div>

      {anh.length > 0 ? (
        <div className="space-y-1.5">
          <p className="text-sm font-medium">Bấm vào ảnh ưng ý</p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {anh.map((a, i) => (
              <button
                key={a.tep}
                type="button"
                aria-pressed={dangChon === a.tep}
                aria-label={`Chọn ảnh ${i + 1}`}
                onClick={() => onChon(a)}
                className={cn(
                  'relative aspect-[3/4] overflow-hidden rounded-lg outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50',
                  dangChon === a.tep ? 'ring-[3px] ring-primary' : 'hover:opacity-85',
                )}
              >
                <img src={a.url} alt="" className="size-full object-cover" />
                {dangChon === a.tep ? (
                  <span className="absolute inset-x-1.5 bottom-1.5 flex items-center justify-center gap-1 rounded-md bg-background/90 py-1 text-xs font-medium text-foreground">
                    <Check className="size-3.5" aria-hidden="true" />
                    Đã chọn
                  </span>
                ) : null}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {tt.co_ma && !doiMa ? (
        <div className="space-y-1.5">
          <Button
            type="button"
            disabled={ban !== '' || tt.con_lai_hom_nay < tt.so_anh}
            onClick={() => void tao()}
            data-testid="tao-anh-ai-nut"
          >
            {ban === 'anh' ? (
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles className="size-4" aria-hidden="true" />
            )}
            {ban === 'anh'
              ? 'Đang tạo, chờ khoảng một phút…'
              : `${anh.length > 0 ? `Tạo ${tt.so_anh} ảnh khác` : `Tạo ${tt.so_anh} ảnh`} (khoảng ${giaVnd(tt.gia_vnd)})`}
          </Button>
          <p className="text-xs text-muted-foreground">
            Tiền tính vào tài khoản Google của anh/chị. Hôm nay còn tạo được {tt.con_lai_hom_nay} ảnh.
            {trenMay ? (
              <>
                {' '}
                <button type="button" className="text-primary hover:underline" onClick={() => datDoiMa(true)}>
                  Đổi mã Google
                </button>
              </>
            ) : null}
          </p>
        </div>
      ) : null}

      {hienMa ? (
        <div className="space-y-3 border-t pt-3">
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Cách 1: tạo ngay ở đây, khoảng {giaVnd(tt.gia_vnd)} mỗi lượt {tt.so_anh} ảnh</p>
            {trenMay ? (
              <>
                <p className="text-sm text-muted-foreground">
                  Mở{' '}
                  <a href={tt.trang_tao_ma} target="_blank" rel="noreferrer" className="text-primary underline">
                    Google AI Studio
                  </a>
                  , bấm Create API key, bật thanh toán cho mã đó rồi dán vào đây. Chỉ làm một lần.
                </p>
                <label htmlFor={idMa} className="sr-only">
                  Mã Google
                </label>
                <div className="flex gap-2">
                  <Input
                    id={idMa}
                    type="password"
                    autoComplete="off"
                    value={ma}
                    placeholder="Dán mã Google"
                    onChange={(e) => datMa(e.target.value)}
                  />
                  <Button
                    type="button"
                    disabled={ban !== '' || !ma.trim()}
                    onClick={() => void luuMa(ma)}
                    data-testid="tao-anh-ai-luu-ma"
                  >
                    {ban === 'ma' ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : null}
                    Lưu mã
                  </Button>
                </div>
                {doiMa ? (
                  <div className="flex gap-3 text-sm">
                    <button type="button" className="text-muted-foreground hover:underline" onClick={() => datDoiMa(false)}>
                      Giữ mã cũ
                    </button>
                    <button type="button" className="text-destructive hover:underline" onClick={() => void luuMa('')}>
                      Bỏ mã
                    </button>
                  </div>
                ) : null}
              </>
            ) : (
              <p className="text-sm text-muted-foreground">Dán mã Google ngay trên máy chủ, không làm được qua mạng ngoài.</p>
            )}
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Cách 2: miễn phí, tạo trong ứng dụng Gemini</p>
            <p className="text-sm text-muted-foreground">
              Chép mô tả viết sẵn, dán vào{' '}
              <a href={tt.trang_gemini} target="_blank" rel="noreferrer" className="text-primary underline">
                Gemini
              </a>
              , lưu ảnh ưng ý rồi bấm Chọn ảnh có sẵn.
            </p>
            <Button type="button" variant="outline" disabled={ban !== ''} onClick={() => void chep()} data-testid="tao-anh-ai-chep">
              <Copy className="size-4" aria-hidden="true" />
              Chép mô tả
            </Button>
          </div>
        </div>
      ) : null}
      {loi ? (
        <p role="alert" className="text-sm font-medium text-destructive">
          {loi}
        </p>
      ) : null}
      {bao ? (
        <p role="status" className="max-h-40 overflow-y-auto text-sm whitespace-pre-wrap">
          {bao}
        </p>
      ) : null}
    </section>
  );
}
