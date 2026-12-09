# Giao việc kiểu Paperclip, kế hoạch 1: lõi phiếu phía máy chủ

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Máy chủ Python có đủ lõi phiếu kiểu Paperclip:
- 7 trạng thái hiển thị, độ ưu tiên;
- chủ tạo và giao phiếu cho bất kỳ vai nào;
- bình luận, hoạt động, dự án, mục tiêu;
- API `/api/v6`;
- hàm chuyển dữ liệu phiếu cũ.

Giao diện và cách AI làm việc **chưa đổi**.

**Architecture:**
- Mở rộng bảng `office_tasks` đang có, chứ không tạo bảng phiếu thứ hai. Như vậy mọi hàm đang chạy (`submit_peer_review`, `apply_ceo_approval_to_task`, `move_task_kanban_status`, `chat_router`, `chu_routes`) vẫn dùng được nguyên.
- Trạng thái kiểu Paperclip là lớp ánh xạ từ trạng thái nội bộ. Hoạt động được ghi bằng trigger SQLite, nên mọi đường đổi trạng thái đều được ghi.
- Trong kế hoạch này, tệp `tasks/*.md` vẫn là nơi AI ghi, và `sync_markdown_task_tickets` vẫn đọc tệp vào bảng. Vì vậy mỗi lần chủ đổi gì trên web, máy chủ sửa đúng dòng tương ứng trong tệp để lần đọc sau không ghi đè ngược. Việc lật chiều (bảng là nguồn duy nhất, tệp là bản sao) thuộc kế hoạch 2.

**Tech Stack:**
- Python 3.12, FastAPI, SQLite (`sqlite3`, `row_factory = sqlite3.Row`), PyYAML, pytest.
- Không thêm thư viện.

**Spec:** [docs/superpowers/specs/2026-12-09-giao-viec-kieu-paperclip-design.md](../specs/2026-12-09-giao-viec-kieu-paperclip-design.md). Đọc mục 5.1, 5.2, 5.4, 5.5 (phần "Ánh xạ nguồn"), 5.7 và 5.8.

## Global Constraints

**Nơi làm và lệnh chạy**
- Làm trên nhánh `giao-viec-paperclip`, trong worktree riêng tạo từ `VanPhongAi`. Không gộp vào `VanPhongAi` trước khi cả 3 kế hoạch xong (spec mục 7).
- Không đụng `C:\CongTyAI`, bản cài `C:\VanPhongAI-v5.1.5`, `C:\all1-*`, các task `ALL1 Monitor` / `ALL1-Ecosystem-24x7`. Không đăng ký task Windows thật.
- Lệnh test:
  ```
  $env:PYTHONPATH='<worktree>\src'; $env:AI_OFFICE_DISABLE_HTTP_PUSH='1'; C:\Code\VanPhongAI\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <tệp test>
  ```
  - Cả bộ test chạy khoảng 10 phút và ghi đè `verification/screenshots/*.png`. Chạy xong thì khôi phục bằng `git checkout -- verification/screenshots`.
- Commit theo mẫu:
  ```
  git -c user.name="tathanhan-ai" -c user.email="tathanhan.ai@gmail.com" commit -m "<…>" -- <tệp>
  ```
  Cuối thông điệp có dòng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

**Chữ và dữ liệu**
- Mọi chữ lưu vào bảng hay tệp đều chuẩn hoá NFC (`text_vn.nfc`). Chữ cho người dùng viết tiếng Việt có dấu.
- Giờ lưu theo `memory_store.now_iso()` (UTC, ISO, không phần lẻ giây). Giờ đọc từ nhật ký tệp (giờ Việt Nam) đổi bằng `bai_tuan.VN_TZ`, không dùng `zoneinfo`.

**Chốt và đường cũ**
- Mọi đường **ghi** mới trong `/api/v6` có `dependencies=[Depends(chi_chu)]` (`webapp/chu_routes.py`).
- Không đổi hình dạng trả về của `/api/v5/chu/*`, `/api/v4/state` và các đường `/api/v4/tasks/*` đang có.
- Làn Đỏ giữ nguyên: phiếu có `budget_vnd > 0` hoặc `action_type` thuộc `RED_LANE_HARD_CAPPED_ACTIONS` luôn có `requires_ceo_approval = 1`.

**Trạng thái và mã**
- Bộ trạng thái hiển thị (mã, chữ) đúng như spec mục 5.1:

| Mã | Chữ |
|---|---|
| `backlog` | Chờ xếp |
| `todo` | Cần làm |
| `in_progress` | Đang làm |
| `in_review` | Chờ xem lại |
| `blocked` | Kẹt |
| `done` | Xong |
| `cancelled` | Huỷ |

- Ưu tiên `critical/high/medium/low` hiển thị Khẩn/Cao/Vừa/Thấp, mặc định `medium`.
- Mã phiếu `YYMMDD-NN`; phiếu con là mã cha thêm một chữ cái `a`–`z`.
- Thêm trạng thái nội bộ mới duy nhất là `backlog`. Trạng thái nội bộ cũ (`not_started`, `in_progress`, `review`, `needs_revision`, `blocked`, `awaiting_ceo`, `awaiting_ops`, `done`, `cancelled`) giữ nguyên.

## Review Focus

1. **Đổi trạng thái trên web không bị tệp ghi đè.** Chủ huỷ một phiếu, sau đó `/api/v4/state` đọc lại thư mục `tasks/`. Phiếu vẫn phải là Huỷ, cả trong bảng lẫn dòng `trang_thai` của tệp. (Task 5, `test_huy_tren_web_khong_bi_tep_ghi_de`)
2. **Mã không trùng với tệp AI vừa viết mà chưa đọc vào bảng.** Đã có `tasks/<hôm nay>-01.md` mà bảng chưa có dòng nào. Phiếu chủ tạo phải nhận mã `-02`. (Task 2, `test_ma_moi_tranh_tep_chua_doc`)
3. **Bình luận vào phiếu Làn Đỏ đã Xong không tự mở lại.** Nếu có tích "Mở lại phiếu" thì phiếu mở lại và mất `decision_id` cũ. (Task 3, `test_binh_luan_phieu_xong_khong_tu_mo_lai`, `test_mo_lai_tach_decision_id`)
4. **Chuyển dữ liệu chạy hai lần không nhân đôi** bình luận, dự án hay mục tiêu. Một tệp hỏng không làm dừng các tệp khác. (Task 6, `test_chuyen_hai_lan_khong_nhan_doi`, `test_tep_hong_thanh_phieu_ket`)
5. **Chữ gõ trên điện thoại vẫn đúng.** Tiêu đề NFD lưu thành NFC. Tiêu đề có `|`, `:` hoặc dấu nháy không làm hỏng front-matter YAML của tệp và vẫn đọc lại đúng. (Task 2, `test_tieu_de_ky_tu_la_doc_lai_dung`)

---

### Task 1: Bảng, trạng thái, trigger hoạt động

**Files:**
- Create: `src/ai_office/phieu_kho.py`
- Modify: `src/ai_office/office_ops.py` (thêm cột vào `_OFFICE_TASKS_MIGRATION_COLUMNS` ~dòng 114; cuối `_init_ops_schema` gọi `ensure_phieu_schema(self.conn)`)
- Test: `tests/test_55_phieu_kho.py`

