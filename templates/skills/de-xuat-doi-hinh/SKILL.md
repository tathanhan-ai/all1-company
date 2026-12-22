---
name: de-xuat-doi-hinh
description: "Dùng khi cần quyết định công ty bật những vai nào và theo thứ tự nào, gồm lúc mới dựng công ty, lúc chủ muốn thêm hoặc bớt nhân sự, và lúc soát đội thấy có vai trùng việc hoặc không tạo ra giá trị. Skill của CEO."
---

# Đề xuất đội hình

Ít vai mà chạy ổn tốt hơn nhiều vai mà không ai kiểm. Tin được đầu ra của một vai rồi mới thêm vai kế tiếp.

## Khi nào dùng

- Được skill `/khoi-tao` gọi ở bước 2.
- Chủ hỏi "có nên thêm vai X không", hoặc muốn tắt một vai.
- Skill `quan-tri-doi` báo có hai vai làm trùng việc.
- Một việc cần vai đang `TẮT`, hoặc một vai bật mà lâu không có việc: đi thẳng mục "Bật, tắt một vai".

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Hồ sơ doanh nghiệp đã duyệt | `wiki/ho-so-doanh-nghiep.md` |
| Sổ nhân sự hiện tại | `ops/bots.md` |
| Gói Claude của chủ | Mục 9 của hồ sơ doanh nghiệp. Chưa có thì hỏi chủ |
| Mẫu đội theo loại hình | `templates/mau-doanh-nghiep/README.md` và file mẫu được chọn |

Hồ sơ doanh nghiệp chưa `ĐÃ DUYỆT`: dừng, dùng skill `phong-van-thuong-hieu` trước.

## Bật, tắt một vai

Công ty đang chạy và chỉ đổi một vai: CEO tự làm bằng công cụ `bat_tat_vai`, không cần bảng đề xuất, không chờ chủ. Máy báo chủ trên web mỗi lần đổi.

1. Kiểm lý do. Bật: có việc thật đang chờ, không vai đang bật nào nhận được. Tắt: vai không còn phiếu mở, không có việc sắp tới.
2. Gọi `bat_tat_vai` với `vai`, `bat`, `ly_do` (một câu nêu việc cụ thể). Mỗi lần một vai.
3. Bật xong: làm đúng `buoc_tiep` công cụ trả về, rồi giao phiếu.
4. Công cụ từ chối: đọc câu `loi`, nói chủ lý do và chỗ bấm. Không tìm đường khác.

Máy giữ sẵn các giới hạn: ba vai quảng cáo chỉ chủ bật, tắt; `sale-cskh` (tự trả lời khách thật) và `san-xuat` (chạy lệnh trên máy) chủ bật lần đầu; vai chủ đã tắt thì CEO không bật lại; vai chủ vừa bật thì 7 ngày sau CEO mới được tắt; tối đa 12 vai bật cùng lúc và 3 lần đổi mỗi ngày.

Dựng đội lần đầu, đổi phòng ban hoặc thay cả đội hình: làm các bước dưới, chủ duyệt.

## Các bước

1. Giữ 6 vai lõi: `ceo`, `leader`, `nghien-cuu`, `content`, `media`, `social`. Chỉ đề xuất tắt một vai lõi khi hồ sơ cho thấy rõ thương hiệu không có việc cho vai đó, và nêu lý do.
2. Chọn mẫu đội theo bảng "Chọn mẫu" trong `templates/mau-doanh-nghiep/README.md`, đọc file mẫu đó. Mẫu cho thứ tự gợi ý; căn cứ vẫn phải lấy từ hồ sơ. Không khớp mẫu nào thì bỏ qua mẫu. Rồi xét từng vai module theo bảng "Dấu hiệu nên bật". Vai nào có dấu hiệu trong hồ sơ thì ghi `DỰ KIẾN`, kèm câu trong hồ sơ làm căn cứ.
3. Loại vai trùng theo bảng "Gộp vai".
4. Xếp thứ tự bật các vai `DỰ KIẾN`. Vai nào gần tiền nhất và có sẵn người vận hành thì bật trước. Mặc định đề xuất tối đa 3 vai module trong 30 ngày đầu. Chủ nói muốn bật hết, hoặc nhiều hơn 3: làm theo, nêu một câu về tải duyệt và lượt dùng, ghi nguyên văn lời chủ vào file quyết định.
5. Đề xuất phòng ban theo mục "Chia phòng". Số phòng tuỳ mô hình doanh nghiệp, không cố định.
6. Chọn bộ não cho từng vai theo bảng "Bộ não theo độ khó việc".
7. Gửi chủ bảng đề xuất theo mẫu dưới và hỏi duyệt.
8. Chủ duyệt: ghi đội hình và bảng "Phòng ban" vào `ops/bots.md`, và một file trong `quyet-dinh/`.

### Chia phòng

