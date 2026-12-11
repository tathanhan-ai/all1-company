// typescript ~5.9 / pixel-office/webview-ui/src/crm/questions/OnboardingWizard.tsx / Initial Brand & Team Picker
/* eslint-disable react-refresh/only-export-components */
import { useState } from 'react';

import { normalizeNfc, postJson } from '../crmApi.js';

export interface IndustryTemplateOption {
  slug: string;
  label: string;
  description: string;
  suggestedModules: string[];
}

export const INDUSTRY_TEMPLATES: readonly IndustryTemplateOption[] = [
  {
    slug: 'an-uong',
    label: 'Ăn uống & Chuỗi F&B (Đề xuất)',
    description: 'Quán cà phê, nhà hàng, bếp giao tận nơi, đặc sản đóng gói',
    suggestedModules: ['sale-cskh', 'facebook-ads', 'san-xuat'],
  },
  {
    slug: 'ban-hang-online',
    label: 'Bán hàng Online & Thương mại điện tử',
    description: 'Shopee, TikTok Shop, Facebook, mỹ phẩm, thời trang, gia dụng',
    suggestedModules: ['sale-cskh', 'tmdt', 'facebook-ads', 'san-xuat'],
  },
  {
    slug: 'dich-vu-dia-phuong',
    label: 'Dịch vụ Địa phương & Cửa hàng',
    description: 'Spa, phòng khám, nha khoa, sửa chữa, showroom khu vực',
    suggestedModules: ['sale-cskh', 'web-seo', 'facebook-ads'],
  },
  {
    slug: 'b2b-dich-vu',
    label: 'Dịch vụ Doanh nghiệp (B2B & Agency)',
    description: 'Tư vấn, thiết kế, giải pháp doanh nghiệp, cung ứng sỉ',
    suggestedModules: ['sale-cskh', 'email-crm', 'web-seo', 'so-lieu'],
  },
  {
    slug: 'giao-duc-chuyen-gia',
    label: 'Giáo dục, Đào tạo & Chuyên gia',
    description: 'Khóa học, trung tâm ngoại ngữ, huấn luyện kỹ năng',
    suggestedModules: ['san-pham-dao-tao', 'sale-cskh', 'san-xuat', 'email-crm'],
  },
  {
    slug: 'phan-mem-ung-dung',
    label: 'Phần mềm, SaaS & Sản phẩm số',
    description: 'Ứng dụng web/mobile, công cụ AI, gói thuê bao tháng',
    suggestedModules: ['tech', 'web-seo', 'sale-cskh', 'so-lieu'],
  },
];

/** Mẫu ngành khớp mã đã lưu của công ty, không khớp thì lấy mẫu đầu danh sách. */
export function mauNganhBanDau(nganh?: string): IndustryTemplateOption {
  return INDUSTRY_TEMPLATES.find((tpl) => tpl.slug === nganh) ?? INDUSTRY_TEMPLATES[0];
}

export interface SurveyFieldSpec {
  field: string;
  question: string;
  placeholder: string;
  presets: string[];
}

export interface SurveyRoundSpec {
  round: number;
  title: string;
  fields: SurveyFieldSpec[];
}

