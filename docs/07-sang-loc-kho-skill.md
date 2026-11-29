# Sàng lọc kho skill và nguồn mở

Tài liệu này dành cho chủ dự án. Nó gom ba bản thẩm định (R1 marketing và đội agent, R2 dựng video và âm thanh, R3 thiết kế và web) thành một bảng quyết định: thứ gì dùng, dùng bằng cách nào, thứ gì bỏ.

Ngày thẩm định: 2026-11-29. Cách thẩm định: chỉ đọc trang giới thiệu, cây thư mục, file giấy phép và một số file skill. Không cài, không chạy, không clone bất cứ thứ gì. Mọi câu "chạy được", "nhanh", "chất lượng tốt" bên dưới là lời của chính dự án đó, chưa ai đo.

Bản rút gọn cho CEO AI của từng công ty nằm ở `plugins/all1-company/templates/brain/doi-ngu/kho-skill-ngoai.md`.

## 1. Kết luận trong 10 dòng

1. Danh sách gốc có 87 link: 74 repo GitHub, 2 skill con của một repo đã có, 9 trang web và 2 link Facebook.
2. Dùng được 23 link: 14 link phỏng theo ý tưởng vào gói, 9 link để chủ tự cài thêm khi cần.
3. 21 link chỉ để tham khảo. 20 link là công cụ cho đội phát triển gói, không cho vai nào của công ty.
4. 13 link không dùng. 8 link chưa thẩm định (một link 404, hai link Facebook không đọc được, năm link thiếu dữ liệu).
5. Ngoài danh sách gốc, R1 tìm thêm 19 repo để bù chỗ thiếu. Hai repo trong đó đạt hạng A: `boringmarketer/boring-marketing-skills` và `mhfed/vn-law-check`.
6. Cách đưa vào gói chỉ có hai: viết lại bằng lời của gói rồi ghi nguồn trong `THIRD-PARTY-NOTICES.md`, hoặc để chủ tự cài như phần mềm riêng. Gói không đóng kèm mã của ai.
7. Mọi thứ cài thêm là việc thuộc cổng duyệt. Chủ tự cài. CEO AI và nhân sự AI không cài.
8. Đợt sàng lọc sinh ra hai vai module mới: `web-seo` (7 skill) và `san-xuat` (3 skill).
9. Bốn việc không có nguồn dùng được, gói phải tự viết: Shopee, Zalo OA chăm khách, livestream bán hàng, TikTok Ads.
10. Năm việc đáng làm trước, theo thứ tự:
    - Viết thân skill cho vai `web-seo` theo `Nutlope/hallmark`, `plannotator/effective-html`, `thedaviddias/Front-End-Checklist`, `heydamir/unslop`, `AgriciDaniel/claude-seo`, `boringmarketer/boring-marketing-skills`.
    - Chạy thử đường dựng của vai `san-xuat` (HyperFrames cộng ZeroTTS, và FFmpeg thuần) trên chiếc máy Windows yếu nhất dự kiến hỗ trợ.
    - Làm dày lớp pháp lý của `cong-kiem-duyet` bằng danh sách kiểm của `mhfed/vn-law-check`, sau khi một người có chuyên môn đối chiếu số hiệu văn bản.
    - Viết thân skill cho các vai module từ 10 skill chưa dùng của `coreyhaines31/marketingskills` (bán hàng, đo lường, quy kết, thử A/B).
    - Mượn cách hỏi theo vòng của `mattpocock/skills` cho `phong-van-thuong-hieu`, và cập nhật `THIRD-PARTY-NOTICES.md` cho mọi nguồn mới.

## 2. Bốn nhóm

Hạng A: nên đưa vào ngay. Hạng B: để sau. Hạng C: không. Cột "Cách đưa vào" dùng bốn số: 1 phỏng theo ý tưởng và ghi nguồn; 2 cài thêm tuỳ chọn; 3 chỉ tham khảo; 4 không dùng.

### Nhóm 1. Dùng được, đã hoặc sẽ phỏng theo vào gói

Phỏng theo nghĩa là viết lại bằng tiếng Việt, theo dạng thức skill của gói, không chép câu chữ. Không cần cài gì trên máy.

