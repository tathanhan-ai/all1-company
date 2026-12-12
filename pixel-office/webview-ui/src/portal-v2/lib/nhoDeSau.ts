// typescript ~5.9 / src/portal-v2/lib/nhoDeSau.ts / Nhớ các mục chủ đã bấm "Để sau" trong phiên tab này (cửa sổ duyệt bật lên)

/** Dữ liệu hỏng hay kho bị chặn thì coi như rỗng. */
export function docDeSau(khoa: string, kho: Pick<Storage, 'getItem'> | null = phienTrinhDuyet()): Set<string> {
  try {
    const ds: unknown = JSON.parse(kho?.getItem(khoa) ?? '[]');
    return new Set(Array.isArray(ds) ? ds.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    return new Set();
  }
}

export function ghiDeSau(
  khoa: string,
  ds: ReadonlySet<string>,
  kho: Pick<Storage, 'setItem'> | null = phienTrinhDuyet(),
): void {
  try {
    kho?.setItem(khoa, JSON.stringify([...ds]));
  } catch {
    /* hết chỗ hay bị chặn: chỉ mất phần nhớ */
  }
}

function phienTrinhDuyet(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage : null;
  } catch {
    return null;
  }
}