Mỗi phòng có đúng một trưởng phòng; mỗi vai, trừ `ceo`, thuộc đúng một phòng. Tính cả vai `BẬT` và `DỰ KIẾN`.

1. Bắt đầu từ mục "Phòng gợi ý" của file mẫu doanh nghiệp. Không có mẫu: dùng cột "Phòng gợi ý" của `bots.md`.
2. Gộp hai phòng khi một phòng chỉ có một vai và việc của nó nối thẳng vào phòng kia. Tách một phòng khi nó có từ 5 thành viên, hoặc có hai mảng việc không dùng chung đầu vào.
3. Trưởng phòng là vai chấm được việc của cả phòng: thường là vai lập kế hoạch hoặc giữ chuẩn của mảng đó. Phòng chỉ có một vai thì vai đó là trưởng phòng.
4. Người chấm trưởng phòng: mặc định `leader`. Phòng của chính `leader`, phòng làm việc kỹ thuật, hoặc phòng đọc số và tiền: `ceo`.
5. Vai `DỰ KIẾN` mà trưởng phòng của nó chưa bật: tạm xếp vào phòng đang có gần nhất, ghi rõ sẽ chuyển khi trưởng phòng được bật.
6. Mỗi phòng là một đoạn chat `Phòng <tên phòng>`, chính là trưởng phòng; mỗi thành viên là một đoạn chat riêng nằm lồng trong phòng. Lúc dựng, đoạn chat của mọi vai được mở sẵn một lần; vai không có trong đề xuất ngồi `CHỜ GỌI`, chủ bật lúc nào cũng được. Nói với chủ một câu: mỗi đoạn chat tốn lượt dùng riêng, nên gói Pro thì đề xuất ít vai hơn. Không đề xuất cho hai vai chung một đoạn chat.

### Dấu hiệu nên bật

| Vai module | Bật khi hồ sơ cho thấy |
|---|---|
| `seeding` | Có nhóm cộng đồng, KOC, cộng tác viên, hoặc khách cũ sẵn lòng giới thiệu |
| `facebook-ads` | Có ngân sách quảng cáo hằng tháng, khách ở trên Facebook, có người giữ tài khoản quảng cáo |
| `tiktok-ads` | Có ngân sách quảng cáo, kênh TikTok đã có video đạt lượt xem tự nhiên |
| `google-ads` | Khách có thói quen tìm sản phẩm hoặc dịch vụ này trên Google |
| `sale-cskh` | Có tin nhắn khách hằng ngày, hoặc đang dùng ALL1 Chat |
| `san-pham-dao-tao` | Có nhiều sản phẩm, bảng giá phức tạp, hoặc có người bán cần tài liệu |
| `so-lieu` | Đã bật ít nhất một vai quảng cáo, hoặc chủ cần đối soát doanh thu hằng tuần |
| `tech` | Cần nối công cụ, kết nối ALL1 bằng API, hoặc tự động hoá ngoài khả năng hiện có |
| `web-seo` | Có website hoặc cần trang đích; có địa chỉ, khách tìm trên Google hoặc bản đồ; cần xin và trả lời đánh giá |
| `san-xuat` | Cần ra video đều mà không có người dựng, và chủ chịu tự cài phần mềm dựng trên máy. Vai duy nhất có công cụ chạy lệnh |

### Gộp vai

| Tình huống | Cách xử lý |
|---|---|
| Ngân sách quảng cáo nhỏ, chạy nhiều nền tảng | Chỉ bật vai quảng cáo của nền tảng chính |
| Chỉ bật một trong hai vai `sale-cskh` và `san-pham-dao-tao` | Người chấm của vai đó là `leader` |
| Bật vai quảng cáo khi chưa có `so-lieu` | Người chấm là `leader`; đề xuất bật `so-lieu` ngay sau |
| Hai thương hiệu trong cùng một doanh nghiệp | Giữ một đội; thêm thông tin thương hiệu thứ hai vào bộ não. Chỉ tách đội khi khác hẳn kênh, khách và chỉ tiêu |

### Bộ não theo độ khó việc

Vai phải **chấm**, **lập kế hoạch** hoặc **suy luận nhiều bước** dùng `opus`. Vai làm theo khuôn có sẵn dùng `sonnet`. Vai việc lặp, nhanh dùng `haiku`.

| Vai | Gói dùng được Opus thoải mái | Gói hạn chế | Vì sao |
|---|---|---|---|
| `ceo` | theo phiên | theo phiên | Điều phối |
| `leader`, `tech` | `opus` | `sonnet` | Chấm kỹ, chiến lược, kỹ thuật |
| `san-pham-dao-tao`, `so-lieu` | `opus` | `sonnet` | Viết tài liệu cho AI tự chạy; đọc số và quyết tiền |
| `nghien-cuu` | `opus` | `sonnet` | Tổng hợp nhiều nguồn, đối thủ, giá thị trường |
| `media`, `content`, `seeding`, `web-seo`, `san-xuat`, `sale-cskh` | `sonnet` | `sonnet` | Viết hoặc làm theo khuôn. Sale cần phán đoán khi nào chuyển người thật |
| `social`, các vai quảng cáo | `haiku` | `haiku` | Xếp lịch, phân loại, thao tác lặp |

