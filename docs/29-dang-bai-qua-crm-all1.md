# 29 · Đăng bài Fanpage qua ALL1 CRM thay cho Chrome

> **KHÔNG DÙNG (08/12/2026).** Chủ dự án đổi ý: "không dùng lại phần đăng bài trên crm kia, chỉ dùng mcp điều khiển trình duyệt của claude để tự đăng bài, tìm cách để đăng lên mà không bị dính lỗi đã nêu trên". Giai đoạn 1a quay lại đường Claude in Chrome + Meta Business Suite của docs/27. Tài liệu này chỉ giữ lại làm hồ sơ: phần "Hợp đồng API" vẫn đúng với mã CRM ngày 08/12 nếu sau này cần đọc số liệu từ CRM.

Ngày 08/12/2026. Lời chủ dự án: "hiện tại cứ để nguyên crm kia đã, hãy tận dụng những gì có sẵn crm đã mở để tích hợp vào để giải quyết vấn đề đăng bài, mục tiêu chính khi tôi hoàn thiện VanPhongAI là kết hợp với ALl1 chat, crm và workflơ".

Tài liệu này sửa phần "Đăng" của [docs/27](27-thiet-ke-fanpage-tu-chay.md). Mọi thứ dưới đây dùng những gì ALL1 CRM (repo `T-Thanh-An-Group/crm-all1`, nhánh `main`) đã có. **Không sửa mã CRM.**

## Vì sao đổi

- Đường Chrome + Meta Business Suite không gắn được ảnh và video. Trình soạn bài giấu ô chọn tệp tới lúc bấm nút, còn `file_upload` của Claude in Chrome bị giới hạn 10 MB và hay bị Claude Desktop từ chối. Xem báo cáo `C:\Code\reports\Đăng ảnh video Fanpage qua Chrome.md`.
- ALL1 CRM đã đăng ảnh, video và thước phim lên Trang bằng Graph API. CRM hẹn giờ trên máy chủ của nó, tự thử lại khi lỗi và đồng bộ số liệu. Đi đường này thì bỏ được việc điều khiển giao diện Facebook, vốn trái điều khoản Meta.

## CRM đã mở sẵn những gì

Tất cả nằm dưới `/api/v1/channels/{channelId}/` và cần một thành viên có vai quản lý trong workspace.

| Việc | Lời gọi | Ghi chú từ mã |
|---|---|---|
| Tìm kênh Fanpage | `GET /api/v1/channels` | Lấy kênh `FACEBOOK_PAGE` |
| Tải tệp lên | `POST facebook-posts/media` (multipart, trường `file`) | Ảnh ≤ 15 MB, video ≤ 100 MB; lưu lên R2, trả `url` công khai |
| Hẹn giờ hoặc đăng | `POST facebook-posts/publish` `{postType, caption, mediaUrl, scheduledAt}` | `postType` ∈ `POST`, `PHOTO`, `VIDEO`, `REEL`. Nếu `scheduledAt` còn quá 15 giây thì lưu `SCHEDULED`, không thì **đăng ngay** |
| Xem trạng thái | `GET facebook-posts?status=…` | `publishStatus` `SCHEDULED` / `PUBLISHED` / `FAILED`, `publishError`, `permalinkUrl` |
| Đồng bộ bài và số liệu | `POST facebook-posts/sync` | Kèm loại media và lượt xem, lượt tiếp cận |
| Huỷ bài đã hẹn | `DELETE facebook-posts/{postId}` | Chỉ huỷ được bài chưa đăng |
| Tạm dừng tự đăng | `PUT facebook-config` `{autoPublishEnabled:false}` | Bộ hẹn giờ của CRM bỏ qua Trang này |
| Đọc cấu hình Trang | `GET facebook-config` | `postFooterText`, `defaultHashtags` sẽ được **ghép vào chú thích** lúc đăng |

Bộ hẹn giờ của CRM (`FacebookScheduledPostPublisher`) chạy mỗi phút. Gặp lỗi mạng tạm thời thì nó thử lại sau 2, 5 rồi 15 phút. Thước phim đi đủ ba bước `video_reels`; Meta tự lấy tệp từ đường link R2.

Xác thực: CRM nhận JWT qua cookie hoặc `Authorization: Bearer`, hạn 12 giờ, không có token làm mới. Muốn có JWT thì đăng nhập bằng email và mật khẩu; tài khoản đã bật 2FA thì máy không tự đăng nhập được. Lời gọi không kèm `Origin` thì qua được lớp chặn CSRF. Workspace phải có tính năng gói `FACEBOOK_POSTS_AUTOMATION`.

## Luồng mới

1. **Sản xuất.** Video làm bằng TTA VideoFlow hoặc FFmpeg, ảnh lấy từ kho ảnh thật của shop. Tệp nằm trong `campaigns/tuan-…/<ma_bai>/`.
2. **Duyệt.** Chủ shop duyệt trên trang ba thẻ. Sổ `owner_approvals` ghi mã băm của chú thích **sau khi đã ghép footer và hashtag theo cấu hình CRM** cộng với từng tệp. Như vậy chữ chủ shop đọc khi duyệt đúng là chữ sẽ lên Facebook.
3. **Hẹn giờ.** Bước `hen-gio` của vòng tuần là mã Python, không có AI. Với từng bài đã duyệt mà chưa hẹn:
   1. kiểm mã băm;
   2. đọc danh sách `SCHEDULED` trên CRM để tránh tạo bài trùng;
   3. tải tệp lên;
   4. gọi `/publish` với `scheduledAt` có múi giờ +07:00;
   5. ghi `crm_post_id` vào `fanpage_post_log`.
4. **Đăng.** Đúng giờ, CRM tự đăng từ máy chủ của nó. VPS và Chrome không cần bật.
5. **Kiểm đã lên.** Bước `kiem-da-len` gọi `sync`, đọc trạng thái, link và loại media. Bài lên mà thiếu media so với bản duyệt thì đèn đỏ và báo người cài đặt.
6. **Tạm dừng / bỏ bài.** Chủ bấm Tạm dừng: gọi `facebook-config autoPublishEnabled=false` và ngừng hẹn thêm. Chủ bỏ một bài đã hẹn: gọi `DELETE`.

## Quy tắc an toàn

- **AI không cầm khoá CRM** và không có công cụ nào cho AI gọi `/publish` với nội dung tuỳ ý. Chỉ mã máy, sau khi đọc sổ duyệt, mới đăng bài.
- **Không đăng muộn.** Bài có `gio_dang` cách hiện tại dưới 10 phút thì không gửi, vì CRM sẽ đăng ngay. Thẻ bài hỏi chủ shop chọn giờ mới.
- **Chống trùng khi chạy hai lần.** Ghi `crm_post_id` ngay sau khi CRM trả lời. Nếu lời gọi hết thời gian chờ thì đọc lại danh sách trên CRM rồi mới thử lại.
- **Cấu hình đổi sau khi duyệt.** Footer hoặc hashtag trên CRM đổi thì mã băm lệch, bài quay về "chờ đồng ý".
- **Mỗi bài một tệp**, vì CRM chưa nhận bài nhiều ảnh. Thước phim phải dài 3–90 giây, khung 9:16; dài hơn thì đăng loại `VIDEO`.
- **Nhãn AI.** API không có công tắc nhãn AI, nên dòng "Video có sử dụng AI" bắt buộc nằm trong chú thích.
- **Chrome không đăng gì cả.** Hook chặn mọi thao tác ghi của công cụ Chrome trên `facebook.com` và `business.facebook.com`, cho mọi vai. Chrome chỉ còn đọc khi cần.
- **Dự phòng.** Khi CRM hoặc Meta lỗi, thẻ bài chuyển sang "Gửi bài để tôi tự đăng".

## Khoá đăng nhập CRM (không phải sửa CRM)

- Người cài đặt tạo một thành viên riêng tên "Máy VanPhongAI", vai quản lý, trong workspace của shop. Tắt 2FA cho thành viên này và đặt mật khẩu dài, ngẫu nhiên. Đây không phải tài khoản của chủ shop.
- Mật khẩu được mã hoá bằng DPAPI của Windows và lưu ở `.memory/crm-all1.bin`. Hook chặn AI đọc tệp này. Engine tự đăng nhập lại khi JWT hết hạn.
- Giới hạn đã biết: thành viên này có toàn quyền quản lý workspace. Khi được sửa CRM, nên thay bằng một khoá máy chỉ có quyền đăng bài.

## Điều kiện phải kiểm trước khi tin

