# Phong cách: Điện ảnh
Trạng thái: **khởi điểm, viết từ kiến thức chung, chưa kiểm thực tế**. Thử một ảnh rồi chỉnh ở mục 7 trước khi dùng cho cả video.

## 1. Là gì, khi nào dùng
Ảnh và clip có chất phim: ánh sáng có chủ ý, màu được "chỉnh màu" (grade), phông mờ, chuyển động camera có thiết kế. Hợp: phim ngắn, teaser, MV, thương hiệu cao cấp, kể chuyện cảm xúc. Kém: bán hàng kiểu đời thường (người xem thấy "quảng cáo"), dễ lộ AI hơn kiểu chân thật vì ánh sáng và da quá đẹp.

## 2. Nguyên tắc và lý do
1. **Ánh sáng có hướng và có tương phản**: một nguồn sáng chính rõ (cửa sổ, đèn đường) tạo chiều sâu; ánh sáng phẳng làm ảnh nhạt như ảnh thường.
2. **Chọn một bảng màu cho cả video** (ví dụ ấm–lạnh đối nghịch). Nhiều bảng màu khác nhau làm các cảnh rời rạc.
3. **Phông mờ có kiểm soát**: tách nhân vật khỏi nền; nhưng đừng cho cả video mờ.
4. **Camera có chủ ý**: đẩy chậm, lia, theo sau; mỗi chuyển động phục vụ cảm xúc cảnh đó.
5. **Hạt phim nhẹ và vignette** để bớt cảm giác kỹ thuật số, nhưng đừng lạm dụng.
6. **Nhất quán nhân vật trước, hiệu ứng sau**: nhiều từ đẹp trong prompt hay làm mặt trôi.

## 3. Khối prompt dùng lại
**Khối ảnh:**
```
Look: cinematic still, natural-looking skin, one clear motivated key light from <window | street lamp | practical lamp>, soft shadow side, a consistent muted colour grade (<ví dụ: warm highlights, cool shadows>), shallow depth of field with the subject sharp, subtle film grain. No text anywhere.
```
**Khối video:**
```
Look: cinematic footage, one continuous take, slow deliberate camera movement (<push-in | slow pan | follow>), motivated lighting, consistent colour grade, shallow depth of field, natural body motion. NO subtitles, NO captions, NO on-screen text, no watermark, no logo.
```

## 4. Từ nên dùng · Từ nên tránh
- Nên: motivated light, key light, practical lamp, colour grade (kèm bảng màu cụ thể), shallow depth of field, slow push-in, 35mm.
- Nên tránh: nhồi hàng chục từ chất lượng (masterpiece, 8K, ultra-detailed): làm ảnh bóng như render và mặt trôi. Tránh lạm dụng "glowing", "dreamy" nếu muốn giữ tự nhiên.

## 5. Dấu hiệu "lộ" và cách chữa
| Triệu chứng | Cách chữa |
|---|---|
| Da quá mịn, mặt "búp bê" | Thêm "natural skin texture", giảm số từ làm đẹp |
| Mọi cảnh một kiểu "teal-orange" | Chọn bảng màu theo cảnh có chủ ý, đừng dùng mặc định |
| Phông mờ quá tay, mất bối cảnh | Giảm "shallow depth of field", thêm "background still readable" |
| Camera chuyển động mạnh làm méo | Dùng chuyển động chậm, một hướng |

## 6. Cách kiểm
Tờ khung toàn clip để xem bảng màu có nhất quán; khung mặt ở 100% so tham chiếu (`scripts/kiem_nhan_dang.py`); đo màu để biết có nhảy tông ở chỗ nối (`scripts/do_mau.py`).

## 7. Ghi chú theo công cụ (điền sau khi thử)
| Công cụ | Dùng được khối nào | Chỉnh gì | Đã thử ngày |
|---|---|---|---|
| (chưa thử công cụ nào) | | | |
