# MẪU CÔNG THỨC DẠNG VIDEO

Mỗi file trong `formats/` mô tả MỘT dạng video theo đúng khung dưới đây. Công thức không nói "dùng công cụ nào": nó nói dạng này **cần những khả năng gì** từ công cụ, rồi `references/06-ke-hoach-san-xuat.md` ghép với hồ sơ trong `tools/`.

Khi học một dạng mới (xem `references/03-chon-dang-video.md`), tạo file mới theo khung này.

---

```markdown
# <Tên dạng video>

## 1. Dạng này là gì, khi nào dùng
Một đoạn mô tả + mục tiêu hay gặp (bán hàng, giới thiệu, kể chuyện, hướng dẫn, ...).

## 2. Nhận biết khi xem video mẫu
Dấu hiệu để biết một video mẫu thuộc dạng này (có người nói không, số cú cắt, khổ, có chữ không, nhạc, ...).

## 3. Cấu trúc và nhịp
Khổ, độ dài thường gặp, các đoạn (hook → thân → chốt), số cú cắt mỗi 10 giây, tỉ lệ có mặt người, chữ trên hình.

## 4. Cách chia cảnh/clip
Mỗi clip dài bao nhiêu, cảnh nào nên là clip riêng, cảnh nào nên là ảnh động/đồ họa, cách nối giữa các clip (khung cuối → khung đầu, cắt, chuyển cảnh che).

## 5. Khả năng cần có ở công cụ
Danh sách tick: ảnh khung đầu · khung cuối · nhân vật cố định/ảnh tham chiếu · tiếng nói/thoại tự sinh · clip ≥ N giây · nhiều shot trong một clip · tỉ lệ dọc/ngang ...
(Phần này dùng để chọn công cụ ở bước lập kế hoạch.)

## 6. Khung kịch bản
Cấu trúc kịch bản + độ dài lời, cách mở, cách chốt/CTA, điều nên tránh. Ví dụ ngắn trung tính.

## 7. Khung prompt
Thành phần của prompt ảnh và prompt video cho dạng này (khối nhận dạng, bối cảnh, hành động, camera, âm thanh, câu cấm). Có ví dụ MẪU viết trung tính, chưa gắn với công cụ nào; chỗ nào phụ thuộc công cụ thì ghi "xem tools/…".

## 8. Rủi ro đã gặp và cách tránh
Lỗi thường gặp của dạng này (đồ biến mất, mặt trôi, tiếng thừa, bị chặn nội dung...) + cách chữa.

## 9. Hậu kỳ
Dựng gì, chữ gì, âm thanh gì, nhịp cắt, kiểm gì riêng cho dạng này. Trỏ tới `references/09-dung-hau-ky.md`, `remotion-kit/`, `scripts/`.

## 10. Dự toán thô
Số clip, số ảnh, số lần làm lại dự phòng (+20%), thời gian ước lượng. Không ghi giá tiền của một công cụ cụ thể.
```
