# Tích hợp ALL1 WorkFlow, giai đoạn 1 (cài sẵn, đèn, tự mở lại): kế hoạch làm

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sau khi người cài tự cài ALL1 WorkFlow và MCP trên VPS của khách, VanPhongAI nối vào, tự mở lại ứng dụng khi máy khởi động lại, kiểm trạng thái mỗi 30 phút, hiện đèn cho chủ shop và cho chủ bấm "Mở lại ứng dụng làm video" trên web. Kiểu A vẫn tắt.

**Architecture:** Một mô-đun Python `all1_workflow.py` nói chuyện với ứng dụng qua chính máy chủ MCP `tta-videoflow` (trình khách stdio tối giản, chỉ công cụ chỉ đọc, riêng watchdog được `project_open`). Bộ cài gọi lệnh `ai-office videoflow noi` (mô-đun `all1_workflow_cai.py`) để đăng ký MCP cho Claude Code, dời skill TTA, ghi cấu hình. Watchdog 2 phút (`desktop-watch`) mở lại ứng dụng; bước `gac` của vòng tuần kiểm trạng thái và báo người cài đặt; đèn và nút trên trang chủ shop đọc kết quả đó.

**Tech Stack:** Python 3.12 (stdlib, FastAPI, sqlite3, pytest), React 19 + TypeScript (vitest), PowerShell 5.1.

**Spec:** `docs/superpowers/specs/2026-12-09-tich-hop-all1-workflow-design.md` (mục 6.1, 6.2, 9 giai đoạn 1). Giai đoạn 2 (trần tín dụng, chốt hook, chép video, chọn nhân vật, sửa skill) có kế hoạch riêng, viết sau khi có kết quả thử S1–S3 và lõi phiếu kiểu Paperclip đã gộp.

## Global Constraints

- Làm trong worktree riêng, nhánh `all1-workflow-1` tách từ `VanPhongAi`; commit từng task trên nhánh đó, chỉ `git add` đúng tệp của task, không push, không gộp khi chủ dự án chưa bảo. Cuối mỗi commit: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Python test: `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <tệp>` với `AI_OFFICE_DISABLE_HTTP_PUSH=1`. Web: `cd pixel-office/webview-ui; ..\node_modules\.bin\vitest.cmd run <tệp>`.
- Số test mới dùng `test_80` đến `test_84` (các nhánh khác đã dùng tới `test_70`).
- **Rules của ứng dụng:** không đọc, liệt kê, tìm trong thư mục cài đặt, mã nguồn, `.exe`, `.dll`, `automation.json` của TTA VideoFlow và TTA-VideoFlow-MCP; không đọc các gói `All1-*` trong Downloads. Chạy `tta-videoflow-mcp.exe auto` như một máy chủ MCP là được phép. Không gọi `mcp__tta-videoflow__*` từ phiên làm việc trừ khi task ghi rõ.
- Công cụ MCP mã VanPhongAI được gọi: `videoflow_version`, `flow_status`, `flow_get_plan` (mọi nơi) và `project_open` (chỉ watchdog). Không bao giờ `flow_run_plan`, `flow_set_plan`, `flow_run_tool`, `project_create`, xuất, sửa dòng thời gian ở giai đoạn này.
- Không thêm thư viện: trình khách MCP viết bằng stdlib (`subprocess`, `json`, `threading`, `queue`).
- Giờ: dùng `VN_TZ` và `_gio_vn` của `ai_office/bai_tuan.py`.
- Mọi câu cho chủ shop phải qua `thong_bao.loi_ky_thuat(text) == []`; tin cho người cài đặt đi `thong_bao.gui_nguoi_cai_dat`.
- Đường ghi lời của chủ dùng `dependencies=[Depends(chi_chu)]`.
- Công ty không có khoá `video_flow` trong `company.json` thì mọi phần mới (watchdog, gác, đèn, nút) không làm gì và không báo gì.
- `company.json` `video_flow.kieu_a` mặc định `false`; giai đoạn này không có mã nào đặt nó thành `true`.
- Đường dẫn có dấu cách (`Desktop\All1 VideoFlow\...`) luôn truyền bằng danh sách đối số, không ghép chuỗi lệnh.
- **Sống chung với nhánh `giao-viec-paperclip`** (phiên song song, worktree `C:\Code\VanPhongAI-giao-viec`): không sửa tệp nào trong worktree đó. `GET /api/v5/chu/den` giữ đúng bốn khoá `mau`, `cau`, `viec`, `goi` (test `test_chu_routes_khong_doi` của nhánh đó ghim); không đổi hình dạng trả về của đường `/api/v5/chu/*` đang có, chỉ thêm đường mới. Trong `cli.py`, đặt lệnh con `videoflow` ngay sau lệnh con `video` (bộ phân tích ~dòng 447, nhánh xử lý ~dòng 989), xa chỗ nhánh kia thêm lệnh `phieu` (~dòng 566 và ~dòng 1281). Trong docs/28, thêm mục mới ở cuối tệp, không chèn vào danh sách mục 1 mà nhánh kia đang thêm dòng 5a.

## Review Focus

1. **Máy chủ MCP treo, không trả lời:** `trang_thai()` phải trả `mat_ket_noi` trong khoảng `timeout_s` và giết tiến trình con; bước gác và watchdog không bao giờ đứng quá thời hạn đó. Test ở Task 1 (kịch bản `treo`).
2. **`~/.claude.json` hỏng hoặc đang bị Claude ghi:** không bao giờ ghi đè tệp không đọc được; ghi bằng tệp tạm rồi `os.replace`, có bản sao lưu. Test ở Task 2 (`test_noi_mcp_tep_hong_khong_dong`).
3. **Công ty chưa dùng ALL1 WorkFlow:** không có `video_flow` thì không tin nhắn, không đèn, watchdog không mở gì. Test ở Task 3, Task 4.
4. **Tệp cờ khởi động lại hỏng hoặc bấm liên tục:** cờ hỏng coi như không có và không làm hỏng watchdog; bấm lại trong 300 giây bị từ chối với lời thường. Test ở Task 3, Task 5.
5. **Đường dẫn có dấu cách và chữ có dấu:** đường dẫn dự án `...\All1 VideoFlow\Dự án nền` đi nguyên vẹn tới `project_open`. Test ở Task 1 (`test_mo_du_an_duong_dan_co_dau_cach`).

