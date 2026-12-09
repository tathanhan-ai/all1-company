// typescript ~5.9 / src/portal-v2/features/issues/useIssueMeta.ts / Thông tin phiếu (IssueMeta) tải một lần, dùng chung cho cột giữa và cột thuộc tính
import { useEffect, useState } from 'react';

import { fetchChatPage, type IssueMeta, issueThreadKey } from '../chat/chatApi.js';

/** Meta của phiếu `code`; null khi chưa tải hoặc không có phiếu. Đổi mã hay đổi trạng thái thì tải lại, mã cũ không rò sang mã mới. */
export function useIssueMeta(code: string | null, status?: string | null): IssueMeta | null {
  const [state, setState] = useState<{ code: string; issue: IssueMeta | null } | null>(null);
  useEffect(() => {
    if (!code) return;
    let alive = true;
    void fetchChatPage(issueThreadKey(code), { limit: 1 }).then((p) => {
      if (alive) setState({ code, issue: p?.issue ?? null });
    });
    return () => {
      alive = false;
    };
  }, [code, status]);
  return state && state.code === code ? state.issue : null;
}
