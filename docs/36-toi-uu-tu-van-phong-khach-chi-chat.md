# 36 · Tối ưu văn phòng và bộ nhớ, từ một khách chỉ nhắn trên Claude (24/12/2026)

Trạng thái: **chủ dự án duyệt ngày 24/12/2026** (cả ba điều ở mục 10.1). Đợt 1 là bản 5.3.84, đã cài lên All1 ngày 24/12/2026, xem mục 11. Đợt 2 là bản 5.3.85, đã cài lên All1 ngày 24/12/2026, xem mục 12. Đợt 3 là bản 5.3.86, đã cài lên All1 ngày 25/12/2026, xem mục 13. Sửa thêm ở bản 5.3.87, đã cài lên All1 ngày 25/12/2026, xem mục 14. Bản 5.3.88, đã cài lên All1 ngày 25/12/2026, xem mục 15.

Nguồn: bản sao lưu bộ nhớ của một văn phòng khách, bản 5.3.62, ngày 22 đến 24/12/2026. Shop bán đồ chăm sóc sức khoẻ tại nhà, thu tiền khi giao hàng, 5 trang Facebook, khoảng 2.100 đơn một tháng. Chủ chỉ nhắn với CEO trên Claude. AI trả lời khách thật qua ALL1 Chat.

Tài liệu này chỉ nhận cách làm: không tên shop, không tên khách, không giá, không mã hội thoại. "Đo được" là đếm từ sổ. "Nhận định" là suy ra.

## 1. Kết luận

1. **Chủ điều hành tốt bằng chat.** Khoảng 70 lời quyết định đều đi qua đoạn chat CEO. CEO hỏi 22 câu ngắn, mỗi lần một câu, chủ đáp đủ 22.
2. **Web là chỗ tắc.** Đội gửi 73 câu hỏi lên web, 0 câu có trả lời. 30 trên 30 phiếu bị bắt chờ chủ duyệt, 20 phiếu đang nằm chờ, 1 phiếu xong.
3. **Phần lớn phiếu chờ không cần chủ.** Trong 20 phiếu, 8 phiếu chủ đã chốt trong chat, 5 phiếu đã dùng rồi, 5 phiếu là việc nội bộ, 2 phiếu thật sự cần chủ (thêm một nửa của một phiếu nữa).
4. **Nâng cấp lên 5.3.83 chưa đủ.** Bản này vẫn ghi luật "chữ chỉ viết trong đoạn chat Claude Desktop coi như chủ không thấy", vẫn đưa câu hỏi của CEO lên web, và vẫn bắt duyệt mọi phiếu khi kỹ năng còn dưới cấp 4.
5. **AI đáp nhanh, đơn mất ở khâu sau.** AI đáp trong khoảng 8 giây, nhưng khách đã cho đủ địa chỉ vẫn chờ lên đơn hàng giờ, có người 3 ngày.
6. **Bộ nhớ có lưu, nhưng thiếu và khó hiểu.** AI mới chỉ dùng trí nhớ thì đúng 6 trên 15 câu vận hành, và có một câu sai mà vẫn chắc. Đọc cả kho thì đúng 12 câu nhưng phải mở hàng chục tệp. Mục 7.

**Cần duyệt:** mục 10 có 3 điều chủ dự án phải quyết và thứ tự 3 đợt.

## 2. Vì sao phiếu dồn

| Nguyên nhân | Số đo | Ở 5.3.83 |
|---|---|---|
| Nút trên web báo lỗi 403 | 58 lần, không lần nào ghi được lời duyệt | Chưa rõ. Khách dựng văn phòng thứ hai bằng tệp riêng, web và máy chủ nghi dùng hai khoá khác nhau. Bản mới có cách chạy hai công ty chuẩn |
| Gõ `Duyệt <mã>` rơi vào công ty khác | 1 lần | Đã sửa từ bản tách công ty (5.3.79 đến 5.3.81) |
| Kỹ năng cấp 1 đến 3 thì chủ duyệt 100% | 97 cặp vai và kỹ năng, tất cả cấp 1; chuỗi đạt dài nhất là 2, cần 10 mới được xét lên cấp 4 | Còn nguyên |
| Chủ đã nói trong chat vẫn phải duyệt lại phiếu ghi lời đó | 8 phiếu | Có sẵn cách "lệnh của chủ là lời duyệt", nhưng luật chưa bảo CEO dùng cho phiếu ghi lại lời chủ |
| Câu hỏi của đội chỉ nằm trên web | 73 câu; phần lớn tự đóng dưới 2 phút vì lượt sau đè lên | Còn nguyên |
| Không ai nhắc chủ còn bao nhiêu phiếu | Báo cáo cuối ngày nêu 2 phiếu trong khi 20 phiếu chờ | Còn nguyên |
| Phiếu sau phải đợi chủ duyệt phiếu trước | 5 phiếu đứng yên, có phiếu là yêu cầu trực tiếp của chủ | Còn nguyên |

## 3. Đề xuất A: chế độ chủ nhắn trên Claude

| Số | Đổi gì | Kết quả mong đợi |
|---|---|---|
| A1 | Chủ đang nhắn ở đâu thì CEO trả lời, hỏi và gửi tệp ngay ở đó. Web chỉ giữ bản sao. Đây là Đợt 2 của docs/34 | Câu hỏi hiện ngay trước mặt chủ |
| A2 | Vai khác không tự hỏi chủ. Câu hỏi về CEO, CEO gom, bỏ trùng, hỏi mỗi lần một câu ngắn | 73 câu còn vài câu mỗi ngày |
| A3 | Việc nội bộ đạt chấm chéo là xong: nghiên cứu, bản nháp, gom dữ liệu, soát lỗi. Chủ đọc trong báo cáo, muốn sửa lúc nào cũng được | Với khách này: từ 20 phiếu chờ còn 2 đến 3 |
| A4 | Phiếu ghi lại đúng lời chủ thì gắn lệnh của chủ, máy kiểm chữ chủ gõ rồi tự duyệt | Chủ nói một lần là đủ |
| A5 | CEO đọc sổ việc chờ chủ, gửi danh sách đánh số vào chat mỗi ngày một lần, tối đa 5 dòng. Chủ gõ "duyệt 1, 3, bỏ 2" | Không cần mở web |
| A6 | Phiếu sau chỉ đợi phiếu trước đạt chấm chéo, trừ khi phiếu trước thuộc Làn Đỏ | Dây chuyền không đứng |
| A7 | Duyệt trang sổ tay ngay trong chat, theo từng dòng đổi. Sửa một dòng không kéo cả trang về "chưa duyệt" | Khách này có 66 lần bị kéo về |
| A8 | Phiếu chờ quá 48 giờ, hoặc việc đã qua hạn hay đã có phiếu khác thay: CEO đề nghị đóng gộp | Sổ không phình |

**Giữ nguyên:** 8 Làn Đỏ vẫn cần chủ (tiền, quảng cáo, giảm giá, hứa với khách, đăng ra ngoài, xoá, sửa luật, dùng người thật). Chốt thật nằm ở hành động (đăng bài, nhắn khách, chi tiền), nên bỏ duyệt giấy tờ nội bộ không mở thêm quyền nào.

