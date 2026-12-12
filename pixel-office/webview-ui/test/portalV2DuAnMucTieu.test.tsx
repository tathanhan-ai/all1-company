import { PortalSidebar } from '@v2/components/layout/PortalSidebar.js';
import { SidebarProvider } from '@v2/components/ui/sidebar.js';
import { GoalsPage } from '@v2/features/goals/GoalsPage.js';
import { GoalView } from '@v2/features/goals/GoalView.js';
import {
  duAnCuaMucTieu,
  loiThuMuc,
  MAU_DU_AN,
  NHAN_TRANG_THAI_DU_AN,
  NHAN_TRANG_THAI_MUC_TIEU,
  tienDo,
} from '@v2/features/projects/duAn.js';
import { ProjectsPage } from '@v2/features/projects/ProjectsPage.js';
import { ProjectView } from '@v2/features/projects/ProjectView.js';
import { TaoNhanhDialog } from '@v2/features/projects/TaoNhanhDialog.js';
import { breadcrumbsFor, sameView, sectionForView } from '@v2/lib/portalNav.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

import type { DuAn, MucTieu, PhieuDto } from '../src/portal-v2/api/phieuApi.js';

const duAn = (id: number, over: Partial<DuAn> = {}): DuAn => ({
  id,
  ten: `Dự án ${id}`,
  mau: '#3b82f6',
  mo_ta: '',
  trang_thai: 'in_progress',
  thu_muc: '',
  dac_biet: '',
  tao_luc: '',
  ...over,
});
const khoiTao = duAn(1, { ten: 'Khởi tạo công ty', dac_biet: 'khoi_tao' });
const phieu = (ma: string, duAnId: number | null): PhieuDto =>
  ({
    ma,
    tieu_de: `Việc ${ma}`,
    trang_thai: 'todo',
    uu_tien: 'medium',
    du_an_id: duAnId,
    muc_tieu_id: 3,
    buoc_con: null,
    bi_tra_ve: false,
    dang_chay: false,
  }) as unknown as PhieuDto;
const mucTieu: MucTieu = {
  id: 3,
  ten: 'Tăng đơn Tết',
  mo_ta: '',
  trang_thai: 'active',
  nguon_goal_title: null,
  tao_luc: '',
  so_phieu: 2,
  so_xong: 1,
};