1. **Ứng dụng Meta của ALL1.** Kiểm ngày 08/12/2026 trên developers.facebook.com, ứng dụng "All in 1", ID 1139877495111093:
   - Chế độ **Live**, đã Published. Xác minh doanh nghiệp "Công ty TNHH Tạ Thanh An Group": **Verified**.
   - App Review **đang duyệt**: `pages_show_list`, `pages_manage_metadata`, `pages_messaging`, `business_management`, `pages_read_engagement`, `public_profile`, Business Asset User Profile Access. Meta ghi "Most submissions are reviewed within 20 days".
   - `pages_manage_posts` chỉ ở mức **"Ready for testing"** (Standard Access), **chưa nằm trong lượt duyệt**. `read_insights` cũng vậy.
   - Hệ quả: trước khi các quyền này được duyệt, CRM chỉ nối và đăng được cho Trang mà người quản trị **có vai trò trong ứng dụng**. Với khách đầu, người cài đặt mời tài khoản Facebook của chủ shop làm Tester (App roles → Roles), chủ shop tự đăng nhập để nhận lời mời. Việc tiếp theo: nộp `pages_manage_posts` và `read_insights` vào App Review.
   - Còn phải thử: dùng CRM đăng một ảnh và một thước phim lên Trang phụ, rồi mở bằng trình duyệt chưa đăng nhập, để chắc người ngoài thấy đủ media.
2. **Phiên bản Graph API.** Cài đặt `FACEBOOK_GRAPH_VERSION` đang mặc định là `v21.0`, mà Meta sẽ gỡ v21 ngày 21/01/2027. Đây là cài đặt quản trị, không phải mã, nhưng vẫn cần chủ dự án quyết định đổi.
3. **Workspace của shop** có gói `FACEBOOK_POSTS_AUTOMATION`, và chủ shop đã tự nối Fanpage trong CRM bằng đăng nhập Facebook. Người cài đặt không cầm mật khẩu Facebook.

## Ảnh hưởng tới kế hoạch 1a

| Task | Đổi |
|---|---|
| 2 | `content_hash` dùng chú thích sau khi ghép cấu hình CRM; `fanpage_post_log` thêm cột `crm_post_id` |
| 4 | Không còn "lượt hẹn giờ". Hook chặn hẳn thao tác ghi của Chrome trên các tên miền Facebook, cho mọi vai |
| 5 | Bỏ vai `dang-bai` và skill Business Suite. Thay bằng `crm_all1.py` (trình khách CRM) và `dang_bai_crm.py` (`hen_gio_lo`, `kiem_da_len`, `tam_dung`, `huy_bai`). Test dùng máy chủ giả |
| 6 | Bước `hen-gio` và `kiem-da-len` gọi thẳng `dang_bai_crm`, không xếp lệnh cho AI, vẫn chống chạy hai lần |
| 10 | Trạng thái thẻ đọc từ sổ đăng: `SCHEDULED` → "Đã hẹn giờ trên Facebook ✓"; `PUBLISHED` → "Đã lên lúc … · Xem trên Facebook"; `FAILED` → "Chưa lên được, em đã báo anh cài đặt" |
| 12 | Bỏ trần 9,5 MB: ảnh ≤ 15 MB, video ≤ 100 MB |
| 13 | Danh sách việc của người cài đặt thêm: workspace CRM và gói; chủ shop nối Fanpage trong CRM; tạo "Máy VanPhongAI"; lưu khoá; kiểm Advanced Access; thử đăng lên Trang phụ |
| Giai đoạn 0 | Thay việc thử Business Suite bằng thử đường CRM |

## Kết hợp lâu dài: ALL1 Chat, CRM và WorkFlow

- **WorkFlow** sản xuất video (MCP `tta-videoflow` đã có).
- **CRM** đăng, hẹn giờ và đồng bộ số liệu bài. Thẻ "Kết quả" ở giai đoạn 1b đọc số từ CRM, không đọc giao diện Facebook.
- **Chat** cung cấp nguồn lập kế hoạch nội dung qua MCP all1: `crm_inbox_list` cho câu hỏi thật của khách, `crm_products_list` cho bảng sản phẩm và giá duy nhất.
- **Khi được sửa CRM:** khoá máy chỉ có quyền đăng bài; công cụ MCP đăng bài; bài nhiều ảnh; kiểm thước phim sau khi đăng.

## Hợp đồng API (trích mã CRM)