**Rủi ro của A3:** một việc Làn Đỏ bị ghi nhầm là việc thường. Cách chặn: phiếu có gửi ra ngoài, có tiền hoặc có giá mới thì máy tự xếp vào Làn Đỏ, không dựa vào nhãn do AI ghi.

## 4. Đề xuất B: trả lời khách, đúng cho mọi ngành

| Số | Điều học được | Căn cứ | Ghi vào đâu |
|---|---|---|---|
| B1 | Đích là đơn đã lên, không phải khách đã cho địa chỉ. Mỗi giờ rà khách đủ thông tin mà chưa có đơn, xếp lên đầu danh sách | Đo được: 14 khách một buổi trưa, có người chờ từ 3 ngày trước | `tra-loi-khach-all1` |
| B2 | Xem đủ ba danh sách: đang chờ, chờ nhân viên, đang mở. Skill hiện chỉ xem danh sách đầu | Đo được: 11 khách rơi khỏi danh sách chờ trong 4 giờ | `tra-loi-khach-all1` |
| B3 | Trước khi bật AI, kê hết ai đang nhắn khách: AI của ALL1, AI của Meta, chuỗi tự động, nhân viên. Mỗi hội thoại một bên giữ, một nguồn giá | Đo được: 5 bên cùng nhắn, 3 phiên bản phí giao hàng | Skill mới `soat-ai-kenh-chat` |
| B4 | Chủ đổi một điều thì sửa mọi bản sao: mẫu tin, bot, AI khác, ảnh, web, bài ghim. Kê danh sách bản sao trước khi báo xong | Đo được: bot vẫn hứa ưu đãi chủ đã bác, sang hôm sau còn chạy | `bang-gia-va-chinh-sach` |
| B5 | Khách đã đặt, đã huỷ hoặc đang khiếu nại thì không mời mua. Khách hỏi đơn thì chỉ nói về đơn | Đo được: 10 khách, 1 khách đòi huỷ vì bị mời hoài | `cham-khach-im-lang`, `tra-loi-khach-all1` |
| B6 | "Đã gửi" khác "đã tới". Ghi ba mức: đã tới, chưa rõ, hỏng. Chờ vài phút rồi mới kết luận | Đo được: 37 tin gửi, 25 tin xác nhận tới | `tra-loi-khach-all1` |
| B7 | Không kết luận theo nhãn hay thẻ. Mở hội thoại, đối chiếu đúng đơn | Đo được: 8 trên 24 điểm người chấm bắt sửa | Danh sách kiểm chung |
| B8 | Khiếu nại có đồng hồ: quá 2 giờ chưa có người nhận thì CEO nhắn chủ. Mốc 2 giờ là đề xuất | Đo được: một khiếu nại hơn 8 giờ chưa ai đáp | `chuyen-khieu-nai` |
| B9 | AI đáp sai kiến thức thì sửa tài liệu. Sai do hệ thống tự gắn (tên shop, thẻ sản phẩm, câu mời chuyển khoản) thì phải sửa cài đặt, dặn thêm không ăn | Đo được: đổi tài liệu, tên shop vẫn sai cả 5 lần; đổi ô cài đặt thì đúng | `soat-ai-kenh-chat` |
| B10 | Thử bộ câu cố định trước khi cho AI gặp khách: hỏi giá, tên shop, đơn cũ, xin bớt, bị đau, để lại số điện thoại, huỷ đơn | Nhận định: các lỗi đã tới khách đều lộ được bằng bộ câu này | `soat-ai-kenh-chat` |
| B11 | Báo cáo theo khách đã xử lý, không theo số tin. Ghi rõ phần chưa kiểm | Nhận định | `bao-cao-hoi-thoai` |

## 5. Đề xuất C: theo ngành bán hàng online

Thêm nhóm **đồ chăm sóc sức khoẻ, gia dụng thu tiền khi giao** vào `theo-nganh/ban-hang-online.md`. Hiện dòng "Đồ gia dụng, điện máy" chỉ có câu đoán "chỗ đặt rộng bao nhiêu"; trong dữ liệu không khách nào nhắc tới.

- **Câu hỏi then chốt (chưa đo):** dùng cho vùng nào, một mình hay cả nhà, dùng ở nhà hay làm nghề.
- **Khách hỏi nhiều nhất trước khi mua:** giá, xin bớt, phí giao, bao giờ tới, chất liệu, trong hộp có gì.
- **Số thật của một shop, 30 ngày:** từ tin nhắn tới đơn là 20 đến 29% với món dưới 300.000đ, 4,5% với món khoảng một triệu. Đơn chưa đối soát, chưa trừ hàng hoàn.
- **Món giá cao cần dữ kiện khác món giá thấp:** xuất xứ có giấy tờ, bảo hành từng mã, phụ kiện thay, một giá duy nhất ở mọi nơi. Đây là nhận định; chưa chứng minh được vì sao món đắt chốt kém.
- **Không nói công dụng khi chưa có giấy tờ.** Thay bằng câu tả vật và cách dùng. Soát cả chữ trên hộp, tên trang, lời đọc trong video. AI không hướng dẫn sơ cứu.
- **Khách báo đau, bỏng, nóng, rò điện:** bảo ngừng dùng, chuyển người ngay.
- **Chỉ hứa cho thử hàng khi đơn vị giao đã đồng ý** (1 ca giao không thành vì điều này).

**Danh sách dữ kiện phải có trước khi cho AI trả lời**, thêm vào mẫu `wiki/san-pham.md`:

1. Giá từng mã, đã gồm phí giao chưa; phí tính theo mã hay theo tổng đơn.
2. Khuyến mãi: từ ngày nào tới ngày nào, cộng dồn không, nhân viên được bớt bao nhiêu.
3. Giá mua nhiều: từ mấy cái, giá đã bán cho khách cũ.
4. Trong hộp có gì, mỗi thứ mấy cái, món nào bán riêng.
5. Kích thước thật, ảnh có vật để so.
6. Giao mấy ngày, được mở hay thử không, giao lại, huỷ khi đã gửi.
7. Đổi trả: tính từ ngày nào, ai chịu phí, thiếu món có gửi bù không.
8. Còn hàng hay nhận đặt thì nói câu nào.
9. Ai xử lý khiếu nại, trong bao lâu.
10. Riêng đồ sức khoẻ, đồ điện: chất liệu từng phần, xuất xứ kèm giấy, bảo hành, phụ kiện thay, cách dùng, ai không nên dùng.

## 6. Đề xuất D: máy móc

