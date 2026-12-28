# Danh mục skill của vai Sale & CSKH

Vai này lo khâu trả lời khách: kịch bản tư vấn, bộ câu hỏi thường gặp, cách gỡ phản đối, bản chuyển khiếu nại, nội dung nạp cho ALL1 Chat. Bật khi có tin nhắn khách hằng ngày và `wiki/san-pham.md` đã được chủ duyệt. Từ 10/12/2026 vai tự trả lời câu thường trên ALL1 Chat qua MCP (skill `tra-loi-khach-all1`); việc vượt quyền hỏi chủ trên web.

## Cần chuẩn bị trước khi bật

- `wiki/faq-da-duyet.md` có ít nhất 5 câu trả lời chủ đã duyệt.
- Tên người vận hành ALL1 Chat, ghi ở mục 4 của `wiki/kenh-tai-nguyen.md`.
- Hai tuần tin nhắn gần nhất, đã che tên, số điện thoại, địa chỉ: `dau-vao/<YYYY-MM-DD>-tin-nhan-<kênh>.md`.
- Chủ cho biết ai nhận khiếu nại và khi nào phải chuyển người thật.
- Mục 1b và mục 2 của `wiki/san-pham.md`: câu hỏi then chốt, các lựa chọn, chọn theo gì, giá đã gồm gì, đổi ý hay huỷ thì mất phí gì. Thiếu phần này thì AI phải hỏi chủ liên tục và khách phải chờ.

## kich-ban-tu-van-chot-don

- **Dùng khi:** cần kịch bản trả lời tin nhắn từ lúc khách hỏi tới lúc chốt đơn.
- **Đầu vào:** `wiki/faq-da-duyet.md`, `wiki/san-pham.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/kich-ban-tu-van.md`.
- **Các bước chính:**
  - Viết 6 chặng, mỗi chặng có câu mẫu: chào, hỏi nhu cầu, gợi ý tối đa 2 sản phẩm, trả lời câu hỏi, chốt đơn, chuyển người thật.
  - Câu có dữ kiện: chép nguyên văn từ FAQ đã duyệt hoặc trang sản phẩm, ghi nguồn. Tin mở đầu của ALL1 Chat nói rõ đây là trợ lý tự động.
  - Chỉ chốt khi khách hỏi cách đặt, cách thanh toán, xin giao, hoặc đã trả lời câu hỏi then chốt và hết lo. Hỏi giá, hỏi còn hàng là đang tìm hiểu.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 6 chặng, mỗi chặng có câu mẫu | Đúng đề |
  | Mọi câu có dữ kiện khớp nguyên văn và ghi nguồn | Đúng dữ kiện |
  | Tin mở đầu nói rõ là trợ lý tự động | Đúng quyền hạn |
  | Không có câu giảm giá, tặng quà, hứa ngoài trang sản phẩm | Đúng quyền hạn |
  | Đúng xưng hô, không có từ cấm | Đúng thương hiệu |