Nguồn: repo `T-Thanh-An-Group/crm-all1`, nhánh `main`, đọc ngày 2026-12-08. Bản chép thô của mọi tệp đã đọc nằm ở `C:\Users\ADMINI~1\AppData\Local\Temp\claude\s\084668830571\scratchpad\crm\` (giữ nguyên đường dẫn repo). Số dòng dưới đây là số dòng của các bản chép đó.

Quy ước: `P/` = `backend/src/main/java/com/tathanhan/all1crm/`. `FPC` = `P/controller/channel/FacebookPostsController.java`. `CFG` = `P/controller/channel/FacebookPageConfigController.java`. `PUB` = `P/service/channel/FacebookScheduledPostPublisher.java`. `CON` = `P/client/channel/FacebookConnector.java`. Điều gì không có trong mã thì ghi "không thấy trong mã".

### 1. Đăng nhập

- Đường dẫn: `POST /api/v1/auth/login`. `API = "/api/v1"` (`P/config/routes/ApiRoutes.java:8`), `Auth.BASE = API + "/auth"` (`:16`), `LOGIN = "/login"` (`:17`). Controller: `P/controller/auth/AuthController.java:49-54`.
- Thân yêu cầu (`P/dto/request/auth/LoginRequest.java:7-11`), JSON:
  - `email`: bắt buộc, đúng dạng email, tối đa 190 ký tự.
  - `password`: bắt buộc, tối đa 200.
  - `turnstileToken`: tuỳ chọn, tối đa 2048.
  - Email bị `trim()` rồi `toLowerCase(Locale.ROOT)` trước khi tra (`P/service/impl/auth/AuthServiceImpl.java:103`, `:396-398`).
- Cloudflare Turnstile: `turnstileVerifier.verifyOrThrow(request.turnstileToken(), ip)` chạy trước khi kiểm mật khẩu (`AuthController.java:52`). Khoá bí mật để trống thì bỏ qua (`P/security/TurnstileVerifier.java:38-43`; `application.properties:43`). Nếu đã bật mà thiếu token hoặc sai: HTTP 403, `error` = `TURNSTILE_FAILED`, `message` = `Xác minh bảo mật Cloudflare chưa hợp lệ. Vui lòng thử lại.` (`TurnstileVerifier.java:77-80`). `infra/production/.env.example` không nhắc biến Turnstile, nên không biết bản production đang bật hay tắt (không thấy trong mã).
- **JWT không nằm trong thân phản hồi.** Đăng nhập thành công trả HTTP 200, thân là `MeResponse` (`user`, `email`, `role`, `workspace`, `platformAdmin`, `twoFactorEnabled`, `twoFactorSetupRequired`, `impersonating`, `impersonatorEmail`; `P/dto/response/auth/MeResponse.java:47-57`), và JWT đi trong header `Set-Cookie` (`AuthController.java:97-105`).
  - Tên cookie: `all1crm_session` (`P/security/AuthCookieHelper.java:19`). Thuộc tính: `HttpOnly`, `Secure` theo `app.auth.cookie-secure`, `SameSite=Lax`, `Path=/`, `Max-Age` bằng hạn JWT (`AuthCookieHelper.java:50-51`, `:69-70`).
  - Header `X-All1-Portal: admin` đổi tên cookie thành `all1crm_admin_session` (`AuthCookieHelper.java:20-21`, `:54-56`). Trình khách không gửi header này.
  - Hạn JWT mặc định 43200000 ms = 12 giờ (`P/security/jwt/JwtTokenProvider.java:33`; `application.properties:38`; `.env.example:32`). Không thấy endpoint làm mới token trong các tệp đã đọc.
- Sai mật khẩu, email không tồn tại hoặc tài khoản bị khoá: HTTP 401 (`AuthServiceImpl.java:122-129`; `P/error/SystemException.java:38-40`; `GlobalExceptionHandler.java:53-56`, `:122-135`):
  ```json
  {"status":401,"error":"UNAUTHORIZED","message":"Email hoặc mật khẩu không đúng.","path":"/api/v1/auth/login","timestamp":"<Instant>","requestId":"<có thể vắng>"}
  ```
- Thiếu hoặc sai dạng `email`/`password`: HTTP 400, `error` = `VALIDATION_ERROR`, `message` là thông báo của trường đầu tiên (`Vui lòng nhập email.`, `Email không hợp lệ.`, `Vui lòng nhập mật khẩu.`: `LoginRequest.java:8-9`), kèm `fieldErrors` dạng `{"email":"..."}` (`GlobalExceptionHandler.java:58-64`).
- Doanh nghiệp bị khoá: HTTP 403, `FORBIDDEN`, `Doanh nghiệp của bạn đang tạm khoá trên ALL1 CRM. Liên hệ ALL1 để biết thêm.` (`AuthServiceImpl.java:56`, `:130-133`).
- Khi tài khoản bật 2FA (`AuthServiceImpl.java:136-138`; `AuthController.java:98`):
  - Đăng nhập trả HTTP 200, **không có `Set-Cookie`**, thân `{"twoFactorRequired":true,"pendingToken":"<jwt>"}` (`P/dto/response/auth/LoginResponse.java:4`). Dấu nhận biết: thân có khoá `twoFactorRequired` bằng true. Thân đăng nhập thường (`MeResponse`) không có khoá này.
  - `pendingToken` sống 5 phút (`JwtTokenProvider.java:26`, `:77-86`; `LoginResponse.java:3`).
  - Bước kế: `POST /api/v1/auth/login/2fa` (`ApiRoutes.java:27`; `AuthController.java:56-62`), thân `{"pendingToken":"...","code":"..."}`. `code` bắt buộc, tối đa 20 ký tự (`P/dto/request/auth/TwoFactorLoginRequest.java:6-10`). Mã là 6 chữ số TOTP hoặc mã khôi phục (`AuthServiceImpl.java:174`). Thành công: 200 + `Set-Cookie` + `MeResponse` như trên.
  - Lỗi: pendingToken hết hạn hoặc sai: 401 `UNAUTHORIZED` `Phiên đăng nhập đã hết hạn. Vui lòng nhập lại mật khẩu.` (`AuthServiceImpl.java:155`, `:160`). Mã sai: 401 `UNAUTHORIZED` `Mã xác thực không đúng hoặc đã được dùng.` (`:178`). Mã sai tính vào bộ đếm của mục 10 (`:176`).
  - Hệ quả: tài khoản có TOTP thì máy không đăng nhập tự động được nếu không giữ khoá TOTP. Tài khoản "Máy VanPhongAI" phải tắt 2FA. Chỉ tài khoản demo reviewer được miễn 2FA (`AuthServiceImpl.java:135-136`); không dùng.
  - Nếu doanh nghiệp bật `requireTwoFactor` mà người dùng chưa bật TOTP: mọi endpoint nghiệp vụ trả 403, `error` = `TWO_FACTOR_REQUIRED`, `message` = `Doanh nghiệp yêu cầu bật xác thực hai lớp trước khi làm việc.` (`P/service/impl/workspace/WorkspaceServiceImpl.java:61-64`; hằng số ở `P/service/workspace/WorkspaceService.java:16`).

### 2. Xác thực cho mọi lời gọi

- Token đọc theo thứ tự (`AuthCookieHelper.java:81-100`, hàm `resolveToken`): cookie `all1crm_session` trước, rồi header `Authorization: Bearer <jwt>`. Chữ "Bearer " so khớp không phân biệt hoa thường (`regionMatches(true, 0, "Bearer ", 0, 7)`, dòng 95), phần sau được `trim()`. Trình khách Python có hai cách: giữ cookie (`requests.Session`), hoặc lấy giá trị cookie `all1crm_session` rồi gửi `Authorization: Bearer <giá trị>`. Gửi cả hai thì cookie thắng.
- `JwtAuthenticationFilter` chỉ chấp nhận token khi chữ ký và hạn đúng, user còn `active`, và claim `ver` bằng `tokenVersion` hiện tại (`P/security/jwt/JwtAuthenticationFilter.java:22-23`, `:65-75`). Token sai thì coi như ẩn danh. Đổi mật khẩu tăng `tokenVersion` nên token cũ chết (`AuthServiceImpl.java:243`).
- Không có token hợp lệ trên đường cần đăng nhập: HTTP 401, thân **ngắn** `{"status":401,"error":"UNAUTHORIZED","message":"Vui lòng đăng nhập để tiếp tục."}`, không có `path`/`timestamp` (`P/security/SecurityConfig.java:53`, `:132-137`; `anyRequest().authenticated()` ở `:103`). Cùng thân ngắn cho 403 từ bộ lọc: `{"status":403,"error":"FORBIDDEN","message":"Bạn không có quyền truy cập chức năng này."}` (`SecurityConfig.java:54`).
- Chọn workspace: **không có header, đường dẫn hay claim chọn workspace.** Workspace là thành viên đầu tiên của user: `memberRepository.findByUserId(principal.id()).stream().findFirst()` (`WorkspaceServiceImpl.java:54-56`). Không có thành viên: 403 `FORBIDDEN` `Tài khoản chưa thuộc doanh nghiệp nào.` (`:56`). Claim `impWs` chỉ có khi admin truy cập hỗ trợ (`JwtTokenProvider.java:22`; `WorkspaceServiceImpl.java:57-59`). Kênh phải thuộc workspace đó, nếu không: 404 `NOT_FOUND` `Không tìm thấy kênh kết nối.` (`FPC:1000-1003`).
- CSRF và Origin: `csrf` tắt (`SecurityConfig.java:43`). `OriginGuardFilter` chỉ chặn khi **có** header `Origin`, phương thức không phải GET/HEAD/OPTIONS và origin không nằm trong danh sách cho phép (`P/security/OriginGuardFilter.java:49-50`); lúc đó trả 403 `{"status":403,"error":"FORBIDDEN","message":"Nguồn yêu cầu không được phép."}` (`:51-55`). Yêu cầu **không có Origin thì qua** (`OriginGuardFilter.java:19-21`). Trình khách Python không được gửi `Origin`. Danh sách cho phép mặc định ở `application.properties:18`; production ở `.env.example:40`.
- Vai trò: `MemberRole` = `OWNER`, `MANAGER`, `SALE` (`P/enums/workspace/MemberRole.java:3`). "requireManager" nghĩa là vai khác `SALE` (`FPC:992-998`; `CFG:191-197`). Lỗi (HTTP 403, `error` = `FORBIDDEN`):
  - `FPC`: `Chỉ chủ doanh nghiệp hoặc trưởng nhóm được thao tác mục này.` (`FPC:995`)
  - `CFG`: `Chỉ chủ doanh nghiệp hoặc trưởng nhóm được đổi cấu hình Fanpage.` (`CFG:194`)
  - `GET /channels`: `Chỉ chủ doanh nghiệp hoặc trưởng nhóm xem được kênh kết nối.` (`P/service/impl/channel/ChannelServiceImpl.java:157`)
- Gói dịch vụ: `entitlementService.requireFeature(ws, PlanFeature.FACEBOOK_POSTS_AUTOMATION)` chỉ có ở `POST /publish` (`FPC:508`), `POST /{postId}/publish-now` (`FPC:558`) và `PUT /{postId}/rule` (`FPC:634`). Không có ở `/media`, `/sync`, `DELETE`, `GET`, `PUT facebook-config`. Khoá tính năng `facebookPostsAutomation`, gói tối thiểu `STARTER` (`P/enums/platform/PlanFeature.java:17-20`). Lỗi: HTTP **402**, `error` = `PLAN_UPGRADE_REQUIRED`, `fieldErrors` = `{"feature":"facebookPostsAutomation","requiredPlan":"STARTER"}` (`SystemException.java:58-62`). Hai `message` (`P/service/billing/PlanEntitlementService.java:104-121`):
  - Gói hết hạn hoặc tạm ngưng: `Gói dịch vụ của doanh nghiệp đã hết hạn hoặc bị tạm ngưng. Gia hạn ngay để tiếp tục dùng "<labelVi>".`
  - Chưa có tính năng: `Tính năng "<labelVi>" mở khoá từ gói <tên gói>. Nâng cấp ngay bằng VietQR để sử dụng tức thì.`
  - `labelVi` = `Lên lịch bài viết & tự động phản hồi bình luận Facebook` (`PlanFeature.java:19`). `<tên gói>` đến từ `friendlyPlanName("STARTER")`; hàm này chưa đọc nên chuỗi cụ thể không thấy trong mã.
- Tài khoản demo reviewer bị chặn mọi thao tác ghi dưới `/api/v1/channels` (403 `REVIEWER_READ_ONLY`, `P/security/ReviewerReadOnlyFilter.java:30-33`, `:52-59`). Chỉ liên quan nếu dùng nhầm tài khoản đó.

### 3. `GET /api/v1/channels`

- Đường dẫn: `Channels.BASE = API + "/channels"` (`ApiRoutes.java:278`); controller `P/controller/channel/ChannelController.java:35-38`. Cần vai khác `SALE` (mục 2).
- Thân: `{"channels":[ChannelResponse,...],"setup":{...}}` (`P/dto/response/channel/ChannelListResponse.java:4`; `channels` sắp theo `createdAt`, `ChannelServiceImpl.java:155-163`).
- `ChannelResponse` (`P/dto/response/channel/ChannelResponse.java:8-19`; `P/mapper/channel/ChannelMapper.java:9-13`): `id`, `type`, `externalId`, `name`, `active`, `hasCredentials`, `lastError`, `tokenExpiresAt`, `connectedAt`, `aiEnabled`.
  - `id` (chuỗi) dùng làm `{channelId}` trong mọi đường dẫn mục 4-7.
  - Dấu nhận biết Fanpage: `type` = `"FACEBOOK_PAGE"` (`P/enums/channel/ChannelType.java:5`; `FPC:1004`). Các giá trị khác: `ZALO_OA`, `ZALO_PERSONAL`, `TELEGRAM`, `INSTAGRAM`, `WEBCHAT`, `TIKTOK_SHOP`, `SHOPEE`, `TIKTOK`, `YOUTUBE`. Không thấy `@JsonValue` trên enum, nên JSON dùng đúng tên enum.
  - `externalId` là id Page trên Facebook (`CFG:229` trả `pageId = channel.getExternalId()`).
  - `hasCredentials` = `credentialsEncrypted != null` (`ChannelMapper.java:11`), còn controller đăng bài coi "có token thật" là `credentialsEncrypted` không null và không rỗng/khoảng trắng (`FPC:988-990`). Hai tiêu chí không giống nhau.
  - `setup`: các trường ở `P/dto/response/channel/ChannelSetupResponse.java:6-21`; trình khách không cần.
  - Kiểu chuỗi của `Instant` (`tokenExpiresAt`, `connectedAt`): cấu hình Jackson không thấy trong `application.properties`, nên dạng cụ thể không khẳng định được từ mã.

### 4. `POST /api/v1/channels/{channelId}/facebook-posts/media`

- Mã: `FPC:445-499`. Gửi `multipart/form-data` với phần tên `file` (`FPC:445`, `:450`). Cần vai khác `SALE`; **không** kiểm gói.
- Loại tệp: chỉ nhìn byte đầu; `Content-Type` và tên tệp khai báo bị bỏ qua (`sniffMediaType`, `FPC:1077-1096`; hai tham số `declaredCt`, `fileName` không được dùng trong thân hàm):
  - Byte 4-7 là `ftyp`: nếu byte 8-11 là `"qt  "` thì `video/quicktime`, còn lại **mọi** brand đều là `video/mp4` (`FPC:1078-1081`). Hệ quả: tệp HEIC/AVIF (cũng là ISO-BMFF) bị coi là `video/mp4`.
  - `1A 45 DF A3`: `video/webm` (`:1082-1084`).
  - `FF D8 FF`: `image/jpeg` (`:1085-1087`).
  - `89 'P' 'N' 'G'` (cần >= 8 byte): `image/png` (`:1088-1090`).
  - `RIFF....WEBP`: `image/webp` (`:1091-1094`).
  - Loại khác (GIF, BMP, HEIC ngoài ftyp...): lỗi ở `FPC:1095`.
- Hằng số: `MAX_IMAGE_BYTES = 15L * 1024 * 1024` (`FPC:55`), `MAX_VIDEO_BYTES = 100L * 1024 * 1024` (`FPC:56`). Giới hạn multipart của Spring: `max-file-size=105MB`, `max-request-size=110MB` (`application.properties:10-11`).
- Thành công, HTTP 200 (không có `@ResponseStatus`), thân theo thứ tự (`FPC:491-498`):
  ```json
  {"url":"...","fileName":"fb-img-<epoch ms>.jpg","contentType":"image/jpeg","sizeBytes":12345,"video":false,"storage":"r2"}
  ```
  - `fileName` = `"fb-" + ("video"|"img") + "-" + System.currentTimeMillis() + ext` (`FPC:469`); `ext` từ `FPC:1098-1107`: `.mp4`, `.mov`, `.webm`, `.png`, `.webp`, mặc định `.jpg`. Tên chỉ để hiển thị, khoá lưu trữ không dùng nó.
  - `storage` = `"r2"`: `url` = `publicUrl` (cắt `/` cuối) + `/` + `fb-posts/<workspaceId>/<uuid><ext>` (`FPC:473-478`). `publicUrl` là cấu hình R2 của nền tảng (`P/service/media/R2MediaClient.java:92-94`).
  - `storage` = `"local"` (khi R2 tắt): `url` = `"/api/v1/media/" + <assetId>`, **đường dẫn tương đối** (`FPC:479-488`; `ApiRoutes.java:90`). `GET` URL này cần đăng nhập (`P/controller/media/MediaController.java:38-48`; `SecurityConfig.java:103`) và có `Cache-Control: private`, nên Facebook **không tải được**. Trình khách coi `storage != "r2"` hoặc `url` không bắt đầu bằng `https://` là lỗi, không dùng URL đó cho `publish`.