| Số | Lỗi | Số đo | Sửa |
|---|---|---|---|
| D1 | Đánh thức Sale quá dày khi đã có AI khác đáp trước | 725 lượt trong một ngày rưỡi, gửi 33 tin; sổ phiên có 62 lần nén bộ nhớ, 57 của Sale | Sale là lớp dự phòng thì 10 đến 15 phút một lần, hoặc chỉ khi có khách chờ quá hạn |
| D2 | Đoạn chat người chấm chạy theo Sale | 207 lượt, dùng model đắt | Chưa rõ nguyên nhân, cần tìm trước khi sửa |
| D3 | Bản sao phiếu cắt bình luận ở 500 chữ | 39 trên 72 bình luận bị cắt, có lệnh CEO mất đoạn cuối | Không cắt, hoặc ghi rõ "còn nữa" và chỗ đọc đủ |
| D4 | Tự rút bài học bị sai | Cả 3 đề xuất là bản chép lỗi một lần, có cả link và mã khách | Chỉ đề xuất khi lỗi lặp từ 2 phiếu; xét cả 3 điểm sửa; bỏ mã, tên, link |
| D5 | Giờ trong báo cáo do AI tự ghi | Bị nhắc ở hai phiếu liên tiếp | Máy chủ đóng dấu giờ |
| D6 | Bước khởi tạo không tự đánh dấu xong: web bắt chủ thiết lập lại. Bản 5.3.82 còn dựa vào bước này để ngừng lịch giao việc | 10 trên 10 bước còn "chờ" dù 17 vai đã làm việc. Lịch của khách này **không** bị ngừng, vì sổ duyệt đã có một lời duyệt qua chat | Tự đánh dấu xong khi đã có trang sổ tay hoặc phiếu được chủ duyệt |

## 7. Đề xuất E: bộ nhớ

### 7.1 Phép thử

Hai AI mới, không biết gì trước, trả lời cùng 15 câu một CEO phải biết ngay: giá và phí giao, tên shop khi nhắn khách, AI được nhắn tới đâu, việc gấp sáng nay, chủ thích làm việc thế nào, lỗi đã mắc.

| | Chỉ có trí nhớ và quy tắc hiện hành | Đọc cả kho |
|---|---|---|
| Đúng | 6 | 12 |
| Đúng một phần | 4 | 2 |
| Không có để trả lời | 4 | 1 |
| Sai mà vẫn chắc | 1 | 0 |

Câu sai: hỏi tên shop. Trang duy nhất mang nhãn "đã duyệt" ghi một tên, còn chủ đã đổi cách xưng hôm sau. Lời mới chỉ nằm trong thư mục quyết định, nơi trí nhớ không tra tới.

### 7.2 Thiếu ở đâu

| Chỗ thiếu | Khách này (5.3.62) | All1 (5.3.83) |
|---|---|---|
| Lời chủ không vào trí nhớ | 17 tệp quyết định, không tệp nào thành mục trí nhớ; 9 tệp không được trang sổ tay nào nhắc tới | 6 tệp, không tệp nào thành mục trí nhớ; 3 tệp không được nhắc tới |
| Trí nhớ chỉ là bản chép sổ tay | 82 mục, 81 là ảnh chụp trang; 68 bản cũ chiếm 87% chữ | 171 mục, tất cả là ảnh chụp trang; bản cũ chiếm 95% |
| Nhãn "đã duyệt" gắn theo cả trang | Bảng giá chủ đã chốt vẫn mang nhãn "chưa duyệt". Tra "chỉ mục đã duyệt" thì không ra giá nào chi tiết | 10 trên 13 trang đã duyệt |
| Bình luận phiếu bị cắt ở 500 chữ | 93 trên 236, mất 32% số chữ | 113 trên 390, mất 23% |
| Bảng quy tắc hiện hành, tệp đọc đầu tiên | Hai ô còn chữ mẫu chưa điền, bị cắt giữa câu, mất phần mục tiêu, điều cấm, cách làm với chủ | Cùng lỗi |
| Sổ bài học | Trống, dù 8 lượt chấm trượt và nhiều lỗi đã tới khách | Có phần, vẫn còn ô trống |
| Cách chủ thích làm việc | Không ghi ở đâu | Chưa kiểm |
| Trí nhớ riêng của từng vai (`.claude/agent-memory`) | Không có trong bản sao lưu nào | **8 tệp kinh nghiệm thật, không có trong bản sao lưu nào** |
| Bình luận đầy đủ, sổ duyệt, sổ lệnh của chủ | Chỉ có trong gói đầy đủ, không có ở phần chữ trên GitHub | Như vậy |
| Gói đầy đủ trên GitHub | Chỉ giữ 1 bản, đêm sau ghi đè | Như vậy |
| Bản soi sổ tay phình | 405 KB cho 51 KB gốc | 1,5 MB cho 83 KB gốc. Một tệp đã quá 512 KB nên bị bỏ qua khi sao lưu mà không báo |

Đoạn chat của CEO không được sao lưu. Điều gì chủ nói mà CEO không chép lại thì mất hẳn khi chuyển máy.

### 7.3 Đổi gì

| Số | Đổi | Kết quả |
|---|---|---|
| E1 | Lời chủ chốt trong chat thành **một mục trí nhớ riêng**, nguyên văn, có giờ, phạm vi, thay cho điều nào. Máy kiểm đúng là chữ chủ gõ thì gắn nhãn "đã duyệt" | Tra là ra ngay lời mới nhất |
| E2 | Lời mới trái trang cũ thì dòng cũ tự hết hiệu lực, và máy kê các chỗ còn ghi điều cũ (sổ tay, mẫu tin, quy tắc) để sửa | Hết cảnh hai nơi hai giá, hai tên |
| E3 | Nhãn "đã duyệt" gắn theo **từng dòng**, không theo trang. Gộp với A7 | Sửa một dòng không làm mất nhãn cả bảng giá |
| E4 | Quy tắc hiện hành dựng lại từ các mục đã duyệt: giá, chính sách, cách xưng, điều cấm, cách làm với chủ. Không cắt giữa câu, không để ô mẫu | Đọc một trang là làm việc được |
| E5 | Bình luận phiếu không cắt | Lệnh CEO tới đủ |
| E6 | Thêm trang **Cách làm việc với chủ**: nhắn ở đâu, hỏi thế nào, giờ báo cáo, việc gì tự quyết. CEO tự điền từ cách chủ trả lời, chủ sửa được | Khách chỉ nhắn trên Claude thì đội biết ngay |
| E7 | Lỗi lặp từ 2 lần thì vào sổ bài học, viết thành luật chung, bỏ mã và tên. Gộp với D4 | Người mới không lặp lỗi cũ |
| E8 | Bàn giao ca ghi rõ nghĩa: mỗi khách một dòng, việc gì, hạn nào, mã đầy đủ, giờ Việt Nam | Hết cảnh mã cụt, không rõ là khách nào |
| E9 | Sao lưu thêm trí nhớ từng vai, bình luận đầy đủ, sổ duyệt, sổ lệnh. Giữ 7 gói đầy đủ gần nhất. Tệp bị bỏ qua thì báo | Chuyển máy không mất kinh nghiệm |
| E10 | Bản cũ của trang gom lại, chỉ giữ bản khác nghĩa; bản soi không chứa lịch sử | Đọc nhanh hơn, đỡ tốn lượt dùng |
| E11 | Mỗi đêm máy tự soát trí nhớ: mâu thuẫn, ô trống, chữ cụt. Bộ 15 câu ở 7.1 thành bài kiểm cho mỗi bản mới | Biết trí nhớ hỏng trước khi khách gặp |

**Rủi ro của E1:** CEO ghi sai phạm vi, ví dụ giá dành cho một khách thành giá chung. Cách chặn: mỗi mục bắt buộc có phạm vi "chung" hoặc "chỉ khách này, đơn này"; giá riêng không bao giờ vào bảng giá.