---

### Task 1: Trình khách MCP chỉ đọc và tệp trạng thái (`all1_workflow.py`)

**Files:**
- Create: `src/ai_office/all1_workflow.py`
- Create: `tests/fixtures/mcp_gia_videoflow.py` (máy chủ MCP giả, kịch bản đọc từ biến `MCP_GIA_KICH_BAN`)
- Test: `tests/test_80_all1_workflow.py`

**Interfaces:**
- Produces:
  - `CONG_CU_CHI_DOC: tuple[str, ...] = ("videoflow_version", "flow_status", "flow_get_plan")`
  - `class LoiMcp(RuntimeError)`
  - `tim_mcp_exe() -> Path | None`: biến `TTA_VIDEOFLOW_MCP`, rồi `%USERPROFILE%\TTA-VideoFlow-MCP\tta-videoflow-mcp.exe`.
  - `lenh_mac_dinh() -> list[str] | None`: `[str(exe), "auto"]` hoặc `None`.
  - `goi(ten: str, doi_so: dict | None = None, *, lenh: list[str] | None = None, timeout_s: float = 20.0) -> dict`: chỉ nhận tên trong `CONG_CU_CHI_DOC`, khác thì `ValueError`.
  - `trang_thai(*, lenh: list[str] | None = None, timeout_s: float = 20.0) -> dict` trả `{"trang_thai": "phuc_vu"|"mat_ket_noi"|"can_dang_nhap"|"chua_cai", "open_project": str | None, "logged_in": bool | None, "chi_tiet": str}`.
  - `mo_du_an(path: Path, *, lenh: list[str] | None = None, timeout_s: float = 30.0) -> dict`: gọi `project_open` với `{"path": str(path)}`. Chỉ Task 3 dùng.
  - `cau_hinh_cong_ty(root: Path) -> dict | None`: `company.json["video_flow"]` hoặc `None` (thiếu, hỏng, không phải dict).
  - `doc_cau_hinh_may(home: Path | None = None) -> dict`, `ghi_cau_hinh_may(app: Path, home: Path | None = None) -> Path`: tệp `<home>/config/videoflow.json` = `{"app": "<đường dẫn exe>", "ten_tien_trinh": "<tên exe viết thường>"}`; `home` mặc định `lemo_opuscar.ai_office_home()`.
  - `TRANG_THAI_REL = ".memory/all1-workflow.json"`; `ghi_lan_kiem(root: Path, kq: dict, now: datetime) -> dict` lưu `{"luc", "trang_thai", "chi_tiet", "open_project", "lan_mat_lien_tiep", "luc_mo_app"}` (giữ `luc_mo_app` cũ); `doc_lan_kiem(root: Path) -> dict | None`.
  - `trang_thai_cho_den(root: Path) -> str | None`: `"mat_ket_noi"` khi `lan_mat_lien_tiep >= 2`, `"can_dang_nhap"` khi lần kiểm cuối là vậy, còn lại `None`.

- [ ] **Step 1: Viết máy chủ MCP giả** `tests/fixtures/mcp_gia_videoflow.py`: đọc dòng JSON từ stdin, trả JSON-RPC 2.0 mỗi dòng một tin. `initialize` trả `{"protocolVersion": ..., "capabilities": {"tools": {}}, "serverInfo": {"name": "gia"}}`; bỏ qua `notifications/initialized`; `tools/call` trả `{"content": [{"type": "text", "text": json.dumps(<kết quả>)}]}`. Kịch bản `MCP_GIA_KICH_BAN`: `ok` (window, có `openProject`, `loggedIn` true), `chua_dang_nhap` (`loggedIn` false), `headless` (`mcp.mode` `"headless"`), `khong_du_an` (window, không `openProject`), `treo` (đọc rồi không trả lời), `loi` (`isError: true`, text `"TTA VideoFlow is not open or not serving"`). Ghi mọi lời gọi `tools/call` (tên, đối số) vào tệp `MCP_GIA_NHAT_KY` nếu biến có.

- [ ] **Step 2: Viết test hỏng**