- Lỗi (thân chuẩn mục 9):
  - Tệp rỗng: 400 `VALIDATION_ERROR`, `Vui lòng chọn ảnh hoặc video MP4.`, `fieldErrors.file` cùng chuỗi (`FPC:453-455`). Thiếu hẳn phần `file`: 400 `BAD_REQUEST` `Thiếu tham số bắt buộc: file.` (`GlobalExceptionHandler.java:75-78`).
  - Sai loại: 400 `VALIDATION_ERROR`, `Chỉ hỗ trợ ảnh (JPG, PNG, WebP) hoặc video (MP4, MOV, WebM).`, `fieldErrors.file` cùng chuỗi (`FPC:1095`).
  - Ảnh quá 15 MB: 400 `VALIDATION_ERROR`, `Ảnh vượt quá giới hạn 15 MB.`. Video quá 100 MB: 400 `VALIDATION_ERROR`, `Video vượt quá giới hạn 100 MB.` (`FPC:466`). Kiểm sau khi đọc hết tệp vào bộ nhớ.
  - Vượt giới hạn Spring (105 MB): HTTP 413, `error` = `PAYLOAD_TOO_LARGE`, `Tệp tải lên vượt quá dung lượng cho phép.` (`GlobalExceptionHandler.java:85-88`). Video 100-105 MB nhận 400 như trên, không phải 413.
  - Không đọc được tệp: 400 `BAD_REQUEST` `Không đọc được tệp tải lên.` (`FPC:460`).

### 5. `POST /api/v1/channels/{channelId}/facebook-posts/publish`

- Mã: `FPC:501-549`. Thứ tự kiểm: vai khác `SALE` (`FPC:507`), tính năng gói (`FPC:508`), kênh phải thuộc workspace và là `FACEBOOK_PAGE` (`FPC:509`, `:1000-1007`; sai loại: 400 `VALIDATION_ERROR` `Chỉ áp dụng cho kênh Facebook Page.`, `fieldErrors.channelId`).
- Thân JSON là `Map` tự do (`@RequestBody Map<String,Object>`, `FPC:506`), đọc 6 khoá (`FPC:511-516`), mỗi giá trị qua `String.valueOf(...).trim()` (`FPC:1037-1045`; chuỗi rỗng thành `null` với `optStr`):
  - `postType`: mặc định `"POST"`, rồi `toUpperCase(Locale.ROOT)`. **Mã không kiểm danh sách giá trị hợp lệ.** Giá trị mà `CON` xử lý riêng: `REEL`, `VIDEO`, `PHOTO` (nhánh PHOTO chỉ khi có `mediaUrl`); mọi giá trị khác (`POST`, `LINK`, chuỗi lạ...) chạy nhánh `/feed` là bài chữ có thể kèm liên kết (`CON:470-535`). Cột `post_type` dài 24 ký tự (`P/entity/channel/FacebookPagePost.java`, `@Column(name = "post_type", length = 24)`).
  - `caption`: mặc định `""`.
  - `mediaUrl`, `linkUrl`, `title`: tuỳ chọn.
  - `scheduledAt`: tuỳ chọn, chuỗi.
