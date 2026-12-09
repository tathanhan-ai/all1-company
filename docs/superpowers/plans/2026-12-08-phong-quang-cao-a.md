# Phòng Quảng cáo, giai đoạn A: Kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Phòng Quảng cáo đọc số Meta thật và tự bật/tắt, đổi ngân sách, đổi giá thầu trên các đối tượng văn phòng quản lý. Mức tự làm đi theo cấp `chi-tien-quang-cao` (Lv.1–5). Mọi thay đổi nằm dưới trần tiền. Chủ chỉ bấm Duyệt khi được CEO hỏi.

**Architecture:**
- Gói mới `src/ai_office/quang_cao/` chạy như một tiến trình nền riêng (`python -m ai_office.quang_cao chay`, task `AI-Office-Ads`). Tiến trình này giữ token Meta mã hoá DPAPI, áp bộ luật, thực hiện, thu số và chạy cầu chì cho mọi công ty.
- MCP chỉ đọc SQLite và ghi đề nghị.
- :8080 có router `/api/v5/qc` cho chủ, ký bằng HMAC.
- Task 1–11 chỉ tạo tệp mới, làm được ngay. Task 12–16 sửa tệp chung, **chỉ làm sau khi nhánh `fanpage-1a` đã gộp**.

**Tech Stack:** Python 3.12 thư viện chuẩn (`urllib`, `sqlite3`, `ctypes` cho DPAPI, `hmac`), FastAPI, pytest; PowerShell 5.1; React 19 + TypeScript (portal-v2) ở Task 15.

**Spec:** `docs/superpowers/specs/2026-12-08-phong-quang-cao-design.md` (đọc kèm, nhất là 5.1 "Chỉnh khi lập kế hoạch", 5.2, 5.3, 5.4, 5.8).

## Global Constraints

- **Không chép** mã, prompt, quy trình hay văn bản nào của Ads-Agent-Simple (`C:\Users\Administrator\Downloads\Ads-Agent-Simple-main`). Không mở thư mục đó khi làm. Mọi endpoint Meta lấy từ tài liệu chính thức Meta for Developers.
- Không thêm thư viện ngoài. Gọi HTTP bằng `urllib.request`, như `geo_publisher.py`.
- Token không bao giờ xuất hiện trong: SQLite, log, kết quả MCP, kết quả API, ngoại lệ. Lớp nền tảng phải che token trong mọi thông báo lỗi.
- Giờ Việt Nam: dùng `so_duyet.bay_gio()`. Mọi mốc lưu ISO có múi giờ (`isoformat(timespec="seconds")`).
- Tiền lưu dạng `int` theo đơn vị nhỏ nhất của ISO 4217 (VND số mũ 0, USD số mũ 2). Đổi sang đơn vị của Meta chỉ ở `nen_tang/meta.py`.
- Lời cho chủ: xưng "em", gọi "anh/chị". Không dùng "Lv", "token", "phiếu", "vai", "API". Số tiền viết có dấu chấm và chữ "đ" (`300.000đ`).
- Giá trị khởi đầu (chủ chỉ chỉnh chặt hơn):
  - tăng ≤ 20% mỗi lần, ≤ 50% cộng dồn trong 24 giờ;
  - giảm ≤ 50% mỗi lần;
  - bật lại thứ văn phòng đã tắt trong 7 ngày;
  - tối đa 6 lần ghi mỗi 10 phút cho mỗi tài khoản;
  - đề nghị hết hạn sau 24 giờ;
  - hoàn tác trong 10 giây;
  - luật tắt: chi 3 ngày ≥ 2 lần giá mục tiêu mà 0 kết quả, hoặc giá mỗi kết quả trung bình 3 ngày > 1,5 lần mục tiêu.
- Điều kiện lên cấp `chi-tien-quang-cao`:
  - Lv.2: 5 đề nghị duyệt không sửa;
  - Lv.3: 10 đề nghị duyệt không sửa, 3 đề nghị gần nhất liền đạt, 0 sự cố;
  - Lv.4: 20 đề nghị duyệt không sửa, 0 sự cố trong 14 ngày, chủ cho phép;
  - Lv.5: 28 ngày ở Lv.4, 0 sự cố, chủ cho phép.
- Không commit, không push khi chủ dự án chưa bảo. Bước "Commit" nghĩa là `git add` đúng các tệp của task.
- Test: chạy từ gốc worktree bằng `C:\Code\VanPhongAI\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <tệp>` với `AI_OFFICE_DISABLE_HTTP_PUSH=1`. `pyproject` đặt `pythonpath = ["src"]`, nên mã của worktree thắng bản cài editable. Không `pip install` vào venv đó: venv này thuộc checkout chính.
- Test không gọi mạng thật. Meta giả lập bằng `tests/qc_meta_gia.py` (HTTP cục bộ trên `127.0.0.1`, cổng ngẫu nhiên).

## Review Focus

1. **Ngân sách VND.** Meta dùng "offset" theo tiền tệ, và VND có offset 1. Ngân sách 300.000đ phải gửi `daily_budget=300000`, không được nhân 100 (test ở Task 3).
2. **Hai máy quảng cáo cùng chạy** (task bắn lại khi bản cũ còn sống): chỉ một bản giữ khoá. Một đề nghị đã duyệt không bao giờ bị thực hiện hai lần (test ở Task 9).
3. **Máy tắt qua đêm.** Đề nghị chủ duyệt nhưng đã quá 24 giờ thì hết hạn, không thực hiện muộn. "Sửa số" vượt trần thì bị từ chối kèm lời dễ hiểu (test ở Task 7).
4. **Dừng khẩn cấp trong 10 giây hoàn tác.** Đề nghị vừa được duyệt không được thực hiện (test ở Task 7).
5. **Token bị thu hồi giữa chừng.** Kết nối chuyển `loi_xac_thuc`. Tin chỉ gửi kênh người cài đặt. Đề nghị không bị đánh dấu "đã làm" (test ở Task 6 và Task 9).

---

### Task 1: Sổ dữ liệu quảng cáo và trần tiền

**Files:**
- Create: `src/ai_office/quang_cao/__init__.py`, `src/ai_office/quang_cao/so.py`, `src/ai_office/quang_cao/tien.py`
- Test: `tests/test_60_qc_so_va_tien.py`

**Interfaces:**
- Produces:
  - `so.ensure_schema(conn: sqlite3.Connection) -> None`. Tạo các bảng sau (mọi mốc giờ là TEXT ISO):
    - `qc_ket_noi(id INTEGER PK, nen_tang TEXT, ten TEXT, trang_thai TEXT CHECK IN ('hoat_dong','loi_xac_thuc','loi','tat'), tep_khoa TEXT, han_token TEXT, ghi_chu TEXT, luc TEXT)`
    - `qc_tai_khoan(ma TEXT PK, ket_noi_id INTEGER, nen_tang TEXT, ten TEXT, tien_te TEXT, bat INTEGER, loai_ket_qua TEXT, gia_muc_tieu INTEGER)`
    - `qc_tran(tien_te TEXT PK, tran_ngay INTEGER, tran_cung INTEGER, tang_lan INTEGER DEFAULT 20, tang_24h INTEGER DEFAULT 50, giam_lan INTEGER DEFAULT 50, ghi_10p INTEGER DEFAULT 6)`
    - `qc_doi_tuong(ma TEXT PK, tai_khoan TEXT, cap TEXT CHECK IN ('chien_dich','nhom','quang_cao'), cha TEXT, ten TEXT, trang_thai TEXT, ngan_sach_ngay INTEGER, gia_thau INTEGER, quan_ly INTEGER, luc_doc TEXT)`
    - `qc_so_lieu(ngay TEXT, doi_tuong TEXT, chi INTEGER, hien_thi INTEGER, bam INTEGER, ket_qua INTEGER, PRIMARY KEY(ngay, doi_tuong))`
    - `qc_de_nghi(ma TEXT PK, vai TEXT, tai_khoan TEXT, doi_tuong TEXT, loai TEXT, gia_tri_cu INTEGER, gia_tri_moi INTEGER, tien_te TEXT, ly_do TEXT, dan_chung TEXT, ma_bam TEXT, trang_thai TEXT, ket_luan TEXT, cha TEXT, luc_tao TEXT, het_han TEXT)`
    - `qc_so_thao_tac(id INTEGER PK, de_nghi TEXT, tai_khoan TEXT, doi_tuong TEXT, loai TEXT, gia_tri_cu INTEGER, gia_tri_moi INTEGER, trang_thai TEXT CHECK IN ('cho_gui','da_gui','xong','loi','khong_ro'), nguon TEXT, loi TEXT, luc TEXT)`
    - `qc_trang_thai(khoa TEXT PK, gia_tri TEXT)`
  - `qc_de_nghi.trang_thai` ∈ `{'moi','tu_lam','cho_chu','tu_choi','da_lam','loi','huy','het_han'}`. `loai` ∈ `{'tat','bat','ngan_sach','gia_thau'}`.
  - `tien.SO_MU: dict[str, int]` (`{"VND": 0, "USD": 2, "EUR": 2, "THB": 2, "JPY": 0, "KRW": 0, "IDR": 0}`); `tien.viet(so: int, tien_te: str) -> str` (`viet(300000, "VND") == "300.000đ"`, `viet(1250, "USD") == "12,50 USD"`).
  - `so.tong_ngan_sach_dang_chay(conn, tien_te: str, bo_qua: str | None = None) -> int`: tổng `ngan_sach_ngay` của đối tượng `quan_ly=1`, đang chạy (`trang_thai='ACTIVE'`), có tài khoản cùng tiền tệ. Nếu chiến dịch đặt ngân sách (`ngan_sach_ngay` khác NULL) thì không cộng ngân sách các nhóm con.
  - `so.la_quan_ly(conn, doi_tuong: str) -> bool`: chính nó có `quan_ly=1`, hoặc cha, hoặc ông có `quan_ly=1`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_schema_and_money(conn):
    ensure_schema(conn); ensure_schema(conn)          # gọi hai lần không lỗi
    assert viet(300000, "VND") == "300.000đ"
    assert viet(1250, "USD") == "12,50 USD"

