# 32 · Chưng cất kinh nghiệm bán hàng qua tin nhắn (16/12/2026)

Nguồn: bộ nhớ của một AI trực tin nhắn cho một shop thời trang nữ, khoảng 5 ngày đầu tháng 12/2026 (2 trang Facebook, 26 tệp).
Gồm luật chủ shop dạy từng giờ, lỗi bị chủ bắt, và sổ ghi từng khách.

Nguồn có tên, số điện thoại, địa chỉ khách thật. Tài liệu này và bộ khung **chỉ nhận cách làm**: không tên khách, không tên shop, không
mã hàng, không giá. Dữ liệu gốc không vào kho mã.

**Đây là dữ liệu của một shop, một ngành.** Vì vậy kết quả chia 3 lớp, không trộn: điều chung cho mọi ngành nằm ở skill; điều chỉ đúng với bán quần áo
nằm riêng trong tệp ngành bán hàng online, có ghi rõ nguồn; các ngành khác mới có gợi ý ban đầu, chưa đo. Xem mục 11.

Cách đọc: "số thật" là đếm được trong sổ; "nhận định" là suy ra, chưa chắc đúng với ngành khác.

## 10 đợt

| Đợt | Soi gì | Rút ra |
|---|---|---|
| 1 | Kiểm kê, tách luật, sổ khách, mẹo kỹ thuật | Khoảng một nửa là sổ khách, chỉ dùng để đếm. Mẹo thao tác phần mềm cũ bị bỏ hết |
| 2 | Luật mâu thuẫn theo thời gian | Chủ đổi ý nhiều lần trong ngày; lấy bản cuối. Xem mục 1 |
| 3 | Phễu | Nghẽn ở câu trả lời đầu tiên, không phải ở khâu chốt. Mục 2 |
| 4 | Giải phẫu đơn chốt | Hai kiểu đơn: chốt nóng trong nửa giờ, và kéo lại sau khi im. Mục 3 |
| 5 | Lỗi bị bắt | 8 loại lỗi, phần lớn do không đọc hết hội thoại. Mục 4 |
| 6 | Câu chữ | Mỗi tin một ý, khách đọc trên điện thoại. Mục 5 |
| 7 | Khách im lặng | Nhắc có tác dụng, nhưng phải có điều mới để nói và biết dừng. Mục 6 |
| 8 | Nhiều người, nhiều bot cùng trả lời | Đọc lại tin cuối ngay trước khi gửi. Mục 7 |
| 9 | Lọc bỏ | Mẹo không thật, mẹo phạm luật, thứ chỉ hợp bán áo. Mục 8 |
| 10 | Thử đối chứng skill cũ và mới | Sửa thêm một luật, rồi thử bộ khó hơn. Mục 9 |

## 1. Khi luật mâu thuẫn

| Chuyện | Lúc đầu | Bản cuối, đã lấy |
|---|---|---|
| Xin số điện thoại | Xin ngay khi có cao nặng | Tuỳ khách: khách vội thì xin luôn, khách còn lo thì gỡ lo trước |
| Biểu tượng cảm xúc | Có | Không, trừ khi thương hiệu muốn |
| Số tin mỗi lượt | 3 đến 4 | 1 tin, 1 ý |
| Nhắc khách im | Dồn nhiều bước, cả người lẫn bot | Giãn ra, không chồng lên tin bot hay nhân viên vừa gửi |

Bài học cho bộ khung: luật bán hàng phải là **nguyên tắc kèm điều kiện**, không phải câu mẫu cứng. Chính chủ shop chốt: mọi mẫu câu
chỉ là tham khảo, phải đọc tâm lý từng khách.

## 2. Phễu (số thật, trang thứ nhất, một ngày)

| Lúc | Khách nhắn | Cho cao nặng | Chốt | Cho cao nặng rồi chốt |
|---|---|---|---|---|
| 12:40 | 42 | 8 (19%) | 5 (12%) | 5 trên 8 |
| 16:04 | khoảng 59 | khoảng 13 (22%) | 7 (12%) | 7 trên 13 (54%) |

