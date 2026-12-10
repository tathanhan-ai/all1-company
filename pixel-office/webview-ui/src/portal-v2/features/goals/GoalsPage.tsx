// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Goals.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/goals/GoalsPage.tsx / Danh sách mục tiêu kèm tiến độ
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { DongThucThe } from '@v2/components/phieu/DongThucThe.js';
import { NhanTrangThai } from '@v2/components/phieu/NhanTrangThai.js';
import { ThanhTienDo } from '@v2/components/phieu/ThanhTienDo.js';
import { TrangThaiRong } from '@v2/components/phieu/TrangThaiRong.js';
import { Button } from '@v2/components/ui/button.js';
import { Plus, Target } from 'lucide-react';

import type { MucTieu } from '../../api/phieuApi.js';
import { NHAN_TRANG_THAI_MUC_TIEU, tienDo } from '../projects/duAn.js';

export interface GoalsPageProps {
  mucTieu: readonly MucTieu[];
  onOpenGoal: (id: number) => void;
  onTaoMucTieu: () => void;
  onGiaoCeo: () => void;
}

export function GoalsPage({ mucTieu, onOpenGoal, onTaoMucTieu, onGiaoCeo }: GoalsPageProps) {
  return (
    <KhungTrang
      testId='goals-page'
      tieuDe='Mục tiêu'
      moTa='Mục tiêu công ty; CEO chia mỗi mục tiêu thành phiếu việc cho đội'
      hanhDong={
        <>
          {mucTieu.length > 0 ? (
            <Button type='button' size='sm' variant='outline' data-testid='goals-tao' onClick={onTaoMucTieu}>
              <Plus />
              Mục tiêu mới
            </Button>
          ) : null}
          <Button type='button' size='sm' data-testid='goals-giao-ceo' onClick={onGiaoCeo}>
            Giao CEO một mục tiêu
          </Button>
        </>
      }
    >
      {mucTieu.length === 0 ? (
        <TrangThaiRong
          testId='goals-rong'
          icon={Target}
          message='Chưa có mục tiêu nào.'
          action='Thêm mục tiêu'
          onAction={onTaoMucTieu}
        />
      ) : null}
      {mucTieu.length > 0 ? (
        <div className='overflow-hidden rounded-lg border border-border'>
          {mucTieu.map((m) => (
            <DongThucThe
              key={m.id}
              testId={`goal-${m.id}`}
              title={m.ten}
              subtitle={m.mo_ta.trim() || undefined}
              onClick={() => onOpenGoal(m.id)}
              trailing={
                <>
                  <NhanTrangThai
                    trangThai={m.trang_thai}
                    nhan={NHAN_TRANG_THAI_MUC_TIEU[m.trang_thai] ?? m.trang_thai}
                  />
                  <span className='text-xs tabular-nums text-muted-foreground'>
                    {m.so_xong ?? 0}/{m.so_phieu ?? 0}
                  </span>
                  <span className='hidden w-28 sm:block'>
                    <ThanhTienDo phanTram={tienDo(m.so_xong, m.so_phieu)} />
                  </span>
                </>
              }
            />
          ))}
        </div>
      ) : null}
    </KhungTrang>
  );
}
