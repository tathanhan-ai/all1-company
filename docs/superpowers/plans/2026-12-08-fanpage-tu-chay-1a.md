# Fanpage tự chạy, giai đoạn 1a: Kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bản giao khách đầu (12–19/12/2026): chủ shop mở một trang điện thoại, thấy đèn trạng thái và bài tuần này (xem trước giống Facebook), bấm Đồng ý từng bài; vai Đăng bài hẹn giờ bài đã duyệt trong Meta Business Suite qua Claude in Chrome; vòng tuần tự chạy bằng lịch Windows; chủ shop không bao giờ bị nhờ việc kỹ thuật.

**Architecture:** Giữ lõi (Trực ban, hàng đợi lệnh web, hook, web portal-v2). Thêm: định dạng lô bài tuần + bộ lọc màu rủi ro; sổ duyệt `owner_approvals` + sổ đăng `fanpage_post_log` trong `office_brain.db`; đèn trạng thái; chốt hook cho công cụ Chrome; vai `dang-bai`; các bước vòng tuần gửi lệnh `he_thong` vào hàng đợi Trực ban; thông báo Telegram cho chủ shop và kênh riêng người cài đặt; trang chính ba thẻ trên web.

**Tech Stack:** Python 3.12 (FastAPI, sqlite3, pytest), React 19 + TypeScript (vitest, eslint), PowerShell 5.1 (Task Scheduler), Claude Code hooks.

**Spec:** `docs/27-thiet-ke-fanpage-tu-chay.md` (mục "Màn hình", "Vòng tuần", "Nấc tin cậy", "Đăng và đo", "Chạy trên VPS", "Dùng lại phần lớn lõi", "Lộ trình" dòng 1a, 12 quyết định đã chốt).

## Global Constraints

- Lời trên mọi màn hình và tin nhắn cho chủ shop: xưng "em", gọi "anh/chị"; không dùng "vai", "phiếu", "Làn Đỏ", "Lv", "OPUS", "token", "session", "viral", "bùng nổ"; không ghi phần trăm khi số gốc dưới 20; giờ viết bằng chữ ("Thứ Năm, 8 giờ tối").
- Chủ shop không duyệt thì không đăng (quyết định 2). Bài màu đỏ luôn cần chủ duyệt từng bài, mọi mức.
- Bộ lọc từ khoá ép đỏ: "giá", "%", "giảm", "miễn phí", "nhất", "số 1", "chữa", "trị", "cam kết", "bảo hành", "voucher", "khuyến mãi", chữ về trẻ em ("trẻ em", "bé", "con nít"), cờ "ảnh AI có người".
- Thao tác "ghi" trên Chrome chỉ cho phiên của vai `dang-bai` và chỉ khi có lượt hẹn giờ hợp lệ lập từ sổ duyệt. Mỗi đợt hẹn giờ tối đa 4 bài. Mỗi lúc chỉ một phiên giữ Chrome; khoá hết hạn 15 phút sau lần gọi cuối.
- Trạng thái, sổ, khoá đặt trong `.memory/` hoặc `office_brain.db` của công ty, không bao giờ trong `.claude/`.
- Tin kỹ thuật chỉ đi kênh người cài đặt; chủ shop không bao giờ nhận lời nhờ chạy lệnh, chép tệp, sửa tệp, cài đặt, khởi động lại.
- Giờ là giờ Việt Nam (`Asia/Ho_Chi_Minh`, +07:00); mọi `gio_dang` lưu ISO có múi giờ.
- Bản video đăng ≤ 9,5 MB (`ban-dang.mp4`).
- Không commit hay push khi chủ dự án chưa bảo: bước "Commit" nghĩa là `git add` đúng tệp của task (tệp mới trong thư mục tên `tasks/` cần `git add -f`).
- Python test: `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <tệp>` với `AI_OFFICE_DISABLE_HTTP_PUSH=1`. Web: `cd pixel-office/webview-ui; ..\node_modules\.bin\vitest.cmd run <tệp>`; lint `..\node_modules\.bin\eslint.cmd`; dựng `npm run build`.

## Review Focus

1. Chú thích hoặc tệp đổi sau khi chủ đã Đồng ý: bài phải về "chờ đồng ý", lời duyệt cũ không được dùng để hẹn giờ (test ở Task 2).
2. Chủ bấm Hoàn tác sau 10 giây: bị từ chối, bài vẫn "đã đồng ý" (test ở Task 2).
3. Hai đoạn chat cùng gọi công cụ Chrome: phiên thứ hai bị từ chối tới khi khoá hết hạn (test ở Task 4).
4. Lịch Windows bắn một bước hai lần (chạy bù, bấm tay): không xếp lệnh trùng, không hẹn giờ trùng bài (test ở Task 6).
5. Đang tạm dừng mà vẫn có bài đã duyệt: bước hẹn giờ không chạy, đèn đỏ, lý do hiện cho chủ (test ở Task 3 và Task 6).

---

### Task 1: Lô bài tuần và màu rủi ro

**Files:**
- Create: `src/ai_office/bai_tuan.py`, `src/ai_office/rui_ro.py`
- Test: `tests/test_45_lo_bai_tuan.py`

