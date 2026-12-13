// typescript ~5.9 / src/portal-v2/features/thu-vien/ChonVideo.tsx / Hai hàng chọn nhân vật, sản phẩm cho một video Flow
import { cn } from '@v2/lib/utils.js';
import { Ban, Plus } from 'lucide-react';
import { type ReactNode, useState } from 'react';

import { FormNhanVat, FormSanPham } from './TheForm.js';
import {
  cauTomTat,
  type ChonVideoGiaTri,
  doiNhanVat,
  doiSanPham,
  type LoaiThe,
  loiChon,
  type ThuVien,
} from './thuVienApi.js';

const THE =
  'flex w-24 shrink-0 flex-col items-stretch gap-1 rounded-xl border p-1.5 text-left text-sm transition-colors outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50';

function TheChon({
  chon,
  onBam,
  anh,
  ten,
  phu,
  testId,
}: {
  chon: boolean;
  onBam: () => void;
  anh: ReactNode;
  ten: string;
  phu?: string;
  testId: string;
}) {
  return (
    <button
      type="button"
      aria-pressed={chon}
      onClick={onBam}
      data-testid={testId}
      className={cn(THE, chon ? 'border-primary bg-primary/10 ring-1 ring-primary' : 'hover:border-primary/40')}
    >
      <span className="flex aspect-square w-full items-center justify-center overflow-hidden rounded-lg bg-muted/50 text-muted-foreground">
        {anh}
      </span>
      <span className="line-clamp-2 leading-tight font-medium break-words">{ten}</span>
      {phu ? <span className="text-xs leading-tight text-muted-foreground">{phu}</span> : null}
    </button>
  );
}

function Hang({ nhan, phu, children }: { nhan: string; phu?: string; children: ReactNode }) {
  return (
    <div className="space-y-1.5">
      <p className="text-sm">
        <span className="font-medium">{nhan}</span>
        {phu ? <span className="text-muted-foreground"> {phu}</span> : null}
      </p>
      <div className="flex flex-wrap gap-2" role="group" aria-label={nhan}>
        {children}
      </div>
    </div>
  );
}

const Anh = ({ url }: { url: string | undefined }) =>
  url ? <img src={url} alt="" loading="lazy" className="size-full object-cover" /> : null;

export interface ChonVideoProps {
  thuVien: ThuVien;
  giaTri: ChonVideoGiaTri;
  onChange: (v: ChonVideoGiaTri) => void;
}

export function ChonVideo({ thuVien, giaTri, onChange }: ChonVideoProps) {
  const [them, datThem] = useState<LoaiThe | null>(null);
  const loi = loiChon(giaTri, thuVien);
  if (them !== null) {
    const Form = them === 'nhan-vat' ? FormNhanVat : FormSanPham;
    return (
      <Form
        thuVien={thuVien}
        onHuy={() => datThem(null)}
        onXong={(id) => {
          onChange(them === 'nhan-vat' ? doiNhanVat(giaTri, id) : doiSanPham(giaTri, id));
          datThem(null);
        }}
      />
    );
  }
  const nutThem = (loai: LoaiThe, nhan: string) => (
    <TheChon
      chon={false}
      onBam={() => datThem(loai)}
      anh={<Plus className="size-6" aria-hidden="true" />}
      ten={nhan}
      testId={`chon-video-them-${loai}`}
    />
  );
  return (
    <div className="space-y-4" data-testid="chon-video">
      <Hang nhan="Ai xuất hiện trong video?" phu="Bấm để chọn, chọn được nhiều người.">
        {thuVien.nhan_vat.map((n) => (
          <TheChon
            key={n.id}
            chon={giaTri.nhanVat.includes(n.id)}
            onBam={() => onChange(doiNhanVat(giaTri, n.id))}
            anh={<Anh url={n.anh} />}
            ten={n.ten}
            phu={n.mo_ta}
            testId={`chon-video-nv-${n.id}`}
          />
        ))}
        <TheChon
          chon={giaTri.khongNguoi}
          onBam={() => onChange({ ...giaTri, nhanVat: [], khongNguoi: !giaTri.khongNguoi })}
          anh={<Ban className="size-6" aria-hidden="true" />}
          ten="Không có người"
          testId="chon-video-khong-nguoi"
        />
        {nutThem('nhan-vat', 'Thêm nhân vật')}
      </Hang>
      <Hang nhan="Sản phẩm nào?">
        {thuVien.san_pham.map((s) => (
          <TheChon
            key={s.id}
            chon={giaTri.sanPham.includes(s.id)}
            onBam={() => onChange(doiSanPham(giaTri, s.id))}
            anh={<Anh url={s.anh[0]?.url} />}
            ten={s.ten}
            phu={`${s.anh.length} ảnh`}
            testId={`chon-video-sp-${s.id}`}
          />
        ))}
        <TheChon
          chon={giaTri.khongSanPham}
          onBam={() => onChange({ ...giaTri, sanPham: [], khongSanPham: !giaTri.khongSanPham })}
          anh={<Ban className="size-6" aria-hidden="true" />}
          ten="Không có sản phẩm"
          testId="chon-video-khong-san-pham"
        />
        {nutThem('san-pham', 'Thêm sản phẩm')}
      </Hang>
      <p
        className={cn('text-sm', loi ? 'font-medium text-destructive' : 'text-muted-foreground')}
        role={loi ? 'alert' : undefined}
        aria-live="polite"
        data-testid="chon-video-tom-tat"
      >
        {loi || cauTomTat(giaTri, thuVien)}
      </p>
    </div>
  );
}
