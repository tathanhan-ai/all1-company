// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/TaoNhanhDialog.tsx / Hộp tạo nhanh một dự án hoặc một mục tiêu
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Loader2 } from 'lucide-react';
import { useState } from 'react';

import { loiGhi, taoDuAn, taoMucTieu } from '../../api/phieuApi.js';
import { lamMoiV6 } from '../../api/useV6.js';
import { loiThuMuc, MAU_DU_AN } from './duAn.js';

export type LoaiTaoNhanh = 'du_an' | 'muc_tieu';

export interface TaoNhanhDialogProps {
  loai: LoaiTaoNhanh | null;
  renderInlineForSsr?: boolean;
  onClose: () => void;
  onDaTao: (id: number) => void;
  /** Gọi sau khi tạo xong để vỏ tải lại dữ liệu. */
  onRefresh?: () => void | Promise<void>;
}

function Hop({
  loai,
  renderInlineForSsr,
  onClose,
  onDaTao,
  onRefresh,
}: TaoNhanhDialogProps & { loai: LoaiTaoNhanh }) {
  const laDuAn = loai === 'du_an';
  const [ten, setTen] = useState('');
  const [moTa, setMoTa] = useState('');
  const [mau, setMau] = useState(MAU_DU_AN[0]);
  const [thuMuc, setThuMuc] = useState('');
  const [loi, setLoi] = useState<string | null>(null);
  const [dangGhi, setDangGhi] = useState(false);

  const gui = async (): Promise<void> => {
    if (!ten.trim()) {
      setLoi('Nhập tên trước khi tạo.');
      return;
    }
    if (laDuAn) {
      const l = loiThuMuc(thuMuc);
      if (l) {
        setLoi(l);
        return;
      }
    }
    setLoi(null);
    setDangGhi(true);
    const kq = laDuAn
      ? await taoDuAn({
          ten: ten.trim(),
          mau,
          mo_ta: moTa.trim() || undefined,
          thu_muc: thuMuc.trim() || undefined,
        })
      : await taoMucTieu({ ten: ten.trim(), mo_ta: moTa.trim() || undefined });
    setDangGhi(false);
    if (!kq.ok) {
      setLoi(loiGhi(kq.status, (kq.data as { detail?: unknown } | null)?.detail, 'Không tạo được, thử lại.'));
      return;
    }
    const id = laDuAn
      ? (kq.data as { du_an?: { id: number } } | null)?.du_an?.id
      : (kq.data as { muc_tieu?: { id: number } } | null)?.muc_tieu?.id;
    lamMoiV6();
    void onRefresh?.();
    if (typeof id === 'number') onDaTao(id);
    else onClose();
  };

  return (
    <Credenza
      open
      onOpenChange={(mo) => {
        if (!mo) onClose();
      }}
      renderInlineForSsr={renderInlineForSsr}
    >
      <CredenzaContent className='sm:max-w-md' data-testid='tao-nhanh-dialog'>
        <CredenzaHeader>
          <CredenzaTitle>{laDuAn ? 'Dự án mới' : 'Mục tiêu mới'}</CredenzaTitle>
          <CredenzaDescription>
            {laDuAn
              ? 'Gom các phiếu việc về một mối. Thư mục chỉ là đường dẫn ghi chú, web không tạo thư mục.'
              : 'Đặt một mục tiêu để gom các phiếu việc theo đích chung.'}
          </CredenzaDescription>
        </CredenzaHeader>
        <div className='flex flex-col gap-3 px-4 pb-2 sm:px-0'>
          <Input
            data-testid='tao-nhanh-ten'
            aria-label='Tên'
            placeholder={laDuAn ? 'Tên dự án' : 'Tên mục tiêu'}
            value={ten}
            onChange={(e) => setTen(e.target.value)}
          />
          <Textarea
            data-testid='tao-nhanh-mo-ta'
            aria-label='Mô tả'
            placeholder='Mô tả (không bắt buộc)'
            rows={3}
            value={moTa}
            onChange={(e) => setMoTa(e.target.value)}
          />
          {laDuAn ? (
            <>
              <div className='flex items-center gap-2' role='group' aria-label='Màu dự án'>
                {MAU_DU_AN.map((m) => (
                  <button
                    key={m}
                    type='button'
                    data-testid={`tao-nhanh-mau-${m.slice(1)}`}
                    aria-label={`Màu ${m}`}
                    aria-pressed={mau === m}
                    onClick={() => setMau(m)}
                    className={cn(
                      'size-6 rounded-full border-2 border-transparent',
                      mau === m && 'ring-2 ring-ring ring-offset-2 ring-offset-background',
                    )}
                    style={{ backgroundColor: m }}
                  />
                ))}
              </div>
              <Input
                data-testid='tao-nhanh-thu-muc'
                aria-label='Thư mục'
                placeholder='Thư mục trong công ty, ví dụ campaigns/2612-tet'
                value={thuMuc}
                onChange={(e) => setThuMuc(e.target.value)}
              />
            </>
          ) : null}
          {loi ? (
            <p role='alert' data-testid='tao-nhanh-loi' className='text-sm text-destructive'>
              {loi}
            </p>
          ) : null}
        </div>
        <CredenzaFooter className='gap-2 sm:justify-end'>
          <Button type='button' variant='outline' size='sm' disabled={dangGhi} onClick={onClose}>
            Huỷ
          </Button>
          <Button type='button' size='sm' data-testid='tao-nhanh-gui' disabled={dangGhi} onClick={() => void gui()}>
            {dangGhi ? <Loader2 className='size-3.5 animate-spin' /> : null}
            Tạo
          </Button>
        </CredenzaFooter>
      </CredenzaContent>
    </Credenza>
  );
}

export function TaoNhanhDialog(props: TaoNhanhDialogProps) {
  if (props.loai === null) return null;
  return <Hop key={props.loai} {...props} loai={props.loai} />;
}