describe('Dự án và Mục tiêu', () => {
  it('nhan_va_tien_do', () => {
    expect(NHAN_TRANG_THAI_DU_AN).toEqual({
      backlog: 'Chờ xếp',
      planned: 'Đã lên kế hoạch',
      in_progress: 'Đang làm',
      completed: 'Hoàn thành',
      cancelled: 'Huỷ',
    });
    expect(NHAN_TRANG_THAI_MUC_TIEU).toEqual({
      planned: 'Đã lên kế hoạch',
      active: 'Đang theo',
      achieved: 'Đã đạt',
      cancelled: 'Huỷ',
    });
    expect(MAU_DU_AN).toHaveLength(6);
    expect(tienDo(1, 2)).toBe(50);
    expect(tienDo(0, 0)).toBe(0);
    expect(tienDo(undefined, undefined)).toBe(0);
  });

  it('du_an_cua_muc_tieu', () => {
    const ds = [duAn(1), duAn(2)];
    expect(duAnCuaMucTieu([phieu('a', 2), phieu('b', 2), phieu('c', null)], ds)).toEqual([ds[1]]);
  });

  it('loi_thu_muc', () => {
    for (const s of ['../x', 'C:\\x', '/x']) {
      expect(loiThuMuc(s)).toBe('Thư mục phải là đường dẫn trong công ty, không có ..');
    }
    expect(loiThuMuc('campaigns/2612-tet')).toBeNull();
    expect(loiThuMuc('')).toBeNull();
  });

  it('trang_du_an', () => {
    const html = renderToStaticMarkup(
      <ProjectsPage
        duAn={[duAn(7, { so_phieu: 2, so_xong: 1 }), khoiTao]}
        soBuocKhoiTao={1}
        onOpenProject={vi.fn()}
        onOpenOnboarding={vi.fn()}
        onTaoDuAn={vi.fn()}
      />,
    );
    expect(html.indexOf('project-row-khoi-tao')).toBeGreaterThan(-1);
    expect(html.indexOf('project-row-khoi-tao')).toBeLessThan(html.indexOf('project-row-7'));
    expect(html).toContain('1/10');
    expect(html).toContain('1/2');
  });

  it('trang_mot_du_an', () => {
    const html = renderToStaticMarkup(
      <ProjectView
        duAn={duAn(7, { ten: 'Tết 2026', thu_muc: 'campaigns/2612-tet' })}
        phieu={[phieu('261209-01', 7)]}
        onOpenIssue={vi.fn()}
        onNewIssue={vi.fn()}
      />,
    );
    expect(html).toContain('project-view');
    expect(html).toContain('project-task-261209-01');
    expect(html).toContain('Giao việc mới');
    const tq = renderToStaticMarkup(
      <ProjectView
        duAn={duAn(7, { ten: 'Tết 2026', thu_muc: 'campaigns/2612-tet' })}
        phieu={[]}
        onOpenIssue={vi.fn()}
        onNewIssue={vi.fn()}
        theMacDinh='tong_quan'
      />,
    );
    expect(tq).toContain('project-thu-muc');
    expect(tq).toContain('campaigns/2612-tet');
  });

  it('trang_muc_tieu', () => {
    const trang = renderToStaticMarkup(
      <GoalsPage mucTieu={[mucTieu]} onOpenGoal={vi.fn()} onTaoMucTieu={vi.fn()} onGiaoCeo={vi.fn()} />,
    );
    expect(trang).toContain('goals-page');
    expect(trang).toContain('goal-3');
    expect(trang).toContain('1/2');
    const ct = renderToStaticMarkup(
      <GoalView
        mucTieu={mucTieu}
        phieu={[phieu('261209-02', 7)]}
        duAn={[duAn(7, { ten: 'Tết 2026' })]}
        onOpenIssue={vi.fn()}
        onOpenProject={vi.fn()}
      />,
    );
    expect(ct).toContain('goal-view');
    expect(ct).toContain('261209-02');
    expect(ct).toContain('Tết 2026');
  });

  it('hop_tao_nhanh', () => {
    const dau = { renderInlineForSsr: true, onClose: vi.fn(), onDaTao: vi.fn() };
    const a = renderToStaticMarkup(<TaoNhanhDialog loai='du_an' {...dau} />);
    expect(a).toContain('tao-nhanh-thu-muc');
    for (const m of MAU_DU_AN) expect(a).toContain(`tao-nhanh-mau-${m.slice(1)}`);
    const b = renderToStaticMarkup(<TaoNhanhDialog loai='muc_tieu' {...dau} />);
    expect(b).toContain('tao-nhanh-ten');
    expect(b).not.toContain('tao-nhanh-thu-muc');
    expect(renderToStaticMarkup(<TaoNhanhDialog loai={null} {...dau} />)).toBe('');
  });

  it('dieu_huong_du_an', () => {
    const tra = {
      taskTitle: () => undefined,
      roleName: () => undefined,
      projectName: () => 'Tết 2026',
      goalName: () => 'Tăng đơn Tết',
    };
    const c = breadcrumbsFor({ kind: 'project', duAnId: 7 }, tra);
    expect(c.map((x) => x.label)).toEqual(['Dự án', 'Tết 2026']);
    expect(c[0].view).toEqual({ kind: 'page', page: 'projects' });
    const g = breadcrumbsFor({ kind: 'goal', mucTieuId: 3 }, tra);
    expect(g.map((x) => x.label)).toEqual(['Mục tiêu', 'Tăng đơn Tết']);
    expect(sameView({ kind: 'project', duAnId: 7 }, { kind: 'project', duAnId: 8 })).toBe(false);
    expect(sameView({ kind: 'project', duAnId: 7 }, { kind: 'project', duAnId: 7 })).toBe(true);
    expect(sectionForView({ kind: 'page', page: 'projects' })).toBe('tasks');
    expect(sectionForView({ kind: 'project', duAnId: 7 })).toBe('tasks');
    expect(sectionForView({ kind: 'goal', mucTieuId: 3 })).toBe('tasks');
  });

  it('thanh_ben_du_an', () => {
    const html = renderToStaticMarkup(
      <SidebarProvider>
        <PortalSidebar
          activeView={{ kind: 'project', duAnId: 7 }}
          onNavigate={vi.fn()}
          onNewIssue={vi.fn()}
          onOpenCommand={vi.fn()}
          viewLayout='crm'
          onViewLayoutChange={vi.fn()}
          onOpenOnboarding={vi.fn()}
          workspaces={[]}
          activeCompanySlug='x'
          onSwitchCompany={vi.fn()}
          roster={[]}
          chatThreads={{}}
          onAddAgent={vi.fn()}
          nhanSu={[]}
          badges={{ inboxCount: 0, openTasksCount: 0, dangChay: 0 }}
        />
      </SidebarProvider>,
    );
    // Chỉ một dòng "Dự án", sáng lên cả khi đang xem một dự án.
    const dong = /<button[^>]*data-testid="sidebar-nav-projects"[^>]*>/.exec(html)?.[0] ?? '';
    expect(dong).toContain('data-active="true"');
    expect(html).not.toContain('sidebar-project-');
  });
});
