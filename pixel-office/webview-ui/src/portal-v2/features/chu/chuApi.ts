// typescript ~5.9 / src/portal-v2/features/chu/chuApi.ts / API của trang điện thoại cho chủ shop (/api/v5/chu/*)
import { getJson, normalizeNfc, postJson } from '@v2/api/portalApi.js';

export const CHU_DEN_API = '/api/v5/chu/den';
export const CHU_CHO_DUYET_API = '/api/v5/chu/cho-duyet';
export const CHU_TAM_DUNG_API = '/api/v5/chu/tam-dung';

export type MauDen = 'xanh' | 'vang' | 'do';

export interface DenViec {
  nhan: string;
  the: string;
}

export interface NguoiGoi {
  ten: string;
  dien_thoai: string;
}

export interface DenData {
  mau: MauDen;
  cau: string;
  viec: DenViec | null;
  goi: NguoiGoi | null;
}

export interface ChoDuyet {
  bai: number;
  de_xuat: number;
  cau_hoi: number;
  tam_dung: boolean;
  ly_do_tam_dung: string;
}

export function fetchDen(fetchImpl: typeof fetch = fetch) {
  return getJson<DenData>(CHU_DEN_API, fetchImpl);
}

export function fetchChoDuyet(fetchImpl: typeof fetch = fetch) {
  return getJson<ChoDuyet>(CHU_CHO_DUYET_API, fetchImpl);
}

export function datTamDung(bat: boolean, lyDo = '', fetchImpl: typeof fetch = fetch) {
  return postJson<{ ok?: boolean; detail?: string }>(
    CHU_TAM_DUNG_API,
    { bat, ly_do: normalizeNfc(lyDo) },
    fetchImpl,
  );
}