def test_total_budget_counts_campaign_budget_once(conn):
    # chiến dịch C1 (quản lý, 500.000đ, ACTIVE) có nhóm N1 300.000đ → chỉ tính 500.000
    # chiến dịch C2 (không quản lý, ACTIVE, 900.000đ) → không tính
    # nhóm N3 (quản lý qua cha C3 có ngân sách NULL, ACTIVE, 200.000đ) → tính
    assert tong_ngan_sach_dang_chay(conn, "VND") == 700000
    assert tong_ngan_sach_dang_chay(conn, "VND", bo_qua="N3") == 500000
    assert la_quan_ly(conn, "N1") and not la_quan_ly(conn, "C2")
```

- [ ] **Step 2: Chạy test, phải hỏng.** `...pytest ... tests/test_60_qc_so_va_tien.py`
- [ ] **Step 3: Viết `so.py`, `tien.py`; `__init__.py` để trống, chỉ có docstring trỏ tới spec.**
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit** — `git add` 4 tệp.

### Task 2: Kho chìa khoá DPAPI và khoá ký của chủ

**Files:**
- Create: `src/ai_office/quang_cao/khoa.py`
- Test: `tests/test_61_qc_khoa.py`

**Interfaces:**
- Consumes: `workspace_manager.resolve_registry_dir() -> Path`.
- Produces:
  - `khoa.thu_muc() -> Path` = `resolve_registry_dir() / "secrets" / "quang-cao"`; tạo nếu chưa có.
  - `khoa.luu_token(slug: str, ket_noi_id: int, token: str) -> str`. Mã hoá bằng `CryptProtectData` (crypt32, entropy `b"VanPhongAI-quang-cao"`), ghi `<slug>-<ket_noi_id>.bin`, trả tên tệp.
  - `khoa.doc_token(ten_tep: str) -> str`; `khoa.xoa_token(ten_tep: str) -> None`.
  - `khoa.khoa_ky() -> bytes`. Tạo `resolve_registry_dir()/secrets/ky-chu.key` (32 byte `secrets.token_bytes`) nếu chưa có.
  - `khoa.ky(method: str, path: str, body: bytes, ts: int) -> str`. Trả `f"{ts}.{hex}"`, trong đó hex = HMAC-SHA256 của `f"{method}\n{path}\n{ts}\n{sha256(body).hexdigest()}"`.
  - `khoa.kiem_ky(header: str, method: str, path: str, body: bytes, now_ts: int) -> bool`. Lệch quá 120 giây là sai. So bằng `hmac.compare_digest`.
  - Header dùng tên `X-VanPhong-Ky`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_token_roundtrip_is_encrypted(tmp_path):
    ten = luu_token("all1", 1, "EAAG-bi-mat-123")
    raw = (thu_muc() / ten).read_bytes()
    assert b"EAAG-bi-mat-123" not in raw
    assert doc_token(ten) == "EAAG-bi-mat-123"

def test_signature_checks_body_path_and_clock():
    h = ky("POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1000)
    assert kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1100)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-2", b'{"a":1}', 1100)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":2}', 1100)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1121)
```

- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `khoa.py`.** Có `ctypes.windll` thì dùng DPAPI. Không có (Linux CI) thì ném `RuntimeError("DPAPI chỉ có trên Windows")`. Test DPAPI đánh `@pytest.mark.skipif(os.name != "nt")`.
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit.**

### Task 3: Lớp nền tảng Meta (đọc và bốn thao tác ghi)

**Files:**
- Create: `src/ai_office/quang_cao/nen_tang/__init__.py`, `src/ai_office/quang_cao/nen_tang/chung.py`, `src/ai_office/quang_cao/nen_tang/meta.py`, `tests/qc_meta_gia.py`
- Test: `tests/test_62_qc_meta.py`

**Interfaces:**
- Produces:
  - Trong `chung.py`:
    - `class LoiNenTang(Exception)` có thuộc tính `loai: str` ∈ `{"xac_thuc","gioi_han","khong_tim_thay","tu_choi","mang"}`;
    - `@dataclass TaiKhoan(ma, ten, tien_te, trang_thai)`;
    - `@dataclass DoiTuong(ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay: int | None, gia_thau: int | None)`;
    - `@dataclass SoLieu(ngay, doi_tuong, chi, hien_thi, bam, ket_qua)`;
    - `class NenTang(Protocol)` với `tai_khoan() -> list[TaiKhoan]`, `doi_tuong(tai_khoan: str) -> list[DoiTuong]`, `mot_doi_tuong(ma: str) -> DoiTuong`, `so_lieu(tai_khoan: str, tu: date, den: date, loai_ket_qua: str) -> list[SoLieu]`, `dat_trang_thai(ma: str, bat: bool) -> None`, `dat_ngan_sach(ma: str, so: int, tien_te: str) -> None`, `dat_gia_thau(ma: str, so: int, tien_te: str) -> None`.
  - Trong `meta.py`:
    - `class Meta` thoả `NenTang`, khởi tạo `Meta(token: str, *, goc: str = "https://graph.facebook.com", phien_ban: str | None = None)`;
    - `phien_ban` mặc định đọc `AI_OFFICE_META_GRAPH_VERSION`, nếu không có thì dùng hằng `PHIEN_BAN_META`. Người làm đặt hằng này bằng bản mới nhất ghi trên trang "Graph API changelog" của Meta lúc làm;
    - `META_OFFSET: dict[str, int]` (VND 1, JPY 1, KRW 1, IDR 1, USD 100, EUR 100, THB 100);
    - `KET_QUA_META: dict[str, tuple[str, ...]]` = `{"tin_nhan": ("onsite_conversion.messaging_conversation_started_7d",), "don_hang": ("purchase", "offsite_conversion.fb_pixel_purchase"), "khach_tiem_nang": ("lead", "onsite_conversion.lead_grouped")}`. Đối chiếu tài liệu Meta "actions" lúc làm.
  - Endpoint:
    - `GET /{v}/me/adaccounts` (fields `account_id,name,currency,account_status`);
    - `GET /{v}/act_{id}/campaigns|adsets|ads` (fields gồm `status,daily_budget,bid_amount,campaign_id,adset_id`, phân trang theo `paging.next`);
    - `GET /{v}/act_{id}/insights` (`level=ad`, `time_increment=1`, `fields=ad_id,spend,impressions,clicks,actions`);
    - `POST /{v}/{ma}` với `status=ACTIVE|PAUSED`, `daily_budget`, `bid_amount`.
  - Token gửi trong header `Authorization: Bearer`, không đặt trong URL.
  - `tests/qc_meta_gia.py`: `class MetaGia` (context manager) có `.goc` (base URL), `.doi_tuong: dict`, `.lan_goi: list[(method, path, form)]`, `.loi_tiep: str | None` (lần gọi sau trả lỗi 190 = token hỏng, 17 = giới hạn).

