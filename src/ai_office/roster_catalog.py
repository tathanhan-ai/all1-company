"""
Canonical 16-Role Modular Roster Catalog & Visual Profiles (`ai_office.roster_catalog`)
======================================================================================
Defines the 16 canonical roles (6 core + 10 module) for `modular_v5` workspaces,
backward-compatible alias mapping for `legacy_9_elite` (`NINE_ELITE_STAFF`), and
deterministic non-colliding visual profile + seat allocation for custom #17+ roles.
"""

from __future__ import annotations

import hashlib
from typing import Any

from .text_vn import nfc, slugify_vn

BASE_WORKSPACE_TOOLS: tuple[str, ...] = ("Read", "Write", "Edit", "Glob", "Grep")

# Vai có bộ não cố định do Engine quyết (chủ chốt ngày 2026-12-07: vai Sản xuất video luôn dùng opus).
# `upgrade-company` ghi đè dòng `model:` của công ty cho các vai này thay vì giữ giá trị công ty đã chọn.
FIXED_MODEL_ROLES: dict[str, str] = {"san-xuat": "opus"}
WEB_RESEARCH_TOOLS: tuple[str, ...] = ("WebSearch", "WebFetch")
VIDEO_EXEC_TOOLS: tuple[str, ...] = ("Bash",)

MODULAR_SEAT_POOL: tuple[str, ...] = (
    "seat-module-10",
    "seat-module-11",
    "seat-module-12",
    "seat-module-13",
    "seat-module-14",
    "seat-module-15",
    "seat-module-16",
)

BUNDLED_CHARACTER_GLBS: tuple[str, ...] = (
    "character-male-d.glb",
    "character-male-e.glb",
    "character-female-c.glb",
    "character-female-b.glb",
    "character-male-f.glb",
    "character-female-d.glb",
    "character-female-f.glb",
    "character-male-a.glb",
    "character-female-e.glb",
)

CUSTOM_GLB_POOL: tuple[str, ...] = (
    "character-female-d.glb",
    "character-male-f.glb",
    "character-female-f.glb",
    "character-male-e.glb",
    "character-female-b.glb",
    "character-male-a.glb",
    "character-female-c.glb",
    "character-female-e.glb",
    "character-male-d.glb",
)

CUSTOM_TINT_PALETTE: tuple[int, ...] = (
    0x8B5CF6,
    0x0D9488,
    0xF43F5E,
    0x6366F1,
    0x65A30D,
    0xEA580C,
    0x0EA5E9,
    0xD946EF,
    0xCA8A04,
    0x22C55E,
    0xFB7185,
    0x4F46E5,
)

VALID_MEMORY_DEPARTMENTS: frozenset[str] = frozenset(
    {
        "global",
        "executive",
        "research",
        "marketing",
        "content",
        "creative",
        "ads",
        "offer",
        "sales",
        "finance",
        "tech",
        "qa",
        "analytics",
        "strategy",
        "ops",
    }
)

DEPARTMENT_NAME_TO_SLUG: dict[str, str] = {
    "Ban Điều Hành": "executive",
    "Chiến lược & Nội dung": "content",
    "Hình ảnh & Video": "creative",
    "Quảng cáo & Số liệu": "ads",
    "Kinh doanh": "sales",
    "Kỹ thuật": "tech",
    "Khối Tăng Trưởng": "marketing",
    "Khối Doanh Thu": "sales",
    "Khối Vận Hành & Tech": "ops",
}

CANONICAL_ROLE_DEPARTMENT_KEYS: dict[str, str] = {
    "ceo": "executive",
    "leader": "marketing",
    "nghien-cuu": "research",
    "content": "content",
    "media": "creative",
    "social": "content",
    "seeding": "content",
    "facebook-ads": "ads",
    "tiktok-ads": "ads",
    "google-ads": "ads",
    "san-pham-dao-tao": "offer",
    "sale-cskh": "sales",
    "so-lieu": "finance",
    "tech": "tech",
    "web-seo": "tech",
    "san-xuat": "creative",
    "dang-bai": "content",
}