**Interfaces:**
- Produces, trong `phieu_kho`:
  - `TRANG_THAI: tuple[str, ...]` = `("backlog", "todo", "in_progress", "in_review", "blocked", "done", "cancelled")`
  - `NHAN_TRANG_THAI: dict[str, str]`
  - `UU_TIEN: tuple[str, ...]` = `("critical", "high", "medium", "low")`
  - `NHAN_UU_TIEN: dict[str, str]`
  - `ensure_phieu_schema(conn: sqlite3.Connection) -> None`
  - `trang_thai_hien_thi(row: Mapping[str, Any]) -> dict[str, Any]`. Trả `{"ma", "nhan", "buoc_con", "bi_tra_ve", "goc"}`.
  - `tac_gia(conn: sqlite3.Connection, ten: str) -> ContextManager[None]`: trong khối này, các dòng hoạt động do trigger ghi mang tác giả `ten`.
- Produces, cột mới của `office_tasks`:
  - `uu_tien TEXT NOT NULL DEFAULT 'medium'`
  - `mo_ta TEXT NOT NULL DEFAULT ''`
  - `du_an_id INTEGER`, `muc_tieu_id INTEGER`
  - `loai_viec TEXT`, `nac_quyen INTEGER`, `duong_dung TEXT`, `phong TEXT`
  - `diem_tu_cham INTEGER`
  - `bat_dau_luc TEXT`, `xong_luc TEXT`
- Produces, bảng mới:
  - `phieu_binh_luan(id INTEGER PK, ma_phieu TEXT NOT NULL, tac_gia_loai TEXT NOT NULL, tac_gia TEXT NOT NULL, noi_dung TEXT NOT NULL, nguon TEXT NOT NULL, khoa_nguon TEXT UNIQUE, tao_luc TEXT NOT NULL)`. `tac_gia_loai` ∈ `chu|vai|he_thong`.
  - `phieu_hoat_dong(id INTEGER PK, ma_phieu TEXT NOT NULL, loai TEXT NOT NULL, tu TEXT, den TEXT, tac_gia TEXT NOT NULL DEFAULT '', chi_tiet TEXT NOT NULL DEFAULT '', tao_luc TEXT NOT NULL)`
  - `phieu_tac_gia_tam(id INTEGER PRIMARY KEY CHECK (id = 1), tac_gia TEXT NOT NULL)`
  - `du_an`, `muc_tieu`: tạo ở Task 4, nhưng `ensure_phieu_schema` đã tạo luôn để một chỗ lo cả bảng.
    - `du_an(id INTEGER PK, ten TEXT NOT NULL, mau TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT 'in_progress', thu_muc TEXT NOT NULL DEFAULT '', dac_biet TEXT NOT NULL DEFAULT '', tao_luc TEXT NOT NULL)`
    - `muc_tieu(id INTEGER PK, ten TEXT NOT NULL, mo_ta TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT 'active', nguon_goal_title TEXT UNIQUE, tao_luc TEXT NOT NULL)`
    - Có sẵn đúng một dự án `dac_biet='khoi_tao'`, tên "Khởi tạo công ty".

- [ ] **Step 1: Viết test hỏng** trong `tests/test_55_phieu_kho.py`. Dựng `OfficeMemoryStore(db_path=tmp_path/"t.db", office_root=tmp_path, enable_neural=False)` và `OfficeOperationsEngine(store, roster_preset="modular_v5")` như `tests/test_54_dual_lane_chat_router.py`.
  - `test_schema_idempotent`: gọi `ensure_phieu_schema` 3 lần. Đủ 5 bảng mới và 11 cột mới. Đúng 1 dòng `du_an` có `dac_biet='khoi_tao'`.
  - `test_anh_xa_trang_thai`, với `row` là dict có `status` và `review_round`:

| `status` | `review_round` | `ma` | `buoc_con` | `bi_tra_ve` |
|---|---|---|---|---|
| `not_started` | | `todo` | | |
| `backlog` | | `backlog` | | |
| `needs_revision` | | `in_progress` | | `True` |
| `review` | 0 | `in_review` | `"Đang chấm chéo vòng 1"` | |
| `review` | 1 | `in_review` | `"Đang chấm chéo vòng 2"` | |
| `awaiting_ceo` | | `in_review` | `"Chờ anh/chị duyệt"` | |
| `awaiting_ops` | | `in_review` | `"Chờ dán link"` | |
| `"la-lung"` | | `in_progress` | | |

    `nhan` của `todo` là `"Cần làm"`.
  - `test_trigger_ghi_hoat_dong`:
    - Tạo phiếu bằng `ops.create_delegated_task(title="Viết bài", assignee_slug="content", delegated_by="ceo", ticket_type="le")`. Có 1 dòng `loai='tao'`.
    - `UPDATE status='done'`. Có dòng `loai='doi_trang_thai'` với `tu='in_progress'`, `den='done'`, và `xong_luc` khác NULL.
    - `UPDATE` cùng trạng thái không sinh thêm dòng.
    - `bat_dau_luc` được đặt khi trạng thái lần đầu thành `in_progress` và không đổi ở các lần sau.
  - `test_tac_gia_tren_dong_hoat_dong`: trong `with tac_gia(conn, "chu"):` đổi trạng thái thì dòng hoạt động có `tac_gia == "chu"`. Ra khỏi khối thì bảng `phieu_tac_gia_tam` rỗng, và lần đổi sau có `tac_gia == ""`.
  - `test_doi_nguoi_nhan_ghi_hoat_dong`: đổi `assignee_slug` thì có dòng `loai='giao_lai'` với `tu`, `den` là slug cũ và mới.

- [ ] **Step 2: Chạy test, phải hỏng** (`ModuleNotFoundError: ai_office.phieu_kho`).

- [ ] **Step 3: Viết `phieu_kho.py` và nối vào `office_ops`.**
  - Bảng ánh xạ của `trang_thai_hien_thi`:
    - `backlog` → `backlog`
    - `not_started`, `pending` → `todo`
    - `in_progress`, `working` → `in_progress`
    - `needs_revision` → `in_progress`, có `bi_tra_ve`
    - `review`, `peer_reviewed` → `in_review`, `buoc_con` là `"Đang chấm chéo vòng {min(review_round + 1, 2)}"`
    - `awaiting_ceo`, `awaiting_ops` → `in_review`, `buoc_con` như bảng ở Step 1
    - `blocked`, `done`, `cancelled` → giữ nguyên
    - giá trị khác → `in_progress`
  - Ba trigger viết đúng như sau. `recursive_triggers` của SQLite mặc định tắt, nên các `UPDATE` bên trong trigger không gọi lại trigger.