**Lưu ý riêng tư:** bản sao lưu đã che số điện thoại, nhưng còn sót tên vài khách trong câu hỏi và bình luận. Kho đang để riêng tư. E9 phải che cả tên trước khi thêm bình luận vào phần chữ.

## 8. Đưa khách này lên bản mới

1. Đưa văn phòng thứ hai (dựng bằng tệp riêng, cổng 8081 và 3101) vào sổ công ty chuẩn. Lệnh `nhan-cong-ty` làm việc này, các bước ở mục 13.
2. Kết nối ALL1 Chat ở bản mới chỉ thuộc một công ty. Hai văn phòng của khách chung một tài khoản ALL1, nên phải chọn văn phòng nào giữ.
3. Khách đã tự vá `duyet_chat.py`. Bản mới có sẵn phần này, ghi đè được.
4. Chép 17 quyết định cũ của chủ thành mục trí nhớ theo E1, sửa trang hồ sơ và trang câu hỏi thường gặp cho khớp. Chủ của khách xác nhận một lần trong chat.

## 9. Chưa biết

- Tỷ lệ chốt có tăng nhờ AI không: không có số khách tới, không có số hàng hoàn.
- Vì sao một số tin khách không vào ALL1. Khách nghi AI của Meta giữ hội thoại, nhưng có ca ngược lại.
- CEO của khách có nhắc phiếu chờ bằng lời trong chat hay không, vì đoạn chat không được sao lưu.
- Phiếu nào cần chủ hay không là đánh giá khi đọc lại, chưa hỏi chủ của văn phòng đó.
- Phép thử 15 câu do người viết đề xuất này ra đề và chấm, mỗi cách một lượt. Số đủ để thấy lỗi, không phải điểm chính xác.

## 10. Cần duyệt

### 10.1 Ba điều phải quyết

| Số | Câu hỏi | Đề xuất |
|---|---|---|
| Q1 | Việc nội bộ đạt chấm chéo là xong, không chờ chủ? | **Có.** Tiền, giảm giá, đăng bài, hứa với khách, xoá, sửa luật vẫn chờ chủ |
| Q2 | Lời chủ gõ trong chat được ghi thẳng thành trí nhớ "đã duyệt"? | **Có**, khi máy xác minh đúng chữ chủ gõ. Mỗi ngày CEO đọc lại danh sách đã ghi để chủ sửa |
| Q3 | Áp cho ai trước? | **All1 trước**, chạy ổn mới tới khách này, rồi vào bộ cài cho khách mới |

### 10.2 Ba đợt

| Đợt | Gồm | Xong khi |
|---|---|---|
| **1. Hỏi, duyệt và nhớ ngay trong chat** | A1 đến A7, E1 đến E6, E9 | Dựng lại 20 phiếu của khách: còn tối đa 3 phiếu chờ chủ. Thử lại 15 câu chỉ bằng trí nhớ: đúng từ 13, không câu nào sai mà chắc. Khôi phục thử sang thư mục khác: đủ trí nhớ từng vai và bình luận |
| **2. Đưa kiến thức mới vào bộ khung** | B1 đến B11, mục 5, E7, E8 | Thử đối chứng cũ và mới bằng tình huống hư cấu của ít nhất 4 ngành, như docs/32 mục 9 |
| **3. Sửa máy, nâng cấp khách** | A8, D1 đến D6, E10, E11, mục 8 | Kiểm thử đủ bộ đạt. Khách chạy 3 ngày không phiếu nào kẹt quá 48 giờ |

Bộ nhớ đi cùng đợt 1 vì duyệt trong chat mà không ghi lại đúng lời chủ thì hôm sau AI vẫn làm sai. Mỗi đợt ra một bản riêng, có kiểm thử, và chỉ cài lên All1 khi chủ dự án bảo cài.

## 11. Đợt 1 đã làm gì

| Mục | Nằm ở | Cách làm |
|---|---|---|
| A1 Chủ ở cửa nào thì hỏi ở cửa đó | `so_cho_chu.cua_chinh`, `office_hook` | Hết mỗi lượt, máy đọc bản ghi phiên: đúng chữ chủ gõ thì ghi chủ đang dùng Claude. Lượt chủ mở thì CEO hỏi **bằng chữ kèm nút cuối lượt**, không mở biểu mẫu: biểu mẫu chặn cả đoạn chat, và câu bấm trong đó không xác minh được là chữ chủ gõ |
| A2 Vai khác hỏi qua CEO | `office_hook`, `question_watch.cau_dang_mo` | Chủ dùng Claude thì câu hỏi vào sổ ngay, không đứng chờ 9 phút, không hỏi lặp. Lượt hẹn giờ không còn xoá câu hỏi cũ |
| A3 Việc nội bộ đạt chấm chéo là xong | `phan_lan` | Tám Làn Đỏ, việc có tiền, việc giao người vận hành vẫn chờ chủ. Tên phiếu nói đăng, gửi khách, giảm giá, xoá thì máy tự xếp Làn Đỏ. **Kỹ năng vừa có lỗi tới khách thì chủ duyệt tới khi đạt lại 3 phiếu liền.** Chủ đổi lại được bằng một câu |
| A4 Phiếu ghi lời chủ | `ghi_loi_chu` | Lời chủ thành trí nhớ ngay, sổ tay sửa theo đó không phải duyệt lại |
| A5 Duyệt theo số trong chat | `so_cho_chu`, công cụ `viec_cho_chu` | "duyệt 1, 3, bỏ 2". Máy giữ số nào là việc gì và đọc lại câu chủ. "Duyệt hết" không gồm Làn Đỏ |
| A6 Phiếu sau không đợi dấu duyệt | `office_ops._mo_phieu_sau` | Trừ khi phiếu trước là Làn Đỏ |
| A7, E3 Duyệt sổ tay theo dòng | `wiki_sync.dong_cho_duyet` | Bản chủ duyệt gần nhất vẫn hiệu lực; chỉ dòng mới chờ. Kho từ bản cũ được lấy lại bản đã duyệt |
| E1, E2, E6 Lời chủ thành trí nhớ | `loi_chu` | Kiểm đúng chữ chủ gõ, số tiền phải có trong lời chủ hay câu vừa hỏi, đóng điều cũ, kê chỗ còn ghi điều cũ. Điều chủ chốt tách khỏi phần CEO ghi thêm |
| E4 Quy tắc hiện hành | `wiki_sync._rut_gon_trang` | Lời chủ đứng đầu, cắt giữa hai dòng, nói rõ còn mục nào, ô mẫu được điền |
| E5 Bình luận đủ chữ | `phieu_tep` | Không cắt ở 500 nữa |
| E9 Sao lưu đủ | `github_backup`, `company_backup` | Thêm trí nhớ từng vai, bình luận, lời chủ, sổ duyệt; giữ gói của 7 ngày; báo tệp quá lớn; che họ tên khách từ hai chữ đi sau xưng hô |

**Khác đề xuất ban đầu:** trí nhớ do vai AI ghi (`memory_remember`) chỉ được coi là đã kiểm khi có nguồn; và cấp Lv.4, Lv.5 thôi mời chủ bấm lên cấp, vì việc nội bộ đã không chờ chủ.