```python
def test_ok_la_phuc_vu(lenh_gia):
    kq = all1_workflow.trang_thai(lenh=lenh_gia("ok"))
    assert kq["trang_thai"] == "phuc_vu" and kq["logged_in"] is True and kq["open_project"]

def test_chua_dang_nhap(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("chua_dang_nhap"))["trang_thai"] == "can_dang_nhap"

def test_headless_va_khong_du_an_la_mat_ket_noi(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("headless"))["trang_thai"] == "mat_ket_noi"
    kq = all1_workflow.trang_thai(lenh=lenh_gia("khong_du_an"))
    assert kq["trang_thai"] == "mat_ket_noi" and kq["open_project"] is None

def test_treo_tra_ve_trong_han(lenh_gia):
    t0 = time.monotonic()
    assert all1_workflow.trang_thai(lenh=lenh_gia("treo"), timeout_s=2)["trang_thai"] == "mat_ket_noi"
    assert time.monotonic() - t0 < 6

def test_loi_cong_cu_la_mat_ket_noi(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("loi"))["trang_thai"] == "mat_ket_noi"

def test_khong_co_exe_la_chua_cai(monkeypatch):
    monkeypatch.setattr(all1_workflow, "lenh_mac_dinh", lambda: None)
    assert all1_workflow.trang_thai()["trang_thai"] == "chua_cai"

def test_goi_tu_choi_cong_cu_ghi():
    for ten in ("flow_run_plan", "flow_set_plan", "flow_run_tool", "project_create", "project_open"):
        with pytest.raises(ValueError):
            all1_workflow.goi(ten)

def test_trang_thai_chi_goi_cong_cu_chi_doc(lenh_gia, tmp_path):
    all1_workflow.trang_thai(lenh=lenh_gia("ok", nhat_ky=tmp_path / "nk.jsonl"))
    goi = [json.loads(x)["ten"] for x in (tmp_path / "nk.jsonl").read_text(encoding="utf-8").splitlines()]
    assert set(goi) <= set(all1_workflow.CONG_CU_CHI_DOC)

def test_mo_du_an_duong_dan_co_dau_cach(lenh_gia, tmp_path):
    p = tmp_path / "All1 VideoFlow" / "Dự án nền"
    all1_workflow.mo_du_an(p, lenh=lenh_gia("ok", nhat_ky=tmp_path / "nk.jsonl"))
    dong = json.loads((tmp_path / "nk.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert dong == {"ten": "project_open", "doi_so": {"path": str(p)}}

def test_lan_mat_lien_tiep_va_den(tmp_path):
    now = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
    mat = {"trang_thai": "mat_ket_noi", "chi_tiet": "x", "open_project": None, "logged_in": None}
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now)
    assert all1_workflow.trang_thai_cho_den(tmp_path) is None
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now + timedelta(minutes=30))
    assert all1_workflow.trang_thai_cho_den(tmp_path) == "mat_ket_noi"
    all1_workflow.ghi_lan_kiem(tmp_path, {**mat, "trang_thai": "phuc_vu"}, now + timedelta(minutes=60))
    assert all1_workflow.doc_lan_kiem(tmp_path)["lan_mat_lien_tiep"] == 0

def test_cau_hinh_cong_ty_thieu_hoac_hong(tmp_path):
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) is None
    (tmp_path / "company.json").write_text("{hỏng", encoding="utf-8")
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) is None
```

Fixture `lenh_gia(kich_ban, nhat_ky=None)` trả `[sys.executable, "tests/fixtures/mcp_gia_videoflow.py"]` và đặt biến môi trường qua `monkeypatch.setenv` (hàm `goi` truyền `os.environ` cho tiến trình con).

- [ ] **Step 3: Chạy test, phải hỏng.** Run: `pytest tests/test_80_all1_workflow.py` → FAIL (`ModuleNotFoundError: ai_office.all1_workflow`).

- [ ] **Step 4: Viết `src/ai_office/all1_workflow.py`** theo Interfaces. Trình khách stdio: `subprocess.Popen(lenh, stdin=PIPE, stdout=PIPE, stderr=DEVNULL, text=True, encoding="utf-8", creationflags=CREATE_NO_WINDOW trên Windows)`; tin là JSON-RPC 2.0 mỗi dòng một tin; trình tự `initialize` (protocolVersion `"2025-06-18"`, `clientInfo` `{"name": "vanphongai", "version": "1"}`) → `notifications/initialized` → các `tools/call`; đọc stdout bằng luồng phụ + `queue.Queue` để có hạn chờ; hết hạn hoặc lỗi thì `kill()` và ném `LoiMcp`; bỏ qua dòng không phải JSON và tin không có `id` khớp. Kết quả công cụ: `json.loads(content[0]["text"])`; `isError` thì `LoiMcp(text)`. `trang_thai` mở **một** tiến trình cho cả `videoflow_version` và `flow_status` (hàm nội bộ nhận danh sách lời gọi). Ánh xạ: không có lệnh → `chua_cai`; `LoiMcp` → `mat_ket_noi`; `mcp.mode != "window"` hoặc thiếu `"flow"` trong `capabilities` hoặc không có `openProject` → `mat_ket_noi`; `flow_status["loggedIn"]` không phải `True` → `can_dang_nhap`; còn lại `phuc_vu`. `mo_du_an` dùng cùng trình khách nhưng qua cổng riêng cho phép đúng `project_open`. Ghi tệp trạng thái bằng tệp tạm + `os.replace`.

- [ ] **Step 5: Chạy test, phải qua.** Run: `pytest tests/test_80_all1_workflow.py` → PASS.

- [ ] **Step 6: Commit** `src/ai_office/all1_workflow.py`, `tests/fixtures/mcp_gia_videoflow.py`, `tests/test_80_all1_workflow.py` — `feat(videoflow): trình khách MCP chỉ đọc và tệp trạng thái ALL1 WorkFlow`.

---

### Task 2: Nối VanPhongAI vào ứng dụng lúc cài (`ai-office videoflow noi`, `cai-dat.ps1`)

**Files:**
- Create: `src/ai_office/all1_workflow_cai.py`
- Modify: `src/ai_office/cli.py` (lệnh con `videoflow` với `noi` và `trang-thai`, đặt ngay sau lệnh con `video`)
- Modify: `deploy/windows-vps/cai-dat.ps1` (`Show-KiemVideoflow` đổi lời; hàm mới `Invoke-NoiVideoflow`; tham số `-AppVideoflow`, `-GiuSkillTta`)
- Test: `tests/test_81_all1_workflow_cai.py`; sửa `tests/test_44_all1_workflow_flow.py` nếu nó ghim lời "chỉ kiểm" cũ

