# 33 · Đối chiếu phòng Quảng cáo với Ads Agent (21/12/2026)

Đích: phòng Quảng cáo của Văn phòng AI làm được **mọi việc** Ads Agent (noti.vn, bản 1.0.x) làm, theo cách của văn phòng.
Chủ dự án xác nhận ngày 21/12/2026 hai sản phẩm cùng một công ty, nên được đọc và chuyển mã của Ads Agent sang
(TypeScript + PostgreSQL bên đó, Python + SQLite bên này).

Nguồn: đọc `C:\Users\Administrator\Downloads\Ads-Agent-Simple-main` (38 tài liệu, `src/server/agents/platform-tools`,
`src/server/platforms/*`, `policy/*`, `services/learning/*`). Phía văn phòng: `src/ai_office/quang_cao/` (4.542 dòng),
426 bài kiểm thử với Meta giả. Chưa chạy tài khoản quảng cáo thật nào.

Cách tính: mỗi dòng **Có**, **Một phần** hay **Chưa**. Dòng "Theo cách văn phòng" là việc Ads Agent làm bằng hạ tầng
riêng mà văn phòng đã có tương đương (đội AI, đoạn chat, bộ nhớ, Telegram), chỉ cần nối với quảng cáo.
Dòng "Không áp dụng" là phần chỉ có vì Ads Agent tự gọi AI bằng khoá API hoặc chạy Docker.

## A. Kết nối nền tảng

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Meta: dán mã truy cập, kiểm bằng `debug_token`, đổi sang mã 60 ngày khi có App ID/Secret, `appsecret_proof` | Có | Một phần: dán mã bằng lệnh PowerShell, mã hoá DPAPI | 1 |
| Kết nối trên web: thêm, kiểm lại, thay mã, đổi tên, xoá, trạng thái (hoạt động, sắp hết hạn, lỗi, tắt) | Có | Chưa (chỉ lệnh) | 1 |
| Bật/tắt từng tài khoản quảng cáo, bật/tắt từng Trang | Có | Một phần: lệnh `tai-khoan`, `trang` | 1 |
| Giao kết nối và **6 quyền** (xem, bật-tắt, sửa, sao chép, tạo, xoá) cho từng nhân sự, từng tài khoản | Có | Một phần: chỉ "giao chiến dịch" cho văn phòng | 1 |
| Chế độ bảo vệ Nâng cao: trần ngày, trần trọn đời, trần giá thầu theo tiền tệ, % đổi ngân sách, số lần ghi 10 phút, nghỉ ngẫu nhiên giữa hai lần ghi | Có | Một phần: trần ngày/cứng, % đổi, ghi 10 phút; thiếu trần trọn đời, trần giá thầu, nghỉ ngẫu nhiên | 1 |
| Sức khoẻ kết nối: mã hỏng thì đánh dấu, các lần gọi sau thôi ngay | Có | Một phần | 1 |
| TikTok Ads: App ID/Secret, đổi `auth_code` hoặc dán mã, liệt kê advertiser | Có | Chưa | 3 |
| TikTok Social: đăng nhập, đọc bình luận, video, xu hướng; trả lời, ẩn bình luận, mã Spark (luôn duyệt) | Có | Chưa | 3 |
| Google Ads: khoá service account hoặc refresh token, MCC, danh sách tài khoản được dùng | Có | Chưa | 4 |
| OpenAI Ads: khoá API, một tài khoản mỗi kết nối | Có | Chưa | 5 |
| Apify: mã, trần chi mỗi lần chạy và mỗi ngày, danh mục Actor | Có | Chưa | 5 |
| Trang pháp lý công khai (quyền riêng tư, điều khoản, xoá dữ liệu) để dán vào ứng dụng Meta/TikTok/Google | Có | Chưa | 1 |

