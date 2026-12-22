---
name: nang-cap
description: "Dùng khi Engine VanPhongAI đã cập nhật bản mới và chủ doanh nghiệp muốn nâng cấp an toàn luật chung, hồ sơ vai, skill và danh mục của công ty qua bộ so sánh 3 chiều ai-office upgrade-company mà không mất dữ liệu wiki, bộ nhớ hay file đã tự sửa."
---

# Nâng cấp công ty AI (VanPhongAI v5 — So sánh 3 chiều an toàn)

Skill này đưa một công ty đã dựng lên bản mới của Engine `VanPhongAI` qua cơ chế so sánh 3 chiều (`workspace_upgrade.py` / `ai-office upgrade-company`). Ba nguyên tắc: **sao lưu trước, không đụng tới dữ liệu thương hiệu (`wiki/*.md`, `.memory/office_brain.db`), không ghi đè thứ thương hiệu đã tự sửa**.

## Trước khi bắt đầu

| Thấy gì | Làm gì |
|---|---|
| Không có `company.json` hoặc thư mục đang mở chính là Engine repo (`VanPhongAI`) | Dừng. Không bao giờ chạy nâng cấp lên chính thư mục mã nguồn Engine; báo chủ trỏ đúng `--workspace` của công ty |
| Có phiếu `ĐANG LÀM` (`in_progress`) trong `tasks/` hoặc `office_tasks` | Hỏi chủ: đợi các việc đó xong, hay nâng cấp ngay. Chủ chọn mới làm tiếp |
| Sẵn sàng | Chạy thử (`dry-run`) để trình bảng thay đổi cho chủ trước |

Nói với chủ trong 4 dòng: đang kiểm tra bản nâng cấp từ Engine nào, sao lưu toàn phần sẽ tạo ở `luu-tru/truoc-nang-cap-<YYMMDD>/`, chỉ các file khuôn chưa tự sửa mới được thay, và chủ sẽ duyệt bảng 5 nhóm trước khi chạy `--apply`.

## Bước 1: Chạy thử bảng thay đổi 3 chiều (`ai-office upgrade-company`)

Chạy lệnh dry-run (KHÔNG truyền `--apply`) để Engine quét và phân loại toàn bộ file thuộc phạm vi quản lý:

```powershell
ai-office --workspace "<Đường dẫn workspace>" upgrade-company
```

(Mặc định Engine lấy `engine_root` trong `company.json`; nếu vừa nhận gói `.zip` bàn giao mới, cách nhanh nhất là giải nén rồi nhấp đúp `CAP-NHAT.cmd` trong thư mục đó: nó thay phần mềm và chạy luôn bước `--apply` này cho mọi công ty. Thư mục cài lỡ bị xoá cũng dùng đúng tệp đó: nó cài lại vào chỗ cũ, công ty giữ nguyên. Làm tay thì giải nén sang thư mục mới, chạy `CAI-DAT-NHANH.cmd` hoặc `cai-dat.ps1 -Muc 1 -DangKyPlugin` để trỏ lại editable venv `vanphong-core`, `AI_OFFICE_ENGINE_ROOT` và Plugin `vanphong-ai` sang bản mới, rồi truyền `--engine-root "<Thư mục gói zip mới>"` khi chạy `upgrade-company` — toàn bộ thư mục dữ liệu máy (`AI_OFFICE_HOME`, mặc định `%USERPROFILE%\.ai-office`), `wiki/`, `ops/` và `.memory/` đều được giữ nguyên 100%.)

### Phạm vi file được Engine quản lý

| Trong workspace công ty | Đối chiếu với bản mới trong `templates/` |
|---|---|
| `CLAUDE.md` | `templates/LUAT-CHUNG.md` |
| `.claude/agents/<slug>.md` (vai lõi + module đã bật/đã cài) | `templates/agents/<slug>.md` |
| `.claude/skills/<skill>/<rel>` (skill lõi + skill của module đang bật + lifecycle skill) | `templates/skills/...`, `templates/modules/<vai>/skills/...`, `templates/lifecycle-skills/...` |
| `ops/danh-muc/<module>.md` (danh mục của module đang bật) | `templates/modules/<module>/DANH-MUC-SKILL.md` |

**Bất khả xâm phạm (tuyệt đối không bao giờ chạm hoặc ghi đè):**
- Toàn bộ 13 trang nền và bản soi trong `wiki/*.md` và `wiki/<phòng>/`.
- Kho ký ức `.memory/office_brain.db`.
- `CURRENT_RULES.md`, `company.json`, `ops/DECISIONS.md`, `ops/so-phien.md`.
- File bí mật ngoài workspace tại `<registry_dir>/secrets/<slug>.env`.

### 5 nhóm phân loại 3 chiều (so với `luu-tru/khuon-goc/`)