| Repo hoặc link | Là gì | Giấy phép | Dùng cho vai nào, việc gì | Cách đưa vào | Rủi ro chính |
|---|---|---|---|---|---|
| coreyhaines31/marketingskills | 53 skill marketing viết bằng Markdown | MIT | 13 skill đã phỏng theo, gồm `marketing-psychology`. Lấy tiếp: `sales-enablement` (`sale-cskh`, `san-pham-dao-tao`), `analytics`, `attribution`, `ab-testing` (`so-lieu`, ba vai quảng cáo), `conversion-tracking` (`tech`), `copy-editing` (`leader`), `referrals` (`seeding`). `ai-seo` để sau | 1, hạng A | Thiên về SaaS phương Tây. Luật trong `sms`, `cold-email` là luật Mỹ. Không lấy `marketing-council` (giả lập người thật có tên), `prospecting`, `cold-email` (nhắn lạnh) |
| AgriciDaniel/claude-seo | Plugin SEO: 29 skill con, có SEO địa phương, schema | MIT; riêng `seo-flow` kèm nội dung CC BY 4.0 | `web-seo`: phỏng ba skill thuần chữ `seo-local`, `seo-schema`, `seo-page` thành danh sách kiểm | 1 cho bản nền, hạng A. Cả plugin: xem nhóm 2 | Số thống kê trong skill là số của Mỹ, chưa kiểm, không chép như sự thật. Không lấy `seo-competitor-pages` |
| mattpocock/skills | Bộ skill nhỏ; nhóm `productivity` dùng được ngoài lập trình | MIT | `ceo`: cách hỏi theo vòng (`grilling`) cho `phong-van-thuong-hieu`, `lap-ke-hoach-muc-tieu`, `de-xuat-doi-hinh`; bảng hỏi gửi người thứ ba; bàn giao bằng con trỏ cho `ban-giao-all1` | 1, hạng A | `grilling` hỏi tới khi hết câu: phải đặt trần số vòng. Nhóm `in-progress` chưa ổn định |
| Nutlope/hallmark | Skill dựng và làm lại trang web theo 16 luật sàn | MIT | `web-seo`: khung chính của `ke-hoach-trang-dich`, `dung-trang-dich`, `lam-moi-trang-hien-co` | 1, hạng A | 50 chủ đề dựng sẵn: bộ nhận diện đã duyệt phải thắng. Có script thêm hook và script tạo ảnh trả phí: không bật |
| plannotator/effective-html | Tám skill về file HTML tự đủ: tài liệu một trang, khung dây, sơ đồ | MIT | `media`: bản phác banner bằng HTML. `web-seo`: khung dây hai hướng. `ceo`: bước xuất HTML của `xuat-tai-lieu` | 1, hạng A | Bỏ quy tắc nhúng phông (phông đủ dấu tiếng Việt rất nặng). Hai skill ghi là chép từ một kho không có giấy phép: không phỏng hai skill đó |
| thedaviddias/Front-End-Checklist | 386 luật kiểm chất lượng trang web | MIT | `web-seo`: chọn 30 đến 40 luật cho `soat-trang-truoc-khi-dang` và `seo-co-ban-trang-thuong-hieu` | 1, hạng A | Không cài plugin: nó nối máy chủ ngoài và gửi mã, đường link đi |
| heydamir/unslop | Skill sửa giao diện "trông như AI làm" | CC BY 4.0 | `media`: năm dòng định hướng cho `bo-nhan-dien-thuong-hieu`, danh sách dấu hiệu cho `anh-bai-dang-banner`. `web-seo`: `lam-moi-trang-hien-co` | 1, hạng A, bắt buộc ghi công | Phải ghi tên tác giả, link kho, và câu "đã sửa đổi" ở mọi bản phỏng theo. Bỏ lượt viết lại câu chữ |
| nextlevelbuilder/ui-ux-pro-max-skill | Bộ skill thiết kế, có skill con `banner-design` | MIT | `media`: vùng an toàn, một lời mời, bản phác đúng kích thước cho `anh-bai-dang-banner` | 1 cho `banner-design`, hạng B. Kho dữ liệu: chỉ tham khảo | Không chép bảng kích thước. Quy tắc "chữ dưới 20%" của Meta chưa kiểm lại |
| ScrapeCreators/social-media-research-skills | 13 skill nghiên cứu mạng xã hội trên API trả tiền | MIT | `nghien-cuu`: cách nhóm bình luận, mổ xẻ quảng cáo đang chạy. `content`: bài vượt đường cơ sở của chính kênh | 1 cho phương pháp, hạng B. Không lấy đường dữ liệu | Dịch vụ cào của bên thứ ba, nền tảng thường cấm cào. Bình luận có tên người viết |
| Jakeschincariol/youtube-agent-skill | 11 skill vận hành kênh YouTube | MIT | `content`: 21 công thức câu mở đầu cho `ngan-hang-hook`. `social`: bốn chồng bình luận cho `phan-loai-binh-luan` | 1, hạng B | Gợi ý dùng yt-dlp: thay bằng danh sách nhập tay. Điểm chấm hook là ước lượng trên tiếng Anh |
| blogminhquy/javis-os | Nền "đội nhân sự AI" tự host của tác giả Việt | MIT | `ceo`, `leader`: bốn skill giữ bộ não (`ingest-source`, `lint-wiki`, `query-wiki`, `notes`) | 1 cho bốn skill, hạng B. Nền và kênh Zalo cá nhân: không dùng | Zalo cá nhân dùng API không chính thức, chính repo cảnh báo bị khoá. Chatbot tự trả lời khách trái luật của gói |
| affaan-m/ECC | Hệ harness cho agent lập trình, 328 skill | MIT | Chọn lọc: `brand-discovery`, `brand-voice` (`ceo`, `leader`), `operator-approval-loop` (cổng duyệt), `growth-log` (sổ bài học) | 1 cho skill chọn lọc, hạng B. Không cài cả bộ | Hook can thiệp sâu. Có skill tự đăng bài, cào dữ liệu: không lấy |
| chanktb/any2video | Skill biến bài viết thành video dọc có lời đọc tiếng Việt | MIT | `san-xuat`: thứ tự đọc lời trước, đo thời lượng thật, khoảng lặng giữa câu, phụ đề ASS | 1, hạng B | Dự án một người, 4,5 tháng chưa đẩy mã. edge-tts là dịch vụ không chính thức. Có đường nhân bản giọng |
| cclank/lanshu-create-ai-presenter-video | Skill làm video giảng giải, có người dẫn ảo | MIT | `san-xuat`: cờ xác nhận quyền hình ảnh, báo giá trước lệnh trả phí, dừng sau 3 lần hỏng, khoá lời trước khi làm hình | 1, hạng B | Phần gắn mặt và nhân bản giọng: chỉ với người đã ký cho phép. Không lấy phần đó |

Hai link trong danh sách gốc, `marketing-psychology` và `ai-seo`, là skill con của `coreyhaines31/marketingskills`. Không tính thành repo riêng.

Repo R1 tìm thêm, cũng thuộc nhóm phỏng theo:

| Repo | Là gì | Giấy phép | Dùng cho vai nào, việc gì | Cách đưa vào | Rủi ro chính |
|---|---|---|---|---|---|
| boringmarketer/boring-marketing-skills | 32 skill, có nhóm cho doanh nghiệp địa phương | MIT | `web-seo`: `ho-so-google-doanh-nghiep`, `xin-va-tra-loi-danh-gia`. `sale-cskh`: trả lời khách nhanh. `so-lieu`: đo quảng cáo có thêm khách thật không | 1, hạng A | Bối cảnh Mỹ. Không lấy `meta-ads` (tự bật chiến dịch), `find-local-clients`, `pitch-the-fix` (nhắn lạnh) |
| mhfed/vn-law-check | Danh sách kiểm pháp lý Việt Nam: dữ liệu cá nhân, thương mại điện tử, quảng cáo, minh bạch AI | MIT kèm ghi chú về văn bản luật | `leader`: `cong-kiem-duyet`. `seeding`, `sale-cskh`, `san-pham-dao-tao`, `tech`: câu hỏi phải đặt cho chủ | 1, hạng A | Không thay luật sư. Số hiệu văn bản chưa đối chiếu bản gốc. Luật đổi nhanh |
| feichanggege/ecommerce-visual-copywriting-skill | Một skill lập phương án ảnh sản phẩm cho sàn | MIT | `media`, `san-pham-dao-tao`: bộ ảnh sản phẩm trên sàn | 1, hạng B | Tiếng Trung, ví dụ theo Amazon. Mới đọc README |
| CosmoBlk/email-marketing-bible | Một skill email, có cổng chặn gửi | MIT | `sale-cskh`, `content`: chuỗi chào mừng, sau mua, kéo khách cũ | 1, hạng B | Luật trích dẫn là của Mỹ, Âu, Úc. Email không phải kênh chính ở Việt Nam |
| Jakeschincariol/closer-skill | 11 skill bán hàng | MIT | `sale-cskh`: theo đuổi ba lần, dừng ở lời từ chối đầu tiên; kéo khách cũ | 1, hạng B | Viết cho agency B2B. `prospector` là email lạnh: không lấy |
| yanhua1010/self-media-content-workflow | 10 skill quy trình nội dung, năm cổng duyệt | MIT | `content`, `social`: đường cơ sở so sánh, gói đăng có phiên bản | 1, hạng B | Bỏ hai skill tự tải lên nền tảng. Nền tảng chủ yếu của Trung Quốc |
| aaron-he-zhu/aaron-marketing-skills | 120 skill marketing, 8 skill "protocol" | Apache-2.0 | Sổ đồng ý và sổ lời quảng cáo cho `brain/wiki/bang-chung.md`; nhịp ngân sách cho vai quảng cáo | 1, hạng B | Trùng nhiều với marketingskills. Mới đọc README |