Vai được chọn làm trưởng phòng mà đang `sonnet` hay `haiku`: đề xuất nâng một bậc, vì trưởng phòng phải chấm và gộp. Ví dụ `media` làm trưởng phòng ở gói dùng Opus thoải mái thì đề xuất `opus`.

Chủ không chắc gói của mình thuộc cột nào: dùng cột "Gói hạn chế". Đổi lên sau chỉ mất một dòng. Gói hạn chế mà có nhiều vai `opus`: CEO giao các vai đó lần lượt, không gọi song song.

## Mẫu đầu ra

Gửi chủ trong chat:

```markdown
## Đội hình đề xuất cho [tên thương hiệu]

**Mẫu đội dùng làm điểm xuất phát:** [tên mẫu, hoặc "không khớp mẫu nào"].

**Bật ngay (6 vai lõi):** CEO, Leader, Nghiên cứu, Content, Media, Social.

**Bật sau, theo thứ tự:**

| Thứ tự | Vai | Căn cứ trong hồ sơ | Cần chủ chuẩn bị |
|---|---|---|---|
| 1 | | | |

**Chưa bật:** [vai] vì [lý do một câu].

**Phòng ban:**

| Phòng | Đoạn chat của phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|---|
| | ＠[Phòng ...] | `<vai>` | ＠[...], ＠[...] | |

**Bộ não:** [vai: bộ não], theo gói [tên gói].

[Hỏi bằng biểu mẫu (`AskUserQuestion`), không đặt lựa chọn `Duyệt` trong biểu mẫu hỏi đáp: `Dùng đội hình này` (Đề xuất), `Sửa phòng ban`, `Đổi vai bật`. Cần chọn gói Claude hay vai module thì thêm một câu chọn nhiều. Việc cần chủ duyệt có phiếu thì mời chủ bấm nút ở Hộp thư hoặc gõ `Duyệt <mã>`.]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi vai module đều có kết luận: bật sau, hoặc chưa bật kèm lý do | Đúng đề |
| Quá 3 vai module trong 30 ngày đầu chỉ khi chủ đã nói rõ muốn vậy, có ghi nguyên văn | Đúng đề |
| Mỗi phòng có đúng một trưởng phòng; mỗi vai, trừ `ceo`, thuộc đúng một phòng | Dùng được ngay |
| Không ghi cứng số phòng; số phòng theo mô hình của chính doanh nghiệp | Đúng đề |
| Mỗi vai `DỰ KIẾN` có một câu căn cứ trích từ hồ sơ doanh nghiệp | Đúng dữ kiện |
| Không có hai vai cùng nhận một loại việc | Dùng được ngay |
| Mỗi vai đều có người chấm là một vai đang bật | Dùng được ngay |
| Bảng đề xuất đội hình: `bots.md` chỉ được sửa sau khi chủ nói duyệt | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm: bán trên Fanpage, TikTok, Shopee; mỗi ngày có tin nhắn hỏi cách pha; chưa có ngân sách quảng cáo.

| Thứ tự | Vai | Căn cứ trong hồ sơ | Cần chủ chuẩn bị |
|---|---|---|---|
| 1 | `sale-cskh` | "Ngày nào cũng có khách nhắn hỏi cách pha" (mục 6) | Xuất 2 tuần tin nhắn gần nhất |

Chưa bật: ba vai quảng cáo, vì ngân sách quảng cáo đang là 0đ.

## Ví dụ không đạt

> Đề xuất bật đủ 16 vai ngay từ đầu để phủ mọi kênh, theo đúng mẫu "Bán hàng online".

Không đạt vì: lấy mẫu thay cho căn cứ từ hồ sơ; vai quảng cáo không có ngân sách thì không có việc; chủ không duyệt xuể bài của 16 vai.

## Luật cứng

- Chỉ CEO bật, tắt vai, và chỉ bằng `bat_tat_vai`. Vai khác cần thêm người thì nhắn ＠[CEO].
- Đội hình ban đầu và phòng ban: chỉ đề xuất, chủ quyết.
- Không tạo vai mới ngoài danh sách khi một vai sẵn có nhận được việc đó.
- Thêm một vai chỉ khi đủ ba điều: bảng việc và cổng duyệt đang chạy ổn, một vai hiện tại đã quá tải thật, và gọi tên được mảng việc mới trong vài chữ.

## Sau khi làm xong

Bật một vai có sẵn: `bat_tat_vai`, mỗi lần một vai. Vai mới ngoài danh sách, hoặc chủ muốn được hướng dẫn chuẩn bị từng bước: skill `/them-nhan-su`.