- [ ] **Step 1: Viết test hỏng**

```python
def test_vnd_budget_is_not_multiplied(meta_gia):
    Meta("tok", goc=meta_gia.goc).dat_ngan_sach("N1", 300000, "VND")
    assert meta_gia.lan_goi[-1][2]["daily_budget"] == "300000"

def test_usd_budget_uses_cents(meta_gia):
    Meta("tok", goc=meta_gia.goc).dat_ngan_sach("N1", 1250, "USD")
    assert meta_gia.lan_goi[-1][2]["daily_budget"] == "1250"

def test_reads_objects_with_paging_and_results(meta_gia): ...
    # 2 trang chiến dịch → 3 DoiTuong; so_lieu loai "tin_nhan" cộng đúng action_type tin nhắn

def test_token_never_in_url_or_error(meta_gia):
    meta_gia.loi_tiep = "190"
    with pytest.raises(LoiNenTang) as e:
        Meta("EAAG-bi-mat", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == "xac_thuc" and "EAAG-bi-mat" not in str(e.value)
    assert all("EAAG-bi-mat" not in p for _, p, _ in meta_gia.lan_goi)
```

- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `chung.py`, `meta.py`, `qc_meta_gia.py`.** Mã lỗi Meta: 190 hoặc 102 → `xac_thuc`; 4, 17, 613, 80004 → `gioi_han`; 100 kèm "does not exist" → `khong_tim_thay`; còn lại → `tu_choi`; `URLError` → `mang`. Timeout 30 giây.
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit.**

### Task 4: Bộ luật

**Files:**
- Create: `src/ai_office/quang_cao/luat.py`
- Test: `tests/test_63_qc_luat.py`

**Interfaces:**
- Consumes: `so.tong_ngan_sach_dang_chay`, `so.la_quan_ly`, `qc_tran`, `qc_so_thao_tac`, `qc_so_lieu`, `qc_tai_khoan`, `qc_trang_thai` (khoá `dung_khan_cap`), `rui_ro.tu_rui_ro` (chưa dùng ở giai đoạn A vì chưa sửa nội dung; giữ chỗ cho giai đoạn B).
- Produces:
  - `@dataclass DeNghi(ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu: int | None, gia_tri_moi: int | None, tien_te, ly_do, dan_chung)`;
  - `@dataclass KetLuan(ket_qua: Literal["tu_lam","hoi_chu","tu_choi"], ly_do: str)`. `ly_do` là câu tiếng Việt cho CEO đọc;
  - `quyet(conn, de_nghi: DeNghi, cap: int, now: datetime, *, chu_da_duyet: bool = False) -> KetLuan`. Khi `chu_da_duyet=True`, chỉ kiểm bước 1–4 bên dưới; qua hết thì `tu_lam`;
  - `VAI_NEN_TANG = {"facebook-ads": "meta", "tiktok-ads": "tiktok", "google-ads": "google"}`.
- Thứ tự kiểm, dừng ở điều đầu tiên khớp:
  1. dừng khẩn cấp → `tu_choi`, trừ `tat` mà chủ đã duyệt (tắt chỉ làm giảm tiền);
  2. vai không khớp nền tảng của tài khoản, hoặc tài khoản tắt → `tu_choi`;
  3. đối tượng không do văn phòng quản lý → `tu_choi`;
  4. tổng ngân sách sau thay đổi > `tran_ngay`, hoặc tiền tệ không có dòng `qc_tran` → `tu_choi` ("vượt trần");
  5. đã đủ `ghi_10p` lần ghi trong 10 phút trên tài khoản → `hoi_chu`;
  6. bảng cấp ở spec 5.2.
- Chi tiết bước 6:
  - `tat` ở Lv.3 chỉ `tu_lam` khi `khop_luat_tat(conn, doi_tuong, now)`.
  - Tăng cộng dồn 24 giờ tính từ `qc_so_thao_tac` có trạng thái `xong` hoặc `da_gui`, cộng các đề nghị `cho_chu` cùng đối tượng.
  - `bat` ở Lv.4 chỉ `tu_lam` khi trong 7 ngày có dòng sổ `tat` của văn phòng cho đúng đối tượng.
- `khop_luat_tat(conn, doi_tuong: str, now: datetime) -> bool` theo hai luật ở Global Constraints, dựa trên số 3 ngày gần nhất (kể cả hôm nay) và `gia_muc_tieu` của tài khoản. Không có mục tiêu thì `False`.

- [ ] **Step 1: Viết test hỏng**, mỗi ca một test, dùng một fixture dựng sẵn: tài khoản VND, trần 1.000.000đ, nhóm N1 300.000đ ACTIVE quản lý.
  - `test_over_cap_refused_at_every_level`: Lv.5, `ngan_sach` 300.000 → 1.200.000 → `tu_choi`, lý do chứa "trần".
  - `test_unmanaged_refused`: cùng thao tác trên C2 không quản lý → `tu_choi`.
  - `test_lv3_increase_asks`: Lv.3 tăng 300.000 → 330.000 → `hoi_chu`.
  - `test_lv4_increase_20_ok_25_asks`: 360.000 → `tu_lam`; 375.000 → `hoi_chu`.
  - `test_lv4_cumulative_24h`: sổ đã có +20% xong lúc 9h và +20% xong lúc 15h; lần thứ ba 20% → `hoi_chu`.
  - `test_lv3_pause_needs_rule`: không có số → `hoi_chu`. Có 3 ngày chi 120.000đ, 0 kết quả, mục tiêu 50.000đ → `tu_lam`.
  - `test_lv2_everything_asks`: Lv.2 giảm ngân sách → `hoi_chu`.
  - `test_lv4_reenable_only_own_pause`: có dòng `tat` của văn phòng cách 3 ngày → `tu_lam`; không có → `hoi_chu`.
  - `test_wrong_role_refused`: `tiktok-ads` trên tài khoản Meta → `tu_choi`.
  - `test_emergency_stop_refuses`.
  - `test_owner_pause_passes_emergency_stop`: `tat` với `chu_da_duyet=True` khi đang dừng → `tu_lam`.
  - `test_owner_approved_skips_level_but_not_cap`: Lv.1, `chu_da_duyet=True`, tăng trong trần → `tu_lam`; vượt trần → `tu_choi`.
  - `test_rate_limit_asks`: 6 dòng sổ trong 10 phút → `hoi_chu`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `luat.py`.** Hàm thuần: chỉ đọc `conn`, không ghi.
- [ ] **Step 4: Chạy test, phải đạt.**
- [ ] **Step 5: Commit.**

### Task 5: Cấp chi tiền

**Files:**
- Create: `src/ai_office/quang_cao/cap.py`
- Test: `tests/test_64_qc_cap.py`

**Interfaces:**
- Consumes: bảng `skill_trust_levels` (cột ở `office_ops.py:634-646`), `owner_approvals` qua `so_duyet.trang_thai_bai`, `qc_de_nghi`.
- Produces:
  - `KY_NANG = "chi-tien-quang-cao"`;
  - `cap_hien_tai(conn, vai: str) -> int`. Chưa có dòng thì là 1;
  - `khoi_tao(conn, vai: str, now) -> None`. Tạo dòng Lv.1 nếu chưa có. Không bao giờ ghi đè dòng đã có;
  - `tien_do(conn, vai: str, now) -> dict` = `{"cap", "duyet_khong_sua", "chuoi", "su_co_14_ngay", "ngay_o_cap", "du_dieu_kien_len": int | None, "can_chu_cho_phep": bool}`;
  - `tu_len_cap(conn, vai: str, now) -> int | None`. Chỉ tự lên Lv.2 và Lv.3. Trả cấp mới;
  - `len_cap_co_chu(conn, vai: str, cap_moi: int, now) -> dict`. Lên Lv.4 hoặc Lv.5 chỉ khi `du_dieu_kien_len == cap_moi` và `trang_thai_bai(conn, f"QC-CAP-{vai}-{cap_moi}", "cap") == "dong_y"`. Ngược lại trả `{"ok": False, "ly_do": ...}`;
  - `su_co(conn, vai: str, ly_do: str, now) -> int`. Cấp > 3 thì hạ về 3. Ghi `last_demotion_reason`, tăng `total_demotions`. Trả cấp mới.
