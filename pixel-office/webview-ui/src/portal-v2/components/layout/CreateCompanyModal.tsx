// typescript ~5.9 / src/portal-v2/components/layout/CreateCompanyModal.tsx / Zero-CLI Company Workspace Provisioning Modal
import type { CeoSessionInfo } from '@v2/api/portalApi.js';
import { createWorkspaceApi, suggestCompanySlug } from '@v2/api/portalApi.js';
import { laTrenMayChu } from '@v2/components/tu-xa/tuXaApi.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import { cn } from '@v2/lib/utils.js';
import { Building2, CheckCircle2, FolderPlus } from 'lucide-react';
import { useState } from 'react';

const INDUSTRY_OPTIONS = [
  {
    id: 'ban-hang-online',
    label: 'Bán hàng online / TMĐT',
    desc: 'Shop đa kênh, TikTok, Facebook',
  },
  { id: 'an-uong', label: 'Nhà hàng & Quán cà phê', desc: 'F&B, chuỗi quán, bếp trung tâm' },
  { id: 'b2b-dich-vu', label: 'B2B & Agency dịch vụ', desc: 'Tư vấn, phần mềm B2B, dịch vụ' },
  { id: 'dich-vu-dia-phuong', label: 'Spa, Phòng khám & Cơ sở', desc: 'Nha khoa, thẩm mỹ, salon' },
  {
    id: 'giao-duc-chuyen-gia',
    label: 'Giáo dục & Khóa học',
    desc: 'Trung tâm, coaching, chuyên gia',
  },
  { id: 'phan-mem-ung-dung', label: 'Phần mềm & Sản phẩm số', desc: 'SaaS, ứng dụng, công cụ AI' },
] as const;

export interface CreatedCompany {
  activeSlug: string;
  workspacePath: string;
  displayName: string;
  ceoSession?: CeoSessionInfo;
  /** Công ty mới có máy chủ riêng (nhiều công ty chạy cùng lúc): phải vào web của nó. */
  chayRieng?: boolean;
}

export interface CreateCompanyFormProps {
  onClose: () => void;
  onCreated: (result: CreatedCompany) => void;
  onBusyChange?: (busy: boolean) => void;
}

export function CreateCompanyForm({ onClose, onCreated, onBusyChange }: CreateCompanyFormProps) {
  const [displayName, setDisplayName] = useState('');
  const [customSlug, setCustomSlug] = useState('');
  const [industry, setIndustry] = useState<string>('ban-hang-online');
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const effectiveSlug = customSlug.trim()
    ? suggestCompanySlug(customSlug)
    : suggestCompanySlug(displayName);

  const setBusyState = (next: boolean) => {
    setBusy(next);
    onBusyChange?.(next);
  };

  const handleCreate = async () => {
    const cleanName = displayName.trim();
    if (!cleanName || !effectiveSlug) {
      setErrorMsg('Vui lòng nhập tên thương hiệu hợp lệ.');
      return;
    }
    setBusyState(true);
    setErrorMsg('');
    try {
      const res = await createWorkspaceApi({
        display_name: cleanName,
        slug: effectiveSlug,
        industry_template: industry,
        mo_tai_may: laTrenMayChu(window.location.hostname),
      });
      if (!res.ok) {
        setErrorMsg(res.data.detail || 'Không thể tạo không gian công ty mới.');
        return;
      }
      setDisplayName('');
      setCustomSlug('');
      onCreated({
        activeSlug: res.data.active_company || effectiveSlug,
        workspacePath: res.data.workspace_path || '',
        displayName: cleanName,
        ceoSession: res.data.ceo_session,
        chayRieng: res.data.chay_rieng === true,
      });
    } finally {
      setBusyState(false);
    }
  };

  return (
    <div className="space-y-3.5 text-xs" data-testid="create-company-form">
      <div className="space-y-1">
        <div className="flex items-center gap-2 text-base font-semibold text-foreground">
          <FolderPlus className="size-4 text-primary" />
          <span>Tạo công ty mới</span>
        </div>
        <p className="text-xs text-muted-foreground">
          Công ty mới có thư mục, bộ nhớ và sổ tay riêng, không lẫn với công ty khác. Không cần gõ
          lệnh.
        </p>
      </div>

      <div className="space-y-1.5">
        <Label className="text-xs font-medium">1. Tên thương hiệu / doanh nghiệp</Label>
        <Input
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          placeholder="Ví dụ: Mỹ Phẩm Xanh, Nha Khoa Sài Gòn..."
          className="h-9 text-xs"
          data-testid="create-company-name-input"
        />
        {effectiveSlug ? (
          <p className="text-[11px] text-muted-foreground">
            Mã thư mục tự động: <code className="font-mono font-semibold">{effectiveSlug}</code>
          </p>
        ) : null}
      </div>

      <div className="space-y-1.5">
        <Label className="text-xs font-medium">2. Chọn ngành kinh doanh</Label>
        <div className="grid gap-2 sm:grid-cols-2">
          {INDUSTRY_OPTIONS.map((opt) => {
            const selected = industry === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setIndustry(opt.id)}
                className={cn(
                  'flex items-start gap-2 rounded-lg border p-2.5 text-left transition-colors',
                  selected
                    ? 'border-primary bg-primary/8 text-foreground'
                    : 'border-border bg-muted/20 text-muted-foreground hover:bg-muted/40',
                )}
              >
                {selected ? (
                  <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-primary" />
                ) : (
                  <Building2 className="mt-0.5 size-3.5 shrink-0 opacity-60" />
                )}
                <div className="min-w-0">
                  <div className="font-semibold text-foreground">{opt.label}</div>
                  <div className="text-[11px] leading-snug text-muted-foreground">{opt.desc}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <details className="rounded-lg border bg-muted/15 px-3 py-2">
        <summary className="cursor-pointer font-medium text-muted-foreground hover:text-foreground">
          Tùy chỉnh mã thư mục (không bắt buộc)
        </summary>
        <div className="mt-2 space-y-1">
          <Input
            value={customSlug}
            onChange={(e) => setCustomSlug(e.target.value)}
            placeholder={effectiveSlug || 'my-pham-xanh'}
            className="h-8 font-mono text-xs"
          />
        </div>
      </details>

      {errorMsg ? <p className="text-xs font-medium text-destructive">{errorMsg}</p> : null}

      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="outline" size="sm" disabled={busy} onClick={onClose}>
          Hủy
        </Button>
        <Button
          type="button"
          size="sm"
          disabled={busy || !displayName.trim() || !effectiveSlug}
          onClick={() => void handleCreate()}
          data-testid="create-company-submit-btn"
        >
          {busy ? 'Đang dựng văn phòng...' : 'Tạo & Mở văn phòng mới'}
        </Button>
      </div>
    </div>
  );
}

export interface CreateCompanyModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (result: CreatedCompany) => void;
}

export function CreateCompanyModal({ open, onClose, onCreated }: CreateCompanyModalProps) {
  const [busy, setBusy] = useState(false);

  return (
    <Credenza
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen && !busy) onClose();
      }}
    >
      <CredenzaContent className="sm:max-w-lg" data-testid="create-company-modal">
        <CredenzaHeader className="sr-only">
          <CredenzaTitle>Tạo Không Gian Công Ty Mới</CredenzaTitle>
          <CredenzaDescription>Khởi tạo công ty mới không cần gõ lệnh</CredenzaDescription>
        </CredenzaHeader>
        <CredenzaBody className="pb-4">
          <CreateCompanyForm onClose={onClose} onCreated={onCreated} onBusyChange={setBusy} />
        </CredenzaBody>
      </CredenzaContent>
    </Credenza>
  );
}