```sql
CREATE TRIGGER IF NOT EXISTS trg_phieu_tao AFTER INSERT ON office_tasks BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'tao', NULL, NEW.status,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), NEW.delegated_by),
          COALESCE(NULLIF(NEW.created_at, ''), strftime('%Y-%m-%dT%H:%M:%S+00:00','now')));
  UPDATE office_tasks SET bat_dau_luc = COALESCE(bat_dau_luc, strftime('%Y-%m-%dT%H:%M:%S+00:00','now'))
   WHERE task_code = NEW.task_code AND NEW.status = 'in_progress';
END;
CREATE TRIGGER IF NOT EXISTS trg_phieu_doi_trang_thai AFTER UPDATE OF status ON office_tasks
WHEN OLD.status IS NOT NEW.status BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'doi_trang_thai', OLD.status, NEW.status,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), ''),
          strftime('%Y-%m-%dT%H:%M:%S+00:00','now'));
  UPDATE office_tasks SET bat_dau_luc = strftime('%Y-%m-%dT%H:%M:%S+00:00','now')
   WHERE task_code = NEW.task_code AND NEW.status = 'in_progress' AND bat_dau_luc IS NULL;
  UPDATE office_tasks SET xong_luc = strftime('%Y-%m-%dT%H:%M:%S+00:00','now')
   WHERE task_code = NEW.task_code AND NEW.status = 'done';
END;
CREATE TRIGGER IF NOT EXISTS trg_phieu_giao_lai AFTER UPDATE OF assignee_slug ON office_tasks
WHEN OLD.assignee_slug IS NOT NEW.assignee_slug BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'giao_lai', OLD.assignee_slug, NEW.assignee_slug,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), ''),
          strftime('%Y-%m-%dT%H:%M:%S+00:00','now'));
END;
```

  - `create_delegated_task` đặt trạng thái đầu là `in_progress` ngay khi chèn phiếu, nên `trg_phieu_tao` có câu `UPDATE` cuối để đặt `bat_dau_luc` từ lúc tạo.
  - Khoá tạm dùng bảng thường vì trigger của bảng chính không được tham chiếu bảng `temp`.
  - `tac_gia(conn, ten)` làm 3 việc: ghi dòng `INSERT OR REPLACE … (1, ten)`, chạy khối lệnh, rồi trong `finally` xoá dòng đó và `conn.commit()`. Nhờ vậy dòng tạm không sống quá khối lệnh.

- [ ] **Step 4: Chạy lại test, phải qua.** Chạy thêm `tests/test_54_dual_lane_chat_router.py` và `tests/test_07_nine_staff_trust_sepay_and_ebook_ops.py`: phải qua nguyên.

- [ ] **Step 5: Commit** `feat(phieu): bảng và trạng thái kiểu Paperclip, trigger ghi hoạt động` gồm `src/ai_office/phieu_kho.py`, `src/ai_office/office_ops.py`, `tests/test_55_phieu_kho.py`.

---

### Task 2: Chủ tạo phiếu, mã phiếu chung, tệp phiếu, báo Trực ban

**Files:**
- Create: `src/ai_office/phieu_tep.py`, `src/ai_office/phieu_giao.py`
- Modify: `src/ai_office/office_ops.py` (`_generate_task_code` ~dòng 1991)
- Test: `tests/test_56_phieu_giao.py`

**Interfaces:**
- Consumes: Task 1 (`ensure_phieu_schema`, `tac_gia`, các cột mới).
- Produces, trong `phieu_tep`:
  - `TRANG_THAI_TEP: dict[str, str]`: trạng thái nội bộ sang chữ trong tệp:

| Nội bộ | Chữ trong tệp |
|---|---|
| `backlog` | `CHỜ XẾP` |
| `not_started` | `MỚI` |
| `in_progress` | `ĐANG LÀM` |
| `review` | `CHỜ CHẤM` |
| `needs_revision` | `CẦN SỬA` |
| `blocked` | `KẸT` |
| `awaiting_ceo` | `CHỜ DUYỆT` |
| `awaiting_ops` | `CHỜ VẬN HÀNH` |
| `done` | `XONG` |
| `cancelled` | `HUỶ` |

  - `ghi_tep_phieu(office_root: Path, row: Mapping[str, Any], *, ten_phong: str = "") -> Path`
  - `cap_nhat_dong_tep(office_root: Path, ma: str, khoa: str, gia_tri: str) -> bool`
  - `them_nhat_ky_tep(office_root: Path, ma: str, dong: str) -> bool`
- Produces, trong `phieu_giao`:
  - `tao_phieu_cua_chu(ops, *, tieu_de: str, mo_ta: str = "", nguoi_nhan: str = "ceo", uu_tien: str = "medium", du_an_id: int | None = None, muc_tieu_id: int | None = None, phieu_cha: str | None = None, trang_thai: str = "todo", han: str = "", ngan_sach_vnd: int = 0, can_chu_duyet: bool = False) -> dict[str, Any]`. Trả `{"ok": True, "task_code", "assignee_slug", "reviewer_slug", "status"}`.
  - `bao_truc_ban(ops, ma: str, *, ly_do: str, noi_dung: str = "") -> int | None`. Dùng `ops.conn`. Trả id hàng đợi; trả `None` nếu không gửi.
  - `LY_DO_DANH_THUC: tuple[str, ...]` = `("giao_viec", "binh_luan_chu", "giao_lai", "mo_lai")`

**Cách viết tệp `ghi_tep_phieu`**
- Đúng khuôn `templates/forms/phieu-viec.md`.
- Front-matter dựng thành dict rồi viết bằng `yaml.safe_dump(…, allow_unicode=True, sort_keys=False)`, để mọi giá trị đều được trích dẫn đúng.
- Các khoá: `ma, ten, trang_thai, loai_phieu, phong, phieu_phong, nguoi_lam, nguoi_cham, loai_viec, nac_quyen, han, muc_tieu, phu_thuoc, can_chu_duyet, diem_tu_cham, diem_cham_cheo, vong_cham, tao_luc, cap_nhat`.
  - `can_chu_duyet` là "có" hoặc "không".
  - `muc_tieu` lấy `goal_title`, rỗng thì ghi "việc lẻ".
- Mục "Yêu cầu" đặt `mo_ta` vào dòng "Kết quả cần có". Dòng "Skill dùng" lấy `skill_name`, rỗng thì ghi "Không có".
- Mục "Nhật ký" có đúng một dòng `- <YYYY-MM-DD HH:mm giờ VN> chủ: tạo phiếu trên web.`
- **Chỉ viết khi tệp chưa có.** Tệp đã có thì trả đường dẫn mà không ghi gì, vì trong kế hoạch 1 AI vẫn viết vào tệp.
- `cap_nhat_dong_tep` chỉ thay **một dòng** `khoa: …` trong front-matter. Giá trị viết lại bằng `yaml.safe_dump` một khoá.
- `them_nhat_ky_tep` thêm dòng vào cuối mục "## Nhật ký". Chưa có mục thì tạo mục ở cuối tệp. Cả hai hàm trả `False` khi không có tệp.

**Luật của `tao_phieu_cua_chu`**
- Kiểm đầu vào, theo thứ tự:
  - `nguoi_nhan` phải là vai đang bật (`ops._find_roster_row`); không thì `ValueError` với chữ `"Vai '<slug>' đang TẮT hoặc chưa có"`.
  - `tieu_de` sau NFC + strip phải dài 1–200 ký tự.
  - `uu_tien` phải thuộc `UU_TIEN`; `trang_thai` phải thuộc `{"todo", "backlog"}`.
  - `phieu_cha` nếu có phải tồn tại; không thì `ValueError`.
- Loại phiếu: `ticket_type` là `"con"` khi có `phieu_cha`, ngược lại `"le"`.
- Mã phiếu:
  - Phiếu con: mã cha + chữ cái `a`–`z` đầu tiên chưa có (xét cả bảng lẫn tệp). Hết chữ thì `ValueError`.
  - Phiếu khác: `ops._generate_task_code()`.
- Người chấm: `ops._resolve_v5_reviewer(assignee_row, ticket_type="le", delegator_row=None)`.
- Cờ duyệt: `requires_ceo_approval = 1` khi `can_chu_duyet`, hoặc `ngan_sach_vnd > 0`.
- Trạng thái nội bộ: `"not_started"` khi `trang_thai == "todo"`, `"backlog"` khi `trang_thai == "backlog"`.
- Ghi phiếu:
  - `delegated_by = "chu"`, `delegation_depth = 1`.
  - `goal_title` là tên mục tiêu nếu có `muc_tieu_id`, ngược lại `"việc lẻ"`.
  - `mo_ta`, `uu_tien`, `du_an_id`, `muc_tieu_id`, `deadline_str = han`, `budget_vnd = ngan_sach_vnd`.
  - Chèn trong `with tac_gia(conn, "chu")`, rồi commit.
