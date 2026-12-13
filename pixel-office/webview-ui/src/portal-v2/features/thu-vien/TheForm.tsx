// typescript ~5.9 / src/portal-v2/features/thu-vien/TheForm.tsx / Biểu mẫu thêm, sửa một nhân vật hoặc một sản phẩm
import { Button } from '@v2/components/ui/button.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
import { Input } from '@v2/components/ui/input.js';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@v2/components/ui/select.js';
import { cn } from '@v2/lib/utils.js';
import { ImagePlus, Loader2, Sparkles, X } from 'lucide-react';
import { type ReactNode, useId, useRef, useState } from 'react';

import { lamMoiV6 } from '../../api/useV6.js';
import { TaoAnhAi } from './TaoAnhAi.js';
import {
  type AnhSanPham,
  type Gioi,
  type LoaiNhanVat,
  luuThe,
  type Mien,
  type NhanVat,
  type SanPham,
  taiAnh,
  type ThuVien,
} from './thuVienApi.js';

const NHAN_ANH = 'image/jpeg,image/png,image/webp';
const GIONG_TU_CHON = 'tu_chon';

function Truong({ nhan, ghiChu, children }: { nhan: string; ghiChu?: string; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium">
        {nhan}
      </label>
      {children(id)}
      {ghiChu ? <p className="text-xs text-muted-foreground">{ghiChu}</p> : null}
    </div>
  );
}

function NhomNut<T extends string>({
  nhan,
  gia,
  chon,
  onChon,
}: {
  nhan: string;
  gia: readonly { value: T; nhan: string }[];
  chon: T | null;
  onChon: (v: T) => void;
}) {
  return (
    <div className="space-y-1">
      <p className="text-sm font-medium">{nhan}</p>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label={nhan}>
        {gia.map((g) => (
          <button
            key={g.value}
            type="button"
            aria-pressed={chon === g.value}
            onClick={() => onChon(g.value)}
            className={cn(
              'h-9 rounded-full border px-3.5 text-sm transition-colors outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50',
              chon === g.value
                ? 'border-primary bg-primary/10 font-medium text-foreground'
                : 'border-input bg-background text-muted-foreground hover:text-foreground',
            )}
          >
            {g.nhan}
          </button>
        ))}
      </div>
    </div>
  );
}

function HangNut({
  dangLuu,
  nhanLuu,
  onLuu,
  onHuy,
}: {
  dangLuu: boolean;
  nhanLuu: string;
  onLuu: () => void;
  onHuy: () => void;
}) {
  return (
    <div className="flex justify-end gap-2">
      <Button type="button" variant="ghost" onClick={onHuy}>
        Huỷ
      </Button>
      <Button type="button" disabled={dangLuu} onClick={onLuu} data-testid="thu-vien-luu">
        {dangLuu ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : null}
        {nhanLuu}
      </Button>
    </div>
  );
}

function BaoLoi({ loi }: { loi: string }) {
  return loi ? (
    <p role="alert" className="text-sm font-medium text-destructive">
      {loi}
    </p>
  ) : null;
}

export interface FormNhanVatProps {
  thuVien: ThuVien;
  cu?: NhanVat | null;
  onXong: (id: number) => void;
  onHuy: () => void;
}