- Kiểm: `caption` trống (sau `trim`) **và** không có `mediaUrl` thì 400 `VALIDATION_ERROR` `Vui lòng nhập nội dung bài đăng hoặc chọn ảnh/video.`, `fieldErrors.caption` (`FPC:517-519`).
- REEL và VIDEO bắt buộc `mediaUrl`, nếu không là 400 `VALIDATION_ERROR` với `fieldErrors.mediaUrl` (`CON:473-476`, `:505-508`):
  - REEL: `Bài Reels cần đường dẫn video MP4 công khai.`
  - VIDEO: `Bài Video cần đường dẫn video MP4 công khai.`
  - **Kiểm này chỉ chạy lúc đăng thật.** Nhánh hẹn giờ trong `publishPost` không kiểm: REEL/VIDEO không có `mediaUrl` vẫn được nhận (200) và chỉ hỏng lúc đến giờ (`FAILED`, `publishError` là câu trên). Trình khách tự kiểm trước.
  - `mediaUrl` được chuyển cho Meta qua `file_url` (`CON:491`, `:510`) hoặc `url` (`CON:521`), nên phải là URL công khai tải được.
  - REEL gồm 3 bước Graph: `start`, upload bằng `file_url`, `finish` với `video_state=PUBLISHED` (`CON:477-502`). Meta không trả `video_id`: HTTP 502, `META_REELS_ERROR`, `Meta không trả về video_id khi khởi tạo Reels.` (`CON:484-487`).
  - `title` chỉ dùng cho VIDEO đăng ngay (`CON:513`). Bài hẹn giờ không lưu `title`: `PUB:67-68` truyền `null`.
- Định dạng `scheduledAt` (`parseOptionalIso`, `FPC:1047-1058`), nguyên văn:
  ```java
  private static Instant parseOptionalIso(String raw) {
      if (raw == null || raw.isBlank()) return null;
      try {
          return Instant.parse(raw);
      } catch (Exception ex) {
          try {
              return OffsetDateTime.parse(raw).toInstant();
          } catch (Exception ignored) {
              throw SystemException.validation("scheduledAt", "Thời gian hẹn lịch không đúng định dạng ISO-8601.");
          }
      }
  }
  ```
  - Mã thử `Instant.parse` (dạng có `Z`, ví dụ `2026-12-10T03:00:00Z`) rồi `OffsetDateTime.parse` (có offset, ví dụ `2026-12-10T10:00:00+07:00`). Dạng **không có offset** (`2026-12-10T10:00:00`) ném lỗi: 400 `VALIDATION_ERROR` `Thời gian hẹn lịch không đúng định dạng ISO-8601.`, `fieldErrors.scheduledAt`.
  - `Instant.parse` có nhận offset hay không tuỳ JDK, không nằm trong mã; JDK build là 21 (`backend/pom.xml:19`; `backend/Dockerfile:1`). Cách an toàn: gửi `...Z` hoặc `...+07:00`; cả hai qua được một trong hai nhánh.
  - `scheduledAt` rỗng hoặc toàn khoảng trắng bị coi như không có (`optStr` trả `null`, `FPC:516`).
- Quy tắc 15 giây (`FPC:524-525`): hẹn lịch chỉ khi `scheduledAt.isAfter(Instant.now().plusSeconds(15))`. Nếu `scheduledAt` vắng, **trong quá khứ**, hoặc <= now+15 giây thì **đăng ngay** (`executeImmediatePublish`, `FPC:548`), không báo lỗi. Trình khách tự bảo đảm giờ hẹn cách hiện tại rõ hơn 15 giây (tính cả lệch đồng hồ).
- Thành công, nhánh hẹn giờ, HTTP 200 (`FPC:526-545`):
  ```json
  {"ok":true,"scheduled":true,"livePublished":false,"post":{<toPostMap>},"message":"Đã hẹn lịch tự đăng bài (<postType>). Hệ thống sẽ tự đăng khi tới giờ."}
  ```
  Bản ghi lưu (`FPC:526-537`): `fbPostId` = `"sched_" + 14 ký tự đầu của UUID bỏ dấu gạch`, `postType`, `message` = **chú thích đã ghép** (mục 8), `mediaUrl`, `permalinkUrl` = `linkUrl` (!), `publishStatus` = `"SCHEDULED"`, `scheduledAt`, `publishedAt` = `scheduledAt` (!), `syncedAt` = now.
- Thành công, nhánh đăng ngay, HTTP 200 (`FPC:615-623`): `{"ok":true,"scheduled":false,"livePublished":<bool>,"post":{...},"message":"..."}`.
  - Có token thật: gọi Graph, `livePublished` = true, `message` = `Đã đăng thành công lên Facebook Page.`
  - **Không có token (kênh mẫu)**: **vẫn trả 200**, tạo `fbPostId` = `<externalId>_demo_<epoch ms>`, `livePublished` = false, `message` = `Đã lưu bài đăng mẫu cục bộ (kết nối lại Fanpage trong Cài đặt để đăng trực tiếp).` (`FPC:593-598`, `:620-622`). Chỉ `livePublished` mới chứng tỏ bài lên Facebook thật.
  - Bài lưu: `publishStatus` = `"PUBLISHED"`, `publishError` = null, `publishedAt` = now (`FPC:601-613`).
- Trường của `post` (`toPostMap`, `FPC:927-966`, đúng thứ tự khoá): `id`, `channelId`, `fbPostId`, `postType`, `message` (null thành `""`), `mediaUrl` (có thể `null`), `permalinkUrl`, `likesCount`, `commentsCount`, `phoneCommentsCount`, `hiddenCommentsCount`, `sharesCount`, `viewsCount`, `reachCount`, `publishedAt`, `syncedAt`, `autoRuleEnabled`, `autoHidePhone`, `hideAllComments`, `ignoreComments`, `topic` (null thành `""`), `authorName` (rỗng thì tên kênh nếu có, ngược lại `""`), `customKeywordsCsv`, `customReplyTemplate` (null thành `""`), `customPrivateReplyTemplate` (null thành `""`), `linkedProductId` (null thành `""`), `publishStatus` (null thành `"PUBLISHED"`), `scheduledAt` (có thể `null`), `publishError` (có thể `null`).
  - `permalinkUrl` được chuẩn hoá (lời gọi ở `FPC:939-940`, thân hàm `FPC:425-436`): bắt đầu `http://` hoặc `https://` thì giữ; bắt đầu `/` thì thêm `https://www.facebook.com` phía trước; chuỗi khác khác rỗng thì thêm `https://www.facebook.com/`; rỗng thì dùng đường dự phòng `reel/<fbPostId>` (REEL) hoặc `<fbPostId>`. Vì bài hẹn giờ lưu `linkUrl` vào `permalinkUrl`, trường này của bài hẹn giờ là liên kết bài chữ (nếu có), không phải URL bài Facebook.
  - Với `toPostMap(p)` một tham số (publish, publish-now, comments): `phoneCommentsCount` và `hiddenCommentsCount` luôn 0, `authorName` là `""` nếu bài không có tác giả (`FPC:923-925`).
- Lỗi:
  - Facebook từ chối khi đăng ngay: `CON:880-893` ném `ChannelSendException` (`P/client/channel/ChannelSendException.java:4`, kế thừa `RuntimeException`, không phải `SystemException`). `GlobalExceptionHandler` không có handler riêng cho lớp này (các `@ExceptionHandler` ở `GlobalExceptionHandler.java:53-120`; cây tệp chỉ có `GlobalExceptionHandler.java` và `SystemException.java` trong `P/error/`), nên rơi vào `handleAny`: **HTTP 500**, `error` = `INTERNAL_ERROR`, `message` = `Hệ thống đang gặp sự cố tạm thời, vui lòng thử lại.` (`:115-120`). Lý do tiếng Việt từ Facebook (`CON:896-908`, ví dụ `Mã truy cập Fanpage hết hạn hoặc bị thu hồi, hãy kết nối lại.`) không tới trình khách. Giao dịch bị lăn lại nên không có bản ghi bài.
  - JSON thân sai: 400 `BAD_REQUEST` `Dữ liệu gửi lên không đúng định dạng.` (`GlobalExceptionHandler.java:80-83`).
  - Lỗi khác: 400, 402, 403, 404 theo mục 2, 4, 9.
- **Không chống trùng.** Gửi hai lần cùng chú thích, media, giờ sẽ tạo hai bài: nhánh hẹn giờ luôn `new FacebookPagePost` rồi `save` với `fbPostId` ngẫu nhiên (`FPC:526-538`), không tra bài cũ theo nội dung và không có khoá idempotency. Ràng buộc duy nhất là `uq_fb_page_posts_ch_fb (channel_id, fb_post_id)` (`backend/src/main/resources/db/migration/V49__facebook_posts_comments_and_contact_flags.sql:26`), mà id ngẫu nhiên không bao giờ đụng. VanPhongAI phải tự giữ sổ (cột `crm_post_id`, `content_hash` ở bảng quyết định phía trên). Sau khi POST mà mất kết nối, phải `GET` danh sách rồi dò theo `message` và `scheduledAt` trước khi gửi lại.

### 6. `GET /api/v1/channels/{channelId}/facebook-posts`