Engine chuẩn hóa `\r\n` → `\n` và Unicode **NFC** trước khi băm SHA-256 (nên khác biệt CRLF/LF trên Windows không gây báo nhầm), và **bỏ qua dòng `model:` ở đầu YAML frontmatter của `.claude/agents/*.md`** khi đối chiếu:

| Nhóm trong JSON (`category`) | Tên hiển thị | Điều kiện | Khi `--apply` |
|---|---|---|---|
| `new` | Mới | Khuôn mới có, workspace chưa có | Tự động thêm + lưu bản gốc vào `luu-tru/khuon-goc/` |
| `identical` | Giống | Nội dung workspace trùng khớp khuôn mới | Bỏ qua (đảm bảo bản gốc đồng bộ) |
| `replaceable` | Thay được | Nội dung workspace trùng `luu-tru/khuon-goc/` nhưng khuôn mới đã cập nhật | Thay bằng bản mới + cập nhật `luu-tru/khuon-goc/` (riêng `.claude/agents/*.md` **luôn giữ nguyên dòng `model:` hiện tại của công ty**) |
| `custom_modified` | Thương hiệu đã tự sửa | Nội dung workspace khác cả khuôn mới lẫn `luu-tru/khuon-goc/` | **Giữ nguyên** (chỉ ghi đè nếu chủ duyệt rõ từng đường dẫn qua `--approve`) |
| `unknown` | Không rõ | Thiếu file đối chiếu trong `luu-tru/khuon-goc/` và nội dung khác khuôn mới | **Giữ nguyên**, hỏi chủ quyết định (chỉ ghi đè khi có `--approve`) |

### Mã phiếu con (từ bản 0.13.0)

Phiếu con tạo từ bản này mang mã phiếu phòng cha cộng một chữ thường, ví dụ `261130-09a`. Phiếu con cũ giữ nguyên mã, không đổi tên. Soát `tasks/`: hai file cùng ô `ma` thì đưa vào bảng duyệt ở dòng "Trùng mã phiếu", đề xuất đổi mã phiếu tạo sau sang mã kế tiếp còn trống và chuyển thư mục thành phẩm theo. Không tự đổi trước khi chủ duyệt.

## Bước 2: Trình chủ duyệt bảng thay đổi

Lệnh dry-run thuộc Làn Đỏ `modify_rules_agents_skills`. Trình bảng tổng hợp từ JSON trả về và lập phiếu cần chủ duyệt như mọi việc Làn Đỏ (mục 8 của `CLAUDE.md`), ghi mã phiếu và đúng bảng sẽ áp. Mời chủ bấm nút ở Hộp thư hoặc gõ `Duyệt <mã>` / `Sửa <mã>: <lý do>`; không đặt lựa chọn `Duyệt` trong biểu mẫu hỏi đáp. Biểu mẫu (`AskUserQuestion`, mục 12) chỉ hỏi phạm vi: `Cả bảng` (Đề xuất), `Từng dòng`, `Chưa nâng cấp`. Có dòng `custom_modified`, `unknown` hay `Trùng mã phiếu` thì thêm một câu chọn nhiều cho các file hoặc phiếu đó. Chủ chọn `Từng dòng`: hỏi tiếp bằng câu chọn nhiều, mỗi lựa chọn một dòng của bảng.

