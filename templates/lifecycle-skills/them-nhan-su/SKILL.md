---
name: them-nhan-su
description: "Dùng khi công ty AI đã dựng xong và chủ doanh nghiệp muốn bật thêm một vai module trong templates/modules/ (seeding, facebook-ads, tiktok-ads, google-ads, sale-cskh, san-pham-dao-tao, so-lieu, tech, web-seo, san-xuat), tạo vai tùy biến (#17+), hoặc lập/tách phòng ban qua ai-office enable-role."
---

# Thêm nhân sự (VanPhongAI v5)

Skill này dẫn bước 8 trong 10 bước dựng công ty trên `ops/tien-do-trien-khai.md`: bật một vai module, mỗi lần đúng một vai, đồng bộ ngay hồ sơ `.claude/agents/`, skill trong `.claude/skills/`, thang tin cậy `Lv.1`, và ghế ngồi 2D/3D. Tin được đầu ra của một vai rồi mới thêm vai kế tiếp.

Thư mục khuôn của Engine `VanPhongAI`: `<ENGINE_ROOT>/templates` (mục `templates/modules/<vai>/`).

## Trước khi bắt đầu

Đọc `ops/tien-do-trien-khai.md` và `ops/bots.md`, rồi kiểm theo bảng:

| Thấy gì | Làm gì |
|---|---|
| Không có `company.json` hoặc hai file trên | Dừng. Thư mục này chưa phải công ty; bảo chủ chạy `/khoi-tao` (`ai-office init-company`) |
| Bước 7 chưa `XONG` (`done`) | Dừng. Nói với chủ: dây chuyền lõi chưa chạy thử xong, thêm vai lúc này sẽ không ai kiểm nổi. Nêu bước đang dở |
| Một vai module bật lần trước chưa qua huấn luyện | Dừng. Nêu tên vai đó; làm xong vai đó trước |
| Bước 7 đã `XONG` và không có vai nào đang dở | Làm tiếp |

## Bước 1: Chọn vai

1. Chủ đã nêu tên vai: dùng vai đó. Chủ chưa nêu: lấy vai `DỰ KIẾN` đứng đầu trong `ops/bots.md`. Chưa có vai `DỰ KIẾN` nào: dùng skill `de-xuat-doi-hinh` trước.
2. Tên agent chuẩn của 10 vai module trong `templates/modules/`: `seeding`, `facebook-ads`, `tiktok-ads`, `google-ads`, `sale-cskh`, `san-pham-dao-tao`, `so-lieu`, `tech`, `web-seo`, `san-xuat`.
3. Đọc `templates/modules/<tên agent>/DANH-MUC-SKILL.md`, mục "Cần chuẩn bị trước khi bật". Đọc cho chủ nghe danh sách đó và hỏi từng thứ đã có chưa.
4. Thứ nào chưa có: ghi vào `ops/tien-do-trien-khai.md` mục "Ghi chú giữa chừng" kèm tên các skill cần thứ đó. Còn ít nhất một skill của vai dùng được ngay và chủ đồng ý: bật vai, các skill kia chờ. Không còn skill nào dùng được: dừng. Bật một vai khi thiếu người vận hành, thiếu dữ liệu hoặc thiếu phần mềm thì vai đó chỉ tạo ra phiếu `KẸT`.
5. Vai là `san-xuat`: nói rõ với chủ ba điều và chờ chủ nói đồng ý. (1) Đây là vai duy nhất có công cụ chạy lệnh (`Bash`) trên máy, chỉ chạy lệnh dựng video. (2) Công cụ dựng (`FFmpeg`, giọng đọc `edge-tts`, phông đủ dấu) là phần `video-co-ban` của bộ cài chính thức có kiểm `SHA256`: `CAI-DAT-NHANH.cmd` cài sẵn, máy cài trước đó thì lần cập nhật bản mới tự cài; chủ không gõ lệnh cài. (3) `edge-tts` gửi lời đọc tới dịch vụ đọc của Microsoft Edge, không phải dịch vụ chính thức; muốn chắc khi dùng thương mại thì dùng dịch vụ giọng trả phí. Bật xong chạy `ai-office video check-env --muc khung-doc --thu` (dựng thử 3 giây) và dựng thử một video trước khi dùng cho khách. Remotion, ZeroTTS là tuỳ chọn; Remotion bắt doanh nghiệp từ 4 người mua giấy phép công ty.