- Sau khi chèn: `ghi_tep_phieu`, `ops._sync_tasks_markdown()`, rồi nếu `trang_thai == "todo"` thì gọi `bao_truc_ban(…, ly_do="giao_viec")`.

**Luật của `bao_truc_ban`**
- Gửi qua `desktop_bridge.enqueue_web_instruction(conn, text, kind="chi_dao", meta={"ma_phieu": ma, "ly_do": ly_do})`.
- Câu `text` theo lý do, với `<tên>` là `display_name` của người nhận:
  - `giao_viec`: `"＠[<tên>] nhận phiếu <ma>, đọc tasks/<ma>.md"`
  - `giao_lai`: `"＠[<tên>] nhận phiếu <ma> (được giao lại), đọc tasks/<ma>.md"`
  - `mo_lai`: `"＠[<tên>] phiếu <ma> được chủ mở lại, đọc tasks/<ma>.md"`
  - `binh_luan_chu`: `"＠[<tên>] chủ vừa bình luận phiếu <ma>: <noi_dung cắt 300 ký tự>"`
- Người nhận đang tắt thì trả `None` và không gửi.

- [ ] **Step 1: Viết test hỏng** trong `tests/test_56_phieu_giao.py`. Engine `modular_v5`, `office_root = tmp_path`, có thư mục `tmp_path/"tasks"`. Mỗi test mở các vai cần thiết bằng `ops.enable_role(...)`.
  - `test_chu_giao_thang_cho_vai_bat_ky`: `tao_phieu_cua_chu(ops, tieu_de="Viết 3 bài Facebook", nguoi_nhan="content")` →
    - `status == "not_started"`; dòng bảng có `delegated_by == "chu"`, `uu_tien == "medium"`, `ticket_type == "le"`;
    - có `tasks/<mã>.md`, và `ops._parse_markdown_task_ticket` đọc lại tệp ra `status == "not_started"`, `assignee_slug == "content"`, cùng `reviewer_slug`;
    - hàng đợi Trực ban (`channel_outbox`) có 1 dòng chứa `"nhận phiếu <mã>"`.
  - `test_backlog_khong_danh_thuc`: `trang_thai="backlog"` → dòng bảng có `status == "backlog"` và không có dòng hàng đợi. Sau `ops.sync_markdown_task_tickets()`, dòng bảng vẫn là `backlog`, và tệp có `trang_thai: CHỜ XẾP`.
  - `test_vai_tat_bi_tu_choi`: giao cho một vai chưa bật thì `ValueError`, thông điệp chứa `"đang TẮT"`.
  - `test_ngan_sach_bat_lan_do`: `ngan_sach_vnd=500000` → `requires_ceo_approval == 1`.
  - `test_ma_moi_tranh_tep_chua_doc`:
    - Viết tay `tasks/<YYMMDD hôm nay>-01.md`, khuôn hợp lệ, `ma: <YYMMDD hôm nay>-01`, rồi **không** sync.
    - `tao_phieu_cua_chu` phải trả mã `<YYMMDD>-02`.
    - Đã có `<mã>` và `<mã>a` thì phiếu con mới là `<mã>b`.
  - `test_tieu_de_ky_tu_la_doc_lai_dung`: `tieu_de = unicodedata.normalize("NFD", 'Giá "sốc" | 50%: chốt đơn')` →
    - tệp đọc lại bằng `_parse_markdown_task_ticket` có `title == nfc(tieu_de)`;
    - `ops._sync_tasks_markdown()` không lỗi.
  - `test_cap_nhat_dong_tep_chi_doi_mot_dong`: `cap_nhat_dong_tep(root, ma, "trang_thai", "HUỶ")` → mọi dòng khác của tệp giữ nguyên từng byte, và tệp đọc lại có `status == "cancelled"`.
  - `test_them_nhat_ky_tep`: dòng mới nằm cuối mục "## Nhật ký"; các mục sau "Nhật ký", nếu có, giữ nguyên.

- [ ] **Step 2: Chạy test, phải hỏng.**

- [ ] **Step 3: Sửa `_generate_task_code`** để xét cả tên tệp `tasks/*.md` (phần tên trước `.md`) cùng mã trong bảng. Bỏ qua khi `self.store.is_memory_db`.
  - Thêm `"cho xep": "backlog"` và `"backlog": "backlog"` vào `status_map` của `_parse_markdown_task_ticket` (~dòng 3875). Nếu không, phiếu Chờ xếp sẽ bị lần đọc tệp sau biến thành `not_started`.
  - Rồi viết `phieu_tep.py` và `phieu_giao.py` theo luật ở trên.

- [ ] **Step 4: Chạy lại test, phải qua.** Chạy thêm `tests/test_15_crm_questions_and_channel.py`: phải qua nguyên.

- [ ] **Step 5: Commit** `feat(phieu): chủ giao thẳng phiếu cho một vai, tệp phiếu và báo Trực ban`.

---

### Task 3: Bình luận, đổi trạng thái của chủ, mở lại phiếu

**Files:**
- Modify: `src/ai_office/phieu_giao.py`
- Test: `tests/test_56_phieu_giao.py` (thêm test)

**Interfaces:**
- Consumes: Task 1 (`tac_gia`, `trang_thai_hien_thi`); Task 2 (`bao_truc_ban`, `cap_nhat_dong_tep`, `them_nhat_ky_tep`).
- Produces:
  - `them_binh_luan(ops, ma: str, *, noi_dung: str, tac_gia_loai: str = "chu", tac_gia: str = "chu", mo_lai: bool = False, nguon: str = "web", khoa_nguon: str | None = None, tao_luc: str | None = None, hieu_ung: bool = True) -> dict[str, Any]`. Trả `{"ok", "id", "mo_lai": bool, "trang_thai": <mã hiển thị>}`.
  - `liet_ke_binh_luan(conn, ma: str) -> list[dict[str, Any]]`: sắp theo `tao_luc` rồi `id`.
  - `liet_ke_hoat_dong(conn, ma: str) -> list[dict[str, Any]]`: sắp theo `tao_luc` rồi `id`.
  - `doi_trang_thai_cua_chu(ops, ma: str, moi: str) -> dict[str, Any]`: trả `{"ok", "trang_thai"}`.
  - `doi_nguoi_nhan_cua_chu(ops, ma: str, nguoi_nhan: str) -> dict[str, Any]`
  - `mo_lai_phieu(ops, ma: str) -> None` (nội bộ, dùng chung):
    - đặt `status = 'not_started'`, `decision_id = NULL`, `review_score = NULL`, `review_round = 0`, `self_check_passed = 0`, `blocked_reason = NULL`;
    - ghi dòng `phieu_hoat_dong` loại `mo_lai`, `chi_tiet` là JSON gồm `decision_id` và `review_score` cũ;
    - sửa dòng `trang_thai` trong tệp thành `MỚI`.
  - `CAU_KHONG_KEO_TAY = "Bước này do nhân sự và người chấm làm, không kéo tay được."`

