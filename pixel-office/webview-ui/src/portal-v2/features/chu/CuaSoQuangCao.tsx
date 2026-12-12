// typescript ~5.9 / src/portal-v2/features/chu/CuaSoQuangCao.tsx / Cửa sổ bật lên: đề nghị quảng cáo chờ chủ, cùng kiểu với Làn Đỏ và bài Fanpage
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';

import { KhoiQuangCao } from './KhoiQuangCao.js';
import type { useCuaSoQuangCao } from './useCuaSoQuangCao.js';

export function CuaSoQuangCao({ bo }: { bo: ReturnType<typeof useCuaSoQuangCao> }) {
  return (
    <Credenza
      open={bo.mo}
      onOpenChange={(open) => {
        if (!open) bo.deSauHet();
      }}
    >
      <CredenzaContent className="gap-0 overflow-hidden p-0 sm:max-w-2xl" showCloseButton={false}>
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Quảng cáo chờ anh/chị duyệt</CredenzaTitle>
          <CredenzaDescription>Để sau thì đề nghị vẫn chờ ở Hộp thư tới khi hết hạn.</CredenzaDescription>
        </CredenzaHeader>
        <div className="flex max-h-[88dvh] flex-col" data-testid="quang-cao-bat-len">
          <div className="min-h-0 flex-1 overflow-y-auto p-4">
            <KhoiQuangCao onXuLy={bo.xuLy} onConHoanTac={bo.setConHoanTac} />
          </div>
          <footer className="flex shrink-0 justify-end border-t bg-muted/30 px-5 py-3">
            <Button type="button" variant="ghost" onClick={bo.deSauHet} data-testid="quang-cao-de-sau">
              Để sau
            </Button>
          </footer>
        </div>
      </CredenzaContent>
    </Credenza>
  );
}