_DEPARTMENT_SLUG_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("dieu-hanh", "ceo", "executive"), "executive"),
    (("nghien-cuu", "thi-truong", "research"), "research"),
    (("quang-cao", "ads"), "ads"),
    (("tai-chinh", "ke-toan", "so-lieu", "roi", "finance"), "finance"),
    (("san-pham", "dao-tao", "offer"), "offer"),
    (("kinh-doanh", "chot-sale", "cskh", "ban-hang", "doanh-thu", "sale"), "sales"),
    (("hinh-anh", "video", "thiet-ke", "media", "san-xuat", "creative"), "creative"),
    (("ky-thuat", "web", "seo", "he-thong", "tech"), "tech"),
    (("noi-dung", "kich-ban", "mang-xa-hoi", "seeding", "cong-dong", "content"), "content"),
    (("chien-luoc", "tang-truong", "marketing"), "marketing"),
)


def department_slug_for_name(department_name: str) -> str:
    """Map a Vietnamese or ASCII department display name to a valid `OfficeMemoryStore` department key."""
    clean = nfc(department_name).strip()
    if clean in DEPARTMENT_NAME_TO_SLUG:
        return DEPARTMENT_NAME_TO_SLUG[clean]
    slug = slugify_vn(clean)
    if slug in VALID_MEMORY_DEPARTMENTS:
        return slug
    for keywords, mapped in _DEPARTMENT_SLUG_KEYWORDS:
        if any(kw in slug for kw in keywords):
            return mapped
    return "ops"


def _make_role(
    *,
    role_id: int,
    slug: str,
    legacy_alias: str | None,
    display_name: str,
    short_name: str,
    tier: str,
    department_name: str,
    is_department_head: bool,
    default_model: str,
    default_reviewer: str,
    extra_tools: tuple[str, ...] = (),
    default_skills: tuple[str, ...],
    avatar_2d_id: int,
    glb_file: str,
    outfit_tint_hex: int | None,
    accessory_preset: str,
    accent_color: str,
    seat_uid: str,
) -> dict[str, Any]:
    return {
        "id": role_id,
        "slug": slug,
        "legacy_alias": legacy_alias,
        "display_name": nfc(display_name),
        "short_name": nfc(short_name),
        "tier": tier,
        "department_name": nfc(department_name),
        "is_department_head": is_department_head,
        "default_model": default_model,
        "default_reviewer": default_reviewer,
        "allowed_tools": [*BASE_WORKSPACE_TOOLS, *extra_tools],
        "default_skills": list(default_skills),
        "visual_profile": {
            "avatar_2d_id": avatar_2d_id,
            "glb_file": glb_file,
            "outfit_tint_hex": outfit_tint_hex,
            "accessory_preset": accessory_preset,
            "accent_color": accent_color,
            "seat_uid": seat_uid,
        },
    }


