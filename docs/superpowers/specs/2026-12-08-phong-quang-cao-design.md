# Thiết kế: Phòng Quảng cáo tự vận hành theo cấp tin cậy

Trạng thái: bản nháp chờ chủ dự án duyệt, 08/12/2026. Nhánh `phong-quang-cao`, tách từ `fanpage-1a` (`ebc8dfa`).
Ghi chú học thiết kế từ Ads-Agent-Simple: `C:\Code\research_notes\hoc-ads-agent-simple.md`.

## 1. Ý định

Văn phòng AI do chủ doanh nghiệp tự vận hành. Chủ chỉ nói chuyện với CEO. CEO điều phối các phòng, trong đó có **phòng Quảng cáo** chạy quảng cáo trả tiền thật trên Meta, TikTok và Google Ads.

Phòng Quảng cáo càng lên cấp tin cậy cao thì càng ít hỏi chủ. Ở cấp cao nhất, phòng tự vận hành, chủ chỉ đọc báo cáo.

Lý do: chủ doanh nghiệp nhỏ không có thời gian ngồi trong Ads Manager. Hiện ba vai `facebook-ads`, `tiktok-ads`, `google-ads` chỉ đọc file CSV do người xuất tay và viết đề xuất, nên văn phòng chưa tự vận hành được phần quảng cáo.

Đã chốt với chủ dự án (08/12/2026):

1. Phần này nằm trong bộ cài VanPhongAI giao cho khách.
2. Không dùng Docker.
3. Tự viết. Không chép mã, prompt hay quy trình của Ads-Agent-Simple (giấy phép của noti.vn chỉ cho dùng nội bộ, cấm cài cho bên thứ ba và cấm làm sản phẩm phái sinh hay cạnh tranh). Chỉ học ý tưởng thiết kế.
4. Chủ chỉ giao tiếp với CEO.
5. Mức tự làm của phòng Quảng cáo đi theo thang tin cậy Lv.1–5 đã có. Lv cao thì không hỏi chủ.
6. Làm đủ: đọc số, bật/tắt, ngân sách, giá thầu, tạo chiến dịch, cho cả ba nền tảng.
7. Cách làm: **dịch vụ nền giữ chìa khoá và tự thực hiện** (mục 4, cách 1).
8. **Mỗi khách tự tạo ứng dụng nền tảng** (Meta app, TikTok developer app, Google developer token) dưới tên doanh nghiệp của khách, do người cài đặt làm cùng khách lúc cài. Không dùng ứng dụng chung của nhà cung cấp.

## 2. Mục tiêu, không làm, và thất bại dù vẫn chạy

**Mục tiêu**

1. Phòng Quảng cáo đọc số thật qua API, không cần ai xuất file.
2. Phòng thay đổi được quảng cáo thật: bật/tắt, ngân sách, giá thầu, nhắm chọn, nội dung, tạo mới, sao chép, tải ảnh và video.
3. Quyền tự làm tăng theo cấp. Lv.5 không hỏi chủ.
4. Ở mọi cấp, không thao tác nào làm tổng ngân sách ngày vượt **trần tiền** đặt lúc cài (định nghĩa ở mục 5.2).
5. Chủ chỉ thấy CEO. Việc cần chủ đến dưới dạng lời CEO kèm nút **Duyệt** trên web hoặc Telegram. Kết quả nằm trong báo cáo tối của CEO.
6. Ba nền tảng, làm theo thứ tự Meta → TikTok → Google. Mỗi nền tảng giao được riêng.

**Không làm trong thiết kế này**

- Không gọi API Claude. AI vẫn chạy trong Claude Desktop trên gói của khách.
- Không làm OpenAI Ads, Apify, Zalo Ads.
- Không làm bảng phân tích sâu thay Ads Manager. Chủ cần một bản tóm tắt bằng lời, không cần biểu đồ.
- Không đụng bài đăng fanpage không trả tiền (docs/27, docs/29).
- Không quản lý quảng cáo cho khách của khách (kiểu agency). Mỗi công ty trong bản cài có kết nối riêng.

**Thất bại dù vẫn chạy**

