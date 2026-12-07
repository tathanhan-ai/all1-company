# 22. Tách code và bản cài: đóng gói, cập nhật, làm sạch VPS

Ngày: 2026-12-05. Trạng thái: đã code, test và cập nhật thật all1 lên 5.1.0; ngày 2026-12-06 gỡ sạch VPS và cài lại từ gói 5.1.2.

## 1. Quyết định của chủ

- VPS này là nơi viết code, đóng gói và thử sản phẩm.
- Công ty all1 (ALL1VN, `C:\CongTyAI\all1`) là **khách thử đầu tiên**: dữ liệu thật, nhưng nhận bản mới sớm, qua đúng lệnh cập nhật như khách.
- Code chỉ vào bản cài qua **gói zip + lệnh cập nhật**. Không chép tay nữa.
- Giữ thư mục `C:\VanPhongAI`; mỗi lần cập nhật cất bản cũ để quay lại khi lỗi.
- Thử cài sạch làm ngay trên VPS này: khi chủ yêu cầu, gỡ phần đã cài rồi cài lại từ gói.
- Đóng gói thử: các file mới được `git add`, **không commit** (chủ cho phép ngày 2026-12-05). Bản giao khách phải lấy từ một commit có số phiên bản.
- Lệnh cập nhật ở đây là nền cho nút "khách bấm cập nhật" trên web sau này.

## 2. Bốn vùng

| Vùng | Đường dẫn | Ai được ghi | Khi gỡ để cài lại |
|---|---|---|---|
| 1. Code | `C:\Code\VanPhongAI` (git) | Chỉ người phát triển | Không bao giờ đụng |
| 2. Gói phát hành | `C:\Code\VanPhongAI\dist\VanPhongAI-v<phiên bản>.zip` và `.sha256` (git bỏ qua) | Chỉ `scripts/package_release.py` | Không đụng |
| 3. Bản cài | `C:\VanPhongAI` (giải nén từ gói); `C:\VanPhongAI-cap-nhat` (bản cũ, giải nén tạm); `AI_OFFICE_HOME` (từ 5.1.2 mặc định `%USERPROFILE%\.ai-office`; bản cài cũ `%LOCALAPPDATA%\ai-office`: venv, công cụ, bí mật, `workspaces.json`, nhật ký, trạng thái); `%USERPROFILE%\.pixel-agents`; các task `AI-Office-*`; PATH và biến `AI_OFFICE_*` của người dùng | Chỉ bộ cài, `cap-nhat.ps1`, `go-cai-dat.ps1` | Dời vào bản sao lưu |
| 4. Dữ liệu công ty | `C:\CongTyAI\<slug>` | Văn phòng AI và chủ | Mặc định giữ; dời vào bản sao lưu khi có `-XoaCaDuLieu` |

Ngoài 4 vùng còn tài khoản Claude, Claude Desktop, connector all1 và các đoạn chat. Script không đụng phần này; những bước phải làm tay được in ra.

Luật:
- Không sửa tay trong vùng 3. Muốn sửa thì sửa ở vùng 1, đóng gói, rồi cập nhật.
- Vùng 3 không chứa dữ liệu chạy của công ty.
- Bí mật chỉ nằm ở `<AI_OFFICE_HOME>\secrets`.

## 3. Hiện trạng đang trộn (kiểm ngày 2026-12-05) và cách xử lý