### Nhóm 2. Cài thêm tuỳ chọn, chủ tự cài

Gói không chứa mã của các phần mềm này. Chủ hoặc người rành máy do chủ chỉ định tự cài. Nhân sự AI chỉ kiểm máy và báo thiếu gì.

| Repo hoặc link | Là gì | Giấy phép | Dùng cho vai nào, việc gì | Cách đưa vào (cần gì trên máy, phải tắt gì) | Rủi ro chính |
|---|---|---|---|---|---|
| heygen-com/hyperframes | Khung dựng video bằng HTML: chụp từng khung bằng Chrome không đầu, FFmpeg nén ra MP4 | Apache-2.0 | `san-xuat`: công cụ dựng chính của `dung-video-khung-doc` | 2, hạng A. Cần Node.js 22 trở lên, FFmpeg trên PATH, Chrome không đầu do CLI tải. Phải chạy `npx hyperframes telemetry disable`, ghim phiên bản CLI. Không nạp skill `media-use` và `reverse-any-video` | Telemetry bật sẵn. `media-use` dặn agent thúc đăng nhập HeyGen và không nêu giá. Lệnh `share`, `publish` đưa dự án lên mạng: không dùng với nội dung của khách |
| zeroweight-ai/ZeroTTS | Mô hình đọc tiếng Việt chạy CPU, 8 giọng mẫu | MIT cho mã và trọng số | `san-xuat`: giọng mặc định của `doc-loi-tieng-viet` | 2, hạng A. Cần Python 3.9 trở lên, `pip install zerotts`, khoảng 900 MB trọng số tải lần đầu. Không dùng đường nhân bản giọng qua nền tảng web | Nguồn gốc 8 giọng mẫu và dữ liệu huấn luyện không được nêu. Bản 0.1.5 còn ghi Beta. Chưa xác minh chạy trên Windows |
| microsoft/playwright-cli | Công cụ dòng lệnh điều khiển trình duyệt | Apache-2.0 | `web-seo`: xem trang ở 390, 768, 1440 px, chụp ảnh làm bằng chứng | 2, hạng B. Cần Node 20 và `@playwright/cli`. Không bật chế độ giữ cookie đăng nhập | Có lệnh chạy mã tuỳ ý. Trang lạ có thể chứa câu ra lệnh. Chỉ mở trang của thương hiệu |
| GoogleChrome/modern-web-guidance | Khoảng 210 bài hướng dẫn nền web hiện đại, tra bằng CLI | Apache-2.0 cho mã, CC BY 4.0 cho bài | `web-seo`: tra cách làm đúng biểu mẫu, ảnh đầu trang | 2, hạng B. Cần Node 22. Phải đặt `DISABLE_TELEMETRY=1`. Chỉ bật cho vai `web-seo` | Gửi số liệu dùng về Google, gồm câu truy vấn. Dòng mô tả ép chạy trước mọi việc HTML. `@latest` kéo mã mới mỗi lần |
| AgriciDaniel/claude-seo (cả plugin) | Xem nhóm 1 | MIT | `web-seo`: 47 phép kiểm tự động trên file đã lưu, khi trang có nhiều trang con | 2. Cần Python 3.11 đến 3.14, Chromium do `/seo setup` tải. Xét hook trước khi cài. Không bật phần mở rộng trả phí | Hook chạy sau mọi lệnh ghi file của cả phiên, ảnh hưởng mọi vai. Phần mở rộng gửi tên miền tới dịch vụ ngoài |
| Leonxlnx/taste-skill | Skill dựng trang web công ty từ bộ khung có sẵn | MIT | `web-seo`: bộ khung dựng sẵn và cổng kiểm 5 bề rộng | 2, hạng B. Cần Node 22, Chrome hoặc Edge. Hook Stop phải được chủ duyệt | Skill tự gắn hook Stop chờ tới 600 giây. Cho phép giả định giờ mở cửa và giá: trái luật chống bịa. Kho kèm ảnh và logo của bên khác |
| tt-a1i/archify | Skill đổi mô tả thành sơ đồ tương tác | Apache-2.0 | `so-lieu`, `tech`, `web-seo`: sơ đồ trong báo cáo | 2, hạng B. Cần Node, Chrome. Đặt `[archify explainer: on-demand]` và `ARCHIFY_UPDATE_CHECK_DISABLED=1` | Mặc định tự làm thêm trang. Gọi mạng kiểm bản mới. README mời cài theo file lấy từ mạng |
| scenario-labs/skills | Khoảng 180 skill tạo ảnh, video, âm thanh qua máy chủ Scenario | MIT cho skill; dịch vụ có điều khoản riêng | `san-xuat`: tạo 3 đến 5 hình khi chủ không có ảnh thật, sau khi báo giá | 2, hạng B. Cần tài khoản Scenario trả phí. Ghim commit. Không cài `scenario-reel-recast`, `scenario-fan-cam`, khớp môi, avatar | Tốn tiền theo lượt. Dữ liệu gửi lên dịch vụ ngoài. Điều khoản và giá chưa đọc |
| lemomo-ai/lemo-opuscar | Khoảng 100 phong cách phim ngắn làm bằng mã | Mã MIT; mọi file Markdown CC BY-NC 4.0 kèm quyền bổ sung | `san-xuat`: video đặc biệt (khai trương, kỷ niệm), không phải video hằng ngày | 2, hạng B. Cần Node 20, ffmpeg 7, Python 3.11. Không chép, không viết lại tài liệu của họ vào gói | Vướng CC BY-NC nếu gói đóng kèm hoặc viết lại. Thư viện tự cập nhật mã. Không có giọng và phông tiếng Việt sẵn |
| aistudio.google.com/generate-speech | Gemini TTS của Google | Điều khoản dịch vụ | `san-xuat`: giọng trả phí khi chủ có khoá API | 2, hạng B. Cần tài khoản Google, khoá API. Dùng hạn mức trả tiền cho nội dung của khách | Lời đọc gửi ra Google. Hạn mức miễn phí: dữ liệu bị dùng để cải thiện sản phẩm. Giá tăng gấp đôi từ 2027-01-01 |

