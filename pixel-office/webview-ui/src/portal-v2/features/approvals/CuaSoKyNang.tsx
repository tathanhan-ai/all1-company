// typescript ~5.9 / src/portal-v2/features/approvals/CuaSoKyNang.tsx / Cửa sổ bật lên: một đề xuất chỉnh kỹ năng chờ chủ duyệt, cùng kiểu với Làn Đỏ và Sổ tay
import type { SkillOverlayProposalItem } from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { formatSkillDisplayName } from '@v2/lib/humanizeBusinessText.js';
import { CheckCircle2, GraduationCap } from 'lucide-react';
import { useState } from 'react';

import { ghiPhanQuyetKyNang } from './kyNangBatLen.js';

/** Trước và sau khi chỉnh: dùng chung cho thẻ ở Hộp thư và cửa sổ bật lên. */
export function NoiDungDeXuatKyNang({ deXuat }: { deXuat: SkillOverlayProposalItem }) {
  return (
    <div className="grid gap-2.5 sm:grid-cols-2">
      <div className="rounded-lg border bg-muted/30 p-2.5">
        <div className="mb-1 font-semibold text-muted-foreground">Trước khi chỉnh</div>
        <p className="whitespace-pre-wrap text-foreground">
          {deXuat.before_markdown
            ? 'Đang dùng bản chuẩn riêng hiện tại của công ty.'
            : 'Chưa có lưu ý riêng cho công ty (đang dùng bản chuẩn gốc).'}
        </p>
      </div>
      <div className="rounded-lg border border-primary/30 bg-primary/8 p-2.5">
        <div className="mb-1 font-semibold text-primary">Sau khi thêm chuẩn riêng</div>
        <p className="font-medium whitespace-pre-wrap text-foreground">{deXuat.proposed_bullet}</p>
      </div>
    </div>
  );
}

export interface KyNangBatLenProps {
  deXuat: SkillOverlayProposalItem;
  /** Vị trí trong số đề xuất đang chờ (1, 2, …) và tổng số. */
  thuTu: number;
  tong: number;
  onXong: () => Promise<void> | void;
  onDeSau: () => void;
  onMoTaiLieu: () => void;
}

export function KyNangBatLen({ deXuat, thuTu, tong, onXong, onDeSau, onMoTaiLieu }: KyNangBatLenProps) {
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  const gui = async (action: 'approve' | 'reject') => {
    setDangGui(true);
    setLoi('');
    try {
      const l = await ghiPhanQuyetKyNang(deXuat.proposal_code, action);
      setLoi(l);
      if (!l) await onXong();
    } finally {
      setDangGui(false);
    }
  };
  const phieu = deXuat.source_task_codes ?? [];
  return (
    <div className="flex max-h-[88dvh] flex-col bg-background" data-testid="ky-nang-bat-len">
      <header className="flex shrink-0 items-start gap-3 border-b px-5 py-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
          <GraduationCap className="size-5" aria-hidden="true" />
        </span>
        <div className="min-w-0 space-y-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-semibold">Đề xuất chỉnh kỹ năng</h2>
            {tong > 1 ? (
              <Badge variant="secondary" className="tabular-nums">{`${thuTu}/${tong}`}</Badge>
            ) : null}
          </div>
          <p className="text-sm text-muted-foreground">
            {`Kỹ năng ${formatSkillDisplayName(deXuat.skill_slug)}. Duyệt thì đội AI làm theo lưu ý này từ lần sau; quy trình gốc giữ nguyên.`}
          </p>
        </div>
      </header>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-5 py-4 text-sm">
        <NoiDungDeXuatKyNang deXuat={deXuat} />
        <p className="text-muted-foreground">
          {`Vì sao đề xuất: ${deXuat.reason_evidence}${phieu.length > 0 ? ` (phiếu ${phieu.join(', ')})` : ''}`}
        </p>
        {loi ? (
          <p role="alert" className="text-destructive">
            {loi}
          </p>
        ) : null}
      </div>

      <footer className="flex shrink-0 flex-wrap items-center gap-2 border-t bg-muted/30 px-5 py-3">
        <Button type="button" disabled={dangGui} onClick={() => void gui('approve')} data-testid="ky-nang-duyet">
          <CheckCircle2 />
          Duyệt
        </Button>
        <Button type="button" variant="outline" disabled={dangGui} onClick={() => void gui('reject')}>
          Bỏ đề xuất
        </Button>
        <Button type="button" variant="ghost" onClick={onDeSau} data-testid="ky-nang-de-sau">
          Để sau
        </Button>
        <Button type="button" variant="ghost" className="ml-auto" onClick={onMoTaiLieu}>
          Mở kỹ năng
        </Button>
      </footer>
    </div>
  );
}

export function CuaSoKyNang({
  deXuat,
  ...con
}: Omit<KyNangBatLenProps, 'deXuat'> & { deXuat: SkillOverlayProposalItem | null }) {
  return (
    <Credenza
      open={Boolean(deXuat)}
      onOpenChange={(open) => {
        if (!open && deXuat) con.onDeSau();
      }}
    >
      <CredenzaContent className="gap-0 overflow-hidden p-0 sm:max-w-2xl" showCloseButton={false}>
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Đề xuất chỉnh kỹ năng chờ anh/chị duyệt</CredenzaTitle>
          <CredenzaDescription>
            Xem trước và sau khi chỉnh rồi duyệt hoặc bỏ; Để sau thì đề xuất vẫn chờ ở Hộp thư.
          </CredenzaDescription>
        </CredenzaHeader>
        {deXuat ? <KyNangBatLen key={deXuat.proposal_code} deXuat={deXuat} {...con} /> : null}
      </CredenzaContent>
    </Credenza>
  );
}