- "Duyệt không sửa": đề nghị của `vai`, tự nó không phải đề nghị con (`cha IS NULL`), có dòng `owner_approvals` `dong_y` khớp `ma_bam`, và không có đề nghị con (`cha = ma`). "Sự cố" đếm từ `total_demotions` cùng `updated_at` trong 14 ngày. `ngay_o_cap` tính từ `updated_at` của dòng.

- [ ] **Step 1: Viết test hỏng**
  - `test_starts_at_1_even_if_role_is_5`: `trust_ladder` của `facebook-ads` là 5 → `cap_hien_tai == 1`.
  - `test_auto_promote_to_2_and_3`: 5 lần duyệt không sửa → 2. 10 lần, 3 lần cuối liền → 3. Thêm 30 lần → vẫn 3.
  - `test_edited_does_not_count`: đề nghị có con "sửa số" thì không đếm.
  - `test_lv4_needs_owner_row`: đủ 20 lần, 14 ngày sạch, chưa có lời chủ → `ok False`. Có lời chủ → 4.
  - `test_incident_drops_to_3`: Lv.5 → `su_co` → 3. Ngay sau đó `tien_do` báo `su_co_14_ngay == 1` và chưa đủ lên 4.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 6: Sổ thao tác và bộ thực hiện

**Files:**
- Create: `src/ai_office/quang_cao/thuc_hien.py`
- Test: `tests/test_65_qc_thuc_hien.py`

**Interfaces:**
- Consumes: `NenTang`, `LoiNenTang` (Task 3), `so` (Task 1).
- Produces:
  - `thuc_hien(conn, nen_tang: NenTang, de_nghi_ma: str, *, nguon: str, now) -> str`. `nguon` ∈ `{"tu_lam","chu_duyet","cau_chi"}`. Trả trạng thái cuối của đề nghị: `da_lam`, `huy` hoặc `loi`. Thứ tự:
    1. ghi sổ `cho_gui`;
    2. `mot_doi_tuong` đọc lại. Trạng thái hoặc ngân sách khác `gia_tri_cu` thì sổ `loi` ("số đã đổi"), đề nghị `huy`;
    3. sổ `da_gui`, gọi API;
    4. đọc lại kiểm kết quả → sổ `xong`, cập nhật `qc_doi_tuong`, đề nghị `da_lam`.
  - Lỗi `xac_thuc`: kết nối `loi_xac_thuc`, sổ `loi`, đề nghị **giữ nguyên** trạng thái cũ để làm lại sau. Lỗi `mang` sau `da_gui`: sổ `khong_ro`.
  - `doi_soat(conn, nen_tang: NenTang, now) -> int`. Với mỗi dòng `khong_ro`: đọc lại. Giá trị mới đã có thì `xong`, đề nghị `da_lam`. Chưa có thì `loi`, đề nghị về trạng thái trước. Trả số dòng đã xử lý.
  - `gia_tri_cu` của `tat`/`bat` mã hoá 1 = ACTIVE, 0 = PAUSED.

- [ ] **Step 1: Viết test hỏng**
  - `test_happy_path_writes_ledger_before_call`: sổ có `cho_gui` trước lần gọi POST đầu tiên. Kiểm bằng thứ tự `MetaGia.lan_goi` và dòng sổ đã có khi máy chủ giả nhận POST.
  - `test_changed_by_human_cancels`: ngân sách thật đã là 400.000 trong khi `gia_tri_cu` 300.000 → `huy`, không có POST.
  - `test_auth_error_keeps_proposal_pending_and_marks_connection`.
  - `test_network_after_send_is_unknown_then_reconciled`: lỗi mạng sau POST → `khong_ro`. Đọc lại thấy 360.000 → `doi_soat` cho `xong`.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 7: Vòng đời đề nghị và lời duyệt của chủ

**Files:**
- Create: `src/ai_office/quang_cao/de_nghi.py`
- Test: `tests/test_66_qc_de_nghi.py`

**Interfaces:**
- Consumes: `luat.quyet`, `cap.cap_hien_tai`, `cap.tu_len_cap`, `thuc_hien.thuc_hien`, `so_duyet.record/trang_thai_bai/ensure_so_duyet_schema`, `desktop_bridge.enqueue_web_instruction(conn, text, kind="duyet", meta={"qc_de_nghi": ma})`.
- Produces:
  - `tao(conn, *, vai, tai_khoan, doi_tuong, loai, gia_tri_moi: int | None, ly_do, dan_chung, now, trang_thai: str = "moi", cha: str | None = None) -> dict`. Lấy `gia_tri_cu`, `tien_te` từ `qc_doi_tuong` và `qc_tai_khoan`. Mã dạng `QC-YYYYMMDD-NNN`. `ma_bam` = sha256 của `tai_khoan|doi_tuong|loai|gia_tri_cu|gia_tri_moi`. Hạn +24 giờ. Đề nghị y hệt một đề nghị `tu_choi` trong 24 giờ thì ném `ValueError`. Cầu chì tạo với `trang_thai="tu_lam"`; "Tắt hết" và "Sửa số" tạo với `"cho_chu"`;
  - `doc(conn, ma: str) -> luat.DeNghi`;
  - `nen_tang_cua: Callable[[str], NenTang]` nhận mã tài khoản, trả client của kết nối giữ tài khoản đó (dựng ở Task 9);
  - `xu_ly_moi(conn, nen_tang_cua: Callable[[str], NenTang], now) -> list[str]`. Với mỗi đề nghị `moi`: gọi `quyet`.
    - `tu_lam` → `thuc_hien(nguon="tu_lam")`.
    - `hoi_chu` → trạng thái `cho_chu`, xếp lệnh cho CEO. Lời lệnh gồm: tên đối tượng, việc, số cũ → số mới (`tien.viet`), lý do, câu "Anh/chị bấm Duyệt trên trang Cần duyệt hoặc Telegram".
    - `tu_choi` → lưu `ket_luan`.
  - `xu_ly_duyet(conn, nen_tang_cua, now) -> list[str]`. Với mỗi đề nghị `cho_chu`:
    - quá hạn → `het_han`;
    - `trang_thai_bai == "dong_y"` và lần đồng ý đã quá 10 giây → `quyet(..., chu_da_duyet=True)`. Lời duyệt của chủ thay cho cấp, nhưng trần, quản lý và dừng khẩn cấp vẫn chặn. Không bị `tu_choi` thì `thuc_hien(nguon="chu_duyet")`;
    - `bo` → `tu_choi`.
    - Gọi `cap.tu_len_cap` sau mỗi lần duyệt.
  - `sua_so(conn, ma: str, gia_tri_moi: int, *, nguon: str, now) -> str`. Tạo đề nghị con (`cha=ma`, cùng loại), ghi `so_duyet.record(..., hanh_dong="dong_y")` cho con, đặt cha `huy`, trả mã con. Con vượt trần → `ValueError("Số này vượt trần ... một ngày")`.

- [ ] **Step 1: Viết test hỏng**
  - `test_ask_goes_to_ceo_queue_with_plain_words`: có một dòng lệnh `duyet` chứa "300.000đ → 360.000đ", không chứa "Lv" hay "token".
  - `test_owner_approval_waits_10s_then_executes`: đồng ý lúc t → chạy lúc t+5 giây chưa làm, lúc t+11 giây `da_lam`.
  - `test_undo_within_10s_blocks`.
  - `test_emergency_stop_during_undo_window_blocks` (Review Focus 4).
  - `test_stale_approval_after_24h_expires` (Review Focus 3): đồng ý nhưng xử lý lúc +25 giờ → `het_han`, không POST.
  - `test_edit_amount_over_cap_refused` (Review Focus 3).
  - `test_approval_hash_mismatch_not_executed`: `owner_approvals` có `dong_y` với `ma_bam` khác → vẫn `cho_chu`.
  - `test_owner_approval_still_bounded_by_cap`: đề nghị Lv.1 tăng vượt trần được chủ "đồng ý" → `tu_choi`.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 8: Thu số và cầu chì tiền