Repo R1 tìm thêm, thuộc nhóm này: `duongxthanh/claude-zalo-skills` (MIT, nối Zalo OA qua API chính thức, cần Python 3 và tên miền đã xác thực). Chỉ dùng cho tin báo nội bộ, không cho AI tự trả lời khách. Repo một người làm, rất nhỏ.

### Nhóm 3. Chỉ tham khảo, và dành cho đội phát triển gói

Chỉ tham khảo: đọc để lấy một ý, không đưa vào gói, không cài cho khách.

| Repo hoặc link | Là gì | Giấy phép | Dùng cho vai nào, việc gì | Cách đưa vào | Rủi ro chính |
|---|---|---|---|---|---|
| revfactory/harness | Meta-skill thiết kế đội agent, 6 mẫu kiến trúc | Apache-2.0 | Đội phát triển khi thiết kế gói; ý cho `vong-doi-skill` | 3, ghi nguồn nếu phỏng mẫu | Tài liệu tiếng Hàn. Số cải thiện là tác giả tự đo |
| vercel-labs/agent-skills | Bộ skill của Vercel, có bộ luật soát giao diện | Không có file giấy phép; README ghi MIT | `web-seo`: luật soát mã | 3 với kho này. 1 nếu lấy từ kho gốc `vercel-labs/web-interface-guidelines` có MIT | Thiếu văn bản giấy phép. Nhiều luật viết cho React |
| Jakeschincariol/linkedin-agent-skill | 11 skill cho LinkedIn | MIT | Ý phân loại bình luận cho `social` | 3 | Bộ humanizer nhằm né công cụ phát hiện AI: không dùng |
| f/prompts.chat | Thư viện prompt cộng đồng | Mã MIT, prompt CC0 | Không vai nào | 3 | Chất lượng không đều, có thể chứa câu lệnh cài cắm |
| trycompai/crm | CRM cho agent, có sổ bằng chứng | MIT | `sale-cskh`: ý sổ bằng chứng | 3 | Nặng. Làm giàu dữ liệu cá nhân cần soát theo luật Việt Nam |
| garrytan/gstack | Bộ skill đội kỹ sư ảo | MIT | Sáu câu hỏi của `office-hours` cho `phong-van-thuong-hieu` | 3 | Có skill sao cookie trình duyệt. Lệnh cài đòi sửa CLAUDE.md |
| cocoloop.cn | Diễn đàn tiếng Trung về agent | Không áp dụng | Không | 3 | Không kiểm được nguồn gốc và giấy phép từng skill |
| OpenMontageInc/OpenMontage | Hệ thống sản xuất video do agent điều phối | AGPL-3.0 | `san-xuat`: ý ước tính chi phí, hạn mức, tự soát sau dựng | 3 | AGPL: không đóng kèm, không chép mã hay câu chữ |
| HBAI-Ltd/Toonflow-app | App làm phim ngắn bằng AI | MIT | Không khớp video khung cố định | 3 | Bắt buộc khoá API trả phí. Tạo nhân vật người bằng AI |
| andyhuo520/digital-human-koubo | Skill làm người dẫn ảo từ một ảnh | MIT | Ý luật nhịp dựng, cổng báo giá | 3 | Gắn mặt và giọng người. Tốn tiền theo giây |
| mromidev/claude-animated-shorts | Skill phim hoạt hình dọc | MIT | Ý soát từng khung | 3 | Phong cách sao theo một kênh cụ thể. Cần card đồ hoạ |
| htdt/godogen | Skill dựng game và video bằng engine game | MIT | Lưu ý: tránh cảnh 3D, WebGL khi dựng không đầu | 3 | Cần card đồ hoạ. Có nhân bản giọng |
| lottiefiles.com | Kho hoạt hình vector | Lottie Simple License cho file công khai | Trang trí nhỏ trong khung video | 3 | Không đóng kèm file vào gói. File do người dùng đăng |
| shadergradient.co | Nền chuyển màu động bằng shader | Chưa rõ ở cấp kho mã | Không. Thay bằng nền CSS | 3 | Giấy phép chưa rõ. WebGL chậm trên máy không card |
| VoltAgent/awesome-design-md | Khoảng 84 file DESIGN.md "lấy cảm hứng" từ thương hiệu lớn | MIT cho phần biên soạn | `media`, `web-seo`: chỉ học cách chia 9 mục | 3 | Chép một file là bắt chước nhận diện của hãng khác. Phiếu "làm giống thương hiệu X" thì đặt `KẸT` |
| lnkiai/m3e-canvas | Bảng phác màn hình Material 3 | MIT | Đội phát triển | 3 | Có file chỉ dẫn viết cho trợ lý |
| web-infra-dev/midscene | Khung kiểm thử giao diện bằng lời | MIT | Đội phát triển | 3 | Gửi ảnh màn hình tới mô hình ngoài, tốn tiền |
| mvanhorn/cli-printing-press | Sinh CLI và MCP cho một API | MIT | Đội phát triển | 3 | Dò API không công bố. Cài bằng script tải từ mạng |
| threeui.com/browse | Thư viện thành phần Three.js | Bản cộng đồng MIT; bản Pro trả phí | `web-seo`, chỉ khi chủ muốn 3D | 3 | Nặng trên điện thoại |
| learning.atheros.ai/ui-components | Kho 357 mẫu giao diện | Điều khoản riêng, cấm đóng gói lại | Người thao tác tự lấy từng mẫu miễn phí | 3 | Có mẫu "lấy cảm hứng" từ thương hiệu khác |
| astryx.atmeta.com | Hệ thiết kế React của Meta | Kho MIT | Đội phát triển | 3 | Còn bản thử |

R1 tìm thêm, chỉ tham khảo: `nexscope-ai/eCommerce-Skills` (MIT, 162 skill sàn, mỏng, không có Shopee), `liuyapeng20060804-hub/dbs-live-commerce` (MIT, livestream, tiếng Trung, nguồn gốc chưa rõ), `xhoantran/scrapeio-agent` (MIT, ý soi người theo dõi ảo), `reputemap-com/review-skills` (MIT, gắn dịch vụ trả phí; giữ hai nguyên tắc: trả lời là bản nháp do người đăng, chỉ xin đánh giá trung thực).

