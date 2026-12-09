// typescript ~5.9 / src/portal-v2/features/chu/GoiYTuanNay.tsx / Lời nhắc trên phiếu hay đề xuất có bài đăng: bài xem và đồng ý ở Tuần này
import { GOI_Y_TUAN_NAY } from './useMotChoDuyet.js';

export function GoiYTuanNay({ onMo, testId }: { onMo: () => void; testId?: string }) {
  return (
    <button
      type="button"
      data-testid={testId}
      onClick={onMo}
      className="inline-flex min-h-8 items-center rounded-md border border-primary/30 bg-primary/5 px-2.5 text-[13px] font-medium text-foreground underline-offset-2 hover:underline"
    >
      {GOI_Y_TUAN_NAY}
    </button>
  );
}