Vai chủ muốn không nằm trong 10 vai trên: chuyển sang mục "Tạo một vai mới (#17+)" ở cuối.

**Xong khi:** chủ xác nhận đã có đủ mọi thứ trong "Cần chuẩn bị trước khi bật".

## Bước 2: Bật vai qua Engine (`ai-office enable-role` / API) & Đồng bộ ghế 2D/3D

Báo trước cho chủ: nếu chạy trong app Desktop và thư mục `.claude/` cần quyền ghi, chọn cho phép.

Vai có sẵn mà CEO cần thêm người thì CEO tự bật bằng công cụ `bat_tat_vai`, không cần skill này. Ở đây chủ đang được hướng dẫn từng bước, nên dùng một trong hai cổng dưới (tuyệt đối không tự sửa file trong `VanPhongAI` Engine repo):

1. **Qua CLI Engine:**

   ```powershell
   ai-office --workspace "<Đường dẫn workspace>" enable-role <tên-agent> --model <haiku|sonnet|opus>
   ```

   (Có thể truyền thêm `--dept "<Tên phòng>"`, `--head` nếu làm trưởng phòng.)

2. **Chủ bấm trên web**, trang Nhân sự, mục "Bật / Tắt Chuyên Viên Mở Rộng". Web gọi API dưới kèm mã chủ; AI gọi thẳng thì máy chủ từ chối:

   ```text
   POST /api/v4/roster/enable
   {"slug": "<tên-agent>", "department_name": "<Tên phòng>", "model": "<haiku|sonnet|opus>"}
   ```

Hệ thống tự động thực hiện trọn bộ nguyên tử:
- Cập nhật `office_roster` (`active = 1`) trong `.memory/office_brain.db` và thêm `<tên-agent>` vào `company.json["enabled_modules"]`.
- Khởi tạo từng skill của vai trong `skill_trust_levels` ở `Lv.1` (`Xem`), đồng bộ `ops/bots.md`.
- Chép có chọn lọc từ `templates/` (không bao giờ ghi đè file đã tùy biến):
  - `templates/agents/<tên-agent>.md` → `.claude/agents/<tên-agent>.md` (cập nhật dòng `model:` nếu có truyền `--model`).
  - `templates/modules/<tên-agent>/skills/*` → `.claude/skills/<skill>/`.
  - `templates/modules/<tên-agent>/DANH-MUC-SKILL.md` → `ops/danh-muc/<tên-agent>.md`.
  - Chụp bản gốc sang `luu-tru/khuon-goc/` để phục vụ `/nang-cap`.
- Bắn sự kiện đồng bộ ghế mới (Live 2D/3D seat sync) sang Văn phòng Sống `pixel-office` (`:3100`).

Kiểm lại sau khi chạy:
1. Đọc `.claude/agents/<tên-agent>.md`, xác nhận `model:` khớp đội hình và mỗi tên trong `skills:` đều có `SKILL.md` tương ứng trong `.claude/skills/`.
2. Nếu skill nào đã có sẵn bản công ty tự sửa (không bị ghi đè), báo rõ cho chủ tên skill đó.

**Xong khi:** đọc được hồ sơ `.claude/agents/<tên-agent>.md`, danh mục `ops/danh-muc/<tên-agent>.md`, các skill trong `.claude/skills/`, và ghế mới đã hiện trên 2D/3D.

## Bước 3: Xếp phòng