**Luật bình luận** (spec 5.4, khi `hieu_ung=True` và `tac_gia_loai == "chu"`)
- Phiếu không tồn tại thì `KeyError`. `noi_dung` sau NFC + strip phải dài 1–10.000 ký tự.
- Theo trạng thái nội bộ của phiếu:
  - `blocked`: gọi `mo_lai_phieu`.
  - `done`, `cancelled`: gọi `mo_lai_phieu` chỉ khi `mo_lai=True`, nếu không thì chỉ lưu bình luận.
  - Các trạng thái khác: chỉ lưu bình luận.
- Sau khi lưu:
  - thêm một dòng nhật ký tệp `- <giờ VN> chủ: <noi_dung cắt 200 ký tự>`;
  - gọi `bao_truc_ban` với `ly_do="mo_lai"` nếu phiếu vừa được mở lại, ngược lại `"binh_luan_chu"`, nhưng không gọi khi phiếu đang `backlog`.
- `khoa_nguon` trùng thì không chèn, trả `{"ok": True, "id": <id cũ>, "mo_lai": False, …}`.
- `hieu_ung=False` thì chỉ chèn bình luận, dùng cho chuyển dữ liệu.

**Luật đổi trạng thái của chủ** (`doi_trang_thai_cua_chu`, so theo mã hiển thị)

| Từ | Sang | Làm gì |
|---|---|---|
| `backlog` | `todo` | đặt `not_started`, rồi `bao_truc_ban(ly_do="giao_viec")` |
| `todo` | `backlog` | đặt `backlog` |
| mọi trạng thái trừ `done`, `cancelled` | `cancelled` | đặt `cancelled` |
| `done`, `cancelled` | `todo` | `mo_lai_phieu`, rồi `bao_truc_ban(ly_do="mo_lai")` |
| X | X | không làm gì, trả `ok` |
| cặp khác | | `PermissionError(CAU_KHONG_KEO_TAY)` |

- Mọi thay đổi chạy trong `with tac_gia(conn, "chu")`, và sửa dòng `trang_thai` của tệp theo `TRANG_THAI_TEP`.
- `doi_nguoi_nhan_cua_chu`:
  - kiểm vai đang bật như Task 2;
  - đổi `assignee_slug` và sửa dòng `nguoi_lam` trong tệp;
  - nếu trạng thái hiển thị là `todo` hoặc `in_progress` thì `bao_truc_ban(ly_do="giao_lai")`.

- [ ] **Step 1: Viết test hỏng** (thêm vào `tests/test_56_phieu_giao.py`).
  - `test_binh_luan_danh_thuc_nguoi_nhan`: bình luận của chủ trên phiếu `not_started` → bảng có 1 dòng, hàng đợi có câu chứa `"chủ vừa bình luận phiếu"`, và tệp có dòng nhật ký `chủ:`.
  - `test_binh_luan_phieu_ket_mo_lai`: phiếu `blocked` sau một bình luận của chủ có `status == "not_started"`.
  - `test_binh_luan_phieu_xong_khong_tu_mo_lai`: phiếu `done`, `requires_ceo_approval=1`, `decision_id='RED-261209-01'`. Bình luận không kèm `mo_lai` → vẫn `done`, `decision_id` giữ nguyên, hàng đợi có câu bình luận.
  - `test_mo_lai_tach_decision_id`: cùng phiếu, bình luận với `mo_lai=True` →
    - `status == "not_started"`, `decision_id is None`, `review_round == 0`;
    - có hoạt động `loai == "mo_lai"` với `chi_tiet` chứa `"RED-261209-01"`;
    - hàng đợi có câu `"được chủ mở lại"`.
  - `test_khoa_nguon_khong_nhan_doi`: hai lần gọi cùng `khoa_nguon="x:1"` thì chỉ có 1 dòng.
  - `test_doi_trang_thai_cua_chu`:
    - `backlog → todo` đánh thức;
    - `todo → backlog` đúng;
    - `in_progress → cancelled` đúng;
    - `in_progress → done` bị `PermissionError` với đúng `CAU_KHONG_KEO_TAY`;
    - dòng hoạt động của các lần đổi có `tac_gia == "chu"`.
  - `test_doi_nguoi_nhan`: đổi từ `content` sang `social` → hoạt động `giao_lai`, hàng đợi có câu `"được giao lại"`, và dòng `nguoi_lam` trong tệp là `social`.

- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các hàm** theo luật ở trên.
- [ ] **Step 4: Chạy lại test, phải qua.**
- [ ] **Step 5: Commit** `feat(phieu): bình luận, đổi trạng thái và mở lại phiếu của chủ`.

---

### Task 4: Dự án và mục tiêu

**Files:**
- Create: `src/ai_office/du_an_muc_tieu.py`
- Test: `tests/test_57_du_an_muc_tieu.py`

**Interfaces:**
- Consumes: Task 1 (các bảng `du_an`, `muc_tieu`; cột `du_an_id`, `muc_tieu_id`).
- Produces:
  - `MAU_DU_AN: tuple[str, ...]` = `("#ec4899", "#3b82f6", "#22c55e", "#8b5cf6", "#f59e0b", "#06b6d4")`
  - `TRANG_THAI_DU_AN` = `("backlog", "planned", "in_progress", "completed", "cancelled")`
  - `TRANG_THAI_MUC_TIEU` = `("planned", "active", "achieved", "cancelled")`
  - `tao_du_an(conn, *, ten: str, mau: str = "", mo_ta: str = "", thu_muc: str = "", trang_thai: str = "in_progress") -> dict[str, Any]`
    - `ten` dài 1–120 ký tự.
    - `mau` rỗng thì lấy `MAU_DU_AN[(số dự án hiện có) % 6]`.
    - `thu_muc` là đường dẫn tương đối trong công ty. Có `..` hoặc là đường dẫn tuyệt đối thì `ValueError`.
  - `liet_ke_du_an(conn) -> list[dict[str, Any]]`: mỗi dự án kèm `so_phieu` và `so_xong`; dự án `khoi_tao` luôn đứng đầu.
  - `lay_du_an(conn, du_an_id: int) -> dict[str, Any] | None`
  - `tao_muc_tieu(conn, *, ten: str, mo_ta: str = "", nguon_goal_title: str | None = None) -> dict[str, Any]`
  - `muc_tieu_theo_goal_title(conn, goal_title: str) -> int | None`
    - Trả `None` khi `goal_title` rỗng, hoặc sau fold là một trong `"việc lẻ"`, `"phiếu việc claude cowork"`.
    - Ngược lại lấy mục tiêu có `nguon_goal_title` trùng, chưa có thì tạo.
  - `liet_ke_muc_tieu(conn) -> list[dict[str, Any]]`: kèm `so_phieu`, `so_xong`.

- [ ] **Step 1: Viết test hỏng:**
  - `test_tao_du_an_tu_chon_mau`
  - `test_thu_muc_khong_thoat_cong_ty`: với `"../x"` và `"C:\\x"`, tạo dự án phải `ValueError`.
  - `test_liet_ke_dem_phieu`: 2 phiếu gắn dự án, 1 phiếu `done` → `so_phieu == 2`, `so_xong == 1`; `khoi_tao` đứng đầu.
  - `test_muc_tieu_theo_goal_title`: gọi hai lần cùng tên thì cùng id; `"việc lẻ"` thì `None`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `du_an_muc_tieu.py`.**
  - Sửa `phieu_giao.tao_phieu_cua_chu`: có `muc_tieu_id` thì `goal_title` lấy tên mục tiêu (đã ghi ở Task 2, giờ đọc được thật).
  - Không đổi `submit_six_line_goal`. Gắn mục tiêu cho phiếu từ 6 dòng thuộc Task 5.