**Interfaces:**
- Consumes: `all1_workflow.ghi_cau_hinh_may`, `all1_workflow.tim_mcp_exe`, `desktop_watchdog.active_workspace`.
- Produces:
  - `noi_mcp_claude_code(claude_json: Path, exe: Path, *, dry_run: bool = False) -> str`: `"da_co"` | `"da_them"` | `"loi_doc"`. Thêm `mcpServers["tta-videoflow"] = {"type": "stdio", "command": str(exe), "args": ["auto"], "env": {}}`; sao lưu `claude_json.with_name(".claude.json.bak-vanphong-<YYYYmmddHHMMSS>")` trước khi ghi; ghi tệp tạm cùng thư mục rồi `os.replace`; đọc không được thì không ghi.
  - `doi_skill_tta(skills_dir: Path, luu_tru: Path, *, dry_run: bool = False) -> list[str]`: dời những thư mục có trong `("tta-flow", "autovideo", "humanizer")` sang `luu_tru` (tạo nếu chưa có); trả tên đã dời.
  - `tao_thu_muc_lam_viec(goc: Path, slug: str, *, dry_run: bool = False) -> Path`: `goc/slug` có `du-an/` và `xuat/`.
  - `ghi_video_flow_cong_ty(root: Path, thu_muc: Path, *, dry_run: bool = False) -> dict`: đặt `company.json["video_flow"] = {"kieu_a": <giữ giá trị cũ, mặc định False>, "thu_muc": str(thu_muc)}`, giữ mọi khoá khác.
  - `noi(*, root: Path | None, app: Path | None, giu_skill_tta: bool, dry_run: bool, profile: Path, home: Path) -> dict` trả `{"mcp": ..., "skill_da_doi": [...], "app": str | None, "thu_muc": str | None, "du_an_nen": bool, "viec_tay": [str, ...]}`. `slug` = `company.json["slug"]` hoặc `root.name`; `goc` = `profile / "VanPhongAI-Flow"`; `luu_tru` = `home / "luu-tru" / f"skill-tta-{YYYYmmdd}"`. `du_an_nen` là `(thu_muc / "du-an" / "nen").is_dir()`; chưa có thì thêm vào `viec_tay` câu "Mở ALL1 WorkFlow, tạo dự án tên nen trong <thu_muc>\du-an, để cửa sổ ở dự án đó". `app` thiếu hoặc không tồn tại thì thêm câu đưa `-AppVideoflow`.
  - CLI: `ai-office videoflow noi [--workspace P] [--app P] [--giu-skill-tta] [--dry-run]` in JSON của `noi`; `ai-office videoflow trang-thai` in JSON của `all1_workflow.trang_thai()`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_noi_mcp_them_khi_thieu_va_giu_khoa_khac(tmp_path):
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"projects": {"a": 1}, "mcpServers": {"khac": {"command": "x"}}}), encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, Path(r"C:\U\TTA-VideoFlow-MCP\tta-videoflow-mcp.exe")) == "da_them"
    d = json.loads(cj.read_text(encoding="utf-8"))
    assert d["projects"] == {"a": 1} and "khac" in d["mcpServers"]
    assert d["mcpServers"]["tta-videoflow"]["args"] == ["auto"]
    assert list(tmp_path.glob(".claude.json.bak-vanphong-*"))

def test_noi_mcp_da_co_khong_ghi(tmp_path): ...  # mtime không đổi, trả "da_co"

def test_noi_mcp_tep_hong_khong_dong(tmp_path):
    cj = tmp_path / ".claude.json"; cj.write_text("{hỏng", encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, Path("x.exe")) == "loi_doc"
    assert cj.read_text(encoding="utf-8") == "{hỏng"

def test_dry_run_khong_ghi_gi(tmp_path): ...  # noi(..., dry_run=True): không tệp, thư mục nào mới

def test_doi_skill_tta_chi_ba_ten(tmp_path):
    for t in ("tta-flow", "autovideo", "humanizer", "khac"):
        (tmp_path / "skills" / t).mkdir(parents=True)
    da = all1_workflow_cai.doi_skill_tta(tmp_path / "skills", tmp_path / "luu")
    assert sorted(da) == ["autovideo", "humanizer", "tta-flow"]
    assert (tmp_path / "skills" / "khac").is_dir() and (tmp_path / "luu" / "tta-flow").is_dir()

def test_ghi_video_flow_giu_kieu_a_cu(tmp_path):
    (tmp_path / "company.json").write_text(json.dumps({"slug": "all1", "video_flow": {"kieu_a": True}}), encoding="utf-8")
    all1_workflow_cai.ghi_video_flow_cong_ty(tmp_path, tmp_path / "VanPhongAI-Flow" / "all1")
    assert json.loads((tmp_path / "company.json").read_text(encoding="utf-8"))["video_flow"]["kieu_a"] is True

def test_noi_cong_ty_moi_kieu_a_false_va_viec_tay(tmp_path): ...  # chưa có du-an/nen -> du_an_nen False, viec_tay có "dự án tên nen"