SIXTEEN_CANONICAL_ROLES: tuple[dict[str, Any], ...] = (
    _make_role(
        role_id=1,
        slug="ceo",
        legacy_alias="chief-of-staff",
        display_name="01. CEO / Trợ Lý Điều Hành",
        short_name="CEO / Điều Hành",
        tier="core",
        department_name="Ban Điều Hành",
        is_department_head=True,
        default_model="opus",
        default_reviewer="ceo",
        default_skills=(
            "lap-ke-hoach-muc-tieu",
            "dieu-phoi-bang-viec",
            "bao-cao-dieu-hanh",
            "mo-doan-chat",
            "truc-ban",
            "lam-theo-lenh-chu",
            "phong-van-web",
            "phoi-hop-doi",
            "quan-tri-doi",
            "chon-va-cham-mo-hinh",
            "phong-van-thuong-hieu",
            "de-xuat-doi-hinh",
            "dua-doi-vao-viec",
            "vong-doi-skill",
            "dong-bo-notion",
            "xuat-tai-lieu",
            "tim-skill-bo-sung",
        ),
        avatar_2d_id=0,
        glb_file="character-male-d.glb",
        outfit_tint_hex=None,
        accessory_preset="ceo-lead",
        accent_color="#eab308",
        seat_uid="seat-staff-01",
    ),
    _make_role(
        role_id=2,
        slug="leader",
        legacy_alias=None,
        display_name="02. Trưởng Phòng Chiến Lược",
        short_name="Trưởng Phòng Chiến Lược",
        tier="core",
        department_name="Chiến lược & Nội dung",
        is_department_head=True,
        default_model="opus",
        default_reviewer="ceo",
        default_skills=(
            "chien-luoc-thuong-hieu",
            "ke-hoach-chien-dich",
            "cong-kiem-duyet",
            "doc-pheu-kpi",
            "tuyen-noi-dung",
            "xu-ly-khung-hoang",
            "xay-kenh-tu-so-0",
            "pheu-va-tu-khoa",
            "nhan-rong",
        ),
        avatar_2d_id=9,
        glb_file="character-female-d.glb",
        outfit_tint_hex=0xA855F7,
        accessory_preset="leader-strategist",
        accent_color="#a855f7",
        seat_uid="seat-module-10",
    ),
    _make_role(
        role_id=3,
        slug="nghien-cuu",
        legacy_alias="market-researcher",
        display_name="03. Nghiên Cứu Thị Trường",
        short_name="Nghiên Cứu",
        tier="core",
        department_name="Chiến lược & Nội dung",
        is_department_head=False,
        default_model="opus",
        default_reviewer="leader",
        extra_tools=WEB_RESEARCH_TOOLS,
        default_skills=("quet-noi-dau", "ho-so-doi-thu", "chan-dung-khach-hang", "quet-xu-huong"),
        avatar_2d_id=1,
        glb_file="character-male-e.glb",
        outfit_tint_hex=None,
        accessory_preset="researcher",
        accent_color="#3b82f6",
        seat_uid="seat-staff-02",
    ),
    _make_role(
        role_id=4,
        slug="content",
        legacy_alias="content-studio-writer",
        display_name="04. Content & Kịch Bản",
        short_name="Content & Kịch Bản",
        tier="core",
        department_name="Chiến lược & Nội dung",
        is_department_head=False,
        default_model="sonnet",
        default_reviewer="leader",
        default_skills=(
            "kich-ban-video-ngan",
            "bai-dang-mang-xa-hoi",
            "ngan-hang-hook",
            "tai-che-noi-dung",
            "bien-tap-giong-that",
        ),
        avatar_2d_id=2,
        glb_file="character-female-c.glb",
        outfit_tint_hex=None,
        accessory_preset="content-writer",
        accent_color="#e57c66",
        seat_uid="seat-staff-03",
    ),
    _make_role(
        role_id=5,
        slug="media",
        legacy_alias="creative-media-producer",
        display_name="05. Thiết Kế & Media",
        short_name="Thiết Kế & Media",
        tier="core",
        department_name="Hình ảnh & Video",
        is_department_head=True,
        default_model="sonnet",
        default_reviewer="leader",
        default_skills=(
            "bo-nhan-dien-thuong-hieu",
            "video-mot-khung-hinh",
            "bang-canh-flow",
            "anh-bai-dang-banner",
            "ban-giao-all1",
        ),
        avatar_2d_id=3,
        glb_file="character-female-b.glb",
        outfit_tint_hex=None,
        accessory_preset="media-designer",
        accent_color="#c84b6b",
        seat_uid="seat-staff-04",
    ),
    _make_role(
        role_id=6,
        slug="social",
        legacy_alias=None,
        display_name="06. Chăm Sóc Mạng Xã Hội",
        short_name="Mạng Xã Hội",
        tier="core",
        department_name="Chiến lược & Nội dung",
        is_department_head=False,
        default_model="haiku",
        default_reviewer="leader",
        default_skills=(
            "goi-dang-da-kenh",
            "lich-noi-dung-tuan",
            "phan-loai-binh-luan",
            "bao-cao-kenh",
            "thiet-lap-kenh",
            "ban-giao-all1",
            "thu-so-lieu-fanpage",
        ),
        avatar_2d_id=10,
        glb_file="character-male-f.glb",
        outfit_tint_hex=0x14B8A6,
        accessory_preset="social-channel",
        accent_color="#14b8a6",
        seat_uid="seat-module-11",
    ),
    _make_role(
        role_id=7,
        slug="seeding",
        legacy_alias=None,
        display_name="07. Seeding & Cộng Đồng",
        short_name="Seeding & Cộng Đồng",
        tier="module",
        department_name="Chiến lược & Nội dung",
        is_department_head=False,
        default_model="sonnet",
        default_reviewer="leader",
        extra_tools=WEB_RESEARCH_TOOLS,
        default_skills=(
            "ke-hoach-seeding-minh-bach",
            "tuyen-koc-cong-tac-vien",
            "brief-nguoi-sang-tao",
            "cham-soc-cong-dong",
            "theo-doi-ket-qua-seeding",
            "ban-giao-all1",
        ),
        avatar_2d_id=11,
        glb_file="character-male-e.glb",
        outfit_tint_hex=0x84CC16,
        accessory_preset="seeding-community",
        accent_color="#84cc16",
        seat_uid="seat-module-12",
    ),
    _make_role(
        role_id=8,
        slug="facebook-ads",
        legacy_alias="ads-growth-optimizer",
        display_name="08. Quảng Cáo Facebook",
        short_name="Facebook Ads",
        tier="module",
        department_name="Quảng cáo & Số liệu",
        is_department_head=False,
        default_model="haiku",
        default_reviewer="so-lieu",
        default_skills=(
            "ke-hoach-quang-cao-facebook",
            "bo-mau-quang-cao-facebook",
            "doc-so-quang-cao-facebook",
            "de-xuat-ngan-sach-facebook",
            "van-hanh-quang-cao-facebook",
            "chuan-bi-business-meta",
        ),
        avatar_2d_id=4,
        glb_file="character-male-f.glb",
        outfit_tint_hex=None,
        accessory_preset="facebook-ads",
        accent_color="#2563eb",
        seat_uid="seat-staff-05",
    ),
    _make_role(
        role_id=9,
        slug="tiktok-ads",
        legacy_alias=None,
        display_name="09. Quảng Cáo TikTok",
        short_name="TikTok Ads",
        tier="module",
        department_name="Quảng cáo & Số liệu",
        is_department_head=False,
        default_model="haiku",
        default_reviewer="so-lieu",
        default_skills=(
            "ke-hoach-quang-cao-tiktok",
            "bo-mau-quang-cao-tiktok",
            "doc-so-quang-cao-tiktok",
            "de-xuat-ngan-sach-tiktok",
        ),
        avatar_2d_id=12,
        glb_file="character-female-b.glb",
        outfit_tint_hex=0xEC4899,
        accessory_preset="tiktok-ads",
        accent_color="#ec4899",
        seat_uid="seat-module-13",
    ),
    _make_role(
        role_id=10,
        slug="google-ads",
        legacy_alias=None,
        display_name="10. Quảng Cáo Google",
        short_name="Google Ads",
        tier="module",
        department_name="Quảng cáo & Số liệu",
        is_department_head=False,
        default_model="haiku",
        default_reviewer="so-lieu",
        default_skills=(
            "nghien-cuu-tu-khoa",
            "ke-hoach-quang-cao-google",
            "mau-quang-cao-tim-kiem",
            "doc-so-quang-cao-google",
        ),
        avatar_2d_id=13,
        glb_file="character-male-a.glb",
        outfit_tint_hex=0x10B981,
        accessory_preset="google-ads",
        accent_color="#10b981",
        seat_uid="seat-module-14",
    ),
    _make_role(
        role_id=11,
        slug="san-pham-dao-tao",
        legacy_alias="offer-sales-copywriter",
        display_name="11. Sản Phẩm & Đào Tạo",
        short_name="Sản Phẩm & Đào Tạo",
        tier="module",
        department_name="Kinh doanh",
        is_department_head=True,
        default_model="opus",
        default_reviewer="leader",
        default_skills=(
            "dong-goi-san-pham",
            "bang-gia-va-chinh-sach",
            "tai-lieu-cho-nguoi-ban",
            "cau-hoi-thuong-gap-nhap",
            "van-hanh-gian-hang-san",
        ),
        avatar_2d_id=5,
        glb_file="character-female-d.glb",
        outfit_tint_hex=None,
        accessory_preset="product-offer",
        accent_color="#f97316",
        seat_uid="seat-staff-06",
    ),
    _make_role(
        role_id=12,
        slug="sale-cskh",
        legacy_alias="sales-cskh-specialist",
        display_name="12. Chốt Sale & CSKH",
        short_name="Chốt Sale & CSKH",
        tier="module",
        department_name="Kinh doanh",
        is_department_head=False,
        default_model="sonnet",
        default_reviewer="san-pham-dao-tao",
        default_skills=(
            "kich-ban-tu-van-chot-don",
            "bo-cau-hoi-thuong-gap",
            "xu-ly-phan-doi",
            "chuyen-khieu-nai",
            "bao-cao-hoi-thoai",
            "cham-khach-im-lang",
            "chung-cat-hoi-thoai",
            "soat-ai-kenh-chat",
            "chon-giup-khach",
            "ban-them-dung-luc",
            "cham-khach-sau-mua",
            "luyen-tu-van",
            "ban-giao-all1",
        ),
        avatar_2d_id=6,
        glb_file="character-female-f.glb",
        outfit_tint_hex=None,
        accessory_preset="sales-cskh",
        accent_color="#ef4444",
        seat_uid="seat-staff-07",
    ),
    _make_role(
        role_id=13,
        slug="so-lieu",
        legacy_alias="finance-roi-auditor",
        display_name="13. Kế Toán & Số Liệu ROI",
        short_name="Kế Toán & ROI",
        tier="module",
        department_name="Quảng cáo & Số liệu",
        is_department_head=True,
        default_model="opus",
        default_reviewer="ceo",
        default_skills=(
            "doi-soat-doanh-thu",
            "bang-chi-phi-va-hieu-qua",
            "tinh-chi-tieu-nguoc",
            "canh-bao-lech-ngan-sach",
        ),
        avatar_2d_id=7,
        glb_file="character-male-a.glb",
        outfit_tint_hex=None,
        accessory_preset="finance-roi",
        accent_color="#2b6cb0",
        seat_uid="seat-staff-08",
    ),
    _make_role(
        role_id=14,
        slug="tech",
        legacy_alias="tech-payment-guardian",
        display_name="14. Kỹ Thuật & Thanh Toán",
        short_name="Kỹ Thuật (Tech)",
        tier="module",
        department_name="Kỹ thuật",
        is_department_head=True,
        default_model="opus",
        default_reviewer="ceo",
        extra_tools=WEB_RESEARCH_TOOLS,
        default_skills=("so-do-cong-cu", "huong-dan-ket-noi", "soat-cau-hinh", "de-xuat-tu-dong-hoa"),
        avatar_2d_id=8,
        glb_file="character-female-e.glb",
        outfit_tint_hex=None,
        accessory_preset="tech-guardian",
        accent_color="#38bdf8",
        seat_uid="seat-staff-09",
    ),
    _make_role(
        role_id=15,
        slug="web-seo",
        legacy_alias=None,
        display_name="15. Web & SEO Địa Phương",
        short_name="Web & SEO",
        tier="module",
        department_name="Kỹ thuật",
        is_department_head=False,
        default_model="sonnet",
        default_reviewer="leader",
        extra_tools=WEB_RESEARCH_TOOLS,
        default_skills=(
            "ke-hoach-trang-dich",
            "dung-trang-dich",
            "soat-trang-truoc-khi-dang",
            "seo-co-ban-trang-thuong-hieu",
            "lam-moi-trang-hien-co",
            "ho-so-google-doanh-nghiep",
            "xin-va-tra-loi-danh-gia",
            "ban-giao-all1",
        ),
        avatar_2d_id=14,
        glb_file="character-male-e.glb",
        outfit_tint_hex=0x06B6D4,
        accessory_preset="web-seo",
        accent_color="#06b6d4",
        seat_uid="seat-module-15",
    ),
    _make_role(
        role_id=16,
        slug="san-xuat",
        legacy_alias=None,
        display_name="16. Sản Xuất Video (MP4)",
        short_name="Sản Xuất Video",
        tier="module",
        department_name="Hình ảnh & Video",
        is_department_head=False,
        default_model=FIXED_MODEL_ROLES["san-xuat"],
        default_reviewer="media",
        extra_tools=VIDEO_EXEC_TOOLS,
        default_skills=(
            "doc-loi-tieng-viet", "chuan-bi-hinh", "dung-video-khung-doc", "dung-video-flow", "lam-theo-video-mau",
        ),
        avatar_2d_id=15,
        glb_file="character-male-d.glb",
        outfit_tint_hex=0xF59E0B,
        accessory_preset="video-producer",
        accent_color="#f59e0b",
        seat_uid="seat-module-16",
    ),
    _make_role(
        role_id=17,
        slug="dang-bai",
        legacy_alias=None,
        display_name="17. Đăng Bài Fanpage (Hẹn giờ)",
        short_name="Đăng Bài",
        tier="module",
        department_name="Chiến lược & Nội dung",
        is_department_head=False,
        default_model="sonnet",
        default_reviewer="leader",
        default_skills=("hen-gio-business-suite",),
        avatar_2d_id=16,
        glb_file="character-female-c.glb",
        outfit_tint_hex=0x6366F1,
        accessory_preset="fanpage-scheduler",
        accent_color="#6366f1",
        seat_uid="seat-overflow-17",
    ),
)