## B. Việc làm trên nền tảng

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Liệt kê tài khoản, tiền tệ, múi giờ | Có | Có (Meta) | 1 |
| Báo cáo: cấp tài khoản/chiến dịch/nhóm/quảng cáo, chọn ngày, theo ngày hay tổng, lọc, sắp, phân trang, tổng theo tiền tệ, chỉ số riêng nền tảng | Có | Một phần (Meta, cấp và chỉ số ít hơn) | 1 |
| Liệt kê, xem chi tiết đối tượng (kèm con) | Có | Có (Meta) | 1 |
| Tra tài sản phụ: Trang, pixel, Instagram, vị trí, sở thích, ngôn ngữ, sự kiện chuyển đổi, đối tượng tuỳ chỉnh, bài livestream | Có | Một phần: Trang | 1 |
| Bật/tạm dừng 1–50 đối tượng; lưu trữ (luôn duyệt) | Có | Một phần: từng đối tượng, không lưu trữ | 1 |
| Ngân sách ngày và trọn đời, cấp chiến dịch hoặc nhóm | Có | Một phần: chỉ ngày | 1 |
| Sửa tên, giờ chạy, giá thầu, link đích | Có | Một phần: giá thầu | 1 |
| Sao chép chiến dịch/nhóm/quảng cáo, sâu tới 50 quảng cáo, bản sao luôn tắt | Có | Chưa | 1 |
| Xoá (luôn duyệt) | Có | Chưa | 1 |
| Tải ảnh, video (tới 500 MB, theo dõi xử lý) | Có | Một phần: tệp trong công ty | 1 |
| Meta tạo chiến dịch: 6 mục tiêu, CBO/ABO, ngành đặc biệt, livestream, trần chi chiến dịch, chiến lược giá thầu | Có | Một phần: chỉ nhắn tin Messenger | 1 |
| Meta tạo nhóm: 15 mục tiêu tối ưu, 10 đích, giá thầu, pixel, sự kiện, ứng dụng, lịch, DSA cho EU | Có | Một phần: nhắn tin | 1 |
| Meta nhắm đối tượng: quốc gia, vùng, thành phố + bán kính, tuổi, giới, sở thích, đối tượng tuỳ chỉnh và loại trừ, ngôn ngữ, nền tảng, từng vị trí, thiết bị, Advantage+ | Có | Một phần: tuổi, giới, khu vực | 1 |
| Meta tạo quảng cáo: ảnh+link, video, bài có sẵn (cả livestream), lời chào Messenger, mẫu thu khách, UTM, Instagram, nút kêu gọi | Có | Một phần: một ảnh hoặc video nhắn tin | 1 |
| Meta đổi nhắm đối tượng, đổi nội dung quảng cáo | Có | Chưa | 1 |
| Meta Trang (chỉ đọc): bài, chỉ số bài và Trang, bình luận che danh tính, hội thoại Messenger (khi bật) | Có | Theo cách văn phòng: vai Social và ALL1 Chat; chưa nối vào quảng cáo | 1 |
| TikTok: chiến dịch, nhóm, 1–20 quảng cáo, Spark Ads, carousel, đổi nhắm, Smart+, quảng cáo nhắn tin và lời chào | Có | Chưa | 3 |
| TikTok GMV Max: đọc cửa hàng, chiến dịch, báo cáo; sửa ROAS, ngân sách, video; tạo (chạy ngay, luôn duyệt, cần công tắc) | Có | Chưa | 3 |
| Google: Search trọn gói (ngân sách, vị trí, nhóm, RSA, từ khoá, phủ định, lịch), Demand Gen, RSA, từ khoá, nhắm vị trí, tài sản (sitelink, callout…), YouTube, GAQL chỉ đọc, khai chính trị EU | Có | Chưa | 4 |
| OpenAI Ads: chiến dịch, nhóm, thẻ quảng cáo, gợi ý ngữ cảnh, chuyển đổi | Có | Chưa | 5 |
| Apify: tìm, chạy Actor trong danh mục, ngoài danh mục (luôn duyệt, kiểm đầu vào), lấy kết quả | Có | Chưa | 5 |
| Lịch sự kiện Việt Nam (lễ tết, ngày sale, mùa vụ, âm lịch) cho nhân sự tra | Có | Chưa | 6 |