**Files:**
- Create: `src/ai_office/quang_cao/so_lieu.py`
- Test: `tests/test_67_qc_so_lieu_cau_chi.py`

**Interfaces:**
- Consumes: `NenTang`, `thuc_hien`, `cap.su_co`, `enqueue_web_instruction`.
- Produces:
  - `thu(conn, nen_tang: NenTang, tai_khoan: str, now) -> int`. Làm mới `qc_doi_tuong` (giữ cờ `quan_ly`), ghi `qc_so_lieu` cho hôm qua và hôm nay (ghi đè cùng khoá). Trả số dòng số liệu;
  - `cau_chi(conn, nen_tang_cua, now) -> list[str]`. Với mỗi tiền tệ:
    - `chi_hom_nay` = tổng `chi` hôm nay của đối tượng quản lý.
    - Nếu `chi_hom_nay >= tran_ngay`:
      - tắt (bằng `thuc_hien(nguon="cau_chi")` qua một đề nghị hệ thống `vai="he-thong"`) các đối tượng quản lý đang chạy mà văn phòng đã tăng, bật hoặc tạo trong 24 giờ;
      - lần thu sau vẫn ≥ 1,2 × trần thì tắt mọi đối tượng quản lý đang chạy;
      - vai đã tăng hoặc bật gần nhất trong 24 giờ bị `cap.su_co`;
      - xếp lệnh `he_thong` cho CEO, có chữ "cầu chì".
    - Tổng chi cả tài khoản, kể cả đối tượng không quản lý, ≥ trần: chỉ báo, không tắt.
  - `bao_cao_ngay(conn, ngay: date) -> dict` = `{"chi", "chi_hom_truoc", "ket_qua", "gia_moi_ket_qua", "tu_lam": [..], "cho_chu": [..], "tran", "tien_te"}`, dùng cho MCP `qc_bao_cao`.

- [ ] **Step 1: Viết test hỏng**
  - `test_collect_keeps_managed_flag`.
  - `test_fuse_pauses_recently_raised_only_then_all`: hai nhóm quản lý; N1 vừa được tăng, N2 không. Lần 1 tắt N1. Lần sau chi vẫn ≥ 1,2 × trần → tắt N2.
  - `test_fuse_ignores_unmanaged_but_reports`.
  - `test_fuse_incident_demotes_role_that_raised`.
  - `test_daily_report_numbers`.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 9: Máy quảng cáo và lệnh cho người cài đặt

**Files:**
- Create: `src/ai_office/quang_cao/may.py`, `src/ai_office/quang_cao/lenh.py`, `src/ai_office/quang_cao/__main__.py`
- Test: `tests/test_68_qc_may_va_lenh.py`

**Interfaces:**
- Consumes: `workspace_manager.list_registered_companies()` (khoá `companies[slug]["workspace_path"]`), `resolve_registry_dir()`, mọi mảnh ở Task 1–8.
- Produces:
  - `may.cong_ty_co_ket_noi() -> list[tuple[str, Path]]`: các công ty có `qc_ket_noi` đang `hoat_dong`. DB ở `<workspace>/.memory/office_brain.db`, mở bằng `sqlite3.connect(..., timeout=30)`;
  - `may.nen_tang_cua(conn) -> Callable[[str], NenTang]`: tra `qc_tai_khoan.ket_noi_id` → `qc_ket_noi.tep_khoa` → `khoa.doc_token` → `Meta(token)`. Có bộ nhớ đệm trong một vòng;
  - `may.mot_vong(now, *, thu_so: bool) -> dict`. Với mỗi công ty:
    1. `xu_ly_moi`;
    2. `xu_ly_duyet`;
    3. `cap.len_cap_co_chu` cho mỗi dòng `QC-CAP-<vai>-<cap>` đang `dong_y` mà vai chưa ở cấp đó;
    4. `doi_soat`;
    5. nếu `thu_so` thì `thu` từng tài khoản bật rồi `cau_chi`.

    Lỗi của một công ty không làm dừng công ty khác;
  - `may.chay(*, vong_giay: int = 5, thu_so_phut: int = 60) -> None`. Lấy khoá một bản `resolve_registry_dir()/state/quang-cao.lock` bằng `msvcrt.locking` (không lấy được thì thoát mã 0 ngay), rồi lặp `mot_vong`;
  - `lenh.main(argv: list[str] | None = None) -> int`, được `__main__.py` gọi. Các lệnh con, mọi lệnh đều có `--cong-ty <slug>` trừ `chay`:
    - `ket-noi --nen-tang meta --ten <tên>`: đọc token bằng `getpass`, gọi `tai_khoan()` để kiểm, lưu khoá, ghi `qc_ket_noi` và `qc_tai_khoan` (mặc định `bat=0`), in danh sách tài khoản;
    - `tai-khoan [--bat MA ...] [--tat MA ...]`;
    - `giao --tai-khoan MA (--tat-ca | --chien-dich MA ...)`: đặt `quan_ly=1`;
    - `tran --tien-te VND --tran-ngay N [--tran-cung N]`: người cài đặt đặt cả hai; thiếu `--tran-cung` thì bằng `--tran-ngay`;
    - `muc-tieu --tai-khoan MA --loai {tin_nhan,don_hang,khach_tiem_nang} --gia N`;
    - `chay [--mot-vong]`;
    - `trang-thai`: in kết nối, tài khoản, trần, cấp từng vai, số đề nghị chờ. Không in token.
  - `ket-noi` gọi `cap.khoi_tao` cho vai của nền tảng đó.

- [ ] **Step 1: Viết test hỏng**
  - `test_two_runners_only_one_holds_lock` (Review Focus 2): tiến trình con thứ hai thoát mã 0 trong 3 giây.
  - `test_round_never_executes_twice`: gọi `mot_vong` hai lần liền trên đề nghị đã duyệt → đúng một POST.
  - `test_one_company_error_does_not_stop_others`.
  - `test_cli_connect_stores_encrypted_and_lists_accounts`: `getpass` được monkeypatch; dùng `MetaGia`; trong DB không có token.
  - `test_cli_cap_requires_hard_cap_not_below_daily`.
  - `test_auth_error_notifies_installer_channel_only` (Review Focus 5): `qc_trang_thai` có khoá `bao_nguoi_cai_dat`; hàng đợi CEO không có lệnh nào nhắc "token".
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 10: Công cụ MCP cho phòng Quảng cáo

**Files:**
- Create: `src/ai_office/quang_cao/mcp_tools.py`
- Test: `tests/test_69_qc_mcp.py`

**Interfaces:**
- Consumes: `de_nghi.tao`, `so_lieu.bao_cao_ngay`, `cap.tien_do`.
- Produces:
  - `QC_TOOLS: list[dict]` (cùng dạng `MCP_TOOLS_V3` ở `mcp_server.py:57`);
  - `QC_TOOL_NAMES: frozenset[str]`;
  - `dispatch_qc_tool(conn, name: str, args: dict, now) -> dict`.
  - Công cụ:
    - `qc_tai_khoan(vai)`: tài khoản bật của nền tảng ứng với vai, kèm tiền tệ, trần, mục tiêu;
    - `qc_doi_tuong(vai, tai_khoan)`: đối tượng kèm cờ quản lý;
    - `qc_so_lieu(vai, tai_khoan, tu, den)`;
    - `qc_de_nghi(vai, tai_khoan, doi_tuong, loai, gia_tri_moi, ly_do, dan_chung)`: trả `{"ma", "trang_thai": "moi", "loi_nhac": "Máy quảng cáo sẽ xét trong vài giây; xem lại bằng qc_trang_thai"}`;
    - `qc_trang_thai(vai, ma?)`: đề nghị gần đây, cấp và tiến độ lên cấp;
    - `qc_bao_cao(ngay?)`: cho CEO.
  - Không công cụ nào trả token, tên tệp khoá hay đường dẫn `secrets`.

- [ ] **Step 1: Viết test hỏng**
  - `test_tools_listed_and_schema_valid`.
  - `test_propose_creates_row_only`: không có lời gọi mạng nào (`MetaGia.lan_goi` rỗng).
  - `test_no_secret_in_any_tool_output`: gọi mọi công cụ, chuỗi JSON không chứa `"secrets"`, `".bin"` hay token mẫu.
  - `test_role_sees_only_its_platform`.
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