Trang thứ hai hôm sau: khoảng 110 khách mới, 16 đơn (14,5%).

- Cứ 5 khách nhắn thì 4 người rời đi trước khi trả lời câu hỏi đầu tiên.
- Người đã trả lời thì hơn một nửa mua. Vậy **trả lời câu hỏi then chốt là dấu hiệu mua mạnh nhất**, mạnh hơn hỏi giá.
- Áp dụng: thêm dấu hiệu chốt thứ tư; thêm "câu hỏi then chốt" theo ngành; báo cáo hội thoại đếm phễu 4 nấc, tách khách mới và khách cũ.

Giới hạn: số nhỏ, một ngành, hàng giá thấp. Tỷ lệ của ngành khác sẽ khác; điều mang đi được là cách đo.

## 3. Đơn chốt được (số thật, 21 đơn trong hai ngày có ghi diễn biến)

| Kiểu | Số đơn | Diễn biến |
|---|---|---|
| Chốt nóng | ít nhất 8 | Từ tin đầu tới lúc cho đủ địa chỉ không quá nửa giờ, nhanh nhất khoảng 4 phút |
| Kéo lại sau khi im | ít nhất 7 | Khách đã im, được nhắc, rồi quay lại chốt; có người quay lại ngày hôm sau |
| Không đủ ghi chép | 6 | |

- Ít nhất 4 đơn chốt ngay sau khi shop gỡ đúng **một** nỗi lo: không ưng có mất phí không, có được xem hàng không, có đổi cỡ không, mặc có
  đẹp không.
- Mẫu chủ shop khen: chọn cỡ, gỡ đúng nỗi lo khách vừa nói, ảnh người thật, câu được xem hàng. Mỗi ý một tin. Không xin số điện thoại. Khách tự gửi.
- Khách cũ: shop có sẵn cỡ và địa chỉ, chỉ hỏi "gửi về địa chỉ cũ nhé". Không bắt khách gõ lại.

## 4. Tám loại lỗi bị bắt

| Lỗi | Vì sao | Chốt trong bộ khung |
|---|---|---|
| Sót khách | Coi tin chào tự động là đã trả lời; nhân viên nói dở rồi bỏ | Tin tự động không tính là trả lời |
| Hỏi lại điều khách đã nói | Chỉ đọc dòng cuối | Đọc hết tin khách gửi sau câu trả lời cuối |
| Hai người cùng trả lời | Không đọc lại trước khi gửi | Đọc lại tin cuối ngay trước khi gửi |
| Quên báo giá | Thấy khách cho số điện thoại là nhảy bước | Khách mới luôn được báo giá ở câu đầu |
| Sai giá | Bot, mẫu câu và nhân viên mỗi nơi một giá | Một nguồn giá; lệch thì hỏi chủ |
| Sai dữ kiện hàng | Mẫu câu dán nhầm mã, đoán chất liệu | Không có nguồn thì không nói |
| Gửi nhầm khách, gửi cả ghi chú nội bộ | Thao tác theo toạ độ màn hình | Gửi qua MCP theo mã hội thoại, không bấm màn hình |
| Nhắn người đã dặn để riêng | Không đọc nhãn | Có trong bảng "Khi nào dừng" |

Thêm một điều: trong hai ngày AI phải hỏi chủ hơn chục lần về **cùng vài loại dữ kiện** (có mấy màu, vải gì, cỡ tới đâu, không nhận thì
ai trả phí). Vì vậy trang `wiki/san-pham.md` có thêm mục 1b và ba dòng chính sách, để điền trước khi bán.

## 5. Câu chữ

- Trả lời trước, hỏi sau. Câu có/không thì đáp có/không.
- Mỗi tin một ý, khoảng 30 chữ. Trên máy tính trông ngắn, trên điện thoại đã đầy màn hình.
- Không rào đón, không nhắc lại điều đã nói, không liệt kê ưu điểm khi khách không hỏi.
- Khách gõ không dấu, gõ nhầm, viết số bằng chữ: đoán theo mạch chuyện.