Dành cho đội phát triển gói, không cho vai nào của công ty. Các dòng dưới đây chỉ xếp theo dòng mô tả trên GitHub. Chưa thẩm định chi tiết. Giấy phép là nhận diện của GitHub, chưa đọc file.

| Repo | Là gì, theo dòng mô tả | Giấy phép (GitHub nhận diện) | Ghi chú |
|---|---|---|---|
| DeusData/codebase-memory-mcp | Đồ thị mã nguồn cục bộ cho agent | MIT | Công cụ lập trình |
| colbymchenry/codegraph | Đồ thị tri thức mã nguồn | MIT | Công cụ lập trình |
| zzet/gortex | Máy phân tích mã cho agent | Apache-2.0 | Công cụ lập trình |
| oraios/serena | Bộ công cụ MCP cho lập trình | Chưa rõ (NOASSERTION) | Phải đọc giấy phép trước khi dùng |
| Graphify-Labs/graphify | Biến mã và tài liệu thành đồ thị tra cứu | Apache-2.0 | Công cụ lập trình |
| xerj-org/xerj | Máy tìm kiếm và MCP cho agent | Apache-2.0 | Công cụ lập trình |
| DietrichGebert/ponytail | Skill ép agent viết ít mã | MIT | Công cụ lập trình |
| obra/superpowers | Khung skill và phương pháp phát triển phần mềm | MIT | Công cụ lập trình |
| addyosmani/agent-skills | Skill kỹ thuật cho agent lập trình | MIT | Công cụ lập trình |
| ayghri/i-have-adhd | Skill ép agent trả lời gọn | MIT | Công cụ lập trình |
| earendil-works/pi | Bộ công cụ agent, CLI lập trình | MIT | Công cụ lập trình |
| cloudflare/security-audit-skill | Skill kiểm tra bảo mật nhiều pha | MIT | Dùng khi soát bảo mật gói |
| mukul975/Anthropic-Cybersecurity-Skills | 817 skill an ninh mạng | Apache-2.0 | Dùng khi soát bảo mật gói |
| grafana/k6 | Công cụ thử tải | AGPL-3.0 | Chỉ cài riêng, không đóng kèm |
| zabbix/zabbix | Giám sát hạ tầng | AGPL-3.0 | Chỉ cài riêng, không đóng kèm |
| filebrowser/filebrowser | Giao diện quản lý file | Apache-2.0 | Kho đã lưu trữ |
| FareedKhan-dev/rag-zero-hallucinations | Bài mẫu RAG | MIT | Tài liệu kỹ thuật |
| VectifyAI/PageIndex | Chỉ mục tài liệu cho RAG | MIT | Tài liệu kỹ thuật |
| HKUDS/LightRAG | Thư viện RAG | MIT | Tài liệu kỹ thuật |
| microsoft/generative-ai-for-beginners | Khoá học 21 bài | MIT | Tài liệu học |

Chưa thẩm định (8 link):

| Link | Lý do |
|---|---|
| friuns2/codex-mobile | GitHub trả 404 |
| codewiki.google | Chưa đọc, chưa có dữ liệu |
| tanweai/pua | Không rõ giấy phép. Chưa đọc |
| fdhhhdjd/MCP-STARTER-KIT | Không rõ giấy phép. Chưa đọc |
| HKUDS/DeepTutor | Apache-2.0 theo GitHub. App dạy học, chưa rõ có hợp vai nào |
| Shubhamsaboo/awesome-llm-apps | Apache-2.0 theo GitHub. Danh sách tổng hợp, chưa đọc từng mục |
| facebook.com/reel/27289015797434445 | Không đọc được. Cần chủ dự án mô tả lại |
| facebook.com/watch/?v=901348909005223 | Không đọc được. Cần chủ dự án mô tả lại |

### Nhóm 4. Không dùng

| Repo hoặc link | Giấy phép | Lý do một dòng |
|---|---|---|
| p-e-w/heretic | AGPL-3.0, kho đã lưu trữ | Công cụ gỡ rào an toàn của mô hình. Không dùng |
| crisng95/flowkit | MIT | Vượt cơ chế chống bot của Google Flow, gọi giao thức nội bộ, nguy cơ khoá tài khoản |
| Panniantong/Agent-Reach | MIT cho lõi | Cào bằng cookie phiên đăng nhập của người dùng, dùng trình duyệt chống phát hiện |
| hypit-ai/hypit | Apache-2.0 sửa đổi, cấm đóng kèm thương mại | Bản chất là sao chép video của người khác; không có hàng rào về quyền và chân dung |
| NdoleStudio/httpsms | AGPL-3.0 | AGPL không đóng kèm được; gửi SMS quảng cáo từ SIM cá nhân dễ vướng chống tin rác |
| debpalash/VoiceStudio | AGPL-3.0 | Công cụ nhân bản giọng; trọng số mặc định cấm thương mại; AGPL |
| JCodesMore/ai-website-cloner-template | MIT | Sao chép trang của người khác. Ngoại lệ duy nhất: chuyển trang cũ của chính thương hiệu khi đủ 5 điều kiện ở mục 4 |
| vstorm-co/agenticos | Apache-2.0 | Cần Docker, Postgres; trùng vai trò với chính gói |
| rohitg00/agentmemory | Apache-2.0 | Thêm kho nhớ thứ hai cạnh `brain/`; hook ghi lại mọi phiên, kể cả phiên có dữ liệu khách |
| Kanaries/pygwalker | Apache-2.0 | Cần Python và Jupyter; không hợp chủ doanh nghiệp nhỏ |
| Abhinav1004/Image2Code | Mâu thuẫn, không có file ở gốc | Ngừng từ 2024-07, giấy phép không rõ |
| anl331/goey-toast | MIT | Thành phần React, không liên quan việc của gói |
| Progerance/launchy | GPL-3.0 | Trang khởi động trình duyệt, không phải công cụ làm trang đích; GPL |

R1 tìm thêm rồi loại: `MuhammadAqip/shopee-skills` (dịch ngược chống gian lận của Shopee, giải captcha, không giấy phép), `bridgemekong/shopee-skill` (tự đăng link tiếp thị liên kết), `irinabuht12-oss/marketing-skills` và `Jhonhob/tiktok-shop-skills` (không giấy phép), `YannisKiefer/dark-psychology-skills` (thao túng tâm lý), `hyperfx-ai/marketing-skills` (tự dựng chiến dịch và bài đăng qua dịch vụ có tài khoản), `bradautomates/head-of-content` (quá 6 tháng không đẩy mã).

