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

function docChiTiet(tho: string): Record<string, unknown> | null {
  try {
    const j: unknown = JSON.parse(tho);
    return j !== null && typeof j === 'object' && !Array.isArray(j) ? (j as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

/** Chữ thường của chi_tiet: không rỗng, không phải JSON (object, mảng, số, null). */
function chuThuong(tho: string): string {
  const t = tho.trim();
  if (!t) return '';
  try {
    JSON.parse(t);
    return '';
  } catch {
    return t.slice(0, 200);
  }
}

function giaTri(v: unknown): string {
  return typeof v === 'string' || typeof v === 'number' ? String(v).trim() : '';
}

const NHAN_KET_QUA: Record<string, string> = {
  dang_chay: 'Đang chạy',
  thanh_cong: 'Thành công',
  loi: 'Lỗi',
  bi_ngat: 'Bị ngắt',
  khong_co_viec: 'Không có việc',
};

function laHeThong(tg: string): boolean {
  const t = tg.trim().toLowerCase();
  return t === '' || t === 'hệ thống' || t === 'he_thong' || t === 'he thong';
}

function cauHoatDong(h: HoatDong, tenVai: (slug: string) => string): string {
  const tacGia = h.tac_gia === 'chu' ? 'Chủ' : laHeThong(h.tac_gia) ? 'Hệ thống' : tenVai(h.tac_gia);
  const ct = docChiTiet(h.chi_tiet);
  switch (h.loai) {
    case 'tao':
      return `${tacGia} tạo phiếu`;
    case 'doi_trang_thai':
      return `${tacGia} đổi trạng thái: ${nhanGocChiTiet(h.tu ?? '')} → ${nhanGocChiTiet(h.den ?? '')}`;
    case 'giao_lai':
      return `${tacGia} giao lại: ${tenVai(h.tu ?? '')} → ${tenVai(h.den ?? '')}`;
    case 'mo_lai': {
      const id = giaTri(ct?.['decision_id']);
      return id ? `${tacGia} mở lại phiếu (tách mã quyết định ${id})` : `${tacGia} mở lại phiếu`;
    }
    case 'tu_cham': {
      const tong = giaTri(ct?.['tong']);
      return tong ? `${tacGia} tự chấm ${tong}/10` : `${tacGia} tự chấm`;
    }
    case 'cham_cheo': {
      const vong = giaTri(ct?.['vong']);
      const tong = giaTri(ct?.['tong']);
      const dat = ct?.['dat'];
      const kq = dat === undefined || dat === null ? '' : dat === true || dat === 1 ? ' · Đạt' : ' · Chưa đạt';
      return `Chấm chéo${vong ? ` vòng ${vong}` : ''}: ${tacGia}${tong ? ` · ${tong}/10` : ''}${kq}`;
    }
    case 'duyet': {
      const kl = giaTri(ct?.['ket_luan']);
      const ghiChu = giaTri(ct?.['ghi_chu']);
      const goc = kl ? `${tacGia} ${kl}` : `${tacGia} phán quyết`;
      return ghiChu ? `${goc} — ${ghiChu.slice(0, 200)}` : goc;
    }
    case 'luot_chay':
      return `Lượt chạy của ${tacGia}: ${NHAN_KET_QUA[h.den ?? ''] ?? (h.den ?? 'đã đổi kết quả')}`;
    case 'chua_ai_nhan': {
      const vai = giaTri(ct?.['vai']);
      return `Chưa ai nhận: ${vai ? tenVai(vai) : 'vai được giao'} chưa có đoạn chat đang mở`;
    }
    case 'tep_bi_sua':
      return chuThuong(h.chi_tiet) || 'Tệp phiếu bị sửa ngoài, đã khôi phục';
    default: {
      const goc = `${tacGia} cập nhật phiếu`;
      const them = chuThuong(h.chi_tiet);
      return them ? `${goc} — ${them}` : goc;
    }
  }
}

export function dongHoatDong(
  hd: readonly HoatDong[],
  issue: IssueMeta | null,
  luot: readonly LuotChay[],
  tenVai: (slug: string) => string,
): DongHoatDong[] {
  const idLuot = new Set(luot.map((l) => l.id));
  const coChamCheo = hd.some((h) => h.loai === 'cham_cheo');
  const ds: DongHoatDong[] = hd
    .filter((h) => {
      if (h.loai !== 'luot_chay') return true;
      const id = docChiTiet(h.chi_tiet)?.['id'];
      return !(typeof id === 'number' && idLuot.has(id));
    })
    .map((h) => ({ khoa: `hd-${h.id}`, luc: h.tao_luc, chu: cauHoatDong(h, tenVai) }));
  (coChamCheo ? [] : (issue?.peer_reviews ?? [])).forEach((r, i) => {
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
