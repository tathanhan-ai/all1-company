// typescript ~5.9 / src/portal-v2/features/chu/TamDungDangBai.tsx / Nút "Tạm dừng đăng bài" (hỏi lại một lần): một dòng nhẹ cuối trang Tuần này
import { Button } from '@v2/components/ui/button.js';
import { PauseCircle, PlayCircle } from 'lucide-react';
import { useState } from 'react';

import { buocTamDung } from './baiLogic.js';
import { datTamDung } from './chuApi.js';

export interface TamDungDangBaiProps {
  tamDung: boolean;
  /** Đã gửi lệnh tạm dừng hay chạy lại (thành hay không): tải lại lô tuần và đèn. */
  onDaGui: () => Promise<void> | void;
}

export function TamDungDangBai({ tamDung, onDaGui }: TamDungDangBaiProps) {
  const [hoiTamDung, setHoiTamDung] = useState(false);
  const [loiTamDung, setLoiTamDung] = useState('');

  const bam = async (suKien: 'bam' | 'xac-nhan' | 'thoi') => {
    const buoc = buocTamDung(hoiTamDung, suKien);
    setHoiTamDung(buoc.dangHoi);
    if (!buoc.gui) return;
    const res = await datTamDung(true, 'anh/chị đã bấm tạm dừng');
    setLoiTamDung(res.ok ? '' : 'Chưa tạm dừng được, anh/chị bấm lại giúp em.');
    await onDaGui();
  };

  const chayLai = async () => {
    const res = await datTamDung(false);
    setLoiTamDung(res.ok ? '' : res.data.detail || 'Chưa chạy lại được, anh/chị bấm lại giúp em.');
    await onDaGui();
  };

  const loi = loiTamDung ? (
    <p role="alert" className="font-semibold text-destructive">
      {loiTamDung}
    </p>
  ) : null;

  return (
    <section
      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-card px-4 py-3"
      data-testid="tuan-nay-tam-dung"
    >
      {tamDung ? (
        <>
          <p className="flex items-center gap-2 font-medium text-red-700 dark:text-red-400">
            <PauseCircle className="size-4 shrink-0" />
            Đang tạm dừng đăng bài.
          </p>
          <Button type="button" variant="outline" onClick={() => void chayLai()}>
            <PlayCircle />
            Chạy lại đăng bài
          </Button>
        </>
      ) : hoiTamDung ? (
        <>
          <p className="font-medium">Tạm dừng đăng tất cả bài?</p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="destructive" onClick={() => void bam('xac-nhan')}>
              Đúng, tạm dừng
            </Button>
            <Button type="button" variant="outline" onClick={() => void bam('thoi')}>
              Không, cứ đăng
            </Button>
          </div>
        </>
      ) : (
        <>
          <p className="text-muted-foreground">Cần dừng các bài sắp đăng?</p>
          <Button type="button" variant="outline" onClick={() => void bam('bam')}>
            <PauseCircle />
            Tạm dừng đăng bài
          </Button>
        </>
      )}
      {loi}
    </section>
  );
}