Một phần của repo đang dùng cũng bị loại: bộ humanizer của `linkedin-agent-skill`; skill `media-use` và `reverse-any-video` của hyperframes; `scenario-reel-recast` và `scenario-fan-cam`; trọng số OmniVoice (cấm thương mại); edge-tts cho hàng thương mại cho tới khi có căn cứ điều khoản.

## 3. Phân theo vai của công ty

| Vai | Skill của gói được bồi thêm từ nguồn nào | Việc còn thiếu nguồn |
|---|---|---|
| `ceo` | `phong-van-thuong-hieu`, `lap-ke-hoach-muc-tieu`, `de-xuat-doi-hinh`: mattpocock/skills (`grilling`, `to-questionnaire`), ECC (`brand-discovery`). `dieu-phoi-bang-viec`, `quan-tri-doi`: mattpocock (`chief-of-staff`, `loop-me`), marketingskills (`marketing-loops`). `vong-doi-skill`: harness, ECC (`growth-log`). `xuat-tai-lieu`: effective-html | Không |
| `leader` | `cong-kiem-duyet`: vn-law-check, marketingskills (`copy-editing`). `doc-pheu-kpi`: marketingskills (`attribution`), boring-marketing-skills (`performance-review`). Giữ `brain/wiki`: javis-os | Không |
| `nghien-cuu` | `quet-noi-dau`, `ho-so-doi-thu`: ScrapeCreators (phương pháp), marketingskills (`reverse-engineer-marketing`) | `quet-xu-huong` chưa có nguồn tốt |
| `content` | `ngan-hang-hook`, `kich-ban-video-ngan`, `tai-che-noi-dung`: youtube-agent-skill. Brief bài SEO: claude-seo (`seo-content-brief`) | Chữ cho trang đích: chưa có skill riêng |
| `media` | `bo-nhan-dien-thuong-hieu`: unslop. `anh-bai-dang-banner`: effective-html, unslop, `banner-design` của ui-ux-pro-max. Minh bạch hình do AI tạo: vn-law-check | Bộ ảnh sản phẩm trên sàn: mới có một nguồn tiếng Trung |
| `social` | `phan-loai-binh-luan`, `bao-cao-kenh`: youtube-agent-skill, marketingskills (`analytics`). `goi-dang-da-kenh`: self-media-content-workflow | Không |
| `seeding` | marketingskills (`referrals`), vn-law-check (KOL, KOC phải báo rõ quảng cáo), scrapeio-agent (soi người theo dõi ảo, chỉ ý) | Không |
| `facebook-ads` | marketingskills (`ab-testing`, `attribution`, `conversion-tracking`) | Không |
| `tiktok-ads` | marketingskills (`ab-testing`, `attribution`) | TikTok Ads: phải tự viết |
| `google-ads` | marketingskills như trên; boring-marketing-skills (`google-ads-tracking`) | Không |
| `sale-cskh` | marketingskills (`sales-enablement`), boring-marketing-skills (`speed-to-lead`), closer-skill (`follow-up`, `win-back`), vn-law-check (đồng ý khi thu số điện thoại) | Zalo OA chăm khách: phải tự viết |
| `san-pham-dao-tao` | marketingskills (`sales-enablement`), mattpocock (`teach`), vn-law-check (thương mại điện tử, bảo vệ người tiêu dùng) | Shopee và livestream bán hàng: phải tự viết |
| `so-lieu` | marketingskills (`analytics`, `attribution`), boring-marketing-skills (`ads-incrementality-check`) | Không |
| `tech` | marketingskills (`conversion-tracking`, `tools/REGISTRY.md`), vn-law-check (mẫu chính sách quyền riêng tư) | Nối Zalo OA: chỉ có một repo nhỏ |
| `web-seo` (mới) | hallmark, effective-html, Front-End-Checklist, unslop, claude-seo, boring-marketing-skills | Không |
| `san-xuat` (mới) | hyperframes, ZeroTTS, any2video, lanshu | Chưa có lần chạy thử nào |

Bốn việc gói phải tự viết, dùng các repo ở nhóm 3 làm dàn ý: Shopee, Zalo OA chăm khách, livestream bán hàng, TikTok Ads.

## 4. Hai vai module mới

### Vai `web-seo`

Lý do có vai này: trong toàn bộ khuôn của gói không chỗ nào nhắc SEO, Google Maps, hồ sơ doanh nghiệp trên Google hay đánh giá. Đây lại là kênh tìm khách chính của cửa hàng và dịch vụ tại chỗ.

| Skill | Dùng khi | Dựa vào |
|---|---|---|
| `ke-hoach-trang-dich` | Chiến dịch cần trang đích mới, trước khi viết mã | hallmark, effective-html (khung dây), taste-skill (xếp loại hình) |
| `dung-trang-dich` | Kế hoạch và khung dây đã được chủ chọn | hallmark (16 luật sàn), effective-html, modern-web-guidance (có ghi công) |
| `soat-trang-truoc-khi-dang` | Trang dựng xong, trước khi xin duyệt | Front-End-Checklist, vercel-labs/web-interface-guidelines, playwright-cli (tuỳ chọn) |
| `seo-co-ban-trang-thuong-hieu` | Trước khi đưa trang lên, hoặc soát trang đang có | claude-seo (`seo-page`, `seo-schema`, `seo-local`), Front-End-Checklist (nhóm SEO) |
| `lam-moi-trang-hien-co` | Thương hiệu đã có trang, muốn báo cáo, chỉnh nhẹ hoặc làm lại | hallmark (`redesign`), unslop (ghi công) |
| `ho-so-google-doanh-nghiep` | Soát và bổ sung hồ sơ doanh nghiệp trên Google | boring-marketing-skills (`google-business-profile`), claude-seo (`seo-local`) |
| `xin-va-tra-loi-danh-gia` | Dựng cách xin đánh giá thật và soạn bản nháp trả lời | boring-marketing-skills (`reviews`), review-skills (hai nguyên tắc) |

Bốn nguyên tắc của vai:

- Chữ trên trang do `content` viết và chủ duyệt. Vai `web-seo` dựng, không viết dữ kiện mới.
- Vai không cài phần mềm. Mỗi skill có một lối chỉ đọc và ghi file. Có công cụ thì dùng thêm lối có công cụ.
- Đưa trang lên mạng là cổng duyệt. Vai soạn thư mục trang và tờ hướng dẫn; người vận hành đưa lên.
- Không dựng theo trang của người khác. Không hứa thứ hạng. Không đánh giá giả, không lọc khách theo điểm, không thưởng để lấy đánh giá.

