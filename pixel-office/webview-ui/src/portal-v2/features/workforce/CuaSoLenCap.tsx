// typescript ~5.9 / src/portal-v2/features/workforce/CuaSoLenCap.tsx / Cửa sổ bật lên: nhân sự đủ điều kiện lên Lv.4, Lv.5 chờ chủ cho phép
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { formatRoleDisplayName, formatSkillDisplayName } from '@v2/lib/humanizeBusinessText.js';
import { ArrowUpCircle, ShieldCheck } from 'lucide-react';
import { useState } from 'react';

import type { TrustRosterItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { chuyenLenCap, NGHIA_CAP } from './lenCap.js';

export interface LenCapBatLenProps {
  ds: readonly TrustRosterItem[];
  onXong: () => Promise<void> | void;
  onDeSau: () => void;
}

export function LenCapBatLen({ ds, onXong, onDeSau }: LenCapBatLenProps) {
  const [dangGui, setDangGui] = useState('');
  const [loi, setLoi] = useState('');
  const len = async (slug: string, cap: number) => {
    setDangGui(slug);
    setLoi('');
    try {
      const l = await chuyenLenCap(slug, cap);
      setLoi(l);
      if (!l) await onXong();
    } finally {
      setDangGui('');
    }
  };
  return (
    <div className="flex max-h-[88dvh] flex-col bg-background" data-testid="len-cap-bat-len">
      <header className="flex shrink-0 items-start gap-3 border-b px-5 py-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
          <ShieldCheck className="size-5" aria-hidden="true" />
        </span>
        <div className="min-w-0 space-y-0.5">
          <h2 className="font-semibold">{`${ds.length} nhân sự đủ điều kiện lên cấp`}</h2>
          <p className="text-sm text-muted-foreground">
            Lên cấp thì anh/chị phải duyệt ít đi. Đăng bài, chi tiền (kể cả tín dụng tạo video), đổi giá và nhắn khách
            thì cấp nào em cũng vẫn hỏi.
          </p>
        </div>
      </header>
      <ul className="min-h-0 flex-1 space-y-3 overflow-y-auto px-5 py-4 text-sm">
        {ds.map((t) => {
          const cap = t.len_cap?.toi ?? t.trust_level + 1;
          const kyNang = t.ky_nang_vung ?? [];
          return (
            <li key={t.agent_slug} className="space-y-2 rounded-lg border p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{formatRoleDisplayName(t.agent_slug, t.display_name)}</span>
                <Badge variant="outline">{`Lv.${t.trust_level} → Lv.${cap}`}</Badge>
              </div>
              <p className="text-muted-foreground">
                {kyNang.length > 0
                  ? `Áp dụng cho: ${kyNang.map((k) => formatSkillDisplayName(k)).join(', ')}. Việc khác vẫn duyệt hết cho tới khi đủ 3 phiếu liền đạt.`
                  : 'Chưa kỹ năng nào đủ 3 phiếu liền đạt, nên trước mắt anh/chị vẫn duyệt hết; kỹ năng nào vững thì tự bớt duyệt.'}
              </p>
              <p>{NGHIA_CAP[cap] ?? ''}</p>
              <Button
                type="button"
                size="sm"
                disabled={dangGui !== ''}
                onClick={() => void len(t.agent_slug, cap)}
                data-testid={`len-cap-${t.agent_slug}`}
              >
                <ArrowUpCircle />
                {`Cho lên Lv.${cap}`}
              </Button>
            </li>
          );
        })}
      </ul>
      {loi ? (
        <p role="alert" className="px-5 pb-3 text-sm text-destructive">
          {loi}
        </p>
      ) : null}
      <footer className="flex shrink-0 justify-end border-t bg-muted/30 px-5 py-3">
        <Button type="button" variant="ghost" onClick={onDeSau} data-testid="len-cap-de-sau">
          Để sau
        </Button>
      </footer>
    </div>
  );
}

export function CuaSoLenCap({ mo, ...con }: LenCapBatLenProps & { mo: boolean }) {
  return (
    <Credenza
      open={mo}
      onOpenChange={(open) => {
        if (!open) con.onDeSau();
      }}
    >
      <CredenzaContent className="gap-0 overflow-hidden p-0 sm:max-w-2xl" showCloseButton={false}>
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Nhân sự đủ điều kiện lên cấp</CredenzaTitle>
          <CredenzaDescription>Để sau thì bấm vào ô Lv. màu vàng trên sơ đồ Đội AI để mở lại.</CredenzaDescription>
        </CredenzaHeader>
        {mo ? <LenCapBatLen {...con} /> : null}
      </CredenzaContent>
    </Credenza>
  );
}