- [ ] **Step 4: Chạy lại test, phải qua.**
- [ ] **Step 5: Commit** `feat(phieu): dự án và mục tiêu`.

---

### Task 5: API `/api/v6`

**Files:**
- Create: `src/ai_office/webapp/phieu_routes.py`
- Modify:
  - `src/ai_office/webapp/server.py`: `app.include_router(phieu_router)` cạnh `chu_router` ~dòng 1067.
  - Tách thân `api_v4_submit_goal` ~dòng 2262 thành hàm dùng chung `giao_muc_tieu_6_dong(app, req: SixLineGoalRequest) -> dict[str, Any]`, để đường v4 và v6 cùng gọi. Hình dạng trả về của v4 giữ nguyên.
  - `src/ai_office/phieu_kho.py`: thêm DTO và thống kê.
- Test: `tests/test_58_phieu_api_v6.py`

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces, trong `phieu_kho`:
  - `phieu_dto(row: Mapping[str, Any], *, ten_vai: Mapping[str, str], so_binh_luan: int = 0, so_viec_con: int = 0) -> dict[str, Any]`. Đúng các khoá:
    - định danh: `ma`, `tieu_de`, `mo_ta`;
    - trạng thái: `trang_thai`, `nhan_trang_thai`, `buoc_con`, `bi_tra_ve`, `trang_thai_goc`;
    - ưu tiên: `uu_tien`, `nhan_uu_tien`;
    - người: `nguoi_nhan`, `ten_nguoi_nhan`, `nguoi_cham`, `ten_nguoi_cham`, `nguoi_tao`;
    - quan hệ: `du_an_id`, `muc_tieu_id`, `phieu_cha`, `chan_boi`, `loai_phieu`, `loai_viec`;
    - duyệt và kế hoạch: `lan_do`, `decision_id`, `han`, `ngan_sach`;
    - chấm: `diem_tu_cham`, `diem_cham_cheo`, `vong_cham`;
    - kết quả: `link_van_hanh`;
    - thời điểm: `tao_luc`, `bat_dau_luc`, `xong_luc`, `cap_nhat_luc`;
    - đếm: `so_binh_luan`, `so_viec_con`;
    - `dang_chay` luôn là `False` trong kế hoạch 1, kế hoạch 2 điền thật.
  - `thong_ke_14_ngay(conn, *, vai: str | None = None, hom_nay: date | None = None) -> list[dict[str, Any]]`.
    - Trả 14 phần tử, ngày cũ trước. Mỗi phần tử `{"ngay": "YYYY-MM-DD", "theo_trang_thai": {<mã>: n}, "theo_uu_tien": {<ưu tiên>: n}}`.
    - Mỗi phiếu được đếm ở ngày `tao_luc` của nó, đổi sang giờ Việt Nam, theo trạng thái hiển thị và ưu tiên hiện tại.
- Produces, các đường API (thân trả JSON):

| Phương thức | Đường | Chốt | Thân gửi | Trả về |
|---|---|---|---|---|
| GET | `/api/v6/phieu?trang_thai=&nguoi_nhan=&uu_tien=&du_an_id=&muc_tieu_id=&q=` | | | `{"phieu": [dto…]}` |
| GET | `/api/v6/phieu/{ma}` | | | `{"phieu": dto, "viec_con": [dto…]}`; không có thì 404 |
| POST | `/api/v6/phieu` | `chi_chu` | `TaoPhieuRequest {tieu_de, mo_ta="", nguoi_nhan="ceo", uu_tien="medium", du_an_id=None, muc_tieu_id=None, phieu_cha=None, trang_thai="todo", sau_dong: SixLineGoalRequest \| None = None}` | 200 `{"ok": True, "loai": "phieu", "phieu": dto}` hoặc `{"ok": True, "loai": "muc_tieu", "ma_phieu": [ma…], "muc_tieu_id": int}`; 400 với thông điệp lỗi tiếng Việt |
| PATCH | `/api/v6/phieu/{ma}` | `chi_chu` | `SuaPhieuRequest`, mọi trường không bắt buộc: `tieu_de, mo_ta, uu_tien, nguoi_nhan, du_an_id, muc_tieu_id, trang_thai` | `{"ok": True, "phieu": dto}`; 409 `{"detail": CAU_KHONG_KEO_TAY}` |
| GET | `/api/v6/phieu/{ma}/binh-luan` | | | `{"binh_luan": […]}` |
| POST | `/api/v6/phieu/{ma}/binh-luan` | `chi_chu` | `{noi_dung, mo_lai=False}` | `{"ok", "id", "mo_lai", "trang_thai"}` |
| GET | `/api/v6/phieu/{ma}/hoat-dong` | | | `{"hoat_dong": […]}` |
| GET | `/api/v6/du-an` | | | `{"du_an": […]}` |
| POST | `/api/v6/du-an` | `chi_chu` | | |
| GET | `/api/v6/du-an/{id}` | | | `{"du_an": …, "phieu": [dto…]}` |
| GET | `/api/v6/muc-tieu` | | | `{"muc_tieu": […]}` |
| POST | `/api/v6/muc-tieu` | `chi_chu` | | |
| GET | `/api/v6/thong-ke?vai=` | | | `{"ngay": [...14 phần tử]}` |

**Luật của các đường**
- GET danh sách:
  - Gọi `ops.sync_markdown_task_tickets()` trước, như `/api/v4/state`, vì trong kế hoạch 1 AI vẫn ghi tệp.
  - Không dùng `LIMIT 60` của `list_tasks`. Tối đa 500 phiếu, mới trước.
  - Lọc `trang_thai` theo **mã hiển thị**: lọc trong Python sau `trang_thai_hien_thi`.
  - `q` tìm trong mã và tiêu đề, so sau khi fold dấu (`text_vn.fold_vn`).
- POST tạo phiếu:
  - Có `sau_dong` mà `nguoi_nhan != "ceo"` thì 400.
  - Có `sau_dong` thì gọi `giao_muc_tieu_6_dong`, rồi gắn `muc_tieu_id = muc_tieu_theo_goal_title(conn, sau_dong.muc_tieu)` cho mọi phiếu vừa tạo.
- PATCH:
  - Áp trường theo thứ tự: `tieu_de`, `mo_ta`, `uu_tien`, `du_an_id`, `muc_tieu_id`, `nguoi_nhan` (gọi `doi_nguoi_nhan_cua_chu`), `trang_thai` (gọi `doi_trang_thai_cua_chu`).
  - Đổi `tieu_de` thì sửa dòng `ten` trong tệp.
- Ánh xạ lỗi: `ValueError` → 400, `KeyError` → 404, `PermissionError` → 409.