**Interfaces:**
- Produces:
  - Định dạng `campaigns/tuan-<YYYY-MM-DD thứ Hai>/lo-bai.json`:
    ```json
    {"tuan": "2026-12-15", "bai": [{"ma_bai": "T1215-01", "gio_dang": "2026-12-15T11:30:00+07:00",
      "loai": "anh-san-pham", "mau": "vang", "vi_sao": "…", "chu_thich": "…",
      "tep": ["campaigns/tuan-2026-12-15/T1215-01/anh-1.jpg"], "co_ai": false, "co_nguoi_ai": false, "ma_phieu": "261212-03"}]}
    ```
  - `@dataclass BaiDang`: `ma_bai, gio_dang: datetime, loai, mau, vi_sao, chu_thich, tep: list[str], co_ai: bool, co_nguoi_ai: bool, ma_phieu: str`.
  - `bai_tuan.monday_of(d: date) -> date`; `bai_tuan.load_week(root: Path, monday: date) -> list[BaiDang]` (đã qua `rui_ro.ep_mau`, xếp đỏ lên trước rồi theo giờ); `bai_tuan.content_hash(root: Path, bai: BaiDang) -> str` (sha256 của chú thích NFC + sha256 từng tệp theo thứ tự); `bai_tuan.gio_bang_chu(t: datetime) -> str`; `bai_tuan.validate(root, bai) -> list[str]`.
  - `rui_ro.tu_rui_ro(chu_thich: str) -> list[str]` (các từ khớp, để tô vàng); `rui_ro.ep_mau(chu_thich: str, mau_ai: str, co_nguoi_ai: bool) -> str` trả `"do"|"vang"|"xanh"`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_gio_bang_chu():
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    assert gio_bang_chu(datetime(2026, 12, 17, 20, 0, tzinfo=vn)) == "Thứ Năm, 8 giờ tối"
    assert gio_bang_chu(datetime(2026, 12, 15, 11, 30, tzinfo=vn)) == "Thứ Hai, 11 giờ 30 trưa"
    assert gio_bang_chu(datetime(2026, 12, 20, 20, 0, tzinfo=vn)) == "Chủ nhật, 8 giờ tối"
    assert gio_bang_chu(datetime(2026, 12, 17, 13, 0, tzinfo=timezone.utc)) == "Thứ Năm, 8 giờ tối"  # UTC đổi sang giờ VN

def test_red_words_force_red():
    assert ep_mau("Giảm 20% hôm nay", "xanh", False) == "do"
    assert ep_mau("Áo ấm cho bé 3 tuổi", "vang", False) == "do"
    assert ep_mau("Mẹo phối đồ mùa đông", "xanh", False) == "xanh"
    assert ep_mau("Mẹo phối đồ mùa đông", "xanh", True) == "do"
    assert tu_rui_ro("Giá chỉ 199k, cam kết hoàn tiền") == ["giá", "cam kết"]

def test_load_week_orders_red_first_and_hash_changes_with_caption(tmp_path): ...
    # 2 bài: T1215-01 xanh 11:30 thứ Hai, T1215-02 có "giảm" 20:00 thứ Ba → thứ tự [T1215-02, T1215-01]
    # đổi chú thích T1215-01 → content_hash khác; tệp thiếu → validate trả lỗi "Thiếu tệp …"
```

- [ ] **Step 2: Chạy test, phải hỏng** — Run: `pytest tests/test_45_lo_bai_tuan.py` → FAIL (module chưa có).
- [ ] **Step 3: Viết `rui_ro.py` và `bai_tuan.py`.** Khớp từ không phân biệt hoa thường trên chuỗi NFC; "bé" khớp theo ranh giới từ. Khung giờ: 5–10 "sáng", 11–12 "trưa", 13–17 "chiều", 18–22 "tối", 23–4 "đêm"; giờ 12 tiếng; phút khác 0 ghi "giờ 30".
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit** — `git add src/ai_office/bai_tuan.py src/ai_office/rui_ro.py tests/test_45_lo_bai_tuan.py`

### Task 2: Sổ duyệt, sổ đăng và API cho chủ shop

**Files:**
- Create: `src/ai_office/so_duyet.py`, `src/ai_office/webapp/chu_routes.py`
- Modify: `src/ai_office/webapp/server.py` (gắn router như `lemo_opuscar_router`; `/api/decisions/verdict` ghi thêm một dòng `owner_approvals` với `ma_bai=<decision_id>`)
- Test: `tests/test_46_so_duyet_va_api_chu.py`

**Interfaces:**
- Consumes: Task 1 (`load_week`, `content_hash`, `gio_bang_chu`, `tu_rui_ro`, `BaiDang`); `desktop_bridge.enqueue_web_instruction(conn, text, kind=..., meta=...)`.
- Produces:
  - Bảng `owner_approvals(id, ma_bai, ma_bam, hanh_dong, ghi_chu, giay_xem, da_xac_nhan_gia, nguon, luc)`; `hanh_dong ∈ {"dong_y","bo","sua","hoan_tac"}`.
  - Bảng `fanpage_post_log(id, ma_bai, ma_bam, trang_thai, gio_dang, link, ghi_chu, luc)` chỉ nối thêm; `trang_thai ∈ {"da_hen","da_len","loi","gui_chu_tu_dang","go_khoi_lich"}`.
  - Bảng `owner_settings(khoa, gia_tri)`.
  - `so_duyet.record(conn, *, ma_bai, ma_bam, hanh_dong, ghi_chu="", giay_xem=0, da_xac_nhan_gia=False, nguon="web", now=None) -> int` (ném `ValueError` khi Hoàn tác quá 10 giây).
  - `so_duyet.trang_thai_bai(conn, ma_bai, ma_bam) -> str` ∈ `{"cho","dong_y","bo","sua"}`.
  - `so_duyet.ghi_dang(conn, *, ma_bai, ma_bam, trang_thai, gio_dang="", link="", ghi_chu="") -> int`; `so_duyet.trang_thai_dang(conn, ma_bai) -> str | None` (dòng mới nhất).
  - `so_duyet.set_paused(conn, bat: bool, ly_do: str)`, `so_duyet.paused(conn) -> tuple[bool, str]`.
  - API (`chu_routes.py`, prefix `/api/v5/chu`):
    - `GET /tuan-nay?tuan=YYYY-MM-DD` → `{"tuan","tieu_de","bai":[{...BaiDang, "ma_bam","trang_thai","trang_thai_dang","tu_rui_ro","gio_chu","tep_url":[...]}]}`; `tieu_de` dạng `"Tuần 15–21/12 · 6 bài · 1 bài cần anh/chị xem kỹ"`; `tep_url` dùng `/api/v5/phieu/tep?duong=`.
    - `POST /bai/{ma_bai}` body `{"hanh_dong","ma_bam","ghi_chu","giay_xem","da_xac_nhan_gia"}`: bài đỏ có từ "giá" hoặc ngày mà `da_xac_nhan_gia` false → 400 `"Anh/chị đánh dấu đúng giá và ngày trước khi đồng ý"`; `ma_bam` khác bài hiện tại → 409; `sua` xếp lệnh `chi_dao` "Chủ muốn sửa bài <ma_bai>: <ghi_chu>".
    - `POST /tam-dung` body `{"bat": bool, "ly_do": str}`: bật thì xếp lệnh `he_thong` cho `dang-bai` gỡ mọi bài đã hẹn về bản nháp.
    - `GET /cho-duyet` → `{"bai": n, "de_xuat": n, "cau_hoi": n}` (một nguồn đếm cho mọi trang).

- [ ] **Step 1: Viết test hỏng**

```python
def test_approval_is_tied_to_the_exact_content(conn):
    record(conn, ma_bai="T1215-01", ma_bam="h1", hanh_dong="dong_y")
    assert trang_thai_bai(conn, "T1215-01", "h1") == "dong_y"
    assert trang_thai_bai(conn, "T1215-01", "h2") == "cho"   # chú thích hay tệp đã đổi