- Mã: `FPC:68-157`. Mọi vai gọi được (dùng `currentMember`, không `requireManager`), không kiểm gói.
- Tham số (`FPC:73-75`): `q` (mặc định rỗng), `status` (mặc định `all`), `limit` (mặc định 200).
  - `status` (sau `trim`, không phân biệt hoa thường; `FPC:106-112`): `scheduled` giữ bài có `publishStatus` là `SCHEDULED` **hoặc `FAILED`**; `published` giữ `PUBLISHED`; mọi giá trị khác (kể cả `all`, `failed`) giữ hết. Không có giá trị lọc riêng cho `FAILED`.
  - `q`: chuỗi con, không phân biệt hoa thường, trong `message`, `topic` hoặc `fbPostId` (`FPC:113-116`).
  - Phân trang: **không có `page`/`offset`/cursor.** Lấy `limit` bài đầu theo `publishedAt` giảm dần rồi `createdAt` giảm dần, `limit` bị kẹp vào [5, 500] (`Math.min(Math.max(limit, 5), 500)`, `FPC:93-94`). Lọc `status` và `q` làm **sau** khi cắt `limit` (`FPC:107-118`), nên bài ngoài 500 bài gần nhất không bao giờ thấy được. Bài hẹn giờ có `publishedAt` = giờ hẹn (`FPC:536`), nên bài hẹn xa đứng đầu danh sách.
- Thân (`FPC:147-156`): `channelId`, `channelName`, `hasLiveCredentials`, `scheduledCount` (chỉ đếm `SCHEDULED`, không gồm `FAILED`), `totalCount` (số bài lấy được trước khi lọc, tối đa `limit`), `summary` {`totalPosts`, `totalViews`, `totalReach`, `totalLikes`, `totalComments`, `totalShares`, `totalPhoneComments`}, `syncError` (chỉ có khi lần đồng bộ tự động đầu tiên lỗi), `posts` (mảng `toPostMap` đầy đủ như mục 5; ở đây `phoneCommentsCount` và `hiddenCommentsCount` có số thật).
- Tác dụng phụ (`FPC:80-91`): nếu kênh chưa có bài nào, `GET` tự đồng bộ từ Facebook (có token) hoặc **chèn bài và bình luận mẫu** (không token; `seedDemoPostsAndComments`, `FPC:839-901`). Bài mẫu có `fbPostId` dạng `<externalId>_photo_03` (`FPC:883`). Trình khách phải lọc, không coi chúng là bài thật của khách.
- `publishStatus` thấy trong mã: `SCHEDULED`, `PUBLISHED`, `FAILED` (`FPC:109-110`; `PUB:54`, `:79`, `:93`, `:101`); mặc định entity `"PUBLISHED"` (`FacebookPagePost.java:82`). Không thấy khai báo enum.

### 7. Các endpoint còn lại

Tất cả dưới `/api/v1/channels/{channelId}`. Lỗi theo mục 9.

- **`POST /facebook-posts/sync`** (`FPC:159-187`). Cần vai khác `SALE`; không kiểm gói; không có thân.
  - Kênh không token: 200 `{"ok":true,"mode":"demo","syncedPosts":<n>,"syncedComments":<n>,"message":"Đã đồng bộ dữ liệu bài viết mẫu."}`.
  - Kênh có token: 200 `{"ok":true,"mode":"live","syncedPosts":<n>,"syncedComments":<m>,"message":"Đã đồng bộ <n> bài viết và <m> bình luận từ Facebook."}`; đọc tối đa 150 bài (`FPC:179`).
  - Facebook lỗi: `ChannelSendException` rơi vào 500 như mục 5. Thân `performLiveSync` (từ `FPC:189`) chưa đọc kỹ; cách đồng bộ ghép bài hẹn giờ với bài thật vừa đăng: không thấy trong mã.
- **`DELETE /facebook-posts/{postId}`** (`FPC:567-581`). Cần vai khác `SALE`; không kiểm gói. Chỉ xoá dòng trong CRM, **không gọi Facebook** (`postRepository.delete`, `FPC:579`). Thành công 200 `{"ok":true,"id":"<postId>"}`. `postId` là khoá `id` của CRM, không phải `fbPostId`. Hai lỗi:
  - Bài không tồn tại hoặc thuộc kênh khác: 404 `NOT_FOUND` `Không tìm thấy bài viết.` (`FPC:1010-1013`).
  - Bài đã `PUBLISHED`: 400 `BAD_REQUEST` `Chỉ huỷ được bài đang hẹn lịch hoặc đăng lỗi.` (`FPC:576-578`).
- **`POST /facebook-posts/{postId}/publish-now`** (`FPC:551-565`). Cần vai khác `SALE` và tính năng gói. Không có thân.
  - Bài đã `PUBLISHED`: 200 `{"ok":true,"livePublished":<hasLiveCredentials>,"post":{...},"message":"Bài viết đã được đăng trước đó."}` (không có khoá `scheduled`).
  - Còn lại: `executeImmediatePublish(...)` với `message`, `mediaUrl`, `permalinkUrl` đã lưu (dùng `permalinkUrl` làm `linkUrl`, `title` = null; `FPC:564`), không ghép lại chú thích. Thân như nhánh đăng ngay ở mục 5 (có `scheduled`: false). Dòng cũ được cập nhật: `fbPostId` đổi từ `sched_...` sang id thật; `scheduledAt` **không** bị xoá (`FPC:601-613`); `publishError` về null.
  - Lỗi Facebook: 500 `INTERNAL_ERROR` như mục 5; bài giữ trạng thái cũ.
  - Không thấy khoá hay kiểm tranh chấp giữa `publish-now` và bộ hẹn giờ (mục 8) trên cùng một bài; có thể đăng hai lần nếu trùng lúc (suy ra từ mã, chưa chạy thử).
- **`GET /facebook-config`** (`CFG:52-59`). Mọi vai. Tạo bản ghi mặc định nếu chưa có (`CFG:209-217`). Thân (`CFG:226-257`, đúng thứ tự): `channelId`, `channelName`, `pageId`, `autoHidePhoneComments`, `autoHideAllComments`, `autoReplyCommentEnabled`, `commentReplyTemplates`, `autoPrivateReplyEnabled`, `privateReplyTemplate`, `triggerKeywordsCsv`, `autoCreateLeadFromComment`, `greetingText`, `iceBreakers`, `persistentMenu`, `capiEnabled`, `metaDatasetId`, `hasCapiToken`, `capiTestEventCode`, `capiSendLead`, `capiSendCheckout`, `capiSendPurchase`, `capiSendShipped`, `subscribedFields`, `recommendedFields`, `lastProfileSyncAt`, `hasPageToken`, `autoPublishEnabled`, `defaultHashtags`, `defaultPublishTime`, `postFooterText`, `recentCapiEvents`. Trình khách chỉ cần `autoPublishEnabled`, `defaultHashtags`, `defaultPublishTime`, `postFooterText`, `hasPageToken`.
- **`PUT /facebook-config`** (`CFG:61-115`). Cần vai khác `SALE`; **không** kiểm gói. Thân JSON tự do; chỉ khoá **có mặt** mới đổi (`containsKey`). Phản hồi 200 cùng thân với `GET`. Các khoá liên quan đăng bài (`CFG:101-104`):
  - `autoPublishEnabled`: `bool(v, giữ nguyên)`, chỉ nhận `Boolean` JSON thật; chuỗi `"true"` bị bỏ qua (`CFG:300-302`).
  - `defaultHashtags`, `postFooterText`: `str(v, "")` (`CFG:304-307`): `null` thành `""`; còn lại `String.valueOf(v).trim()`.
  - `defaultPublishTime`: `str(v, "19:30")`.
  - **Chuẩn hoá khi lưu: chỉ `trim()`** (cắt ký tự <= U+0020 hai đầu, gồm `\n`, `\r`, tab). **Không** thêm `#` trước thẻ, không đổi xuống dòng, không tách thẻ, không kiểm độ dài, không chuẩn hoá Unicode. Bên trong chuỗi giữ nguyên, gồm cả `\n` giữa các dòng.
  - Cột DB dài 500 ký tự cho `defaultHashtags` và `postFooterText` (`P/entity/channel/FacebookPageConfig.java:100`, `:106`). Kiểm độ dài trong mã: không thấy; vượt có thể lỗi DB (suy ra: `DataIntegrityViolationException` là 409 `CONFLICT`, `GlobalExceptionHandler.java:100-103`).
  - Mặc định bản ghi mới: `autoPublishEnabled` = true, `defaultHashtags` = `""`, `postFooterText` = `""`, `defaultPublishTime` = `"19:30"` (`FacebookPageConfig.java:97-107`). `defaultPublishTime` không thấy được dùng ở đường đăng/hẹn giờ trong các tệp đã đọc.
  - `pageAccessToken` (nếu có và không rỗng) ghi đè token Fanpage (`CFG:105-110`); trình khách không nên gửi.