export function FormNhanVat({ thuVien, cu = null, onXong, onHuy }: FormNhanVatProps) {
  const chonTep = useRef<HTMLInputElement>(null);
  const [anh, datAnh] = useState<{ tep: string; url: string } | null>(cu ? { tep: '', url: cu.anh } : null);
  const [ten, datTen] = useState(cu?.ten ?? '');
  const [gioi, datGioi] = useState<Gioi>(cu?.gioi ?? 'nu');
  const [mien, datMien] = useState<Mien>(cu?.mien ?? 'northern');
  const [loai, datLoai] = useState<LoaiNhanVat | null>(cu?.loai ?? null);
  const [choPhep, datChoPhep] = useState(Boolean(cu?.cho_phep_luc));
  const [toc, datToc] = useState(cu?.toc ?? '');
  const [trangPhuc, datTrangPhuc] = useState(cu?.trang_phuc ?? '');
  const [ghiChu, datGhiChu] = useState(cu?.ghi_chu ?? '');
  const [giong, datGiong] = useState(cu?.giong ?? GIONG_TU_CHON);
  const [moAi, datMoAi] = useState(false);
  const [macDinh, datMacDinh] = useState(cu?.mac_dinh ?? thuVien.nhan_vat.length === 0);
  const [ban, datBan] = useState<'' | 'anh' | 'luu'>('');
  const [loi, datLoi] = useState('');

  const doiAnh = async (tep: File): Promise<void> => {
    datBan('anh');
    datLoi('');
    const kq = await taiAnh(tep);
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    datAnh(kq.anh);
    // Thay ảnh là có thể thay người (ảnh AI đổi sang ảnh người thật): hỏi lại loại và lời đồng ý.
    datChoPhep(false);
    if (anh) datLoai(null);
  };

  const luu = async (): Promise<void> => {
    const thieu = !anh
      ? 'Anh/chị chọn ảnh chân dung giúp em.'
      : !ten.trim()
        ? 'Anh/chị điền tên nhân vật giúp em.'
        : loai === null
          ? 'Anh/chị chọn ảnh này là nhân vật do AI tạo hay người thật giúp em.'
          : loai === 'nguoi_that' && !choPhep
            ? 'Anh/chị xác nhận người trong ảnh đã đồng ý cho dùng hình và giọng giúp em.'
            : '';
    datLoi(thieu);
    if (thieu) return;
    datBan('luu');
    const kq = await luuThe('nhan-vat', cu?.id ?? null, {
      ten,
      gioi,
      mien,
      loai,
      cho_phep: loai === 'nguoi_that' && choPhep,
      toc,
      trang_phuc: trangPhuc,
      ghi_chu: ghiChu,
      mac_dinh: macDinh,
      ...(giong === GIONG_TU_CHON ? {} : { giong }),
      ...(anh?.tep ? { anh: anh.tep } : {}),
    });
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    lamMoiV6();
    onXong(kq.id);
  };

  return (
    <div className="space-y-4" data-testid="thu-vien-form-nhan-vat">
      <div className="flex flex-col gap-4 sm:flex-row">
        <div className="shrink-0 space-y-1">
          <input
            ref={chonTep}
            type="file"
            accept={NHAN_ANH}
            className="hidden"
            aria-label="Ảnh chân dung"
            onChange={(e) => {
              const tep = e.target.files?.[0];
              e.target.value = '';
              if (tep) void doiAnh(tep);
            }}
          />
          <button
            type="button"
            disabled={ban !== ''}
            onClick={() => chonTep.current?.click()}
            className="relative flex aspect-[3/4] w-36 flex-col items-center justify-center gap-1.5 overflow-hidden rounded-xl border-2 border-dashed bg-muted/30 p-2 text-center text-sm text-muted-foreground hover:border-primary/50 hover:text-foreground"
          >
            {ban === 'anh' ? (
              <Loader2 className="size-6 animate-spin" aria-label="Đang tải ảnh" />
            ) : anh ? (
              <img src={anh.url} alt="Ảnh chân dung đã chọn" className="absolute inset-0 size-full object-cover" />
            ) : (
              <>
                <ImagePlus className="size-6" aria-hidden="true" />
                Chọn ảnh có sẵn
              </>
            )}
          </button>
          <p className="w-36 text-xs text-muted-foreground">
            {anh ? 'Bấm vào ảnh để đổi.' : 'Rõ mặt, đủ sáng, thấy kiểu tóc, mặc đúng đồ.'}
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="w-36"
            aria-expanded={moAi}
            onClick={() => datMoAi(!moAi)}
            data-testid="thu-vien-tao-ai"
          >
            <Sparkles className="size-4" aria-hidden="true" />
            Tạo bằng AI
          </Button>
        </div>
        <div className="min-w-0 flex-1 space-y-3">
          <Truong nhan="Tên nhân vật">
            {(id) => (
              <Input id={id} value={ten} maxLength={60} placeholder="Lan" onChange={(e) => datTen(e.target.value)} />
            )}
          </Truong>
          <NhomNut
            nhan="Ảnh này là"
            gia={[
              { value: 'ai', nhan: 'Nhân vật AI tạo' },
              { value: 'nguoi_that', nhan: 'Người thật' },
            ]}
            chon={loai}
            onChon={datLoai}
          />
          {loai === 'nguoi_that' ? (
            <label className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-amber-500/40 bg-amber-500/5 p-2.5 text-sm">
              <Checkbox
                checked={choPhep}
                onCheckedChange={(v) => datChoPhep(v === true)}
                className="mt-0.5 rounded-[5px]"
              />
              <span>Người trong ảnh đã đồng ý cho dùng hình và giọng để làm video.</span>
            </label>
          ) : null}
          <NhomNut
            nhan="Giọng"
            gia={[
              { value: 'nu', nhan: 'Nữ' },
              { value: 'nam', nhan: 'Nam' },
            ]}
            chon={gioi}
            onChon={(g) => {
              datGioi(g);
              if (g !== gioi) datGiong(GIONG_TU_CHON);
            }}
          />
          <NhomNut
            nhan="Miền"
            gia={[
              { value: 'northern', nhan: 'Bắc' },
              { value: 'southern', nhan: 'Nam' },
              { value: 'neutral', nhan: 'Trung tính' },
            ]}
            chon={mien}
            onChon={datMien}
          />
        </div>
      </div>
      {moAi ? (
        <TaoAnhAi
          gioi={gioi}
          toc={toc}
          trangPhuc={trangPhuc}
          dangChon={anh?.tep ?? ''}
          onChon={(a) => {
            datAnh(a);
            datLoai('ai');
            datChoPhep(false);
            datLoi('');
          }}
        />
      ) : null}
      <div className="grid gap-3 sm:grid-cols-2">
        <Truong nhan="Kiểu tóc (không bắt buộc)">
          {(id) => (
            <Input id={id} value={toc} maxLength={200} placeholder="Tóc ngang vai, rẽ giữa" onChange={(e) => datToc(e.target.value)} />
          )}
        </Truong>
        <Truong nhan="Trang phục (không bắt buộc)">
          {(id) => (
            <Input
              id={id}
              value={trangPhuc}
              maxLength={200}
              placeholder="Áo len be, kính gọng mảnh"
              onChange={(e) => datTrangPhuc(e.target.value)}
            />
          )}
        </Truong>
        <Truong nhan="Giọng trong Flow" ghiChu="Mỗi nhân vật giữ một giọng qua mọi video.">
          {(id) => (
            <Select value={giong} onValueChange={datGiong}>
              <SelectTrigger id={id} className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={GIONG_TU_CHON}>Tự chọn giúp tôi</SelectItem>
                {thuVien.giong[gioi].map((g) => (
                  <SelectItem key={g} value={g}>
                    {g}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </Truong>
        <Truong nhan="Lưu ý cho đội (không bắt buộc)">
          {(id) => (
            <Input
              id={id}
              value={ghiChu}
              maxLength={300}
              placeholder="Nói chậm, thân thiện"
              onChange={(e) => datGhiChu(e.target.value)}
            />
          )}
        </Truong>
      </div>
      <label className="flex cursor-pointer items-center gap-2.5 text-sm">
        <Checkbox
          checked={macDinh}
          onCheckedChange={(v) => datMacDinh(v === true)}
          className="rounded-[5px]"
        />
        Dùng làm nhân vật mặc định khi giao video
      </label>
      <BaoLoi loi={loi} />
      <HangNut
        dangLuu={ban === 'luu'}
        nhanLuu={cu ? 'Lưu thay đổi' : 'Lưu nhân vật'}
        onLuu={() => {
          if (ban === '') void luu();
        }}
        onHuy={onHuy}
      />
    </div>
  );
}

export interface FormSanPhamProps {
  thuVien: ThuVien;
  cu?: SanPham | null;
  onXong: (id: number) => void;
  onHuy: () => void;
}

export function FormSanPham({ thuVien, cu = null, onXong, onHuy }: FormSanPhamProps) {
  const chonTep = useRef<HTMLInputElement>(null);
  const [anh, datAnh] = useState<AnhSanPham[]>(cu?.anh ?? []);
  const [ten, datTen] = useState(cu?.ten ?? '');
  const [ghiChu, datGhiChu] = useState(cu?.ghi_chu ?? '');
  const [ban, datBan] = useState<'' | 'anh' | 'luu'>('');
  const [loi, datLoi] = useState('');
  const toiDa = thuVien.so_anh_toi_da;

  const themAnh = async (tep: File[]): Promise<void> => {
    datBan('anh');
    const cho = toiDa - anh.length;
    datLoi(tep.length > cho ? `Mỗi sản phẩm tối đa ${toiDa} ảnh, em lấy ${cho} ảnh đầu.` : '');
    // Từng ảnh một: ảnh hỏng không làm mất ảnh đã tải xong.
    for (const t of tep.slice(0, cho)) {
      const kq = await taiAnh(t);
      if (kq.ok) datAnh((truoc) => [...truoc, kq.anh]);
      else datLoi(`${t.name}: ${kq.loi}`);
    }
    datBan('');
  };

  const luu = async (): Promise<void> => {
    const thieu = !ten.trim()
      ? 'Anh/chị điền tên sản phẩm giúp em.'
      : anh.length === 0
        ? 'Anh/chị chọn ít nhất một ảnh sản phẩm giúp em.'
        : '';
    datLoi(thieu);
    if (thieu) return;
    datBan('luu');
    const kq = await luuThe('san-pham', cu?.id ?? null, { ten, ghi_chu: ghiChu, anh: anh.map((a) => a.tep) });
    datBan('');
    if (!kq.ok) {
      datLoi(kq.loi);
      return;
    }
    lamMoiV6();
    onXong(kq.id);
  };

  return (
    <div className="space-y-4" data-testid="thu-vien-form-san-pham">
      <Truong nhan="Tên sản phẩm" ghiChu="Giá và công dụng đội lấy từ trang sản phẩm đã duyệt, không cần nhập lại ở đây.">
        {(id) => (
          <Input id={id} value={ten} maxLength={60} placeholder="Hộp trà sen" onChange={(e) => datTen(e.target.value)} />
        )}
      </Truong>
      <div className="space-y-1.5">
        <p className="text-sm font-medium">
          Ảnh sản phẩm ({anh.length}/{toiDa})
        </p>
        <input
          ref={chonTep}
          type="file"
          accept={NHAN_ANH}
          multiple
          className="hidden"
          aria-label="Ảnh sản phẩm"
          onChange={(e) => {
            const tep = Array.from(e.target.files ?? []);
            e.target.value = '';
            if (tep.length > 0) void themAnh(tep);
          }}
        />
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          {anh.map((a, i) => (
            <div key={a.tep} className="relative aspect-square overflow-hidden rounded-lg border bg-muted/30">
              <img src={a.url} alt={`Ảnh ${i + 1}`} className="size-full object-cover" />
              <button
                type="button"
                aria-label={`Bỏ ảnh ${i + 1}`}
                onClick={() => datAnh((truoc) => truoc.filter((x) => x.tep !== a.tep))}
                className="absolute top-1 right-1 flex size-7 items-center justify-center rounded-full border bg-background/90"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </div>
          ))}
          {anh.length < toiDa ? (
            <button
              type="button"
              disabled={ban !== ''}
              onClick={() => chonTep.current?.click()}
              className="flex aspect-square flex-col items-center justify-center gap-1 rounded-lg border-2 border-dashed p-2 text-center text-sm text-muted-foreground hover:border-primary/50 hover:text-foreground"
            >
              {ban === 'anh' ? (
                <Loader2 className="size-5 animate-spin" aria-label="Đang tải ảnh" />
              ) : (
                <>
                  <ImagePlus className="size-5" aria-hidden="true" />
                  Thêm ảnh
                </>
              )}
            </button>
          ) : null}
        </div>
        <p className="text-xs text-muted-foreground">
          Nền sạch, rõ nhãn, nhiều góc thì video giữ đúng hình hơn. Ảnh đầu là ảnh chính.
        </p>
      </div>
      <Truong nhan="Lưu ý cho đội (không bắt buộc)">
        {(id) => (
          <Input
            id={id}
            value={ghiChu}
            maxLength={300}
            placeholder="Luôn quay mặt có nhãn ra trước"
            onChange={(e) => datGhiChu(e.target.value)}
          />
        )}
      </Truong>
      <BaoLoi loi={loi} />
      <HangNut
        dangLuu={ban === 'luu'}
        nhanLuu={cu ? 'Lưu thay đổi' : 'Lưu sản phẩm'}
        onLuu={() => {
          if (ban === '') void luu();
        }}
        onHuy={onHuy}
      />
    </div>
  );
}