def test_undo_only_within_ten_seconds(conn):
    t0 = datetime(2026, 12, 14, 20, 0, tzinfo=VN)
    record(conn, ma_bai="T1215-01", ma_bam="h1", hanh_dong="dong_y", now=t0)
    record(conn, ma_bai="T1215-01", ma_bam="h1", hanh_dong="hoan_tac", now=t0 + timedelta(seconds=9))
    assert trang_thai_bai(conn, "T1215-01", "h1") == "cho"
    record(conn, ma_bai="T1215-01", ma_bam="h1", hanh_dong="dong_y", now=t0 + timedelta(seconds=20))
    with pytest.raises(ValueError):
        record(conn, ma_bai="T1215-01", ma_bam="h1", hanh_dong="hoan_tac", now=t0 + timedelta(seconds=31))

def test_api_week_approve_red_needs_price_check(client, company): ...
    # GET /api/v5/chu/tuan-nay: 2 bài, bài đỏ đứng đầu, tieu_de "Tuần 15–21/12 · 2 bài · 1 bài cần anh/chị xem kỹ"
    # POST đỏ không da_xac_nhan_gia → 400; có → 200; POST ma_bam sai → 409
    # GET /cho-duyet → {"bai": 1, ...}; POST /tam-dung bat → paused, 1 lệnh he_thong trong hàng đợi
```

- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `so_duyet.py`, `chu_routes.py`; gắn router; verdict cũ ghi thêm `owner_approvals`.** Mọi hàm `ensure_*_schema(conn)` gọi ở đầu như `desktop_notices`.
- [ ] **Step 4: Chạy test, phải đạt;** chạy lại `tests/test_44_duyet_de_xuat_tren_web.py`, `tests/test_11_wiki_sync_hook_and_audit.py`.
- [ ] **Step 5: Commit** — 4 tệp của task.

### Task 3: Đèn trạng thái

**Files:**
- Create: `src/ai_office/den_trang_thai.py`
- Modify: `src/ai_office/webapp/chu_routes.py` (`GET /api/v5/chu/den`)
- Test: `tests/test_47_den_trang_thai.py`

**Interfaces:**
- Consumes: Task 1, Task 2 (`paused`, `trang_thai_bai`), `desktop_bridge.bridge_status(conn)`, `desktop_notices.list_notices(conn, root)`, `company.json` khoá `nguoi_cai_dat` (`{"ten": "...", "dien_thoai": "..."}`).
- Produces: `tinh_den(conn, root: Path, now: datetime) -> dict` = `{"mau": "xanh"|"vang"|"do", "cau": str, "viec": {"nhan": str, "the": str} | None, "goi": {"ten","dien_thoai"} | None}`.

- [ ] **Step 1: Viết test hỏng** — bốn trường hợp với câu chữ chính xác:
  - tạm dừng lý do "anh/chị tạm dừng" → `("do", "Đang tạm dừng đăng bài · anh/chị tạm dừng")`, `goi` có tên người cài đặt;
  - Trực ban mất nhịp tim quá 30 phút → đỏ, câu "Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, anh <tên> đã được báo";
  - 2 bài chờ, bài sớm nhất 19:00 thứ Năm → `("vang", "Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối")`, `viec == {"nhan": "Xem 2 bài", "the": "tuan-nay"}`;
  - mọi bài đã duyệt, bài tiếp theo 20:00 thứ Năm → `("xanh", "Mọi thứ ổn. Bài tiếp theo: Thứ Năm, 8 giờ tối")`; không có bài → `"Mọi thứ ổn."`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `tinh_den` theo thứ tự: tạm dừng → cảnh báo Facebook (`.memory/canh-bao-facebook.json` còn hạn) → máy hỏng (Trực ban offline quá 30 phút) → bài chờ → xanh.**
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit.**

### Task 4: Chốt hook cho công cụ Chrome

**Files:**
- Modify: `src/ai_office/hooks/cho_chu.py` (`chrome_action`), `src/ai_office/hooks/office_hook.py` (`handle_chrome_tool`, nhánh trong `handle_pre_tool_use`), `src/ai_office/workspace_manager.py` (`CHROME_TOOLS_MATCHER = "mcp__claude-in-chrome__.*"`, nhóm `PreToolUse`; vòng gộp của `upgrade-company` đã bao `PreToolUse`)
- Test: `tests/test_48_chot_chrome.py`

**Interfaces:**
- Consumes: `work_flow.chat_of_session(root, session_id)` (vai), tệp `.memory/luot-hen-gio.json` = `{"het_han": iso, "bai": [{"ma_bai","ma_bam"}]}` do Task 6 viết.
- Produces:
  - `cho_chu.chrome_action(tool_name: str, tool_input: dict) -> str` ∈ `{"doc","bam","ghi"}`: `computer` với `type`, `left_click_drag`, `double_click`, `triple_click`, `key` → `ghi`; `computer` `left_click` → `bam`; `form_input`, `file_upload`, `upload_image`, `javascript_tool` → `ghi`; còn lại `doc`.
  - `office_hook.handle_chrome_tool(data, project_root, now=None) -> dict` (luôn trả quyết định `allow` hoặc `deny` kèm lý do tiếng Việt).
  - Khoá `.memory/khoa-chrome.json` = `{"session_id","vai","luc"}`.

- [ ] **Step 1: Viết test hỏng**
  - Phiên `social` gọi `read_page` → allow; gọi `computer type` → deny, lý do chứa "Chỉ vai Đăng bài".
  - Phiên `dang-bai`, không có `luot-hen-gio.json` → `computer type` deny, lý do "chưa có lượt hẹn giờ đã duyệt"; có lượt còn hạn → allow; lượt hết hạn → deny.
  - `dang-bai` `navigate` tới `https://www.facebook.com/settings` → deny; tới `https://business.facebook.com/latest/posts` → allow.
  - Phiên A giữ khoá lúc 10:00; phiên B gọi lúc 10:05 → deny "Một đoạn chat khác đang dùng Chrome"; lúc 10:16 → allow và khoá thuộc B.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết code; `_build_claude_settings` thêm nhóm `{"matcher": CHROME_TOOLS_MATCHER, ...}` như nhóm `SHELL_TOOLS_MATCHER`.** Lỗi bất ngờ trong `handle_chrome_tool` → trả `deny` (an toàn), không trả `None`.
