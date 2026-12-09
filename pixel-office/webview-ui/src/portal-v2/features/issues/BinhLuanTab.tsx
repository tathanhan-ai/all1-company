// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/CommentThread.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/BinhLuanTab.tsx / Luồng bình luận của một phiếu, có ô "Mở lại phiếu"
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { Button } from '@v2/components/ui/button.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { useState } from 'react';

import type { BinhLuan, TrangThai } from '../../api/phieuApi.js';
import { ngayGioVn } from '../phieu/locPhieu.js';
import { ghiChuBinhLuan, hienOMoLai, tacGiaBinhLuan } from './binhLuan.js';

export interface BinhLuanTabProps {
  ma: string;
  trangThai: TrangThai;
  binhLuan: readonly BinhLuan[] | null;
  tenVai: (slug: string) => string;
  onGui: (noiDung: string, moLai: boolean) => Promise<{ ok: boolean; cau: string }>;
}

export function BinhLuanTab({ ma, trangThai, binhLuan, tenVai, onGui }: BinhLuanTabProps) {
  const [noiDung, setNoiDung] = useState('');
  const [moLai, setMoLai] = useState(false);
  const [dangGui, setDangGui] = useState(false);
  const [cau, setCau] = useState<{ ok: boolean; cau: string } | null>(null);
  const coO = hienOMoLai(trangThai);
  const ghiChu = ghiChuBinhLuan(trangThai);
  const sach = noiDung.trim();

  const gui = async (): Promise<void> => {
    if (!sach || dangGui) return;
    setDangGui(true);
    try {
      const kq = await onGui(sach, coO && moLai);
      setCau(kq);
      if (kq.ok) {
        setNoiDung('');
        setMoLai(false);
      }
    } finally {
      setDangGui(false);
    }
  };

  return (
    <div data-testid={`issue-comments-${ma}`} className='space-y-4'>
      {binhLuan !== null && binhLuan.length > 0 ? (
        <ul className='space-y-3'>
          {binhLuan.map((b) => (
            <li
              key={b.id}
              data-testid={`issue-comment-${b.id}`}
              className='rounded-lg border border-border bg-card/40 p-3'
            >
              <div className='mb-1 flex items-center justify-between gap-2 text-xs text-muted-foreground'>
                <span className='font-medium text-foreground'>{tacGiaBinhLuan(b, tenVai)}</span>
                <span>{ngayGioVn(b.tao_luc)}</span>
              </div>
              <ExecutiveMarkdownReader markdown={b.noi_dung} />
            </li>
          ))}
        </ul>
      ) : (
        <p className='text-sm text-muted-foreground'>Chưa có bình luận nào.</p>
      )}

      <div className='space-y-2'>
        <Textarea
          data-testid='issue-comment-input'
          aria-label='Viết bình luận'
          placeholder='Viết bình luận cho nhân sự…'
          value={noiDung}
          onChange={(e) => setNoiDung(e.target.value)}
          rows={3}
        />
        {ghiChu ? (
          <p data-testid='issue-comment-ghi-chu' className='text-xs text-muted-foreground'>
            {ghiChu}
          </p>
        ) : null}
        <div className='flex flex-wrap items-center justify-between gap-2'>
          {coO ? (
            <label className='flex items-center gap-2 text-sm'>
              <input
                type='checkbox'
                data-testid='issue-comment-mo-lai'
                checked={moLai}
                onChange={(e) => setMoLai(e.target.checked)}
              />
              Mở lại phiếu
            </label>
          ) : (
            <span />
          )}
          <Button
            type='button'
            size='sm'
            data-testid='issue-comment-send'
            disabled={!sach || dangGui}
            onClick={() => void gui()}
          >
            Gửi
          </Button>
        </div>
        {cau ? (
          <p
            role='status'
            data-testid='issue-comment-ket-qua'
            className={cau.ok ? 'text-xs text-muted-foreground' : 'text-xs text-red-600 dark:text-red-400'}
          >
            {cau.cau}
          </p>
        ) : null}
      </div>
    </div>
  );
}