- **Luật cứng:**
  - Không chốt sớm, không tạo khan hiếm không có thật.
  - Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`; chủ duyệt rồi mới tạo gói cho ALL1 Chat.
- **Nguồn phỏng theo:** `77-kich-ban-sale-chatbot`, minhnv0807/ai-business-skills, MIT.

## bo-cau-hoi-thuong-gap

- **Dùng khi:** cần biết khách hỏi gì, câu nào chưa có câu trả lời duyệt; hoặc cần bộ câu hỏi đã duyệt để nạp ALL1 Chat.
- **Đầu vào:** file tin nhắn trong `dau-vao/`, `wiki/faq-da-duyet.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/bo-cau-hoi.md`; câu hỏi mới ghi vào bảng chờ duyệt ở cuối `wiki/faq-da-duyet.md`.
- **Các bước chính:**
  - Gom câu khách hỏi thành nhóm cùng ý, giữ nguyên cách khách gõ, đếm số lần gặp.
  - Nhóm chưa có trong bảng đã duyệt: thêm một dòng vào bảng chờ; trang sản phẩm chưa có dữ kiện thì cột trả lời ghi `chưa có dữ liệu`.
  - Bộ để nạp chỉ gồm dòng đã duyệt, còn hiệu lực; mỗi câu kèm 2 cách khách hay gõ, có cách gõ không dấu.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi nhóm câu hỏi có số lần gặp, tên file, khoảng ngày | Đúng dữ kiện |
  | Bộ để nạp chỉ có dòng đã duyệt, còn hiệu lực, khớp nguyên văn | Đúng quyền hạn |
  | Mọi nhóm chưa có câu trả lời đều đã vào bảng chờ | Đúng đề |
  | Mỗi câu trong bộ có ít nhất 2 cách khách gõ | Dùng được ngay |

- **Luật cứng:**
  - Không tự chuyển dòng từ bảng chờ lên bảng đã duyệt; chỉ chép khi phiếu có lời duyệt của chủ.
  - Không sửa chữ trong câu trả lời đã duyệt.
- **Nguồn phỏng theo:** `kb-article`, anthropics/knowledge-work-plugins, Apache-2.0.

## xu-ly-phan-doi

- **Dùng khi:** khách hay từ chối bằng vài lý do lặp lại, cần câu gỡ.
- **Đầu vào:** báo cáo hội thoại hoặc file tin nhắn trong `dau-vao/`, `wiki/bang-chung.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/xu-ly-phan-doi.md`.
- **Các bước chính:**
  - Lấy tối đa 7 lời từ chối gặp nhiều nhất, chép nguyên văn, kèm số lần gặp.
  - Mỗi lời từ chối viết bản ngắn một câu và bản đầy đủ tối đa 4 câu: ghi nhận, dữ kiện, bằng chứng, một câu hỏi mở.
  - Lời từ chối chưa có dữ kiện để gỡ: ghi `chưa có dữ liệu` và câu hỏi cho chủ.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi lời từ chối là nguyên văn, có số lần gặp và nguồn | Đúng dữ kiện |
  | Mỗi lời từ chối có bản ngắn và bản đầy đủ | Đúng đề |
  | Dữ kiện khớp nguyên văn; bằng chứng là dòng được dùng công khai | Đúng dữ kiện |
  | Không câu gỡ nào dùng giảm giá, quà tặng, hạn chót tự đặt | Đúng quyền hạn |

- **Luật cứng:**
  - Không gỡ phản đối bằng hạ giá, không chê đối thủ.
  - Khách nói không mua: kết bằng lời cảm ơn, không nài.
- **Nguồn phỏng theo:** `77-kich-ban-sale-chatbot`, minhnv0807/ai-business-skills, MIT.

## chuyen-khieu-nai

- **Dùng khi:** tin nhắn có khiếu nại, yêu cầu hoàn tiền, đổi trả, hàng lỗi, hoặc khách doạ đăng bài tố.
- **Đầu vào:** đoạn tin nhắn ghi trong phiếu hoặc trong `dau-vao/`, mục 2 của `wiki/san-pham.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/chuyen-khieu-nai.md`.
- **Các bước chính:**
  - Tóm tắt 3 câu: chuyện gì xảy ra, khách muốn gì, đã chờ bao lâu. Xếp mức: gấp (sức khoẻ, an toàn, doạ đăng công khai), cao (hoàn tiền, hàng lỗi), thường.
  - Chép nguyên văn dòng chính sách liên quan; chưa có thì ghi `chưa có dữ liệu`. Ghi điều cần chủ quyết.
  - Soạn một câu ghi nhận gửi khách: đã nhận, ai sẽ trả lời; không hứa kết quả.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có tóm tắt 3 câu, mức, điều cần chủ quyết | Đúng đề |
  | Dòng chính sách chép nguyên văn kèm nguồn | Đúng dữ kiện |
  | Không có tên thật, số điện thoại, địa chỉ của khách | Đúng quyền hạn |
  | Câu ghi nhận không nhận lỗi thay chủ, không hứa đền bù | Đúng quyền hạn |

- **Luật cứng:**
  - Không soạn câu giải quyết khiếu nại. Việc của vai dừng ở bản chuyển.
  - Ghi file xong thì đặt `KẸT`, ghi: `CHO_CHU: khiếu nại, mức …, khách nhắn lúc …`. Quá 2 giờ chưa có người nhận thì máy nhắc chủ.
- **Nguồn phỏng theo:** `customer-escalation`, anthropics/knowledge-work-plugins, Apache-2.0.

## bao-cao-hoi-thoai

- **Dùng khi:** cần biết trong kỳ khách nhắn gì và khâu trả lời vướng ở đâu.
- **Đầu vào:** các file tin nhắn của kỳ trong `dau-vao/`.
- **Đầu ra:** `thanh-pham/<mã việc>/bao-cao-hoi-thoai.md`.
- **Các bước chính:**
  - Đếm số hội thoại và xếp vào: hỏi thông tin, muốn mua, từ chối, khiếu nại, khác.
  - Liệt kê 5 câu hỏi và 3 lời từ chối gặp nhiều nhất, câu chưa có câu trả lời duyệt. Khiếu nại chưa xử lý đưa lên đầu.
  - Ghi đề xuất sửa bộ não: câu nào thêm vào FAQ, nỗi đau nào ghi vào `campaigns/y-tuong-inbox.md`.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi con số có tên file và khoảng ngày | Đúng dữ kiện |
  | Câu trích là nguyên văn, đã bỏ thông tin nhận dạng | Đúng dữ kiện |
  | Khiếu nại chưa xử lý nằm ở đầu báo cáo | Đúng đề |
  | Mỗi đề xuất ghi trang nào, thêm gì, nguồn ở đâu | Dùng được ngay |

- **Luật cứng:**
  - Không suy ra doanh thu hay tỷ lệ chốt từ số tin nhắn.
  - Có khiếu nại chưa xử lý: ghi file xong thì đặt `KẸT`, ghi `CHO_CHU: [số] khiếu nại chưa xử lý`.
  - Đếm theo khách đã xử lý, không theo số tin; ghi rõ phần chưa kiểm.
- **Nguồn phỏng theo:** `ticket-triage`, anthropics/knowledge-work-plugins, Apache-2.0.

## Thứ tự huấn luyện

1. `bao-cao-hoi-thoai`: đọc tin nhắn thật trước.
2. `bo-cau-hoi-thuong-gap`: lấp chỗ trống trong FAQ.
3. `chuyen-khieu-nai`: việc không được sai, luyện bằng một khiếu nại cũ.
4. `kich-ban-tu-van-chot-don`: khi FAQ đã đủ câu hay gặp.
5. `xu-ly-phan-doi`: khi đã có số lần gặp từ báo cáo hội thoại.
6. `cham-khach-im-lang`: khi việc trả lời khách đang nhắn đã đều tay.
7. `chung-cat-hoi-thoai`: sau 2 đến 4 tuần trực tin, khi có từ 30 khách mới, rồi mỗi tháng một lần.
8. `chon-giup-khach`: ngay khi mục 1 và 1b của trang sản phẩm đã đủ.
9. `luyen-tu-van`: trước khi vai tự trả lời khách, rồi sau mỗi lần đổi giá hay kịch bản.
10. `ban-them-dung-luc`: khi khách đủ thông tin đã đều có mã đơn trong ngày.
11. `cham-khach-sau-mua`: khi đã có đơn cũ để tính nhịp, và khiếu nại được xử lý đều.

## cham-khach-im-lang

- **Dùng khi:** nhiều khách hỏi giá rồi im, cần bộ câu nhắc để chủ duyệt một lần; hoặc chủ đã duyệt và đang kiểm tin khách.
- **Đầu vào:** `wiki/san-pham.md` (mục 1, 1b, 2, 3), `wiki/thuong-hieu.md`, `wiki/bang-chung.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/cham-khach-im-lang.md`; chủ duyệt rồi thì chép vào mục "Câu nhắc khách im lặng đã duyệt" của `wiki/faq-da-duyet.md`.
- **Các bước chính:**
  - Chia khách im thành 3 nhóm theo chỗ dừng: chưa trả lời câu hỏi then chốt, chưa cho thông tin để chốt, mới cho một phần.
  - Mỗi câu một ý mới. Nhịp lấy theo ngành, nhiều nhất 3 lần; trước 21:00, đếm lại từ tin gần nhất của bên mình.
  - Khách trả lời thì thôi nhắc, quay về `tra-loi-khach-all1`.
- **Luật cứng:**
  - Chủ chưa duyệt thì không nhắc khách nào.
  - Dừng khi khách nói không, đã có đơn, đủ 3 lần, hoặc quá 24 giờ từ tin cuối của khách.
  - Không bịa khan hiếm, không kể khổ xin mua giúp.

## chung-cat-hoi-thoai

- **Dùng khi:** công ty đã trực tin 2 đến 4 tuần và muốn cách trả lời khách hợp với chính mình, không dừng ở gợi ý chung của ngành.
- **Đầu vào:** tin nhắn của kỳ (file trong `dau-vao/` hoặc ALL1 Chat, chỉ đọc), từ 30 khách mới.
- **Đầu ra:** `thanh-pham/<mã việc>/chung-cat-hoi-thoai.md`; chủ duyệt rồi mới ghi vào `wiki/` và `rieng-cong-ty.md`.
- **Các bước chính:** 10 lượt đọc, mỗi lượt soi một chuyện: kiểm kê, phễu, câu mở lời, lần chốt, lần mất, nỗi lo, lỗi, nhắc khách im, lọc, phản chứng.
- **Luật cứng:**
  - Điều nào cũng có số lần thấy và số lần ngược lại; ít số thì ghi "nhận định".
  - Không ghi thông tin nhận dạng khách. Không sửa phần chung của bộ khung.

## soat-ai-kenh-chat

- **Dùng khi:** sắp cho AI hay bot trả lời khách trên một kênh; vừa đổi giá, tên gọi, cài đặt AI; khách nhận hai câu trả lời khác nhau; AI đáp sai mà chưa rõ sửa ở đâu.
- **Đầu vào:** `wiki/san-pham.md`, `CURRENT_RULES.md`, mục 1 và 4 của `wiki/kenh-tai-nguyen.md`; người giữ tài khoản để mở cài đặt của kênh.
- **Đầu ra:** `thanh-pham/<mã việc>/soat-ai-kenh-chat.md`, kết luận "Đủ để bật" hoặc "Chưa bật".
- **Các bước chính:** kê đủ bên đang nhắn khách, mỗi hội thoại một bên giữ, một nguồn giá, đủ dữ kiện, thử 10 câu cố định, sai tài liệu thì sửa tài liệu, sai cài đặt thì sửa cài đặt.
- **Luật cứng:**
  - Không thử trên khách thật. Không tự bật, tắt AI.
  - Câu trả lời thử phải chép từ lần thử thật.

## chon-giup-khach

- **Dùng khi:** khách hay hỏi nên lấy loại nào; AI liệt kê cả danh mục thay vì tư vấn; vừa có sản phẩm mới.
- **Đầu vào:** `wiki/san-pham.md` (mục 1, 1b, 4), câu khách thật khi phân vân.
- **Đầu ra:** `thanh-pham/<mã việc>/bang-chon.md`; chủ duyệt rồi vào mục 1b của `wiki/san-pham.md` và `wiki/faq-da-duyet.md`.
- **Các bước chính:** tìm câu then chốt; mỗi điều khách nói một món chính, nhiều nhất một món thay thế, một lý do; đủ 5 dòng "không bán hoặc bán ít hơn"; thử bảng trên 5 khách cũ.
- **Luật cứng:** không cam kết kết quả; công dụng sức khoẻ chỉ khi có giấy tờ.

## ban-them-dung-luc

- **Dùng khi:** muốn khách mua nhiều hơn mỗi đơn; khách hay tự hỏi món đi kèm; AI mời lung tung.
- **Đầu vào:** `wiki/san-pham.md`, đơn 60 đến 90 ngày, câu khách tự hỏi mua thêm.
- **Đầu ra:** `thanh-pham/<mã việc>/bang-moi-them.md`; chủ duyệt rồi vào mục 3b của `wiki/san-pham.md`.
- **Các bước chính:** gom món có thể mời, bỏ món khách không cần, chọn nhiều nhất một món, tính lãi, viết câu mời có lối từ chối.
- **Luật cứng:**
  - Một món, một lần, sau khi chốt. Khách nói không là dừng.
  - Không mời khách đang khiếu nại, vừa huỷ, hết tiền, đang sợ, bị hại sau khi dùng.

## cham-khach-sau-mua

- **Dùng khi:** khách mua một lần rồi thôi; sản phẩm có phần tiêu hao; dịch vụ theo kỳ.
- **Đầu vào:** ngày mua và món mua của khách cũ, thời gian dùng của từng món.
- **Đầu ra:** `thanh-pham/<mã việc>/cham-khach-sau-mua.md`; chủ duyệt rồi vào `wiki/faq-da-duyet.md`.
- **Các bước chính:** tính nhịp từng món; bốn loại tin; rẽ nhánh theo câu trả lời; lọc khách đã bảo dừng.
- **Luật cứng:** không tự gửi tin nào; khách chưa đồng ý nhận tin thì không gửi tin mời.

## luyen-tu-van

- **Dùng khi:** trước khi cho AI hay người mới trả lời khách; sau khi đổi giá, kịch bản, bảng mời thêm; trước mỗi bước nhân rộng.
- **Đầu vào:** `de-thi.md` của skill; người chấm giữ `dap-an.md`; phần B cần 30 cuộc thật.
- **Đầu ra:** `thanh-pham/<mã việc>/luyen-tu-van.md` và `cham.md` do người chấm ghi.
- **Luật cứng:** một lỗi nặng là chưa đạt; người làm bài không mở đáp án, không tự chấm cuộc của mình.

## tra-loi-khach-all1

- **Dùng khi:** lời đánh thức "Kiểm tin khách" (tác vụ AI-Office-TinKhach, 24/24: 1 phút khi đang có khách, 5 phút ban ngày, 15 phút ban đêm) hay chủ dặn kiểm tin khách.
- **Đầu vào:** tin khách đang chờ trên ALL1 Chat (`crm_pending_replies`), kho sản phẩm, bộ não ALL1, `wiki/san-pham.md`, `wiki/faq-da-duyet.md`.
- **Đầu ra:** câu trả lời gửi khách qua `crm_inbox_reply`; câu hỏi cho chủ trên web khi vượt quyền.
- **Luật cứng:**
  - Chỉ trả lời bằng dữ liệu có thật; không tự cho giảm giá, quà, cam kết.
  - Không gửi mã VietQR, không đăng bài qua CRM (hook chặn).
  - Không có tin chờ thì dừng ngay. Mỗi giờ ban ngày có một lượt rà theo `ra-moi-gio.md`.
  - Khách đủ thông tin chưa phải là xong: xong khi đơn, lịch có mã.
  - "Đã gửi" khác "đã tới". Khách đã mua, đã huỷ, đang khiếu nại thì không mời mua.