- [ ] **Step 4: Chạy test, phải đạt;** chạy lại `tests/test_34_doi_tu_mo_doan_chat.py`, `tests/test_38_cho_chu.py`, `tests/test_36_hoi_tren_web.py`.
- [ ] **Step 5: Commit.**

### Task 7c: Mã đăng nhập web không lộ trong nhật ký (thêm 08/12, sau rà Task 7b)

Máy chủ pixel in `…/?token=<mã>` ra stdout, `start-office.ps1` ghi stdout vào `<công ty>\nhat-ky\runtime\pixel-<cổng>.out.log`, và hook tự cho AI đọc tệp đó. Từ Task 7b, mã này là chìa khoá duyệt.

**Files:**
- Modify: `pixel-office/server/src/cli.ts` (stdout không phải TTY thì in địa chỉ không kèm mã, kèm chỗ để mã), `deploy/windows-vps/start-office.ps1` (lúc khởi động, thay `token=<…>` trong các tệp `nhat-ky\runtime\*.log` bằng `token=<ẩn>`), `src/ai_office/owner_telegram.py` (`OfficeApi` đọc mã mà không tạo mới), `src/ai_office/hooks/cho_chu.py` (lệnh đọc chạm `nhat-ky/runtime/pixel-*.log` không còn tự cho phép)
- Test: thêm vào `tests/test_53_chi_chu_duyet.py`, `tests/test_38_cho_chu.py`, server vitest cho `cli.ts`

- [ ] **Step 1: Viết test hỏng** — cli không TTY không in `token=`; `OfficeApi` khi thiếu tệp mã không tạo tệp, không gửi tiêu đề; `Get-Content nhat-ky\runtime\pixel-3100.out.log` không được tự cho phép; kịch bản PowerShell (test bằng `-DryRun` hoặc hàm tách riêng) thay `token=abc` thành `token=<ẩn>`.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 4c: Gắn tệp vào trình soạn Business Suite qua hook (thêm 08/12, theo thử thật của phiên phụ)

Thử thật 08/12 (`C:\Code\research_notes\Đăng ảnh video Fanpage qua Chrome\thu_that_08-12-2026.md`): trình soạn tạo ô chọn tệp tách rời lúc bấm "Add photo/video"; một đoạn `javascript_tool` chặn `HTMLInputElement.click`/`showPicker` để giữ ô lại (nhãn `vpai-file-input`), rồi `find` + `file_upload` gắn được ảnh và video.

**Files:**
- Create: `src/ai_office/chrome_ma_duyet.py` (hai đoạn mã đã duyệt: đoạn chặn — có gỡ nhãn ô cũ — và đoạn đọc `window.__vpai.events`; hàm `ma_bam_doan_ma(text) -> str` chuẩn hoá CRLF→LF, bỏ khoảng trắng cuối dòng, bỏ khoảng trắng hai đầu)
- Modify: `src/ai_office/hooks/office_hook.py`, `src/ai_office/hooks/cho_chu.py`, `src/ai_office/luot_hen_gio.py` (lượt có `tep: [{"duong","sha256"}]` cho từng bài)
- Test: `tests/test_48_chot_chrome.py`

**Interfaces:**
- `javascript_tool`: chỉ `dang-bai`, chỉ trong lượt còn hạn, chỉ khi `ma_bam_doan_ma(text)` thuộc tập đã duyệt.
- `file_upload`: chỉ `dang-bai`, chỉ trong lượt còn hạn, đúng một đường dẫn, nằm trong thư mục công ty, có trong lượt, sha256 của tệp khớp sha256 ghi trong lượt.
- `upload_image`: chặn với mọi vai.