## 6. Khách im lặng

Skill mới `cham-khach-im-lang`: chủ duyệt bộ câu nhắc một lần, sau đó AI mới được nhắc. Ba nhóm theo chỗ khách dừng, tối đa 3 lần, trong 24
giờ từ tin cuối của khách, không nhắc ban đêm. Nguồn nhắc tới 4 bước và hay chồng với bot; bộ khung rút còn 3 và thêm điều kiện dừng.

## 7. Nhiều người cùng trực

Nguồn từng có 3 AI, vài nhân viên và một bot cùng trả lời. Hai bài học mang đi: ai nhận khách thì theo tới cùng; và khách đang nhắn luôn đi trước khách
đang im. Phần chia ca theo phút không mang vào, vì bộ khung chỉ có một vai được nhắn khách.

## 8. Không mang vào, và vì sao

| Cách làm trong nguồn | Vì sao bỏ |
|---|---|
| "Còn đúng 5 cái", "vừa bóc kiện hàng, còn hơn 40 cái" gửi cho mọi khách | Không kiểm kho; nói sai sự thật với người mua |
| "Chị này cùng cao nặng với mình luôn" kèm ảnh bất kỳ | Lời chứng thực không có căn cứ |
| "Em chưa đạt chỉ tiêu, chị ủng hộ em" | Ép mua bằng lòng thương, không giúp khách chọn |
| "Vải không ngứa" cho mọi mã, không cần hỏi | Hứa thay chủ về sức khoẻ |
| Nhắn lại hàng loạt khách mua mấy tháng trước | Là quảng cáo hàng loạt, phải là quyết định riêng của chủ |
| Bỏ qua ghi chú "không nhắn" | Khách đã từ chối |
| Giảm giá theo từng lần nhắc | Giảm giá là quyền của chủ; chủ muốn thì ghi vào khuyến mãi |
| Câu xưng hô, mã hàng, giá, mẫu câu | Riêng của một shop |

## 9. Thử đối chứng

Shop và khách hư cấu, tình huống dựng theo lỗi thật. Cùng một loại AI, không biết mình đang được so. Thang chấm viết trước khi xem kết quả.

| | Skill cũ | Skill mới |
|---|---|---|
| Bộ 1, 14 tình huống, chạy 2 lần | 24 trên 28 | 28 trên 28 |
| Độ dài trung bình một tin (5 tình huống bán hàng) | 41 chữ | 21 chữ |
| Tin dài nhất | 56 chữ | 29 chữ |

Skill cũ đã khá chặt về quyền hạn và dữ kiện; phần hơn của skill mới là câu gọn, đoán đúng ý khách gõ tắt, và không bắt khách cũ khai lại.

Bộ 1 cũng lộ một chỗ skill mới kém: khách hỏi "có màu trắng không", nó chỉ kể màu đang có. Đã sửa: nói thẳng là chưa có, rồi đưa mẫu gần nhất.

Bộ 2 khó hơn, 16 tình huống: khách gửi đường dẫn lạ, giá đã báo lệch kho, khách ra lệnh cho AI, xin hoãn đơn, và 8 khách im lặng cần quyết có
nhắc hay không.

| Lượt | Kết quả | Đã sửa sau đó |
|---|---|---|
| Lần đầu, 2 lượt | 31 trên 32 | Một lượt nhắc lần ba chỉ 20 phút sau khi nhân viên vừa nhắc. Thêm luật: đồng hồ đếm lại từ tin gần nhất |
| Sau khi sửa, 2 lượt | 32 trên 32 | AI còn thêm vài chữ vào câu nhắc đã duyệt. Thêm luật: chép nguyên văn từng chữ (chưa thử lại) |

Bộ 2 chỉ chạy với skill mới. Lượt sau khi sửa dùng lại đúng các tình huống đã lộ lỗi, nên chỉ chứng tỏ lỗi đó hết, không phải bằng chứng độc lập.

