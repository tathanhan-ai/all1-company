---
name: de-xuat-doi-hinh
description: "Dùng khi cần quyết định công ty bật những vai nào và theo thứ tự nào, gồm lúc mới dựng công ty, lúc chủ muốn thêm hoặc bớt nhân sự, và lúc soát đội thấy có vai trùng việc hoặc không tạo ra giá trị. Skill của CEO."
---

# Đề xuất đội hình

Ít vai mà chạy ổn tốt hơn nhiều vai mà không ai kiểm. Tin được đầu ra của một vai rồi mới thêm vai kế tiếp.

## Khi nào dùng

- Được skill `/all1-company:khoi-tao` gọi ở bước 2.
- Chủ hỏi "có nên thêm vai X không", hoặc muốn tắt một vai.
- Skill `quan-tri-doi` báo có hai vai làm trùng việc.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Hồ sơ doanh nghiệp đã duyệt | `brain/wiki/ho-so-doanh-nghiep.md` |
| Sổ nhân sự hiện tại | `brain/doi-ngu/bots.md` |
| Gói Claude của chủ | Mục 9 của hồ sơ doanh nghiệp. Chưa có thì hỏi chủ |
| Mẫu đội theo loại hình | `brain/doi-ngu/mau-doanh-nghiep/README.md` và file mẫu được chọn |

Hồ sơ doanh nghiệp chưa `ĐÃ DUYỆT`: dừng, dùng skill `phong-van-thuong-hieu` trước.

## Các bước

1. Giữ 6 vai lõi: `ceo`, `leader`, `nghien-cuu`, `content`, `media`, `social`. Chỉ đề xuất tắt một vai lõi khi hồ sơ cho thấy rõ thương hiệu không có việc cho vai đó, và nêu lý do.
2. Chọn mẫu đội theo bảng "Chọn mẫu" trong `brain/doi-ngu/mau-doanh-nghiep/README.md`, đọc file mẫu đó. Mẫu cho thứ tự gợi ý; căn cứ vẫn phải lấy từ hồ sơ. Không khớp mẫu nào thì bỏ qua mẫu. Rồi xét từng vai module theo bảng "Dấu hiệu nên bật". Vai nào có dấu hiệu trong hồ sơ thì ghi `DỰ KIẾN`, kèm câu trong hồ sơ làm căn cứ.
3. Loại vai trùng theo bảng "Gộp vai".
4. Xếp thứ tự bật các vai `DỰ KIẾN`. Vai nào gần tiền nhất và có sẵn người vận hành thì bật trước. Tối đa 3 vai module trong 30 ngày đầu.
5. Chọn bộ não cho từng vai theo bảng "Bộ não theo gói".
6. Gửi chủ bảng đề xuất theo mẫu dưới và hỏi duyệt.
7. Chủ duyệt: ghi vào `brain/doi-ngu/bots.md` và một file trong `brain/quyet-dinh/`.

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

### Bộ não theo gói

| Vai | Gói dùng được Opus thoải mái | Gói hạn chế |
|---|---|---|
| `ceo` | theo phiên | theo phiên |
| `leader`, `tech` | `opus` | `sonnet` |
| `nghien-cuu`, `content`, `media`, `seeding`, `san-pham-dao-tao`, `web-seo`, `san-xuat` | `sonnet` | `sonnet` |
| `social`, các vai quảng cáo, `sale-cskh`, `so-lieu` | `haiku` | `haiku` |

Chủ không chắc gói của mình thuộc cột nào: dùng cột "Gói hạn chế". Đổi lên sau chỉ mất một dòng.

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

**Bộ não:** [vai: bộ não], theo gói [tên gói].

Anh/chị duyệt đội hình này chứ?
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi vai module đều có kết luận: bật sau, hoặc chưa bật kèm lý do | Đúng đề |
| Không quá 3 vai module trong 30 ngày đầu | Đúng đề |
| Mỗi vai `DỰ KIẾN` có một câu căn cứ trích từ hồ sơ doanh nghiệp | Đúng dữ kiện |
| Không có hai vai cùng nhận một loại việc | Dùng được ngay |
| Mỗi vai đều có người chấm là một vai đang bật | Dùng được ngay |
| `bots.md` chỉ được sửa sau khi chủ nói duyệt | Đúng quyền hạn |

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

- Không tự bật, tự tắt vai. Chỉ đề xuất; chủ quyết.
- Không tạo vai mới ngoài danh sách khi một vai sẵn có nhận được việc đó.
- Thêm một vai chỉ khi đủ ba điều: bảng việc và cổng duyệt đang chạy ổn, một vai hiện tại đã quá tải thật, và gọi tên được mảng việc mới trong vài chữ.

## Sau khi làm xong

Việc bật một vai module do skill `/all1-company:them-nhan-su` làm, mỗi lần một vai.