def test_noi_giu_skill_tta(tmp_path): ...  # giu_skill_tta=True -> skill_da_doi == []
```

- [ ] **Step 2: Chạy test, phải hỏng.** Run: `pytest tests/test_81_all1_workflow_cai.py` → FAIL (mô-đun chưa có).

- [ ] **Step 3: Viết `all1_workflow_cai.py` và lệnh CLI** theo Interfaces; `noi` gọi `all1_workflow.ghi_cau_hinh_may(app)` khi `app` tồn tại.

- [ ] **Step 4: Chạy test, phải qua.** Run: `pytest tests/test_81_all1_workflow_cai.py tests/test_44_all1_workflow_flow.py` → PASS.

- [ ] **Step 5: Sửa `cai-dat.ps1`.** `Show-KiemVideoflow` đổi tiêu đề thành "videoflow : kiểm và nối vào VanPhongAI (người cài tự cài ứng dụng và MCP)", bỏ câu "dùng xong nên tắt" (chủ dự án chọn bật sẵn), giữ phần in. Hàm mới `Invoke-NoiVideoflow` chạy ngay sau đó khi `-Phan videoflow`: tìm lối tắt `*VideoFlow*.lnk` hoặc `*WorkFlow*.lnk` trong `"$env:APPDATA\Microsoft\Windows\Start Menu\Programs"` và `"$env:ProgramData\Microsoft\Windows\Start Menu\Programs"` (đệ quy), đọc `TargetPath` bằng `WScript.Shell` (chỉ đọc lối tắt, không đọc thư mục cài); `-AppVideoflow` thắng lối tắt; rồi chạy `& <python venv> -m ai_office.cli videoflow noi --app <đường dẫn> [--giu-skill-tta] [--dry-run nếu -DryRun]` và in từng dòng `viec_tay`.

- [ ] **Step 6: Kiểm tay bản PowerShell.** Run: `powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Phan videoflow -DryRun -GiuSkillTta` → in đường dẫn ứng dụng tìm được (hoặc câu đưa `-AppVideoflow`), JSON của `noi` với `"mcp": "da_co"` trên VPS này, không tệp nào đổi (`git status` sạch, `~/.claude.json` không đổi mtime).

- [ ] **Step 7: Commit** `src/ai_office/all1_workflow_cai.py`, `src/ai_office/cli.py`, `deploy/windows-vps/cai-dat.ps1`, `tests/test_81_all1_workflow_cai.py` (và `tests/test_44_all1_workflow_flow.py` nếu sửa) — `feat(videoflow): nối VanPhongAI vào ALL1 WorkFlow lúc cài`.

---

### Task 3: Watchdog tự mở lại ứng dụng và dự án

**Files:**
- Modify: `src/ai_office/all1_workflow.py` (thêm hàm watchdog và tệp cờ)
- Modify: `src/ai_office/desktop_watchdog.py` (`run_once` gọi thêm, lỗi không làm hỏng phần Claude Desktop)
- Test: `tests/test_82_all1_workflow_watchdog.py`

**Interfaces:**
- Consumes: Task 1 (`cau_hinh_cong_ty`, `doc_cau_hinh_may`, `trang_thai`, `mo_du_an`, `ghi_lan_kiem`, `doc_lan_kiem`).
- Produces:
  - `CO_REL = ".memory/khoi-dong-lai-workflow.json"`, `CACH_BAM_GIAY = 300`, `MO_APP_CACH_GIAY = 300`.
  - `dat_co_khoi_dong_lai(root: Path, now: datetime, nguoi: str = "chu") -> tuple[bool, str]`: ghi `{"luc_bam": iso, "nguoi": ..., "xu_ly": None}`; từ chối `(False, "Em vừa mở lại lúc HH:MM, anh/chị chờ vài phút rồi bấm lại giúp em.")` khi `luc_bam` cũ chưa quá 300 giây.
  - `doc_co(root: Path) -> dict | None` (tệp hỏng → `None`).
  - `du_an_gan_nhat(thu_muc: Path) -> Path | None`: thư mục con mới sửa nhất trong `thu_muc/"du-an"`, ưu tiên `nen` khi không còn thư mục nào khác.
  - `vong_watchdog(root: Path, now: datetime, *, bang_tien_trinh: dict | None = None, mo_app: Callable[[Path], None] | None = None, dong_app: Callable[[str], None] | None = None, lenh_mcp: list[str] | None = None) -> dict` trả `{"viec": "bo_qua"|"khoi_dong_lai"|"mo_app"|"mo_du_an"|"on", "ghi_chu": str}`. Thứ tự: không có `video_flow` hoặc cấu hình máy thiếu `app` → `bo_qua`; cờ chưa xử lý → `dong_app(ten_tien_trinh)`, `mo_app(app)`, ghi `xu_ly` và `luc_mo_app` → `khoi_dong_lai`; không có tiến trình tên `ten_tien_trinh` (so chữ thường với bảng `ai_office.hooks.proc_watch._process_table()`) và lần mở trước đã quá `MO_APP_CACH_GIAY` → mở → `mo_app`; ứng dụng mới mở trong 10 phút → `trang_thai()`, nếu `open_project` là `None` và lý do không phải `chua_cai` → `mo_du_an(du_an_gan_nhat(...))` → `mo_du_an`; còn lại `on`.
  - `dong_app` mặc định: `taskkill /IM <tên>` (đóng êm), chờ tối đa 10 giây, còn chạy thì `taskkill /F /IM <tên>`. `mo_app` mặc định: `subprocess.Popen([str(app)], cwd=app.parent)`.

- [ ] **Step 1: Viết test hỏng** (truyền `bang_tien_trinh`, `mo_app`, `dong_app` giả; không chạy tiến trình thật)

```python
def test_khong_video_flow_bo_qua(tmp_path): assert vong(tmp_path)["viec"] == "bo_qua"
def test_ung_dung_tat_thi_mo(cong_ty, cau_hinh_may): assert vong(cong_ty, bang={})["viec"] == "mo_app"
def test_khong_mo_lai_lien_tuc(cong_ty, cau_hinh_may): ...  # lần 2 sau 60 giây, vẫn chưa thấy tiến trình -> không gọi mo_app lần nữa
def test_co_khoi_dong_lai_dong_roi_mo_va_ghi_xu_ly(cong_ty, cau_hinh_may): ...  # thứ tự gọi ["dong", "mo"], doc_co()["xu_ly"] có giờ
def test_co_hong_bi_bo_qua(cong_ty, cau_hinh_may):
    (cong_ty / ".memory" / "khoi-dong-lai-workflow.json").write_text("{hỏng", encoding="utf-8")
    assert vong(cong_ty, bang={1: (0, "tta videoflow.exe")})["viec"] in {"on", "mo_du_an"}
def test_bam_lai_trong_5_phut_bi_tu_choi(cong_ty):
    now = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
    assert all1_workflow.dat_co_khoi_dong_lai(cong_ty, now)[0] is True
    ok, ly_do = all1_workflow.dat_co_khoi_dong_lai(cong_ty, now + timedelta(seconds=120))
    assert ok is False and thong_bao.loi_ky_thuat(ly_do) == []