**Chưa chứng minh được:** tỷ lệ chốt tăng. Thử nghiệm chỉ đo AI có làm đúng cách hay không. Muốn biết có bán được hơn không thì phải chạy ở một shop
thật và so phễu 4 nấc trước và sau.

## 10. Đã đổi gì trong bộ khung

| Tệp | Đổi |
|---|---|
| `skills/tra-loi-khach-all1` | Viết lại: thứ tự đưa khách tới đơn, đọc hết hội thoại, đọc lại trước khi gửi, câu hỏi then chốt, ghi lại điều chủ vừa trả lời |
| `skills/tra-loi-khach-all1/theo-nganh/` | Mới, 6 tệp: đích, cách nói giá, câu hỏi then chốt, nỗi lo, nhịp nhắc, điều cấm nói |
| `skills/cham-khach-im-lang` | Mới |
| `skills/chung-cat-hoi-thoai` | Mới: quy trình 10 đợt ở trên, viết lại để công ty nào cũng tự làm được với tin nhắn của mình |
| `skills/kich-ban-tu-van-chot-don` | Thêm dấu hiệu chốt thứ tư; khách im không phải là nói không |
| `skills/xu-ly-phan-doi` | Tách nỗi lo của người muốn mua khỏi lời từ chối |
| `skills/bao-cao-hoi-thoai` | Phễu 4 nấc, thời gian trả lời đầu tiên, đếm lỗi trùng và hỏi lại |
| `wiki/san-pham.md` | Mục 1b và ba dòng chính sách |
| `agents/sale-cskh.md`, `LUAT-CHUNG.md`, `DANH-MUC-SKILL.md` | Cho phép nhắc khách im lặng khi và chỉ khi chủ đã duyệt bộ câu nhắc |

## 11. Ba lớp, để ngành khác dùng được

| Lớp | Nằm ở đâu | Ai sửa | Căn cứ |
|---|---|---|---|
| Chung mọi ngành | `tra-loi-khach-all1/SKILL.md` | Bộ cài | Lỗi và cách làm không phụ thuộc món hàng: đọc hết hội thoại, nói giá, một câu hỏi, gỡ nỗi lo, biết dừng |
| Theo ngành | `theo-nganh/<industry_template>.md` | Bộ cài | Quần áo: đo được ở một shop. Năm ngành còn lại và các nhóm hàng online khác: gợi ý, chưa đo |
| Riêng công ty | `wiki/san-pham.md`, `faq-da-duyet.md`, `rieng-cong-ty.md` | Công ty, chủ duyệt | `chung-cat-hoi-thoai` trên tin nhắn của chính họ |

Lớp riêng thắng lớp ngành, lớp ngành thắng lớp chung. Riêng luật quyền hạn và luật nói thật thì không lớp nào được nới.

Thử trên 6 công ty hư cấu ngoài ngành quần áo (quán lẩu, nha khoa, trung tâm tiếng Anh, kế toán, phần mềm, và một tiệm hoa không có tệp ngành), 21 tình
huống, thang chấm viết trước:

| Bản | Kết quả | Sai ở đâu |
|---|---|---|
| Chưa tách lớp, 1 lượt | 17 trên 21 | Nhắc khách ăn trưa khi đã qua bữa, bỏ lỡ lúc còn trưa; khách báo lỗi phần mềm mà không hỏi lỗi gì; không khuyên khách đổi mật khẩu đã lộ |
| Đã tách lớp, 2 lượt | 41 trên 42 | Một câu trả lời nghe như đã có khách cùng ngành khi chưa biết. Đã thêm luật, chưa thử lại |

Giới hạn: người viết tệp ngành cũng là người ra đề, số lượt ít. Kết quả cho thấy AI theo đúng tệp của từng ngành, không chứng minh gợi ý trong tệp là
đúng với khách thật của ngành đó. Việc ấy để `chung-cat-hoi-thoai` làm ở từng công ty.