## C. An toàn

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Luật chặn trong mã trước mọi lệnh ghi; tiền tệ chưa có trần thì từ chối tăng chi | Có | Có | – |
| Ba chế độ (hỏi trước, tự chạy trong ngưỡng, tự động 100%), lớp chặt nhất thắng | Có | Có theo cách văn phòng: bậc tin cậy 1–5 | 1 |
| Ngưỡng chi tiết: tự bật, tự tắt, tự tạo, tự đổi giá thầu/nhắm/nội dung, tối đa đối tượng mỗi lượt và mỗi ngày, giờ cấm tự ghi, vượt ngưỡng thì hỏi hay từ chối | Có | Một phần | 1 |
| Việc luôn cần chủ: xoá, lưu trữ, GMV Max, Apify, đổi nhắm Google, dùng bài có sẵn, việc chưa phân loại | Có | Một phần | 1 |
| Kiểm nội dung: chữ quảng cáo phải khớp bản đã duyệt (mã băm, hạn 30 ngày) | Có | Chưa | 1 |
| Duyệt: đọc lại trước khi làm, số đã đổi thì thay thẻ mới; ghi sổ trước khi gọi; kết quả không chắc thì không gửi lại | Có | Có | – |
| Đối soát việc không rõ kết quả, cảnh báo một lần | Có | Có | – |
| Khoá đối tượng khi hai việc cùng đụng | Có | Một phần | 1 |
| Dừng tất cả (web, bot), lệnh dừng trên máy | Có | Có | – |
| Cầu chì chi tiêu bất thường: báo kèm nút dừng, không tự dừng khi chưa có người bấm | Có | Có | – |
| Chạy thử không gửi gì lên nền tảng | Có | Chưa | 1 |
| Trần chi phí AI | Có | Không áp dụng (dùng gói Claude, không trả theo lượt) | – |

## D. Duyệt, trò chuyện, báo tin

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Thẻ duyệt: trước → sau, lý do, vì sao phải hỏi, dự đoán, giờ hết hạn, xem đúng tham số sẽ gửi | Có | Một phần | 2 |
| Từ chối có 6 lý do nhanh; sửa số rồi duyệt (gõ 650k, 0,65tr); duyệt hàng loạt tới 50; hoàn tác | Có | Một phần: sửa số, hoàn tác | 2 |
| Chống đề nghị trùng, vai "Người duyệt", thẻ hết hạn | Có | Một phần | 2 |
| Trò chuyện với trưởng nhóm, ra lệnh bằng lời, lệnh thường trực | Có | Theo cách văn phòng: đoạn chat CEO và từng vai | – |
| Telegram: lệnh `/status /approvals /run /report /brief /agents /runs /team /pause /resume /stopall /hoi`, nút duyệt, từ chối có lý do, sửa số, duyệt tất cả, dừng chiến dịch, bớt tin | Có | Một phần: duyệt, `/dungqc`, `/chaylaiqc`, `/tathetqc` | 2 |
| Báo sau mỗi lượt chạy (luôn / khi có việc / khi lỗi / không), giờ yên lặng | Có | Chưa | 2 |
| Tin thoại Telegram | Có | Chưa | 6 |
| Zalo bot: liên kết, duyệt bằng Y/N, lệnh, giờ yên lặng | Có | Chưa | 6 |

## E. Học từ kết quả

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Đo kết quả mỗi thao tác sau 3 và 7 ngày, so với phần còn lại của tài khoản, độ tin cao/vừa/thấp | Có | Một phần: so trước/sau đơn giản | 2 |
| Bài học viết theo khuôn, không dùng AI; sổ kinh nghiệm đưa vào ngữ cảnh | Có | Một phần | 2 |
| Sổ tay nhận định thứ Hai (≥5 kết quả, ≥70% cùng chiều); đề xuất thành skill, chờ duyệt | Có | Chưa | 2 |
| Hồ sơ tài khoản: mức nền 7/28 ngày, theo thứ trong tuần, chiến dịch chính, nhịp chi hôm nay, quảng cáo mỏi, bị từ chối | Có | Chưa | 2 |
| Dự đoán gắn vào thẻ duyệt rồi chấm đúng/sai | Có | Chưa | 2 |
| Góc nội dung theo CPA/CTR | Có | Chưa | 2 |
| Đề xuất nới/siết ngưỡng hằng tuần (không tự áp) | Có | Có theo cách văn phòng: bậc tin cậy | – |
| 5 chỉ số "đội có khôn lên"; bản tin học tập; kiểm số trong báo cáo với số đọc được | Có | Chưa | 2 |

