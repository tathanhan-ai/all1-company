// typescript ~5.9 / src/portal-v2/features/approvals/CuaSoSoTay.tsx / Cửa sổ bật lên: một trang Sổ tay doanh nghiệp chờ chủ xác nhận, cùng kiểu với Làn Đỏ và bài Fanpage
import { fetchWikiPageContent } from '@v2/api/portalApi.js';
import { ExecutiveMarkdownReader } from '@v2/components/markdown/ExecutiveMarkdownReader.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { formatRoleDisplayName, formatWikiDocMeta } from '@v2/lib/humanizeBusinessText.js';
import { BookOpenCheck, CheckCircle2, MessageSquareText } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import type { WikiPageStatusItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { xacNhanSoTay, yeuCauVietLaiSoTay } from './soTayBatLen.js';

export interface SoTayBatLenProps {
  trang: WikiPageStatusItem;
  /** Vị trí trong số trang đang chờ (1, 2, …) và tổng số. */
  thuTu: number;
  tong: number;
  /** Đã xác nhận hay đã giao viết lại: tải lại dữ liệu. */
  onXong: () => Promise<void> | void;
  onDeSau: () => void;
  onMoTrang: () => void;
  noiDungBanDau?: { chu: string; maBan?: string };
}

export function SoTayBatLen({
  trang,
  thuTu,
  tong,
  onXong,
  onDeSau,
  onMoTrang,
  noiDungBanDau,
}: SoTayBatLenProps) {
  const [noiDung, setNoiDung] = useState(noiDungBanDau ?? null);
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  const [vietLai, setVietLai] = useState(false);
  const [ghiChu, setGhiChu] = useState('');

  const tai = useCallback(async () => {
    const res = await fetchWikiPageContent(trang.page_name);
    if (res?.content) setNoiDung({ chu: res.content, maBan: res.ma_ban });
    else setLoi('Em chưa tải được nội dung trang, anh/chị bấm Để sau rồi mở lại giúp em.');
  }, [trang.page_name]);
  useEffect(() => {
    if (!noiDungBanDau) void tai();
  }, [noiDungBanDau, tai]);

  const gui = async (lam: () => Promise<string>) => {
    setDangGui(true);
    setLoi('');
    try {
      const l = await lam();
      if (l) {
        await tai(); // trang vừa đổi thì chủ phải thấy bản mới trước khi bấm lại
        setLoi(l);
        return;
      }
      await onXong();
    } finally {
      setDangGui(false);
    }
  };

  const ten = formatWikiDocMeta(trang.page_name).title;
  return (
    <div className="flex max-h-[88dvh] flex-col bg-background" data-testid="so-tay-bat-len">
      <header className="flex shrink-0 items-start gap-3 border-b px-5 py-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
          <BookOpenCheck className="size-5" aria-hidden="true" />
        </span>
        <div className="min-w-0 space-y-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-semibold">Sổ tay chờ anh/chị xác nhận</h2>
            {tong > 1 ? (
              <Badge variant="secondary" className="tabular-nums">{`${thuTu}/${tong}`}</Badge>
            ) : null}
          </div>
          <p className="text-sm text-muted-foreground">
            {`${ten} · ${formatRoleDisplayName(trang.effective_assignee || trang.owner_role)} soạn. Xác nhận rồi thì cả đội AI dùng trang này làm chuẩn.`}
          </p>
        </div>
      </header>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-5 py-4">
        {trang.missing_data_count > 0 ? (
          <p className="rounded-lg border border-amber-500/60 bg-amber-500/10 px-3 py-2 text-sm">
            {`Trang còn ${trang.missing_data_count} chỗ ghi thiếu dữ liệu thật.`}
          </p>
        ) : null}
        {noiDung ? (
          <ExecutiveMarkdownReader
            markdown={noiDung.chu}
            documentPath={`wiki/${trang.page_name}`}
            className="max-h-none" // cả hộp đã cuộn: không thêm thanh cuộn thứ hai bên trong
          />
        ) : (
          <p className="text-sm text-muted-foreground">Em đang tải nội dung trang…</p>
        )}
        {vietLai ? (
          <div className="space-y-2">
            <label htmlFor="so-tay-ghi-chu" className="text-sm font-medium">
              Anh/chị muốn sửa gì?
            </label>
            <Textarea
              id="so-tay-ghi-chu"
              value={ghiChu}
              onChange={(e) => setGhiChu(e.target.value)}
              placeholder="Ví dụ: bỏ mục giá cũ, thêm giờ mở cửa"
              className="min-h-20 text-sm"
            />
          </div>
        ) : null}
        {loi ? (
          <p role="alert" className="text-sm text-destructive">
            {loi}
          </p>
        ) : null}
      </div>

      <footer className="flex shrink-0 flex-wrap items-center gap-2 border-t bg-muted/30 px-5 py-3">
        {vietLai ? (
          <>
            <Button
              type="button"
              disabled={dangGui || !ghiChu.trim()}
              onClick={() => void gui(() => yeuCauVietLaiSoTay(trang.page_name, ghiChu.trim()))}
              data-testid="so-tay-gui-viet-lai"
            >
              Gửi yêu cầu
            </Button>
            <Button type="button" variant="ghost" disabled={dangGui} onClick={() => setVietLai(false)}>
              Quay lại
            </Button>
          </>
        ) : (
          <>
            <Button
              type="button"
              disabled={dangGui || !noiDung}
              onClick={() => void gui(() => xacNhanSoTay(trang.page_name, noiDung?.maBan))}
              data-testid="so-tay-xac-nhan"
            >
              <CheckCircle2 />
              Xác nhận chuẩn
            </Button>
            <Button type="button" variant="outline" disabled={dangGui} onClick={() => setVietLai(true)}>
              <MessageSquareText />
              Nhờ AI viết lại
            </Button>
            <Button type="button" variant="ghost" onClick={onDeSau} data-testid="so-tay-de-sau">
              Để sau
            </Button>
            <Button type="button" variant="ghost" className="ml-auto" onClick={onMoTrang}>
              Mở trang
            </Button>
          </>
        )}
      </footer>
    </div>
  );
}

export function CuaSoSoTay({
  trang,
  ...con
}: Omit<SoTayBatLenProps, 'trang' | 'noiDungBanDau'> & { trang: WikiPageStatusItem | null }) {
  return (
    <Credenza
      open={Boolean(trang)}
      onOpenChange={(open) => {
        if (!open && trang) con.onDeSau();
      }}
    >
      <CredenzaContent className="gap-0 overflow-hidden p-0 sm:max-w-2xl lg:max-w-5xl" showCloseButton={false}>
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Trang Sổ tay chờ anh/chị xác nhận</CredenzaTitle>
          <CredenzaDescription>
            Đọc trang rồi xác nhận, hoặc nhờ AI viết lại; Để sau thì trang vẫn chờ ở Hộp thư.
          </CredenzaDescription>
        </CredenzaHeader>
        {trang ? <SoTayBatLen key={`${trang.page_name}:${trang.ma_ban ?? ''}`} trang={trang} {...con} /> : null}
      </CredenzaContent>
    </Credenza>
  );
}