- [ ] **Step 1: Viết test hỏng** — đoạn chặn đúng (kể cả khác CRLF/khoảng trắng cuối dòng) → allow trong lượt, deny ngoài lượt; đoạn mã khác → deny; `file_upload` đúng tệp → allow; tệp đổi một byte → deny; hai đường dẫn → deny; tệp ngoài lượt → deny; `upload_image` → deny cho mọi vai.
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại test 46, 38.
- [ ] **Step 5: Commit.**

### Task 5: Vai Đăng bài và skill hẹn giờ Business Suite

**Files:**
- Modify: `src/ai_office/roster_catalog.py` (vai số 17 `dang-bai`, module, phòng "Chiến lược & Nội dung", người chấm `leader`, bộ não `sonnet`, `default_skills=("hen-gio-business-suite",)`), `src/ai_office/mcp_server.py` (công cụ `dang_bai_kiem(ma_bai, ma_bam) -> {"duoc_dang": bool, "ly_do": str}` đọc `so_duyet`; `dang_bai_ghi_so(ma_bai, ma_bam, trang_thai, gio_dang, link, ghi_chu)` gọi `so_duyet.ghi_dang`)
- Create: `templates/agents/dang-bai.md` (`disallowedTools: Bash, PowerShell, NotebookEdit, WebSearch, WebFetch`), `templates/modules/dang-bai/skills/hen-gio-business-suite/SKILL.md`, `templates/modules/dang-bai/DANH-MUC-SKILL.md`
- Test: `tests/test_49_vai_dang_bai.py`

**Interfaces:**
- Consumes: Task 2 (`so_duyet`), Task 4 (hook cho phép ghi khi có lượt).
- Produces: vai `dang-bai` bật được bằng `enable-role`; skill viết đúng quy trình: kiểm trang cảnh báo Facebook trước (thấy thì ghi `.memory/canh-bao-facebook.json` hạn 6 giờ, dừng); với mỗi bài trong lượt: `dang_bai_kiem` → mở Business Suite → tạo bài hoặc thước phim → dán chú thích nguyên văn → bật nhãn AI nếu `co_ai` → Hẹn giờ đúng `gio_dang` → đọc lại tab Đã lên lịch → `dang_bai_ghi_so(..., trang_thai="da_hen")`; tải tệp hỏng hai lần → `dang_bai_ghi_so(..., "gui_chu_tu_dang")`; lỗi mơ hồ → đọc lại tab trước khi thử lại, không bao giờ hẹn lại khi chưa chắc; tìm nút theo nhãn, không theo toạ độ; tối đa 4 bài một lượt.

- [ ] **Step 1: Viết test hỏng** — `enable-role dang-bai` trên công ty tạm tạo `.claude/agents/dang-bai.md` có `model: sonnet` và dòng `disallowedTools` đúng; `dang_bai_kiem` trả `duoc_dang False` khi chưa duyệt, `True` khi `dong_y` đúng `ma_bam`, `False` khi đang tạm dừng; skill chứa các cụm "Hẹn giờ", "Đã lên lịch", "không bao giờ hẹn lại khi chưa chắc", "tối đa 4 bài".
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết vai, khuôn, skill, hai công cụ MCP.**
- [ ] **Step 4: Chạy test, phải đạt;** chạy lại `tests/test_12_templates_and_upgrade.py`, `tests/test_13_video_pipeline_and_windows_vps.py`.
- [ ] **Step 5: Commit.**

### Task 6: Vòng tuần, người gác và lịch Windows

**Files:**
- Create: `src/ai_office/vong_tuan.py`
- Modify: `src/ai_office/cli.py` (`ai-office vong-tuan <buoc>`), `deploy/windows-vps/register-tasks.ps1` (thêm `TriggerKind` `weekly` có `DaysOfWeek` và `daily-repeat30`), `templates/skills/lich-noi-dung-tuan/SKILL.md` (kết quả của bước lập kế hoạch là `campaigns/tuan-<thứ Hai>/lo-bai.json` theo định dạng Task 1, mỗi bài có `vi_sao`, `mau`, `gio_dang` theo tuần mẫu của docs/27)
- Test: `tests/test_50_vong_tuan.py` (thêm: skill nhắc `lo-bai.json`, `vi_sao`)

**Interfaces:**
- Consumes: Task 1–3, Task 8 (`thong_bao.gui_chu`, `gui_nguoi_cai_dat`), `enqueue_web_instruction(kind="he_thong")`.
- Produces:
  - `vong_tuan.BUOC = ("lap-ke-hoach", "san-xuat", "gui-lo", "hen-gio", "kiem-da-len", "nhac", "gac")`.
  - `vong_tuan.chay(root: Path, buoc: str, now: datetime) -> dict` = `{"buoc","da_gui": bool, "inbox_id": int|None, "ly_do": str}`; nhật ký chống trùng `.memory/vong-tuan.json` (một bước một ngày, riêng `hen-gio` theo tập bài).
  - Lệnh tự chứa: `lap-ke-hoach` (thứ Sáu 07:00: 6 bài tuần sau theo tuần mẫu, ghi `lo-bai.json` với `vi_sao`, `mau`, `gio_dang`), `san-xuat` (thứ Sáu–Chủ nhật 07:00: làm tệp cho các bài chưa đủ, video FFmpeg `ban-dang.mp4` ≤ 9,5 MB), `gui-lo` (Chủ nhật 17:00, chạy bằng Python: lô đủ thì gửi Telegram chủ shop "Tuần <khoảng> · <n> bài chờ anh/chị xem" + link `?the=tuan-nay`; thiếu thì báo người cài đặt), `hen-gio` (06:30–22:00 mỗi 30 phút: bài `dong_y` chưa có `da_hen`, lời duyệt cuối đã qua 15 phút, không tạm dừng → viết `.memory/luot-hen-gio.json` hạn 2 giờ với tối đa 4 bài rồi xếp lệnh cho `dang-bai`), `kiem-da-len` (08:30: `dang-bai` đọc tab Đã đăng, ghi `da_len` kèm link), `nhac` (mỗi 30 phút: bài `cho` còn ≤ 4 giờ tới giờ đăng, chưa nhắc → một tin Telegram), `gac` (mỗi 30 phút: đổi màu đèn → báo chủ shop, kể cả về xanh; bước tuần quá hạn chưa có kết quả → gửi lại lệnh một lần, vẫn thiếu → báo người cài đặt).

