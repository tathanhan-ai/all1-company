# Phong cách: Quảng cáo bóng bẩy, lung linh
Trạng thái: **khởi điểm, viết từ kiến thức chung, chưa kiểm thực tế**. Thử một ảnh rồi chỉnh ở mục 7 trước khi dùng cho cả video.

## 1. Là gì, khi nào dùng
Ảnh và clip sạch, sáng, màu tươi, sản phẩm và người được "làm đẹp" như quảng cáo hoặc ứng dụng làm đẹp. Hợp: mỹ phẩm, thời trang cao cấp, đồ ăn thức uống nhìn ngon, banner, ảnh bìa. Kém: người xem dễ nhận ra là AI hoặc "quảng cáo", ít tạo niềm tin kiểu người thật kể; da dễ ra nhựa.

## 2. Nguyên tắc và lý do
1. **Ánh sáng mềm, đều, sáng** (kiểu studio hoặc ánh sáng ban ngày qua rèm): giảm bóng gắt, làm sản phẩm sạch và nổi.
2. **Màu tươi nhưng giữ cân bằng trắng**: tăng độ rực bằng gam màu của chính vật, không phủ màu vàng lên tất cả; trắng vẫn phải trắng.
3. **Nền gọn, ít chi tiết**: đồ vật phụ rất ít để sản phẩm là điểm nhìn chính.
4. **Sản phẩm là nhân vật chính**: khung sát, chi tiết rõ, bề mặt/chất liệu thể hiện được (bóng, nhám, hơi nước…).
5. **Làm đẹp vừa phải**: da mịn nhẹ chứ không nhựa; nhiều người xem thấy quá hoàn hảo thì nghi ngờ.

## 3. Khối prompt dùng lại
**Khối ảnh:**
```
Look: clean commercial-style photo, soft even bright lighting, fresh vibrant colours with correct white balance (whites stay pure white), simple uncluttered background, the <product | subject> as the clear hero, crisp detail and visible material texture, gently smooth natural skin (not plastic). No text anywhere.
```
**Khối video:**
```
Look: polished commercial footage, one continuous take, smooth slow camera movement, soft bright lighting, vibrant but true colours, clean background, product details crisp. NO subtitles, NO captions, NO on-screen text, no watermark, no logo.
```

## 4. Từ nên dùng · Từ nên tránh
- Nên: soft even lighting, clean background, vibrant colours, crisp detail, hero product, material texture.
- Nên tránh: "flawless skin, glass skin, glowing" (ra da nhựa); phủ "warm golden" lên mọi thứ (ngả vàng, thấy giả); quá nhiều hiệu ứng lấp lánh (nhiều công cụ vẽ thêm chữ/vật lạ).

## 5. Dấu hiệu "lộ" và cách chữa
| Triệu chứng | Cách chữa |
|---|---|
| Da nhựa, mắt quá sáng | Bỏ từ làm đẹp, thêm "natural skin texture" |
| Ngả vàng toàn ảnh | "whites stay pure white", cân trắng ở hậu kỳ, đo `scripts/do_mau.py` |
| Sản phẩm sai hình/nhãn | Dùng ảnh sản phẩm thật làm tham chiếu, ghi các chi tiết phải đúng; chữ trên sản phẩm kiểm kỹ |
| Quá nhiều đồ lấp lánh, chữ lạ | Bỏ từ sparkle/glitter; "No text anywhere" |

## 6. Cách kiểm
Soi sản phẩm cạnh ảnh gốc; đo màu vùng trắng; xem tờ khung để chắc các cảnh đồng bộ.

## 7. Ghi chú theo công cụ (điền sau khi thử)
| Công cụ | Dùng được khối nào | Chỉnh gì | Đã thử ngày |
|---|---|---|---|
| (chưa thử công cụ nào) | | | |
