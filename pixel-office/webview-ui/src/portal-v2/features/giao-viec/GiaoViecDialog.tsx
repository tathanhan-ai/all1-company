// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/NewIssueDialog.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/GiaoViecDialog.tsx / Hộp Giao việc mới (tiêu đề lớn, mô tả, hàng chip thuộc tính, nút Giao)
import { formatVnd } from '@v2/api/portalApi.js';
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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@v2/components/ui/select.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { cn } from '@v2/lib/utils.js';
import { Loader2, ShieldAlert, Sparkles } from 'lucide-react';
import { useState } from 'react';

import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { type DuAn, loiGhi, type NhanSu, taoPhieu } from '../../api/phieuApi.js';
import { lamMoiV6 } from '../../api/useV6.js';
import { PriorityIcon } from '../../components/phieu/PriorityIcon.js';
import { NHAN_TRANG_THAI } from '../phieu/trangThai.js';
import {
  cauSauKhiGiao,
  formBanDau,
  type FormGiaoViec,
  KHOA_DU_AN,
  KHOA_NGUOI_NHAN,
  loiForm,
  type MauGiaoViec,
  type NutMoDoanChat,
  nutMoDoanChat,
  thanGiao,
} from './giaoViec.js';
import { BUDGET_CHIPS, DEADLINE_CHIPS, GOAL_TEMPLATES } from './mauMucTieu.js';

const KHONG_DU_AN = 'khong';
const CHIP = 'rounded border bg-muted/40 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground';

export interface GiaoViecFormProps {
  form: FormGiaoViec;
  onChange: (f: FormGiaoViec) => void;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  dangGui: boolean;
  loi: string | null;
  onGiao: () => void;
  onHuy: () => void;
}

