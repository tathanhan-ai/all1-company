// ⭐ KỊCH BẢN HÌNH (data) cho 1 video giải thích / mẹo / bản tin / cách làm.
// Mỗi video CHỈ sửa file này (hình) + SEGMENTS trong scripts/gen_voice.py (lời đọc).
// id + THỨ TỰ phải KHỚP nhau. Không viết lại JSX từng cảnh.
import type { Expr, CPose } from "../cast";

export type CharKey = "cartoon" | "aibot" | "marketer" | "support" | "customer";
export type Tone = "white" | "amber" | "teal";

export type Beat =
  // hero = cảnh mở (id "hook"): 3s đầu là tấm tiêu đề to (cũng là thumbnail frame 0), sau đó thu nhỏ + bật 3 chip
  | { id: string; kind: "hero"; tag: string; titleLines: { t: string; c: Tone; size: number }[]; sub?: string; chips: string[] }
  // point = khối nội dung: tag + title trên, 2-3 chip TỰ trải đều theo độ dài cảnh, nhân vật dưới
  | { id: string; kind: "point"; tag?: string; title: string; sub?: string; chips: string[]; char?: { who: CharKey; pose?: CPose; expr?: Expr }; bot?: Expr; side?: { who: CharKey; expr?: Expr } }
  // cta = cảnh chốt (id "cta")
  | { id: string; kind: "cta"; topA: string; topB: string; btn: string; label: string; sub: string };

// Nhãn thanh trên cùng + màu nhấn chủ đạo (amber = vàng, teal = xanh ngọc).
export const META = {
  label: "MẸO HAY",
  accent: "amber" as "amber" | "teal",
};

// ===== DEMO — thay toàn bộ bằng kịch bản thật =====
export const SCRIPT: Beat[] = [
  {
    id: "hook", kind: "hero", tag: "MẸO HAY",
    titleLines: [
      { t: "Việc to cỡ nào", c: "white", size: 92 },
      { t: "cũng chia được 15 phút", c: "amber", size: 84 },
    ],
    sub: "Cách bắt đầu khi đang ngại",
    chips: ["Chia nhỏ tới mức làm được ngay", "Mỗi bước có một kết quả nhìn thấy", "Xong bước nào gạch bước đó"],
  },
  {
    id: "p1", kind: "point", tag: "Bước 1",
    title: "Viết ra việc đầu tiên làm được trong 15 phút",
    chips: ["Không phải \"làm báo cáo\" mà là \"mở file, gõ 3 ý chính\"", "Nhỏ tới mức không có lý do để hoãn"],
    char: { who: "cartoon", pose: "think", expr: "thinking" }, bot: "thinking",
  },
  {
    id: "p2", kind: "point", tag: "Bước 2",
    title: "Hẹn giờ, làm xong rồi mới nghĩ bước tiếp",
    chips: ["Đồng hồ chạy thì não thôi cò kè", "Xong một bước là có đà cho bước sau"],
    char: { who: "marketer", pose: "talk", expr: "determined" }, bot: "happy",
  },
  {
    id: "cta", kind: "cta",
    topA: "Mỗi ngày một mẹo nhỏ",
    topB: "làm việc nhẹ đầu hơn",
    btn: "Theo dõi ngay",
    label: "MẸO HAY",
    sub: "Mẹo mới mỗi ngày",
  },
];