### 8. `composeCaption`, nơi lưu và bộ hẹn giờ

Nguyên văn `FPC:1060-1075`:

```java
    private static String composeCaption(String caption, FacebookPageConfig cfg) {
        StringBuilder sb = new StringBuilder(caption == null ? "" : caption.trim());
        if (cfg != null) {
            String footer = cfg.getPostFooterText() == null ? "" : cfg.getPostFooterText().trim();
            if (!footer.isEmpty() && !sb.toString().contains(footer)) {
                if (!sb.isEmpty()) sb.append("\n\n");
                sb.append(footer);
            }
            String tags = cfg.getDefaultHashtags() == null ? "" : cfg.getDefaultHashtags().trim();
            if (!tags.isEmpty() && !sb.toString().contains(tags)) {
                if (!sb.isEmpty()) sb.append("\n");
                sb.append(tags);
            }
        }
        return sb.toString();
    }
```

- Thứ tự: chú thích (đã `trim`), rồi `"\n\n"` + chân bài, rồi `"\n"` + thẻ. Chân bài và thẻ chỉ ghép khi chuỗi hiện có **chưa chứa** (`contains`, phân biệt hoa thường, so từng mã điểm) toàn bộ chuỗi đó; kiểm "đã chứa" của thẻ chạy sau khi đã thêm chân bài. Không có cấu hình (`cfg == null`) thì không ghép gì (`FPC:521-522`).
- `String.trim()` của Java chỉ cắt ký tự có mã <= U+0020. Python `str.strip()` cắt cả khoảng trắng Unicode (ví dụ U+2003, U+3000; U+00A0 cũng bị `strip()` của Python cắt, còn `trim()` Java thì không). Muốn dự đoán chuỗi CRM lưu, dùng `s.strip(''.join(map(chr, range(0x21))))`. `caption` bị `trim` thêm ở `str(...)` (`FPC:1038`) và ở `CON:471`. Kiểm trống là `rawCaption.isBlank()` (`FPC:517`) trên chuỗi đã `trim`.
- Chuẩn hoá Unicode (NFC/NFKC): không thấy trong mã (tìm `Normalizer|NFC|NFKC` trên toàn bộ tệp đã chép: không có kết quả). Chuỗi tiếng Việt dựng sẵn hay tổ hợp đều đi qua nguyên vẹn; `contains` so từng mã điểm. Nếu VanPhongAI chuẩn hoá NFC, chân bài/thẻ trong CRM phải cùng dạng với chú thích, nếu không `contains` có thể bỏ sót và chân bài bị ghép hai lần. `\r\n` không bị đổi thành `\n`.
- Nơi lưu: chú thích đã ghép nằm ở cột `message` của `FacebookPagePost` (`post.setMessage(caption)`, `FPC:531` khi hẹn giờ, `FPC:606` khi đăng ngay; cột kiểu `text`, `FacebookPagePost.java:30`). Không ghép lại lúc đăng.
- Bộ hẹn giờ (`PUB`):
  - Chạy `@Scheduled(fixedDelay = 60_000L, initialDelay = 30_000L)` (`PUB:40`); lấy tối đa 20 bài `SCHEDULED` có `scheduledAt <= now`, cũ nhất trước (`PUB:43-44`). Độ trễ thực tế khoảng 0 đến 60 giây sau giờ hẹn.
  - Đăng bằng `facebookConnector.publishPageContent(channel, post.getPostType(), post.getMessage(), post.getMediaUrl(), post.getPermalinkUrl(), null)` (`PUB:67-68`).
  - Kênh bị tắt hoặc xoá: `FAILED`, `publishError` = `Kênh Fanpage đã bị tắt hoặc ngắt kết nối.` (`PUB:51-57`).
  - `autoPublishEnabled` = false: bỏ qua, bài **giữ nguyên `SCHEDULED`**, không đổi giờ (`PUB:59-62`).
  - Không token: ghi nhận "đăng mẫu", `PUBLISHED`, `fbPostId` = `<externalId>_sched_<epoch ms>` (`PUB:71-77`), không lên Facebook.
  - Thành công: `fbPostId` và `permalinkUrl` đổi thành giá trị thật, `PUBLISHED`, `publishedAt` = now, `publishError` = null (`PUB:66-83`). Trình khách nên khớp bằng `id`, không bằng `fbPostId`.
  - Thử lại (`PUB:31-32`, `:84-98`): `MAX_RETRIES = 3`, `BACKOFF_SECONDS = {120L, 300L, 900L}`. Lỗi được coi là tạm thời khi thông điệp chứa một trong `không kết nối`, `timeout`, `timed out`, `500`, `502`, `503`, `504`, `temporarily`, `rate limit`, `try again` (`PUB:117-119`) và **không** chứa `hết hạn`, `thu hồi`, `permission`, `thiếu quyền`, `oauth`, `190`, `403`, `400`, `invalid` (`PUB:112-116`); thông điệp rỗng được coi là tạm thời (`PUB:109`). Trong lúc thử lại: `publishStatus` vẫn `SCHEDULED`, `scheduledAt` **bị dời** thành now + 120/300/900 giây, `publishError` = `Lỗi tạm thời, tự thử lại lần <n>/3: <thông điệp>` (`PUB:93-95`). Quá 3 lần hoặc lỗi vĩnh viễn: `FAILED`, `publishError` = thông điệp lỗi (`PUB:99-103`). Đếm lần thử nằm trong bộ nhớ (`ConcurrentHashMap`, `PUB:38`), mất khi khởi động lại dịch vụ. Bài `FAILED` không tự thử lại; chỉ `publish-now` hoặc `DELETE` (mục 7) xử lý được.
  - Hệ quả cho trình khách: `scheduledAt` đọc lại có thể khác giá trị đã gửi khi có thử lại. Bài `SCHEDULED` mà `publishError` không rỗng nghĩa là đang chờ thử lại.

### 9. Định dạng lỗi

- Thân chuẩn (`P/common/dto/response/ErrorResponse.java:9-17`): `{"status":int,"error":string,"message":string,"fieldErrors":{...}?,"path":string,"timestamp":Instant,"requestId":string?}`. `fieldErrors` chỉ có khi không rỗng; `requestId` chỉ có khi không null.
- HTTP status theo loại ngoại lệ (`P/error/GlobalExceptionHandler.java`):

| Ngoại lệ | HTTP | `error` | `message` | Dòng |
|---|---|---|---|---|
| `SystemException` | `status` của nó | `code` của nó | thông điệp của nó | 53-56 |
| `MethodArgumentNotValidException` | 400 | `VALIDATION_ERROR` | thông báo của trường đầu tiên, hoặc `Dữ liệu gửi lên không hợp lệ.` | 58-64 |
| `ConstraintViolationException` | 400 | `VALIDATION_ERROR` | vi phạm đầu tiên | 66-73 |
| `MissingServletRequestParameterException` | 400 | `BAD_REQUEST` | `Thiếu tham số bắt buộc: <tên>.` | 75-78 |
| `HttpMessageNotReadableException`, `MethodArgumentTypeMismatchException` | 400 | `BAD_REQUEST` | `Dữ liệu gửi lên không đúng định dạng.` | 80-83 |
| `MaxUploadSizeExceededException` | 413 | `PAYLOAD_TOO_LARGE` | `Tệp tải lên vượt quá dung lượng cho phép.` | 85-88 |
| `AccessDeniedException` | 403 | `FORBIDDEN` | `Bạn không có quyền thực hiện thao tác này.` | 90-93 |
| `OptimisticLockingFailureException` | 409 | `CONFLICT` | `Dữ liệu vừa được người khác cập nhật, vui lòng tải lại rồi thử lại.` | 95-98 |
| `DataIntegrityViolationException` | 409 | `CONFLICT` | `Dữ liệu bị trùng hoặc vừa thay đổi, vui lòng thử lại.` | 100-103 |
| `HttpRequestMethodNotSupportedException` | 405 | `METHOD_NOT_ALLOWED` | `Phương thức không được hỗ trợ.` | 105-108 |
| `NoResourceFoundException` | 404 | `NOT_FOUND` | `Không tìm thấy tài nguyên yêu cầu.` | 110-113 |
| `Exception` (mọi lỗi còn lại, gồm `ChannelSendException`) | 500 | `INTERNAL_ERROR` | `Hệ thống đang gặp sự cố tạm thời, vui lòng thử lại.` | 115-120 |