export const BRAND_SURVEY_ROUNDS: readonly SurveyRoundSpec[] = [
  {
    round: 1,
    title: 'Lượt 1: Doanh nghiệp & Kênh bán',
    fields: [
      {
        field: 'brand_name',
        question: 'Thương hiệu tên gì?',
        placeholder: 'VD: Trà Ô Long Mộc',
        presets: [],
      },
      {
        field: 'one_line_pitch',
        question: 'Bán gì trong một câu ngắn gọn?',
        placeholder: 'VD: Trà nguyên lá Cầu Đất giao tận văn phòng trong 2 giờ',
        presets: ['chưa có dữ liệu'],
      },
    ],
  },
  {
    round: 2,
    title: 'Lượt 2: Sản phẩm & Chính sách',
    fields: [
      {
        field: 'main_products',
        question: '1–3 sản phẩm chủ lực và mức giá niêm yết?',
        placeholder: 'VD: Gói 250g 185.000đ; Hộp quà Tết 590.000đ',
        presets: ['chưa có dữ liệu'],
      },
    ],
  },
  {
    round: 3,
    title: 'Lượt 3: Khách hàng & Khác biệt',
    fields: [
      {
        field: 'target_customer',
        question: 'Khách hàng điển hình là ai (độ tuổi, công việc, khu vực)?',
        placeholder: 'VD: Chủ doanh nghiệp & quản lý 28–45 tuổi tại TP.HCM & Hà Nội',
        presets: ['chưa có dữ liệu'],
      },
      {
        field: 'why_choose_us',
        question: 'Vì sao khách chọn bạn thay vì đối thủ?',
        placeholder: 'VD: Nguyên liệu thật có kiểm định, đổi trả 7 ngày không hỏi khó',
        presets: ['chưa có dữ liệu'],
      },
      {
        field: 'competitors',
        question: '2–3 đối thủ khách hay đem ra so sánh?',
        placeholder: 'VD: Các tiệm trà truyền thống hoặc trà túi lọc siêu thị',
        presets: ['chưa có dữ liệu'],
      },
    ],
  },
  {
    round: 4,
    title: 'Lượt 4: Giọng thương hiệu & Điều cấm',
    fields: [
      {
        field: 'taboo_and_rules',
        question: 'Xưng hô thương hiệu & từ ngữ/cam kết tuyệt đối cấm dùng?',
        placeholder: 'VD: Xưng Mình – Bạn; cấm cam kết chữa bệnh hoặc giảm giá tự phát',
        presets: [
          'Xưng Mình - Bạn, cấm hứa thu nhập hoặc cam kết ngoài bảng giá (Đề xuất)',
          'Xưng Em - Anh/Chị, lịch sự chuyên nghiệp, cấm bịa số liệu',
          'chưa có dữ liệu',
        ],
      },
    ],
  },
  {
    round: 5,
    title: 'Lượt 5: Kênh đang có & Ngân sách tháng',
    fields: [
      {
        field: 'channels_and_budget',
        question: 'Các kênh đang vận hành & ngân sách nội dung/quảng cáo mỗi tháng?',
        placeholder: 'VD: Fanpage + Website + Zalo OA · Ngân sách 5.000.000đ/tháng',
        presets: ['Fanpage + TikTok · Ngân sách 0đ (Organic trước) (Đề xuất)', 'chưa có dữ liệu'],
      },
    ],
  },
  {
    round: 6,
    title: 'Lượt 6: Mục tiêu 90 ngày & Giờ báo cáo',
    fields: [
      {
        field: 'goal_90_days',
        question: 'Mục tiêu 90 ngày tới đo bằng con số cụ thể?',
        placeholder: 'VD: 150 đơn thanh toán thật mỗi tháng qua VietQR',
        presets: ['chưa có dữ liệu'],
      },
      {
        field: 'working_preferences',
        question: 'Giờ nhận báo cáo ngày & gói Claude Desktop đang dùng?',
        placeholder: 'VD: Báo cáo 21:00 tối · Gói Claude Max',
        presets: [
          'Báo cáo 21:00 tối · Duyệt mọi khoản chi & bài đăng cuối (Đề xuất)',
          'chưa có dữ liệu',
        ],
      },
    ],
  },
];

