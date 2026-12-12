# 27. Thiết kế: Fanpage tự chạy, chủ shop chỉ cần duyệt

Trạng thái: chủ dự án chốt ngày 2026-12-08, chưa làm. Bản nghiên cứu gốc và ghi chú từng hướng ở
`C:\Code\reports\Thiết kế VanPhongAI tự động Fanpage.md` và `C:\Code\research_notes\Thiết kế VanPhongAI tự động Fanpage\`
(ngoài repo, trên VPS).

## Ý định đã chốt (phỏng vấn chủ dự án, 2026-12-08)

- **Kết quả:** Fanpage của shop có bài đều (video dọc làm bằng ALL1 WorkFlow, cộng bài ảnh và chữ) mà chủ không phải làm; AI tự theo dõi tăng trưởng Fanpage để chọn đúng nội dung đăng tiếp.
- **Người dùng:** chủ shop không biết công nghệ; chủ dự án là người đến cài đặt và hướng dẫn.
- **Vì sao bây giờ:** văn phòng AI hiện khó dùng, chưa đúng mục đích (lệnh, phiếu, đoạn chat, hộp hỏi); sắp cài cho khách đầu.
- **Thành công:** một trang chính đơn giản trên điện thoại (Tuần này, Kết quả, Nhắn AI); tuần đầu duyệt từng bài, AI lên cấp thì duyệt theo tuần rồi tự động hơn; nội dung đưa cho chủ khách quan, dễ đọc, dễ hiểu, dễ xem; các trang chi tiết hiện có vẫn mở được.
- **Giới hạn:** đăng và đọc số liệu qua Claude in Chrome trên máy của khách (Windows VPS); người cài đặt cài một lần tại chỗ; tín dụng Google Flow có trần do chủ đặt.
- **Ngoài phạm vi:** TikTok, Zalo, Instagram, YouTube; tự trả lời bình luận, tin nhắn; quảng cáo; viết lại lõi VanPhongAI.

## Mười hai quyết định: chủ dự án chọn theo khuyến nghị (2026-12-08)

| # | Quyết định đã chốt |
|---|---|
| 1 | Đăng bằng lịch hẹn giờ của Facebook (Meta Business Suite), hai đợt mỗi tuần |
| 2 | Chủ không duyệt thì không đăng |
| 3 | Sửa luật chung mục 8: một mã duyệt cho cả lô, kèm mã băm từng bài |
| 4 | Có Mức 3 (tự đăng bài xanh), làm sau tuần 6, bằng lời duyệt thường trực theo từng loại xanh, chủ thu hồi được |
| 5 | Đổi "mỗi lượt Flow một lời duyệt" thành trần tín dụng theo tuần, duyệt cùng lô |
| 6 | Giọng đọc bản đăng: FPT.AI; edge-tts chỉ cho bản nháp |
| 7 | Báo tin: Telegram ngay; Zalo OA khi có OA xác thực |
| 8 | Video không tải được qua Chrome: "Gửi bài để tôi tự đăng" ngay; đường API Meta ở giai đoạn 3 (sớm hơn nếu giai đoạn 0 thất bại) |
| 9 | Facebook trên VPS bị đăng xuất hay bắt xác minh: người cài đặt chuẩn bị ứng dụng điều khiển từ xa trên điện thoại chủ shop kèm hướng dẫn có hình (hoặc cài trên máy tại cửa hàng); chỉ chủ shop nhập mật khẩu |
| 10 | Người cài đặt đọc trước lô của hai tuần đầu với khách đầu |
| 11 | Gỡ ba skill TTA ở mức máy; giai đoạn 0 thử trên Trang phụ của dự án |
| 12 | Nhờ luật sư xem bộ "những điều không được nói" và quy định khuyến mại trước khách thứ ba; tới lúc đó mọi bài có giá đều đỏ |

---

## Bản thiết kế

Không cần viết lõi mới để chủ shop không biết code vẫn vận hành được VanPhongAI. Chỉ cần đặt lên trên lõi một lớp mỏng gồm bốn phần.

1. **Một trang điện thoại ba thẻ** (Tuần này, Kết quả, Nhắn AI) thay cho cổng điều hành hiện tại.
2. **Một vòng tuần tự chạy**, do lịch Windows đánh thức Trực ban: đo mỗi sáng, lập kế hoạch thứ Sáu, sản xuất mỗi sáng, gửi lô chiều Chủ nhật.
3. **Một vai đăng bài** dùng Claude in Chrome để xếp lịch hẹn giờ trong Meta Business Suite hai đợt mỗi tuần, rồi để chính Meta đăng đúng giờ.
4. **Một sổ duyệt chia theo loại bài.** Mười loại bài "đỏ" (giá, khuyến mãi, sức khoẻ, "nhất", so sánh, người thật, người giống thật do AI tạo, trẻ em…) luôn cần chủ shop bấm duyệt, theo luật Việt Nam 2026.

Lý do phải đổi là bằng chứng tận mắt. Ngày 08/12, đi qua văn phòng all1 trên khung điện thoại:

- không trang nào có một con số về Fanpage;
- có ít nhất ba chỗ duyệt báo khác nhau;
- để ra một video, AI đã bảo chủ dự án chạy lệnh, chép phông chữ, sửa tệp hồ sơ vai và khởi động lại Claude Desktop.

Về kỹ thuật, điểm mấu chốt là dùng lịch hẹn giờ của Meta. Chrome chỉ phải chạy vài phút mỗi đợt. Nếu VPS khởi động lại hay tiện ích rớt kết nối lúc 7 giờ tối, bài vẫn lên đúng giờ. Nhịp thao tác thưa cũng làm giảm dấu hiệu "tự động" mà điều khoản Meta cấm.

Về video:

- **Xương sống là ảnh thật của shop, dựng bằng FFmpeg.** Đường này đã chạy thật: file dưới 9,5 MB, khoảng 40 giây máy cho mỗi video.
- **Google Flow chỉ làm cảnh mở đầu**, với gói Google AI Plus 122.000đ/tháng.
- Lý do không dựa nhiều vào Flow: hai mô hình Veo 3.1 Fast và Quality đã bị rút ngày 05/12/2026, và giọng Việt của Flow chưa được Google đánh giá.

Rủi ro lớn nhất nằm ở hạ tầng chứ không ở chữ AI viết:

- tải tệp qua Chrome bị giới hạn 10 MB và đã hỏng nhiều lần trên Windows;
- Claude Desktop có lỗi bỏ lượt chạy mà không báo gì;
- tiện ích Chrome mất đăng nhập mỗi khi Chrome khởi động lại;
- Meta có thể khoá tài khoản vì truy cập tự động.

Vì vậy cần ba thứ: một "người gác" kiểm kết quả của từng bước, một đường "gửi bài để tôi tự đăng", và đường API Meta chuẩn bị sẵn.

**Bản giao khách đầu (12–19/12)** chỉ nên gồm: Mức 1 (duyệt từng bài), một chỗ duyệt duy nhất, đường FFmpeg, Telegram, và sổ duyệt có chốt chặn. Mọi việc cài đặt nằm trong tay người cài đặt. Duyệt theo tuần, học từ số liệu và chạy thật Google Flow để sang tuần 2–6 của khách.

## Văn phòng hiện tại nói tiếng của người xây hệ thống, chủ shop cần ba thẻ và một đèn

Ngày 08/12/2026, văn phòng thật của all1 (bản 5.1.10) được mở ở khung điện thoại 375×812 và đi qua như một chủ shop ([văn phòng all1, quan sát trực tiếp](http://127.0.0.1:3100)). Kết luận rõ: **đây là bảng điều khiển của người xây hệ thống, chưa phải ứng dụng của chủ shop.** Trang Tổng quan có bốn ô số ("9 vai · 6 phòng ban · 64 nghiệp vụ", việc đang chạy, việc chờ quyết, doanh thu ngân hàng) nhưng **không có một con số nào về Fanpage**. Trang Báo cáo là sổ kế toán SePay và ROI. Thẻ vai hiện tên bộ não OPUS, SONNET, HAIKU kèm nấc "Lv.3".

**Có ít nhất ba chỗ duyệt, và chúng báo khác nhau.** Cột 4 của Kanban có ba thẻ với nút "Duyệt", đúng lúc trang "Cần duyệt" báo "Cần Bạn Quyết Định (0)". Ngoài ra còn khung trò chuyện và hộp hỏi trong Claude Desktop. Lịch sử "Trò chuyện với CEO" đầy mã máy. Có lúc CEO coi lời duyệt bấm trên web là không hợp lệ và bắt duyệt lại trong Desktop ([văn phòng all1, lịch sử trò chuyện với CEO](http://127.0.0.1:3100)).

Nặng nhất là các việc kỹ thuật AI nhờ chủ dự án làm trong hai ngày 07–08/12 để ra được một video:

- bấm chạy lại lệnh tải logo, rồi chép tệp phông Be Vietnam Pro vào thư mục, đặt tên theo quy ước;
- tự cài skill và MCP mới;
- mở tệp hồ sơ vai xoá dòng 79–90, hoặc đổi chế độ quyền;
- thoát hẳn Claude Desktop để kết nối mới có hiệu lực.

Ngay cả thẻ ghép Telegram cũng bảo chủ nhắn BotFather lấy mã, rồi mở PowerShell chạy script ([văn phòng all1](http://127.0.0.1:3100)). Một chủ shop không làm nổi những việc này, và cũng không nên phải làm. **Mọi việc cài đặt phải chuyển về danh sách của người cài đặt hoặc vào bản cập nhật, không bao giờ hỏi chủ shop.**

Thị trường cho thấy hình mẫu nên theo:

- **Lịch làm trung tâm thì bị chê.** Các công cụ lấy lịch tuần/tháng làm trung tâm (Planner của Meta Business Suite, Hootsuite) bị chê nhiều nhất vì phức tạp với nhóm nhỏ và người mới ([TrustRadius](https://www.trustradius.com/reviews/meta-business-suite-2025-04-02-07-21-01), [G2](https://www.g2.com/products/hootsuite/reviews?page=2)).
- **Mẫu hợp với chủ shop là "mỗi tuần một lô bài, đưa tận tay, duyệt một lần".** Metricool cho duyệt cả tuần qua một đường link không cần đăng nhập; link hết hạn sau 72 giờ thì tự gửi lại ([Metricool](https://metricool.com/social-media-approval-tool/)). Blaze giao lô bài vào sáng thứ Hai và coi việc duyệt là tuỳ chọn ([Blaze Help](https://help.blaze.ai/en/articles/9535151-getting-started-with-blaze)).
- **Bài phải mang chi tiết riêng của shop.** Công cụ AI tự lái bị chê là nội dung chung chung ([G2: Predis.ai](https://www.g2.com/products/predis-ai/reviews)). Thẻ duyệt cũng phải cho chủ shop thấy rõ những chi tiết riêng đó.
- **Ở Việt Nam còn một chỗ trống.** Công cụ Việt mạnh ở hộp thư, bình luận và đơn hàng; Sapo dùng AI để trả lời bình luận chứ không để viết bài ([Sapo](https://www.sapo.vn/cap-nhat-tinh-nang/phan-hoi-binh-luan-facebook-tu-dong-bang-AI)). Chưa sản phẩm nào gộp đủ ba thứ: AI đề xuất kế hoạch tuần, thẻ duyệt bằng tiếng Việt, và kết quả nói bằng lời. VanPhongAI có thể chiếm đúng chỗ đó.

**Bắt duyệt nhiều thì người ta duyệt cho qua.** Anthropic ghi nhận người dùng Claude Code bấm đồng ý **93% hộp xin quyền** và gọi đó là "mệt vì duyệt" ([Anthropic Engineering](https://www.anthropic.com/engineering/claude-code-auto-mode)). GitLab viết rằng một chốt kiểm không bao giờ thực sự được dùng còn tệ hơn không có ([GitLab](https://about.gitlab.com/ai-native-playbook/topics/working-with-agents/earn-autonomy-with-evidence/)). Bắt người duyệt chậm lại thì giảm duyệt mù, nhưng họ không thích ([Buçinca và cộng sự 2021](https://arxiv.org/abs/2102.09692)). Lời giải thích chỉ giúp khi nó làm việc kiểm tra rẻ đi ([Vasconcelos và cộng sự 2023](https://arxiv.org/abs/2212.06823)). Google cũng khuyên chỉ hỏi xác nhận rõ ràng ở những hành động khó đảo ngược ([Google Conversation Design](https://developers.google.com/assistant/conversation-design/confirmations)). Từ đó rút ra cách thiết kế duyệt:

- duyệt ít lần hơn, nhưng mỗi lần đúng chỗ;
- tô sẵn những chữ rủi ro (giá, %, "nhất", "chữa");
- đặt nguồn của từng con số ngay cạnh con số;
- chỉ bắt bấm kỹ với bài có rủi ro.

**Trang phải dễ đọc với người đọc kém và người lớn tuổi.**

- Một cột, ý chính đặt trên cùng, câu ngắn. Khi một trang được viết lại theo cách này, tỉ lệ người đọc kém làm xong việc tăng **từ 46% lên 82%** ([NN/g](https://www.nngroup.com/articles/writing-for-lower-literacy-users/)).
- Biểu đồ nên là cột ngang đã xếp theo thứ tự, hoặc bảng. Biểu đồ tròn và dạng đồng hồ là khó đọc nhất ([NN/g](https://www.nngroup.com/articles/dashboards-preattentive/)). Người lớn tuổi hiểu bảng số tốt nhất ([UvA](https://dare.uva.nl/id/e8a392c1-b2d6-41bc-bb98-619a32e36f05)).
- Nút bấm tối thiểu 44 pt theo Apple, hoặc 48 dp theo Material ([Apple](https://developer.apple.com/design/tips), [Siteimprove](https://www.siteimprove.com/blog/motor-impairments-and-mobile-ui-the-touch-target-problem)).

Hai con số nữa cũng định hướng thiết kế. Zalo có khoảng 79 triệu người dùng mỗi tháng ([Tuoi Tre News](https://news.tuoitre.vn/vietnams-80-million-user-messaging-giant-zalo-puts-spotlight-on-parent-vngs-business-103251229150347905.htm)), trong đó khoảng 14 triệu người nhắn tin bằng giọng nói ([CafeF](https://cafef.vn/14-trieu-nguoi-viet-nhan-tin-zalo-theo-cach-nay-188261103191718802.chn)). Chỉ **3,75%** cửa hàng và hộ kinh doanh đã dùng giải pháp số ([Sapo](https://www.sapo.vn/bao-chi-noi-ve-sapo/Phat-trien-kinh-te-so-Gop-phan-nang-cao-nang-suat-lao-dong-a2676.html)). Vì vậy, người cài đặt kèm cặp tại chỗ là điều kiện bắt buộc, không phải dịch vụ cộng thêm.

**Một chi tiết nhỏ nhưng quyết định lòng tin: chọn con số nào để hiện to.** Meta đặt "Lượt xem" làm con số đứng đầu, nhưng Lượt xem đếm cả những lần một người xem lại ([Meta for Creators](https://creators.facebook.com/blog/introducing-views-to-simplify-content)). Nếu trang Kết quả chỉ hiện Lượt xem, chủ shop sẽ thấy con số đẹp hơn số người thật. Nếu dùng tên khác với Meta, chủ shop sẽ nghi ngờ khi đối chiếu với app Facebook. Cách dung hoà: hiện to **số người xem (mỗi người chỉ đếm một lần)**, hiện nhỏ Lượt xem bên cạnh. Cả hai đều dùng đúng tên Meta đang dùng, kèm một dòng giải thích hai số khác nhau ở đâu.

Mã nguồn đã có gần đủ mảnh ghép:

- khung trò chuyện với CEO, hỏi tin mới mỗi 4 giây ([ceoChatApi.ts](C:/Code/VanPhongAI/pixel-office/webview-ui/src/portal-v2/components/ceo-chat/ceoChatApi.ts));
- thẻ câu hỏi có ngăn tệp, phát được hình và video ngay trong thẻ ([DecisionResolverCard.tsx](C:/Code/VanPhongAI/pixel-office/webview-ui/src/portal-v2/components/decisions/DecisionResolverCard.tsx), [FileShelf.tsx](C:/Code/VanPhongAI/pixel-office/webview-ui/src/portal-v2/components/files/FileShelf.tsx));
- thanh tab dưới cho điện thoại ([MobileBottomNav.tsx](C:/Code/VanPhongAI/pixel-office/webview-ui/src/portal-v2/components/layout/MobileBottomNav.tsx)).

Còn thiếu năm thứ:

1. Trang "Tuần này" có bản xem trước từng bài.
2. Trang "Kết quả".
3. Thẻ duyệt Làn Đỏ có hình. Hiện thẻ này chỉ có chữ ([RedLaneApprovalCard.tsx](C:/Code/VanPhongAI/pixel-office/webview-ui/src/portal-v2/components/decisions/RedLaneApprovalCard.tsx)).
4. Đường link mở thẳng tới từng trang. Hiện trang đang chọn chỉ nằm trong bộ nhớ của web, không có trên địa chỉ trang ([App.tsx](C:/Code/VanPhongAI/pixel-office/webview-ui/src/App.tsx)).
5. Thông báo đẩy và đường vào từ điện thoại. Kênh đẩy duy nhất hiện là bot Telegram ([owner_telegram.py](C:/Code/VanPhongAI/src/ai_office/owner_telegram.py)). Đường hầm để mở web từ điện thoại đã có script nhưng chưa bật ([docs/21](C:/Code/VanPhongAI/docs/21-thiet-ke-tu-dong-hoa-web-dieu-khien-claude-desktop.md)).

## Meta tự đăng bài đã hẹn giờ, nên Chrome chỉ cần chạy vài phút mỗi đợt

**Claude in Chrome làm được việc.** Nó chạy với các gói Claude trả phí và dùng chính phiên đăng nhập Facebook trong một cửa sổ Chrome thật ([Claude Help](https://support.claude.com/en/articles/12012173-get-started-with-claude-in-chrome)). VanPhongAI cũng đã dùng nó để đọc Fanpage all1vn, với 39 lần gọi công cụ Chrome trong một phiếu ([docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)).

**Nhưng có ba giới hạn quyết định cách thiết kế:**

1. **Mỗi lần tải lên tối đa 10 MB** ([Claude Code docs](https://code.claude.com/docs/en/chrome)), trong khi video dọc 30–60 giây dễ vượt mức này.
2. **Công cụ tải tệp hỏng đi hỏng lại suốt năm 2026**, nặng nhất ở các phiên chạy theo lịch trên Windows. Lỗi #84880 làm việc tải tệp bị từ chối từ khoảng 05/08/2026. Đến 19/09 có người dùng báo đã chạy lại, rồi lỗi bị đóng vì "quá cũ", chứ không phải vì đã sửa xong ([GitHub #84880](https://github.com/anthropics/claude-code/issues/84880)).
3. **Gặp trang đăng nhập hay CAPTCHA, nó dừng lại và chờ người làm thay** ([Claude Code docs](https://code.claude.com/docs/en/chrome)).

Vì vậy, thiết kế nào bắt AI tự tải video lên đúng 7 giờ tối mỗi ngày sẽ hỏng thường xuyên.

**Lời giải có sẵn trong Meta Business Suite.** Cả luồng tạo bài viết lẫn luồng tạo thước phim đều có bước hẹn giờ. Bài đã hẹn hiện trong mục Nội dung > Bài viết & thước phim > Đã lên lịch ([Meta Help: lên lịch bài](https://www.facebook.com/business/help/2223502627919449), [Meta Help: thước phim](https://www.facebook.com/business/help/794942355314453)). Khi bài đã nằm trong lịch của Meta, **Meta tự đăng đúng giờ, kể cả khi VPS đang khởi động lại**. AI chỉ cần một phiên Chrome ngắn sau khi chủ shop duyệt: xếp bài vào lịch, rồi đọc lại danh sách "Đã lên lịch" để chắc chắn.

Docs/26 của dự án đã đặt đúng câu hỏi "hẹn giờ bằng lịch của Facebook hay đăng ngay khi duyệt", nhưng chưa có câu trả lời ([docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)). Bằng chứng nghiêng hẳn về hẹn giờ. Hai chi tiết nên chốt kèm:

- **Chỉ hẹn trước trong vòng 7 ngày.** Các nguồn không thống nhất được Meta cho hẹn trước bao lâu (29, 30 hay 75 ngày) ([SocialBee](https://socialbee.com/blog/meta-planner-30-day-post-scheduling-restriction/)), nên chọn mức an toàn.
- **Dựng video đúng chuẩn khắt khe nhất của Meta cho thước phim:** MP4, khung dọc 9:16, 1080×1920, dài 3–90 giây ([Meta for Developers](https://developers.facebook.com/docs/video-api/guides/reels-publishing)). Như vậy AI bỏ qua được bước cắt và đổi tỉ lệ trong trình soạn của Facebook, vốn là chỗ thao tác dễ hỏng nhất.

**Phần khó nói nhất là điều khoản của Meta.** Điều khoản Facebook cấm truy cập hoặc thu thập dữ liệu "bằng phương tiện tự động" khi chưa được phép, và Meta có quyền khoá tạm hoặc vô hiệu hoá tài khoản ([Meta Terms](https://www.facebook.com/terms/)). Bộ điều khoản riêng về thu thập dữ liệu tự động còn đòi Meta cho phép bằng văn bản ([Meta Automated Data Collection Terms](https://www.facebook.com/apps/site_scraping_tos_terms.php)). Nói thẳng: để AI điều khiển giao diện Facebook, kể cả trên Trang của chính mình, **không phải cách Meta cho phép**. API là đường chính thức duy nhất.

Một ca có thật tháng 09/2026 cho thấy cách Meta phát hiện. Một tác tử AI điều khiển Chrome thật trên Marketplace nhận cảnh báo "nghi hành vi tự động". Tác giả cho rằng nguyên nhân không phải dấu vết trình duyệt, mà là:

- nhịp thao tác đều tăm tắp;
- khối lượng thao tác nhiều;
- vẫn tiếp tục chạy sau khi đã nhận cảnh báo.

Cách họ sửa: giãn cách ngẫu nhiên giữa các thao tác, gõ chữ như người, và tự khoá mọi hoạt động 6, rồi 24, rồi 72 giờ khi thấy cảnh báo ([GitHub: sellee PR #79](https://github.com/carousell/sellee/pull/79)). Một shop đăng 5–7 bài mỗi tuần, xếp lịch hai đợt và đọc số nhẹ mỗi ngày thì rủi ro thấp, nhưng không bằng không. Cái giá nếu xảy ra lại rất đắt: mất Trang, hoặc mất tài khoản cá nhân của chủ shop. Vì vậy phải nói rõ rủi ro này với chủ shop, bằng văn bản, ngay lúc cài.

**Đọc số qua giao diện là cần thiết về kỹ thuật, không chỉ vì chủ đã chọn.**

- API số liệu Trang **chỉ trả dữ liệu cho Trang có từ 100 lượt thích trở lên**, và nhiều chỉ số trên API đã bị bỏ từ ngày 15/06/2026 ([Graph API: Insights](https://developers.facebook.com/docs/graph-api/reference/insights)). Một Trang mới gần như không đọc được gì qua API.
- Trong Business Suite, mỗi thước phim có đủ số cần dùng: người tiếp cận, lượt xem, thời gian xem, thời gian xem trung bình, cảm xúc, bình luận, chia sẻ, lượt lưu ([Meta Help: Reels insights](https://www.facebook.com/business/help/549418100178088)).
- **Tên chỉ số đang thay đổi.** Lượt xem đã thay lượt hiển thị từ năm 2025. Các nguồn bên ngoài nói "Người tiếp cận" đang được thay bằng "Người xem" trong năm 2026, nhưng mốc ngày mỗi nguồn nói một khác ([personaxpand](https://personaxpand.com/blog/facebook-page-insights), [connectwaqas](https://connectwaqas.com/2026/10/20/facebook-reach-replaced-by-viewers/)).

Vì vậy thiết kế chọn cách đọc như sau:

- lưu nguyên tên chỉ số và ngày đọc, phòng khi Meta đổi tên;
- đọc mỗi bài ở hai thời điểm cố định: 72 giờ và 7 ngày sau khi đăng;
- không dùng nút xuất CSV, vì tải tệp về là hành động Claude in Chrome luôn bắt xác nhận ([Claude Help](https://support.claude.com/en/articles/12902428-use-claude-in-chrome-safely)).

**Đường API là bảo hiểm, nên chuẩn bị sẵn chứ không đợi hỏng mới làm.** Một ứng dụng Meta loại Business, ở mức quyền Standard Access, dùng được ngay cho chính chủ Trang mà không cần Meta duyệt ứng dụng, miễn là chủ Trang có vai trò trong ứng dụng đó ([Meta for Developers: Access levels](https://developers.facebook.com/docs/graph-api/overview/access-levels)). API thước phim cho hẹn giờ trước từ 10 phút đến 29 ngày, tối đa 30 thước phim mỗi 24 giờ ([Meta for Developers](https://developers.facebook.com/docs/video-api/guides/reels-publishing)).

Có bốn tình huống phải chuyển sang API:

1. Video không tải lên được qua Chrome.
2. Một bước trên giao diện Facebook hỏng nhiều lần liền.
3. Facebook hiện bất kỳ cảnh báo tự động hay checkpoint nào.
4. Claude in Chrome bị chặn trên Facebook do chính sách của Anthropic. Rủi ro này có thật: tiện ích đã bất ngờ chặn toàn bộ amazon.com từ ngày 05/12/2026 ([GitHub #114233](https://github.com/anthropics/claude-code/issues/114233)).

## Luật 2026 khoá cứng mười loại bài, các loại còn lại lên mức tự chủ bằng số liệu

**Các khung nghiên cứu mới về mức tự chủ của AI cùng đi đến một kết luận: mức tự chủ là lựa chọn thiết kế, không phải thước đo AI giỏi đến đâu.**

- Thang của Feng, McDonald và Zhang (2025) xếp mức theo vai trò của con người, từ "người điều khiển" tới "người quan sát". Ở mức "người duyệt", nhóm tác giả cảnh báo chính hiện tượng duyệt cho qua ([arXiv 2506.12469](https://arxiv.org/html/2506.12469v2)).
- GitLab đặt mức tự chủ riêng cho từng bước trong cùng một quy trình, và chỉ nâng mức khi có số liệu chứng minh ([GitLab](https://about.gitlab.com/ai-native-playbook/topics/working-with-agents/earn-autonomy-with-evidence/)).
- Mô hình "người học việc số" (Weber và Taneja, 06/2026) lấy **tỉ lệ bài phải sửa** làm thước đo chính. Muốn lên mức, AI phải giữ thành tích tốt qua nhiều đợt liên tiếp, kèm một lời cho phép có ghi lại của người phụ trách. Hạ mức thì tự động và ngay lập tức. Hai ngưỡng lên và xuống đặt lệch nhau để một bài viết dở không làm mức nhảy qua lại ([arXiv 2606.04321](https://arxiv.org/html/2606.04321)).

Số liệu của Anthropic cho thấy duyệt từng việc mãi mãi không phải đích đến ([Anthropic](https://www.anthropic.com/research/measuring-agent-autonomy)). Nhưng số liệu đó đến từ việc sửa mã nguồn, nơi phần lớn thao tác đảo ngược được. Bài đăng công khai thì khác: người ta thấy ngay, chụp lại được, nên gần như không rút lại được. Vì vậy cổng duyệt của con người cho bài đăng phải giữ lâu hơn.

**Luật Việt Nam biến một số loại bài thành vùng đỏ vĩnh viễn, dù AI có thành tích tốt đến đâu.**

- **Luật Quảng cáo, Điều 8**, cấm:
  - dùng hình ảnh, lời nói của người khác khi chưa được đồng ý;
  - quảng cáo sai về giá, chất lượng, công dụng, bảo hành;
  - so sánh trực tiếp với hàng của người khác;
  - dùng các từ "nhất", "duy nhất", "tốt nhất", "số một" mà không có tài liệu chứng minh;
  - nội dung có hại cho trẻ em ([Luật 16/2012/QH13, Điều 8](https://hethongphapluat.com/law-no-16-2012-qh13-ofjune-21-2012-on-advertising/dieu-8)).
- **Luật Quảng cáo sửa đổi 75/2025/QH15** (hiệu lực từ 01/01/2026) buộc người dùng mạng xã hội khi làm quảng cáo phải đánh dấu rõ nội dung quảng cáo. Luật này cũng quy trách nhiệm cho người có ảnh hưởng (KOL, KOC) ([LuatVietnam](https://luatvietnam.vn/linh-vuc-khac/diem-moi-cua-luat-quang-cao-sua-doi-2025-883-102813-article.html)).
- **Luật Trí tuệ nhân tạo 134/2025/QH15** (hiệu lực từ 01/03/2026) buộc bên dùng AI trong kinh doanh phải thông báo rõ khi công bố nội dung do AI tạo, nếu nội dung đó có thể gây nhầm về sự thật ([hethongphapluat](https://hethongphapluat.com/law-no-134-2025-qh15-dated-december-10-2025-on-artificial-intelligence.html)).
  - Theo một hãng luật, nghị định hướng dẫn (được nêu là 142/2026/NĐ-CP) yêu cầu gắn nhãn cho hình, video hoặc âm thanh do AI tạo mà mô phỏng người thật hay tái hiện sự kiện thật. Theo hãng này, chưa có mức phạt hành chính riêng ([Luật Long Phan](https://luatlongphan.vn/gan-nhan-noi-dung-ai)).
  - Một báo khác lại nêu mức phạt tới 2 tỷ đồng ([Vietcetera](https://vietcetera.com/amp/vn/luat-ai-co-hieu-luc-can-biet-gi-de-tranh-boc-hoi-2-ty)). Hai nguồn này chưa khớp nhau, và số hiệu nghị định cũng chưa được kiểm trên công báo.
- **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** có hiệu lực từ 01/01/2026 ([Cổng TTĐT Hà Tĩnh](https://hatinh.gov.vn/vi/bai-viet/luat-bao-ve-du-lieu-ca-nhan-chinh-thuc-co-hieu-luc-thi-hanh-tu-ngay-112026)).
- **Thực phẩm bảo vệ sức khoẻ** mà quảng cáo thiếu câu "Thực phẩm này không phải là thuốc và không có tác dụng thay thế thuốc chữa bệnh" thì bị coi là vi phạm ([Thư viện pháp luật](https://thuvienphapluat.vn/banan/tin-tuc/huong-dan-phan-biet-cac-dau-hieu-vi-pham-trong-quang-cao-theo-cong-van-790attp-sp-15186.html)).

Phía Meta cũng có quy định riêng. Meta yêu cầu tự gắn nhãn "Thông tin về AI" cho video chân thực và **cho cả giọng đọc AI nghe như thật trên thước phim** ([Meta Help](https://www.meta.com/help/artificial-intelligence/1783222608822690/)). Gần như mọi video có giọng đọc tự động của VanPhongAI đều rơi vào trường hợp này.

Còn hai chỗ trống chưa nghiên cứu: quy định về khuyến mại (đăng ký, mức giảm tối đa) và mức phạt cụ thể. Vì vậy mọi bài có giá hoặc khuyến mãi được xếp vào nhóm đỏ cho tới khi luật sư xem lại.

**Lõi hiện tại vướng hai chỗ với mục tiêu "duyệt theo tuần":**

1. Hành động "đăng bài công khai" (`publish_live_production`) nằm trong danh sách Làn Đỏ bị khoá cứng ở nấc Lv.3, nghĩa là luôn cần chủ duyệt ([office_ops.py](C:/Code/VanPhongAI/src/ai_office/office_ops.py)).
2. Luật chung mục 8 ghi "Bài mới thì phiếu mới", và lời duyệt phải trỏ đúng mã phiếu ([LUAT-CHUNG.md](C:/Code/VanPhongAI/templates/LUAT-CHUNG.md)).

Có thể duyệt theo tuần mà không phá chốt cứng này. Cách làm: **một mã duyệt cho cả lô**. Mã này liệt kê từng bài kèm "dấu vân tay" (mã băm) của tệp, chú thích và giờ đăng. Nếu một bài bị sửa sau khi duyệt, dấu vân tay không còn khớp, và bài đó tự quay về hàng duyệt riêng.

Vẫn còn một lỗ hổng: sổ `ops/DECISIONS.md` là tệp chữ mà đoạn chat AI có quyền sửa. Vì vậy cần sổ duyệt `owner_approvals` mà chỉ web và hook được ghi, cùng một hook chặn mọi thao tác "ghi" của Chrome khi chưa có lời duyệt còn hạn. Đây là thiết kế D2 trong docs/26 nhưng **chưa có dòng mã nào**: hook hiện chỉ xử lý câu hỏi, công cụ đội, lệnh và tác vụ con ([office_hook.py](C:/Code/VanPhongAI/src/ai_office/hooks/office_hook.py); [docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)).

## Ảnh thật dựng bằng FFmpeg gánh phần video, Google Flow chỉ làm điểm nhấn

**Google Flow vừa đổi bảng mô hình, và các khuôn hiện có của dự án đã lỗi thời.**

Ngày 05/12/2026, Google rút Veo 3.1 Fast, Veo 3.1 Quality và Omni Flash 1.1 khỏi Flow. Trong Flow giờ chỉ còn hai mô hình video ([Google Flow Help](https://support.google.com/flow/answer/16526234), [inreels.ai](https://www.inreels.ai/blog/google-flow-veo-3-1-retirement)):

- **Omni Flash 1.2:** 3 tín dụng mỗi giây ở 720p, tức clip 8 giây tốn 24 tín dụng.
- **Veo 3.1 Lite:** 10 tín dụng mỗi clip 8 giây ở 720p.

Mỗi tài khoản có:

- **50 tín dụng mỗi ngày**, không để dành sang hôm sau;
- thêm 200 tín dụng mỗi tháng với gói AI Plus, hoặc 1.000 với gói AI Pro;
- với người không trả phí: có thể không tạo được video vào khung 21:00–24:00 giờ Việt Nam.

Trong khi đó, tệp hướng dẫn Flow của dự án vẫn ghi Omni 1.1 và Veo 3.1 Fast/Quality ([flow.md](C:/Code/VanPhongAI/templates/skills/autovideo/tools/flow.md)). Phải sửa trước khi chạy thật.

Giá gói ở Việt Nam:

- AI Plus: **122.000đ/tháng**, giảm còn khoảng 61.000đ trong sáu tháng đầu ([CafeF](https://cafef.vn/uu-dai-hoi-cho-nguoi-dung-viet-nam-mot-cong-cu-ai-ngon-nhu-chatgpt-gio-giam-gia-chi-con-61-nghin-thang-18825092707193604.chn)).
- AI Pro: khoảng 489.000đ/tháng ([SSD Nodes](https://www.ssdnodes.com/learn/lang/vi/gemini-pro-18-month-deals-and-the-jio-offer)).

**Ba giới hạn của Flow buộc phải dùng nó dè dặt:**

- **Giọng nói tiếng Việt chưa được đánh giá.** Tài liệu Omni ghi chỉ tiếng Anh được hỗ trợ đầy đủ; các ngôn ngữ khác "chưa được đánh giá". Ảnh tải lên có người nhận ra được thì bị chặn ([Gemini API docs](https://aistudio.google.com/docs/omni)).
- **AI hay làm sai ý.** Một bài thử cho thấy khoảng một phần tư chỉ dẫn trong lời mô tả bị bỏ qua, và nền sản phẩm hay bị trôi ([Segmind](https://blog.segmind.com/gemini-omni-1-2-flash-review/)).
- **Lỗi vẫn bị trừ tín dụng.** Người dùng báo lượt tạo hỏng vẫn bị trừ tín dụng, và gặp lỗi "unusual activity" khi gửi nhiều yêu cầu cùng lúc ([diễn đàn Google AI](https://discuss.ai.google.dev/t/glitch-causing-generation-to-fail-credits-permanently-deducted-support-refuses-to-escalate/179628), [diễn đàn Google AI](https://discuss.ai.google.dev/t/hello-i-am-a-google-ai-ultra-subscriber-and-i-cannot-use-flow-every-video-generation-fails-with-failed-we-noticed-some-unusual-activity-please-visit-the-help-centre-to-get-more-information-i-have-already-completed-all-documented-troubleshooting/173784)).

Thêm vào đó, quyền dùng thương mại của bản miễn phí chưa có câu trả lời chính thức ([diễn đàn Google AI](https://discuss.ai.google.dev/t/inquiry-about-commercial-use-of-videos-generated-via-google-labs-flow-free-tier-for-a-contest/169174)). Đây là lý do nên trả tiền gói AI Plus, dù xét số tín dụng thì bản miễn phí đã đủ.

**Đường FFmpeg đã được chứng minh bằng số đo thật trên chính VPS này.**

- Một video 30 giây, khung dọc 1080×1920, có 6 ảnh phóng chậm, 5 chuyển cảnh, phụ đề tiếng Việt in cứng và chuẩn hoá âm lượng, dựng mất **19 giây với 8 nhân, 42 giây với 2 nhân**. File ra 7,2–8,3 MB, tức dưới 10 MB, và dấu tiếng Việt hiển thị đúng ([số đo trên VPS](file:///C:/Users/ADMINI~1/AppData/Local/Temp/claude/s/084668830571/scratchpad/bench/run.ps1); tệp đo nằm trong thư mục tạm, có thể đã bị xoá).
- Lần dựng thử với lời video ND-01 của dự án cho bản đăng 9,0 MB, đạt nghiệm thu ([docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)).

Còn hai việc phải chỉnh trước khi dùng cho khách:

- **Giọng đọc.** Đường hiện tại dùng edge-tts. Microsoft nói dùng giọng này vào việc thương mại khi không có thuê bao Azure "có thể vi phạm" điều khoản ([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use)). Trong khi đó FPT.AI cho **100.000 ký tự miễn phí mỗi tháng** ([FPT.AI](http://docs.fpt.ai/docs/en/speech/documentation/tts-pricing/)). Bảy video 30 giây mỗi tuần chỉ cần khoảng 17.000 ký tự mỗi tháng, theo phép tính 30 giây đọc ≈ 500–650 ký tự.
- **Vị trí phụ đề.** Giao diện thước phim che 35% phía dưới khung hình ([evolveamz](https://evolveamz.com/meta-video-ad-specs-2026/)), nên phụ đề phải nằm phía trên vùng đó.

**Meta tự đẩy nội dung nguyên bản, nên ảnh thật của shop là bắt buộc chứ không chỉ để tiết kiệm.** Từ tháng 03/2026, Meta coi nội dung chủ Trang tự quay là nguyên bản. Bài đăng lại của người khác, hoặc chỉ thêm viền, thêm chữ, đổi tốc độ, thì bị giảm hiển thị. Trang đăng chủ yếu nội dung kiểu đó có thể bị loại khỏi phần đề xuất ([Meta Newsroom](https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/)). Hệ quả cho thiết kế:

- nền video là ảnh và clip do shop tự chụp, tự quay;
- AI chỉ làm cảnh mở đầu hoặc cảnh minh hoạ;
- **không bao giờ cắt lại video của nhà cung cấp hay đối thủ.**

## Trang nhỏ chỉ có vài lượt thích mỗi bài, nên AI phải so với chính trang

**Thước phim là đường chính để Trang nhỏ tới người lạ.** Meta mô tả hệ thống xếp hạng thước phim lấy nguồn cả từ những tài khoản người xem chưa theo dõi. Hệ thống dự đoán xem người xem có:

- xem lâu và xem hết hay không;
- bỏ qua hay không;
- chia sẻ qua Messenger hay không;
- và bài có phải nội dung nguyên bản hay không ([Meta Transparency Center](https://transparency.meta.com/features/explaining-ranking/fb-reels/)).

Từ 10/2025, hệ thống đẩy **thêm 50% thước phim được đăng ngay trong ngày**, và lượt lưu được dùng để tinh chỉnh đề xuất ([Meta Newsroom](https://about.fb.com/news/2025/10/finding-sharing-reels-facebook-just-got-easier-more-fun/)).

**Con số tuyệt đối của Trang nhỏ rất bé, nên dao động vài lượt chỉ là nhiễu.** Theo Socialinsider, Trang từ 1.000 đến 5.000 người theo dõi có trung bình mỗi bài:

- khoảng 5–8 lượt thích;
- khoảng 1 bình luận;
- người tiếp cận khoảng **4,35%** số người theo dõi.

Người theo dõi của nhóm Trang này tăng khoảng 22,7% mỗi năm ([Socialinsider benchmarks](https://www.socialinsider.io/social-media-benchmarks/facebook), [Socialinsider reach](https://www.socialinsider.io/blog/social-media-reach/)). Hệ quả: so sánh với "trung bình ngành" là vô nghĩa với một shop. Chỉ nên so mỗi bài với **mức thường của chính Trang**, tức trung vị 15–20 bài gần nhất cùng định dạng.

Thêm vào đó, cách tính chỉ số đã gãy hai lần:

- lượt hiển thị bị bỏ khỏi API từ ngày 15/11/2025 ([Meta for Developers](https://developers.facebook.com/blog/post/2025/08/15/page-insights-api-updates/));
- người tiếp cận đổi cách tính từ tháng 06/2026, nên số trước và sau mốc này không so thẳng được ([Socialinsider reach](https://www.socialinsider.io/blog/social-media-reach/)).

Báo cáo phải ghi chú tại các mốc gãy đó, thay vì quy thay đổi cho nội dung.

**Với shop Việt, tin nhắn mới là con số ra tiền.** Facebook tiếp cận 79 triệu người Việt ([DataReportal](https://datareportal.com/reports/digital-2026-vietnam)). Khảo sát của Decision Lab và Meta cho thấy người mua thường chốt đơn thẳng với người bán qua Messenger hoặc Zalo ([Fintech News SG](https://fintechnews.sg/122502/vietnam/vietnamese-consumers-turn-to-digital-channels-and-social-commerce-for-tet-shopping/)). Vì vậy bài bán hàng nên đo bằng **số tin nhắn hỏi mua**, không bằng số người tiếp cận. Nếu chỉ đo bằng người tiếp cận, máy học sẽ loại dần bài bán hàng.

**Cách chọn nội dung tiếp theo: lấy mẫu Thompson.** Đây là cách chuẩn để cân giữa thử cái mới và lặp lại cái đã thắng ([Russo và cộng sự](https://arxiv.org/abs/1707.02038)). Pinterest dùng chính dạng này, kèm một "điểm xuất phát" theo kinh nghiệm có sẵn, để chọn nội dung mới cần thử ([Pinterest, arXiv 2607.22518](https://arxiv.org/pdf/2607.22518)).

Nhưng phải nói thật về giới hạn của mẫu nhỏ:

- Sprout Social cảnh báo không nên chạy nhiều phép thử cùng lúc trên bài tự nhiên, vì kết quả sẽ không kết luận được gì ([Sprout Social](https://sproutsocial.com/insights/testing-on-social-media/)).
- Buffer nhắc rằng với bài tự nhiên, mình không quyết được có bao nhiêu người thấy bài ([Buffer](https://buffer.com/resources/run-social-media-experiments)).
- Theo phép tính xác suất đơn giản (ai cũng kiểm lại được): một loại bài thắng 3 trong 5 lần thì tỉ lệ thắng thật vẫn có thể nằm bất cứ đâu từ khoảng 27% đến 85%.
- Với 3 bài mỗi bên, không phép so sánh xếp hạng nào đạt được mức chắc chắn thường dùng là 95%.

Với khoảng 6 bài mỗi tuần chia cho 5 loại, mỗi loại chỉ có khoảng một bài mỗi tuần. **Cần khoảng 5 tuần mới có "tín hiệu sớm", khoảng 10 tuần mới "khá chắc".** Tháng đầu chủ yếu là thử. Điều này phải được nói với chủ shop ngay lúc cài, để họ không chờ "AI biết bài nào hay" ngay tuần đầu.

**Mã nguồn có đủ phần đọc số, chỉ thiếu nguồn số đầu vào.**

- Đã có các skill sẵn sàng: `bao-cao-kenh` (bài tốt nhất, bài kém nhất, so với kỳ trước, "không có tệp thì không có số") ([bao-cao-kenh](C:/Code/VanPhongAI/templates/skills/bao-cao-kenh/SKILL.md)), `doc-pheu-kpi` (kết luận Giữ / Sửa / Dừng) ([doc-pheu-kpi](C:/Code/VanPhongAI/templates/skills/doc-pheu-kpi/SKILL.md)), và cột "Giờ đăng tốt" trong trang wiki kênh ([kenh-tai-nguyen.md](C:/Code/VanPhongAI/templates/wiki/kenh-tai-nguyen.md)).
- Nhưng tất cả đều chờ một tệp số liệu do người xuất tay vào thư mục `dau-vao/`. **Mã nguồn chưa tự đọc được một con số Facebook nào.**

Mảnh cần làm mới vì thế rất gọn: một bước đọc số, ghi ra tệp `dau-vao/<ngày>-so-lieu-facebook.csv` đúng khuôn các skill trên đang đọc. Có tệp này là các skill chạy được mà không phải sửa.

Có một ngưỡng cần chỉnh. `doc-pheu-kpi` coi mẫu dưới 1.000 lượt xem là "chưa đủ dữ liệu". Với Trang nhỏ, ngưỡng này có thể không bao giờ đạt, nên nên đổi thành ngưỡng theo số bài của từng loại.

## Máy chủ không người trông hỏng mà không báo, nên cần người gác kiểm kết quả

**Lịch chạy sẵn có của Claude Desktop có ba điểm yếu:**

- Lịch chỉ chạy khi app đang mở và máy đang thức ([Claude Code docs](https://code.claude.com/docs/en/desktop-scheduled-tasks)).
- **Tối đa 3 lượt chạy cùng lúc** (giới hạn ẩn). Một người dùng ghi nhận 4.290 lượt bị bỏ trong một đêm, khi ba phiên kẹt hộp xin quyền giữ hết chỗ ([GitHub #91387](https://github.com/anthropics/claude-code/issues/91387)).
- **Có lỗi đánh dấu "đã chạy" mà không mở phiên nào**, không báo lỗi gì. Một người để tự động hoá đứng hai ngày mà không biết ([GitHub #93015](https://github.com/anthropics/claude-code/issues/93015)).

**Chrome và Claude Desktop trên Windows còn bốn lỗi đang mở:**

- **Tiện ích Claude mất đăng nhập mỗi khi Chrome khởi động lại hẳn.** Một tác vụ theo lịch điều khiển Chrome sẽ đứng tới khi có người đăng nhập lại ([GitHub #97344](https://github.com/anthropics/claude-code/issues/97344)).
- **Chrome rớt kết nối khi Desktop và lệnh `claude` cùng chạy**, vì cả hai cùng đăng ký với tiện ích ([GitHub #105568](https://github.com/anthropics/claude-code/issues/105568)).
- **Bản cập nhật hỏng có thể làm Claude Desktop không mở được nữa** ([GitHub #69987](https://github.com/anthropics/claude-code/issues/69987)).
- **Chế độ bỏ qua mọi hỏi quyền chỉ dành cho máy ảo cô lập.** Trên Windows thường, lệnh chạy không có lớp bảo vệ ([Claude Code docs](https://code.claude.com/docs/en/permission-modes)).

Có hai công cụ giúp phiên không người trông khỏi bị kẹt:

- Cài đặt `denyInsteadOfPrompting`: việc nào cần hỏi thì bị từ chối luôn, phiên chạy tiếp thay vì đứng chờ ([Claude Code docs](https://code.claude.com/docs/en/settings-reference)).
- Tin nhắn từ một phiên khác **không bao giờ được tính là lời đồng ý** ([Claude Code docs](https://code.claude.com/docs/en/cross-session-messaging)). Nhờ vậy, một đoạn chat AI không thể "duyệt hộ" đoạn chat khác.

**VanPhongAI đã có sẵn đường kích hoạt hợp với các ràng buộc này.**

- Web xếp lệnh vào hàng đợi. Một hook đánh thức đoạn chat CEO trực ban đang mở ([desktop_bridge.py](C:/Code/VanPhongAI/src/ai_office/desktop_bridge.py)).
- Một tác vụ Windows chạy mỗi 2 phút, mở lại đoạn chat Trực ban khi Desktop tắt hoặc Trực ban im lặng ([desktop_watchdog.py](C:/Code/VanPhongAI/src/ai_office/desktop_watchdog.py)).
- Ngược lại, bộ chạy không giao diện (`headless_runner`) cần lệnh `claude`, mà VPS không có lệnh này ([docs/22](C:/Code/VanPhongAI/docs/22-tach-code-va-ban-cai.md); [headless_runner.py](C:/Code/VanPhongAI/src/ai_office/headless_runner.py)). Lệnh `claude` với khoá đăng nhập dài hạn cũng tự tắt tính năng Chrome ([Claude Code docs](https://code.claude.com/docs/en/chrome)).

Vì vậy, đường đúng là: **tác vụ Windows gửi lệnh vào hàng đợi Trực ban đúng giờ; Claude Desktop là nơi duy nhất điều khiển Chrome; người gác kiểm kết quả từng bước chứ không chỉ kiểm tiến trình còn sống.** Kiểm kết quả nghĩa là xem đúng giờ đã có tệp kế hoạch chưa, có lô đã gửi chưa, có bài đã hẹn giờ chưa.

**Về gói Claude:**

| Gói | Giá | Mức dùng |
|---|---|---|
| Pro | 20 USD/tháng | mức cơ bản |
| Max | 100 USD/tháng | gấp 5 lần Pro |
| Ultra | 200 USD/tháng | gấp 10 lần Pro mỗi tuần |

([Claude pricing](https://claude.com/pricing)). Hai điểm làm tốn hạn mức hơn bình thường:

- Bật Chrome làm tốn hạn mức hơn, vì công cụ trình duyệt luôn được nạp vào phiên ([Claude Code docs](https://code.claude.com/docs/en/chrome)).
- Vai Sản xuất video đã được cố định bộ não Opus ([docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)).

Vì vậy nên khuyên khách dùng **Max**, và đo thực tế hai tuần đầu bằng công cụ xem hạn mức. Theo thoả thuận đã chốt, tài khoản Claude do khách tự mua và tự đăng nhập. Cách này cũng khớp với quy định Anthropic không cho bên thứ ba bán lại đăng nhập claude.ai trong sản phẩm của mình ([Claude Code docs](https://code.claude.com/docs/en/agent-sdk/overview)).

## Bản thiết kế đề xuất, xếp theo thứ tự ưu tiên

Có ba nguyên tắc xuyên suốt, và mỗi mục dưới đây đều phải giữ đúng:

1. **Chủ shop chỉ làm ba việc: xem, duyệt, nhắn.** Mọi việc kỹ thuật thuộc về người cài đặt hoặc bản cập nhật.
2. **Một chỗ duyệt duy nhất.** Mọi con số "còn gì chờ anh/chị" đều đếm từ cùng một sổ duyệt.
3. **Mọi chữ đưa cho chủ shop phải khách quan, có nguồn, nói bằng tiếng thường ngày.**

### Màn hình: một trang, ba thẻ, một đèn ba màu

> **Đã thay từ bản 5.3.38 (12/12/2026, chủ yêu cầu):** không còn trang ba thẻ riêng cho điện thoại. Mọi màn hình dùng chung bảng điều khiển; `?the=tuan-nay` mở Tổng quan rồi bật cửa sổ duyệt bài, `?the=nhan-ai` mở trò chuyện với CEO, trang Tuần này hiện bài theo từng ngày. Phần dưới giữ lại để tra cứu.

Trang mới là trang mặc định khi chủ shop mở link. Cổng điều hành hiện tại (sơ đồ phòng ban, Kanban, văn phòng 2D/3D, wiki, video, tài chính) vẫn giữ nguyên, nằm sau một nút chữ "Xem văn phòng AI" ở cuối mỗi thẻ. Mỗi bài trong "Tuần này" cũng có link "Xem phiếu việc" mở thẳng phiếu trên Kanban.

Mỗi thẻ cần một địa chỉ riêng (ví dụ `?the=tuan-nay`) để tin Telegram mở thẳng đúng chỗ. Đăng nhập dùng link có mã như hiện nay; người cài đặt thêm trang vào màn hình chính điện thoại của chủ shop.

| Vùng | Chủ shop thấy gì | Nút | Ghi chú cho người làm |
|---|---|---|---|
| Đèn trạng thái (luôn ở trên cùng) | Xanh ✓ "Mọi thứ ổn. Bài tiếp theo: Thứ Năm 8 giờ tối". Vàng ! "Cần anh/chị: 2 bài chờ đồng ý trước 7 giờ tối". Đỏ ✕ "Đang tạm dừng đăng bài", kèm một câu lý do. | Vàng: [Xem 2 bài]. Đỏ: một nút sửa + [Gọi anh (tên người cài đặt)]. | Gộp và thay thế dải "Desktop đang chờ" và "Mở đội ngay" hiện có. Đèn chỉ có ba trạng thái, mỗi trạng thái đúng một việc cần làm. |
| Thẻ **Tuần này** | Dòng đầu: "Tuần 15–21/12 · 6 bài · 1 bài cần anh/chị xem kỹ". Bài nhóm đỏ xếp trên cùng. Mỗi bài là một thẻ xem trước giống Facebook: ảnh đại diện và tên Trang, 3 dòng đầu + "Xem thêm", ảnh hoặc video bấm là phát, hashtag, dòng "Video có sử dụng AI" nếu có. Đầu thẻ ghi giờ bằng chữ ("Thứ Năm, 8 giờ tối"). Dưới thẻ: một dòng "Vì sao có bài này" và một dòng "Nếu anh/chị chưa bấm, bài này sẽ không đăng". | [Đồng ý] (nút chính), [Sửa] (mở Nhắn AI, điền sẵn tên bài), [Bỏ bài này]. Bài đỏ: phải đánh dấu đúng giá và ngày hết hạn trước khi [Đồng ý] sáng lên. Từ Mức 2: nút [Đồng ý cả tuần] chỉ hiện ở cuối danh sách. Cuối trang: [Tạm dừng đăng bài]. | Lắp từ `DecisionResolverCard` + `FileShelf`. Trạng thái từng bài: Chờ đồng ý → Đã đồng ý (Hoàn tác trong 10 giây) → Đã hẹn giờ trên Facebook ✓ → Đã lên lúc 20:02 · [Xem trên Facebook]. Tô vàng các chữ rủi ro; đặt nguồn (bảng giá, lời dặn) cạnh từng con số. |
| Thẻ **Kết quả** | Dòng đầu: "Số liệu lấy từ Facebook, cập nhật 8:30 sáng nay". Bốn ô số so với tuần trước bằng lời: **Người xem**, kèm Lượt xem chữ nhỏ; **Người theo dõi mới**; **Chia sẻ và lưu**; **Bài lên đúng hẹn 6/6**. Thêm ô **Tin nhắn hỏi mua** nếu đọc được tin cậy. Thẻ bài tốt nhất và bài kém nhất ("gấp 2,4 lần bài thường của Trang · Có thể vì: 45% người xem tới cuối"). "Điều đang học": tối đa 2 dòng, ghi số bài và mức chắc ("tín hiệu sớm, 4/6 bài"). "Tuần sau em định…", gồm một ô "thử cái mới". | [Đồng ý kế hoạch] [Muốn đổi] | Một biểu đồ duy nhất: cột ngang các bài trong tuần, xếp theo số người xem, có nút chuyển sang bảng. So với mốc tham khảo quốc tế chỉ hiện hằng tháng, ghi rõ "tham khảo quốc tế, không phải số Việt Nam". |
| Thẻ **Nhắn AI** | Chỉ có lời của chủ shop và lời AI viết cho người đọc. Nhật ký máy, mã phiếu, mã câu hỏi chuyển sang trang chi tiết. Chưa gõ gì đã có gợi ý sẵn: "Tuần sau đẩy sản phẩm…", "Đăng ít bài hơn", "Đổi giờ đăng", "Tạm nghỉ 1 tuần", "Gửi ảnh sản phẩm mới". | Nút gửi ảnh to (để chủ shop gửi ảnh thật), nút micro nếu trình duyệt nhận được giọng Việt. | Dùng lại `CeoChatPanel` nhưng lọc tin máy. AI trả lời theo khuôn: một câu nhắc lại điều đã hiểu, một thẻ kế hoạch ghi cái gì sẽ đổi, hai nút [Đúng rồi] [Sửa lại]. Câu mơ hồ thì hỏi lại bằng nút lựa chọn. Có mục "Những điều anh/chị đã dặn", mỗi dòng một công tắc bật/tắt. |

**Quy tắc lời lẽ** (có bước kiểm tự động bằng công cụ `verify_vietnamese_copy` sẵn có, cộng một danh sách tự kiểm trong skill báo cáo):

- xưng "em", gọi "anh/chị";
- không dùng tiếng Anh hay thuật ngữ (vai, phiếu, Làn Đỏ, Lv, OPUS, token, session);
- không dùng từ "viral", "bùng nổ";
- không ghi phần trăm khi số gốc dưới 20 ("+2 bình luận", không phải "+100%");
- số làm tròn ("khoảng 1.200 người");
- chỉ một bài thì không khẳng định nguyên nhân, luôn viết "có thể vì" kèm bằng chứng đo được;
- tuần kém vẫn báo;
- ghi chú khi Meta đổi cách tính;
- Facebook chưa trả số thì ghi "Facebook chưa trả số liệu", không hiện số 0.

**Kênh báo tin cho khách đầu là Telegram**, vì đã có sẵn ([owner_telegram.py](C:/Code/VanPhongAI/src/ai_office/owner_telegram.py)). Mỗi tuần thường chỉ có ba loại tin:

1. Chiều Chủ nhật: một tin gồm 3 câu kết quả, kèm link lô bài tuần sau.
2. Nhắc một lần nếu một bài chưa được duyệt 4 tiếng trước giờ đăng.
3. Báo khi đèn đổi màu, kể cả khi trở lại xanh.

Tin kỹ thuật đi vào **kênh riêng của người cài đặt**, không bao giờ vào kênh của chủ shop. Zalo OA để sau. Phí tin ZNS khoảng 200–360đ mỗi tin, và phải có OA đã xác thực ([Sforum](https://cellphones.com.vn/sforum/zalo-thu-phi-nguoi-dung)).

### Vòng tuần: đo mỗi sáng, lập kế hoạch thứ Sáu, gửi lô chiều Chủ nhật

Mỗi bước là một lệnh tự chứa mọi thông tin cần thiết. Một tác vụ Windows gửi lệnh đó vào hàng đợi Trực ban. Bước đọc trạng thái từ tệp, ghi kết quả ra tệp, và chạy lại không gây trùng (kiểm sổ "đã đăng" trước khi hẹn giờ). Giờ dưới đây là giờ Việt Nam.

| Khi nào | Bước | Ai làm | Ra cái gì | Người gác kiểm |
|---|---|---|---|---|
| Hằng ngày 08:30 | **Đo**: kiểm bài hôm qua đã lên chưa; đọc số các bài vừa đủ 72 giờ hoặc 7 ngày; đọc số người theo dõi Trang. Kiểm trang cảnh báo của Facebook trước tiên. | Vai `dang-bai` (chỉ đọc), Chrome | `dau-vao/<ngày>-so-lieu-facebook.csv` (nguyên tên chỉ số, giờ đọc); dòng "đã lên" trong sổ đăng | Có tệp trước 09:30 |
| Thứ Sáu 07:00 | **Học**: báo cáo kênh → Giữ / Sửa / Dừng → cập nhật điểm từng loại bài; tuần nào mọi bài cùng giảm thì không học. **Lập kế hoạch**: 6 bài cho tuần sau, mỗi bài có "Vì sao có bài này", màu rủi ro, giờ đăng. | Social + Leader/CEO | `campaigns/lich-noi-dung.md` (nháp) + bản kế hoạch tuần | Có kế hoạch trước 12:00 |
| Thứ Năm (tin nhắn) | Xin ảnh thật nếu thiếu: "Anh/chị chụp giúp em 3 ảnh áo X" | CEO qua Nhắn AI | Ảnh vào kho của shop | Không bắt buộc; thiếu thì dùng kho có sẵn |
| Thứ Sáu–Chủ nhật 07:00–10:00 | **Sản xuất**: mỗi sáng tạo clip Flow lần lượt từng clip trong trần tín dụng tuần; giọng đọc; dựng FFmpeg; ảnh và chữ; cổng kiểm tự động | Content, Media, tác vụ con `san-xuat` | Thư mục phiếu: `ban-dang.mp4` ≤ 9,5 MB, ảnh, chú thích, biên bản kiểm | Đủ 6 bài qua cổng kiểm trước Chủ nhật 16:00 |
| Chủ nhật 17:00 | **Gửi lô**: Telegram "Kết quả tuần + 6 bài tuần sau" | CEO | Thẻ "Tuần này" có đủ bản xem trước | Tin đã gửi trước 17:30 |
| Chủ nhật tối–trước giờ đăng | **Duyệt**: Mức 1 từng bài; Mức 2 cả tuần (bài đỏ vẫn duyệt riêng) | Chủ shop | Dòng duyệt trong sổ `owner_approvals` (mã bài, mã băm tệp + chú thích + giờ đăng, hạn) | Bài chưa duyệt 4 giờ trước giờ đăng → nhắc một lần |
| 15 phút sau lần duyệt cuối, và 06:30 hằng ngày | **Hẹn giờ**: mở Business Suite, mỗi đợt tối đa 4 bài; kiểm mã băm khớp sổ duyệt → tạo bài hoặc thước phim → bật nhãn AI → Hẹn giờ → đọc lại tab "Đã lên lịch" | Vai `dang-bai`, Chrome | Sổ đăng (nối thêm, không xoá) | Số bài đã hẹn = số bài đã duyệt trước 09:00 |
| Đúng giờ đăng | **Đăng**: Meta tự đăng | Meta | — | Bước Đo sáng hôm sau xác nhận |

Đây là **tuần mẫu khởi đầu**: 3 video và 3 bài ảnh/chữ. Khung giờ dùng 11:00–13:00 và 19:00–22:00 làm hai mốc ban đầu. Các blog Việt nhắc những khung này nhưng không có số liệu gốc ([24hStore](https://24hstore.vn/huong-dan-ky-thuat/gio-vang-dang-bai-facebook-n4962)), nên chúng chỉ là điểm khởi đầu. Sau 4 tuần, giờ sẽ được chỉnh theo số liệu của chính Trang.

| Giờ | Loại bài | Cách làm | Màu |
|---|---|---|---|
| Thứ Hai 11:30 | Ảnh/album sản phẩm | Ảnh thật của shop + chữ theo bảng sản phẩm | Vàng |
| Thứ Ba 20:00 | Video "lai" 20–30 giây | 1 cảnh mở đầu từ Flow + ảnh/clip thật + giọng đọc + phụ đề | Vàng |
| Thứ Tư 11:30 | Câu hỏi tương tác hoặc mẹo | Chữ + ảnh shop | Xanh |
| Thứ Năm 20:00 | Video mẹo/hướng dẫn 20–35 giây | FFmpeg từ ảnh thật | Xanh |
| Thứ Sáu 11:30 | Hàng về, ưu đãi, "Nhắn tin cho shop" | Ảnh + chữ có giá (cố định 1 bài mỗi tuần; đo bằng tin nhắn hỏi mua) | Đỏ |
| Chủ nhật 20:00 | Video hậu trường/câu chuyện shop | FFmpeg từ ảnh/clip thật | Xanh |

**Cách AI chọn bài cho tuần sau** (làm từ giai đoạn 2):

- Có 4–6 "loại bài", mỗi loại là một cặp chủ đề × định dạng.
- Mỗi bài được tính "thắng" nếu vượt mức thường của Trang ở mốc 7 ngày, theo mục tiêu chủ shop đã chọn: tăng người theo dõi trên mỗi 1.000 người xem, hoặc tin nhắn hỏi mua trên mỗi 1.000 người xem.
- Mọi loại bắt đầu ở điểm trung tính; điểm cũ phai dần 5–10% mỗi tuần.
- Ít nhất 1 trong 5 bài dành cho loại ít được thử nhất hoặc một ý mới.
- Bài ưu đãi giữ cố định 1 bài mỗi tuần, không để máy loại bỏ.
- Lời dặn của chủ shop luôn được ưu tiên hơn điểm của máy.

Điểm của từng loại lưu trong một bảng nhỏ cạnh số liệu kênh, chẳng hạn `channel_metrics` và `content_arms` trong `office_brain.db`.

### Nấc tin cậy: bốn mức, lên chậm bằng số liệu, xuống ngay khi có sự cố

Chủ shop chỉ thấy **"Mức duyệt" theo từng loại bài**. Thang nội bộ Lv.1–5 của từng vai vẫn giữ để đo chất lượng bên trong ([trust_exp.py](C:/Code/VanPhongAI/src/ai_office/trust_exp.py)). Ở Mức 1 và Mức 2 luôn có một lời duyệt thật (một bài, hoặc một lô có mã băm từng bài), nên chốt cứng Làn Đỏ vẫn đúng.

| Mức | Chữ chủ shop thấy | Chủ shop làm gì | Không bấm thì sao | Áp dụng |
|---|---|---|---|---|
| 0 · Tập dượt | "Bài mẫu, chưa đăng" | Xem tuần mẫu cùng người cài đặt | Không đăng gì | Ngày cài |
| 1 · Hỏi tôi từng bài | "Chờ anh/chị đồng ý" | Đồng ý / Sửa / Bỏ từng bài | Không đăng; nhắc một lần | Mọi bài trong ít nhất 2 tuần đầu; **bài đỏ: mãi mãi** |
| 2 · Duyệt cả tuần | "Anh/chị xem lướt rồi đồng ý cả tuần" | Cuộn hết lô, bấm một lần; bài đỏ vẫn bấm riêng | Cả lô không đăng | Bài xanh và vàng, khi đạt điều kiện |
| 3 · Tự đăng, báo trước | "Sẽ tự đăng lúc 20:00 · Xem / Sửa / Hủy" | Không cần bấm; hủy được trước giờ đăng | Tự đăng | Chỉ từng loại xanh; làm ở giai đoạn 3, sau khi chủ dự án đổi luật |

| Chuyển mức | Điều kiện (phải đạt tất cả) |
|---|---|
| 1 → 2 | Ít nhất 14 ngày ở Mức 1; ít nhất 10 bài không đỏ đã duyệt; ít nhất 90% "duyệt không sửa"; 0 lỗi lọt; 0 sự cố; chủ shop bấm "Cho phép lên mức" (có ghi sổ). AI chỉ đề xuất, không tự nâng. Thẻ Kết quả có thanh tiến độ, ví dụ "còn 3 bài duyệt không sửa nữa". |
| 2 → 3 (từng loại xanh) | Ít nhất 28 ngày ở Mức 2; ít nhất 20 bài của loại đó; ít nhất 90% không sửa; 0 lỗi lọt, 0 sự cố; chủ shop bấm cho phép |
| Hạ một mức (tự động) | Tỉ lệ không sửa dưới 75% trên 10 bài gần nhất; đổi bộ não hoặc skill đăng; nghỉ hơn 30 ngày |
| Loại đó về Mức 1 ngay | Một sự cố của loại đó |
| Mọi loại về Mức 1 và dừng Chrome | Một lỗi lọt thuộc nhóm đỏ; bất kỳ cảnh báo nào của Facebook; thông báo pháp lý |

Cách hiểu các từ trong bảng:

- **"Duyệt không sửa"**: không sửa sự thật nào (giá, ngày, tên sản phẩm, lời hứa) và đổi dưới 10% chữ. Sửa lỗi gõ hay emoji không tính là sửa.
- **"Lỗi lọt"**: bài thuộc nhóm đỏ mà AI không gắn cờ, chủ shop tự phát hiện.
- **"Sự cố"**: bài đã lên phải gỡ hoặc sửa vì sai thông tin; khách phàn nàn thông tin sai; Facebook cảnh báo hoặc gỡ bài; hoặc có thông báo pháp lý.

Hai ngưỡng 90% và 75% là giá trị khởi đầu do thiết kế này đặt ra, chưa có nghiên cứu nào xác nhận. Tách hai ngưỡng ra để mức không nhảy qua lại theo từng bài ([arXiv 2606.04321](https://arxiv.org/html/2606.04321)).

**Chống duyệt cho qua.**

- Sổ ghi số giây chủ shop dùng cho mỗi lần duyệt. Nếu ba tuần liền duyệt 100% và trung vị dưới 5 giây mỗi bài, AI đề xuất **bớt số bài mỗi lô** chứ không thêm câu hỏi.
- Với bài đỏ, chủ shop phải tự đánh dấu đúng giá và ngày, giống cách Social Champ bắt người dùng gõ lại số tiền khi chi trên 500 USD ([Social Champ](https://www.socialchamp.com/features/ai-social-media-agent/)).

| Nhóm | Loại bài | Căn cứ |
|---|---|---|
| **Đỏ** (luôn cần chủ shop, mọi mức) | 1. Giá, giảm giá, %, voucher, "miễn phí", hạn khuyến mãi | Luật Quảng cáo Đ.8 k.9; quy định khuyến mại chưa nghiên cứu |
| | 2. Bảo hành, đổi trả, giao hàng, "cam kết" | Đ.8 k.9 |
| | 3. Sức khoẻ, làm đẹp, giảm cân, thực phẩm bảo vệ sức khoẻ, mỹ phẩm, thuốc, mọi chữ nhắc tới bệnh | Công văn 790/ATTP-SP; NĐ 181/2013 ([caselaw](https://caselaw.vn/van-ban-phap-luat/117199-nghi-dinh-so-181-2013-nd-cp-ngay-14-11-2013-cua-chinh-phu-huong-dan-luat-quang-cao)) |
| | 4. "Nhất", "duy nhất", "số 1"; so sánh với đối thủ | Đ.8 k.10–11 |
| | 5. Ảnh, tên, tin nhắn, đánh giá của khách thật; mọi dữ liệu cá nhân | Đ.8 k.8; Luật BVDLCN 91/2025 |
| | 6. Người, giọng của người cụ thể, hoặc sự kiện "giống thật" do AI tạo | Luật AI 134/2025 Đ.11; nhãn AI của Meta |
| | 7. Có trẻ em | Đ.8 k.14 |
| | 8. Quốc kỳ, lãnh đạo, chính trị, tôn giáo, thiên tai, tin nóng | Đ.8 |
| | 9. Bài đính chính, xin lỗi, nói về sự cố | Thiết kế này đề xuất |
| | 10. Bài hợp tác, có KOL/KOC, được tài trợ | Luật 75/2025 |
| **Vàng** (duyệt từng bài cho tới khi đạt Mức 2) | Giới thiệu sản phẩm mới theo bảng sản phẩm; giờ mở cửa, sự kiện; **video có cảnh AI tạo hình sản phẩm** (AI có thể làm sai màu hoặc nhãn) | Có thể lên Mức 2, không lên Mức 3 |
| **Xanh** (có thể lên Mức 3) | Chào lễ không kèm ưu đãi; mẹo, hướng dẫn không hứa công dụng; hậu trường; câu hỏi tương tác; đăng lại bài cũ đã duyệt mà không sửa | — |

Trước khi AI tự xét, một bộ lọc theo từ khoá chạy trước: giá, "%", "giảm", "miễn phí", "nhất", "số 1", "chữa", "trị", "cam kết", "bảo hành", tên bệnh, chữ về trẻ em, cờ "ảnh AI có người". Bài nào khớp thì **bị ép vào nhóm đỏ, bất kể AI nghĩ gì**.

Nhãn AI là bắt buộc riêng, không phụ thuộc màu. Mọi video có giọng đọc tự động hoặc cảnh AI đều phải có hai thứ: nhãn "Thông tin về AI" của Meta (nếu trình soạn có công tắc này) và dòng chữ "Video có sử dụng AI" trong chú thích.

### Video: ba đến năm video mỗi tuần, khoảng 122.000đ tiền Flow mỗi tháng

**Mỗi video theo một khuôn cố định:**

- dài 20–35 giây;
- giây 0–3 là câu mở hút mắt (cảnh Flow, hoặc cảnh thật mạnh nhất, kèm chữ to);
- phần giữa là ảnh hoặc clip thật phóng chậm, có phụ đề và giọng đọc;
- giây cuối là lời mời "Nhắn tin cho shop" và dòng "Video có sử dụng AI".

**Thông số kỹ thuật:**

- khung 1080×1920, 30 hình/giây, mã hoá H.264, âm thanh AAC 128k, âm lượng −14 LUFS;
- giới hạn tốc độ bit theo công thức: tốc độ video tối đa ≈ (9,5 MB × 8.192) ÷ số giây − 128. Video 30 giây khoảng 2.450k, video 45 giây khoảng 1.600k;
- dùng chế độ nén nhanh `veryfast`;
- phụ đề tối đa 2 dòng, mỗi dòng khoảng 38 ký tự, đặt cao hơn 35% đáy khung. Cần kiểm vùng chữ trong [dung_khung_doc.py](C:/Code/VanPhongAI/templates/skills/autovideo/scripts/dung_khung_doc.py).

**Quy tắc dùng Flow:**

- **Chọn mô hình:** Veo 3.1 Lite cho cảnh minh hoạ sản phẩm (khoảng 1,25 tín dụng/giây). Omni Flash 1.2 khi cần ảnh tham chiếu để giữ đúng sản phẩm, hoặc cần clip 10–15 giây.
- **Viết lời mô tả** kết thúc bằng "no dialogue, no subtitles, no on-screen text". Giọng và chữ tiếng Việt do FFmpeg ghép sau.
- **Tiết kiệm tín dụng:** thử nháp ở 360p, rồi mới tạo bản 720p.
- **Thời gian chạy:** lần lượt từng clip, mỗi sáng 07:00–10:00. Không chạy 21:00–24:00.
- **Ghi số dư tín dụng** trước và sau mỗi lượt.
- **Tự ngắt:** 3 lỗi liên tiếp hoặc một lỗi "unusual activity" thì ngừng Flow 24 giờ, chuyển cả tuần sang FFmpeg.
- **Chuyển sang FFmpeg** khi: AI làm sai sản phẩm sau 2 lần thử; bài có giá hoặc thông báo; nội dung liên quan người thật.
- **Không tạo người giống khách hay nhân viên thật.**

**Trần tín dụng theo tuần.** Hiện mỗi lượt tốn tín dụng cần một lời duyệt riêng kèm số tín dụng ([dung-video-flow](C:/Code/VanPhongAI/templates/modules/san-xuat/skills/dung-video-flow/SKILL.md)). Cách này đúng khi thử, nhưng trái mục tiêu "chủ không phải làm". Đề xuất: **trần tín dụng tuần được duyệt cùng lô**. Mỗi lượt chạy đặt `creditCap` không vượt phần trần còn lại.

| Số video/tuần | Cơ cấu | Tín dụng/tuần (đã tính làm lại 2–2,5 lần) | Gói |
|---|---|---|---|
| 3 (giai đoạn 1–2) | 1 lai + 2 FFmpeg | 25–60 | Về số thì 50 tín dụng/ngày miễn phí đã đủ, nhưng vẫn dùng AI Plus vì quyền thương mại |
| 5 | 3 lai + 2 FFmpeg | 75–180 | AI Plus |
| 7 | 4 lai + 1 trưng bày AI (3 clip) + 2 FFmpeg | 270–410 | AI Plus vừa khít; lên AI Pro nếu thực tế phải làm lại hơn 2,5 lần |

Hệ số làm lại 2–2,5 lần là giả định, phải đo trong hai tuần đầu.

| Khoản mỗi tháng (một shop) | Mức | Ghi chú |
|---|---|---|
| Claude (khách tự mua) | Max 100 USD (khuyến nghị) hoặc Pro 20 USD | Đo hai tuần; ghim bộ não cho từng vai; không dùng Fable cho việc nền vì có thể trừ tín dụng mà không hỏi ([Claude Code docs](https://code.claude.com/docs/en/model-config)) |
| Google AI Plus | 122.000đ (khoảng 61.000đ sáu tháng đầu) | Tài khoản đứng tên khách |
| Giọng đọc FPT.AI | 0đ (100.000 ký tự miễn phí, cần khoảng 7.000–17.000) | Trả phí từ 500.000đ khi vượt; gói miễn phí xếp hàng chậm |
| Telegram | 0đ | |
| Zalo ZNS (sau này, tuỳ chọn) | Khoảng 200–360đ mỗi tin | Cần OA đã xác thực |

**Cổng kiểm tự động cho mỗi video** (dùng các bộ lọc có sẵn trong FFmpeg ([FFmpeg docs](https://ffmpeg.org/ffmpeg-filters.html))):

- đúng khung 1080×1920, 30 hình/giây, H.264 + AAC;
- dài 15–45 giây, dung lượng ≤ 9,5 MB;
- âm lượng −14 ± 1 LUFS, đỉnh không quá −1 dB;
- không có đoạn im lặng quá 1,5 giây, khung đen quá 0,5 giây, hay hình đứng quá 2 giây;
- phụ đề không chồng nhau, mỗi dòng hiện ít nhất 1 giây, tốc độ đọc không quá khoảng 17 ký tự/giây;
- độ dài giọng đọc lệch độ dài video dưới 0,5 giây;
- chính tả đúng; giá, địa chỉ, số điện thoại khớp bảng sản phẩm;
- có dòng nhãn AI.

Video không qua cổng thì không được đưa vào lô.

### Đăng và đo: tám rủi ro và cách chặn từng cái

**Vai `dang-bai` là vai duy nhất được thao tác "ghi" trên Chrome.** Nó chép quy trình đã có trong lệnh đăng hiện tại: khoá chống trùng, bấm Đăng đúng một lần, kiểm bài đã lên, sổ đăng chỉ nối thêm ([dang-da-kenh-tu-dong](C:/Code/VanPhongAI/templates/lifecycle-skills/dang-da-kenh-tu-dong/SKILL.md)). Khác ở chỗ bấm "Hẹn giờ" thay vì "Đăng".

**Cách thao tác:**

- tìm nút theo nhãn và vai trò trong trang, không theo toạ độ;
- cố định ngôn ngữ giao diện Facebook là tiếng Việt;
- chờ ngẫu nhiên vài giây giữa các bước;
- làm xong hoặc bỏ hẳn bản nháp trước khi rời trang, vì hộp "Rời trang?" chặn mọi thao tác ([Claude Code docs](https://code.claude.com/docs/en/chrome));
- mỗi ngày tối đa 2 phiên đọc số và 2 đợt hẹn giờ;
- không bao giờ đọc Trang khác, bình luận hay hộp thư.

| Rủi ro | Cách chặn |
|---|---|
| 1. Meta khoá tài khoản vì truy cập tự động ([Meta Terms](https://www.facebook.com/terms/)) | Hồ sơ Chrome riêng chỉ cho Trang này; mỗi lúc chỉ một phiên; hẹn giờ theo đợt, nhịp thưa, giãn ngẫu nhiên. Đầu mỗi phiên kiểm trang cảnh báo hoặc checkpoint; thấy là dừng mọi việc Facebook, nghỉ 6 → 24 → 72 giờ, đèn đỏ, mọi loại về Mức 1. Chủ shop tự đăng nhập; người cài đặt không giữ mật khẩu. Nói rõ với chủ shop bằng văn bản. |
| 2. Không tải được video (giới hạn 10 MB; lỗi #84880) | Bản đăng ≤ 9,5 MB. Thử trước ở giai đoạn 0. Hỏng thì thẻ bài chuyển sang **"Gửi bài để tôi tự đăng"**: lưu video về điện thoại, chép sẵn chú thích, chủ shop dán vào app Facebook, giống cách Later làm ([Later Help](https://help.later.com/hc/articles/360042771394)). Lâu dài: đường API. |
| 3. Chrome rớt kết nối, mất đăng nhập tiện ích (#97344, #105568) | Chỉ Claude Desktop điều khiển Chrome; Chrome không bao giờ bị đóng hẳn; người gác kiểm hằng ngày. Bài đã nằm trong lịch Meta nên chỉ đợt hẹn giờ sau bị chậm, bài không bị lỡ. Người cài đặt nối lại từ xa. |
| 4. Facebook đổi giao diện | Tìm theo nhãn; cùng một bước hỏng 2 lần liền thì chuyển sang "gửi bài để tôi tự đăng" và báo người cài đặt |
| 5. Lỗi mơ hồ, không chắc bài đã lên chưa | Đọc lại tab Đã lên lịch / Đã đăng **trước khi** thử lại; không bao giờ đăng lại khi chưa chắc ([Metricool Help](https://help.metricool.com/en/article/facebook-posting-errors-troubleshooting-1ubfmry)) |
| 6. Meta đổi tên hoặc cách tính chỉ số | Lưu nguyên tên chỉ số; bảng quy đổi "Người tiếp cận ↔ Người xem"; tách chuỗi số ở mốc đổi; số nhảy gấp 10 lần thì để người xem lại; chữ không đọc được thì chụp màn hình rồi đọc ảnh |
| 7. Chữ trên trang lừa AI làm việc khác | Hồ sơ Chrome riêng; chỉ vào business.facebook.com; hook chỉ cho đăng đúng mã băm đã duyệt. Anthropic nói rủi ro này đã giảm mạnh nhưng không bằng 0 ([Claude Help](https://support.claude.com/en/articles/12902428-use-claude-in-chrome-safely)) |
| 8. Anthropic chặn Facebook trong Claude in Chrome, như đã xảy ra với amazon.com ([GitHub #114233](https://github.com/anthropics/claude-code/issues/114233)) | Chuẩn bị sẵn đường API: ứng dụng Business, quyền Standard Access, đăng thước phim có hẹn giờ. Khi Trang có từ 100 lượt thích trở lên thì đọc số qua API được. |

**Nút "Tạm dừng đăng bài"** làm ba việc ngay lập tức:

1. Đóng băng mọi đợt hẹn giờ mới.
2. Xếp lệnh cho vai `dang-bai` chuyển mọi bài đã hẹn về bản nháp trong Business Suite.
3. Báo cho chủ shop biết chính xác bài nào đã được gỡ khỏi lịch.

Nếu Chrome đang hỏng, nút hiện hướng dẫn 3 bước có hình để chủ shop tự gỡ trong app Facebook, kèm nút gọi người cài đặt. Đây là lý do giữ khoảng hẹn trước ngắn: hai đợt mỗi tuần, mỗi đợt tối đa 4 bài.

> **Bản 1a làm khác:** việc 2 và 3 chưa có. Tạm dừng chỉ đóng băng hẹn giờ mới và gửi người cài đặt một tin liệt kê từng bài đang hẹn kèm giờ; người cài đặt gỡ tay trên Business Suite rồi ghi lại bằng `ai-office dang-bai chot <mã bài> --go-khoi-lich`. Bài chưa gỡ vẫn lên đúng giờ, và trang của chủ shop nói đúng như vậy. Xem [docs/28](28-cai-dat-tai-cho-va-thu-tay.md), giới hạn 4.

### Chạy trên VPS: lịch Windows đánh thức Trực ban, người gác kiểm tệp kết quả

**Thêm các tác vụ Windows cho vòng tuần** vào [register-tasks.ps1](C:/Code/VanPhongAI/deploy/windows-vps/register-tasks.ps1), cạnh các tác vụ hiện có. Mỗi tác vụ gửi một lệnh loại `he_thong` vào hàng đợi Trực ban. Chỉ chạy "khi người dùng đã đăng nhập", và Windows tự đăng nhập sau khi khởi động lại.

**Giai đoạn 1 không dùng lịch của Claude Desktop**, vì giới hạn 3 lượt cùng lúc và lỗi bỏ lượt mà không báo.

**Quyền cho các phiên chạy không người trông:**

- chạy ở chế độ tự động có kiểm tra nền, cộng `denyInsteadOfPrompting`, để không phiên nào đứng chờ hộp hỏi;
- có quy tắc chặn lệnh phá hoại;
- hook chặn thao tác ghi của Chrome khi chưa có lời duyệt;
- khi có hộp xin quyền hoặc AI cần người, hook báo thẳng vào Telegram của người cài đặt;
- mọi hook nằm trong cài đặt của người dùng, không nằm trong plugin;
- trạng thái, sổ duyệt và nhật ký đặt ngoài thư mục `.claude/`, vì ghi vào đó luôn phải qua hộp hỏi của app ([docs/25](C:/Code/VanPhongAI/docs/25-ban-do-cho-chu.md)).

| Người gác kiểm gì | Bao lâu một lần | Hỏng thì làm gì |
|---|---|---|
| Claude Desktop, Chrome, TTA VideoFlow, dịch vụ VanPhongAI còn chạy | 2 phút (gộp vào tác vụ `AI-Office-Desktop` hiện có) | Mở lại; Chrome không bao giờ bị đóng hẳn |
| Trực ban còn nhịp tim (cũ quá 180 giây là mất) | 2 phút | Mở lại đoạn chat Trực ban (đã có sẵn) |
| Mỗi bước tuần để lại tệp đúng hạn (xem cột "Người gác kiểm" ở bảng vòng tuần) | 15–30 phút | Gửi lại lệnh một lần; vẫn thiếu thì đèn vàng + báo người cài đặt |
| Chrome còn nối và Facebook còn đăng nhập (xem kết quả lượt Chrome gần nhất; quá 24 giờ không có lượt nào thì chạy một lượt đọc nhẹ) | Hằng ngày | Đèn đỏ + hướng dẫn; báo người cài đặt |
| Cảnh báo của Facebook | Mỗi lượt Chrome | Dừng, nghỉ 6 → 24 → 72 giờ, đèn đỏ |
| Hạn mức Claude (công cụ xem hạn mức) | Mỗi bước lớn | Dùng quá 80% hạn mức tuần thì hoãn việc không gấp, báo người cài đặt |
| Tín dụng Flow trước và sau mỗi lượt | Mỗi lượt | Tự ngắt Flow 24 giờ, chuyển sang FFmpeg |
| Hạn đăng nhập Claude | Hằng tuần | Chưa có cách kiểm vì VPS không có lệnh `claude`; cần tìm cách khác |

**Giữ máy ổn định:**

- tắt chế độ ngủ;
- giờ cập nhật Windows nằm ngoài các khung chạy (ví dụ 02:00–04:00 thứ Ba);
- tắt tự cập nhật Claude Desktop; người cài đặt cập nhật tay lúc bảo trì, khi app đã đóng.

**Còn hai điều chưa kiểm chứng**, phải thử ở giai đoạn 0:

- Chrome có chạy tiếp được không khi ngắt kết nối Remote Desktop;
- Claude Desktop có ổn định trên Windows Server 2022 không.

### Dùng lại phần lớn lõi, làm mới năm mảnh

| Mảng | Dùng lại | Làm mới |
|---|---|---|
| Trang ba thẻ | `PortalV2App`, `MobileBottomNav`, `CeoChatPanel`, `DecisionResolverCard` + `FileShelf`, đăng nhập bằng link có mã, đường hầm `tu-xa.ps1` | Bố cục ba thẻ làm trang mặc định; đèn ba màu; thẻ xem trước giống Facebook; trang Kết quả; lọc tin máy khỏi Nhắn AI; địa chỉ riêng cho từng thẻ; bật đường hầm có địa chỉ cố định |
| Một chỗ duyệt | `/api/decisions/verdict`, sổ `DECISIONS.md`, câu hỏi gửi lên web | **Sổ `owner_approvals`** (chỉ web và hook được ghi); mọi chỗ duyệt cũ (Kanban cột 4, trang Cần duyệt, trò chuyện) đọc cùng sổ này; lời duyệt trên web là lời duyệt hợp lệ duy nhất |
| Kích hoạt tuần | Hàng đợi Trực ban, hook đánh thức, người gác `AI-Office-Desktop`, `register-tasks.ps1`, khai báo lịch trong `lich-chay.md` | Các tác vụ Windows của vòng tuần; lệnh tự chứa cho từng bước; người gác kiểm tệp kết quả |
| Lập kế hoạch và viết bài | `lich-noi-dung-tuan`, `bai-dang-mang-xa-hoi`, `bien-tap-giong-that`, `ngan-hang-hook`, `tuyen-noi-dung`, `verify_vietnamese_copy` | Ghi "Vì sao có bài này" và màu rủi ro vào từng dòng; bộ lọc từ khoá ép nhóm đỏ |
| Video | `dung-video-khung-doc` (FFmpeg, đã chạy thật), `dung-video-flow` (trần tín dụng, thử C01 trước), `ai-office video ban-dang`, kho video trên web | Sửa `tools/flow.md` theo mô hình mới; giọng FPT.AI cho bản đăng; trần tín dụng theo tuần; cổng kiểm đủ mục; kiểm vị trí phụ đề |
| Đăng | Quy trình trong `/dang-da-kenh-tu-dong`, thiết kế D2 ở docs/26 §6, `geo_publisher` (đường nháp qua Postiz) | **Vai `dang-bai` + skill hẹn giờ Business Suite**; **hook chặn thao tác ghi của Chrome**; khoá một phiên giữ Chrome; thẻ "Gửi bài để tôi tự đăng"; đường API (giai đoạn 3) |
| Đo và học | `bao-cao-kenh`, `doc-pheu-kpi`, cột "Giờ đăng tốt", cột Kết quả của ngân hàng hook | **Bước đọc số qua Chrome → CSV**; bảng số liệu kênh; chấm điểm loại bài; đổi ngưỡng mẫu cho Trang nhỏ; giao việc đọc số cho bộ não Sonnet thay vì Haiku |
| Tin cậy | `trust_exp.py`, `promote_trust_level`, cầu chì hạ cấp | Mức duyệt theo loại bài; lô có mã băm; quy tắc lên/xuống; thanh tiến độ; đo thời gian duyệt |
| Báo tin | Bot Telegram | Kênh riêng cho người cài đặt; tin tuần gộp kết quả + lô; Zalo OA sau |
| Trang cũ | Sơ đồ, Kanban, 2D/3D, wiki, tài chính | Nút "Xem văn phòng AI"; link từ từng bài sang phiếu |

**Lưu ý điều phối:** docs/26 §7 đánh dấu nhiều tệp đang có phiên khác sửa (`office_hook.py`, `server.py`, `portal-v2`, `workspace_manager.py`), nên phải xếp thứ tự làm để tránh đụng nhau. Ba skill TTA ở mức máy (`~/.claude/skills`) đang đè skill cùng tên của công ty ([docs/26](C:/Code/VanPhongAI/docs/26-thiet-ke-video-va-dang-bai.md)). Phải dọn trước khi giao khách.

### Lộ trình: bản khách đầu chỉ cần Mức 1, một chỗ duyệt và đường FFmpeg

Đầu tiên là dọn trải nghiệm, chứ không phải thêm tính năng. Lý do: lần chạy thật trên all1 hỏng vì chủ bị kéo vào việc kỹ thuật và vì có ba chỗ duyệt lệch nhau, chứ không phải vì thiếu khả năng.

Trang Kết quả chưa cần có vào ngày cài, vì số liệu thật chỉ có sau bài đầu tiên 72 giờ. Nhờ vậy, bản khách đầu có thể chia làm hai nửa.

| Giai đoạn | Khi nào | Làm gì | Xong khi |
|---|---|---|---|
| **0 · Thử tay** | 09–11/12 | Trên một Trang phụ, từ một đoạn chat trên VPS: (1) tạo bài ảnh và hẹn giờ trong Business Suite; (2) tạo thước phim 9,0–9,5 MB và hẹn giờ; (3) xem trình soạn có công tắc nhãn AI không, ô chọn tệp có nằm trong khung nhúng không; (4) đọc số ở tab Đã đăng bằng cách lấy chữ trên trang; (5) khởi động lại Chrome, ngắt Remote Desktop rồi xem chuyện gì xảy ra; (6) tạo 1 clip Flow khung dọc bằng Veo 3.1 Lite và Omni 1.2 | Biết chắc video đi đường Chrome hay phải đi đường dự phòng; ghi kết quả vào docs/26 |
| **1a · Ngày cài khách đầu** | 12–19/12 | Trang ba thẻ (Tuần này + Nhắn AI + đèn); sổ `owner_approvals` + hook chặn Chrome; mọi chỗ duyệt đọc một sổ; quy tắc "không bao giờ nhờ chủ shop việc kỹ thuật" (ghi vào luật chung + hồ sơ CEO; việc đó tự chuyển sang kênh người cài đặt); vai `dang-bai` hẹn giờ trong Business Suite; vòng tuần qua tác vụ Windows; video FFmpeg từ ảnh thật; bài ảnh và chữ; Telegram; Mức 1 cho mọi bài; thẻ "Gửi bài để tôi tự đăng" | Tuần đầu: ít nhất 5 bài lên đúng hẹn; **0 bài lên khi chưa duyệt**; 0 lần chủ shop bị nhờ việc kỹ thuật |
| **1b · Trước báo cáo tuần đầu** | Ngày 5–7 sau khi cài | Bước đọc số hằng ngày → CSV; Kết quả bản 1 (4 ô số + bài tốt/kém + quy tắc lời lẽ); người gác kiểm tệp kết quả | Báo cáo Chủ nhật đầu tiên ra đúng giờ, không cần người cài đặt sửa |
| **2 · Duyệt theo tuần và học** | Tuần 2–6 của khách | Lô có mã băm; quy tắc lên/xuống mức + thanh tiến độ; tô chữ rủi ro; chấm điểm loại bài; Kết quả bản 2 (biểu đồ, mức chắc chắn); Flow chạy thật với trần tín dụng tuần; giọng FPT.AI; link mở thẳng từng thẻ | Khách lên Mức 2 khi đủ điều kiện; tỉ lệ duyệt không sửa được đo |
| **3 · Tự động hơn và dự phòng** | Sau tuần 6 | Mức 3 cho bài xanh (sau khi chủ dự án đổi luật); đường API Meta (đăng; đọc số khi Trang có từ 100 lượt thích); Zalo OA; nút cập nhật trên web; kiểm sức khoẻ Trang hằng tuần | Chủ shop chỉ còn xem kết quả và duyệt bài đỏ |

Nếu 1a không kịp, cắt từ dưới lên, giữ lại theo thứ tự ưu tiên:

1. Sổ duyệt + hook chặn (không có cái này thì không được đăng gì).
2. Một chỗ duyệt.
3. Thẻ Tuần này có xem trước.
4. Vai hẹn giờ.
5. Telegram.

Video có thể bắt đầu bằng 2 video FFmpeg mỗi tuần.

### Danh sách việc của người cài đặt tại chỗ

Nguyên tắc: **mọi việc AI từng nhờ chủ dự án làm trên all1 đều nằm trong bảng này**. Phần nào lặp lại được thì đưa vào bản cập nhật, để chủ shop không bao giờ gặp.

| Bước | Việc | Đạt khi |
|---|---|---|
| Trước khi đến | Cài bản đóng gói; dọn skill TTA mức máy; chạy `upgrade-company` cho hồ sơ vai (không sửa tay); chép phông và logo vào bộ nhận diện của khách; cài và đăng ký MCP; khởi động lại Desktop sau khi thêm kết nối | Lệnh kiểm sẵn sàng báo đủ; không còn việc "chờ chủ" |
| Máy | Windows tự đăng nhập sau khởi động lại; tắt ngủ; đặt giờ cập nhật Windows; tắt tự cập nhật Desktop; đăng ký tác vụ vòng tuần và người gác | Khởi động lại VPS → mọi thứ tự lên, đèn xanh trong 10 phút |
| Claude | Khách tự mua gói (khuyến nghị Max), tự đăng nhập Desktop; ghim bộ não cho từng vai; chế độ quyền cho phiên nền; bấm "Mở đội ngay" một lần | Trực ban có nhịp tim; một lệnh thử từ web được trả lời |
| Chrome | Hồ sơ riêng chỉ dùng cho Trang này, không cài tiện ích khác; tiện ích Claude đăng nhập cùng tổ chức; cho phép sẵn business.facebook.com | Một lượt đọc thử Business Suite chạy không hỏi |
| Facebook | Chủ shop tự gõ mật khẩu và mã hai lớp (người cài đặt không cầm); kiểm vai trò "Toàn quyền" hoặc "Nội dung" trên Trang; đặt giao diện tiếng Việt | Business Suite mở đúng Trang |
| Video | Tài khoản Google AI Plus đứng tên khách, đăng nhập Flow trong TTA VideoFlow (chế độ cửa sổ); khoá FPT.AI; dựng thử 1 video từ ảnh thật của shop | Video thử qua cổng kiểm; chủ shop xem trên điện thoại |
| Hồ sơ shop | Một bảng sản phẩm và giá duy nhất; giọng văn; "những điều không được nói"; ngành hàng đặc biệt (thực phẩm bảo vệ sức khoẻ, mỹ phẩm, thuốc → bài nhắc công dụng luôn đỏ); kho ít nhất 20 ảnh và vài clip quay dọc do shop tự chụp; lời đồng ý dùng ảnh khách (có chữ ký); mục tiêu chính (người theo dõi hay khách hỏi mua); khung giờ | Wiki hồ sơ có đủ; không mục giá nào "chưa có dữ liệu" |
| Chạy thử thật | Hẹn giờ một bài ảnh lên Trang thật (chủ shop đồng ý nội dung); kiểm tab Đã lên lịch; xem bài lên đúng giờ | Bài lên; sổ đăng có dòng |
| Điện thoại | Mở link có mã, thêm vào màn hình chính, bật chữ to; người cài đặt ghép Telegram cho chủ shop (chủ không phải chạy lệnh) và gửi tin thử; ghép kênh riêng của người cài đặt | Chủ shop nhận tin thử và mở thẳng đúng thẻ |
| Dạy (15 phút) | Chủ shop tự bấm Đồng ý một thẻ; Sửa một thẻ bằng lời; mở Kết quả mẫu; nhắn AI một câu (kèm một ảnh); bấm thử "Tạm dừng" rồi "Chạy lại"; xem đèn ba màu | Chủ shop làm được mà không cần nhắc |
| Nói rõ rủi ro | Giấy một trang, chủ shop ký: điều khoản Meta cấm truy cập tự động và rủi ro khoá tài khoản; nhãn AI; chủ shop chịu trách nhiệm nội dung đã đăng; tháng đầu số liệu chưa đủ để kết luận; không đưa mật khẩu hay mã cho ai, kể cả bên cài đặt | Có chữ ký |
| Bàn giao | Thẻ nhớ ba dòng ("Xanh là ổn, vàng là cần anh/chị bấm, đỏ là gọi em"); số người cài đặt trong nút Gọi hỗ trợ; tất cả loại bài ở Mức 1 | Đèn xanh lúc ra về |
| Tuần đầu (từ xa) | Người cài đặt xem đèn mỗi ngày; đọc lô đầu tiên trước khi gửi chủ shop; ghi lại mọi lần AI định nhờ chủ shop việc kỹ thuật để đưa vào bản cập nhật | Báo cáo Chủ nhật đầu tiên ra đúng giờ |

### Mười hai quyết định chủ dự án cần chốt

| # | Quyết định | Khuyến nghị | Nếu chọn khác |
|---|---|---|---|
| 1 | Đăng bằng lịch hẹn giờ của Facebook hay đăng ngay khi duyệt (docs/26 câu 3) | Hẹn giờ, hai đợt mỗi tuần | Đăng ngay thì máy, Chrome và tiện ích phải sống đúng mỗi giờ đăng |
| 2 | Không duyệt thì sao | Không đăng | Tự đăng thì nhanh hơn nhưng trái pháp lý với bài đỏ, và mất lòng tin nếu sai |
| 3 | Sửa luật chung mục 8 để có "một mã duyệt cho cả lô, kèm mã băm từng bài" | Đồng ý | Không có Mức 2; chủ shop phải bấm 6 lần mỗi tuần |
| 4 | Có làm Mức 3 (tự đăng bài xanh) không | Có, nhưng để sau tuần 6, bằng "lời duyệt thường trực" theo từng loại xanh, chủ shop thu hồi được | Mức 2 là trần, chủ shop vẫn bấm mỗi tuần một lần |
| 5 | Đổi "mỗi lượt Flow một lời duyệt" thành trần tín dụng theo tuần | Đồng ý, duyệt cùng lô | Chủ shop phải duyệt tín dụng nhiều lần mỗi tuần |
| 6 | Giọng đọc cho bản đăng | FPT.AI; edge-tts chỉ cho bản nháp | Dùng edge-tts thì có rủi ro điều khoản Microsoft |
| 7 | Kênh báo tin | Telegram ngay; Zalo OA khi có OA xác thực | Zalo ngay thì phải xác thực OA và duyệt mẫu tin |
| 8 | Dự phòng video khi Chrome không tải được | "Gửi bài để tôi tự đăng" ngay; dựng đường API ở giai đoạn 3, hoặc sớm hơn nếu giai đoạn 0 thất bại | Chỉ có API thì phải tạo ứng dụng Meta ngay lúc cài |
| 9 | Ai xử lý khi Facebook trên VPS bị đăng xuất hoặc bắt xác minh (chỉ chủ shop được nhập mật khẩu) | Người cài đặt chuẩn bị sẵn ứng dụng điều khiển từ xa trên điện thoại chủ shop, kèm hướng dẫn có hình; hoặc cài trên máy tính tại cửa hàng | Không chốt thì mỗi lần đăng xuất là một lần đến tận nơi |
| 10 | Người cài đặt có đọc trước lô của hai tuần đầu không | Có, với khách đầu | Lô đầu lỗi sẽ làm hỏng ấn tượng ban đầu |
| 11 | Gỡ ba skill TTA mức máy, chọn Trang phụ để thử giai đoạn 0 (docs/26 câu 4) | Gỡ; dùng Trang phụ của dự án | Skill TTA tiếp tục đè skill công ty |
| 12 | Nhờ luật sư xem bộ "những điều không được nói" và quy định khuyến mại trước khi bán rộng | Có, trước khách thứ ba | Mọi bài có giá vẫn đỏ, nhưng khuôn chữ có thể sai luật |

## Kết luận

Sản phẩm thật ở đây không phải "AI viết bài". Phần AI viết bài đã gần đủ. Sản phẩm thật là **một lớp vỏ bảo đảm** quanh một đường đăng mong manh, cộng một mô hình tin cậy mà chủ shop hiểu được. Hai lựa chọn nhỏ đổi được bản chất bài toán:

- **Dùng lịch hẹn giờ của chính Meta** biến việc phải chạy đúng giờ thành việc làm theo đợt.
- **Đo người duyệt chứ không chỉ đo AI** biến cổng duyệt từ thủ tục thành thứ có ý nghĩa.

Bài học từ all1 còn quan trọng hơn mọi nghiên cứu bên ngoài. Mỗi lần AI nhờ chủ làm việc kỹ thuật là một lỗi của bộ cài, không phải của chủ. Đếm những lần đó, đưa từng lần vào danh sách của người cài đặt hoặc vào bản cập nhật, là thước đo tiến độ đúng nhất cho tới khách thứ năm.

Hai điều nên nói thẳng với khách ngay từ đầu, vì chúng định hình kỳ vọng:

1. **Rủi ro pháp lý lớn nhất nằm ở kênh đăng, không ở nội dung.** Truy cập tự động trái điều khoản Meta, nên đường API không phải "kế hoạch B" mà là đích đến. Khi Trang vượt 100 lượt thích, chuyển phần đăng sang API, giữ phần đọc số qua giao diện, là cấu hình an toàn nhất.
2. **Giá trị của tháng đầu là đều đặn và tiết kiệm thời gian, không phải "AI biết bài nào hay".** Với 6 bài mỗi tuần, máy cần khoảng 10 tuần mới khá chắc về bất kỳ loại bài nào. Bán sản phẩm theo lời hứa đó, chứ không theo lời hứa tăng trưởng nhanh.