### Task 11: API cho chủ (router riêng, ký HMAC)

**Files:**
- Create: `src/ai_office/webapp/quang_cao_routes.py`
- Test: `tests/test_70_qc_api_chu.py` (dựng `FastAPI()` riêng, gắn router, đặt `app.state.store`/`office_root` như `chu_routes`)

**Interfaces:**
- Consumes: `khoa.kiem_ky`, `de_nghi.sua_so`, `so_duyet.record`, `so_lieu.bao_cao_ngay`, `cap.tien_do`, `request.app.state.store.conn`.
- Produces: `router = APIRouter(prefix="/api/v5/qc")`. Mọi đường `POST` bắt buộc header `X-VanPhong-Ky` hợp lệ, nếu không thì trả 401 `"Yêu cầu không có chữ ký"`.
  - `GET /cho-duyet` → `{"de_nghi": [{"ma","ma_bam","cau","het_han"}]}`. `cau` là lời cho chủ, ví dụ "Tăng ngân sách nhóm 'Áo thun nam' từ 300.000đ lên 360.000đ một ngày".
  - `POST /de-nghi/{ma}` body `{"hanh_dong": "dong_y"|"bo"|"hoan_tac"|"sua", "ma_bam", "gia_tri_moi"?: int}`.
    - `ma_bam` lệch → 409.
    - `sua` gọi `sua_so`. Vượt trần → 400 kèm câu của `ValueError`.
  - `POST /dung` body `{"bat": bool, "ly_do": str}` → ghi `qc_trang_thai.dung_khan_cap`.
  - `POST /tat-het` body `{"xac_nhan": "TẮT HẾT"}`. Câu xác nhận khác → 400. Đúng → tạo đề nghị `tat` cho mọi đối tượng quản lý đang chạy, kèm `dong_y` nguồn `chu_tat_het`.
  - `POST /tran` body `{"tien_te", "tran_ngay", "go_lai"}`.
    - `go_lai != tran_ngay` → 400.
    - `tran_ngay > tran_cung` → 400 "Mức này cao hơn trần người cài đặt đã đặt".
  - `POST /cho-len-cap` body `{"vai", "cap": 4|5}` → `so_duyet.record(ma_bai=f"QC-CAP-{vai}-{cap}", ma_bam="cap", hanh_dong="dong_y")`. Máy quảng cáo gọi `cap.len_cap_co_chu` ở vòng sau.
  - `GET /tong-quan` → chi hôm nay, trần, cấp và tiến độ từng vai, số việc tự làm hôm nay, số chờ duyệt.

- [ ] **Step 1: Viết test hỏng**
  - `test_post_without_signature_is_401`, kể cả khi gọi từ `127.0.0.1`.
  - `test_approve_with_wrong_hash_409`.
  - `test_raise_cap_needs_retype_and_hard_cap`.
  - `test_turn_everything_off_needs_exact_phrase`.
  - `test_pending_cards_use_owner_words`: không có "Lv", "token", "vai", "API".
- [ ] **Step 2–4: Hỏng → viết → đạt.**
- [ ] **Step 5: Commit.**

---

**Từ đây trở xuống chỉ làm sau khi nhánh `fanpage-1a` đã gộp vào `VanPhongAi`.** Trước Task 12: rebase `phong-quang-cao` lên nhánh đã gộp, chạy lại toàn bộ test 60–70.

**Việc phải xong trước khi Task 12 đăng ký máy quảng cáo chạy** (lần rà cuối ngày 08/12 tìm ra; xem mục 41 của `2026-12-08-phong-quang-cao-a-quyet-dinh.md`):

1. `thuc_hien`:
   - khi huỷ vì số đã đổi, cập nhật `qc_doi_tuong` theo lần đọc lại;
   - khi `khong_tim_thay`, đặt `KHONG_CON`.
2. Cầu chì: thời gian chờ 60 giây tính theo đối tượng, dựa trên dòng sổ `tat` gần nhất của hệ thống, không theo từng đề nghị.
3. `luat._so_lan_ghi_10p` không đếm dòng chưa từng gửi (`loi` trước `da_gui`).
4. Dọn dòng `cho_gui` cũ hơn 5 phút thành `loi`.
5. Cầu chì vẫn thử lại khi `luc` hỏng.
6. Sửa chỗ tính thiếu: đề nghị `ngan_sach` chưa rõ kết quả trên đối tượng cha không có ngân sách ngày.
7. Giới hạn số tên trong một tin nhắn (cả tin, không theo từng danh sách).
8. Bọc `_cau_hinh_log` để lỗi tạo tệp log không làm dừng máy.
9. `rollback` trong vòng đối soát từng dòng.
10. Hai test của `test_68` đang cố định `NOW = 08/12` nhưng lệnh chạy theo đồng hồ thật, nên sang ngày sau sẽ hỏng. Phải vá đồng hồ dùng trong `lenh`/`may` về `NOW`.

### Điều chỉnh sau khi gộp `VanPhongAi` @ `a84adfe` (09/12/2026)

Các điều chỉnh này có hiệu lực cao hơn chữ của Task 12–16 bên dưới.

Ràng buộc từ phiên điều phối:
- không đăng ký task Windows thật;
- không gọi Meta bằng token thật;
- không đụng `C:\CongTyAI` hay bản cài;
- không push, không gộp vào `VanPhongAi`;
- tránh `src/ai_office/phieu_*.py`, `webapp/phieu_routes.py` và `portal-v2/features/{issues,tasks,agents,org}`.

**Task 12**

- **server.py:** gắn `quang_cao_router` ngay sau `chu_router` (`server.py:1067`).
- **mcp_server.py:**
  - `tools/list` trả `MCP_TOOLS_V3 + QC_TOOLS` (`:644-645`);
  - trong `dispatch_tool`, nhánh `if name in QC_TOOL_NAMES` đặt trước `DESKTOP_BRIDGE_TOOLS` (`:572`), import lười như `dang_bai_cong_cu` (`:552-571`).
- **cli.py:** lệnh `quang-cao` nhận `extra_args` (`nargs=argparse.REMAINDER`, như `:523`) rồi chuyển sang `quang_cao.lenh.main`.
- **register-tasks.ps1:** thêm spec `AI-Office-Ads`.
  - Cùng trigger `logon-watch` với `$desktopSpec`, chạy `pythonw -m ai_office.quang_cao chay`.
  - Phải có **settings riêng**: `ExecutionTimeLimit` bằng 0 (không giới hạn) và `MultipleInstances IgnoreNew`. Không dùng `$watchSettings` 5 phút.
  - Cập nhật danh sách tên task trong `test_50` (`:573`) và `test_13` (`:1644`).
  - Chỉ kiểm bằng `-DryRun`.
- **may.py:**
  - chuyển khoá `bao_nguoi_cai_dat` qua `thong_bao.gui_nguoi_cai_dat(text)`, cho phép tiêm hàm khi test, như `dang_bai_cong_cu.py:251`;
  - báo chủ về cầu chì và tụt cấp qua `thong_bao.gui_chu(text)`. Hàm này ném `ValueError` khi gặp từ cấm ("vai", "phiếu", "Lv", "token"…), nên lời phải tránh các từ đó và phải bắt lỗi;
  - `start-office.ps1` giữ nguyên ở Task 12.

**Task 13**

- **office_ops.py** (số dòng hiện tại):
  - `_recompute_role_trust_summary` (`:1517`) bỏ qua dòng `chi-tien-quang-cao`;
  - `promote_trust_level` (`:1707`) từ chối kỹ năng này;
  - `trigger_trust_incident` (`:1817`, gồm nhánh hạ cả vai ở `:1910`): khi hạ dòng `chi-tien-quang-cao`, ghi thêm mốc sự cố `su_co:<vai>` qua `cap.su_co` hoặc cùng định dạng.
- **Đường ghi `skill_trust_levels` khác:** kiểm đường canary (`:2883`) và `skill_evolution.py:747`; không đường nào được nâng dòng `chi-tien-quang-cao`.
- **server.py:** `TrustPromoteRequest` (`:281`) thêm `skill_name: str | None`, và route `:2336` truyền giá trị này đi. Việc ánh xạ 403 đã có sẵn.
- **Chú thích:** đặt ở `RED_LANE_HARD_CAPPED_ACTIONS` (`:140`).

**Task 14**