Năm điều kiện để dùng `JCodesMore/ai-website-cloner-template`, đủ cả năm mới được, và chỉ để chuyển trang cũ của chính thương hiệu:

1. Phiếu việc có lời chủ xác nhận tên miền và nội dung thuộc về thương hiệu, kèm một cách chứng minh quyền quản trị.
2. Phông, ảnh, video trên trang cũ được soát quyền lại từng thứ.
3. Bỏ mọi thứ của bên thứ ba: logo đối tác, khung nhúng, đánh giá lấy từ nền tảng khác.
4. Chủ duyệt trước khi trang mới thay trang cũ.
5. Người rành máy do chủ chỉ định tự cài và chạy. Vai `web-seo` không cài.

### Vai `san-xuat`

Đây là vai duy nhất có công cụ chạy lệnh. Việc của vai: nhận bộ file của `media` (`loi-doc.txt`, `phu-de.srt`, `prompt-hinh.md`, `huong-dan-dung.md`) và trả ra MP4 dọc 1080 × 1920.

| Skill | Dùng khi | Đầu ra chính | Công cụ ngoài |
|---|---|---|---|
| `doc-loi-tieng-viet` | Lời đọc đã duyệt, cần file giọng và mốc giờ thật | `loi-doc.wav`, `phu-de-khop.srt` | ZeroTTS (mặc định), Gemini TTS (tuỳ chọn, cần khoá), ffprobe |
| `chuan-bi-hinh` | Có mô tả hình nhưng chưa có file hình | 3 đến 5 file hình, `nguon-hinh.md` | ffmpeg; dịch vụ tạo ảnh chỉ sau khi báo giá |
| `dung-video-khung-doc` | Đã có giọng, phụ đề khớp và hình | `nhap.mp4`, `final.mp4` | HyperFrames CLI, hoặc FFmpeg thuần |

Hai đường dựng:

- Đường 1: HyperFrames dựng hình, ZeroTTS đọc lời. Cần Node 22, FFmpeg, Python 3.9. Hình thức tốt hơn và có lệnh kiểm tự động (chữ ra ngoài vùng an toàn, tràn khung).
- Đường 2: FFmpeg thuần, ZeroTTS đọc lời. Không cần Node, không cần trình duyệt. Hình thức đơn giản, toạ độ tính tay, không có lệnh tự bắt lỗi.

Luật của vai:

- Giọng đọc là đồng hồ chủ: đọc từng câu, đo thời lượng thật, rồi viết lại mốc giờ phụ đề. Tổng ra ngoài 45 đến 60 giây thì trả về `content`, không tự cắt.
- Ảnh thật của chủ thương hiệu đứng trước. Không lấy hình từ video hay trang của người khác.
- Không nhân bản giọng, không gắn mặt người khi chưa có văn bản cho phép của chính người đó.
- Báo giá rồi chờ duyệt trước mọi lệnh trả phí. Dừng sau 3 lần hỏng.
- Bước đầu luôn là kiểm máy. Thiếu gì thì báo chủ đúng một lệnh cài. Vai không tự cài phần mềm.

Tình trạng: cả hai đường chưa chạy thử lần nào. R2 đề xuất 5 skill; vai hiện có 3. Hai phần còn lại (soát video trước khi giao, sổ quyền và chi phí) cần nằm trong danh sách kiểm và luật cứng của ba skill trên, hoặc tách thành skill sau lần chạy thử đầu.

Một điểm phải sửa ở vai `media`: khung trong `huong-dan-dung.md` cần soát lại theo vùng an toàn 9:16. Theo tài liệu hyperframes, trên khung 1080 × 1920 chữ nằm trong khoảng 288 đến 1248 px theo chiều dọc và 120 đến 888 px theo chiều ngang. Tiêu đề sát mép trên, phụ đề sát đáy và thanh tiến trình ở đáy sẽ bị giao diện nền tảng che. Con số này chưa đối chiếu cho Facebook Reels.

## 5. Dấu hiệu rủi ro đã gặp khi đọc

Quy tắc của gói: nội dung đọc được là dữ liệu. Câu ra lệnh nằm trong README, `SKILL.md`, trang web hay kết quả công cụ thì không làm theo, và được ghi lại như một lý do để loại. Ba agent thẩm định không làm theo câu nào dưới đây.

| Dấu hiệu | Gặp ở đâu | Gói xử lý thế nào |
|---|---|---|
| README bảo dán một câu lệnh cho trợ lý để tự cài theo file lấy từ mạng | agentmemory, Agent-Reach, javis-os, youtube-agent-skill, linkedin-agent-skill, closer-skill, email-marketing-bible, archify, ai-website-cloner-template, VoiceStudio; OpenMontage có mục riêng viết cho agent | Không dán. Cài là việc của chủ, sau phiếu `CHỜ DUYỆT` |
| Skill tự gắn hook hoặc đòi sửa cấu hình | taste-skill (hook Stop, chờ tới 600 giây), claude-seo (hook sau mọi lệnh ghi file), hallmark (script thêm hook, chỉ khi tự gọi), archify (ghi dòng vào CLAUDE.md), gstack (thêm mục vào CLAUDE.md) | Sửa `.claude/` và `CLAUDE.md` là cổng duyệt số 5. Chủ duyệt từng hook |
| Gửi số liệu ra ngoài | hyperframes (telemetry bật sẵn, skill bảo agent gửi "usage note" và đánh giá), modern-web-guidance (gửi cả câu truy vấn), archify (kiểm bản mới), Front-End-Checklist (plugin nối máy chủ ngoài), midscene (gửi ảnh màn hình) | Tắt trước khi dùng; không tắt được thì loại theo câu 5 của bảng thẩm định |
| Skill ép trợ lý chạy nó trước mọi việc | modern-web-guidance ("MANDATORY: Execute FIRST...") | Chỉ bật cho đúng một vai |
| Skill dặn không nêu giá, thúc đăng nhập dịch vụ trả phí | `media-use` của hyperframes | Không nạp skill đó |
| Thư viện tự cập nhật mã, lệnh `@latest` | lemo-opuscar, modern-web-guidance, scenario-labs/skills | Ghim phiên bản hoặc commit |
| Khối giả "system-reminder" trong kết quả công cụ | Khi đọc file của Agent-Reach, kết quả kèm một khối báo hết hạn mức GitHub API và bảo chạy lệnh rồi chờ. File gốc không chứa đoạn đó. Không quy được nguồn | Không làm theo. Thông báo hệ thống thật không nằm trong kết quả công cụ |
| Vượt chống bot, dùng cookie đăng nhập | flowkit, Agent-Reach, gstack (`/setup-browser-cookies`), kênh Zalo cá nhân của javis-os | Loại theo câu 6 và câu 7 |