CANONICAL_ROLE_BY_SLUG: dict[str, dict[str, Any]] = {role["slug"]: role for role in SIXTEEN_CANONICAL_ROLES}
CORE_ROLE_SLUGS: tuple[str, ...] = tuple(role["slug"] for role in SIXTEEN_CANONICAL_ROLES if role["tier"] == "core")
CANONICAL_SEAT_UIDS: frozenset[str] = frozenset(
    str(role["visual_profile"]["seat_uid"]) for role in SIXTEEN_CANONICAL_ROLES
)
CANONICAL_ACCENT_COLORS: frozenset[str] = frozenset(
    str(role["visual_profile"]["accent_color"]).strip().lower() for role in SIXTEEN_CANONICAL_ROLES
)
CANONICAL_OUTFIT_TINTS: frozenset[int] = frozenset(
    int(role["visual_profile"]["outfit_tint_hex"])
    for role in SIXTEEN_CANONICAL_ROLES
    if isinstance(role["visual_profile"].get("outfit_tint_hex"), int)
    and not isinstance(role["visual_profile"].get("outfit_tint_hex"), bool)
)
LEGACY_ALIAS_TO_CANONICAL: dict[str, str] = {
    role["legacy_alias"]: role["slug"]
    for role in SIXTEEN_CANONICAL_ROLES
    if role["legacy_alias"] is not None
}
CANONICAL_TO_LEGACY_ALIAS: dict[str, str] = {
    canonical: alias for alias, canonical in LEGACY_ALIAS_TO_CANONICAL.items()
}


