// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/NewIssueDialog.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/GiaoViecDialog.tsx / Hộp Giao việc: một ô nhập như tin nhắn, chip có mặc định, tuỳ chọn thu gọn
import { formatVnd } from '@v2/api/portalApi.js';
import { Button } from '@v2/components/ui/button.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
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
import { ChevronRight, Clapperboard, Flame, Lightbulb, Loader2, ShieldAlert, Sparkles } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';

import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { type DuAn, loiGhi, type NhanSu, taoPhieu } from '../../api/phieuApi.js';
import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { NHAN_TRANG_THAI } from '../phieu/trangThai.js';
import { ChonVideo } from '../thu-vien/ChonVideo.js';
import {
  chonBanDau,
  coVideo,
  layThuVien,
  loiChon,
  THU_VIEN_RONG,
  type ThuVien,
} from '../thu-vien/thuVienApi.js';
import {
  cauGoiY,
  cauSauKhiGiao,
  coTheGiao,
  datHan,
  datHoiLai,
  datNoiDung,
  dienMau,
  formBanDau,
  type FormGiaoViec,
  HAN_CHON,
  type HanChon,
  KHOA_DU_AN,
  KHOA_NGUOI_NHAN,
  loiForm,
  luuNhap,
  type MauGiaoViec,
  type NutMoDoanChat,
  nutMoDoanChat,
  thanGiao,
  tomTatTuyChon,
} from './giaoViec.js';
import { BUDGET_CHIPS, DEADLINE_CHIPS, GOAL_TEMPLATES, MAU_CAU } from './mauMucTieu.js';

const KHONG_DU_AN = 'khong';
const CHIP_NHO =
  'rounded-md border bg-background px-2 py-0.5 text-sm text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground';
/** Chip thuộc tính hàng dưới ô nhập: cao 36 px, bo tròn, chữ 14 px. */
const CHIP =
  'h-9 rounded-full border-input bg-background px-3.5 text-sm shadow-none hover:bg-accent/60 dark:bg-input/20';
const O_TRONG = /\[[^\]\n]*\]/u;

function phimGiao(): string {
  return typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl';
}

export interface GiaoViecFormProps {
  form: FormGiaoViec;
  onChange: (f: FormGiaoViec) => void;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  dangGui: boolean;
  loi: string | null;
  /** Thư viện nhân vật, sản phẩm; null khi chưa đọc được. */
  thuVien?: ThuVien | null;
  onGiao: () => void;
  onHuy: () => void;
}