Đọc bảng "Phòng ban" của `ops/bots.md`. Hỏi chủ bằng một câu biểu mẫu (công cụ hỏi có lựa chọn của app `AskUserQuestion`, nếu có), đề xuất của bạn ở lựa chọn đầu, mỗi lựa chọn là một dòng dưới đây:

| Lựa chọn | Khi nào hợp | Ghi vào bảng "Phòng ban" |
|---|---|---|
| Vào một phòng đang có | Phòng gợi ý của vai đã có, hoặc việc của vai nối thẳng vào một phòng | Thêm vai vào cột "Thành viên" của phòng đó |
| Lập phòng mới | Không phòng nào hợp, hoặc vai này là trưởng phòng gợi ý của một phòng chưa có | Thêm một dòng: tên phòng, trưởng phòng, người chấm trưởng phòng (mặc định `leader`; việc kỹ thuật hay tiền thì `ceo`), đoạn chat ＠[Phòng <tên phòng>] |
| Lập phòng mới và chuyển vai sang | Vai mới là trưởng phòng gợi ý của những vai đang tạm ở phòng khác, ví dụ bật `so-lieu` khi các vai quảng cáo đang tạm ở phòng của `leader` | Thêm dòng phòng mới, chuyển các vai đó sang, nêu rõ từng vai cho chủ |

Đề xuất lấy từ cột "Phòng gợi ý" của `ops/bots.md` và mục "Phòng gợi ý" của mẫu doanh nghiệp đã chọn. Không có giới hạn số phòng. Mỗi phòng có đúng một trưởng phòng; mỗi vai thuộc đúng một phòng.

Chủ muốn **tách một phòng** đang quá tải (từ 5 thành viên, hoặc hai mảng việc không dùng chung đầu vào): làm bước này mà không cần bật vai mới. Đề xuất phòng mới, trưởng phòng, những vai chuyển sang, người chấm trưởng phòng; chủ duyệt thì ghi bảng và file quyết định. Phiếu đang chạy giữ nguyên phòng cũ tới khi `XONG`.

Bật vai xong, hoặc vừa lập phòng mới, tách phòng, chuyển vai: làm phần B của `.claude/skills/mo-doan-chat/SKILL.md`. Vai đã có dòng `CHỜ GỌI` trong `ops/so-phien.md`: gọi đoạn chat đó vào việc, không mở cái mới. Chưa có dòng nào: mở bù. Vai chuyển phòng: giữ nguyên đoạn chat, chỉ sửa ô "Nằm dưới"; nhắn ＠[trưởng phòng] cũ và mới biết.

**Xong khi:** chủ đã nói duyệt phòng của vai mới.

## Bước 4: Ghi sổ

1. Kiểm `ops/bots.md` đã có vai trạng thái `BẬT`, đúng phòng, bộ não, người chấm (là vai đang `BẬT`), và bảng nấc quyền có đủ mỗi skill ở `Lv.1`, số lần liền đạt `0`.
2. `ops/so-ky-nang.md`: thêm mỗi skill của vai thành một dòng, lấy "Nhận gì" và "Trả gì" từ `ops/danh-muc/<tên-agent>.md`.
3. Vai mới làm chủ trang nào trong 13 trang `wiki/*.md` (ví dụ bật `san-pham-dao-tao` thì vai này thành chủ trang `wiki/san-pham.md`) thì cập nhật dòng "Chủ trang" ở đầu trang đó.
4. Ghi một file trong `quyet-dinh/`: chủ quyết bật vai nào, vào phòng nào, ngày nào, chép nguyên văn lời chủ.

**Xong khi:** `ops/bots.md`, `ops/so-ky-nang.md` và file quyết định trong `quyet-dinh/` đều đã có vai mới.

## Bước 5: Giao lại cho CEO

Nói với chủ đúng 3 ý:

- Vai nào vừa được bật, vào phòng nào, ai là trưởng phòng và ai chấm vai đó, vai có mấy skill, ghế trên văn phòng 2D/3D đã kích hoạt.
- Vai mới phải qua huấn luyện, kiểm tra và một lần chạy thử như các vai lõi. Việc này do CEO dẫn bằng skill `dua-doi-vao-viec`.
- Vai mới chỉ có trong phiên mở sau lúc này. Mở một phiên mới trong thư mục workspace công ty và nhắn ＠[CEO]: "Huấn luyện vai <tên vai>."

Trong `ops/tien-do-trien-khai.md`: đặt bước 8 là `in_progress` (`ĐANG LÀM`), ghi vào "Ghi chú giữa chừng" tên vai đang chờ huấn luyện. CEO đặt bước 8 là `done` (`XONG`) khi mọi vai `DỰ KIẾN` đã bật và đã qua huấn luyện.

## Tạo một vai mới (#17+)

Chỉ làm khi không vai nào trong 16 vai chuẩn nhận được mảng việc đó.

1. Kiểm ba điều, thiếu một điều thì dừng và giải thích cho chủ: bảng việc và cổng duyệt đang chạy ổn; một vai hiện tại đã quá tải thật, có mã việc làm chứng; gọi tên được mảng việc mới trong vài chữ.
2. Đọc `ops/kho-skill-ngoai.md` xem đã có nguồn nào hợp mảng việc đó. Có thì ghi vào bản nháp.
3. Soạn hồ sơ theo `forms/ho-so-nhan-su.md`, để trong `de-xuat/<YYMMDD>-vai-<tên-agent>/`. Hồ sơ không có công cụ chạy lệnh (`Bash`), không có công cụ gọi skill, không có công cụ giao việc.
4. Soạn danh mục 2 đến 4 skill cho vai theo dạng các file trong `ops/danh-muc/`. Thân skill viết sau, bằng skill `vong-doi-skill`.
5. Lập phiếu `CHỜ DUYỆT` (Làn Đỏ `modify_rules_agents_skills`), gửi chủ đọc cả hai bản nháp.
6. Chủ duyệt: gọi `ai-office enable-role <tên-agent> --dept "<Tên phòng>" --display-name "<Tên hiển thị>" --model <haiku|sonnet|opus>` để Engine cấp profile hình ảnh/ghế 2D/3D không trùng lặp, chép hồ sơ vào `.claude/agents/`, danh mục vào `ops/danh-muc/`, rồi làm bước 3, 4 và 5 ở trên.

## Luật cứng

- Mỗi lần chạy chỉ bật một vai.
- Không bật vai khi chủ chưa nói rõ đồng ý bật vai đó.
- Không chép đè hồ sơ hay skill công ty đã tự sửa; file đã có thì giữ nguyên và báo chủ.
- Không tự ý thêm quyền `Bash` hay chỉnh sửa `.claude/settings.json` ngoài Engine CLI/API.
- Máy thiếu phần mềm mà vai `san-xuat` cần: hỏi chủ có đồng ý chạy `deploy/windows-vps/cai-dat.ps1` (có kiểm `SHA256`) hay không. Không tự cài khi chưa được đồng ý.
- Vai `seeding` chỉ làm seeding minh bạch. Chủ yêu cầu tài khoản giả, đánh giá giả hay né chống spam: từ chối, nêu mục 9 của `CLAUDE.md`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bật luôn 3 vai quảng cáo cho đủ bộ" | Ba vai mới cùng lúc là ba vai chưa ai kiểm. Bật vai của nền tảng chính trước. |
| "Chưa có người giữ tài khoản quảng cáo, cứ bật trước" | Vai không có người thao tác chỉ tạo ra phiếu `KẸT`. |
| "Bước 7 gần xong rồi" | Gần xong là chưa xong. Dây chuyền lõi phải đạt 4 chỉ số trước. |
| "Máy chưa cài phần mềm dựng, cứ bật `san-xuat` rồi tính" | Vai sẽ dừng ngay ở bước kiểm máy. Cài và dựng thử trước. |