## F. Vận hành đội quảng cáo

| Việc | Ads Agent | Văn phòng | Đợt |
|---|---|---|---|
| Đội 12 vai (trưởng nhóm, phân tích, tối ưu, dựng chiến dịch, kiểm duyệt nội dung, báo cáo…), sơ đồ, sửa chỉ dẫn | Có | Theo cách văn phòng: 3 vai quảng cáo + Số liệu + Content; thiếu vai kiểm duyệt nội dung quảng cáo và dựng chiến dịch tách riêng | 6 |
| Tạo đội bằng mô tả, xuất/nhập đội | Có | Theo cách văn phòng: phỏng vấn, đề xuất đội hình | – |
| Hồ sơ doanh nghiệp (KPI CPA/ROAS, sản phẩm) | Có | Theo cách văn phòng: wiki | – |
| 7 quy trình mẫu (báo cáo sáng, giám sát & tối ưu, phân tích Fanpage, nghiên cứu đối thủ, dựng chiến dịch từ brief, rà quảng cáo mới, việc tự do) | Có | Một phần: máy quảng cáo 2 phút một vòng, vòng tuần Fanpage | 6 |
| Lịch: chu kỳ, giờ cố định, một lần, cron; xem trước lần chạy; chạy bù; bỏ qua khi không có gì mới; báo cáo nhanh không AI | Có | Một phần: tác vụ Windows cố định | 6 |
| Quy tắc đặt tên chiến dịch/nhóm/quảng cáo, mã tra cứu `#XXXXX` | Có | Chưa | 6 |
| Mục tiêu KPI có tiến độ; sự kiện (chi tăng đột biến, CPA vượt, quảng cáo bị từ chối) kèm hành động | Có | Một phần: giá mục tiêu, cầu chì | 6 |
| Bảng điều khiển, theo dõi trực tiếp, lần chạy, nhật ký có xuất CSV | Có | Theo cách văn phòng: web, lượt chạy; thiếu nhật ký thao tác quảng cáo xuất CSV | 6 |
| Kiến thức công ty: tải tài liệu, hỏi đáp có nguồn, sơ đồ | Có | Theo cách văn phòng: wiki; chưa có tải PDF/DOCX và hỏi đáp | 6 |
| Hermes: ghi nhớ, kỹ năng có duyệt, dọn dẹp | Có | Theo cách văn phòng: bộ nhớ, vòng đời skill | – |
| MCP/API ngoài làm công cụ | Có | Không áp dụng (Claude Desktop đã nối MCP) | – |
| Cài bằng Docker, cập nhật một nút, 2FA, nhiều người dùng | Có | Không áp dụng hoặc theo cách văn phòng (CAP-NHAT, khoá từ xa) | – |

## Đợt làm

| Đợt | Nội dung | Kiểm thật cần chủ |
|---|---|---|
| 1 | Meta đầy đủ: thẻ cài đặt trên web, 6 quyền, bảo vệ Nâng cao, mọi loại tạo/sửa/sao chép/xoá, nhắm đối tượng, kiểm nội dung, chạy thử, trang pháp lý | Mã System User của All1, trần nhỏ |
| 2 | Học từ kết quả đầy đủ, thẻ duyệt và Telegram đầy đủ, báo sau mỗi lượt, giờ yên lặng | Dùng lại Meta của đợt 1 |
| 3 | TikTok Ads, GMV Max, TikTok Social | Ứng dụng TikTok for Business, tài khoản quảng cáo |
| 4 | Google Ads | Khoá service account, tài khoản Google Ads |
| 5 | OpenAI Ads, Apify | Khoá OpenAI Ads, mã Apify |
| 6 | Vận hành: quy tắc đặt tên, mục tiêu và sự kiện, lịch sự kiện, quy trình mẫu và lịch, vai kiểm duyệt nội dung, Zalo, tin thoại, nhật ký CSV, kiến thức tải tài liệu | – |