**Đo lại trên bản chép dữ liệu của khách (24/12/2026):**

| Phép thử | Trước | Sau đợt 1 | Đích |
|---|---|---|---|
| 20 phiếu đang kẹt, chạy qua cổng duyệt mới | 20 phiếu chờ chủ | 16 phiếu tự xong, 4 phiếu chờ. Một trong 4 đã có lệnh rõ của chủ trong chat, nên thực tế còn 3 | Tối đa 3 |
| 15 câu, chỉ dùng trí nhớ | Đúng 6, đúng một phần 4, không có 4, sai mà chắc 1 | Đúng 12, đúng một phần 3, sai mà chắc 0 | Đúng từ 13 |
| Khôi phục sang thư mục khác | Mất trí nhớ từng vai và đuôi bình luận | Đủ trí nhớ từng vai, bình luận, lời chủ; mất gói đầy đủ thì bản chữ vẫn dựng lại được | Đủ |

Phép thử 15 câu **thiếu 1 câu so với đích**. Ba câu còn thiếu: phần mềm báo "đã gửi" có đáng tin không, chủ thích làm việc thế nào, đội đã mắc lỗi gì. Hai câu là bài học vận hành (E7, E8, đợt 2). Câu về chủ chỉ đầy lên khi chủ nói ra và CEO ghi bằng nhóm `lam_viec_voi_chu`. Cách đo: một AI đọc các quyết định cũ rồi ghi lại bằng công cụ mới mà không biết trước câu hỏi, một AI khác trả lời; mỗi bên một lượt, người viết chấm.

**Kiểm thử:** bộ Python đầy đủ 3.116 đạt, 3 hỏng vì ghim câu chữ và luật cũ; sửa xong chạy lại các tệp liên quan thì đạt hết. Mã web không đổi nên không chạy bộ kiểm thử web. Chưa chạy trên một văn phòng thật có chủ nhắn tin.

**Nâng cấp công ty đang chạy:** hai công cụ mới (`viec_cho_chu`, `ghi_loi_chu`) được thêm quyền, nhóm hook CEO của bản cũ được thay hẳn, hook chủ tự thêm giữ nguyên. Các phiếu đã nằm ở `CHỜ DUYỆT` từ trước không tự đóng: CEO đọc cho chủ theo danh sách.

**Còn thiếu khi nâng cấp (đã sửa ở đợt 2, mục 12):** bộ cập nhật chỉ chép tệp trong `forms/` khi công ty chưa có, nên `bao-cao-ngay.md` và `quyet-dinh.md` mới không vào công ty đã cài. Kỹ năng `bao-cao-dieu-hanh` đã chứa khối mẫu mới nên báo cáo không sai. Cách sửa: biểu mẫu còn nguyên gốc thì thay bản mới, đã sửa tay thì giữ.

**Giới hạn:** máy không nhận ra tên khách chỉ có một chữ hay không có xưng hô đi trước. Mẫu tin nhanh, chatbot, AI của kênh nằm ngoài máy nên không dò được điều cũ ở đó.

## 12. Đợt 2 đã làm gì

| Mục | Nằm ở | Cách làm |
|---|---|---|
| B1, B2 Tìm khách rơi khỏi danh sách chờ | `tin_khach`, tệp `ra-moi-gio.md` cạnh kỹ năng trả lời khách | Ban ngày, mỗi giờ một lượt đánh thức là lượt rà. Sale xem **bốn** danh sách, tìm khách đã đủ thông tin mà chưa có đơn. "Xong" là đơn hay lịch đã có mã |
| B3, B9, B10 Soát AI trước khi cho gặp khách | Kỹ năng mới `soat-ai-kenh-chat` | Kê đủ 7 bên có thể đang nhắn khách, mỗi hội thoại một bên giữ, một nguồn giá, 9 dữ kiện phải có, thử 10 câu. Sửa tài liệu mà hỏi lại 3 lần vẫn sai thì là lỗi cài đặt |
| B4 Đổi một điều thì sửa mọi bản sao | `bang-gia-va-chinh-sach` | Thêm bảng "Bản sao ngoài máy": kho và bộ não ALL1, mẫu tin, chuỗi tin, bot, ảnh, web, bài ghim |
| B5, B6, B7 | `tra-loi-khach-all1`, `cham-khach-im-lang`, `LUAT-CHUNG` | Khách đã mua, đã huỷ, đang khiếu nại thì không mời mua. "Đã gửi" khác "đã tới". Kết luận từ tin nhắn và đơn, không theo nhãn |
| B8 Đồng hồ khiếu nại | `tin_khach.nhac_khieu_nai` | Khiếu nại chờ chủ quá 2 giờ: bot nhắn chủ và CEO nói với chủ trong đoạn chat. Tối đa 3 lần, cách nhau 2 giờ, từ 7:00 tới 22:30. Khiếu nại đứng đầu danh sách việc chờ, có ghi đã chờ bao lâu |
| B11 | `bao-cao-hoi-thoai` | Đếm theo khách đã xử lý, có dòng "Chưa kiểm" |
| Mục 5 | `theo-nganh/ban-hang-online.md`, `wiki/san-pham.md` | Thêm nhóm đồ chăm sóc sức khoẻ thu tiền khi giao; trang sản phẩm thêm 7 dòng chính sách và bảng riêng cho đồ sức khoẻ, đồ điện, đồ ăn, đồ trẻ em |
| D4, E7 Lỗi lặp thành luật chung | `so_loi`, công cụ `so_loi` | Máy ghi đủ các điểm bắt sửa, bỏ mã, tên, đường dẫn. Lặp ở từ 2 phiếu thì CEO viết một luật chung trong báo cáo ngày. Luật vào trí nhớ ngay, vào kỹ năng khi chủ duyệt. Tối đa 3 luật chờ duyệt một lúc. Lỗi cũ trong 45 ngày được nạp lại |
| E8 Bàn giao ca | `ban_giao_ca`, `save_handoff` | Mỗi việc còn dở một dòng đủ bốn ô: việc gì, khách hay việc nào, mã đủ, hạn đủ ngày giờ. Thiếu vẫn lưu, và báo rõ dòng nào thiếu gì. Giờ trong `ops/STATE.md` là giờ Việt Nam |
| Biểu mẫu khi nâng cấp | `workspace_upgrade` | Biểu mẫu chưa ai sửa thì thay bản mới, đã sửa tay thì giữ |

**Khác đề xuất ban đầu**

- B2 ghi ba danh sách. Khi dựng tình huống thử thì thấy khách được AI đáp "cảm ơn chị" mà chưa có đơn nằm ở danh sách thứ tư (trạng thái `AI`), nên lượt rà xem bốn danh sách.
- Người chấm đưa chưa đủ ba điểm sửa thì máy tự chêm câu soạn sẵn, kể cả câu không hợp việc ("Cô đọng câu mở đầu 3 giây"). Sổ lỗi không ghi các câu này. Câu chêm vẫn tới tay người làm; bỏ nó là việc của đợt 3.
- Kỹ năng thêm cho một vai sau khi đã dựng công ty trước đây không hiện trong danh sách kỹ năng của vai đó. Nay tự thêm, trừ khi chủ đã sửa danh sách.