- [ ] **Step 1: Viết test hỏng**
  - `chay("hen-gio")` hai lần liền với cùng 2 bài đã duyệt → lần đầu `da_gui True`, lượt có đúng 2 bài; lần hai `da_gui False`, `ly_do` "đã xếp".
  - 6 bài đã duyệt → lượt chỉ 4 bài.
  - Đang tạm dừng → `da_gui False`, `ly_do` "đang tạm dừng", không có tệp lượt.
  - Bài đổi chú thích sau khi duyệt → không vào lượt.
  - `chay("nhac")` lúc 15:30 với bài chờ 19:00 cùng ngày → 1 tin; gọi lại → 0 tin.
  - `register-tasks.ps1 -DryRun` liệt kê `AI-Office-Tuan-KeHoach`, `AI-Office-Tuan-SanXuat`, `AI-Office-Tuan-GuiLo`, `AI-Office-HenGio`, `AI-Office-KiemDaLen`, `AI-Office-Nhac`, `AI-Office-Gac`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `vong_tuan.py`, lệnh CLI, các tác vụ Windows (chạy "khi người dùng đã đăng nhập", gọi `ai-office vong-tuan <buoc>`).**
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit.**

### Task 7: Không nhờ chủ shop việc kỹ thuật; lời duyệt trên web là hợp lệ

**Files:**
- Create: `src/ai_office/ky_thuat.py`
- Modify: `src/ai_office/office_ops.py` (cột `office_questions.nguoi_nhan TEXT DEFAULT 'chu'`, `enqueue_question(..., nguoi_nhan="chu")`), `src/ai_office/hooks/office_hook.py` (câu hỏi và hộp bước tiếp có việc kỹ thuật → `nguoi_nhan="nguoi_cai_dat"` + `thong_bao.gui_nguoi_cai_dat`), `templates/LUAT-CHUNG.md`, `templates/agents/ceo.md`
- Test: `tests/test_51_khong_nho_chu_viec_ky_thuat.py`

**Interfaces:**
- Produces: `ky_thuat.la_viec_ky_thuat(text: str) -> bool`; câu hỏi có `nguoi_nhan="nguoi_cai_dat"` không đếm trong `/api/v5/chu/cho-duyet` và đèn, vẫn hiện ở trang Cần duyệt.

- [ ] **Step 1: Viết test hỏng** — `True` với các câu thật của all1: "Anh/chị chạy lại lệnh tải logo trong đoạn chat CEO (nút Run), và chép file .ttf…", "cần thoát hẳn Claude Desktop rồi mở lại", "anh/chị mở file trên máy, xoá dòng 79–90", "Skill và MCP mới … Ai cài vào?"; `False` với "Anh/chị ưng phong cách này không?", "Duyệt kế hoạch tuần sau?"; câu hỏi kỹ thuật qua hook có `nguoi_nhan == "nguoi_cai_dat"` và không vào `cho-duyet`; `LUAT-CHUNG.md` có mục "Không nhờ chủ shop việc kỹ thuật"; `ceo.md` có câu "Lời duyệt chủ bấm trên web là lời duyệt hợp lệ".
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Tra nguyên nhân "sự cố web tự duyệt" (tìm trong `docs/22`, `quyet-dinh/` của all1); chỉ coi lời duyệt web là hợp lệ khi nó đến từ cú bấm của chủ (có `nguon="web"` trong `owner_approvals` hoặc verdict). Viết `ky_thuat.py`, cột mới, luật chung, hồ sơ CEO.**
- [ ] **Step 4: Chạy test, phải đạt;** chạy lại `tests/test_15_crm_questions_and_channel.py`, `tests/test_36_hoi_tren_web.py`.
- [ ] **Step 5: Commit.**

### Task 7b: Chỉ cú bấm của chủ mới duyệt được (thêm 08/12, sau khi tra sự cố "web tự duyệt")

Lõi `127.0.0.1:8080` không đòi xác thực, nên phiên AI nào trên máy cũng gửi được lời "duyệt" thay chủ (curl, Invoke-WebRequest, python). Đường Chrome đã bị Task 4 chặn.

**Files:**
- Modify: `src/ai_office/webapp/server.py` (`create_app(..., chu_secret: str | None = None)`; phụ thuộc `chi_chu` cho các đường của chủ), `src/ai_office/webapp/chu_routes.py`, `src/ai_office/cli.py` (đường chạy máy chủ luôn truyền `chu_secret` đọc từ `~/.pixel-agents/standalone-token`), `src/ai_office/owner_telegram.py` (`OfficeApi` gửi kèm tiêu đề), `pixel-office/server/src/vnOfficeBridge.ts` (proxy chỉ thêm tiêu đề cho yêu cầu đã qua xác thực chủ), `src/ai_office/hooks/office_hook.py` + `src/ai_office/workspace_manager.py` (chặn lệnh shell nhắc `standalone-token`, `.pixel-agents`, `X-VanPhong-Chu`; settings deny Read tệp đó)
- Test: `tests/test_53_chi_chu_duyet.py`, thêm vào test web của server nếu có

**Interfaces:**
- Tiêu đề `X-VanPhong-Chu: <standalone token>`; thiếu hoặc sai → 403 "Chỉ chủ shop bấm trên web mới duyệt được".
- Đường của chủ: `POST /api/v5/chu/bai/{ma_bai}`, `POST /api/v5/chu/tam-dung`, `POST /api/v5/chu/anh`, `POST /api/decisions/verdict`, `POST /api/v4/wiki/approve`, `PUT /api/v4/wiki/page` khi `approve_immediately`, và các đường trả lời hoặc phán quyết câu hỏi từ web.