Đợt 3, 4, 5 không phụ thuộc nhau, làm song song được sau khi đợt 1 xong phần khung chung (quyền, bảo vệ, công cụ chung `ads_*`).

## Kết quả đợt 1 (21/12/2026, bản 5.3.76)

| Dòng ở trên | Trạng thái sau đợt 1 | Ở đâu |
|---|---|---|
| A. Kết nối trên web, dán mã, kiểm với Meta, mã hoá DPAPI | Có | `quang_cao/cai_dat.py`, `webapp/quang_cao_routes.py` (`/api/v5/qc/cai-dat/*`), thẻ "Quảng cáo Facebook" trong Cài đặt |
| A. 6 quyền theo nhân sự, theo tài khoản | Có | `quang_cao/quyen.py`; chưa đặt thì giữ đúng việc cũ (xem, bật-tắt, sửa, tạo) |
| A. Bảo vệ Nâng cao: trần giá thầu, nghỉ ngẫu nhiên giữa hai lần ghi | Có | `quang_cao/bao_ve.py`. Trần trọn đời: có cột, chiến dịch mới vẫn chỉ ngân sách ngày |
| A. Giới hạn chi tiêu tài khoản trên Meta (spend_cap) đặt từ web | Có (thêm ngoài Ads Agent) | `cai_dat.dat_gioi_han_chi` |
| A. Chuẩn bị Business bằng Chrome | Có | skill `chuan-bi-business-meta`; hook mở cửa 2 giờ sau lời nhờ có chữ ký, chỉ bấm/gõ, không chạy mã trang |
| A. Trang pháp lý công khai | Chưa | đợt 2 |
| B. Báo cáo nhiều cấp, theo ngày, chỉ số thêm, lọc, sắp, con trỏ, báo cáo lớn chạy nền | Có | `nen_tang/meta_doc.py`, công cụ `qc_doc` qua máy quảng cáo |
| B. Tra cứu 9 loại, Trang/bài/bình luận/hội thoại (ẩn danh khách) | Có | `meta_doc.py` |
| B. Tải ảnh, video từ đường dẫn (chặn địa chỉ nội bộ) | Có | `meta_doc.tai_anh_url`, `tai_video_url` |
| B. Bật/tắt nhiều, sửa tên/giờ, nhân bản sâu 50 quảng cáo, lưu trữ, xoá | Có | `nen_tang/meta_sua.py`, `qc_viec` |
| B. Tạo chiến dịch 6 mục tiêu, nhóm 15 mục tiêu tối ưu, nhắm đối tượng đầy đủ, quảng cáo link/video/bài có sẵn/lời chào/mẫu thu khách | Có | `nen_tang/meta_tao.py`, `qc_viec` loại `tao_day_du` |
| B. Đổi đối tượng, đổi nội dung | Có | `meta_tao.doi_nham`, `doi_noi_dung` |
| C. Việc luôn cần chủ: xoá, lưu trữ, đổi đối tượng, đổi nội dung, chiến dịch mới | Có | `luat._LUON_HOI_CHU` |
| C. Kiểm nội dung đã duyệt | Có theo cách văn phòng: mọi chữ mới đều qua thẻ duyệt có nguyên văn | `de_nghi.mo_ta` |
| C. Chạy thử | Có | `bao_ve.chay_thu`, đề nghị kết thúc ở `chay_thu` |
| D, E, F | Chưa | đợt 2 và 6 |

Cố ý chưa làm trong đợt 1 (ghi lại để làm tiếp): lời chào Messenger lấy từ quảng cáo khác, xem trước (dry run) từng lời gọi Meta, ROAS tối thiểu ở nhóm, tải video từng khúc, trang pháp lý. Kiểm thử: 640 bài phòng quảng cáo (thêm 214 bài mới), mọi bài dùng Meta giả; chưa chạy tài khoản thật.
