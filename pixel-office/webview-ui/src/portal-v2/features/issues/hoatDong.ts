// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/issues/hoatDong.ts / Gộp hoạt động, chấm chéo và lượt chạy thành một dòng thời gian
import type { HoatDong, LuotChay } from '../../api/phieuApi.js';
import type { IssueMeta } from '../chat/chatApi.js';
import { nhanGocChiTiet } from '../phieu/trangThai.js';

export interface DongHoatDong {
  khoa: string;
  luc: string;
  chu: string;
}

function doiGio(iso: string): number {
  const t = Date.parse(iso.includes('T') || iso.includes('Z') ? iso : iso.replace(' ', 'T'));
  return Number.isNaN(t) ? 0 : t;
}

function cauHoatDong(h: HoatDong, tenVai: (slug: string) => string): string {
  const tacGia = h.tac_gia === 'chu' ? 'Chủ' : h.tac_gia === '' ? 'Hệ thống' : tenVai(h.tac_gia);
  switch (h.loai) {
    case 'tao':
      return `${tacGia} tạo phiếu`;
    case 'doi_trang_thai':
      return `${tacGia} đổi trạng thái: ${nhanGocChiTiet(h.tu ?? '')} → ${nhanGocChiTiet(h.den ?? '')}`;
    case 'giao_lai':
      return `${tacGia} giao lại: ${tenVai(h.tu ?? '')} → ${tenVai(h.den ?? '')}`;
    case 'mo_lai': {
      let id = '';
      try {
        const j = JSON.parse(h.chi_tiet) as { decision_id?: unknown };
        if (typeof j.decision_id === 'string') id = j.decision_id;
      } catch {
        id = '';
      }
      return id ? `${tacGia} mở lại phiếu (tách mã quyết định ${id})` : `${tacGia} mở lại phiếu`;
    }
    default: {
      const goc = `${tacGia}: ${h.loai.replace(/_/g, ' ')}`;
      return h.chi_tiet ? `${goc} — ${h.chi_tiet.slice(0, 200)}` : goc;
    }
  }
}

export function dongHoatDong(
  hd: readonly HoatDong[],
  issue: IssueMeta | null,
  luot: readonly LuotChay[],
  tenVai: (slug: string) => string,
): DongHoatDong[] {
  const ds: DongHoatDong[] = hd.map((h) => ({
    khoa: `hd-${h.id}`,
    luc: h.tao_luc,
    chu: cauHoatDong(h, tenVai),
  }));
  (issue?.peer_reviews ?? []).forEach((r, i) => {
    ds.push({
      khoa: `cham-${i}`,
      luc: r.created_at,
      chu: `Chấm chéo vòng ${r.review_round}: ${tenVai(r.reviewer_slug)} · ${r.total_score}/10 · ${
        r.passed ? 'Đạt' : 'Chưa đạt'
      }`,
    });
  });
  for (const l of luot) {
    const goc = `Lượt chạy của ${l.ten_vai} (${l.nhan_ly_do}): ${l.nhan_ket_qua}`;
    ds.push({ khoa: `luot-${l.id}`, luc: l.bat_dau_luc, chu: l.tom_tat ? `${goc} — ${l.tom_tat}` : goc });
  }
  return ds
    .map((d, i) => ({ d, i }))
    .sort((a, b) => doiGio(a.d.luc) - doiGio(b.d.luc) || a.i - b.i)
    .map((x) => x.d);
}