def resolve_canonical_slug(slug_or_alias: str) -> str:
    """Resolve a v4.1 legacy alias or v5 canonical slug to its canonical v5 slug."""
    clean = nfc(slug_or_alias).strip().lower()
    return LEGACY_ALIAS_TO_CANONICAL.get(clean, clean)


# Kỹ năng thêm vào một vai sau khi đã có công ty chạy vai đó. Bảng nhân sự của công ty chỉ gieo một lần, nên thêm ở đây thì
# công ty cũ mới thấy (`them_ky_nang_moi`).
KY_NANG_THEM_SAU: dict[str, frozenset[str]] = {
    "sale-cskh": frozenset(
        {
            "cham-khach-im-lang", "chung-cat-hoi-thoai", "soat-ai-kenh-chat",
            "chon-giup-khach", "ban-them-dung-luc", "cham-khach-sau-mua", "luyen-tu-van",
        }
    ),
    "leader": frozenset({"nhan-rong"}),
}


def them_ky_nang_moi(slug: str, dang_co: list[str]) -> list[str] | None:
    """Danh sách kỹ năng mới của vai, hoặc None khi không phải đổi. Danh sách chủ đã tự sửa (bớt kỹ năng gốc, thêm kỹ năng
    riêng) thì giữ nguyên."""
    vai = CANONICAL_ROLE_BY_SLUG.get(slug)
    if vai is None:
        return None
    chuan = list(vai["default_skills"])
    thieu = set(chuan) - set(dang_co)
    return chuan if thieu and set(dang_co) <= set(chuan) and thieu <= KY_NANG_THEM_SAU.get(slug, frozenset()) else None


