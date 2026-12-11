// typescript ~5.9 / src/portal-v2/components/onboarding/OnboardingModalV2.tsx / Unified Credenza Onboarding Wizard
import { normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Checkbox } from '@v2/components/ui/checkbox.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  type CredenzaMode,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import { cn } from '@v2/lib/utils.js';
import { Bot, Check, ListChecks, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';

import {
  BRAND_SURVEY_ROUNDS,
  buildBrandSurveySubmission,
  INDUSTRY_TEMPLATES,
  type IndustryTemplateOption,
  mauNganhBanDau,
  TEN_MODULE_ROLES,
} from '../../../crm/questions/OnboardingWizard.js';
import { fetchInterviewSnapshot } from './interviewApi.js';
import { InterviewChatV2 } from './InterviewChatV2.js';

export interface OnboardingModalV2Props {
  open: boolean;
  onComplete: (ceoCopyCommand?: string) => void;
  onSkip: () => void;
  forceMode?: CredenzaMode;
  renderInlineForSsr?: boolean;
  /** Ngành đã chọn lúc tạo công ty; bước 1 mở sẵn ngành này thay vì ngành đầu danh sách. */
  nganhMacDinh?: string;
}

export function OnboardingModalV2({
  open,
  onComplete,
  onSkip,
  forceMode,
  renderInlineForSsr,
  nganhMacDinh,
}: OnboardingModalV2Props) {
  const [stepIdx, setStepIdx] = useState(0);
  const [industry, setIndustry] = useState<string>(() => mauNganhBanDau(nganhMacDinh).slug);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [enabledModules, setEnabledModules] = useState<string[]>(
    () => mauNganhBanDau(nganhMacDinh).suggestedModules,
  );
  // Chủ chưa tự chọn ngành thì bước 1 bám theo ngành của công ty đang mở (danh sách công ty tải sau).
  const [daTuChonNganh, setDaTuChonNganh] = useState(false);
  useEffect(() => {
    if (daTuChonNganh) return;
    const tpl = mauNganhBanDau(nganhMacDinh);
    setIndustry(tpl.slug);
    setEnabledModules(tpl.suggestedModules);
  }, [nganhMacDinh, daTuChonNganh]);
  const [approveWiki, setApproveWiki] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  // 'chat' = Claude (đoạn chat Trực ban) dẫn phỏng vấn; 'form' = biểu mẫu cố định, dự phòng khi chưa có Trực ban.
  const [mode, setMode] = useState<'chat' | 'form'>('form');
  const [modeChecked, setModeChecked] = useState(false);

  useEffect(() => {
    if (!open || modeChecked) return;
    let cancelled = false;
    void fetchInterviewSnapshot().then((snap) => {
      if (cancelled) return;
      setModeChecked(true);
      if (snap?.ok && (snap.truc_ban.online || snap.tin_nhan.length > 0)) setMode('chat');
    });
    return () => {
      cancelled = true;
    };
  }, [open, modeChecked]);

  const totalSteps = 8;
  const activeRound = stepIdx >= 1 && stepIdx <= 6 ? BRAND_SURVEY_ROUNDS[stepIdx - 1] : null;

  const pickIndustry = (tpl: IndustryTemplateOption) => {
    setDaTuChonNganh(true);
    setIndustry(tpl.slug);
    setEnabledModules(tpl.suggestedModules);
  };

  const toggleModule = (slug: string) => {
    setEnabledModules((prev) =>
      prev.includes(slug) ? prev.filter((item) => item !== slug) : [...prev, slug],
    );
  };

  const handleFinish = async () => {
    setSubmitting(true);
    try {
      const payload = buildBrandSurveySubmission({
        industryTemplate: industry,
        answersByField: answers,
        enabledModules,
        approveWiki,
      });
      const res = await postJson<{ ok?: boolean; ceo_copy_command?: string }>(
        '/api/v4/onboarding/brand-survey',
        payload,
      );
      if (res.ok) {
        onComplete(res.data.ceo_copy_command);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const stepTitle =
    stepIdx === 0
      ? 'Chọn mô hình kinh doanh để gợi ý đội hình AI chuẩn'
      : activeRound
        ? activeRound.title
        : 'Chốt đội hình 6 vai lõi + vai module mở rộng';

  if (mode === 'chat') {
    return (
      <Credenza
        open={open}
        onOpenChange={(nextOpen) => {
          if (!nextOpen) onSkip();
        }}
        forceMode={forceMode}
        renderInlineForSsr={renderInlineForSsr}
      >
        <CredenzaContent className="sm:max-w-3xl">
          <CredenzaHeader>
            <Badge variant="default" className="w-fit gap-1 text-xs">
              <Bot className="size-3" />
              Thiết lập Doanh nghiệp AI · Phỏng vấn cùng Claude
            </Badge>
            <CredenzaTitle className="mt-1.5">Kể cho Claude về doanh nghiệp của bạn</CredenzaTitle>
            <CredenzaDescription>
              Claude hỏi lần lượt 6 chủ đề, cuối mỗi chủ đề gửi bản tóm tắt để bạn bấm duyệt. Bản
              cuối được ghi vào Kho Wiki và dựng đội hình AI.
            </CredenzaDescription>
          </CredenzaHeader>
          <CredenzaBody>
            <InterviewChatV2
              onSwitchToForm={() => setMode('form')}
              onFinished={() => onComplete()}
            />
          </CredenzaBody>
          <CredenzaFooter className="flex-row items-center justify-between gap-2">
            <Button type="button" variant="ghost" size="sm" onClick={() => setMode('form')}>
              <ListChecks className="size-4" />
              Dùng biểu mẫu cố định
            </Button>
            <Button type="button" variant="outline" size="sm" onClick={onSkip}>
              Để sau
            </Button>
          </CredenzaFooter>
        </CredenzaContent>
      </Credenza>
    );
  }

  return (
    <Credenza
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onSkip();
      }}
      forceMode={forceMode}
      renderInlineForSsr={renderInlineForSsr}
    >
      <CredenzaContent className="sm:max-w-2xl">
        <CredenzaHeader>
          <div className="flex items-center justify-between gap-2">
            <Badge variant="default" className="gap-1 text-xs">
              <Sparkles className="size-3" />
              Thiết lập Doanh nghiệp AI · Bước {stepIdx + 1}/{totalSteps}
            </Badge>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-7 gap-1 text-xs"
              onClick={() => setMode('chat')}
            >
              <Bot className="size-3.5" />
              Phỏng vấn cùng Claude
            </Button>
          </div>
          <CredenzaTitle className="mt-1.5">{stepTitle}</CredenzaTitle>
          <CredenzaDescription>
            Hồ sơ này nạp trực tiếp vào Kho 13 Wiki để toàn bộ nhân sự AI bám đúng sự thật thương
            hiệu.
          </CredenzaDescription>
        </CredenzaHeader>

        <CredenzaBody className="space-y-3" data-testid="onboarding-wizard-modal">
          {stepIdx === 0 ? (
            <div className="grid gap-2 sm:grid-cols-2">
              {INDUSTRY_TEMPLATES.map((tpl, idx) => {
                const selected = industry === tpl.slug;
                return (
                  <button
                    key={tpl.slug}
                    type="button"
                    data-nganh={tpl.slug}
                    data-selected={selected ? 'true' : 'false'}
                    onClick={() => pickIndustry(tpl)}
                    className={cn(
                      'flex items-start gap-2.5 rounded-xl border p-3 text-start transition-colors',
                      selected
                        ? 'border-primary bg-primary/8 ring-1 ring-primary/30'
                        : 'bg-card hover:bg-muted/60',
                    )}
                  >
                    <span
                      className={cn(
                        'mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold',
                        selected
                          ? 'bg-primary text-primary-foreground'
                          : 'bg-muted text-muted-foreground',
                      )}
                    >
                      {selected ? <Check className="size-3.5" /> : idx + 1}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="text-sm font-semibold text-foreground">{tpl.label}</div>
                      <div className="mt-0.5 text-xs text-muted-foreground">{tpl.description}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          ) : null}

          {activeRound ? (
            <div className="space-y-4">
              {activeRound.fields.map((f) => (
                <div key={f.field} className="space-y-2">
                  <Label className="text-sm font-semibold">{f.question}</Label>
                  {f.presets.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {f.presets.map((preset) => (
                        <Button
                          key={preset}
                          type="button"
                          variant="outline"
                          size="sm"
                          className="h-auto py-1 text-start text-xs whitespace-normal"
                          onClick={() =>
                            setAnswers((prev) => ({ ...prev, [f.field]: normalizeNfc(preset) }))
                          }
                        >
                          {preset}
                        </Button>
                      ))}
                    </div>
                  ) : null}
                  <Input
                    placeholder={f.placeholder}
                    value={answers[f.field] ?? ''}
                    onChange={(ev) =>
                      setAnswers((prev) => ({
                        ...prev,
                        [f.field]: normalizeNfc(ev.target.value),
                      }))
                    }
                    className="h-10 text-sm"
                  />
                </div>
              ))}
            </div>
          ) : null}

          {stepIdx === 7 ? (
            <div className="space-y-3">
              <p className="text-xs text-muted-foreground">
                6 vai lõi (CEO, Trưởng phòng Chiến lược, Nghiên cứu, Content, Thiết kế Media, Chăm
                sóc MXH + Kỹ thuật) luôn bật sẵn. Tích chọn các vai module cần bật thêm ngay:
              </p>
              <div className="grid gap-2 sm:grid-cols-2">
                {TEN_MODULE_ROLES.map((mod) => {
                  const checked = enabledModules.includes(mod.slug);
                  return (
                    <button
                      key={mod.slug}
                      type="button"
                      onClick={() => toggleModule(mod.slug)}
                      className={cn(
                        'flex items-center gap-2.5 rounded-xl border p-2.5 text-start transition-colors',
                        checked ? 'border-primary bg-primary/8' : 'bg-card hover:bg-muted/50',
                      )}
                    >
                      <div
                        className={cn(
                          'flex size-5 shrink-0 items-center justify-center rounded border',
                          checked
                            ? 'border-primary bg-primary text-primary-foreground'
                            : 'border-muted-foreground/40',
                        )}
                      >
                        {checked ? <Check className="size-3" /> : null}
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-semibold text-foreground">{mod.label}</div>
                        <div className="text-[11px] text-muted-foreground">{mod.dept}</div>
                      </div>
                    </button>
                  );
                })}
              </div>

              <label className="flex cursor-pointer items-center gap-2.5 rounded-lg border bg-muted/30 p-3 text-xs">
                <Checkbox
                  checked={approveWiki}
                  onCheckedChange={(v) => setApproveWiki(v === true)}
                />
                <span>
                  Duyệt chính thức trang <code>wiki/ho-so-doanh-nghiep.md</code> sang trạng thái{' '}
                  <strong>VERIFIED</strong>
                </span>
              </label>
            </div>
          ) : null}
        </CredenzaBody>

        <CredenzaFooter className="flex-row items-center justify-between gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="min-h-9"
            disabled={stepIdx === 0 || submitting}
            onClick={() => setStepIdx((s) => Math.max(0, s - 1))}
          >
            Quay lại
          </Button>
          <div className="flex items-center gap-2">
            <Button type="button" variant="ghost" size="sm" className="min-h-9" onClick={onSkip}>
              Để sau
            </Button>
            {stepIdx < totalSteps - 1 ? (
              <Button
                type="button"
                size="sm"
                className="min-h-9"
                onClick={() => setStepIdx((s) => s + 1)}
              >
                Tiếp tục
              </Button>
            ) : (
              <Button
                type="button"
                size="sm"
                className="min-h-9"
                disabled={submitting}
                onClick={() => void handleFinish()}
              >
                {submitting ? 'Đang khởi tạo...' : 'Hoàn tất & Lưu Hồ sơ'}
              </Button>
            )}
          </div>
        </CredenzaFooter>
      </CredenzaContent>
    </Credenza>
  );
}