export const TEN_MODULE_ROLES: ReadonlyArray<{ slug: string; label: string; dept: string }> = [
  { slug: 'seeding', label: '07. Seeding & Cộng Đồng', dept: 'Chiến lược & Nội dung' },
  { slug: 'san-xuat', label: '08. Sản Xuất Video', dept: 'Hình ảnh & Video' },
  { slug: 'facebook-ads', label: '09. Facebook & TikTok Ads', dept: 'Quảng cáo & Số liệu' },
  { slug: 'google-ads', label: '10. Google Ads & Search', dept: 'Quảng cáo & Số liệu' },
  { slug: 'so-lieu', label: '11. Số Liệu & Kế Toán ROI', dept: 'Quảng cáo & Số liệu' },
  { slug: 'san-pham-dao-tao', label: '12. Sản Phẩm & Đào Tạo', dept: 'Kinh doanh' },
  { slug: 'sale-cskh', label: '13. Sale & CSKH', dept: 'Kinh doanh' },
  { slug: 'tmdt', label: '14. Sàn TMĐT (Shopee/TikTok)', dept: 'Kinh doanh' },
  { slug: 'email-crm', label: '15. Email & Chăm Khách Cũ', dept: 'Kinh doanh' },
  { slug: 'web-seo', label: '16. Web & SEO Địa Phương', dept: 'Kỹ thuật' },
];

export function buildBrandSurveySubmission(input: {
  industryTemplate: string;
  answersByField: Record<string, string>;
  enabledModules: string[];
  approveWiki: boolean;
}) {
  const cleanField = (key: string): string => {
    const raw = normalizeNfc(input.answersByField[key] ?? '').trim();
    return raw.length > 0 ? raw : 'chưa có dữ liệu';
  };
  return {
    industry_template: normalizeNfc(input.industryTemplate || 'dich-vu-dia-phuong').trim(),
    brand_name: cleanField('brand_name'),
    one_line_pitch: cleanField('one_line_pitch'),
    target_customer: cleanField('target_customer'),
    main_products: cleanField('main_products'),
    why_choose_us: cleanField('why_choose_us'),
    competitors: cleanField('competitors'),
    channels_and_budget: cleanField('channels_and_budget'),
    goal_90_days: cleanField('goal_90_days'),
    taboo_and_rules: cleanField('taboo_and_rules'),
    working_preferences: cleanField('working_preferences'),
    enabled_modules: input.enabledModules.map((m) => normalizeNfc(m).trim()).filter(Boolean),
    approve_wiki: input.approveWiki,
  };
}

export interface OnboardingWizardProps {
  onComplete: (ceoCopyCommand?: string) => void;
  onSkip: () => void;
}