1. **Bản cài là bản chép tay cả thư mục code.**
   - `C:\VanPhongAI` có cả `tests/`, `docs/`, `.claude/`, `agents/`, `ops/`, `wiki/`, `departments/`.
   - Hết khi chạy cập nhật thật lần đầu: bản chép tay được cất vào `C:\VanPhongAI-cap-nhat\ban-cu\`.
2. **Dữ liệu chạy bị ghi vào thư mục cài.**
   - Gồm `C:\VanPhongAI\.memory\office_brain.db` và `ops\TRUST_LADDER.md`.
   - Nguyên nhân: bộ cài đặt biến người dùng `AI_OFFICE_ENGINE_ROOT=C:\VanPhongAI`. Lệnh `ai-office` chạy không có `--workspace` (và cả bộ test chạy trên máy này) coi biến đó là thư mục công ty.
   - **Đã sửa:**
     - `cli._resolve_root` chỉ coi thư mục cài là thư mục công ty khi nó có `ops/` hoặc `company.json` (thư mục code dùng làm công ty mẫu). Nếu không, lệnh dùng công ty đang hoạt động trong `workspaces.json`.
     - `tests/conftest.py` cho mỗi test một `AI_OFFICE_HOME` riêng và bỏ `AI_OFFICE_ENGINE_ROOT`/`AI_OFFICE_ROOT`, để test không ghi vào máy thật.
3. **Skill được chép tay vào all1.**
   - Từ nay `cap-nhat.ps1` chạy `upgrade-company --apply`.
   - Xem trước với bản 5.1.0: cả 60 file mà lệnh quản lý trong all1 đã giống hệt bản mới, nên lần đầu không có gì bị ghi.
4. **Thư mục code chưa đóng gói được.**
   - **Đã sửa:** đã `npm ci` và `npm run build` trong `C:\Code\VanPhongAI\pixel-office`. `dist/` và `node_modules/` không vào git.
5. **Gói chỉ lấy file git đang theo dõi.** Đã `git add` 28 file mới (chưa commit). Gói 5.1.0 đã được kiểm:
   - mọi file trong `src`, `templates`, `deploy/windows-vps`, `bin`, `mcp` đều có trong gói;
   - không lọt `tests`, `docs`, `.claude`, `agents`, `ops`, `wiki`;
   - 44 module Python import được từ gói giải nén;
   - web trong gói có thẻ Telegram.
6. **venv cài kiểu editable, trỏ vào `C:\VanPhongAI\src`.** Giữ nguyên, vì đường dẫn không đổi. `cap-nhat.ps1` chỉ cài lại thư viện khi `pyproject.toml` đổi (không tính số phiên bản).

## 4. Quy trình mới

### 4.1 Phát hành (làm ở vùng 1)

1. Sửa code và chạy test.
2. Dựng web: `npm run build` ở `C:\Code\VanPhongAI\pixel-office`.
3. Tăng số phiên bản ở `pyproject.toml` và `.claude-plugin/plugin.json` (5.1.0, 5.1.1…).
4. `git add` file mới. Với bản giao khách thì commit luôn.
5. Chạy `python scripts/package_release.py`. Kết quả là `dist\VanPhongAI-v<phiên bản>.zip` kèm `.sha256`.

### 4.2 Cập nhật: `deploy\windows-vps\cap-nhat.ps1 -Goi <zip> [-DryRun]`

1. **Kiểm gói:**
   - file `.sha256` đi kèm phải khớp;
   - đúng một thư mục gốc `VanPhongAI-v<phiên bản>`, khớp với `pyproject.toml` trong gói;
   - đủ file bắt buộc, không có đường dẫn `..` hay đường dẫn tuyệt đối;
   - không cài bản cũ hơn bản đang chạy, trừ khi có `-ChoPhepHaBan`.
2. **Chọn thư mục cài:**
   - Mặc định là thư mục chứa script. Nếu chạy từ thư mục code (có `.git`), lấy `engine_root` trong `workspaces.json`.
   - **Từ chối thư mục có `.git`.**
3. **Tự chép mình** ra `C:\VanPhongAI-cap-nhat\chay\<giờ>\` rồi chạy bản chép, vì thư mục cài sắp bị dời.
4. **Giải nén** vào `C:\VanPhongAI-cap-nhat\giai-nen\<giờ>\`. Thư mục này cùng ổ đĩa, nên đặt bản mới vào chỗ cũ chỉ là đổi tên.
5. **Dừng:**
   - tạm tắt các task `AI-Office-*` (nhớ task nào đang bật hoặc đang chạy);
   - chạy `stop-office.ps1`;
   - dừng `ai_office.cli telegram|tunnel|desktop-watch`, và `cloudflared` nằm trong `AI_OFFICE_HOME`.
6. **Đổi bản:** dời `C:\VanPhongAI` sang `C:\VanPhongAI-cap-nhat\ban-cu\<bản cũ>-<giờ>`, rồi đặt bản mới vào. Dời lỗi (có chương trình đang mở file) thì chưa đổi gì: bật lại dịch vụ và thoát với mã 1.
7. **Thư viện:**
   - `dependencies` của Pixel Office không đổi thì dời `node_modules` cũ sang bản mới; đổi thì `npm install --omit=dev`.
   - `pyproject.toml` đổi (ngoài số phiên bản) thì `uv pip install -e C:\VanPhongAI[neural,web,creative]`.
8. **Bật lại:** chạy `start-office.ps1` nếu trước đó dịch vụ đang chạy (script này tự kiểm sức khoẻ `:8080`/`:3100`), rồi bật lại các task như cũ.
9. **Lỗi ở bước 6–8 thì tự quay về bản cũ** (cả `node_modules`). Bản lỗi để ở `ban-cu\hong-<bản mới>-<giờ>`. Mã thoát 2. Nếu quay về cũng lỗi thì mã 3, kèm hướng dẫn dời tay.
10. **Nâng cấp từng công ty:** `upgrade-company --apply` (tự sao lưu vào `luu-tru/truoc-nang-cap-<ngày>/`, không ghi đè file chủ đã sửa). Lỗi ở bước này chỉ báo cảnh báo, bản mới vẫn chạy.
11. **Dọn:** giữ 2 bản cũ gần nhất (`-GiuBanCu`). Nếu plugin đổi, nhắc tải `vanphong-ai-plugin.zip` lên lại trong Claude Desktop.
12. **Ghi lại:**
    - nhật ký ở `<AI_OFFICE_HOME>\logs\cap-nhat.log`;
    - trạng thái ở `<AI_OFFICE_HOME>\state\cap-nhat.json` (`ket_qua`: `xong` | `quay_lai` | `loi_nang` | `tu_choi`), để web hiển thị sau này.

### 4.3 Gỡ để cài lại: `deploy\windows-vps\go-cai-dat.ps1 [-XoaCaDuLieu] [-DryRun]`

- **Không xoá gì: mọi thứ được dời** vào `C:\SaoLuu-VanPhongAI\<giờ>\`, kèm file `DOC-TRUOC.txt` ghi từng mục được dời từ đâu, để khôi phục.
- **Mặc định:**
  - gỡ các task `AI-Office-*` và dừng dịch vụ;
  - dời bản cài, `C:\VanPhongAI-cap-nhat`, `AI_OFFICE_HOME` (gồm cả bí mật; cả `%LOCALAPPDATA%\ai-office` của bản cài cũ nếu còn) và `%USERPROFILE%\.pixel-agents`;
  - bỏ đường dẫn ai-office khỏi PATH và các biến `AI_OFFICE_*` của người dùng;
  - giữ thư mục công ty và chép lại `workspaces.json`, để công ty vẫn có trong danh sách khi cài lại.
- **`-XoaCaDuLieu`:** dời thêm các thư mục công ty vào `cong-ty\<slug>`.
- **Xác nhận:** phải gõ đúng "đồng ý" (hoặc `-XacNhan 'đồng ý'`).
- **Từ chối gỡ:** ổ đĩa gốc, thư mục người dùng, `%USERPROFILE%\.claude`, và thư mục có `.git` + `pyproject.toml` (thư mục code).
- **Không đụng:** Claude Desktop và tài khoản. Script in các bước tay còn lại: gỡ plugin, lưu trữ đoạn chat Trực ban cũ.
- **`-BoQuaDichVu`:** chỉ dời thư mục, không đụng task, tiến trình, PATH và biến môi trường (dùng cho test).

### 4.4 Thử cài sạch trên VPS này (chỉ khi chủ yêu cầu)

1. Chạy `go-cai-dat.ps1`, có hoặc không kèm `-XoaCaDuLieu`.
2. Chép gói ra, giải nén vào `C:\VanPhongAI`, chạy `CAI-DAT-NHANH.cmd`.
3. Kiểm theo danh sách kiểm khi cài tại chỗ, đúng như ở nhà khách.

## 5. Tiến độ

| Việc | Trạng thái |
|---|---|
| Sửa lệnh ghi dữ liệu chạy vào thư mục cài | Xong (`cli._resolve_root`, `tests/conftest.py`) |
| Dựng web trong thư mục code | Xong |
| `git add` file mới, bản 5.1.0, đóng gói, kiểm gói | Xong: `dist\VanPhongAI-v5.1.0.zip`, 738 file |
| `cap-nhat.ps1` + `go-cai-dat.ps1` + test | Xong: `tests/test_30_tach_code_va_ban_cai.py`, 16 test |
| Bộ test đầy đủ | 309 qua; còn 6 lỗi cũ không liên quan (test_04, 05, 06, 08, 09, 11). Ba test đóng gói của test_14 đã xanh. `files_count` của `package_release.py` giờ tính cả `vanphong-ai-plugin.zip` |
| Chạy thử `cap-nhat.ps1 -DryRun` trên bản cài thật | Xong: 5.0.0 → 5.1.0, tạm tắt 8 task, nâng cấp all1 |
| Cập nhật thật all1 lên 5.1.0 | Xong lúc 23:51 ngày 2026-12-05, mã thoát 0. Bản chép tay 5.0.0 cất ở `C:\VanPhongAI-cap-nhat\ban-cu\5.0.0-20261205-235144`. Bản cài giờ chỉ còn file của gói (không còn `tests`, `docs`, `.claude`, `.memory`, `ops`). all1: 60/60 file đã giống bản mới, không file nào bị ghi. 8 task bật lại; watchdog báo "on". Web `:3100` phục vụ đúng bản web trong gói |
| Web bị tắt trước khi cập nhật | Test `stop-office.ps1` trong `test_13` quét tắt tiến trình theo cổng 8080/3100, nên giết luôn web thật khi chạy bộ test trên VPS. **Đã sửa:** test dùng cổng 18979/13979; chạy lại test thì web thật vẫn sống. Web được bật lại bằng `start-office.ps1` của bản 5.1.0 |
| Plugin trong Claude Desktop | Gói mới chỉ khác `plugin.json` (số phiên bản). Tải lên lại là tuỳ chọn |
| Bộ gỡ thử đổi tên trước khi dời (bản 5.1.1) | Lần gỡ thật đầu tiên (2026-12-06) dừng vì `C:\CongTyAI\all1` bị khoá: hai đoạn chat Claude Desktop cũ đứng trong thư mục đó. Với bản cũ, bản cài và `workspaces.json` bị dời đi trước khi gặp lỗi ở thư mục công ty, nên chạy lại thì không còn biết công ty nằm đâu. **Đã sửa:** `go-cai-dat.ps1` tắt tạm task, dừng tiến trình, rồi thử đổi tên từng thư mục và đổi lại. Thư mục nào bị khoá thì dừng, bật lại task và web, chưa dời gì (mã 1), kèm lời nhắc lưu trữ đoạn chat Desktop. Test: `test_go_cai_dat_stops_before_moving_when_company_folder_is_locked` |
| Gỡ sạch thật trên VPS (2026-12-06) | Chủ cho bỏ dữ liệu all1 và xoá hai đoạn chat Desktop cũ của all1. Chạy lại thì xong, mã 0. Bản cài, `-cap-nhat`, `ai-office`, `.pixel-agents` và `C:\CongTyAI\all1` nằm ở `C:\SaoLuu-VanPhongAI\20261206-074923`. Ghi chú: python của bản cũ đã hỏng ngay trước lần gỡ thứ hai (uv báo "entity not found"); đã thử lại riêng, bước đổi tên thử không làm gãy junction python của uv, nguyên nhân chưa rõ. Junction đó trỏ đường dẫn tuyệt đối nên trong bản sao lưu nó gãy; dời về đúng chỗ cũ thì chạy lại |
| Cài lại từ gói 5.1.1 | Hỏng: `cai-dat.ps1` báo uv "Missing expected target directory for Python minor version link". Nguyên nhân (VPS-07): Claude Desktop bản MSIX ảo hoá `AppData` của mọi lệnh chạy từ đoạn chat. Thư mục mới tạo trong `%LOCALAPPDATA%` chỉ nằm trong kho riêng của app (`AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Local`), junction của uv gãy, task chạy ngoài không thấy. Bản hỏng dời vào bản sao lưu `cai-hong-5.1.1-*` |
| Sửa VPS-07, bản 5.1.2 | Xong: `AI_OFFICE_HOME` mặc định `%USERPROFILE%\.ai-office` (gốc thư mục người dùng không bị ảo hoá). Bản cài cũ có `%LOCALAPPDATA%\ai-office` (có `workspaces.json` hoặc venv) thì giữ chỗ cũ. Python (`workspace_manager`), `_common.ps1`, `cai-dat.ps1`, `telegram.ps1`, `tu-xa.ps1`, `bin\ai-office-python.cmd` cùng một thứ tự. `go-cai-dat.ps1` dời cả thư mục `AppData` cũ nếu còn. Test: `test_22` (thêm 4 test) |
| Cài lại từ gói 5.1.2 | Xong: `C:\VanPhongAI` 5.1.2, dữ liệu máy ở `%USERPROFILE%\.ai-office`, không còn gì trong `AppData`. Công ty ALL1VN (`all1`) ở `C:\CongTyAI\all1`. 8 task `AI-Office-*` đăng ký, task khởi động chạy `:8080` và `:3100` ngoài app. Plugin chỉ đóng gói `vanphong-ai-plugin.zip` (máy không có lệnh `claude`), chủ tải lên tay. Dịch vụ nên bật qua task: tiến trình bật từ đoạn chat chạy trong vùng chứa của app |
| Đoạn chat CEO sau khi cài lại | Xong: `khoi-dong-nhanh.ps1` mở trình duyệt và liên kết Claude Desktop tới `C:\CongTyAI\all1` với `/truc-ban` điền sẵn; chủ bấm Tin cậy và Enter. Trực ban online, cây phiên chỉ có CEO (đội mở sau khi duyệt phỏng vấn). `khoi-dong-nhanh.ps1` chạy từ đoạn chat thì dịch vụ nằm trong vùng chứa của app; bật lại bằng task `AI-Office-Startup` |
| Bộ test sau VPS-07 | 309 qua, 6 lỗi cũ. `test_09::test_switch_company_isolates_secrets_and_checkpoints_wal` sửa theo chỗ cài mới. Ghi chú: `test_05` chạy `ai-office doctor` trong thư mục code, ghi lại `ops/TRUST_LADDER.md` của repo (chỉ đổi xuống dòng sang CRLF) |
| Cập nhật thật 5.1.2 → 5.1.3 (2026-12-06) | Xong sau 14 giây, mã thoát 0: tạm tắt 8 task, dừng dịch vụ, cất bản cũ ở `C:\VanPhongAI-cap-nhat\ban-cu\5.1.2-20261206-081710`, dùng lại `node_modules`, thư viện Python không đổi, bật lại dịch vụ và task. all1: thay 4 file (`cai-dat`, `khoi-tao`, `nang-cap`, `CLAUDE.md`), 56 file giữ nguyên, sao lưu ở `luu-tru\truoc-nang-cap-261206`. `state\cap-nhat.json` ghi `xong`. Đoạn chat CEO vẫn nhận ca, watchdog "on". Plugin đổi số phiên bản nên script nhắc tải lên lại |
| Sửa 6 test lỗi cũ (2026-12-06) | Xong: bộ test 315 qua, 0 lỗi. (1) `test_04`, `test_11`: hook chạy với môi trường rỗng (Windows thiếu `SYSTEMROOT`) sập ngay lúc nạp vì `office_hook.py` dựng `build_opener()` (tạo SSL context) ở cấp module; **sửa code:** dựng khi dùng lần đầu (`_no_proxy_opener()`), mọi chỗ gọi đã có `try/except`. (2) `test_05`, `test_09`: đọc đầu ra `ai-office.cmd` (UTF-8, `PYTHONUTF8=1`) bằng cp1252; test thêm `encoding="utf-8"`. `test_05` trả lại `ops/*.md` của repo mà `doctor` ghi đè. (3) `test_06`, `test_08`: máy không có Chromium của Playwright; `tests/browser_launch.py` dùng Chrome/Edge có sẵn (không có trình duyệt nào thì bỏ qua). Chrome thật xin `/favicon.ico` (404); **sửa web:** `index.html` khai báo icon rỗng. `test_08` đặt `HOME` nhưng Node trên Windows đọc `USERPROFILE`, nên máy chủ test dùng `.pixel-agents` thật: "dùng lại" máy chủ thay vì mở cổng, và để lại mục rác trong `server.json` thật (đã cất vào `C:\SaoLuu-VanPhongAI\rac-test-20261206`, trả `server.json` về `:3100`); test giờ đặt cả `USERPROFILE`. Trang mặc định giờ là CRM; test mở văn phòng bằng `?view=office`. Còn lại: test_06/08 chụp ảnh đè lên `verification/screenshots` (file git theo dõi) |
| Cập nhật thật 5.1.3 → 5.1.4 (2026-12-06) | Xong sau 15 giây, mã thoát 0. Gói mang hai sửa đổi ở dòng trên (hook dựng kết nối khi dùng, web khai báo icon). Bản 5.1.3 cất ở `C:\VanPhongAI-cap-nhat\ban-cu\5.1.3-20261206-084004`. all1: 60/60 file giữ nguyên. Kiểm sau cập nhật: 8 task Ready, Trực ban vẫn nhận ca ở đoạn chat CEO cũ, watchdog "on", trang `:8080` có thẻ icon, `server.json` trỏ `:3100`, hook của bản cài chạy với môi trường rỗng thoát 0. Ghi chú: `upgrade-company` vẫn tạo thư mục `luu-tru\truoc-nang-cap-*` khi không có file nào bị thay |
| Số phiên bản trên API (2026-12-06) | Sửa xong, có trong gói 5.1.5. Trước đây API báo cứng `5.0.0`, còn thông tin gói pip (bản cài editable) đứng ở `5.1.2` vì `cap-nhat.ps1` thay `pyproject.toml` mà không chạy lại pip. Giờ có một nguồn duy nhất: `src/ai_office/version.py` đọc `pyproject.toml` ở thư mục gốc engine, đúng lúc nạp mã (thông tin gói chỉ là đường lui khi cài không editable). Đã dùng ở `/api/overview`, `/openapi.json`, `serverInfo` của MCP, `doctor`, tin Telegram của tunnel, `engine_version` trong `workspaces.json`, bảng phiên bản và lịch sử nâng cấp trong `ops/phien-ban.md` (theo engine đang nâng cấp), User-Agent sao lưu GitHub. `SCHEMA_VERSION` (`5.0.0`) giữ nguyên: đó là định dạng `company.json`, không phải số bản cài. Còn lại: khuôn `templates/ops/phien-ban.md` vẫn ghi "Phiên bản lúc dựng `5.0.0`" cho công ty mới. Test: `tests/test_31_phien_ban_engine.py` |
| Gỡ sạch để thử cài tay 5.1.5 (2026-12-06) | Xong. `go-cai-dat.ps1 -XoaCaDuLieu` (mã thoát 0) gỡ 8 task, dừng `:8080`/`:3100`, dời bản cài, `~\.ai-office`, `~\.pixel-agents`, công ty all1; sau đó xoá hẳn bản sao lưu theo yêu cầu. Kiểm bằng task tạm chạy ngoài Claude Desktop: không còn biến `AI_OFFICE_*`/`ALL1_PYTHON`, PATH, task hay cổng. Giữ nguyên `C:\Code`, `C:\all1-*` và hai task ALL1. Còn hai thư mục rỗng `C:\CongTyAI`, `C:\SaoLuu-VanPhongAI` (công cụ của Claude chặn xoá thư mục ở gốc ổ) |
| Biến `AI_OFFICE_HOME` cũ bắt nhầm (2026-12-06) | Sửa trong 5.1.5. Sau khi gỡ, `Get-AiOfficeHome` (`_common.ps1`) và `cai-dat.ps1` bỏ qua mọi `AI_OFFICE_HOME` trỏ tới thư mục chưa có khi biến người dùng đã xoá, nên bỏ qua cả đường dẫn đặt có chủ ý: `test_14` dựng plugin vào `~\.ai-office` thật thay vì thư mục tạm. Trước khi gỡ lỗi bị che vì biến người dùng còn. Giờ chỉ bỏ qua đúng giá trị cũ `%USERPROFILE%\AppData\Local\ai-office` (Claude Desktop mở lúc bản cài cũ còn giữ giá trị này). Test: `test_22::test_powershell_home_explicit_vs_stale_process_var` |
| Cài tay 5.1.5 + phỏng vấn web (2026-12-06) | Chủ tự cài từ gói trên Desktop, phỏng vấn xong. Đội chưa mở vì chủ không biết bước "Mở đội ngay" ở đoạn chat CEO (app chỉ cho mở đoạn chat mới trong lượt do chủ bấm; web chỉ nhắc trong khung chat phỏng vấn). Chủ bấm xong thì đội mở đúng: CEO, Phòng Chiến lược và Nội dung (Nghiên cứu, Content, Social, Sale), Phòng Hình ảnh và Video |
| Web nhắc bước "Mở đội ngay" (chưa đóng gói) | Máy chủ: `desktop_bridge.team_open_status` đọc bảng "Phòng ban" của `ops/bots.md` và sổ phiên; `/api/v5/cay-phien` và `/api/v5/truc-ban/status` trả `mo_doi` (đội đã duyệt = bước 2 tiến độ XONG; phòng còn thiếu đoạn chat; liên kết `claude://claude.ai/epitaxy/<local_>` của đoạn chat CEO). Web: `TeamOpenBanner` hiện ở đầu mọi trang tới khi đủ phòng. Test: `tests/test_32_mo_doi_tren_web.py`, `webview-ui/test/portalV2TeamOpen.test.tsx` |
| Vai `san-pham-dao-tao` tự bật giữa lúc mở đội (chưa rõ) | 20:37:24 (giờ VN) `office_roster` bật `san-pham-dao-tao`; `bots.md` tách "Phòng Kinh doanh" và chuyển `sale-cskh` sang đó, trong khi đoạn chat Sale vừa mở dưới Phòng Chiến lược và Nội dung. Không đoạn chat nào chạy `enable-role`; bước 1–2 tiến độ ghi lúc 20:30 nên không phải bản tổng kết. Nghi công tắc bật vai trên trang Nhân sự hoặc ngăn kéo 2D (`/api/v4/roster/enable`, bật ngay không hỏi lại). Chờ chủ xác nhận |
| "Giao quyền Claude tự quyết" mở lại hộp hỏi trong Desktop (chưa đóng gói) | Câu hỏi `q-d21be2f389d9` (Phòng Kinh doanh) được chủ giao tự quyết trên web lúc 20:39:22, nhưng hook coi `delegate_to_claude` là "trả lời trên Claude" nên mở hộp hỏi gốc của Desktop, chờ chủ lần nữa; CEO quyết xong cũng không báo lại web. **Sửa:** web mới gửi `claude_tu_quyet`; hook trả lời thay chủ "giao bạn tự quyết, Làn Đỏ thì giữ nguyên, ghi lý do vào quyet-dinh/, báo lên web bằng tra_loi_web". Nút "Trả lời trên Claude" của web cũ giữ nghĩa cũ. Hook hết 580 giây chờ thì đánh dấu câu hỏi `het_han` (không đè câu đã trả lời), web thôi hiện câu không còn ai nghe. `test_15` có thêm khoá cho kết nối SQLite dùng chung (trước đó chập chờn khoảng 1/4 lần) |
| Ô "Chỉ đạo nhanh" không tới CEO (chưa đóng gói) | Ô này gọi `/api/v4/commands/quick` (bộ khớp 6 lệnh mẫu cũ). Câu không khớp bị bỏ, web vẫn báo "đã chuyển cho Ban Điều hành AI"; all1 chưa có lệnh `web_chi_dao` nào. **Thay bằng** khung "Trò chuyện với CEO" (docs/24): gửi qua `/api/v5/truc-ban/lenh` (`chi_dao`), đọc lại toàn bộ lịch sử qua `/api/v5/truc-ban/hoi-thoai` (phân trang con trỏ trên `channel_outbox` + `desktop_replies`, hỏi tin mới mỗi 4 giây, hiện "Đang chờ CEO nhận" / "CEO đã nhận lúc …"). Test: `tests/test_33_hoi_thoai_ceo.py`, `webview-ui/test/portalV2CeoChat.test.tsx` |
| Mở đội phải bấm cho phép từng lần (chưa đóng gói) | Luật của app chỉ chặn ở cú "Mở đội ngay" (mở đoạn chat trong lượt do chủ bấm); lượt đầu của đoạn chat phòng vẫn tự mở được 4 đoạn chat con. Việc bấm liên tục là hộp xin quyền dùng công cụ: thư mục công ty chưa cho phép sẵn `start_session`, `detach_session`, `set_session_model`, `send_message`/`SendMessage`. **Sửa:** hook `PreToolUse` của công ty cho phép sẵn trong phạm vi đội: mở đoạn chat trong chính thư mục công ty, tên có trong `ops/bots.md` (CEO, đoạn chat phòng, đoạn chat vai `BẬT`), không worktree, không đám mây, không mở trùng một vai đang dùng; tách, đặt bộ não, nhắn tin chỉ tới đoạn chat có trong sổ phiên hoặc vừa mở (`PostToolUse` ghi `.claude/state/phien-da-mo.json`). Ngoài phạm vi thì app vẫn hỏi chủ. App vẫn tự hỏi khi đặt bộ não đắt hơn. `upgrade-company` giờ bổ sung nhóm hook còn thiếu vào `settings.json` của công ty cũ, giữ nguyên hook chủ tự thêm. Test: `tests/test_34_doi_tu_mo_doan_chat.py`. Chưa thử trên Claude Desktop thật |
| Cập nhật thật 5.1.5 → 5.1.6 (2026-12-06) | Xong sau 17 giây, mã thoát 0. Bản cài của chủ nằm ở `C:\VanPhongAI-v5.1.5` (thư mục giải nén chưa đổi tên; giờ chứa 5.1.6, tên thư mục không ảnh hưởng). Bản cũ ở `C:\VanPhongAI-v5.1.5-cap-nhat\ban-cu\5.1.5-20261206-213727`. all1: thay `mo-doan-chat/SKILL.md`, 73 file giữ nguyên, `settings_merged: true` (thêm hook công cụ đội, giữ hook cũ). Bật lại qua task `AI-Office-Startup`. Kiểm: `/api/overview` báo `5.1.6`, 8 task Ready, Trực ban online, `mo_doi` báo thiếu "Phòng Kinh doanh" kèm liên kết CEO, `/hoi-thoai` trả lịch sử, `:3100` phục vụ bản web có khung trò chuyện và thông báo. Hook đã cài, gọi giả lập trên all1: mở "Phòng Kinh doanh" → cho phép; mở trùng phòng đang dùng, tên lạ, nhắn phiên ngoài công ty → để app hỏi chủ |
| Nút cập nhật trên web | Chưa làm; sẽ gọi `cap-nhat.ps1` |