- AI tự duyệt cho mình, hoặc tự nâng cấp tin cậy cho mình.
- Văn phòng đặt ngân sách vượt trần, dù chỉ một lần.
- Chi thực tế vượt trần mà chủ không được báo.
- Chủ bị hỏi chuyện kỹ thuật (token hết hạn, lỗi API). Việc đó thuộc kênh người cài đặt.
- Chủ phải mở Ads Manager, hoặc phải nói chuyện với phòng Quảng cáo thay vì CEO.
- Báo cáo nói "đã làm" một việc mà nền tảng chưa nhận.
- Có mã hay prompt của Ads-Agent-Simple trong bộ cài.

## 3. Ràng buộc

- Máy Windows PC hoặc VPS. Bộ cài không cần quyền admin, không Docker.
- Python 3.12, SQLite `office_brain.db` của từng công ty. Node chỉ dùng cho portal. Gọi HTTP bằng thư viện chuẩn như `geo_publisher.py`.
- Dịch vụ nền là FastAPI ở `127.0.0.1:8080`, bật bằng task `AI-Office-Startup` và chạy ngoài vùng chứa MSIX của Claude Desktop. Bí mật nằm ở `<AI_OFFICE_HOME>\secrets\`.
- Dịch vụ nền và các phiên AI chạy **cùng một tài khoản Windows**, và vài vai có Bash. Vì vậy không thể cách ly tuyệt đối bằng quyền hệ điều hành (xem mục 5.8).
- Cổng 8080 hiện không xác thực, chỉ nghe localhost. Ví dụ `POST /api/v4/trust/promote` đang để mọi tiến trình trên máy nâng cấp bất kỳ vai nào.
- Luật lời cho chủ theo kế hoạch 1a: xưng "em", gọi "anh/chị"; không dùng "Lv", "token", "phiếu", "vai"; giờ viết bằng chữ.
- Giờ Việt Nam (`Asia/Ho_Chi_Minh`). Mọi mốc giờ lưu ISO có múi giờ.
- Phiên fanpage 1a đang sửa `ceo.md`, `LUAT-CHUNG.md`, `office_hook.py`, `server.py`, `roster_catalog.py` và ba file vai quảng cáo. Phần nối vào các file chung này chỉ làm **sau khi nhánh `fanpage-1a` đã gộp**. Phần mới (thư mục và file riêng) làm được trước.

## 4. Các cách đã cân nhắc

| Cách | Mô tả | Được | Mất |
|---|---|---|---|
| **1. Dịch vụ nền giữ chìa khoá và tự thực hiện** (chủ dự án chọn) | Lệnh gọi nền tảng nằm trong dịch vụ nền :8080. Phòng Quảng cáo chỉ có công cụ "xem số" và "đề nghị thay đổi". Dịch vụ xét cấp và trần, tự làm hoặc gửi chủ nút Duyệt. Chủ bấm xong là dịch vụ làm ngay. | Token không bao giờ tới tay AI. Một chỗ duy nhất áp luật. Việc đã duyệt chạy được kể cả khi chat AI đang nghỉ. | Nhiều việc nhất ở phía máy chủ. |
| 2. MCP mới giữ token, AI tự gọi | MCP Python gọi thẳng nền tảng, luật chặn nằm trong MCP. | Nhanh hơn một chút. | Việc đã duyệt phải chờ AI gọi lại. Token nằm trong tiến trình con của Claude Desktop. Dịch vụ nền vẫn phải có mã gọi nền tảng để thực hiện việc đã duyệt, nên mã bị lặp. |
| 3. MCP quảng cáo có sẵn của bên thứ ba, thêm hook chặn | Cài MCP của người khác, hook đoán thao tác từ tham số công cụ. | Ít mã nhất. | Trần tiền phải đoán theo tham số của người khác, dễ vỡ khi họ đổi. Token giao cho phần mềm ngoài. Khó gắn cấp tin cậy. |

Chủ dự án chọn cách 1 ngày 08/12/2026.

## 5. Thiết kế

### 5.1 Các mảnh

> **Chỉnh khi lập kế hoạch (08/12/2026).** Dịch vụ :8080 mỗi lúc chỉ giữ một công ty (`switch` thay cơ sở dữ liệu). Vì vậy "dịch vụ nền" của phòng Quảng cáo được tách làm hai.
> - **Máy quảng cáo:** một tiến trình nền riêng, `python -m ai_office.quang_cao chay`, do task `AI-Office-Ads` giữ sống. Máy này giữ chìa khoá, chạy bộ luật, bộ thực hiện, thu số và cầu chì cho **mọi** công ty có kết nối.
> - **:8080:** chỉ có các đường cho chủ (duyệt, dừng, tổng quan).
> - **MCP:** đọc số từ SQLite (máy quảng cáo đã thu sẵn) và ghi đề nghị vào SQLite. MCP không gọi :8080 và không bao giờ cần token.
>
> Ở giai đoạn A, người cài đặt dùng lệnh trên máy. Trang web cho người cài đặt để sau.

| Mảnh | Chỗ (đề xuất) | Việc |
|---|---|---|
| Lớp nền tảng | `src/ai_office/quang_cao/nen_tang/{meta,tiktok,google}.py` | Client HTTP bằng thư viện chuẩn. Chung một giao diện: tài khoản, số liệu, liệt kê đối tượng, đọc một đối tượng, đổi trạng thái, đổi ngân sách, đổi giá thầu, đổi nhắm chọn, đổi nội dung, tạo, sao chép, tải tệp. Mỗi nền tảng khai báo nó làm được gì. |
| Kho chìa khoá | `quang_cao/khoa.py` | Mã hoá token bằng Windows DPAPI (phạm vi người dùng, gọi qua `ctypes`). File ở `<AI_OFFICE_HOME>\secrets\quang-cao\<slug>-<mã kết nối>.bin`. Token không bao giờ đi ra API, MCP hay log. |
| Bộ luật | `quang_cao/luat.py` | Với mỗi đề nghị, trả về một trong ba: **tự làm**, **hỏi chủ**, **từ chối**, kèm lý do. Đây là chỗ duy nhất quyết định. |
| Sổ thao tác | `quang_cao/so_thao_tac.py` | Ghi một dòng **trước** khi gọi API. Trạng thái: `cho_gui` → `da_gui` → `xong` / `loi` / `khong_ro`. Dòng `khong_ro` (mất mạng, máy tắt giữa chừng) được đối soát bằng cách đọc lại đối tượng. Báo cáo chỉ lấy "đã làm" từ sổ này, không lấy từ lời AI. |
| Bộ thực hiện | `quang_cao/thuc_hien.py` | Chỉ mảnh này được gọi lệnh ghi. Trước khi ghi, đọc lại đối tượng. Nếu số đã khác lúc đề nghị (ngân sách người khác vừa đổi, quảng cáo đã bị tắt), huỷ đề nghị và báo phòng đề nghị lại. |
| Thu số và cầu chì tiền | `quang_cao/so_lieu.py` + task Windows riêng `AI-Office-Ads` | Việc định kỳ, không dùng AI, chạy ngoài vùng chứa MSIX như `AI-Office-Startup`. Chạy cho **mọi công ty có kết nối quảng cáo**, không chỉ công ty đang mở trên :8080, vì quảng cáo của các công ty khác vẫn tiêu tiền. Thu số mỗi 1–3 giờ vào SQLite của từng công ty. Nếu chi trong ngày vượt trần, **tự tắt** các đối tượng văn phòng quản lý mà phòng tạo hoặc tăng gần nhất, rồi báo CEO và chủ. Tắt chỉ làm giảm tiền nên được làm không cần duyệt. |
| API | `src/ai_office/webapp/quang_cao_routes.py` | Phía AI: đọc, đề nghị, xem trạng thái đề nghị. Phía người cài đặt: kết nối, chọn tài khoản, đặt trần. Phía chủ: duyệt, dừng khẩn cấp, đổi trần, cho lên cấp. |
| Công cụ MCP | thêm vào `mcp_server.py` | `qc_tai_khoan`, `qc_so_lieu`, `qc_doi_tuong`, `qc_de_nghi`, `qc_trang_thai`. Chỉ gọi :8080, không giữ token. |
| Vai | `templates/agents/{facebook,tiktok,google}-ads.md` + skill | Viết lại: được dùng công cụ thật. Vẫn không có Bash, WebFetch. Trưởng phòng hiện là `so-lieu` (chấm bài). |
| CEO | `templates/agents/ceo.md` | Chuyển đề nghị cần duyệt thành lời dễ hiểu, kèm thẻ Duyệt. Đưa phần quảng cáo vào báo cáo 21:00. |
| Màn hình | `pixel-office/webview-ui/src/portal-v2` | Thẻ duyệt quảng cáo nằm chung chỗ duyệt với 1a. Trang kết nối cho người cài đặt. |

### 5.2 Cấp tin cậy quyết định phòng được tự làm gì

**Cấp nào quyết chuyện tiền.** Mỗi vai quảng cáo có một dòng cấp riêng cho việc chi tiền: kỹ năng `chi-tien-quang-cao` trong bảng `skill_trust_levels` đã có. Chỉ dòng này quyết định phòng được tự làm gì.
- Cấp chung của vai (`trust_ladder`) không dùng cho tiền. Lý do: cấp chung lấy mức cao nhất trong các kỹ năng của vai, nên viết mẫu quảng cáo giỏi không được biến thành quyền tiêu tiền.
- Dòng này bắt đầu ở Lv.1 khi công ty kết nối tài khoản quảng cáo đầu tiên, dù vai đang ở cấp nào. Điểm cũ kiếm từ việc đọc file CSV không được tính.

**Đối tượng văn phòng quản lý.** Văn phòng chỉ đụng vào chiến dịch, nhóm, quảng cáo do chính phòng tạo hoặc do người cài đặt giao lúc cài. Chiến dịch do chủ, nhân viên hay agency tự chạy trên cùng tài khoản thì văn phòng chỉ đọc số, không sửa, không tắt.

**Trần tiền.**
- Mỗi công ty có **một con số chi mỗi ngày cho từng tiền tệ**, tính chung cho mọi tài khoản và mọi nền tảng văn phòng quản lý (ví dụ "tối đa 2 triệu đồng một ngày"). Có thể thêm trần riêng cho từng tài khoản.
- Mã bảo đảm: tổng ngân sách ngày đang đặt của mọi đối tượng văn phòng quản lý luôn ≤ trần. Ngân sách trọn đời được quy về theo ngày.
- Chi thực tế có thể lệch vì nền tảng được phép chi vượt ngân sách ngày trong một số ngày. Số chi cũng về trễ vài giờ. Máy tắt thì cầu chì không chạy. Vì vậy:
  - chốt cuối nằm ở chính nền tảng: người cài đặt đặt giới hạn chi tiêu tài khoản lúc cài (Meta có giới hạn chi tiêu tài khoản; người xây kiểm cách tương đương ở TikTok và Google);
  - cầu chì tiền tắt bớt khi số về cho thấy chi vượt;
  - báo cáo nói rõ cho chủ khi chi thực tế vượt trần, kể cả phần do người khác chạy trên cùng tài khoản.

**Luật để Lv.3 được tự tắt.**
- Lúc cài, người cài đặt cùng chủ đặt cho từng tài khoản: loại kết quả (tin nhắn, đơn hàng, khách để lại số) và giá mỗi kết quả mục tiêu.
- Hai luật đầu tiên:
  - chi đã quá 2 lần giá mục tiêu mà chưa có kết quả nào;
  - giá mỗi kết quả trung bình 3 ngày cao hơn 1,5 lần mục tiêu.
- Dịch vụ tự kiểm luật bằng số nó đã thu, không tin số AI đưa.
- Chưa đặt mục tiêu thì Lv.3 chỉ được đề nghị.
- AI đề nghị đổi mục tiêu thì phải hỏi chủ.

| Cấp | Tự làm, không hỏi chủ | Hỏi chủ |
|---|---|---|
| Lv.1–2 | Chỉ đọc số và viết đề nghị | Mọi thay đổi |
| Lv.3 | Tắt quảng cáo, nhóm, chiến dịch khi luật tắt ở trên khớp. Giảm ngân sách tối đa 50% mỗi lần. | Tăng tiền, bật lại, tạo mới, đổi giá thầu, nhắm chọn, nội dung |
| Lv.4 | Thêm: tăng ngân sách tối đa 20% mỗi lần và 50% cộng dồn trong 24 giờ. Bật lại thứ chính phòng đã tắt trong 7 ngày qua. Tạo mới ở trạng thái **tạm dừng**. | Tăng vượt ngưỡng, bật thứ mới tạo, đổi nhắm chọn, đổi nội dung |
| Lv.5 | Mọi việc trong trần: tạo và bật chiến dịch mới, đổi giá thầu, nhắm chọn, nội dung | Xoá |
| **Mọi cấp** | — | **Luôn từ chối:** việc làm tổng ngân sách vượt trần; đụng vào đối tượng văn phòng không quản lý. **Luôn hỏi:** xoá; nội dung quảng cáo dính bộ lọc đỏ của docs/27 (giá, khuyến mãi, sức khoẻ, "nhất", trẻ em…; dùng lại `rui_ro.py`); TikTok GMV Max. Giới hạn số lần ghi trong 10 phút cho mỗi tài khoản. **Chỉ người cài đặt:** thêm tài khoản quảng cáo, thêm tiền tệ, nâng trần cứng. |

Các con số 20%, 50%, 2 lần, 1,5 lần, 7 ngày là giá trị khởi đầu. Chủ chỉnh được trên web, nhưng chỉ chỉnh chặt hơn trần cứng mà người cài đặt đặt lúc cài.

**Đổi luật cứng (theo yêu cầu chủ dự án 08/12/2026).** Hiện `change_ads_budget` và `spend_money` bị khoá ở Lv.3 (`office_ops.py:139`), nên Lv.5 vẫn phải hỏi chủ. Thay đổi:
- Thao tác quảng cáo **đi qua dịch vụ Quảng cáo** dùng bảng trên. Trần tiền trong mã thay cho khoá cứng.
- Mọi đường chi tiền khác vẫn khoá cứng như cũ.
- Sửa `templates/LUAT-CHUNG.md` cho khớp.

### 5.3 Lên cấp và xuống cấp

Cấp ở đây là dòng `chi-tien-quang-cao` (mục 5.2). Thước đo là đề nghị quảng cáo, không phải điểm chấm chéo phiếu nói chung.

- **Lv.1 → Lv.3 tự lên.** Lv.3 chỉ được tự làm việc giảm tiền.
  - Lên Lv.2: 5 đề nghị chủ duyệt mà không sửa.
  - Lên Lv.3: 10 đề nghị duyệt không sửa, trong đó 3 đề nghị gần nhất liền nhau, và 0 sự cố.
- **Lv.3 → Lv.4 và Lv.4 → Lv.5 chủ bấm cho phép**, như thang hiện có.
  - Lên Lv.4: ít nhất 20 đề nghị duyệt không sửa, 0 sự cố trong 14 ngày.
  - Lên Lv.5: ít nhất 28 ngày ở Lv.4, 0 sự cố.
- **Chốt nâng cấp:** với dòng `chi-tien-quang-cao`, `promote_trust_level` chỉ thành công khi đủ điều kiện trên. Lên 4 hoặc 5 còn phải có lời cho phép của chủ trong `owner_approvals`. Sửa `POST /api/v4/trust/promote` để từ chối mọi trường hợp khác, kể cả `ceo_override`.
- **Sự cố → về Lv.3 ngay** (dùng `trigger_trust_incident` đã có). Sự cố gồm: cầu chì tiền phải ra tay vì thao tác của phòng; thao tác vào sai đối tượng; nền tảng cảnh báo hoặc khoá tài khoản; chủ báo sai.
- **Dừng khẩn cấp:** chủ nói với CEO "dừng quảng cáo" hoặc bấm nút trên web hay Telegram. Mọi việc tự làm dừng, phòng chỉ còn đề nghị, việc định kỳ của phòng tạm ngừng. Quảng cáo đang chạy vẫn chạy. Muốn tắt hết thì chủ bấm thêm "Tắt hết quảng cáo" và xác nhận lần hai. Nút này chỉ tắt các đối tượng văn phòng quản lý.

### 5.4 Đường đi của một thay đổi

1. Vai quảng cáo gọi `qc_de_nghi`. Ví dụ: tăng ngân sách nhóm X từ 300.000đ lên 360.000đ, kèm lý do và số liệu dẫn chứng lấy từ `qc_so_lieu`.
2. Dịch vụ kiểm theo thứ tự: dừng khẩn cấp → vai có quyền trên tài khoản này → trần tiền → cấp và bảng 5.2 → kết luận.
3. **Tự làm:** ghi sổ → đọc lại đối tượng → gọi API → ghi kết quả → trả kết quả cho vai. Việc này vào báo cáo tối.
4. **Hỏi chủ:**
   - Lưu đề nghị kèm mã và mã băm của đúng thay đổi (tài khoản, đối tượng, giá trị cũ và mới). Đề nghị hết hạn sau 24 giờ.
   - Xếp lệnh cho CEO qua hàng đợi Trực ban.
   - CEO nói với chủ bằng lời, kèm thẻ Duyệt trên web và Telegram. Nút do hệ thống ghi vào `owner_approvals` (`ma_bai` = mã đề nghị, `ma_bam` = mã băm, `nguon` = web/telegram).
   - Trên thẻ, chủ có ba nút:
     - **Duyệt**;
     - **Bỏ**;
     - **Sửa số**: chủ gõ số mới, hệ thống tạo đề nghị mới với mã băm mới và coi như chủ đã duyệt nó. Đề nghị gốc tính là "có sửa".
   - Sau khi bấm Duyệt, dịch vụ chờ 10 giây để chủ còn bấm **Hoàn tác** (như 1a), rồi thực hiện theo bước 3. Nếu số đã đổi thì huỷ và báo phòng đề nghị lại. CEO báo chủ "đã làm".
   - Hết hạn mà chủ không bấm: huỷ, CEO nhắc một lần.
5. **Từ chối:** trả lý do cho vai, vai không được đề nghị lại y như cũ trong 24 giờ.

### 5.5 Kết nối tài khoản (người cài đặt làm tại chỗ)

Mỗi khách có ứng dụng riêng đứng tên doanh nghiệp của khách (quyết định 8). Vì vậy:
- bí mật ứng dụng chỉ nằm trên máy của khách đó;
- hạn mức gọi API không dùng chung giữa các khách;
- không có bí mật nào của nhà cung cấp nằm trong bộ cài.

Đổi lại, mỗi lần cài phải tạo ứng dụng, và ở nền tảng nào bắt duyệt thì phải chờ duyệt.

| Nền tảng | Người cài đặt làm cùng khách (người xây kiểm lại theo tài liệu chính thức lúc làm) | Có phải chờ duyệt? |
|---|---|---|
| Meta | Tạo ứng dụng loại Business trong Business Manager của khách → System User có quyền trên tài khoản quảng cáo → token không hết hạn, quyền đọc và quản lý quảng cáo. Dùng cho chính tài khoản của khách nên mức Standard Access có thể đủ. | Kiểm lúc làm, dự kiến không |
| TikTok | Đăng ký TikTok for Business Developers dưới tên khách → tạo ứng dụng → chờ duyệt → nhà quảng cáo cấp quyền → access token. Nhận mã cấp quyền bằng cách chép mã từ địa chỉ trình duyệt, không cần máy chủ nhận chuyển hướng. | Có |
| Google Ads | Tài khoản người quản lý (MCC) của khách → xin developer token. Kiểm mức truy cập thấp nhất chạy được tài khoản thật: Explorer hay Basic. Xác thực bằng service account hoặc OAuth refresh token. Nếu dùng OAuth chưa xác minh, refresh token có thể hết hạn sau 7 ngày; ưu tiên service account. | Tuỳ mức truy cập |

Danh sách việc của người cài đặt (gộp vào docs/28 của 1a khi nối) phải có các bước này và thời gian chờ duyệt. Phòng Quảng cáo dùng được nền tảng nào thì bật nền tảng đó; nền tảng đang chờ duyệt thì vai của nó tiếp tục làm như hiện nay (đọc CSV, đề nghị).

Trang kết nối dành cho người cài đặt, chủ không thấy. Các bước:
1. dán token → kiểm tra;
2. chọn tài khoản quảng cáo được dùng;
3. chọn đối tượng văn phòng được quản lý;
4. đặt trần ngày theo từng tiền tệ, trần cứng, giới hạn chi tiêu phía nền tảng, mục tiêu giá mỗi kết quả;
5. lưu.

Token hỏng hoặc sắp hết hạn: báo kênh người cài đặt, không báo chủ.

**Phân biệt người cài đặt, chủ và AI.**

| Ai | Làm qua đâu | Được làm |
|---|---|---|
| Người cài đặt | Lệnh trên máy (`ai-office quang-cao ...`, cùng kiểu `ai-office crm luu-khoa` của 1a), hoặc trang web cài đặt mở bằng **mã người cài đặt** riêng | Kết nối, thêm tài khoản quảng cáo, thêm tiền tệ, đặt trần cứng, thay token |
| Chủ | Portal bằng mã truy cập hiện có (kể cả từ điện thoại qua tunnel), và Telegram | Duyệt, bỏ, sửa số, dừng khẩn cấp, chỉnh chặt ngưỡng, cho lên cấp |
| AI | Công cụ MCP | Đọc, đề nghị |

Mã người cài đặt lưu ngoài thư mục công ty, ở `<AI_OFFICE_HOME>\secrets`. Trang cài đặt dùng được từ xa qua tunnel, để người cài đặt thay token hết hạn mà không phải tới tận nơi.

### 5.6 Báo cáo cho chủ

- **Mỗi tối** (gộp vào báo cáo 21:00 của CEO): tiêu hôm nay so với hôm qua, kết quả chính (tin nhắn, đơn, giá mỗi kết quả), phòng đã tự làm gì, việc gì đang chờ chủ. Viết bằng lời, ghi số tiền tuyệt đối.
- **Báo ngay qua Telegram:** cầu chì tiền vừa tắt quảng cáo; phòng bị tụt cấp vì sự cố; có đề nghị cần duyệt gấp (chi đang vượt nhịp).

### 5.7 Lịch

- Thu số: việc định kỳ của dịch vụ nền, mỗi 1–3 giờ, không dùng AI.
- Phòng Quảng cáo làm việc: 2–3 lần mỗi ngày (ví dụ 9 giờ sáng, 2 giờ chiều, 8 giờ tối), bằng lệnh `he_thong` gửi vào hàng đợi Trực ban như vòng tuần của 1a. CEO giao phiếu cho vai đúng nền tảng.

### 5.8 An toàn khi chạy cùng máy với AI

1. Vai quảng cáo không có Bash, WebFetch. Token không bao giờ đi qua MCP.
2. Hook `PreToolUse` chặn:
   - Read hoặc Bash vào `<AI_OFFICE_HOME>\secrets`;
   - lệnh Bash gọi thẳng các đường duyệt, nâng cấp, đổi trần của :8080.
3. Các đường ghi lời duyệt, nâng cấp, đổi trần chỉ nhận yêu cầu mang dấu ký bằng khoá chung. Chỉ portal và tiến trình bot Telegram giữ khoá này. Bot Telegram là một tiến trình riêng gọi :8080, nên cũng phải ký.
4. Đổi trần tiền cần chủ xác nhận hai bước: gõ lại số tiền, giống cách 1a bắt đánh dấu đúng giá.
5. **Chốt cuối là trần tiền.** Kể cả khi các lớp trên đều thủng, không thao tác nào vượt trần ngày, và cầu chì tiền tự tắt khi chi thực tế vượt.
6. Giới hạn còn lại: cùng tài khoản Windows nên không cách ly tuyệt đối. Muốn cách ly thật thì chạy dịch vụ nền bằng một tài khoản Windows riêng, cần quyền admin lúc cài. Để lại sau.

### 5.9 Dữ liệu

Bảng mới trong `office_brain.db`, mỗi hàm `ensure_*_schema` gọi ở đầu như `so_duyet.py`:

| Bảng | Giữ |
|---|---|
| `qc_ket_noi` | Nền tảng, tên, trạng thái, hạn token, đường file khoá. Không giữ token. |
| `qc_tai_khoan` | Tài khoản quảng cáo, tiền tệ, bật/tắt, vai nào được dùng |
| `qc_tran` | Trần theo tài khoản và tiền tệ: trần ngày, trần cứng của người cài đặt, ngưỡng % |
| `qc_de_nghi` | Đề nghị, mã băm, kết luận của bộ luật, hạn |
| `qc_so_thao_tac` | Sổ thao tác, chỉ nối thêm |
| `qc_so_lieu` | Số theo ngày và đối tượng |
| `qc_trang_thai` | Dừng khẩn cấp, lý do, lúc |

Lời duyệt dùng chung `owner_approvals` của 1a.

### 5.10 Thử

- Test đơn vị với máy chủ giả lập nền tảng (HTTP cục bộ), không đụng tiền thật. Các ca bắt buộc:
  - vượt trần → từ chối ở mọi cấp;
  - Lv.3 tăng ngân sách → hỏi chủ;
  - Lv.5 xoá → hỏi chủ;
  - nội dung dính bộ lọc đỏ → hỏi chủ;
  - lời duyệt có mã băm khác → không thực hiện;
  - số đã đổi khi thực hiện → huỷ;
  - mất mạng giữa chừng → `khong_ro` rồi đối soát;
  - nâng cấp không có lời chủ → từ chối;
  - dừng khẩn cấp → mọi việc tự làm bị chặn;
  - cầu chì tiền tắt đúng chiến dịch.
- Meta có tài khoản quảng cáo sandbox cho nhà phát triển. Người xây kiểm lại cách dùng lúc làm.
- Thử thật trên tài khoản của all1 với trần nhỏ, bắt đầu ở Lv.1.

### 5.11 Lộ trình

| Giai đoạn | Gồm | Ghi chú |
|---|---|---|
| A | Khung chung, kho khoá, bộ luật, sổ thao tác, bộ thực hiện, cầu chì tiền, API, MCP. Meta: đọc số, bật/tắt, ngân sách, giá thầu. Cấp và duyệt, báo cáo tối, dừng khẩn cấp. | Phần nối vào file chung làm sau khi 1a gộp |
| B | Meta: tạo chiến dịch, nhóm, quảng cáo; tải ảnh và video; sao chép; nhắm chọn; nội dung | 12/12/2026 (5.3.50): xong quảng cáo mời nhắn tin Messenger (`tao_moi.py`) và học từ kết quả (`hoc.py`). Chưa có: sao chép, đổi nội dung hay nhắm chọn của quảng cáo đang có, mục tiêu khác |
| C | TikTok (GMV Max luôn hỏi chủ) | Mỗi khách chỉ bật được khi ứng dụng TikTok của khách đã được duyệt |
| D | Google Ads | Mỗi khách chỉ bật được khi developer token của khách đủ mức chạy tài khoản thật |

"Hoàn thiện" là xong cả A–D. Mỗi giai đoạn giao được riêng.

## 6. Để lại cho người xây

- Phiên bản API, endpoint, giới hạn tốc độ và quyền cụ thể của từng nền tảng. Kiểm tài liệu chính thức lúc làm, không lấy từ Ads-Agent-Simple.
- Tên bảng, cột, công cụ MCP và hàm, nếu giữ được ý ở mục 5.
- Chữ trên màn hình và trong tin nhắn, theo luật lời của 1a.
- Chu kỳ thu số cụ thể trong khoảng 1–3 giờ.

## 7. Thứ tự làm và mốc

Chủ dự án chưa đặt mốc. Mặc định (chủ dự án sửa được):
- Phần mới, không đụng file chung, làm ngay trong nhánh `phong-quang-cao`: lớp nền tảng, kho khoá, bộ luật, sổ thao tác, bộ thực hiện, cầu chì tiền, API, MCP, test.
- Phần nối vào file chung (vai, CEO, luật chung, hook, server, portal) làm sau khi `fanpage-1a` gộp.
- all1 là nơi thử thật đầu tiên, với trần nhỏ.
- Bản cài cho khách đầu (12–19/12) không chờ phần này.

## 8. Các quyết định thiết kế tự đặt (chủ dự án kiểm lại)

1. Làm Meta trước, rồi TikTok, rồi Google.
2. Bảng quyền theo cấp ở mục 5.2 và các con số khởi đầu.
3. Quyền chi tiền đi theo một dòng cấp riêng `chi-tien-quang-cao`, bắt đầu ở Lv.1 khi kết nối, với điều kiện lên cấp riêng ở mục 5.3.
4. Trần tiền là một con số mỗi ngày cho cả công ty theo từng tiền tệ. Mã bảo đảm ngân sách đặt không vượt trần. Chốt cuối cho chi thực tế là giới hạn chi tiêu đặt ở chính nền tảng.
5. Văn phòng chỉ đụng vào đối tượng do phòng tạo hoặc được giao lúc cài.
6. Cầu chì tiền được tự tắt quảng cáo khi chi vượt trần, không cần duyệt. Nó chạy cho mọi công ty có kết nối, bằng một task Windows riêng.
7. Dừng khẩn cấp chỉ dừng AI, không tắt quảng cáo đang chạy.
8. Người cài đặt kết nối tài khoản, đặt trần cứng và mục tiêu giá mỗi kết quả lúc cài, bằng lệnh trên máy hoặc mã người cài đặt riêng. Chủ chỉ chỉnh chặt hơn.
9. Thẻ duyệt có Duyệt, Bỏ, Sửa số và 10 giây Hoàn tác.
10. Token mã hoá bằng DPAPI phạm vi người dùng. Cách ly bằng tài khoản Windows riêng để sau.
11. Phòng làm việc 2–3 lần mỗi ngày qua hàng đợi Trực ban.