**Thử đối chứng (24/12/2026).** Bảy công ty hư cấu, sáu mẫu ngành, 31 hội thoại. Mỗi lượt là một AI cùng loại với vai Sale, không biết đang được so. Thang chấm viết trước khi chạy.

| | Kỹ năng cũ | Kỹ năng mới |
|---|---|---|
| Bộ 1 (4 công ty), bản đầu, mỗi bên 2 lượt | 32 trên 44 | 42 trên 44 |
| Bộ 1, sau khi sửa ba chỗ lộ ra, 1 lượt | | 22 trên 22 |
| Bộ 2 (3 công ty, tình huống mới), mỗi bên 1 lượt | 7 trên 14 | 14 trên 14 |
| Riêng khách rơi khỏi danh sách chờ, cả hai bộ | 0 trên 14 | 19 trên 19 |

Với khách đang nằm trong danh sách chờ, kỹ năng cũ đã làm tốt: chỉ thua ở chỗ không đánh dấu khiếu nại để máy đếm giờ. Phần hơn thật sự là tìm ra khách bị bỏ rơi.

Bản đầu của kỹ năng mới kém bản cũ ở ba chỗ, đã sửa: tự lên đơn khi nhân viên đang giữ khách; im luôn với khách vừa được bot khác báo sai giá; không đáp khách nói "để sau".

- **`soat-ai-kenh-chat`:** thử 1 lượt trên một công ty hư cấu có gài 4 chỗ sai và 1 câu chưa thử. Tìm ra đủ, phân biệt được lỗi tài liệu với lỗi cài đặt, kết luận "Chưa bật".
- **Luật từ lỗi lặp:** lấy lịch sử chấm thật của All1 (bản chép, 45 ngày): 2 kỹ năng có lỗi lặp ở 11 và 4 phiếu. CEO viết 9 luật, máy nhận cả 9. Vì vậy mới có mức tối đa 3 luật một lúc.

**Kiểm thử:** bộ Python đầy đủ 3.173 đạt, 1 bỏ qua, không hỏng phép nào. Mã web không đổi nên không chạy bộ kiểm thử web.

**Chưa chứng minh được:** tỷ lệ chốt có tăng không, và lượt rà tốn thêm bao nhiêu lượt dùng mỗi ngày trên một shop đông khách. Người viết đề xuất cũng là người ra đề và chấm. Chưa chạy với khách thật.

**Khi cập nhật công ty đang chạy:** thêm công cụ `so_loi` cho CEO; trang `wiki/san-pham.md` của công ty giữ nguyên, các dòng mới chỉ có ở công ty dựng mới, còn công ty cũ được kỹ năng `soat-ai-kenh-chat` hỏi đủ 9 dữ kiện. Lượt rà chỉ chạy khi vai Sale & CSKH đang bật và đoạn chat Sale đang mở. Đồng hồ khiếu nại không cần hai điều đó.

## 13. Đợt 3 đã làm gì

| Mục | Nằm ở | Cách làm |
|---|---|---|
| A8 Phiếu chờ lâu | `phieu_cu`, trong danh sách `viec_cho_chu` | Từ 3 phiếu nội bộ đã đạt chấm chéo mà chờ quá 48 giờ thì gộp thành một dòng "Cho xong một lượt". Việc kẹt đã quá hạn, hoặc đã có phiếu khác làm xong thay, gộp thành dòng "Đóng một lượt". Chủ nhắn một số. Lúc làm, máy xét lại từng phiếu. Làn Đỏ, tiền, khiếu nại, việc đưa ra ngoài không bao giờ vào dòng gộp |
| D1 Sale xem tin quá dày | `tin_khach`, lệnh `sale_truc` | Chủ nói kênh đã có AI khác trả lời trước thì Sale là dự phòng: ban ngày 15 phút, ban đêm 30 phút, đang có khách 5 phút. Chủ chưa nói mà hai ngày gọi từ 150 lần, trả lời chưa tới một phần mười, thì CEO hỏi chủ một lần. Máy không tự đổi |
| D2 Đoạn chat phòng chạy theo đoạn chat con | `luot_theo_con`, hai hook | Xem dưới |
| D4 Câu sửa máy tự chêm | `office_ops`, `cham_cheo` | Bỏ hẳn. Chấm trượt mà không ghi sai gì thì công cụ từ chối. Người làm chỉ nhận điều người chấm nói |
| D5 Giờ | Lời đánh thức, lệnh web, công cụ phiếu | Lời nào máy gửi cũng kèm giờ Việt Nam, kết quả công cụ phiếu có ô `gio_may_chu`. Trước đây lời đánh thức không có giờ nên AI phải đoán. Giờ không còn theo múi giờ của máy |
| D6 Bước khởi tạo | `buoc_khoi_tao` | Bước nào kho đã chứng minh thì tự xong, có ghi bằng chứng. Bước 1 và 2 chỉ dựa vào lời duyệt của chủ. Chủ kéo về "chờ" thì máy không kéo lại |
| E10 Bản cũ của trang | `tri_nho_dem`, 03:30 mỗi đêm | Giữ bản đang dùng, mọi bản chủ đã duyệt, bản cuối mỗi ngày nếu khác bản trước. Bản bỏ ra cất nguyên vào `.memory/tri-nho-cu/`, đi theo gói sao lưu đầy đủ. Bản soi chỉ còn điều đang hiệu lực |
| E11 Tự soát trí nhớ | `tri_nho_dem`, đọc ở `so_loi` lúc CEO làm báo cáo ngày | Tìm: chữ cắt cụt, ô mẫu chưa điền, chỗ còn ghi điều chủ đã đổi, một món hai giá, tệp quyết định cũ chưa vào trí nhớ. Mỗi chỗ nhắc tối đa 3 đêm. Bộ 15 câu ở mục 7.1 thành bài kiểm `tests/test_137`, chạy trên một tiệm bánh hư cấu |
| Mục 8 Văn phòng dựng riêng | Lệnh `nhan-cong-ty`, `giu-all1-chat` | Giữ nguyên dữ liệu và các vai đang bật, chỉ nối lại phần mềm, sổ máy và cổng. Ba tệp bị sửa được chép lại trước |
| Mục 8 Quyết định cũ | `quyet_dinh_cu`, công cụ `ghi_loi_chu` | CEO đọc tệp cũ và nêu từng điều còn dùng. Chủ xác nhận bằng số thì mới thành trí nhớ đã duyệt, mang ngày cũ, không đè lên điều chủ chốt sau đó |

**D2, nguyên nhân.** Đoạn chat A mở đoạn chat B thì mỗi lần B hết lượt, Claude Desktop tự gửi vào A một lời "phiên … vừa xong một lượt" và A chạy một lượt. Văn phòng đã có đường riêng để gọi đúng người, nên các lượt đó gần như chỉ đáp "đã nhận". Trên All1 có 211 lượt như vậy, 184 lượt không làm gì. Ở khách này, mỗi lần Sale xem tin là đoạn chat phòng chạy theo, bằng model đắt hơn.

Nay hook chặn lời đó khi chắc là thừa: con không nhắc tên phòng, không hỏi, không nhờ, không báo sai lệch. Máy gọi con làm theo lịch thì chỉ cần con không nhắc tên phòng. Không chặn ở đoạn chat CEO, và khi chủ vừa gõ vào chính đoạn chat phòng đó trong 3 giờ qua.