- **Hook Bash/PowerShell:** mở rộng `handle_chan_ma_chu` (`office_hook.py:1509`), hoặc thêm hàm cạnh nó, để chặn lệnh có các chuỗi sau:
  - `ky-chu`, `secrets\quang-cao` / `secrets/quang-cao`, `CryptUnprotectData`;
  - `quang_cao` / `quang-cao` (module và lệnh);
  - `/api/v5/qc/`, `/api/v4/trust/`;
  - các tên bảng `owner_approvals`, `qc_tran`, `qc_trang_thai`, `skill_trust_levels`.

  Không chặn mọi lệnh `sqlite3` hay `office_brain.db`, vì các vai khác vẫn dùng.
- **Chặn đọc kho bí mật:** thêm luật `Read(...)` vào `permissions.deny` cho cả thư mục `<AI_OFFICE_HOME>/secrets/**`, theo mẫu `chu_token_deny_rules()` (`workspace_manager.py:941`).
- **Vai quảng cáo không được dùng Bash:** chặn bằng hook Bash/PowerShell/WebFetch cho phiên có vai `facebook-ads` / `tiktok-ads` / `google-ads`, như cách chặn `dang-bai`. Lý do: `disallowedTools` chỉ là lời khuyên, vì chat vai chạy bằng hồ sơ CEO.
- **`qc_de_nghi` chỉ cho đúng vai:**
  - matcher mới `mcp__ai-office-memory__qc_de_nghi` trong `workspace_manager._build_claude_settings` (`:962`; matcher ở `:1004-1065`; bản nâng cấp tự thêm nhóm còn thiếu);
  - handler theo mẫu `handle_dang_bai_ghi_so`, so `work_flow.chat_of_session(...)["vai"]` với `tool_input["vai"]`.
  - Giới hạn đã biết: `ops/so-phien.md` sửa được, ghi rõ trong mã.
- **Ký ở proxy `vnOfficeBridge.ts`:**
  - Trong khối `if (requestProvesOwner(...))` (`:1489`), với `POST /api/v5/qc/*`: đọc khoá từ `process.env.AI_OFFICE_KY_CHU_PATH`, ký HMAC-SHA256 trên `${method}\n${path không có query}\n${ts}\n${sha256(body)}`, thêm header `X-VanPhong-Ky: ${ts}.${hex}`. Cách ký phải khớp `khoa._hex_ky`.
  - **Không** ký `/api/v4/trust/*` (đường này đã dùng `chi_chu`).
  - Test đặt ở `pixel-office/server/__tests__/kyQuangCao.test.ts`.
  - `start-office.ps1` đặt `AI_OFFICE_KY_CHU_PATH` cho tiến trình :3100 (khối env `:275-278`).
  - `create_app` gọi `khoa.khoa_ky()` lúc khởi động, để khoá có trước khi node đọc.
  - Thêm dấu `x-vanphong-ky` vào `PIXEL_BUILD_MARKERS` (`package_release.py:69`).
- **Telegram:**
  - Nới kiểm callback ở `owner_telegram.py:407` để nhận `q:a:<ma>` / `q:b:<ma>`, xác nhận hai bước như `d:ok`;
  - bot tự ký bằng `khoa.ky(...)` rồi gọi `/api/v5/qc/de-nghi/{ma}`;
  - `callback_data` dưới 64 byte.

**Task 15**

- **Lịch 3 lượt mỗi ngày (9h, 14h, 20h):**
  - Máy quảng cáo tự xếp lệnh `he_thong` cho CEO (đã chạy liên tục), lưu dấu đã xếp ở `qc_trang_thai` khoá `luot:<YYYY-MM-DD>:<hh>`, viết lời tự đủ nghĩa như `vong_tuan.TEXT_HEN_GIO`.
  - **Không** thêm bước vào `vong_tuan.py` hay `register-tasks.ps1`.
  - Chỉ xếp cho công ty có tài khoản quảng cáo đang bật.
- **Màn hình:**
  - Khối "Quảng cáo" đặt cạnh `KhoiBaiChoDuyet` trong `ApprovalsPage.tsx` (`:382`), và một thẻ "Quảng cáo hôm nay" trên `ChuHomePage.tsx`;
  - dùng `getJson`/`postJson` của `@v2/api/portalApi.js`, Hoàn tác 10 giây như `baiLogic.ts`;
  - `/api/v5/chu/cho-duyet` thêm số `quang_cao` (đếm đề nghị chờ), để huy hiệu tính cả đề nghị quảng cáo.
- **Mẫu vai:** `ceo.md` thêm mục "Phòng Quảng cáo" sau `## Giao việc` (`:73`). `facebook-ads.md` viết lại như kế hoạch.

**Task 16**

- **docs/28:**
  - thêm mục "Phòng Quảng cáo (Meta)" sau mục ALL1 (`:95`), mỗi bước có cột "Đạt khi" và "Nếu hỏng";
  - bắt buộc đặt giới hạn chi tiêu trên Meta;
  - kiểm múi giờ tài khoản;
  - chạy `ket-noi` trong terminal thật;
  - sửa dòng 7 thành số task mới.
- **Phiên bản:** giữ 5.2.0, vì bản này chưa đóng gói.
- **Đóng gói:** không tạo gói phát hành (phiên điều phối lo). Chỉ chạy `test_14`.
- **Thử thật trên all1:** không làm.

### Task 12: Nối vào máy chủ, MCP, CLI và lịch Windows

**Files:**
- Modify:
  - `src/ai_office/webapp/server.py`: `app.include_router(quang_cao_router)` cạnh `chu_router`;
  - `src/ai_office/mcp_server.py`: nối `QC_TOOLS` vào danh sách `tools/list`; trong `dispatch_tool`, nhánh `if name in QC_TOOL_NAMES: return dispatch_qc_tool(store.conn, name, args, so_duyet.bay_gio())`;
  - `src/ai_office/cli.py`: lệnh con `quang-cao` chuyển tiếp nguyên tham số sang `quang_cao.lenh.main`;
  - `deploy/windows-vps/register-tasks.ps1`: thêm task `AI-Office-Ads`, trigger `AtLogOn` lặp mỗi 2 phút giống `$desktopSpec`. Lệnh là `pythonw.exe -m ai_office.quang_cao chay` bằng python của bản cài;
  - `deploy/windows-vps/start-office.ps1`: không đổi; máy quảng cáo không phụ thuộc :8080;
  - `src/ai_office/quang_cao/may.py`: sau mỗi vòng, đọc khoá `bao_nguoi_cai_dat` của `qc_trang_thai` và gửi qua hàm gửi kênh người cài đặt mà 1a đã làm (Task 7 và 8 của kế hoạch 1a, `thong_bao.gui_nguoi_cai_dat`), rồi xoá khoá. Cầu chì và tụt cấp gửi chủ qua đường thông báo Telegram cho chủ của 1a, lời theo luật lời cho chủ.
- Test: `tests/test_71_qc_noi_he_thong.py`

- [ ] **Step 1: Viết test hỏng**
  - `tools/list` của MCP có `qc_de_nghi`;
  - `ai-office quang-cao trang-thai --cong-ty x` chạy được;
  - `create_app` có đường `/api/v5/qc/cho-duyet`;
  - `register-tasks.ps1 -DryRun` in `AI-Office-Ads`.
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại `tests/test_46_so_duyet_va_api_chu.py`, `tests/test_13_video_pipeline_and_windows_vps.py`.
- [ ] **Step 5: Commit.**

### Task 13: Thang tin cậy và luật chung

**Files:**
- Modify:
  - `src/ai_office/office_ops.py`: `_recompute_role_trust_summary` bỏ qua dòng `skill_name == "chi-tien-quang-cao"`. `promote_trust_level` với `skill_name == "chi-tien-quang-cao"` ném `PermissionError("Cấp chi tiền quảng cáo chỉ đổi qua máy quảng cáo")`, kể cả khi có `ceo_override`;
  - `src/ai_office/webapp/server.py` (`/api/v4/trust/promote`): trả 403 cho trường hợp trên;
  - `templates/LUAT-CHUNG.md`: thêm mục "Chi tiền quảng cáo". Nội dung: thay đổi đi qua máy quảng cáo do cấp chi tiền và trần tiền quyết định; mọi đường chi tiền khác vẫn khoá cứng Làn Đỏ; AI không bao giờ tự nâng cấp chi tiền;
  - comment ở `office_ops.py:139` trỏ tới luật này. Tập `RED_LANE_HARD_CAPPED_ACTIONS` giữ nguyên.
