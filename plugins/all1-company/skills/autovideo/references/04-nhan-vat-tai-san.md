# Bước 4: Nhân vật và tài sản đầu vào

Mục tiêu: có đủ "nguyên liệu" cố định (nhân vật, sản phẩm, thương hiệu, âm thanh) và **giữ chúng đồng nhất** qua mọi cảnh. Sai nhất quán là lỗi khiến video trông giả và là lỗi tốn tiền sửa nhất (phải làm lại clip).

## 1. Chọn kiểu nhân vật
| Kiểu | Khi dùng | Lưu ý |
|---|---|---|
| Người thật của người dùng (ảnh thật) | Họ muốn xuất hiện hoặc có người mẫu đồng ý | Cần sự đồng ý của chính chủ; công cụ thường có hộp xác nhận quyền: người dùng tự bấm |
| Nhân vật AI mới tạo | Không muốn dùng người thật, cần nhân vật đại diện thương hiệu | Tạo ảnh neo, chốt rồi dùng lâu dài |
| Nhân vật hoạt hình / người que | Dạng giải thích, không cần chân thực | Dùng `remotion-kit` (xem `formats/hoat-hinh-code.md`) |
| Không nhân vật (tay, đồ vật, phong cảnh + giọng đọc) | Hướng dẫn, đời thường, sản phẩm | Dễ làm nhất, ít rủi ro nhận dạng |

Không tạo nhân vật giống người nổi tiếng hay người cụ thể khi chưa có phép; công cụ cũng hay chặn.

## 2. Hồ sơ nhân vật (`nhan-vat.md`)
- **Dấu nhận dạng cố định**: kiểu tóc/màu tóc, nét mặt đặc trưng, nốt ruồi, xăm, phụ kiện, dáng người. Viết thành **một đoạn khối nhận dạng** dùng lại nguyên văn trong MỌI prompt (lý do: mô hình không nhớ giữa các lần tạo; lặp nguyên văn giữ mặt ổn định hơn).
- **Trang phục theo cảnh**: bảng cảnh → trang phục. Ghi áo từng người trong prompt (nhất là cảnh nhiều người, nếu không công cụ trộn trang phục).
- **Giọng**: ngôn ngữ, vùng miền, giới tính, tính cách. Một số công cụ chỉ đọc đúng giọng vùng miền khi lời có **từ đặc trưng** của vùng đó (ví dụ giọng miền Bắc: "đấy, này, nhé"; miền Nam: "đó, nè, nha"); ghi tên giọng vào prompt thường vô ích. Hỏi người dùng muốn giọng nào.
- **Tính cách và cách nói** để viết thoại có cá tính (xem bước 5).

## 3. Ảnh tham chiếu và ảnh neo
1. Thu **3–4 ảnh tham chiếu**: chính diện, nghiêng, toàn thân; ánh sáng rõ; không kính râm/che mặt.
2. Tạo **ảnh neo** (anchor): một ảnh chuẩn của nhân vật ở khung dùng nhiều nhất (thường đầu-tới-đùi, mặt đủ to). Tạo nhiều ứng viên (ảnh thường rẻ/miễn phí), chọn ảnh đúng nhất; loại ảnh ghép nhiều khung, toàn thân xa, mặt lệch. **Ảnh người thật trông như điện thoại chụp**: làm theo `references/13-anh-nhan-vat-chan-that.md` (quy trình 7 bước, khung prompt 14 khối, bảng lỗi) và rà prompt bằng `scripts/kiem_prompt_anh.py` trước khi gửi.
3. Các cảnh sau dùng ảnh neo làm tham chiếu (theo khả năng của công cụ: ảnh tham chiếu, "nhân vật" lưu sẵn, khung đầu) + khối nhận dạng trong prompt.
4. **Phong cách hình ảnh**: chọn một phong cách trong `phong-cach/` (hoặc kiểu riêng của người dùng trong `~/.autovideo/phong-cach/`): chân thật như điện thoại, điện ảnh, quảng cáo bóng bẩy… Phong cách đã chọn cung cấp khối prompt dùng ở bước 7 và bảng dấu hiệu lộ AI để kiểm ảnh. Chi tiết "chân thật": `phong-cach/chan-that-dien-thoai.md`. Kiểu thật tránh các từ làm ảnh bóng loáng: golden hour, cinematic, glowing, dewy, bokeh, 8K… Muốn không khí "ấm áp" thì tả ánh sáng cụ thể và đời thường (đèn vàng ấm trong quán buổi chiều, nắng qua cửa sổ) thay vì từ chung như golden hour/cinematic. Khác biệt giữa các video làm bằng địa điểm/đạo cụ/hành động, không bằng ánh sáng đẹp.