- [ ] **Step 1: Viết test hỏng** — `create_app(chu_secret="s")`: POST `/api/v5/chu/bai/...` không tiêu đề → 403, đúng tiêu đề → như cũ; đường đọc (`GET /api/v5/chu/tuan-nay`) không cần tiêu đề; `create_app()` không có `chu_secret` giữ hành vi cũ (cho test cũ); đường chạy máy chủ của CLI truyền `chu_secret`; proxy TS thêm tiêu đề chỉ khi yêu cầu có phiên chủ hợp lệ; hook chặn `Get-Content $HOME\.pixel-agents\standalone-token`.
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại test 44, 46, 29, 36, test web proxy.
- [ ] **Step 5: Commit.**

### Task 8: Telegram cho chủ shop và kênh người cài đặt

**Files:**
- Create: `src/ai_office/thong_bao.py`
- Modify: `src/ai_office/owner_telegram.py` (khoá cấu hình `installer_chat_ids`), `src/ai_office/cli.py` (`ai-office telegram nguoi-cai-dat --chat-id <id>`)
- Test: `tests/test_52_thong_bao.py`

**Interfaces:**
- Consumes: `owner_telegram.load_config`, `TelegramApi`.
- Produces: `thong_bao.gui_chu(text: str, the: str | None = None, *, api=None) -> bool` (link `<office_url>/?the=<the>`; câu qua kiểm lời lẽ ở Global Constraints); `thong_bao.gui_nguoi_cai_dat(text: str, *, api=None) -> bool`; không cấu hình thì trả `False`, không ném lỗi.

- [ ] **Step 1: Viết test hỏng** — với `TelegramApi` giả: `gui_chu("…", "tuan-nay")` gửi tới chat của chủ, có link kết thúc `?the=tuan-nay`; `gui_nguoi_cai_dat` chỉ gửi tới `installer_chat_ids`; chưa cấu hình → `False`; `gui_chu` từ chối câu chứa "PowerShell" (ném `ValueError` "tin kỹ thuật đi kênh người cài đặt").
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 9: Trang chính ba thẻ và đèn trên web

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/features/chu/ChuHomePage.tsx`, `DenTrangThai.tsx`, `chuApi.ts`, `useTheParam.ts`, `KetQuaTab.tsx`
- Modify: `pixel-office/webview-ui/src/crm/crmTypes.ts` (`CrmSectionId` thêm `'chu'`), `src/portal-v2/PortalV2App.tsx` (mục mặc định `'chu'`), `src/portal-v2/components/layout/MobileBottomNav.tsx` (mục đầu "Trang chính")
- Test: `pixel-office/webview-ui/test/portalV2ChuHome.test.tsx`

**Interfaces:**
- Consumes: `GET /api/v5/chu/den`, `GET /api/v5/chu/cho-duyet`.
- Produces: `useTheParam(): ['tuan-nay'|'ket-qua'|'nhan-ai', (t) => void]` đồng bộ `?the=` (giữ `token`); `ChuHomePage({ ctx })`; `DenTrangThai({ den, onViec, onGoi })`.

- [ ] **Step 1: Viết test hỏng** — render với đèn vàng: có "Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối" và nút "Xem 2 bài"; đèn đỏ có nút "Gọi anh Hải" khi `goi.ten = "Hải"`; ba thẻ "Tuần này", "Kết quả", "Nhắn AI"; `?the=nhan-ai` mở đúng thẻ; cuối trang có nút "Xem văn phòng AI"; `KetQuaTab` khi chưa có số: "Kết quả có sau bài đầu tiên 3 ngày"; không chuỗi nào trong trang chứa "Làn Đỏ", "phiếu", "OPUS".
- [ ] **Step 2–4: Hỏng → viết → đạt.** Chữ ≥ 16px, nút cao ≥ 48px.
- [ ] **Step 5: Commit.**

### Task 10: Thẻ Tuần này

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/features/chu/TuanNayTab.tsx`, `BaiFacebookCard.tsx`
- Test: `pixel-office/webview-ui/test/portalV2TuanNay.test.tsx`

**Interfaces:**
- Consumes: `GET /api/v5/chu/tuan-nay`, `POST /api/v5/chu/bai/{ma_bai}`, `POST /api/v5/chu/tam-dung` (qua `chuApi.ts`).
- Produces: `BaiFacebookCard({ bai, onDongY, onSua, onBo, onHoanTac })`.

- [ ] **Step 1: Viết test hỏng**
  - Thẻ hiện tên Trang, 3 dòng đầu chú thích + "Xem thêm", ảnh/video phát được (`playsInline`), dòng "Video có sử dụng AI" khi `co_ai`, giờ "Thứ Năm, 8 giờ tối", "Vì sao có bài này: …", "Nếu anh/chị chưa bấm, bài này sẽ không đăng".
  - Bài đỏ: nút "Đồng ý" tắt cho tới khi tick "Giá đúng" và "Ngày đúng"; các từ rủi ro được tô (`<mark>`).
  - Sau Đồng ý: "Đã đồng ý · Hoàn tác" (10 giây) rồi "Chờ hẹn giờ"; `trang_thai_dang = "da_hen"` → "Đã hẹn giờ trên Facebook ✓"; `"da_len"` → "Đã lên lúc 20:02 · Xem trên Facebook"; `"gui_chu_tu_dang"` → khối "Gửi bài để tôi tự đăng" có nút "Lưu video" và "Chép chữ".
  - "Sửa" mở thẻ Nhắn AI với ô nhập điền sẵn "Sửa bài Thứ Năm, 8 giờ tối: ".
  - Cuối danh sách có "Tạm dừng đăng bài" (hỏi lại một lần trước khi gửi).
