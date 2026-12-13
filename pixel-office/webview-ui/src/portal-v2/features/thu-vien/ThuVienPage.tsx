// typescript ~5.9 / src/portal-v2/features/thu-vien/ThuVienPage.tsx / Trang Nhân vật, sản phẩm: kho ảnh cho video Flow
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { OTrong } from '@v2/components/layout/OTrong.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Plus } from 'lucide-react';
import { useState } from 'react';

import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { FormNhanVat, FormSanPham } from './TheForm.js';
import {
  boThe,
  layThuVien,
  type LoaiThe,
  type NhanVat,
  type SanPham,
  type ThuVien,
} from './thuVienApi.js';

type DangMo = { loai: 'nhan-vat'; cu: NhanVat | null } | { loai: 'san-pham'; cu: SanPham | null };

function NutThe({ ten, onSua, onBo }: { ten: string; onSua: () => void; onBo: () => void }) {
  const [hoi, datHoi] = useState(false);
  return (
    <div className="flex gap-1.5 pt-1">
      <Button type="button" size="sm" variant="outline" onClick={onSua} aria-label={`Sửa ${ten}`}>
        Sửa
      </Button>
      <Button
        type="button"
        size="sm"
        variant={hoi ? 'destructive' : 'ghost'}
        onClick={() => (hoi ? onBo() : datHoi(true))}
        onBlur={() => datHoi(false)}
        aria-label={hoi ? `Bấm lần nữa để bỏ ${ten}` : `Bỏ ${ten} khỏi thư viện`}
      >
        {hoi ? 'Bấm lần nữa để bỏ' : 'Bỏ'}
      </Button>
    </div>
  );
}

export interface ThuVienViewProps {
  thuVien: ThuVien;
  onMo: (m: DangMo) => void;
  onBo: (loai: LoaiThe, id: number) => void;
}

export function ThuVienView({ thuVien, onMo, onBo }: ThuVienViewProps) {
  return (
    <div className="space-y-8">
      <section className="space-y-3" aria-label="Nhân vật">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-semibold">Nhân vật</h2>
          <Button
            type="button"
            size="sm"
            variant="outline"
            data-testid="thu-vien-them-nhan-vat"
            onClick={() => onMo({ loai: 'nhan-vat', cu: null })}
          >
            <Plus className="size-4" aria-hidden="true" />
            Thêm nhân vật
          </Button>
        </div>
        {thuVien.nhan_vat.length === 0 ? (
          <OTrong>Thêm người đầu tiên: một ảnh chân dung rõ mặt và một giọng là đủ để đội làm video.</OTrong>
        ) : (
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {thuVien.nhan_vat.map((n) => (
              <li key={n.id} data-testid={`thu-vien-nv-${n.id}`} className="space-y-1 rounded-xl border p-2.5">
                <img
                  src={n.anh}
                  alt={`Ảnh chân dung ${n.ten}`}
                  loading="lazy"
                  className="aspect-[3/4] w-full rounded-lg bg-muted/40 object-cover"
                />
                <p className="text-sm font-semibold break-words">{n.ten}</p>
                <p className="text-xs text-muted-foreground">{n.mo_ta}</p>
                <p className="text-xs text-muted-foreground">
                  {n.loai === 'ai' ? 'Nhân vật AI' : 'Người thật, đã cho phép'}
                  {n.mac_dinh ? ' · Mặc định' : ''}
                </p>
                <NutThe
                  ten={n.ten}
                  onSua={() => onMo({ loai: 'nhan-vat', cu: n })}
                  onBo={() => onBo('nhan-vat', n.id)}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="space-y-3" aria-label="Sản phẩm">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-semibold">Sản phẩm</h2>
          <Button
            type="button"
            size="sm"
            variant="outline"
            data-testid="thu-vien-them-san-pham"
            onClick={() => onMo({ loai: 'san-pham', cu: null })}
          >
            <Plus className="size-4" aria-hidden="true" />
            Thêm sản phẩm
          </Button>
        </div>
        {thuVien.san_pham.length === 0 ? (
          <OTrong>Thêm món đầu tiên: vài ảnh nền sạch, rõ nhãn để video giữ đúng hình sản phẩm.</OTrong>
        ) : (
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {thuVien.san_pham.map((s) => (
              <li key={s.id} data-testid={`thu-vien-sp-${s.id}`} className="space-y-1 rounded-xl border p-2.5">
                <img
                  src={s.anh[0]?.url}
                  alt={`Ảnh ${s.ten}`}
                  loading="lazy"
                  className="aspect-square w-full rounded-lg bg-muted/40 object-cover"
                />
                <p className="text-sm font-semibold break-words">{s.ten}</p>
                <p className="text-xs text-muted-foreground">{s.anh.length} ảnh</p>
                <NutThe
                  ten={s.ten}
                  onSua={() => onMo({ loai: 'san-pham', cu: s })}
                  onBo={() => onBo('san-pham', s.id)}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

export function ThuVienPage() {
  const kq = useV6('thu-vien', layThuVien);
  const [mo, datMo] = useState<DangMo | null>(null);
  const [loi, datLoi] = useState('');
  const thuVien = kq?.trang === 'co' ? kq.data : null;
  const dong = () => datMo(null);
  return (
    <KhungTrang
      testId="thu-vien-page"
      tieuDe="Nhân vật, sản phẩm"
      moTa="Lưu một lần, giao video chỉ cần bấm chọn"
    >
      {loi ? (
        <p role="alert" className="text-sm font-medium text-destructive">
          {loi}
        </p>
      ) : null}
      {thuVien ? (
        <ThuVienView
          thuVien={thuVien}
          onMo={datMo}
          onBo={(loai, id) => {
            void boThe(loai, id).then((l) => {
              datLoi(l);
              lamMoiV6();
            });
          }}
        />
      ) : (
        <p className="text-sm text-muted-foreground">
          {kq === null ? 'Đang tải…' : 'Chưa đọc được thư viện, trang sẽ tự thử lại.'}
        </p>
      )}
      <Credenza open={mo !== null} onOpenChange={(m) => (m ? undefined : dong())}>
        <CredenzaContent className="sm:max-w-xl">
          <CredenzaHeader>
            <CredenzaTitle>
              {mo?.cu ? `Sửa ${mo.cu.ten}` : mo?.loai === 'san-pham' ? 'Thêm sản phẩm' : 'Thêm nhân vật'}
            </CredenzaTitle>
            <CredenzaDescription className="sr-only">Ảnh và thông tin dùng để làm video.</CredenzaDescription>
          </CredenzaHeader>
          <CredenzaBody className="px-4 pb-4">
            {mo && thuVien ? (
              mo.loai === 'nhan-vat' ? (
                <FormNhanVat thuVien={thuVien} cu={mo.cu} onXong={dong} onHuy={dong} />
              ) : (
                <FormSanPham thuVien={thuVien} cu={mo.cu} onXong={dong} onHuy={dong} />
              )
            ) : null}
          </CredenzaBody>
        </CredenzaContent>
      </Credenza>
    </KhungTrang>
  );
}