- [ ] **Step 1: Viết test hỏng.** Dùng `create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET)` và `TestClient`, như `tests/test_53_chi_chu_duyet.py`.
  - `test_ghi_can_ma_chu`: mỗi đường POST và PATCH ở trên, gọi không kèm `X-VanPhong-Chu`, phải trả 403.
  - `test_tao_va_doc_phieu`: POST rồi GET `/api/v6/phieu/{ma}` → `trang_thai == "todo"`, `nhan_trang_thai == "Cần làm"`, `nguoi_tao == "chu"`, và có `ten_nguoi_nhan`.
  - `test_loc_theo_trang_thai_hien_thi`: một phiếu `review` và một phiếu `awaiting_ceo` đều ra khi `?trang_thai=in_review`.
  - `test_tim_khong_dau`: tiêu đề `"Viết bài Tết"` ra khi `?q=viet bai tet`.
  - `test_huy_tren_web_khong_bi_tep_ghi_de`:
    - PATCH `{"trang_thai": "cancelled"}`;
    - rồi GET `/api/v4/state`, vì đường này đọc lại tệp;
    - rồi GET `/api/v6/phieu/{ma}` → vẫn `cancelled`, và dòng `trang_thai` trong tệp là `HUỶ`.
  - `test_patch_buoc_khong_hop_le_409`: phiếu `in_progress`, PATCH `{"trang_thai": "done"}` → 409, `detail == CAU_KHONG_KEO_TAY`.
  - `test_giao_ceo_kem_6_dong`: `nguoi_nhan="ceo"` cùng `sau_dong` đủ 6 dòng → `loai == "muc_tieu"`, ít nhất 1 mã phiếu, mọi phiếu đó có cùng `muc_tieu_id`. Kèm theo đó, `/api/v4/goals/submit` với cùng thân trả đúng các khoá cũ: `ok`, `tasks_created`, `ceo_copy_command`.
  - `test_6_dong_chi_cho_ceo`: `sau_dong` với `nguoi_nhan="content"` → 400.
  - `test_binh_luan_va_hoat_dong_qua_api`: POST bình luận → GET bình luận có 1 dòng; GET hoạt động có dòng `tao`.
  - `test_thong_ke_14_ngay`: đúng 14 phần tử; phiếu tạo hôm nay đếm vào phần tử cuối theo trạng thái và ưu tiên của nó.
  - `test_chu_routes_khong_doi`: GET `/api/v5/chu/den` trả đúng tập khoá `{"mau", "cau", "viec", "goi"}` như bản 5.2.0 đang chạy.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `phieu_routes.py` và DTO/thống kê**, rồi tách `giao_muc_tieu_6_dong` trong `server.py`.
  - Router lấy `ops`, `store` và `office_root` từ `request.app.state`.
  - Các model Pydantic đặt trong `phieu_routes.py`; `SixLineGoalRequest` nhập từ `server.py`. Nếu nhập vòng thì chuyển `SixLineGoalRequest` sang `webapp/models_v4.py`, và `server.py` nhập lại từ đó.
- [ ] **Step 4: Chạy lại test, phải qua.** Chạy thêm `tests/test_53_chi_chu_duyet.py`, `tests/test_15_crm_questions_and_channel.py`, `tests/test_06_webapp_and_playwright_e2e.py`: phải qua nguyên.
- [ ] **Step 5: Commit** `feat(phieu): API /api/v6 cho phiếu, bình luận, dự án, mục tiêu, thống kê`.

---

### Task 6: Chuyển dữ liệu phiếu cũ

**Files:**
- Create: `src/ai_office/chuyen_phieu.py`
- Modify: `src/ai_office/cli.py`, thêm lệnh con `phieu` cạnh `dang-bai` ~dòng 566 và ~dòng 1281:
  ```
  ai-office phieu chuyen-du-lieu [--thu] [--root <thư mục công ty>]
  ```
  In kết quả dạng JSON, mã thoát 0. Không có công ty thì in câu tiếng Việt và mã 1, giống `dang-bai`.
- Test: `tests/test_59_chuyen_phieu.py`

**Interfaces:**
- Consumes: Task 1 (`tac_gia`); Task 3 (`them_binh_luan(..., hieu_ung=False)`); Task 4 (`tao_du_an`, `muc_tieu_theo_goal_title`); `ops._parse_markdown_task_ticket`, `ops.upsert_markdown_task_file`.
- Produces:
  - `DONG_NHAT_KY = re.compile(r"^-\s*\[?(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\]?\s+(.+?):\s+(.+)$")`
  - `doc_phieu_tep(md_path: Path) -> dict[str, Any] | None`: như `_parse_markdown_task_ticket`, cộng thêm:
    - `loai_viec`, `nac_quyen` (int hoặc None), `phong`, `duong_dung`;
    - `diem_tu_cham` (số đầu tiên hoặc None);
    - `mo_ta`: dòng "Kết quả cần có";
    - `nhat_ky`: list các `(giờ VN dạng chuỗi, tác giả thô, nội dung)`.

    Giá trị còn dạng `[…]` của mẫu tính là rỗng.
  - `chuyen_du_lieu_phieu(ops, *, thu: bool = False) -> dict[str, Any]`. Trả `{"ok": True, "thu", "sao_luu": str | None, "da_chuyen", "binh_luan_moi", "du_an_moi", "muc_tieu_moi", "khong_doc_duoc": [tên tệp]}`.

**Luật chuyển dữ liệu**
- **Sao lưu trước tiên.** Chép nguyên `tasks/` vào `luu-tru/truoc-nang-cap-<YYMMDD>-phieu-<HHMMSS>/`. Với `thu=True` thì không chép, không ghi gì, chỉ đếm.
- **Với mỗi `tasks/*.md`** (trừ `README.md`):
  - Gọi `upsert_markdown_task_file`, rồi `UPDATE` các trường thêm (`loai_viec`, `nac_quyen`, `phong`, `duong_dung`, `diem_tu_cham`, và `mo_ta` khi `mo_ta` trong bảng đang rỗng).
  - `muc_tieu_id = muc_tieu_theo_goal_title(ops.conn, goal_title)`.
  - Mỗi dòng nhật ký thành bình luận:
    - `tao_luc` là giờ VN đổi sang UTC ISO;
    - `nguon = "chuyen_du_lieu"`;
    - `khoa_nguon = f"{ma}:{sha1(dòng NFC).hexdigest()[:16]}"`;
    - `hieu_ung = False`.
  - Xác định tác giả bình luận:
    - Bỏ `＠[`, `]` và khoảng trắng hai đầu.
    - Khớp slug vai, `display_name`, hoặc tên phòng của trưởng phòng đang bật → `tac_gia_loai = "vai"`, tác giả là slug.
    - Sau fold là `"chu"` hoặc `"chủ"` → `tac_gia_loai = "chu"`.
    - Còn lại → `tac_gia_loai = "he_thong"`, tác giả là chữ thô.
  - Toàn bộ chạy trong `with tac_gia(conn, "chuyen_du_lieu")`.
- **Tệp không đọc được** (có `---` ở đầu nhưng `doc_phieu_tep` trả `None`):
  - Nếu chưa có phiếu mã = tên tệp, tạo một dòng: `task_code` = tên tệp, `title` = tên tệp, `assignee_slug = 'ceo'`, `reviewer_slug = 'ceo'`, `status = 'blocked'`, `blocked_reason = "chuyển dữ liệu không đọc được: tasks/<tên tệp>"`, `delegated_by = 'chuyen_du_lieu'`.
  - Thêm tên vào `khong_doc_duoc`.
  - Sau cùng, nếu danh sách không rỗng, gọi một lần `thong_bao.gui_nguoi_cai_dat(...)`, bọc `try/except` vì không có Telegram vẫn phải chạy xong.
- **Dự án:**
  - Mỗi phiếu `ticket_type = 'phong'` chưa có `du_an_id` thì tạo một dự án:
    - `ten` là tiêu đề phiếu;
    - `thu_muc` là thư mục cha của `campaign_shared_brief_path` nếu nằm trong `campaigns/`, ngược lại rỗng.
  - Gắn dự án đó cho phiếu phòng và mọi phiếu con của nó.
  - Chạy lại không tạo trùng, vì phiếu đã có `du_an_id`.