**Đo trên dữ liệu thật** (bản chép, đã xoá sau khi đo)

| Phép đo | Trước | Sau |
|---|---|---|
| Khách: danh sách chờ chủ | 30 dòng | 14 dòng: 16 phiếu nội bộ thành 1 dòng, 2 việc kẹt cũ thành 1 dòng, 4 việc Làn Đỏ vẫn đứng riêng, 8 trang sổ tay. Tính như đã qua thêm 3 ngày; ngay lúc sao lưu là 17 dòng |
| All1: bản soi sổ tay | 1.466 KB | 83 KB |
| Khách: bản soi sổ tay | 390 KB | 56 KB |
| All1: số bản trong trí nhớ | 172 | 70. Tra theo ngày trong 10 ngày gần nhất ra đúng như cũ |
| All1: bước khởi tạo còn "chờ" | 7 trên 10 | 2 trên 10 |
| All1: 211 lượt phòng chạy theo con | 0 lượt bị chặn | 77 lượt bị chặn: 69 lượt không làm gì, 8 lượt chỉ tra cứu. Cả 19 lượt có ghi, nhắn hay sửa đều được giữ. Chưa tính luật "máy gọi theo lịch" |
| Bộ 15 câu, công ty hư cấu | chưa có | 15 trên 15, mỗi câu chỉ xét có đáp án trong phần đoạn chat mới nhìn thấy hay không |

**Lỗi tìm ra khi đo, đã sửa**

- Tra trí nhớ theo nghĩa bị bản cũ chiếm chỗ. Trên All1, trong 30 kết quả gần nhất chỉ có 1 đến 6 trang đang dùng trên 13. Nay chỉ tìm trong bản đang dùng, trừ khi hỏi chuyện cũ.
- Quy tắc hiện hành của All1 vẫn là bản dựng ngày 15/12, còn ba ô mẫu, dù đã cài 5.3.85: máy chỉ dựng lại khi có người sửa sổ tay. Nay mỗi đêm dựng lại một lần.

**Đã thử trên Claude Code 2.1.355 đi kèm app** (thư mục cấu hình tạm, không đăng nhập): lời bị chặn tốn 0 lượt gọi model, hook `Stop` không chạy, và hook đang chờ việc của đoạn chat vẫn sống, gọi được lượt mới sau một, hai, ba lời bị chặn liên tiếp. Chưa nhìn trong cửa sổ Claude Desktop: đoạn chat phòng có thể hiện một dòng nhỏ mỗi lần chặn.

**Kiểm thử:** bộ Python đầy đủ 3.227 đạt, 1 bỏ qua. Lượt đầu hỏng 3 bài, cả 3 ghim cách làm cũ (lời đánh thức chưa có giờ, bản soi còn chép lịch sử), đã sửa theo cách mới. Mã web không đổi.

**Sau khi cài lên All1** (08:26 ngày 25/12): bộ lọc D2 chặn lượt đầu tiên trên máy thật lúc 08:25, đúng loại lượt thừa: Đăng bài xong việc mà không nhờ gì phòng Leader. Đoạn chat phòng có ghi một dòng "operation blocked by hook" kèm lý do.

**Lỗi có từ trước, thấy lúc kiểm All1:** gỡ bài đang hẹn bằng lời nhắn trong chat thì bài thay nằm im. Sửa ở bản 5.3.87, xem mục 14.

**Chưa chứng minh được**

- Điều kiện xong của đợt này là khách chạy 3 ngày không phiếu nào kẹt quá 48 giờ. Phải nâng cấp máy khách mới đo được.
- Bộ 15 câu xét đáp án có nằm trong phần AI nhìn thấy, không chấm AI trả lời. Phép thử ở mục 11 mới là chấm câu trả lời.
- Số lượt dùng tiết kiệm được mỗi ngày. Máy có đếm ở `.memory/luot-theo-con.json` và `.memory/tin-khach.json`.

**Các bước nâng cấp khách này** (làm trên máy khách, chạy bằng `ai-office` của bản mới)

1. Sao lưu GitHub của cả hai văn phòng. Tắt bản dựng riêng và tác vụ tự khởi động của nó.
2. Chạy tệp cập nhật cho công ty chính.
3. `ai-office nhan-cong-ty --path <thư mục văn phòng hai> --cong 8081,3101 --thu`. Đọc kết quả, rồi chạy lại không có `--thu`. Báo trùng mã thì thêm `--slug <mã mới>`.
4. `ai-office --workspace <thư mục văn phòng hai> upgrade-company --apply`, rồi bật văn phòng hai trên web.
5. Chủ chọn văn phòng nào giữ ALL1 Chat: `ai-office giu-all1-chat --ma-ket-noi <mã> --cong-ty <mã công ty>`. Văn phòng kia tắt vai Sale & CSKH.
6. Mở lại Claude Desktop, gõ `/truc-ban` ở từng công ty.
7. Chủ nhắn CEO "còn gì cần duyệt không". Danh sách gộp hiện ra, trả lời bằng số.
8. Báo cáo ngày đầu tiên, CEO bắt đầu đọc 17 tệp quyết định cũ, tối đa 5 tệp một ngày, chủ xác nhận bằng số.

## 14. Gỡ và thay bài đang hẹn ngay trong chat (bản 5.3.87)

**Chuyện đã xảy ra trên All1.** Ngày 24/12 chủ nhắn "Ổn, gỡ bản cũ" cho hai bài. CEO tự chuyển hai bài cũ về Bản nháp trên Facebook, nhưng sổ đăng vẫn ghi chúng đang hẹn. Máy chỉ hẹn mỗi giờ một bài, nên hai bài thay được đồng ý ba lần mà vẫn bị bỏ qua, không ai được báo. Nút "Gỡ khỏi lịch" trên web làm đúng; đường chat thì không có.

Cùng chỗ đó còn hai lỗi khác: chủ nhắn "bỏ bài" cho bài đang hẹn thì sổ chỉ ghi lời bỏ, bài vẫn lên Facebook; và `them_bai_le` báo bài tuần sau chỉ hiện từ 17:00 Chủ nhật, trong khi web đã hiện ngay khi có lô.

| Chỗ | Nay làm gì |
|---|---|
| `lam_theo_lenh(loai="bac_bo")` với bài đang hẹn | Đi đúng đường nút trên web: ghi lời bỏ của chủ, giao Đăng bài chuyển về bản nháp, kiểm lại rồi ghi sổ. Bài đã nằm sẵn trong bản nháp thì chỉ kiểm và ghi sổ |
| `ghi_lenh_chu` | Câu lệnh nói gỡ, thay, bỏ một bài đang hẹn thì nhắc CEO dùng công cụ trên, đừng tự chuyển trên Chrome |
| Duyệt bài mà giờ đó còn bài khác | Lời đáp nói ngay bài nào đang giữ giờ, và việc CEO làm tiếp (`buoc_tiep`). `them_bai_le` cũng báo trước |
| Danh sách chờ chủ, tin Telegram | Có dòng "Gỡ bài cũ để đăng bài mới". Chủ nhắn "duyệt 1" là gỡ |
| Lịch tuần trên web | Bài đã đồng ý mà bị giữ giờ hiện "Chưa vào lịch" kèm lý do, không còn ghi "Đã đồng ý" |
| Người gác | Bài kẹt quá 15 phút sau lời đồng ý thì báo CEO một lần. Chủ đã bảo gỡ mà 60 phút sau bài còn trong lịch thì giao lại một lần, rồi báo người cài đặt |

