// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/Projects.tsx@e77fbbee
// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/ProjectsToolbar.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/projects/ProjectsPage.tsx / Danh sách dự án: tìm, sắp xếp, dòng kèm tiến độ
import { KhungTrang } from '@v2/components/layout/KhungTrang.js';
import { DongThucThe } from '@v2/components/phieu/DongThucThe.js';
import { NhanTrangThai } from '@v2/components/phieu/NhanTrangThai.js';
import { ThanhTienDo } from '@v2/components/phieu/ThanhTienDo.js';
import { TrangThaiRong } from '@v2/components/phieu/TrangThaiRong.js';
import { Button } from '@v2/components/ui/button.js';
import { Input } from '@v2/components/ui/input.js';
import { Popover, PopoverContent, PopoverTrigger } from '@v2/components/ui/popover.js';
import { ArrowUpDown, Check, Hexagon, Plus, Search } from 'lucide-react';
import { useMemo, useState } from 'react';

import type { DuAn } from '../../api/phieuApi.js';
import { locDuAn, NHAN_TRANG_THAI_DU_AN, type SapXepDuAn, sapXepDuAn, tienDo } from './duAn.js';

const TUY_CHON_SAP_XEP: ReadonlyArray<{ khoa: SapXepDuAn; nhan: string }> = [
  { khoa: 'ten', nhan: 'Tên' },
  { khoa: 'cap_nhat', nhan: 'Cập nhật' },
  { khoa: 'tien_do', nhan: 'Tiến độ' },
];

export interface ProjectsPageProps {
  duAn: readonly DuAn[];
  soBuocKhoiTao: number;
  onOpenProject: (id: number) => void;
  onOpenOnboarding: () => void;
  onTaoDuAn: () => void;
}

export function ProjectsPage({
  duAn,
  soBuocKhoiTao,
  onOpenProject,
  onOpenOnboarding,
  onTaoDuAn,
}: ProjectsPageProps) {
  const [tim, setTim] = useState('');
  const [khoa, setKhoa] = useState<SapXepDuAn>('ten');
  const khoiTao = duAn.find((d) => d.dac_biet === 'khoi_tao');
  const khac = useMemo(
    () => sapXepDuAn(locDuAn(duAn.filter((d) => d.dac_biet !== 'khoi_tao'), tim), khoa),
    [duAn, tim, khoa],
  );
  const coDuAn = duAn.some((d) => d.dac_biet !== 'khoi_tao');
  const nhanSapXep = TUY_CHON_SAP_XEP.find((o) => o.khoa === khoa)?.nhan ?? 'Tên';
  return (
    <KhungTrang
      testId='projects-page'
      tieuDe='Dự án'
      moTa='Mỗi dự án gom các phiếu việc cho một kết quả'
      hanhDong={
        <Button type='button' size='sm' data-testid='projects-tao' onClick={onTaoDuAn}>
          <Plus />
          Tạo dự án
        </Button>
      }
    >
      <div role='toolbar' aria-label='Điều khiển dự án' className='flex flex-wrap items-center gap-4'>
        <div className='relative w-full max-w-xs'>
          <Search aria-hidden='true' className='pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground' />
          <Input
            type='search'
            data-testid='projects-tim'
            aria-label='Tìm dự án'
            placeholder='Tìm dự án…'
            className='pl-8'
            value={tim}
            onChange={(e) => setTim(e.target.value)}
          />
        </div>
        <Popover>
          <PopoverTrigger asChild>
            <Button type='button' variant='outline' size='sm' title='Sắp xếp' data-testid='projects-sap-xep'>
              <ArrowUpDown className='mr-1 size-3.5' />
              <span>Sắp xếp: {nhanSapXep}</span>
            </Button>
          </PopoverTrigger>
          <PopoverContent align='start' className='w-44 p-0'>
            <div className='space-y-0.5 p-2'>
              {TUY_CHON_SAP_XEP.map((o) => (
                <button
                  key={o.khoa}
                  type='button'
                  onClick={() => setKhoa(o.khoa)}
                  className={`flex w-full items-center justify-between rounded-sm px-2 py-1.5 text-sm ${
                    khoa === o.khoa ? 'bg-accent/50 text-foreground' : 'text-muted-foreground hover:bg-accent/50'
                  }`}
                >
                  <span>{o.nhan}</span>
                  {khoa === o.khoa ? <Check className='size-3' /> : null}
                </button>
              ))}
            </div>
          </PopoverContent>
        </Popover>
      </div>

      <section className='space-y-2'>
        <div className='flex items-center justify-between'>
          <h2 className='text-sm font-semibold'>Tất cả dự án</h2>
          <span className='text-xs text-muted-foreground'>{khac.length} dự án</span>
        </div>
        <div className='overflow-hidden rounded-lg border border-border'>
          <DongThucThe
            testId='project-row-khoi-tao'
            leading={<span className='size-2.5 rounded-full bg-violet-500' aria-hidden='true' />}
            title={khoiTao?.ten ?? 'Khởi tạo công ty'}
            onClick={onOpenOnboarding}
            trailing={
              <>
                <span className='text-xs text-muted-foreground'>{soBuocKhoiTao}/10</span>
                <span className='hidden w-28 sm:block'>
                  <ThanhTienDo phanTram={Math.round((soBuocKhoiTao / 10) * 100)} />
                </span>
              </>
            }
          />
          {khac.map((d) => (
            <DongThucThe
              key={d.id}
              testId={`project-row-${d.id}`}
              leading={<span className='size-2.5 rounded-full' style={{ backgroundColor: d.mau }} aria-hidden='true' />}
              title={d.ten}
              subtitle={d.mo_ta.trim() || undefined}
              onClick={() => onOpenProject(d.id)}
              trailing={
                <>
                  <NhanTrangThai trangThai={d.trang_thai} nhan={NHAN_TRANG_THAI_DU_AN[d.trang_thai] ?? d.trang_thai} />
                  <span className='text-xs tabular-nums text-muted-foreground'>
                    {d.so_xong ?? 0}/{d.so_phieu ?? 0}
                  </span>
                  <span className='hidden w-28 sm:block'>
                    <ThanhTienDo phanTram={tienDo(d.so_xong, d.so_phieu)} />
                  </span>
                </>
              }
            />
          ))}
        </div>
        {!coDuAn ? (
          <TrangThaiRong
            testId='projects-rong'
            icon={Hexagon}
            message='Chưa có dự án nào.'
            action='Tạo dự án'
            onAction={onTaoDuAn}
          />
        ) : khac.length === 0 ? (
          <p className='text-sm text-muted-foreground'>Không có dự án nào khớp với tìm kiếm.</p>
        ) : null}
      </section>
    </KhungTrang>
  );
}