export function OnboardingWizard({ onComplete, onSkip }: OnboardingWizardProps) {
  const [stepIdx, setStepIdx] = useState(0); // 0 = industry, 1..6 = rounds, 7 = team confirm
  const [industry, setIndustry] = useState<string>(INDUSTRY_TEMPLATES[0].slug);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [enabledModules, setEnabledModules] = useState<string[]>(
    INDUSTRY_TEMPLATES[0].suggestedModules,
  );
  const [approveWiki, setApproveWiki] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const totalSteps = 8;

  const pickIndustry = (tpl: IndustryTemplateOption) => {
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
    setSubmitting(false);
    if (res.ok) {
      onComplete(res.data.ceo_copy_command);
    }
  };

  const activeRound = stepIdx >= 1 && stepIdx <= 6 ? BRAND_SURVEY_ROUNDS[stepIdx - 1] : null;

  return (
    <div className="crm-modal-backdrop" data-testid="onboarding-wizard-modal">
      <div className="crm-picker-dialog">
        <div className="crm-card-header">
          <div>
            <span className="crm-badge" data-tone="primary">
              Thiết lập Doanh nghiệp AI · Bước {stepIdx + 1}/{totalSteps}
            </span>
            <h3 className="crm-page-title" style={{ marginTop: 8, marginBottom: 0 }}>
              {stepIdx === 0
                ? 'Chọn mô hình kinh doanh để gợi ý đội hình AI chuẩn'
                : activeRound
                  ? activeRound.title
                  : 'Chốt đội hình 6 vai lõi + vai module mở rộng'}
            </h3>
          </div>
          <button type="button" className="crm-btn crm-btn-sm" onClick={onSkip}>
            Để sau
          </button>
        </div>

        {stepIdx === 0 ? (
          <div>
            {INDUSTRY_TEMPLATES.map((tpl, idx) => (
              <button
                key={tpl.slug}
                type="button"
                className="crm-option-row"
                data-selected={industry === tpl.slug ? 'true' : 'false'}
                onClick={() => pickIndustry(tpl)}
              >
                <span className="crm-option-num">{idx + 1}</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600 }}>{tpl.label}</div>
                  <div style={{ fontSize: 12.5, opacity: 0.8 }}>{tpl.description}</div>
                </div>
              </button>
            ))}
          </div>
        ) : null}

        {activeRound ? (
          <div>
            {activeRound.fields.map((f) => (
              <div key={f.field} style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontWeight: 600, marginBottom: 6 }}>
                  {f.question}
                </label>
                {f.presets.length > 0 ? (
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 6 }}>
                    {f.presets.map((preset) => (
                      <button
                        key={preset}
                        type="button"
                        className="crm-btn crm-btn-sm"
                        onClick={() =>
                          setAnswers((prev) => ({ ...prev, [f.field]: normalizeNfc(preset) }))
                        }
                      >
                        {preset}
                      </button>
                    ))}
                  </div>
                ) : null}
                <input
                  type="text"
                  className="crm-input"
                  placeholder={f.placeholder}
                  value={answers[f.field] ?? ''}
                  onChange={(ev) =>
                    setAnswers((prev) => ({
                      ...prev,
                      [f.field]: normalizeNfc(ev.target.value),
                    }))
                  }
                />
              </div>
            ))}
          </div>
        ) : null}

        {stepIdx === 7 ? (
          <div>
            <p className="crm-page-desc">
              6 vai lõi (CEO, Trưởng phòng Chiến lược, Nghiên cứu, Content, Thiết kế Media, Mạng xã
              hội + Kỹ thuật) luôn bật sẵn. Tích chọn các vai module cần bật thêm ngay:
            </p>
            <div className="crm-grid-2">
              {TEN_MODULE_ROLES.map((mod, idx) => {
                const checked = enabledModules.includes(mod.slug);
                return (
                  <button
                    key={mod.slug}
                    type="button"
                    className="crm-option-row"
                    data-selected={checked ? 'true' : 'false'}
                    onClick={() => toggleModule(mod.slug)}
                  >
                    <span className="crm-option-num">{idx + 1}</span>
                    <div>
                      <div style={{ fontWeight: 600 }}>{mod.label}</div>
                      <div style={{ fontSize: 12, opacity: 0.75 }}>{mod.dept}</div>
                    </div>
                  </button>
                );
              })}
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 8 }}>
              <input
                type="checkbox"
                checked={approveWiki}
                onChange={(ev) => setApproveWiki(ev.target.checked)}
              />
              <span>
                Duyệt chính thức trang <code>wiki/ho-so-doanh-nghiep.md</code> sang trạng thái ĐÃ
                DUYỆT (VERIFIED)
              </span>
            </label>
          </div>
        ) : null}

        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            marginTop: 16,
            paddingTop: 12,
            borderTop: '1px solid var(--crm-border)',
          }}
        >
          <button
            type="button"
            className="crm-btn"
            disabled={stepIdx === 0 || submitting}
            onClick={() => setStepIdx((s) => Math.max(0, s - 1))}
          >
            Quay lại
          </button>
          <div style={{ display: 'flex', gap: 8 }}>
            <button type="button" className="crm-btn" onClick={onSkip}>
              Bỏ qua
            </button>
            {stepIdx < totalSteps - 1 ? (
              <button
                type="button"
                className="crm-btn"
                data-variant="primary"
                onClick={() => setStepIdx((s) => s + 1)}
              >
                Tiếp tục
              </button>
            ) : (
              <button
                type="button"
                className="crm-btn"
                data-variant="primary"
                disabled={submitting}
                onClick={() => void handleFinish()}
              >
                {submitting ? 'Đang khởi tạo...' : 'Hoàn tất & Lưu Hồ sơ'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