export function GiaoViecForm({
  form,
  onChange,
  roster,
  duAn,
  dangGui,
  loi,
  thuVien = null,
  onGiao,
  onHuy,
}: GiaoViecFormProps) {
  const idNhap = useId();
  const idTuyChon = useId();
  const oNhap = useRef<HTMLTextAreaElement>(null);
  const laCeo = form.nguoiNhan === 'ceo';
  const sauDong = laCeo && form.sauDongMo;
  const datSauDong = (k: keyof FormGiaoViec['sauDong'], v: string) =>
    onChange({ ...form, sauDong: { ...form.sauDong, [k]: v } });
  const nganSach = Number(form.sauDong.nganSach);
  const loiVideo = form.video && thuVien ? loiChon(form.video, thuVien) : '';
  const duocGiao = coTheGiao(form) && !dangGui && loiVideo === '';
  const batVideo = () => onChange({ ...form, video: form.video ? null : chonBanDau(thuVien) });
  const goiY = cauGoiY(form.noiDung, form.han !== 'khong_gap' || sauDong);
  const tomTat = tomTatTuyChon(form, duAn);
  const vaiBat = roster.filter((r) => r.active);
  const tenNguoiNhan = vaiBat.find((r) => r.slug === form.nguoiNhan)?.display_name;

  const dungMau = (cau: string) => {
    const moi = dienMau(form.noiDung, cau);
    onChange(datNoiDung(form, moi));
    // Chọn sẵn chỗ trống đầu tiên của câu mẫu để chủ gõ đè ngay.
    const dau = moi.length - cau.length;
    const o = O_TRONG.exec(cau);
    setTimeout(() => {
      const el = oNhap.current;
      if (!el) return;
      el.focus();
      if (o) el.setSelectionRange(dau + o.index, dau + o.index + o[0].length);
    }, 0);
  };

  return (
    <div
      className="space-y-4"
      onKeyDown={(e) => {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
          e.preventDefault();
          if (duocGiao) onGiao();
        }
      }}
    >
      <div className="space-y-2">
        <label htmlFor={idNhap} className="block text-[15px] font-medium text-foreground">
          Anh/chị cần đội AI làm gì?
        </label>
        <Textarea
          id={idNhap}
          ref={oNhap}
          value={form.noiDung}
          onChange={(e) => onChange(datNoiDung(form, e.target.value))}
          placeholder="Ví dụ: Làm 3 video về nỗi đau khách để ra đơn, đăng Reels, xong trước thứ 6"
          autoFocus
          rows={3}
          data-testid="giao-viec-noi-dung"
          className="max-h-72 min-h-28 resize-none rounded-xl px-3.5 py-3 text-[15px] leading-relaxed md:text-[15px]"
        />
        {goiY ? (
          <p className="flex items-start gap-1.5 text-sm text-muted-foreground" data-testid="giao-viec-goi-y">
            <Lightbulb className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
            <span>{goiY}</span>
          </p>
        ) : null}
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <span className="mr-0.5 text-sm text-muted-foreground">Gợi ý:</span>
        {MAU_CAU.map((m, i) => (
          <button
            key={m.nhan}
            type="button"
            onClick={() => dungMau(m.cau)}
            data-testid={`giao-viec-mau-${i}`}
            className="rounded-full border border-dashed px-3 py-1 text-sm text-foreground/80 transition-colors hover:border-primary/50 hover:bg-primary/8 hover:text-foreground"
          >
            {m.nhan}
          </button>
        ))}
      </div>

      <div className="space-y-3 border-t pt-4">
        <div className="flex flex-wrap items-center gap-2">
          <Select value={form.nguoiNhan} onValueChange={(v) => onChange({ ...form, nguoiNhan: v })}>
            <SelectTrigger className={CHIP} aria-label="Giao cho" data-testid="giao-viec-nguoi-nhan">
              <span className="text-muted-foreground">Giao cho</span>
              <SelectValue placeholder="Chọn người">
                <span className="font-medium">{tenNguoiNhan ?? 'Chọn người'}</span>
              </SelectValue>
            </SelectTrigger>
            <SelectContent>
              {vaiBat.map((r) => (
                <SelectItem key={r.slug} value={r.slug}>
                  {r.display_name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={form.han} onValueChange={(v) => onChange(datHan(form, v as HanChon, new Date()))}>
            <SelectTrigger className={CHIP} aria-label="Hạn" data-testid="giao-viec-han">
              <span className="text-muted-foreground">Hạn</span>
              <SelectValue>
                <span className="font-medium">{HAN_CHON.find((h) => h.value === form.han)?.nhan}</span>
              </SelectValue>
            </SelectTrigger>
            <SelectContent>
              {HAN_CHON.map((h) => (
                <SelectItem key={h.value} value={h.value}>
                  {h.nhan}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <button
            type="button"
            aria-pressed={form.gap}
            onClick={() => onChange({ ...form, gap: !form.gap })}
            data-testid="giao-viec-gap"
            className={cn(
              'inline-flex h-9 items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50',
              form.gap
                ? 'border-red-500/50 bg-red-500/10 font-medium text-red-700 dark:text-red-300'
                : 'border-input bg-background text-muted-foreground hover:bg-accent/60 hover:text-foreground dark:bg-input/20',
            )}
          >
            <Flame className="size-3.5" aria-hidden="true" />
            Gấp
          </button>

          <button
            type="button"
            aria-pressed={form.video !== null}
            onClick={batVideo}
            data-testid="giao-viec-video"
            className={cn(
              'inline-flex h-9 items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50',
              form.video
                ? 'border-primary bg-primary/10 font-medium text-foreground'
                : 'border-input bg-background text-muted-foreground hover:bg-accent/60 hover:text-foreground dark:bg-input/20',
            )}
          >
            <Clapperboard className="size-3.5" aria-hidden="true" />
            Video AI
          </button>
        </div>

        {form.video ? (
          <div className="space-y-3 rounded-xl border bg-muted/25 p-3.5" data-testid="giao-viec-chon-video">
            <ChonVideo
              thuVien={thuVien ?? THU_VIEN_RONG}
              giaTri={form.video}
              onChange={(video) => onChange({ ...form, video })}
            />
            <p className="text-sm text-muted-foreground">
              Làm bằng Google Flow, tốn tín dụng. Đội gửi dự toán và chỉ chạy khi anh/chị duyệt.
            </p>
          </div>
        ) : coVideo(form.noiDung) ? (
          <p className="text-sm text-muted-foreground">
            Việc này có video?{' '}
            <button
              type="button"
              onClick={batVideo}
              data-testid="giao-viec-moi-video"
              className="font-medium text-primary hover:underline"
            >
              Chọn nhân vật, sản phẩm
            </button>
          </p>
        ) : null}

        {laCeo && !sauDong ? (
          <label className="flex cursor-pointer items-start gap-2.5">
            <Checkbox
              checked={form.hoiLai}
              onCheckedChange={(v) => onChange(datHoiLai(form, v === true))}
              data-testid="giao-viec-hoi-lai"
              className="mt-0.5 rounded-[5px]"
            />
            <span className="space-y-0.5">
              <span className="block text-sm font-medium text-foreground">CEO hỏi lại cho rõ trước khi làm</span>
              <span className="block text-sm text-muted-foreground">
                CEO gửi anh/chị 1–3 câu hỏi có sẵn lựa chọn rồi mới chia việc.
              </span>
            </span>
          </label>
        ) : null}

        <div>
          <button
            type="button"
            aria-expanded={form.tuyChonMo}
            aria-controls={idTuyChon}
            onClick={() => onChange({ ...form, tuyChonMo: !form.tuyChonMo })}
            data-testid="giao-viec-tuy-chon"
            className="group inline-flex max-w-full items-center gap-1.5 rounded-md py-1 text-sm text-muted-foreground transition-colors hover:text-foreground"
          >
            <ChevronRight
              className={cn('size-4 shrink-0 transition-transform', form.tuyChonMo && 'rotate-90')}
              aria-hidden="true"
            />
            <span className="font-medium text-foreground/85 group-hover:text-foreground">Thêm tuỳ chọn</span>
            {form.tuyChonMo ? null : tomTat.length > 0 ? (
              <span className="truncate text-primary">· {tomTat.join(' · ')}</span>
            ) : (
              <span className="truncate">(dự án, chờ xếp, ngân sách…)</span>
            )}
          </button>

          {form.tuyChonMo ? (
            <div id={idTuyChon} className="mt-2.5 space-y-3.5 rounded-xl border bg-muted/25 p-3.5">
              <div className="flex flex-wrap items-center gap-2">
                <Select
                  value={form.duAnId === null ? KHONG_DU_AN : String(form.duAnId)}
                  onValueChange={(v) => onChange({ ...form, duAnId: v === KHONG_DU_AN ? null : Number(v) })}
                >
                  <SelectTrigger className="h-9 bg-background text-sm" aria-label="Dự án" data-testid="giao-viec-du-an">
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

                <div
                  className="inline-flex rounded-md border bg-background p-0.5"
                  role="group"
                  aria-label="Trạng thái"
                  data-testid="giao-viec-trang-thai"
                >
                  {(['todo', 'backlog'] as const).map((t) => (
                    <button
                      key={t}
                      type="button"
                      aria-pressed={form.trangThai === t}
                      onClick={() => onChange({ ...form, trangThai: t })}
                      className={cn(
                        'rounded px-2.5 py-1 text-sm transition-colors',
                        form.trangThai === t
                          ? 'bg-accent font-medium text-foreground'
                          : 'text-muted-foreground hover:text-foreground',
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
                  className="text-sm font-medium text-primary hover:underline"
                >
                  {form.sauDongMo ? 'Giao việc thường' : 'Giao mục tiêu 6 dòng: CEO tự chia việc'}
                </button>
              ) : null}

              {sauDong ? (
                <div className="space-y-3.5">
                  <div className="space-y-2">
                    <div className="flex items-center gap-1.5 text-sm font-medium text-foreground">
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
                              ...datNoiDung(form, tpl.mucTieu),
                              sauDong: {
                                han: tpl.han,
                                nganSach: tpl.nganSach,
                                rangBuoc: tpl.rangBuoc,
                                xongKhi: tpl.xongKhi,
                                canDuyet: tpl.canDuyet,
                              },
                            })
                          }
                          className="rounded-full border bg-background px-3 py-1 text-sm font-medium text-foreground transition-colors hover:border-primary/50 hover:bg-primary/8"
                        >
                          + {tpl.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label className="text-sm font-medium">Thời hạn mong muốn</Label>
                      <Input
                        value={form.sauDong.han}
                        onChange={(e) => datSauDong('han', e.target.value)}
                        data-testid="giao-viec-sau-dong-han"
                        className="h-9 bg-background text-sm"
                      />
                      <div className="flex flex-wrap gap-1">
                        {DEADLINE_CHIPS.map((d) => (
                          <button key={d} type="button" onClick={() => datSauDong('han', d)} className={CHIP_NHO}>
                            {d}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between gap-1">
                        <Label className="text-sm font-medium">Ngân sách tối đa</Label>
                        <span className="text-sm font-semibold text-primary">
                          {formatVnd(Number.isFinite(nganSach) ? nganSach : 0)}
                        </span>
                      </div>
                      <Input
                        type="number"
                        min={0}
                        value={form.sauDong.nganSach}
                        onChange={(e) => datSauDong('nganSach', e.target.value)}
                        data-testid="giao-viec-ngan-sach"
                        className="h-9 bg-background text-sm"
                      />
                      <div className="flex flex-wrap gap-1">
                        {BUDGET_CHIPS.map((b) => (
                          <button
                            key={b.value}
                            type="button"
                            onClick={() => datSauDong('nganSach', b.value)}
                            className={CHIP_NHO}
                          >
                            {b.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                  {nganSach > 0 ? (
                    <div
                      className="flex items-center gap-1.5 rounded-md border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-sm font-medium text-red-700 dark:text-red-300"
                      data-testid="giao-viec-lan-do"
                    >
                      <ShieldAlert className="size-4 shrink-0" aria-hidden="true" />
                      Có ngân sách: việc này thuộc Làn Đỏ, cần chữ DUYỆT của chủ trước khi chi.
                    </div>
                  ) : null}
                  <div className="space-y-1.5">
                    <Label className="text-sm font-medium">Lưu ý bắt buộc (giá bán và thương hiệu)</Label>
                    <Input
                      value={form.sauDong.rangBuoc}
                      onChange={(e) => datSauDong('rangBuoc', e.target.value)}
                      data-testid="giao-viec-rang-buoc"
                      className="h-9 bg-background text-sm"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label className="text-sm font-medium">Kết quả bàn giao cần đạt</Label>
                    <Input
                      value={form.sauDong.xongKhi}
                      onChange={(e) => datSauDong('xongKhi', e.target.value)}
                      data-testid="giao-viec-xong-khi"
                      className="h-9 bg-background text-sm"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label className="text-sm font-medium">Khoản nào cần hỏi ý kiến anh/chị trước?</Label>
                    <Input
                      value={form.sauDong.canDuyet}
                      onChange={(e) => datSauDong('canDuyet', e.target.value)}
                      data-testid="giao-viec-can-duyet"
                      className="h-9 bg-background text-sm"
                    />
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>

      {loi ? (
        <p className="text-sm font-medium text-destructive" role="alert" data-testid="giao-viec-loi">
          {loi}
        </p>
      ) : null}

      <div className="flex items-center justify-end gap-2 pt-1">
        <Button type="button" variant="ghost" onClick={onHuy}>
          Huỷ
        </Button>
        <Button type="button" disabled={!duocGiao} onClick={onGiao} data-testid="giao-viec-gui" className="min-w-28">
          {dangGui ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : null}
          Giao
          <kbd className="ml-0.5 hidden rounded border border-primary-foreground/30 px-1.5 font-sans text-sm leading-5 font-normal opacity-80 sm:inline">
            {phimGiao()} ↵
          </kbd>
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

function phien(): Storage | null {
  try {
    return typeof window !== 'undefined' && typeof window.sessionStorage?.getItem === 'function'
      ? window.sessionStorage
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
  const [form, datForm] = useState<FormGiaoViec>(() => formBanDau(roster, duAn, kho(), mau, phien()));
  const [dangGui, datDangGui] = useState(false);
  const [loi, datLoi] = useState<string | null>(null);
  const thuVienKq = useV6('thu-vien', layThuVien, 30_000);

  // Bản nháp: đóng hộp rồi mở lại vẫn còn chữ đang gõ.
  useEffect(() => {
    luuNhap(phien(), form.noiDung);
  }, [form.noiDung]);

  const giao = async (): Promise<void> => {
    if (dangGui || !coTheGiao(form)) return;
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
      luuNhap(phien(), '');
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
      onChange={(f) => {
        datForm(f);
        datLoi(null); // lời báo cũ tự xoá khi chủ sửa
      }}
      roster={roster}
      duAn={duAn}
      dangGui={dangGui}
      loi={loi}
      thuVien={thuVienKq?.trang === 'co' ? thuVienKq.data : null}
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
          <CredenzaTitle>Giao việc</CredenzaTitle>
          <CredenzaDescription className="sr-only">
            Gõ việc cần làm như một tin nhắn: dòng đầu thành tên việc. Ctrl hoặc ⌘ cùng Enter để giao nhanh.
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