- **Chạy hai lần:** các số `*_moi` của lần sau bằng 0.

- [ ] **Step 1: Viết test hỏng.** Fixture tạo `tmp_path/"tasks"` gồm 4 tệp:
  - `261206-05.md`: phiếu `le` hợp lệ có 3 dòng nhật ký: một dòng `ceo:`, một dòng `＠[Phòng Chiến lược và Nội dung]:`, một dòng `[2026-12-06 21:00] chủ: …`.
  - `261207-03.md`: phiếu `phong`, `campaign` brief ở `campaigns/2612-tet/ban-chung.md`.
  - `261207-03a.md`: phiếu con của `261207-03`.
  - `hong.md`: YAML hỏng.

  Vai bật bằng `ops.enable_role`, gồm `leader` là trưởng phòng "Chiến lược và Nội dung".
  - `test_thu_khong_ghi_gi`: `thu=True` → không có thư mục `luu-tru`, bảng không có phiếu, nhưng `da_chuyen == 3`.
  - `test_chuyen_doc_du_truong_va_nhat_ky`:
    - phiếu `261206-05` có đúng 3 bình luận theo thứ tự giờ, với tác giả lần lượt là `vai/ceo`, `vai/leader`, `chu/chu`;
    - bình luận đầu có `tao_luc` là `"2026-12-06T…+00:00"`, đã trừ 7 giờ;
    - `loai_viec` đọc đúng.
  - `test_phieu_phong_thanh_du_an`: `261207-03` và `261207-03a` cùng `du_an_id`; dự án có `thu_muc == "campaigns/2612-tet"`.
  - `test_chuyen_hai_lan_khong_nhan_doi`: lần 2 có `binh_luan_moi == du_an_moi == muc_tieu_moi == 0`, và tổng số bình luận không đổi.
  - `test_tep_hong_thanh_phieu_ket`: có phiếu `hong` với `status == "blocked"` và `blocked_reason` chứa `"không đọc được"`; ba phiếu kia vẫn chuyển đủ; `khong_doc_duoc == ["hong.md"]`.
  - `test_co_ban_sao_luu`: thư mục sao lưu có đủ 4 tệp, giống từng byte.
  - `test_cli_chuyen_du_lieu`: `cli.main(["phieu", "chuyen-du-lieu", "--thu", "--root", str(ws)])` trả 0 và in JSON có `"thu": true`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `chuyen_phieu.py` và lệnh CLI.**
- [ ] **Step 4: Chạy lại test, phải qua.**
- [ ] **Step 5: Commit** `feat(phieu): chuyển phiếu cũ và nhật ký sang khuôn mới, có sao lưu`.

---

### Task 7: So khớp đúng mã quyết định Làn Đỏ

**Files:**
- Modify: `src/ai_office/security.py` (`verify_red_lane_approval` ~dòng 224)
- Test: `tests/test_60_lan_do_khop_ma.py`

**Interfaces:**
- Consumes: không có.
- Produces: `verify_red_lane_approval(decision_id: str, decisions_file: Path) -> bool`, giữ nguyên chữ ký.
  - Một dòng chỉ khớp khi có **một ô** bằng đúng `decision_id`, sau khi bỏ dấu `` ` `` và khoảng trắng hai đầu của ô.
  - Phần còn lại giữ nguyên: ô cuối có `DUYỆT` hoặc `APPROVED`, không có `CHỜ` hay `KHÔNG`.

- [ ] **Step 1: Viết test hỏng:**
  - `test_khong_khop_chuoi_con`: bảng chỉ có dòng `| D-90 | … | DUYỆT |`; hỏi `"D-9"` → `False`, hỏi `"D-90"` → `True`.
  - `test_o_co_dau_backtick`: dòng `` | `RED-261209-01` | … | DUYỆT | `` → `True`.
  - `test_cho_duyet_van_false`: ô cuối là `CHỜ DUYỆT` → `False`.
- [ ] **Step 2: Chạy test, phải hỏng** (`test_khong_khop_chuoi_con`).
- [ ] **Step 3: Sửa điều kiện khớp.**
- [ ] **Step 4: Chạy test này cùng mọi test đang gọi `verify_red_lane_approval` hoặc `require_red_lane_approval`** (dò bằng `Grep`): phải qua.
- [ ] **Step 5: Commit** `fix(lan-do): mã quyết định phải khớp đúng cả ô, không khớp chuỗi con`.

---

### Kiểm cuối của kế hoạch 1

- [ ] Chạy cả bộ test Python bằng lệnh ở Global Constraints. Phải đạt tất cả, chỉ còn 1 bỏ qua như trước. Rồi `git checkout -- verification/screenshots`.
- [ ] Chạy `ruff`, `mypy` nếu repo có cấu hình (xem `pyproject.toml`), chỉ trên các tệp mới.
- [ ] Ghi một dòng vào bảng tiến độ của `docs/22-tach-code-va-ban-cai.md`: "Kế hoạch 1 giao việc kiểu Paperclip (chưa đóng gói)", kèm số test.

## Lộ trình sau kế hoạch 1

Hai kế hoạch sau viết khi kế hoạch 1 xong, để bám đúng tên hàm thật. Cả hai làm trên cùng nhánh `giao-viec-paperclip`.

**Kế hoạch 2, AI làm việc kiểu Paperclip** (spec 5.1 phần lật chiều, 5.3, 5.6, 5.7 phần nối vào cập nhật, 5.8 phần `chi_chu`):
- **Lật chiều nguồn:** bảng là nguồn duy nhất, tệp là bản sao sinh lại theo khuôn mới; bỏ upsert từ tệp; cấm `Write`/`Edit` `tasks/**`; sinh lại tệp bị sửa từ ngoài và báo người cài đặt.
- **8 công cụ MCP** trong `ai-office-memory`.
- **Hàng việc theo vai** và hook `Stop`/`SessionStart` `asyncRewake` cho từng đoạn chat vai; khi không có đoạn chat thì đi qua Trực ban.
- **Lượt chạy, Tạm dừng, Chạy ngay**; `dang_chay` thật trong DTO.
- **Viết lại luật công ty:** `LUAT-CHUNG` §5, "7 bước", `ceo.md`, các skill `nhan-vai`, `truong-phong`, `truc-ban`, mẫu `phieu-viec.md`.
- **Nối chuyển dữ liệu vào `upgrade-company`**, và thêm hướng dẫn chép tay vào docs/28.
- **Thêm `chi_chu`** cho `complete-ops`, `submit-draft`, `scan-3h`.

**Kế hoạch 3, giao diện kiểu Paperclip** (spec 5.2, 5.4, 5.5):
- Chép và dịch các thành phần giao diện từ Paperclip `e77fbbee`, ghi chú MIT ở đầu mỗi tệp.
- Thanh bên, hộp Giao việc mới (phím `C`), danh sách và bảng phiếu, trang một phiếu, trang nhân sự và biểu đồ, Tổng quan, Hộp thư, Sơ đồ tổ chức, Dự án, Mục tiêu; các trang cũ đặt vào khuôn mới.
- Bỏ bảng 5 cột và hộp 6 dòng riêng.
- Cài thử Paperclip ở cổng riêng nếu chủ dự án đồng ý.
- Nâng số phiên bản, đóng gói, chạy thử trên bản sao của all1. Cài vào bản đang chạy chỉ khi chủ dự án bảo.