- Các hàm dựng `SystemException` (`P/error/SystemException.java:28-63`): `badRequest` (400 `BAD_REQUEST`), `validation(field, msg)` (400 `VALIDATION_ERROR`, `fieldErrors` = `{field: msg}`), `unauthorized` (401 `UNAUTHORIZED`), `forbidden` (403 `FORBIDDEN`), `notFound` (404 `NOT_FOUND`), `conflict` (409 `CONFLICT`), `tooManyRequests` (429 `TOO_MANY_REQUESTS`), `planUpgradeRequired` (402 `PLAN_UPGRADE_REQUIRED`, `fieldErrors` = {`feature`, `requiredPlan`}).
- Lỗi sinh ra **trước** controller (bộ lọc bảo mật) dùng thân ngắn `{"status","error","message"}` không có `path`/`timestamp`: 401 `UNAUTHORIZED` (`SecurityConfig.java:53`), 403 `FORBIDDEN` (`SecurityConfig.java:54`), 403 Origin (`OriginGuardFilter.java:53`), 403 `REVIEWER_READ_ONLY` (`ReviewerReadOnlyFilter.java:57-58`). Trình khách chỉ nên dựa vào HTTP status, `error` và `message`; so khớp `message` chỉ với các chuỗi đã trích ở trên.

### 10. Giới hạn tốc độ

- Đăng nhập (`P/security/LoginRateLimiter.java:7`, `:11-12`, `:16-23`): tối đa **5 lần sai** trong **15 phút**, đếm riêng theo email (đã chuẩn hoá) và theo IP; vượt một trong hai là bị chặn. Phản hồi: HTTP 429, `error` = `TOO_MANY_REQUESTS`, `message` = `Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau 15 phút.` (`AuthServiceImpl.java:55`, `:121`; `SystemException.java:54-56`). Đăng nhập đúng thì xoá bộ đếm theo email (`AuthServiceImpl.java:144`), bộ đếm IP không xoá. Bước `/login/2fa` dùng cùng bộ đếm (`:169`, `:176`). Bộ đếm nằm trong bộ nhớ một tiến trình, mất khi khởi động lại (`P/security/RateBuckets.java:9`). IP lấy từ `ClientIp.resolve` (`AuthController.java:51`; thân hàm chưa đọc). Tài khoản reviewer được miễn (`AuthServiceImpl.java:121`, `:124`).
- Theo workspace và người dùng (`P/security/WorkspaceRateLimiter.java:12-13`): tin nhắn tối đa 30 mỗi phút mỗi người (`checkMessageSend`, kèm trần theo workspace), tạo đơn 30 mỗi giờ mỗi người (`checkOrderCreate`). Khi vượt: 429 `TOO_MANY_REQUESTS`, `Bạn gửi tin quá nhanh, vui lòng chờ vài giây rồi thử lại.` hoặc `Bạn tạo đơn quá nhanh, vui lòng chờ ít phút rồi thử lại.` (`WorkspaceRateLimiter.java:25`, `:30`, `:37`). **Không áp dụng cho đăng bài**: `FacebookPostsController` không có `WorkspaceRateLimiter` trong các phụ thuộc (`FPC:58-66`). Giới hạn tốc độ riêng cho các endpoint đăng bài: không thấy trong mã (giới hạn Graph API do Facebook áp; `PUB:119` chỉ phân loại chuỗi lỗi `rate limit` là tạm thời).

### 11. URL production

Mã và tài liệu nêu **hai tên miền khác nhau**; không giá trị nào là chuẩn duy nhất:

- `infra/production/.env.example:11`: `APP_PUBLIC_URL=https://chat.all1.vn`; `:17`: `APP_ADMIN_PUBLIC_URL=https://admin.all1.vn`; `:40`: `APP_CORS_ALLOWED_ORIGINS=https://chat.all1.vn,https://admin.all1.vn`. `infra/production/docker-compose.yml:1`: chú thích `ALL1 Chat production (https://chat.all1.vn)`. Mặc định CORS trong `application.properties:18` cũng có `https://chat.all1.vn`.
- `docs/DEPLOY.md:1`: tiêu đề `Triển khai ALL1 CRM lên production (crm.all1.vn)`; `:70`: `APP_PUBLIC_URL=https://crm.all1.vn`, `APP_CORS_ALLOWED_ORIGINS=https://crm.all1.vn`; `:23`: `Site nginx crm.all1.vn hiện đang proxy sang ChatbotX`; `:81`: bản ghi A `crm.all1.vn` trỏ IP VPS. Nginx chuyển `/api/` sang backend cổng 4400 (`DEPLOY.md:9`); kiểm sống bằng `GET /api/v1/health` (`DEPLOY.md:112`; `ApiRoutes.java:9`).
- Mã không có "URL máy chủ API" riêng: gốc API là gốc `APP_PUBLIC_URL` cộng `/api/v1/...`. Cả hai là tên miền thật chứ không phải chỗ giữ chỗ, nhưng **mâu thuẫn**; coi là chưa xác nhận. Người cài đặt hỏi chủ CRM đúng gốc rồi ghi vào cấu hình VanPhongAI (không đoán).

### Điểm cần lưu ý cho trình khách VanPhongAI

- JWT chỉ có trong `Set-Cookie` `all1crm_session`, không có trong thân; gửi lại bằng cookie hoặc `Authorization: Bearer`. Sống 12 giờ, không thấy endpoint làm mới: gặp 401 thì đăng nhập lại.
- 2FA chặn đăng nhập máy: tài khoản bật TOTP nhận `{"twoFactorRequired":true,"pendingToken":...}` và không có cookie. Tài khoản máy phải tắt 2FA, và workspace không được bật `requireTwoFactor` (nếu bật: 403 `TWO_FACTOR_REQUIRED`).
- Turnstile có thể đang bật ở production (không thấy trong `.env.example`); nếu bật, đăng nhập bằng máy không có `turnstileToken` hợp lệ sẽ bị 403 `TURNSTILE_FAILED`. Phải kiểm trước khi cài.
- Không có header chọn workspace: workspace là thành viên đầu tiên của tài khoản, nên tài khoản máy chỉ thuộc đúng một doanh nghiệp.
- `storage: "local"` trả `url` tương đối `/api/v1/media/<id>`, cần đăng nhập, Facebook không tải được: coi là lỗi, chỉ chấp nhận `storage: "r2"` với URL `https://`.
- Loại tệp `/media` do byte đầu quyết định; mọi tệp có `ftyp` (kể cả HEIC/AVIF) bị coi là `video/mp4`. Ảnh <= 15 MB và video <= 100 MB (quá thì 400); trên 105 MB là 413.
- Quy tắc 15 giây: `scheduledAt` thiếu, ở quá khứ hoặc <= now+15 s thì **đăng ngay** chứ không hẹn lịch; `scheduledAt` không có offset bị 400.
- Kênh không có token vẫn trả 200 với `livePublished: false` và bài "mẫu" (`fbPostId` chứa `_demo_` hoặc `_sched_`); `GET` danh sách còn tự chèn bài/bình luận mẫu khi kênh trống. Phải kiểm `hasLiveCredentials` và `livePublished`.
- Không chống trùng: mỗi `POST /publish` tạo thêm một bài (id ngẫu nhiên). VanPhongAI tự giữ sổ; sau khi mất kết nối thì `GET` rồi dò theo `message` + `scheduledAt` trước khi gửi lại.
- Lỗi Facebook khi đăng ngay biến thành 500 `INTERNAL_ERROR` chung chung, lý do thật không tới trình khách. Lỗi của bài hẹn giờ đọc ở `publishError` khi `publishStatus` = `FAILED`.
- `REEL`/`VIDEO` thiếu `mediaUrl` chỉ bị từ chối lúc đăng thật, không phải lúc hẹn lịch: trình khách tự kiểm. `postType` lạ không bị từ chối mà thành bài chữ. `title` mất ở bài hẹn giờ.
- Chú thích lưu là bản đã ghép: `trim()` Java (<= U+0020) khác `strip()` Python; chân bài ghép sau `\n\n`, thẻ sau `\n`, và bỏ qua nếu chuỗi đã chứa nguyên văn; không có chuẩn hoá NFC ở đâu.
- Sau khi bài lên, `fbPostId` đổi từ `sched_...` sang id thật: khớp bằng `id`. Thử lại tạm thời dời `scheduledAt` (+2, +5, +15 phút, tối đa 3 lần); `autoPublishEnabled = false` giữ bài ở `SCHEDULED` vô thời hạn.
- `GET` danh sách chỉ có `limit` (5-500), không phân trang; lọc `status`/`q` làm sau khi cắt, và `status=scheduled` gồm cả `FAILED`.
- Hai tên miền production mâu thuẫn (`chat.all1.vn` và `crm.all1.vn`); chưa xác nhận.