5. **Nhân vật nói: khung đầu tạo từ đầu cho từng clip, không nối khung cuối clip trước.** Lấy khung cuối làm khung đầu clip kế làm mặt trôi dần (tròn, mịn, môi mỏng), áo đổi, màu ra "AI". Mỗi clip dùng ảnh tham chiếu + câu nhận dạng đầy đủ; cảnh đông người thì **sửa từ ảnh đã đạt** (đính ảnh đạt đầu tiên + tham chiếu mặt).
6. **Ảnh đạt chuẩn rồi mới làm clip**: ngon, thật, nét, mặt sát tham chiếu, dấu nhận dạng đúng chỗ. Tốn chi phí cho clip từ ảnh chưa đạt là lãng phí. Báo người dùng rõ ảnh và clip đang ở tài khoản nào nếu khác nhau.

## 4. Kiểm nhất quán (mỗi ảnh, mỗi clip)
- Đặt khung mặt ở 100% cạnh ảnh tham chiếu (`scripts/kiem_nhan_dang.py` tạo tờ đối chiếu); xem mặt, nốt ruồi/xăm, dáng, trang phục.
- Khung nói phải đủ lớn để nhận dạng được.
- Lệch thì làm lại ảnh/clip; không ghép chữa cháy. Lỗi hay gặp: mặt trôi dần ở toàn thân xa, xăm/nốt ruồi biến mất hoặc đổi chỗ, ngón tay thừa, logo sản phẩm biến dạng.
- **Ảnh duyệt trước khi làm video**: đúng mặt, đúng trang phục, nền đúng, không ghép nhiều khung, không có chữ lạ.

## 5. Sản phẩm / đồ vật
- Xin ảnh **nhiều mặt** (trước, sau, hông, chi tiết nút/logo/tem), kích thước thật nếu cần so tỉ lệ. Thiếu mặt sau mà có cảnh quay lưng/xoay thì công cụ tự bịa.
- Đồ đi vào bằng **ảnh tham chiếu**, prompt không cố mô tả họa tiết (mô tả dài dễ lệch); chỉ nêu màu, chất liệu, và các chi tiết phải đúng.
- Chữ in, logo, họa tiết nhỏ: ghi rõ phải giữ nguyên hay có thể xấp xỉ; chữ do công cụ vẽ thường sai: nếu chữ quan trọng, chèn ở hậu kỳ.
- Ảnh đồ vật hay **biến mất hoặc dịch chuyển ở cuối clip**: kiểm khung cuối từng clip (xem bước 8, 9).
- Mọi thông tin kỹ thuật/giá/bảo hành của sản phẩm chỉ lấy từ người dùng.
- **Chưa có ảnh sản phẩm thật**: viết prompt từ mô tả của người dùng và ghi rõ "chưa đối chiếu với sản phẩm thật"; xin ảnh trước khi chốt ảnh khung đầu, và đừng bịa nhãn, logo, chi tiết nút bấm.

- **Địa điểm, cửa hàng hay người thật**: ảnh AI có thể khác thật và gây hiểu lầm. Xin ảnh thật của nơi đó làm tham chiếu và xen vài cảnh thật, hoặc gắn nhãn "hình ảnh minh họa"; hỏi người dùng chọn cách nào.

## 6. Thương hiệu và âm thanh
- Logo: PNG nền trong suốt; màu thương hiệu; font nếu có (xem `remotion-kit`).
- Nhạc: người dùng đưa, tự soạn bằng `scripts/soan_nhac.py`, hoặc không dùng. Nhạc tải bên ngoài phải hỏi.
- Giọng đọc ngoài hình: do công cụ tạo trong clip hoặc dịch vụ giọng khác; hỏi người dùng và đừng trộn nhiều nguồn giọng trong một video (nghe lẫn lộn).

## 7. Đầu ra
`nhan-vat.md`, thư mục `assets/` (ảnh tham chiếu, ảnh neo đã chốt, ảnh sản phẩm, logo), ghi chú nhất quán vào `tien-do.md`.
