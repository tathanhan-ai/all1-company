// typescript ~5.9 / src/portal-v2/features/tasks/taskFilesApi.ts
// What a ticket produced (GET /api/v5/phieu/{mã}/tep): the files its "## Kết quả" names, its folder
// thanh-pham/<mã>/, and the ticket's own text when nothing was pasted into the draft box.
import { useEffect, useState } from 'react';

import type { ShelfFile } from '../../components/files/FileShelf.js';

export interface TaskFile extends ShelfFile {
  duong_dan: string;
  kich_thuoc?: number;
  luc?: string;
}

export interface TaskFiles {
  ket_qua: TaskFile[];
  lam_viec: TaskFile[];
  noi_dung: string;
  thu_muc: string;
}

export const EMPTY_TASK_FILES: TaskFiles = { ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' };

export function taskFilesUrl(taskCode: string): string {
  return `/api/v5/phieu/${encodeURIComponent(taskCode)}/tep`;
}

export async function fetchTaskFiles(taskCode: string, signal?: AbortSignal): Promise<TaskFiles> {
  const res = await fetch(taskFilesUrl(taskCode), { signal, headers: { Accept: 'application/json' } });
  if (!res.ok) return EMPTY_TASK_FILES;
  const body = (await res.json()) as Partial<TaskFiles>;
  return {
    ket_qua: Array.isArray(body.ket_qua) ? body.ket_qua : [],
    lam_viec: Array.isArray(body.lam_viec) ? body.lam_viec : [],
    noi_dung: typeof body.noi_dung === 'string' ? body.noi_dung : '',
    thu_muc: typeof body.thu_muc === 'string' ? body.thu_muc : '',
  };
}

/** The open ticket's files; null while loading. */
export function useTaskFiles(taskCode: string | null | undefined): TaskFiles | null {
  const [files, setFiles] = useState<TaskFiles | null>(null);
  useEffect(() => {
    if (!taskCode) {
      setFiles(null);
      return;
    }
    const ctrl = new AbortController();
    setFiles(null);
    fetchTaskFiles(taskCode, ctrl.signal)
      .then(setFiles)
      .catch(() => {
        if (!ctrl.signal.aborted) setFiles(EMPTY_TASK_FILES);
      });
    return () => ctrl.abort();
  }, [taskCode]);
  return files;
}
