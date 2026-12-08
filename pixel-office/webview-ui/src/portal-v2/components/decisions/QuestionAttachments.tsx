// typescript ~5.9 / src/portal-v2/components/decisions/QuestionAttachments.tsx
// What the question is about, on the web too: the pictures, video or voice the asker sent the owner in Claude
// Desktop right before asking (all1, 2026-12-07: "Anh/chị ưng phong cách này không?" came with 3 pictures in the
// app and none on the web, so the owner could not judge from the phone).
import type { VnQuestionFile } from '../../../hooks/useExtensionMessages.js';
import { FileShelf } from '../files/FileShelf.js';

export interface QuestionAttachmentsProps {
  files: readonly VnQuestionFile[];
  caption?: string;
}

export function QuestionAttachments({ files, caption }: QuestionAttachmentsProps) {
  return (
    <FileShelf
      files={files}
      caption={caption}
      title="Tệp gửi kèm"
      testId="v2-question-files"
      itemTestId="v2-question-file"
    />
  );
}
