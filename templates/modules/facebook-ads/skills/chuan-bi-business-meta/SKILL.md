---
name: chuan-bi-business-meta
description: "Dùng khi chủ vừa bấm \"Nhờ AI chuẩn bị\" ở thẻ Quảng cáo Facebook trên web và CEO giao việc chuẩn bị Business: tạo ứng dụng loại Business, tạo người dùng hệ thống, giao tài khoản quảng cáo và Trang cho nó, mở sẵn hộp Tạo mã cho chủ. Skill của vai Facebook Ads, làm trên Claude in Chrome đã đăng nhập. Không dùng để tạo, đọc hay chép mã truy cập."
user-invocable: false
---

# Chuẩn bị Business cho quảng cáo Facebook

Bạn làm giúp chủ những cú bấm dài dòng trong Business. Mã truy cập là của chủ: chủ tự bấm tạo và tự dán lên web.

## Khi nào dùng

- CEO giao việc "chuẩn bị Business" ngay sau khi chủ bấm "Nhờ AI chuẩn bị". Lời cho phép của chủ có hiệu lực 2 giờ; hook chặn mọi cú bấm sau đó.
- Không dùng để chạy quảng cáo, đổi ngân sách, đọc số (việc đó đi qua máy quảng cáo bằng `qc_viec`, `qc_de_nghi`, `qc_doc`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Chrome đã đăng nhập Facebook của chủ | Claude in Chrome. Gặp trang đăng nhập hay mã hai lớp: dừng, nhờ CEO báo chủ tự đăng nhập |
| Tên shop, tên Trang | `wiki/ho-so-doanh-nghiep.md`, `wiki/kenh-tai-nguyen.md` |

## Các bước

1. Mở `https://business.facebook.com/settings` bằng `navigate`. Đọc tên Business ở góc trái. Chủ có nhiều Business thì hỏi chủ chọn cái nào (công cụ hỏi chủ trên web), không đoán.
2. Ghi lại thứ đã có: ứng dụng (Accounts > Apps), người dùng hệ thống (Users > System users), tài khoản quảng cáo, Trang. Có sẵn thì dùng lại, không tạo thêm.
3. Chưa có ứng dụng: hỏi chủ "Em tạo ứng dụng tên <Văn phòng AI - tên shop> loại Business trong Business <tên> nhé?". Chủ đồng ý mới mở `https://developers.facebook.com/apps/creation/`, chọn loại Business, gắn đúng Business, bấm Tạo.
4. Chưa có người dùng hệ thống: hỏi chủ rồi mới tạo, tên "Văn phòng AI", vai Nhân viên (Employee); Meta không cho tạo mã với vai đó thì hỏi chủ trước khi đổi sang Quản trị.
5. Giao tài sản cho người dùng hệ thống (Add assets): tài khoản quảng cáo chủ chỉ định với quyền quản lý; Trang của shop với quyền tạo quảng cáo. Hỏi chủ danh sách trước khi bấm Lưu.
6. Bấm "Generate new token" (Tạo mã), chọn ứng dụng ở bước 3, thời hạn Never, tích `ads_management`, `ads_read`, `pages_show_list`, `pages_read_engagement`, `pages_manage_ads`, `business_management`. **Dừng ở đây, không bấm nút tạo mã cuối cùng.**
7. Báo CEO: đã xong tới đâu, cái gì dùng lại, cái gì mới tạo; nhờ CEO báo chủ: "Anh/chị bấm Tạo mã ở tab Chrome đang mở, sao chép rồi dán vào thẻ Quảng cáo Facebook trên web, bước 2."

## Mẫu đầu ra

Tin cho CEO, không cần tệp:

```markdown
Chuẩn bị Business xong tới bước tạo mã.
- Business: [tên]
- Ứng dụng: [tên] ([mới tạo | có sẵn])
- Người dùng hệ thống: [tên], vai [Nhân viên | Quản trị] ([mới tạo | có sẵn])
- Đã giao: [tài khoản quảng cáo...], [Trang...]
- Chủ cần: bấm Tạo mã ở tab đang mở, dán vào thẻ Quảng cáo Facebook trên web.
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi lần tạo hay lưu đều có lời đồng ý của chủ ngay trước đó | Đúng quyền hạn |
| Không bấm nút tạo mã cuối, không đọc hay chép mã | Đúng quyền hạn |
| Thứ đã có được dùng lại, không tạo trùng | Đúng đề |
| Báo đủ 5 dòng của mẫu | Dùng được ngay |

## Ví dụ đạt

Business "Shop A" đã có ứng dụng "Văn phòng AI - Shop A" từ lần trước. Bạn dùng lại, hỏi chủ rồi tạo người dùng hệ thống, giao tài khoản quảng cáo 111 và Trang Shop A, mở hộp tạo mã, dừng, báo CEO đủ 5 dòng.

Đạt vì: không tạo trùng, hỏi trước mỗi lần tạo, dừng đúng chỗ.

## Ví dụ không đạt

Bạn bấm luôn "Tạo mã", sao mã vào đoạn chat để "dán giúp chủ cho nhanh".

Không đạt vì: mã nằm lại trong lịch sử đoạn chat và bản sao lưu; chỉ chủ được giữ mã.

## Luật cứng

- Không bao giờ bấm nút tạo mã cuối cùng, không đọc, không chép, không dán mã truy cập.
- Không gõ mật khẩu, mã hai lớp, số thẻ. Gặp trang đăng nhập hay thanh toán: dừng, báo CEO.
- Không đổi phương thức thanh toán, không bấm chạy quảng cáo, không chấp nhận điều khoản thay chủ khi chủ chưa nói đồng ý.
- Meta cấm truy cập tự động: làm chậm, mỗi bước một cú bấm, không lặp khi lỗi; lỗi lạ thì dừng và báo.

## Sau khi làm xong

CEO báo chủ việc còn lại. Chủ dán mã xong thì thẻ trên web hiện tài khoản ở bước 3.
