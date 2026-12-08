// typescript ~5.9 / src/portal-v2/components/ky-nang-ngoai/lemoOpuscarApi.ts / Cài kỹ năng phim phong cách Lemo-Opuscar (docs/26)
import { getJson, postJson } from '@v2/api/portalApi.js';

export const LEMO_OPUSCAR_API = '/api/v5/ky-nang-ngoai/lemo-opuscar';
export const LEMO_OPUSCAR_INSTALL_API = `${LEMO_OPUSCAR_API}/cai`;
export const LEMO_OPUSCAR_POLL_MS = 3000;
/** Số dòng nhật ký cài hiện trên thẻ. */
export const LEMO_OPUSCAR_LOG_LINES = 6;

export interface LemoOpuscarJob {
  trang_thai?: 'dang_cai' | 'xong' | 'loi';
  buoc?: string;
  loi?: string;
  nhat_ky?: string[];
  bat_dau?: string;
  ket_thuc?: string;
}

export interface LemoOpuscarStatus {
  ok: boolean;
  dieu_khoan: string;
  nguon: string;
  commit_ghim: string;
  thu_vien_co: boolean;
  thu_vien_commit: string | null;
  skill_cong_ty: boolean;
  goi_node: boolean;
  goi_python: boolean;
  san_sang: boolean;
  cong_cu: Record<string, boolean>;
  viec: LemoOpuscarJob;
}

export interface LemoOpuscarView {
  label: string;
  tone: 'ready' | 'busy' | 'error' | 'idle';
  canInstall: boolean;
  detail?: string;
  missingTools: string[];
}

/** Công cụ máy phải có trước khi cài (Git for Windows đi kèm Claude Code; Node do bộ cài VanPhongAI). */
const REQUIRED_TOOLS = ['git', 'sh', 'node', 'npm'] as const;

/** Trạng thái hiện trên thẻ, suy từ phản hồi của máy chủ (thuần, test được). */
export function lemoOpuscarView(s: LemoOpuscarStatus | null): LemoOpuscarView {
  if (!s)
    return { label: 'Chưa đọc được trạng thái', tone: 'idle', canInstall: false, missingTools: [] };
  const missingTools = REQUIRED_TOOLS.filter((k) => !s.cong_cu?.[k]);
  const job = s.viec ?? {};
  if (job.trang_thai === 'dang_cai') {
    return {
      label: `Đang cài: ${job.buoc ?? '...'}`,
      tone: 'busy',
      canInstall: false,
      missingTools,
    };
  }
  if (s.san_sang) {
    return {
      label: 'Đã cài, vai Sản xuất video dùng được',
      tone: 'ready',
      canInstall: false,
      missingTools,
    };
  }
  if (job.trang_thai === 'loi') {
    return {
      label: 'Lần cài trước lỗi',
      tone: 'error',
      canInstall: missingTools.length === 0,
      detail: job.loi,
      missingTools,
    };
  }
  return { label: 'Chưa cài', tone: 'idle', canInstall: missingTools.length === 0, missingTools };
}

export function fetchLemoOpuscarStatus(
  fetchImpl: typeof fetch = fetch,
): Promise<LemoOpuscarStatus | null> {
  return getJson<LemoOpuscarStatus>(LEMO_OPUSCAR_API, fetchImpl);
}

export function installLemoOpuscar(nguoi: string, fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: string; viec?: LemoOpuscarJob }>(
    LEMO_OPUSCAR_INSTALL_API,
    { dong_y: true, nguoi: nguoi.trim().slice(0, 120) },
    fetchImpl,
  );
}