def get_canonical_role(slug_or_alias: str) -> dict[str, Any] | None:
    """Return a canonical role spec by v5 slug or v4.1 legacy alias, or None if custom."""
    canonical = resolve_canonical_slug(slug_or_alias)
    return CANONICAL_ROLE_BY_SLUG.get(canonical)


def _deterministic_seed(slug: str, department_name: str, salt: int = 0) -> int:
    payload = f"{slug}|{department_name}|{salt}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big")


def allocate_overflow_seat_uid(existing_profiles: list[dict[str, Any]]) -> str:
    """Return the first free `seat-overflow-<n>` (`n >= 17`), reserving all 16 canonical seats."""
    used_seats = set(CANONICAL_SEAT_UIDS) | {
        str(p["seat_uid"])
        for p in existing_profiles
        if isinstance(p, dict) and p.get("seat_uid")
    }
    overflow_idx = 17
    while f"seat-overflow-{overflow_idx}" in used_seats:
        overflow_idx += 1
    return f"seat-overflow-{overflow_idx}"


def allocate_custom_visual_profile(
    slug: str,
    department_name: str,
    existing_profiles: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Deterministically allocate a non-colliding `visual_profile` for custom roles (#17+).

    Reserves all 16 canonical seats (`seat-staff-01..09`, `seat-module-10..16`) and canonical
    accent colors; picks the smallest free `avatar_2d_id >= 16`, a distinct non-null
    `outfit_tint_hex` whose `#rrggbb` never collides with any existing `accent_color`,
    `accessory_preset="custom-role"`, and `seat-overflow-<n>` (`n >= 17`).
    """
    clean_slug = nfc(slug).strip()
    clean_dept = nfc(department_name).strip()

    used_avatars = {
        p["avatar_2d_id"]
        for p in existing_profiles
        if isinstance(p, dict)
        and isinstance(p.get("avatar_2d_id"), int)
        and not isinstance(p.get("avatar_2d_id"), bool)
    }
    used_tints = set(CANONICAL_OUTFIT_TINTS) | {
        p["outfit_tint_hex"]
        for p in existing_profiles
        if isinstance(p, dict)
        and isinstance(p.get("outfit_tint_hex"), int)
        and not isinstance(p.get("outfit_tint_hex"), bool)
    }
    used_accents = set(CANONICAL_ACCENT_COLORS) | {
        str(p["accent_color"]).strip().lower()
        for p in existing_profiles
        if isinstance(p, dict) and p.get("accent_color")
    }

    avatar_2d_id = 16
    while avatar_2d_id in used_avatars:
        avatar_2d_id += 1

    seat_uid = allocate_overflow_seat_uid(existing_profiles)

    seed = _deterministic_seed(clean_slug, clean_dept)
    glb_file = CUSTOM_GLB_POOL[seed % len(CUSTOM_GLB_POOL)]

    outfit_tint_hex: int | None = None
    palette_start = seed % len(CUSTOM_TINT_PALETTE)
    for offset in range(len(CUSTOM_TINT_PALETTE)):
        candidate = CUSTOM_TINT_PALETTE[(palette_start + offset) % len(CUSTOM_TINT_PALETTE)]
        if candidate not in used_tints and f"#{candidate:06x}" not in used_accents:
            outfit_tint_hex = candidate
            break

    if outfit_tint_hex is None:
        attempt = 0
        while True:
            raw = _deterministic_seed(clean_slug, clean_dept, salt=attempt + 1) & 0xFFFFFF
            candidate = raw | 0x202020
            if candidate not in used_tints and f"#{candidate:06x}" not in used_accents:
                outfit_tint_hex = candidate
                break
            attempt += 1

    return {
        "avatar_2d_id": avatar_2d_id,
        "glb_file": glb_file,
        "outfit_tint_hex": outfit_tint_hex,
        "accessory_preset": "custom-role",
        "accent_color": f"#{outfit_tint_hex:06x}",
        "seat_uid": seat_uid,
    }