Chỉ ghi "đã gỡ" mà thiếu lời bỏ của chủ thì máy hẹn lại chính bài cũ, vì lời đồng ý cũ còn hiệu lực. Vì vậy hai việc luôn đi cùng nhau, trong `go_lich`.

**Đã thử trên bản chép sổ của All1** (trong bộ nhớ, sổ thật không đổi): máy nhận ra đúng hai cặp bài đang kẹt, và gỡ xong thì chọn đúng hai bài mới. Sau khi cài, chủ thử thật ngay trong đoạn chat CEO sáng 25/12: 10:11 nhắn gỡ hai bài cũ và đăng hai bài mới; 10:13 Đăng bài kiểm trên Facebook và ghi đã gỡ; 10:30 máy mở lượt; 10:37 và 10:41 hai bài mới nằm trong lịch Facebook, đọc lại đúng giờ, đúng chú thích.

**Đã thử trọn luồng bằng chính gói 5.3.87** trên một công ty thử tách riêng: máy chủ web và máy chủ công cụ chạy thật, chỉ câu chủ gõ và thao tác trên Facebook là giả. 24 trên 24 bước đạt:

- Chủ nhắn "Đăng luôn bài…": bài vào lô, được đồng ý theo lệnh, sau 15 phút máy mở lượt, Đăng bài thấy đúng bài, ghi đã hẹn.
- Chủ nhắn "Ổn, gỡ bản cũ": đúng ca hỏng ở trên, lượt kế tiếp hẹn bài mới, không hẹn lại bài cũ.
- Phải từ chối: CEO tự ghi lệnh khi chủ chưa nhắn; chủ bảo "khoan"; tin của máy hay đoạn chat khác kể lại lời chủ.

**Kiểm thử:** bộ Python 3.168 đạt, 1 bỏ qua, 2 hỏng vì PowerShell không kịp trả lời lúc máy quá tải; chạy lại riêng thì đạt. Phần video 67 đạt, hai bài trên trình duyệt đạt, bộ web 1.035 đạt (1 bài hỏng vì cùng lý do, chạy lại thì đạt).

## 15. Quyết trong chat thì web cũng xong, và đồng ý nhanh các làn (bản 5.3.88)

Chủ dự án yêu cầu ngày 25/12/2026, sau khi nhắn CEO xong mà câu hỏi vẫn bật lên trên web 13 phút sau.

**Câu hỏi còn treo trên web.** Hai nguyên nhân: chủ gõ trong chat thì máy chỉ đóng thẻ "Bước tiếp", không đóng câu hỏi thật; và câu đóng thẳng trong kho thì trang đang mở không được báo. Nay:

| Khi | Câu hỏi trên web |
|---|---|
| Mọi mã trong câu đang hỏi đã được chủ quyết sau lúc hỏi, ở cửa nào cũng tính | Tự đóng ở lần trang hỏi máy chủ kế tiếp |
| Lời chủ gõ nêu đủ mã, hoặc nhắc đúng một lựa chọn; hoặc CEO ghi `cau_hoi` khi gọi `ghi_lenh_chu`, `ghi_loi_chu` | Đóng ngay, lưu lời chủ làm câu trả lời |
| Đoạn chat hỏi lại đúng việc cũ | Thẻ cũ mất, chỉ còn một thẻ |
| Chủ gõ thẳng vào đoạn chat của phòng đang có đúng một câu chờ | Đóng khi hết lượt |

Hook nhắc CEO mã câu hỏi còn trên web mỗi khi chủ nhắn. Chủ hỏi lại ("… là sao?") thì không tính là trả lời. Dò lại 38 câu đã trả lời của All1, luật đầu tiên đóng sớm 1 câu; đã siết còn 0.

**Các làn trên All1, 24 và 25/12.** 22 lượt duyệt, cả 22 là Làn Vàng đã đạt chấm chéo, cả 22 bấm trên web. Lý do: phiếu tạo trước bản 5.3.84 mang sẵn dấu "chờ chủ", và dấu đó không được xét lại.

| Chỗ | Nay |
|---|---|
| Dấu "chờ chủ" do máy tự gắn lúc tạo phiếu | Xét lại khi đạt chấm chéo. Giữ nguyên khi người giao nói rõ chủ duyệt (cột `chu_yeu_cau`), có tiền, là Làn Đỏ, hay đưa ra ngoài |
| Danh sách chỉ một việc | "ok", "đồng ý", "ừ" là đủ, khi danh sách vừa đọc trong 3 giờ |
| Nhiều việc | "duyệt cả 6 bài" khi đúng số dòng vừa đọc; "duyệt hết, cả làn đỏ"; "đồng ý hết các bài". "Duyệt hết" một mình vẫn không gồm Làn Đỏ và bài đăng |
| Bài Fanpage, đề xuất chỉnh kỹ năng | Duyệt bằng số. Bài đổi sau khi đọc thì phải đọc lại |
| Việc kẹt cần chủ | Chủ trả lời trong chat, câu đó vào phiếu và phiếu chạy lại |
| Làn Đỏ tốn tiền hay tín dụng | Số tiền nằm ngay trong dòng đọc cho chủ, nên duyệt đúng số dòng là đủ. Số trong phiếu tăng sau khi đọc thì từ chối |

Vẫn là của chủ, không đổi: chuyển tiền, đổi tài khoản nhận tiền, nâng trần tiền quảng cáo, cho quảng cáo tự chạy ở cấp cao hơn.

**Lỗi hiểu câu tìm ra khi làm, đã sửa:** "duyệt 1, đừng duyệt 3" từng bị đọc là duyệt cả 3; "1 ok, 2 sửa" bị đọc là duyệt cả hai; "duyệt 2 bài" bị đọc là duyệt số 2.

Trang web cũng thôi báo "chưa kết nối được máy văn phòng" khi mới trượt một lần hỏi; trượt hai lần liền mới báo.

Biểu tượng tab trình duyệt và biểu tượng khi lưu web ra màn hình điện thoại đổi từ hình pixel sang logo All1, lấy từ all1.vn theo yêu cầu của chủ dự án.

**Kiểm thử:** trọn luồng trên công ty thử đạt 34 trên 34 bước, với máy chủ web và máy chủ công cụ chạy thật. Bộ Python đầy đủ 3.233 đạt, 1 bỏ qua, 4 hỏng: hai bài ghim câu chữ cũ, một bài lấy giờ từ lúc bắt đầu cả bộ, một bài đo tốc độ lúc máy bận; sửa ba bài đầu rồi chạy lại thì cả bốn đều đạt. Phần video 67 đạt, bộ web 1.037 đạt, hai bài trên trình duyệt đạt với bản web mới (bài văn phòng 3D hết giờ chờ một lần lúc máy bận, chạy lại riêng thì đạt).
