// typescript ~5.9 / src/portal-v2/features/tasks/TaskFilesPanel.tsx
// A ticket's results inside its detail drawer: the owner sees the pictures, the video, the voice-over and the
// acceptance notes before approving (all1, 2026-12-07: "khi bấm vào các box này có thể hiển thị ra các tài liệu
// trực quan, gắn với cái task này").
import { FolderOpen } from 'lucide-react';

import { FileShelf } from '../../components/files/FileShelf.js';
import type { TaskFiles } from './taskFilesApi.js';

export function TaskFilesPanel({ files }: { files: TaskFiles | null }) {
  if (files === null) {
    return (
      <p className="text-[11px] text-muted-foreground" data-testid="task-files-loading">
        Đang tìm kết quả của phiếu…
      </p>
    );
  }
  if (files.ket_qua.length === 0 && files.lam_viec.length === 0) {
    return (
      <p
        className="rounded border border-dashed p-2.5 text-[11px] text-muted-foreground"
        data-testid="task-files-empty"
      >
        Chưa có tệp kết quả nào cho phiếu này{files.thu_muc ? ` trong ${files.thu_muc}` : ''}.
      </p>
    );
  }
  return (
    <div className="space-y-2" data-testid="task-files">
      {files.ket_qua.length > 0 ? (
        <FileShelf
          files={files.ket_qua}
          title="Kết quả của phiếu"
          caption={files.thu_muc || undefined}
          testId="task-files-result"
          itemTestId="task-file"
        />
      ) : null}
      {files.lam_viec.length > 0 ? (
        <details className="rounded-lg border bg-muted/10 p-2.5 text-xs">
          <summary className="flex cursor-pointer items-center gap-1.5 font-semibold text-foreground">
            <FolderOpen className="size-3.5 text-primary" aria-hidden="true" />
            Tệp làm việc ({files.lam_viec.length})
          </summary>
          <div className="mt-2">
            <FileShelf
              files={files.lam_viec}
              title="Tệp dựng, hình gốc, phụ đề"
              testId="task-files-working"
              itemTestId="task-working-file"
            />
          </div>
        </details>
      ) : null}
    </div>
  );
}