export function GiaoViecForm({ form, onChange, roster, duAn, dangGui, loi, onGiao, onHuy }: GiaoViecFormProps) {
  const laCeo = form.nguoiNhan === 'ceo';
  const sauDong = laCeo && form.sauDongMo;
  const datSauDong = (k: keyof FormGiaoViec['sauDong'], v: string) =>
    onChange({ ...form, sauDong: { ...form.sauDong, [k]: v } });
  const nganSach = Number(form.sauDong.nganSach);

  return (
    <div
      className="space-y-3.5"
      onKeyDown={(e) => {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !dangGui) {
          e.preventDefault();
          onGiao();
        }
      }}
    >
      {sauDong ? (
        <div className="space-y-1.5 rounded-lg border bg-muted/25 p-2.5">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-foreground">
            <Sparkles className="size-3.5 text-primary" aria-hidden="true" />
            <span>Điền nhanh bằng mẫu có sẵn (1 chạm):</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {GOAL_TEMPLATES.map((tpl) => (
              <button
                key={tpl.label}
                type="button"
                onClick={() =>
                  onChange({
                    ...form,
                    tieuDe: tpl.mucTieu,
                    sauDong: {
                      han: tpl.han,
                      nganSach: tpl.nganSach,
                      rangBuoc: tpl.rangBuoc,
                      xongKhi: tpl.xongKhi,
                      canDuyet: tpl.canDuyet,
                    },
                  })
                }
                className="rounded-full border bg-background px-2.5 py-1 text-[11px] font-medium text-foreground transition-colors hover:border-primary/50 hover:bg-primary/8"
              >
                + {tpl.label}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <Input
        value={form.tieuDe}
        onChange={(e) => onChange({ ...form, tieuDe: e.target.value })}
        placeholder={sauDong ? 'Bạn muốn đội AI làm gì?' : 'Tiêu đề việc'}
        aria-label="Tiêu đề"
        autoFocus
        data-testid="giao-viec-tieu-de"
        className="h-11 border-0 px-0 text-lg font-semibold shadow-none focus-visible:ring-0"
      />
      {sauDong ? null : (
        <Textarea
          value={form.moTa}
          onChange={(e) => onChange({ ...form, moTa: e.target.value })}
          placeholder="Mô tả thêm (không bắt buộc)"
          aria-label="Mô tả"
          data-testid="giao-viec-mo-ta"
          className="min-h-20 text-sm"
        />
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Select value={form.nguoiNhan} onValueChange={(v) => onChange({ ...form, nguoiNhan: v })}>
          <SelectTrigger size="sm" className="h-8 text-xs" aria-label="Người nhận" data-testid="giao-viec-nguoi-nhan">
            <SelectValue placeholder="Người nhận" />
          </SelectTrigger>
          <SelectContent>
            {roster
              .filter((r) => r.active)
              .map((r) => (
                <SelectItem key={r.slug} value={r.slug}>
                  {r.display_name}
                </SelectItem>
              ))}
          </SelectContent>
        </Select>

        <span
          className="inline-flex h-8 items-center rounded-md border px-2"
          data-testid="giao-viec-uu-tien"
        >
          <PriorityIcon uuTien={form.uuTien} hienChu onChange={(u) => onChange({ ...form, uuTien: u })} />
        </span>

        <Select
          value={form.duAnId === null ? KHONG_DU_AN : String(form.duAnId)}
          onValueChange={(v) => onChange({ ...form, duAnId: v === KHONG_DU_AN ? null : Number(v) })}
        >
          <SelectTrigger size="sm" className="h-8 text-xs" aria-label="Dự án" data-testid="giao-viec-du-an">
            <SelectValue placeholder="Không thuộc dự án" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={KHONG_DU_AN}>Không thuộc dự án</SelectItem>
            {duAn
              .filter((d) => d.dac_biet !== 'khoi_tao')
              .map((d) => (
                <SelectItem key={d.id} value={String(d.id)}>
                  {d.ten}
                </SelectItem>
              ))}
          </SelectContent>
        </Select>

        <div className="inline-flex rounded-md border p-0.5" role="group" aria-label="Trạng thái" data-testid="giao-viec-trang-thai">
          {(['todo', 'backlog'] as const).map((t) => (
            <button
              key={t}
              type="button"
              aria-pressed={form.trangThai === t}
              onClick={() => onChange({ ...form, trangThai: t })}
              className={cn(
                'rounded px-2 py-1 text-xs transition-colors',
                form.trangThai === t ? 'bg-accent font-medium text-foreground' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              {NHAN_TRANG_THAI[t]}
            </button>
          ))}
        </div>
      </div>

      {laCeo ? (
        <button
          type="button"
          aria-pressed={form.sauDongMo}
          onClick={() => onChange({ ...form, sauDongMo: !form.sauDongMo })}
          data-testid="giao-viec-sau-dong-toggle"
          className="text-xs font-medium text-primary hover:underline"
        >
          {form.sauDongMo ? 'Giao việc thường' : 'Giao mục tiêu 6 dòng: CEO tự chia việc'}
        </button>
      ) : null}

      {sauDong ? (
        <div className="space-y-3 rounded-lg border p-3">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label className="text-xs font-medium">Thời hạn mong muốn</Label>
              <Input
                value={form.sauDong.han}
                onChange={(e) => datSauDong('han', e.target.value)}
                data-testid="giao-viec-han"
                className="h-9 text-sm"
              />
              <div className="flex flex-wrap gap-1">
                {DEADLINE_CHIPS.map((d) => (
                  <button key={d} type="button" onClick={() => datSauDong('han', d)} className={CHIP}>
                    {d}
                  </button>
                ))}
              </div>
            </div>
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-1">
                <Label className="text-xs font-medium">Ngân sách tối đa</Label>
                <span className="text-[11px] font-semibold text-primary">
                  {formatVnd(Number.isFinite(nganSach) ? nganSach : 0)}
                </span>
              </div>
              <Input
                type="number"
                min={0}
                value={form.sauDong.nganSach}
                onChange={(e) => datSauDong('nganSach', e.target.value)}
                data-testid="giao-viec-ngan-sach"
                className="h-9 text-sm"
              />
              <div className="flex flex-wrap gap-1">
                {BUDGET_CHIPS.map((b) => (
                  <button key={b.value} type="button" onClick={() => datSauDong('nganSach', b.value)} className={CHIP}>
                    {b.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
          {nganSach > 0 ? (
            <div
              className="flex items-center gap-1.5 rounded-md border border-red-500/40 bg-red-500/10 px-2 py-1 text-[11px] font-medium text-red-700 dark:text-red-300"
              data-testid="giao-viec-lan-do"
            >
              <ShieldAlert className="size-3.5" aria-hidden="true" />
              Có ngân sách: việc này thuộc Làn Đỏ, cần chữ DUYỆT của chủ trước khi chi.
            </div>
          ) : null}
          <div className="space-y-1">
            <Label className="text-xs font-medium">Lưu ý bắt buộc (giá bán và thương hiệu)</Label>
            <Input
              value={form.sauDong.rangBuoc}
              onChange={(e) => datSauDong('rangBuoc', e.target.value)}
              data-testid="giao-viec-rang-buoc"
              className="h-9 text-sm"
            />
          </div>
          <div className="space-y-1">
            <Label className="text-xs font-medium">Kết quả bàn giao cần đạt</Label>
            <Input
              value={form.sauDong.xongKhi}
              onChange={(e) => datSauDong('xongKhi', e.target.value)}
              data-testid="giao-viec-xong-khi"
              className="h-9 text-sm"
            />
          </div>
          <div className="space-y-1">
            <Label className="text-xs font-medium">Khoản nào cần hỏi ý kiến bạn trước?</Label>
            <Input
              value={form.sauDong.canDuyet}
              onChange={(e) => datSauDong('canDuyet', e.target.value)}
              data-testid="giao-viec-can-duyet"
              className="h-9 text-sm"
            />
          </div>
        </div>
      ) : null}

      {loi ? (
        <p className="text-xs font-medium text-destructive" role="alert" data-testid="giao-viec-loi">
          {loi}
        </p>
      ) : null}

      <div className="flex items-center justify-end gap-2">
        <Button type="button" variant="outline" size="sm" onClick={onHuy}>
          Huỷ
        </Button>
        <Button type="button" size="sm" disabled={dangGui} onClick={onGiao} data-testid="giao-viec-gui">
          {dangGui ? <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> : null}
          Giao
        </Button>
      </div>
    </div>
  );
}

function kho(): Storage | null {
  try {
    return typeof window !== 'undefined' && typeof window.localStorage?.getItem === 'function'
      ? window.localStorage
      : null;
  } catch {
    return null;
  }
}

function NoiDung({
  mau,
  roster,
  duAn,
  nhanSu,
  onClose,
  onDaGiao,
}: {
  mau: MauGiaoViec;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  nhanSu: readonly NhanSu[];
  onClose: () => void;
  onDaGiao: (dong: string[], ma: string | null, moDoanChat: NutMoDoanChat | null) => void;
}) {
  const [form, datForm] = useState<FormGiaoViec>(() => formBanDau(roster, duAn, kho(), mau));
  const [dangGui, datDangGui] = useState(false);
  const [loi, datLoi] = useState<string | null>(null);

  const giao = async (): Promise<void> => {
    if (dangGui) return;
    const sai = loiForm(form);
    if (sai) {
      datLoi(sai);
      return;
    }
    datLoi(null);
    datDangGui(true);
    try {
      const res = await taoPhieu(thanGiao(form));
      if (!res.ok) {
        datLoi(loiGhi(res.status, res.data.detail, 'Không giao được, thử lại.'));
        return;
      }
      const luu = kho();
      try {
        luu?.setItem(KHOA_NGUOI_NHAN, form.nguoiNhan);
        luu?.setItem(KHOA_DU_AN, form.duAnId === null ? '' : String(form.duAnId));
      } catch {
        // Bộ nhớ đầy hoặc bị chặn: bỏ qua, chỉ mất mặc định lần sau.
      }
      lamMoiV6();
      const kq = res.data;
      const nguoiNhan = nhanSu.find((n) => n.slug === form.nguoiNhan) ?? null;
      const dong = cauSauKhiGiao(kq, form, nguoiNhan);
      const ma = kq.loai === 'phieu' ? kq.phieu.ma : (kq.ma_phieu[0] ?? null);
      onDaGiao(dong, ma, nutMoDoanChat(nguoiNhan));
      onClose();
    } finally {
      datDangGui(false);
    }
  };

  return (
    <GiaoViecForm
      form={form}
      onChange={datForm}
      roster={roster}
      duAn={duAn}
      dangGui={dangGui}
      loi={loi}
      onGiao={() => void giao()}
      onHuy={onClose}
    />
  );
}

export interface GiaoViecDialogProps {
  mau: MauGiaoViec | null;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  nhanSu: readonly NhanSu[];
  renderInlineForSsr?: boolean;
  onClose: () => void;
  onDaGiao: (dong: string[], ma: string | null, moDoanChat: NutMoDoanChat | null) => void;
}

export function GiaoViecDialog({
  mau,
  roster,
  duAn,
  nhanSu,
  renderInlineForSsr = false,
  onClose,
  onDaGiao,
}: GiaoViecDialogProps) {
  return (
    <Credenza
      open={mau !== null}
      onOpenChange={(mo) => {
        if (!mo) onClose();
      }}
      renderInlineForSsr={renderInlineForSsr}
    >
      <CredenzaContent className="sm:max-w-xl" data-testid="giao-viec-dialog">
        <CredenzaHeader>
          <CredenzaTitle>Giao việc mới</CredenzaTitle>
          <CredenzaDescription className="sr-only">
            Nhập tiêu đề, chọn người nhận rồi bấm Giao. Ctrl hoặc ⌘ cùng Enter để giao nhanh.
          </CredenzaDescription>
        </CredenzaHeader>
        <CredenzaBody className="px-4 pb-4">
          {mau !== null ? (
            <NoiDung
              mau={mau}
              roster={roster}
              duAn={duAn}
              nhanSu={nhanSu}
              onClose={onClose}
              onDaGiao={onDaGiao}
            />
          ) : null}
        </CredenzaBody>
      </CredenzaContent>
    </Credenza>
  );
}