- [ ] **Step 2–4: Hỏng → viết → đạt.** Ghi `giay_xem` (thời gian thẻ hiện trên màn hình) khi gửi Đồng ý.
- [ ] **Step 5: Commit.**

### Task 11: Thẻ Nhắn AI

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/features/chu/NhanAiTab.tsx`
- Modify: `CeoChatPanel` (thuộc tính `chiTinNguoi?: boolean` lọc tin có `nguon === 'he_thong'` và tin chứa mã câu hỏi `q-…`), `src/ai_office/webapp/chu_routes.py` (`POST /api/v5/chu/anh`: nhận tối đa 5 ảnh JPEG/PNG ≤ 10 MB, lưu `dau-vao/anh-chu/<YYYYMMDD-HHMMSS>-<n>.<ext>`, xếp lệnh `chi_dao` "Chủ gửi <n> ảnh mới: <đường dẫn>")
- Test: `pixel-office/webview-ui/test/portalV2NhanAi.test.tsx`, thêm vào `tests/test_46_so_duyet_va_api_chu.py`

**Interfaces:**
- Consumes: hội thoại Trực ban hiện có của `CeoChatPanel`.
- Produces: `NhanAiTab({ ctx, prefill })`.

- [ ] **Step 1: Viết test hỏng** — gợi ý sẵn "Tuần sau đẩy sản phẩm…", "Đăng ít bài hơn", "Đổi giờ đăng", "Tạm nghỉ 1 tuần", "Gửi ảnh sản phẩm mới"; tin "Chủ trả lời trên web câu hỏi q-3ba3d5e65ae6 …" không hiện; nút gửi ảnh có `accept="image/*"`; API ảnh: tệp `.exe` → 400, ảnh hợp lệ → lưu đúng thư mục và 1 lệnh trong hàng đợi.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 12: Một chỗ duyệt trên các trang cũ; video dọn dẹp

**Files:**
- Modify: `pixel-office/webview-ui/src/portal-v2/features/approvals/ApprovalsPage.tsx` (khối đầu "Bài đăng tuần này: N chờ anh/chị đồng ý · Mở Tuần này" từ `/api/v5/chu/cho-duyet`), `src/portal-v2/features/tasks/TasksPage.tsx` (thẻ phiếu có `ma_bai` mở Tuần này thay vì nút Duyệt riêng), `templates/skills/autovideo/tools/flow.md` (mô hình hiện có: Omni Flash 1.2, Veo 3.1 Lite; bỏ Veo 3.1 Fast/Quality), `templates/modules/san-xuat/skills/dung-video-khung-doc/SKILL.md` (lô tuần luôn xuất `ban-dang.mp4` ≤ 9,5 MB, phụ đề không nằm trong 20% đáy khung)
- Test: `pixel-office/webview-ui/test/portalV2MotChoDuyet.test.tsx`, thêm vào `tests/test_39_dung_video_khung_doc.py`

- [ ] **Step 1: Viết test hỏng** — trang Cần duyệt và Kanban hiện cùng số bài chờ như `/cho-duyet`; `flow.md` không còn "Veo 3.1 Fast", có "Omni Flash 1.2"; skill dựng có "≤ 9,5 MB".
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 13: Danh sách người cài đặt, thử tay giai đoạn 0, đóng gói

**Files:**
- Create: `docs/28-cai-dat-tai-cho-va-thu-tay.md` (bảng "Danh sách việc của người cài đặt tại chỗ" của docs/27 + kịch bản thử tay giai đoạn 0 trên Trang phụ: bài ảnh hẹn giờ, thước phim 9,0–9,5 MB hẹn giờ, công tắc nhãn AI, đọc tab Đã đăng, Chrome sau khi ngắt Remote Desktop, khởi động lại VPS)
- Modify: `docs/22-tach-code-va-ban-cai.md` (một dòng cho 1a), `pyproject.toml`, `.claude-plugin/plugin.json` (5.2.0)

- [ ] **Step 1: Viết docs/28; mỗi mục thử có cột "Đạt khi" và "Nếu hỏng".**
- [ ] **Step 2: Chạy toàn bộ test Python và web; lint; `npm run build`; đóng gói bằng `scripts/package_release.py`; kiểm gói (có các tệp mới, khuôn `dang-bai`, bản web có "Trang chính").**
- [ ] **Step 3: Chạy thử `cap-nhat.ps1 -DryRun` lên bản đang chạy; chỉ cài thật khi chủ dự án bảo.**
- [ ] **Step 4: Commit.**

---

## Ngoài giai đoạn này (để 1b, 2, 3)

Đọc số liệu Facebook ra CSV và thẻ Kết quả có số (1b); duyệt cả tuần, mã băm theo lô, lên/xuống mức, chấm điểm loại bài, giọng FPT.AI, trần tín dụng Flow theo tuần (2); Mức 3, đường API Meta, Zalo OA (3).

## Song song và thứ tự

- Thứ tự chạy thật (08/12): 1 → 2 → 3 → 4 → 8 → 4c → 7 → 7b → 7c → 5 (skill theo quy trình 10 bước đã thử) → 6 → 9 → 10 → 11 → 12 → 13.
- Task 1 → 2 → 3; Task 4 và Task 7, 8 làm song song sau Task 1; Task 5 sau Task 2 và 4; Task 6 sau Task 2, 3, 8; Task 9 → 10 → 11 sau Task 2, 3 (web chỉ cần API); Task 12 sau Task 10; Task 13 cuối.
- Giai đoạn 0 (thử tay trên Trang phụ, 09–11/12) chạy song song từ đầu, cần chủ dự án đăng nhập Facebook trên hồ sơ Chrome riêng; kết quả có thể đổi Task 5 (nếu không tải được video qua Chrome thì đường "Gửi bài để tôi tự đăng" thành mặc định cho video).