- Test: `tests/test_72_qc_thang_tin_cay.py`

- [ ] **Step 1: Viết test hỏng**
  - cấp chi tiền 5 không làm cấp chung của vai thành 5;
  - `POST /api/v4/trust/promote` với `skill_name` chi tiền → 403;
  - `LUAT-CHUNG.md` có tiêu đề "Chi tiền quảng cáo".
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại `tests/test_37_exp_len_cap.py`, `tests/test_07_nine_staff_trust_sepay_and_ebook_ops.py`.
- [ ] **Step 5: Commit.**

### Task 14: Chốt an toàn: hook, chữ ký của portal và Telegram

**Files:**
- Modify:
  - `src/ai_office/hooks/office_hook.py`: trong `handle_pre_tool_use`, thêm hai chặn:
    - `Read`, `Glob`, `Grep` hoặc `Bash` có đường dẫn chứa thư mục `secrets` của `resolve_registry_dir()` → deny "Không được đọc kho bí mật";
    - `Bash` hoặc `PowerShell` có chuỗi `127.0.0.1:8080` hay `localhost:8080` cùng `/api/v5/qc/` hoặc `/api/v4/trust/` → deny;
  - `office_hook.py`, nhánh mới cho công cụ `mcp__ai-office-memory__qc_de_nghi`: `work_flow.chat_of_session(root, session_id)` phải bằng `tool_input["vai"]`, nếu không thì deny "Chỉ vai <vai> được đề nghị cho chính mình";
  - `pixel-office/server/src/vnOfficeBridge.ts`: khi proxy `POST /api/v5/qc/*` và `POST /api/v4/trust/*`, thêm header `X-VanPhong-Ky`. Khoá đọc từ `resolve_registry_dir()/secrets/ky-chu.key`; đường dẫn do `start-office.ps1` truyền qua biến môi trường `AI_OFFICE_KY_CHU_PATH`;
  - `src/ai_office/owner_telegram.py`: thẻ duyệt quảng cáo (`q:a:<ma>`, `q:b:<ma>`), xác nhận hai bước như `d:ok`, gọi :8080 có ký;
  - `deploy/windows-vps/start-office.ps1`: đặt `AI_OFFICE_KY_CHU_PATH` cho tiến trình :3100.
- Test: `tests/test_73_qc_chot_an_toan.py`, `pixel-office/server/test/kyQuangCao.test.ts`

- [ ] **Step 1: Viết test hỏng**
  - hook deny `Read` `...\.ai-office\secrets\quang-cao\all1-1.bin`;
  - hook deny Bash `curl -X POST http://127.0.0.1:8080/api/v5/qc/de-nghi/QC-1`;
  - phiên CEO gọi `qc_de_nghi` với `vai="facebook-ads"` → deny; phiên `facebook-ads` → allow;
  - proxy thêm chữ ký và :8080 chấp nhận chữ ký đó;
  - Telegram `q:a` không xác nhận lần hai thì không ghi.
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại `tests/test_48_chot_chrome.py`, `tests/test_29_owner_telegram.py`, `tests/test_38_cho_chu.py`.
- [ ] **Step 5: Commit.**

### Task 15: Vai quảng cáo, CEO, màn hình duyệt

**Files:**
- Modify:
  - `templates/agents/facebook-ads.md`: viết lại SOUL và giới hạn cứng. Đọc số bằng `qc_so_lieu`; đề nghị bằng `qc_de_nghi`; xem kết quả bằng `qc_trang_thai`. Không bao giờ nói "đã làm" khi `qc_trang_thai` chưa báo `da_lam`. Vẫn `disallowedTools: Bash, NotebookEdit, WebSearch, WebFetch`. Bỏ câu "chỉ dùng lệnh đọc". Giữ đường CSV cho trường hợp chưa có kết nối;
  - `templates/modules/facebook-ads/skills/doc-so-quang-cao-facebook/SKILL.md` và `de-xuat-ngan-sach-facebook/SKILL.md`: dùng công cụ thay cho file;
  - `templates/agents/ceo.md`: mục "Phòng Quảng cáo":
    - lệnh `duyet` có `qc_de_nghi` → nói lại với chủ bằng lời, nhắc nút Duyệt;
    - báo cáo 21:00 gọi `qc_bao_cao`;
    - ba lượt giao việc mỗi ngày (9 giờ, 14 giờ, 20 giờ) bằng lệnh `he_thong`;
  - lịch ba lượt trên: dùng đúng cơ chế mà Task 6 của kế hoạch 1a dùng để gửi lệnh `he_thong` theo lịch Windows;
  - `pixel-office/webview-ui/src/portal-v2/features/approvals/ApprovalsPage.tsx`: khối "Quảng cáo" lấy `/api/v5/qc/cho-duyet`, có nút Duyệt, Bỏ, Sửa số, và 10 giây Hoàn tác. Thêm thẻ "Quảng cáo hôm nay" từ `/tong-quan` trên trang chính của 1a.
- Test: `tests/test_74_qc_vai_va_ceo.py`, `pixel-office/webview-ui/test/portalV2QuangCao.test.tsx`

- [ ] **Step 1: Viết test hỏng**
  - `facebook-ads.md` có `qc_de_nghi` và không còn "Không bao giờ tự tạo, bật, tắt";
  - `ceo.md` có `qc_bao_cao`;
  - trang Cần duyệt hiện thẻ quảng cáo và gửi đúng `ma_bam`;
  - Hoàn tác hiện trong 10 giây.
- [ ] **Step 2–4: Hỏng → viết → đạt;** chạy lại `tests/test_12_templates_and_upgrade.py`; vitest; eslint; `npm run build`.
- [ ] **Step 5: Commit.**

### Task 16: Danh sách việc người cài đặt, thử thật trên all1, đóng gói

**Files:**
- Modify: `docs/28-cai-dat-tai-cho-va-thu-tay.md` (của 1a). Thêm mục "Phòng Quảng cáo (Meta)":
  - tạo ứng dụng loại Business trong Business Manager của khách;
  - tạo System User và giao tài khoản quảng cáo;
  - tạo token không hết hạn;
  - `ai-office quang-cao ket-noi`, `tai-khoan`, `giao`, `tran`, `muc-tieu`;
  - đặt giới hạn chi tiêu tài khoản trong Ads Manager;
  - mỗi mục có cột "Đạt khi" và "Nếu hỏng".
- Modify: `docs/22-tach-code-va-ban-cai.md` (một dòng); `pyproject.toml`, `.claude-plugin/plugin.json` (tăng phiên bản phụ).

- [ ] **Step 1: Viết mục docs/28 như trên.**
- [ ] **Step 2: Chạy toàn bộ test Python và web; lint; `npm run build`; `scripts/package_release.py`.** Kiểm gói có `src/ai_office/quang_cao/` và không có tệp `tests/qc_meta_gia.py`.
- [ ] **Step 3: Thử tay trên all1, chỉ khi chủ dự án bảo.**
  - Trần 100.000đ một ngày, một chiến dịch thử.
  - Lv.1 đề nghị giảm ngân sách → thẻ Duyệt tới web và Telegram → duyệt → Ads Manager đổi đúng.
  - `trang-thai` hiện tiến độ lên cấp.
  - Bấm dừng khẩn cấp → đề nghị mới bị từ chối.
- [ ] **Step 4: Commit.**

## Ngoài kế hoạch này

- Giai đoạn B: Meta tạo chiến dịch, nhóm, quảng cáo; tải ảnh và video; sao chép; nhắm chọn; nội dung (dùng `rui_ro.tu_rui_ro`).
- Giai đoạn C: TikTok.
- Giai đoạn D: Google Ads.
- Trang web cho người cài đặt.
- Chạy máy quảng cáo bằng tài khoản Windows riêng.

Mỗi giai đoạn sẽ có kế hoạch riêng.

## Song song và thứ tự

- Task 1 → 2, 3 (song song) → 4, 5 (song song) → 6 → 7 → 8 → 9 → 10, 11 (song song).
- Task 12 → 13, 14 (song song) → 15 → 16. Các task này chỉ làm sau khi `fanpage-1a` đã gộp.