def test_vua_mo_khong_co_du_an_thi_mo_du_an(cong_ty, cau_hinh_may, lenh_gia): ...  # MCP giả "khong_du_an" -> viec "mo_du_an", nhật ký có project_open
def test_watchdog_desktop_khong_hong_khi_workflow_loi(monkeypatch, ws): ...  # vong_watchdog ném lỗi -> run_once vẫn trả plan có "viec" của Claude Desktop và có khoá "workflow" chứa lỗi
```

- [ ] **Step 2: Chạy test, phải hỏng.** Run: `pytest tests/test_82_all1_workflow_watchdog.py` → FAIL.

- [ ] **Step 3: Viết các hàm trong `all1_workflow.py`** theo Interfaces; trong `desktop_watchdog.run_once`, sau khi xử lý Claude Desktop và khi không `dry_run`, gọi `vong_watchdog(root, now_vn)` trong `try/except Exception` và đặt kết quả (hoặc `{"viec": "loi", "ghi_chu": tên lỗi}`) vào `plan["workflow"]`.

- [ ] **Step 4: Chạy test, phải qua.** Run: `pytest tests/test_82_all1_workflow_watchdog.py tests/test_80_all1_workflow.py` và các test watchdog hiện có (`grep -l desktop_watchdog tests/*.py`) → PASS.

- [ ] **Step 5: Thử thật trên VPS này (cần chủ dự án đồng ý trước, vì đóng mở ứng dụng đang dùng).** Hỏi chủ dự án; được đồng ý thì: `ai-office videoflow noi --app <đường dẫn exe> --giu-skill-tta`, đóng ứng dụng, chạy `ai-office desktop-watch` hai lần cách nhau 1 phút, rồi `ai-office videoflow trang-thai`. Ghi vào mục 12 của spec (việc S2): ứng dụng có tự mở lại dự án cuối không, `mo_du_an` có đưa cửa sổ về dự án không. Không được đồng ý thì ghi "chưa thử" và để Task 6 làm lúc cài khách.

- [ ] **Step 6: Commit** `src/ai_office/all1_workflow.py`, `src/ai_office/desktop_watchdog.py`, `tests/test_82_all1_workflow_watchdog.py` (và spec nếu đã ghi S2) — `feat(videoflow): watchdog mở lại ALL1 WorkFlow và dự án`.

---

### Task 4: Người gác kiểm mỗi 30 phút, báo người cài đặt, đèn cho chủ shop

**Files:**
- Modify: `src/ai_office/vong_tuan.py` (`_gac_workflow` thêm vào danh sách của `_gac`)
- Modify: `src/ai_office/den_trang_thai.py` (`tinh_den` thêm trạng thái ALL1 WorkFlow)
- Test: `tests/test_83_all1_workflow_den.py`

**Interfaces:**
- Consumes: Task 1 (`cau_hinh_cong_ty`, `trang_thai`, `ghi_lan_kiem`, `trang_thai_cho_den`); `thong_bao.gui_nguoi_cai_dat`; `den_trang_thai._nguoi_cai_dat`, `_da_bao`.
- Produces:
  - `vong_tuan._gac_workflow(root, conn, now, st, viec) -> None`: không có `video_flow` → không làm gì. Có thì `trang_thai()` → `ghi_lan_kiem`; báo người cài đặt **một lần mỗi đợt** (khoá `st["su_co_workflow"]`, cùng cách `_gac_su_co`) khi `trang_thai_cho_den` là `"mat_ket_noi"` hoặc `"can_dang_nhap"`, hoặc khi lần kiểm cuối là `"chua_cai"` (không lên đèn chủ shop, chỉ báo người cài: `"Công ty đã khai video_flow nhưng máy không có máy chủ MCP tta-videoflow. Cần cài lại gói MCP của TTA rồi chạy cai-dat.ps1 -Phan videoflow."`); hết đợt thì xoá khoá để lần sau báo lại. Tin: `"ALL1 WorkFlow không phục vụ hai lần kiểm liền (<chi_tiet>). Watchdog đang mở lại; cần xem máy nếu còn."` / `"ALL1 WorkFlow báo Google Flow chưa đăng nhập. Cần chủ shop đăng nhập lại qua điều khiển từ xa (chủ shop tự gõ mật khẩu)."`
  - `den_trang_thai._den_workflow(root: Path, goi, xung_ho) -> dict | None`: `None` khi không có `video_flow` hoặc `trang_thai_cho_den` là `None`. Màu: `"do"` khi `video_flow.kieu_a` là `True`, không thì `"vang"`. `mat_ket_noi` → `{"cau": "Ứng dụng làm video đang không chạy", "viec": {"nhan": "Mở lại ứng dụng làm video", "the": "khoi-dong-lai-workflow"}, "goi": None}`; `can_dang_nhap` → `{"cau": f"Cần đăng nhập lại tài khoản Google để làm video, {_da_bao(goi, xung_ho)}", "viec": None, "goi": goi}`.
  - Thứ tự trong `tinh_den`: tạm dừng → Facebook → máy hỏng → **đèn ALL1 WorkFlow màu đỏ** → bài chờ (vàng) → **đèn ALL1 WorkFlow màu vàng** → bài chưa chắc đã hẹn → xanh.

- [ ] **Step 1: Viết test hỏng**

```python
def test_cong_ty_khong_video_flow_khong_den_khong_tin(conn, tmp_path, monkeypatch): ...  # tinh_den xanh; gui_nguoi_cai_dat không được gọi
def test_mat_ket_noi_mot_lan_chua_len_den(conn, cong_ty_flow): ...
def test_mat_ket_noi_hai_lan_den_vang_co_nut(conn, cong_ty_flow):
    d = tinh_den(conn, cong_ty_flow, NOW)
    assert d["mau"] == "vang" and d["viec"] == {"nhan": "Mở lại ứng dụng làm video", "the": "khoi-dong-lai-workflow"}
def test_kieu_a_bat_thi_do(conn, cong_ty_flow_kieu_a): assert tinh_den(...)["mau"] == "do"
def test_bai_cho_duyet_dung_truoc_den_vang_workflow(conn, cong_ty_flow, bai_cho): assert "bài chờ" in tinh_den(...)["cau"]
def test_can_dang_nhap_co_goi_nguoi_cai_dat(conn, cong_ty_flow): ...  # cau chứa "đã được báo", goi là người cài đặt
def test_cau_cho_chu_khong_co_tu_ky_thuat(conn, cong_ty_flow):
    for tt in ("mat_ket_noi", "can_dang_nhap"):
        assert thong_bao.loi_ky_thuat(den_cho(tt)["cau"] + " " + str(den_cho(tt).get("viec"))) == []
def test_gac_bao_nguoi_cai_dat_mot_lan_moi_dot(conn, cong_ty_flow, monkeypatch): ...  # 3 lần gác mất kết nối -> 1 tin; phục vụ lại; mất lần nữa -> tin thứ 2
def test_gac_workflow_loi_khong_lam_hong_gac(conn, cong_ty_flow, monkeypatch): ...  # trang_thai ném lỗi -> _gac vẫn chạy các phần khác, loi có "workflow"
def test_chua_cai_chi_bao_nguoi_cai_khong_len_den(conn, cong_ty_flow, monkeypatch): ...  # trang_thai "chua_cai" -> 1 tin người cài, tinh_den không đổi màu vì workflow
```

`cong_ty_flow`: công ty thử có `company.json` `video_flow` và `.memory/all1-workflow.json` dựng sẵn; `monkeypatch` thay `all1_workflow.trang_thai` để không chạy tiến trình.

- [ ] **Step 2: Chạy test, phải hỏng.** Run: `pytest tests/test_83_all1_workflow_den.py` → FAIL.

- [ ] **Step 3: Viết `_gac_workflow` và `_den_workflow`** theo Interfaces; thêm `("workflow", _gac_workflow)` vào danh sách của `_gac` (sau `"su-co"`).

- [ ] **Step 4: Chạy test, phải qua.** Run: `pytest tests/test_83_all1_workflow_den.py tests/test_47_den_trang_thai.py tests/test_50_vong_tuan.py` → PASS.

- [ ] **Step 5: Commit** `src/ai_office/vong_tuan.py`, `src/ai_office/den_trang_thai.py`, `tests/test_83_all1_workflow_den.py` — `feat(videoflow): người gác kiểm ALL1 WorkFlow, đèn cho chủ shop`.

---

### Task 5: Nút "Mở lại ứng dụng làm video" trên web

**Files:**
- Modify: `src/ai_office/webapp/chu_routes.py` (`POST /api/v5/chu/khoi-dong-lai-workflow`)
- Modify: `pixel-office/webview-ui/src/portal-v2/features/chu/chuApi.ts` (`CHU_KHOI_DONG_LAI_API`, `khoiDongLaiWorkflow`)
- Modify: `pixel-office/webview-ui/src/portal-v2/features/chu/useTheParam.ts` (`hanhDongTuViec` thêm loại `khoi-dong-lai`)
- Modify: `pixel-office/webview-ui/src/portal-v2/features/chu/ChuHomePage.tsx` (`onViec`)
- Test: `tests/test_84_all1_workflow_nut.py`, `pixel-office/webview-ui/test/portalV2KhoiDongLaiWorkflow.test.tsx`

**Interfaces:**
- Consumes: Task 3 (`dat_co_khoi_dong_lai`), `chi_chu`.
- Produces:
  - `POST /api/v5/chu/khoi-dong-lai-workflow`, `dependencies=[Depends(chi_chu)]`, thân rỗng. Công ty không có `video_flow` → 404 `{"detail": "Văn phòng này chưa dùng ứng dụng làm video."}`. Bị từ chối vì bấm lại sớm → 429 với `detail` là lý do của `dat_co_khoi_dong_lai`. Được → `{"ok": True, "cau": "Em đang mở lại ứng dụng, khoảng 2–3 phút là xong."}`.
  - `export const CHU_KHOI_DONG_LAI_API = '/api/v5/chu/khoi-dong-lai-workflow'`; `export function khoiDongLaiWorkflow(fetchImpl: typeof fetch = fetch)` (dùng `postJson` có sẵn, thân `{}`).
  - `hanhDongTuViec(the)` trả `{ loai: 'khoi-dong-lai' }` khi `the === 'khoi-dong-lai-workflow'`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_khong_tieu_de_chu_bi_tu_choi(client_flow): assert client_flow.post(URL).status_code in (401, 403)
def test_bam_duoc_ghi_co(client_flow, hdr_chu, cong_ty_flow):
    r = client_flow.post(URL, headers=hdr_chu); assert r.status_code == 200 and r.json()["ok"] is True
    assert all1_workflow.doc_co(cong_ty_flow)["xu_ly"] is None
def test_bam_lai_ngay_429_loi_thuong(client_flow, hdr_chu):
    client_flow.post(URL, headers=hdr_chu); r = client_flow.post(URL, headers=hdr_chu)
    assert r.status_code == 429 and thong_bao.loi_ky_thuat(r.json()["detail"]) == []
def test_cong_ty_chua_dung_404(client_khong_flow, hdr_chu): assert client_khong_flow.post(URL, headers=hdr_chu).status_code == 404
```

(Dựng `client_*` và `hdr_chu` theo mẫu của `tests/test_53_chi_chu_duyet.py`.)

```tsx
it('bấm nút trên đèn gọi đường khởi động lại rồi tải lại đèn', async () => { ... expect(fetchMock).toHaveBeenCalledWith('/api/v5/chu/khoi-dong-lai-workflow', expect.objectContaining({ method: 'POST' })) });
it('429 thì hiện lời từ máy chủ', async () => { ... expect(await screen.findByText(/chờ vài phút/)).toBeInTheDocument() });
it('hanhDongTuViec nhận khoi-dong-lai-workflow', () => { expect(hanhDongTuViec('khoi-dong-lai-workflow')).toEqual({ loai: 'khoi-dong-lai' }) });
```

- [ ] **Step 2: Chạy test, phải hỏng.** Run: `pytest tests/test_84_all1_workflow_nut.py` và `vitest.cmd run test/portalV2KhoiDongLaiWorkflow.test.tsx` → FAIL.

- [ ] **Step 3: Viết đường web và phần giao diện** theo Interfaces. Trong `onViec`: loại `khoi-dong-lai` thì `setDangBan(true)`, gọi `khoiDongLaiWorkflow()`, hiện `res.data.cau` hoặc `res.data.detail` bằng `setGhiChu`, `await taiLai()`, `setDangBan(false)`; loại `chay-lai` giữ nguyên như cũ.

- [ ] **Step 4: Chạy test, phải qua.** Run: hai lệnh ở Step 2 cùng `tests/test_53_chi_chu_duyet.py` và `vitest.cmd run test/portalV2ChuHome.test.tsx` → PASS.

- [ ] **Step 5: Commit** các tệp của task — `feat(videoflow): nút mở lại ứng dụng làm video trên trang chủ shop`.

---

### Task 6: Kiểm máy `--muc flow` đọc trạng thái thật, tài liệu cài tại chỗ

**Files:**
- Modify: `templates/skills/autovideo/scripts/kiem_moi_truong.py` (`kiem_flow`)
- Modify: `docs/28-cai-dat-tai-cho-va-thu-tay.md` (mục mới cuối tệp), `docs/26-thiet-ke-video-va-dang-bai.md` (mục 12, một dòng tiến độ), `docs/superpowers/specs/2026-12-09-tich-hop-all1-workflow-design.md` (mục 12 nếu Task 3 Step 5 chưa ghi)
- Test: thêm vào `tests/test_44_all1_workflow_flow.py`

**Interfaces:**
- Consumes: Task 1 (`trang_thai`, `cau_hinh_cong_ty`), `desktop_watchdog.active_workspace`.
- Produces: `kiem_flow()` thêm, **chỉ khi `import ai_office.all1_workflow` được** (chạy trong venv VanPhongAI), ba dòng: `"ALL1 WorkFlow đang phục vụ"` (bắt buộc; `ok` khi `trang_thai` là `phuc_vu` hoặc `can_dang_nhap`; `chi_tiet` là `chi_tiet` của `trang_thai`), `"Google Flow đã đăng nhập"` (bắt buộc; `ok` khi `logged_in is True`), `"Thư mục làm việc ALL1 WorkFlow"` (không bắt buộc; `ok` khi `video_flow.thu_muc` của công ty đang hoạt động tồn tại và có `du-an/nen`). Dòng skill TTA mức máy đổi `cach_cai` thành "chạy cai-dat.ps1 -Phan videoflow (dời sang lưu trữ), máy của chủ dự án thêm -GiuSkillTta". Import hỏng thì bỏ qua ba dòng, không lỗi.

- [ ] **Step 1: Viết test hỏng**: `test_kiem_flow_co_ba_dong_trang_thai_khi_co_ai_office` (monkeypatch `all1_workflow.trang_thai` trả `phuc_vu`/`logged_in` True → ba dòng `ok`), `test_kiem_flow_chua_dang_nhap_bat_buoc_hong` (trả `can_dang_nhap` → dòng đăng nhập `ok` False, `bat_buoc` True), `test_kiem_flow_khong_ai_office_van_chay` (giả lập `ImportError` → không có ba dòng, không ném lỗi).

- [ ] **Step 2: Chạy test, phải hỏng.** Run: `pytest tests/test_44_all1_workflow_flow.py` → FAIL ở ba test mới.

- [ ] **Step 3: Sửa `kiem_flow`** theo Interfaces.

- [ ] **Step 4: Chạy test, phải qua.** Run: `pytest tests/test_44_all1_workflow_flow.py tests/test_13*.py` → PASS (test_13 đếm script của `autovideo/scripts/`: số script không đổi).

- [ ] **Step 5: Sửa tài liệu.** docs/28 thêm mục mới ở cuối tệp, "## ALL1 WorkFlow: việc của người cài đặt tại chỗ", theo thứ tự: cài ứng dụng ALL1 WorkFlow và gói MCP của TTA; mở ứng dụng, tạo dự án `nen` trong `%USERPROFILE%\VanPhongAI-Flow\<mã công ty>\du-an`; bật Cài đặt > Tự động hóa > Script và ứng dụng và nói với chủ shop một câu: "Khi bật, chương trình khác trên máy này cũng điều khiển được ứng dụng bằng tài khoản Google đang đăng nhập; máy chỉ dùng cho văn phòng nên để bật"; chủ shop tự gõ mật khẩu đăng nhập Google Flow (tài khoản Google AI Plus đứng tên shop); chạy `cai-dat.ps1 -Phan videoflow`; chạy `ai-office video check-env --muc flow` phải xanh; khởi động lại VPS một lần và xem ứng dụng tự mở lại (đèn không đỏ sau 5 phút). Thêm dòng "Đăng nhập lại Google" vào phần việc khách gọi người cài: chủ shop dùng ứng dụng điều khiển từ xa trên điện thoại (như Facebook, docs/27 quyết định 9). docs/26 mục 12 thêm một dòng tiến độ trỏ tới spec này.

- [ ] **Step 6: Chạy cả bộ test Python.** Run: `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` → không có test hỏng mới so với nhánh `VanPhongAi` (ghi số đạt/hỏng vào báo cáo task).

- [ ] **Step 7: Commit** các tệp của task — `feat(videoflow): check-env đọc trạng thái ALL1 WorkFlow; hướng dẫn cài tại chỗ`.