```markdown
## Nâng cấp workspace lên Engine [SCHEMA_VERSION]

- Thư mục sao lưu sẽ tạo tại: `luu-tru/truoc-nang-cap-[YYMMDD]/`
- Bảo toàn 100%: `wiki/*.md`, `.memory/office_brain.db`, `CURRENT_RULES.md`, `company.json`, `ops/DECISIONS.md`, `ops/so-phien.md`, mọi dòng `model:` của nhân sự và toàn bộ bí mật ngoài workspace.

| Nhóm | Số file | Danh sách file |
|---|---|---|
| Mới (`new`) | | |
| Giống (`identical`) | | |
| Thay được (`replaceable`) | | |
| Giữ nguyên vì đã tự sửa (`custom_modified`) | | |
| Không rõ / thiếu khuôn gốc (`unknown`) | | |
| Trùng mã phiếu | | [mã trùng, file trong tasks/, đề xuất đổi] |
```

Nếu chủ muốn ghi đè một file cụ thể thuộc nhóm `custom_modified` hoặc `unknown`, hỏi xác nhận đúng đường dẫn tương đối (`rel_path`) để truyền vào cờ `--approve`. Nếu chủ muốn tự ghép phần sửa tay với bản mới: chép bản mới sang `de-xuat/<YYMMDD>-nang-cap-<tên>/` và dùng skill `vong-doi-skill`, không ghi đè thẳng.

Bản Engine mới có thể đã gộp sẵn phần chủ duyệt sửa tay, ví dụ hồ sơ `san-xuat` và skill `dung-video-flow` của nhánh ALL1 WorkFlow. Với tệp `custom_modified` hoặc `unknown`: so bản đang có với khuôn mới. Mọi chỗ sửa tay đều đã có trong khuôn mới thì đề xuất `--approve` cho đúng tệp đó (Đề xuất); bản cũ vào `luu-tru/truoc-nang-cap-<ngày>/`. Còn chỗ sửa khác thì đề xuất giữ nguyên hoặc ghép qua `de-xuat/`.

**Xong khi:** phiếu đã có lời duyệt do hệ thống ghi (nút, hoặc dòng "Hệ thống duyệt qua chat: … đã ghi").

## Bước 3: Áp dụng nâng cấp an toàn (`ai-office upgrade-company --apply`)

Sau khi chủ duyệt, chạy lệnh áp dụng (kèm `--approve <rel_path>` chỉ cho những file chủ cho phép ghi đè nếu có):

```powershell
ai-office --workspace "<Đường dẫn workspace>" upgrade-company --apply
```

Lệnh `--apply` thực hiện tuần tự và an toàn:
1. Tạo thư mục sao lưu `luu-tru/truoc-nang-cap-<YYMMDD>/` (tự thêm hậu tố giờ `-<HHMMSS>` hoặc số thứ tự nếu nâng cấp nhiều lần trong cùng ngày để không bao giờ ghi đè bản sao lưu trước), chép trọn `CLAUDE.md`, `.claude/` và `ops/` vào đó (bỏ qua `.memory/` và `luu-tru/`).
2. Chỉ ghi đè các file `new`, `replaceable` (và những file nằm trong `--approve`). Với mọi `.claude/agents/<slug>.md` được nâng cấp, giữ nguyên giá trị `model:` đang có của doanh nghiệp.
3. Cập nhật `luu-tru/khuon-goc/` tương ứng với các file vừa được nâng cấp để lần nâng cấp sau tiếp tục so sánh 3 chiều chính xác.
4. Cập nhật `ops/phien-ban.md` (chuẩn Unicode NFC): ghi lại thời điểm, phiên bản Engine (`5.0.0`), đường dẫn `backup_dir`, số file đã áp dụng và danh sách file tự sửa được giữ nguyên, **bảo toàn nguyên vẹn** bảng `## Thương hiệu đã tự sửa` đã có.
5. Ghi một file quyết định ngắn vào `quyet-dinh/` nêu việc nâng cấp và cách chủ đã duyệt (nút hay dòng "Hệ thống duyệt qua chat: … đã ghi"); không tự viết lời duyệt thay chủ.

**Xong khi:** lệnh trả `"ok": true`, `ops/phien-ban.md` đã ghi nhận phiên bản mới và `backup_dir` tồn tại đủ file.

## Bước 4: Kiểm lại và hoàn tất

1. Mở phiên mới (hoặc chạy ngay) kiểm tra sức khỏe và an toàn bằng `/kiem-tra` (`ai-office --workspace "<ws>" doctor --audit-safety`).
2. Báo chủ 3 ý:
   - Đã áp dụng bao nhiêu file (`applied`), giữ nguyên bao nhiêu file tùy biến (`skipped`), và các `model:` đã được bảo toàn (`preserved_models`).
   - Thư mục sao lưu nằm ở `backup_dir` (khi cần khôi phục chỉ cần chép `CLAUDE.md`, `.claude/`, `ops/` từ `backup_dir` về gốc workspace).
   - Mọi trang `wiki/*.md` và `.memory/office_brain.db` vẫn nguyên vẹn 100%.

## Luật cứng

- Tuyệt đối không chạy `--apply` trước khi chủ duyệt bảng thay đổi.
- Tuyệt đối không tự nâng cấp vào chính thư mục Engine (`VanPhongAI`).
- Tuyệt đối không xóa, sửa hoặc ghi đè `wiki/*.md`, `.memory/office_brain.db`, `CURRENT_RULES.md`, `company.json`, `ops/DECISIONS.md`, `ops/so-phien.md` hay file bí mật ngoài workspace.
- Không ghi đè file thuộc nhóm `custom_modified` hoặc `unknown` nếu không có `--approve <rel_path>` do chủ duyệt.
- Không bật thêm vai mới trong lúc nâng cấp; bật vai là việc của `/them-nhan-su` (`ai-office enable-role`).

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bản mới chắc tốt hơn, truyền `--approve` hết cho đồng bộ" | Thứ thương hiệu đã tự sửa là thứ chủ đã duyệt. Ghi đè là xóa một quyết định của chủ. |
| "Sao lưu rồi nên chạy `--apply` luôn khỏi trình bảng" | Sao lưu để quay lại khi có sự cố, không phải để bỏ qua cổng duyệt Làn Đỏ. |