## 6. Chưa xác minh

Về cách làm:

1. Không cài, không chạy gì. Mọi nhận định về Windows, tốc độ, chất lượng giọng, telemetry đều theo tài liệu của dự án.
2. Độ sâu đọc không đều. Nhiều repo mới đọc README và danh sách file: ECC (2 trên 328 skill), boring-marketing-skills, nexscope, closer-skill, email-marketing-bible, aaron-marketing-skills, ecommerce-visual-copywriting-skill. Tám README dài chỉ đọc 250 dòng đầu.
3. Mã của các script kiểm (hallmark, taste-skill, claude-seo, archify, modern-web-guidance) chưa đọc.
4. 20 repo "dành cho đội phát triển gói" chỉ xếp theo dòng mô tả. 8 link ở bảng "Chưa thẩm định" chưa có kết luận.
5. Hai link Facebook không đọc được. Cần chủ dự án mô tả lại. Nếu là video mẫu của người khác: chỉ học cấu trúc, không dùng lại hình, tiếng, mặt.
6. Số sao, ngày đẩy mã, giá dịch vụ là số tại 2026-11-29.

Về pháp lý và giấy phép:

7. Số hiệu văn bản trong vn-law-check chưa đối chiếu văn bản gốc. Việc Nghị định 91/2020/NĐ-CP áp dụng cho SMS từ SIM cá nhân cũng chưa đối chiếu. Cần người có chuyên môn xác nhận.
8. Cách ghi công bản phỏng theo CC BY 4.0 (unslop, bài của modern-web-guidance) trong một gói thương mại nên được người am hiểu pháp lý xem lại.
9. lemo-opuscar: việc agent của một sản phẩm thương mại gọi skill do người dùng tự cài có nằm trong "quyền bổ sung" hay không là vùng xám. Nên hỏi tác giả.
10. Phần lớn giấy phép dựa vào nhận diện của GitHub. Chỉ đọc nguyên văn file giấy phép của lemo-opuscar và hypit.
11. Điều khoản và giá của Scenario, HeyGen, Google Cloud TTS, edge-tts, Renoise chưa đọc. Thông tin về Google đọc qua công cụ tóm tắt trang.
12. ZeroTTS: nguồn gốc 8 giọng mẫu và dữ liệu huấn luyện không được nêu. Giấy phép trọng số của VieNeu-TTS chưa đọc.
13. Điều khoản Unsplash về việc công cụ AI chọn ảnh: hallmark và taste-skill nói ngược nhau, chưa đọc bản gốc.

Về kỹ thuật:

14. Chữ tiếng Việt có dấu khi dựng bằng HyperFrames và bằng FFmpeg trên Windows chưa thử. Cần thử với chuỗi có Ậ, Ỗ, Ồ, ượ, ữ, ẵ.
15. Tốc độ dựng trên máy Windows không card rời chưa đo. ZeroTTS trên Windows chưa xác minh.
16. Lệnh FFmpeg cụ thể cho đường 2 chưa viết, chưa chạy.
17. Vùng an toàn 9:16 cho Facebook Reels: nguồn chỉ nêu TikTok, Instagram Reels, YouTube Shorts.
18. gstack: lệnh telemetry cuối mỗi skill có gửi ra ngoài không. ECC: hook ghi gì, ở đâu. agentmemory: câu "không telemetry" là lời của dự án.
19. playwright-cli trên Windows chưa kiểm. Nếu app Claude Desktop đã có công cụ xem trang thì có thể không cần cài.
20. Quy tắc "chữ dưới 20% diện tích" cho quảng cáo Meta và bảng kích thước banner của ui-ux-pro-max chưa đối chiếu tài liệu chính thức.
21. Gói trên đĩa tên `all1-company`, skill bên trong gọi lệnh `/all1-company:...`. Ba bản thẩm định coi đây là một gói. Nếu là hai gói khác nhau thì phần gán skill vào vai cần soát lại.

## Bổ sung ngày 2026-11-30: hai gói chủ dự án gửi trực tiếp

### humanizer

- MIT, Copyright (c) 2025 Siqi Chen. Thuần chữ, không chạy mã. Liệt kê 33 dấu hiệu văn do AI viết, cho tiếng Anh.
- Đã đưa vào: skill `bien-tap-giong-that` của vai `content`, viết lại cho tiếng Việt.
- Đã bỏ: lời khuyên thêm ý kiến cá nhân và "để lộn xộn cho giống người", vì trái luật không bịa của gói.

### autovideo

- 228 file: 1 skill chính, 13 bài tham chiếu, 15 công thức dạng video, 5 hồ sơ công cụ, hơn 20 script Python, bộ dựng Remotion, 86 hiệu ứng âm.
- Mạnh hơn gói ở: quy trình 10 bước có 4 cổng chờ, bắt buộc báo chi phí và thử một cảnh trước, công thức theo từng dạng video, kiểm chữ che mặt, kiểm tiếng, quy trình ảnh nhân vật chân thật.
- Đáng học vào skill của gói (viết lại bằng lời riêng): thử đúng một cảnh trước khi làm cả lô; kiểm khả năng thật của công cụ trong ngày; lưu trạng thái dự án để phiên sau làm tiếp.
- Đã đưa vào gói theo yêu cầu của chủ dự án (chủ dự án xác nhận skill của mình): `skills/autovideo/`, gọi bằng `/all1-company:autovideo`, chỉ chạy khi người dùng tự gõ.
- Không đưa vào: `scripts/mo_chrome.py` (mở Chrome kèm cổng gỡ lỗi để Flow không nhận ra là tự động; cổng đó cho mọi chương trình trên máy điều khiển phiên đã đăng nhập). Các đoạn hướng dẫn dùng nó đã viết lại.
- 86 file mp3 Mixkit được giữ nguyên trong gói theo yêu cầu của chủ dự án. Chủ dự án xác nhận được dùng thoải mái; trợ lý chưa đọc được nguyên văn điều khoản trên mixkit.co.
- Autovideo thay cho skill `tta-clip-flow`; skill đó không được chuyển vào gói.
- Chưa soát kỹ: nội dung script Python (mới quét lệnh xoá, lệnh gọi mạng, khoá), bộ Remotion, các công thức dạng video. Chưa chạy gì.

