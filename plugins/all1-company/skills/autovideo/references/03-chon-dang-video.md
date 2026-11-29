# Bước 3: Chọn dạng video (hoặc học dạng mới)

Mục tiêu: gắn yêu cầu/video mẫu vào một **công thức dạng video** trong `formats/`. Công thức cho biết cấu trúc, nhịp, cách chia clip, khả năng cần có ở công cụ và rủi ro đã gặp. Không có công thức phù hợp thì **học dạng mới** (mục 3): đó là cách skill mở rộng ra mọi dạng video.

## 1. Bảng chọn nhanh
Danh sách đầy đủ kèm độ dài thường gặp: `formats/MUC-LUC.md`.
Trước tiên xem `~/.autovideo/formats/` của người dùng (nếu có): dạng họ đã tự thêm thắng mặc định.

Khi chỉ cần chọn dạng, đọc **mục 1, 3, 5** của file công thức (là gì, cấu trúc và nhịp, khả năng cần có ở công cụ); các mục 6–10 đọc sau khi đã chọn.

| Dấu hiệu ở yêu cầu/video mẫu | Công thức |
|---|---|
| Một nhân vật nói thẳng camera, quảng cáo/giảng giải/kể, xen cảnh phụ | `formats/nhan-vat-noi-truoc-camera.md` |
| Cảnh biến hóa, chuyển thế giới/bối cảnh/trang phục liền mạch trong một cú máy; hook "wow" | `formats/bien-hoa-mot-cu-may.md` |
| Người mẫu thử/review quần áo, phụ kiện; câm theo nhạc hoặc nói review | `formats/nguoi-mau-thoi-trang.md` |
| Nhân vật đứng giới thiệu một đồ vật thật (gia dụng, thiết bị) trong bối cảnh hợp sản phẩm | `formats/gioi-thieu-san-pham.md` |
| Cảnh đời thường/quê/hoài niệm, drone, giọng đọc ngoài hình, không chữ | `formats/drone-giong-doc.md` |
| Teaser/phim ngắn nhiều nhân vật đối thoại, nhiều cú cắt trong một clip, chữ "xem tiếp" | `formats/phim-ngan-nhieu-shot.md` |
| Hướng dẫn thao tác/nấu ăn góc tay, không mặt người, giọng đọc + phụ đề | `formats/huong-dan-tay-nau-an.md` |
| Nhân vật AI làm lại y hệt chuyển động (nhảy…) của video mẫu | `formats/chep-chuyen-dong.md` |
| Phim quảng cáo dài 2–3 phút, nhiều nhân vật và bối cảnh, kịch bản theo lời thoại | `formats/phim-quang-cao-dai.md` |
| Người dùng đưa video mẫu và nói "làm tương tự / y hệt" (bất kể kiểu cảnh) | `formats/bam-mau-video-co-san.md` (quy trình bám mẫu; kết hợp thêm một công thức theo kiểu cảnh của mẫu) |
| Hai nhân vật nói chuyện, hỏi–đáp, mẹo ngắn (mẹ–con, thầy–trò) | `formats/hai-nhan-vat-doi-thoai.md` |
| Quảng cáo ngắn ~40 s: nhân vật nói + chữ sticker dày + nhạc | `formats/nhan-vat-noi-do-hoa-sticker.md` |
| Phim ngắn kể bằng hình + nhạc, dựng theo mốc cắt của mẫu (kịch tính, biến đổi) | `formats/phim-ngan-dung-nhac-mau.md` |
| Phim gia đình / đời thường chân thật, lồng giọng vùng miền | `formats/phim-gia-dinh-long-giong.md` |
| Hoạt hình/người que/đồ họa chuyển động/giải thích bằng sơ đồ, không cần cảnh người thật | `formats/hoat-hinh-code.md` (Remotion, ít hoặc không tốn chi phí công cụ AI) |

## 2. Dạng lai
Nhiều yêu cầu thật là lai (ví dụ người thật nói + chữ dày đặc, hoặc quảng cáo có cả cảnh biến hóa). Chọn công thức **chính** theo cấu trúc chiếm nhiều thời lượng, mượn phần cảnh/kỹ thuật từ công thức phụ. Báo rõ cho người dùng phần nào ghép từ dạng nào và phần nào khả thi thấp. Đừng trộn thành một thứ mơ hồ: mỗi đoạn video nên thuộc một công thức.

## 3. Học dạng mới (khi không công thức nào khớp)
Đây là quy trình để skill làm được dạng chưa từng làm. Làm theo thứ tự:
1. **Phân tích mẫu** theo `references/02-phan-tich-video-mau.md` (nếu chưa có mẫu, nhờ người dùng đưa một vài ví dụ gần nhất, hoặc mô tả bằng lời + tham chiếu video).
2. **Gom các loại cảnh** (shot types) của dạng đó: mỗi loại cảnh là gì, dài bao lâu, có mặt người không, tạo bằng cách nào (ảnh khung đầu + clip AI, clip AI từ chữ, hay đồ họa Remotion).
3. **Rút "khả năng cần có" ở công cụ** (mục 5 của khung `formats/_mau-cong-thuc-dang-video.md`): ví dụ cần khung cuối, cần nhân vật cố định, cần thoại tự sinh, cần clip dài, cần nhiều shot.
4. **Chọn công cụ** nếu người dùng chưa chọn (xem `references/06-ke-hoach-san-xuat.md` mục 3).
5. **Lên kế hoạch thử đúng một cảnh khó nhất** (ưu tiên thử ảnh trước, miễn phí hoặc rẻ). Việc thử tốn chi phí thật chỉ làm sau Cổng 2, ở Cổng 3 (xem `references/06-ke-hoach-san-xuat.md` mục 6). Kết quả thử quyết định dạng này có làm được bằng công cụ hiện có không và phải đổi cách nào (đổi bối cảnh, đổi cách nối, thay bằng Remotion…).
6. **Ghi công thức mới** (viết nháp khi có kế hoạch, bổ sung sau cảnh thử ở Cổng 3, chốt khi giao) theo khung `formats/_mau-cong-thuc-dang-video.md` thành file `cong-thuc-<ten-dang>.md` trong thư mục dự án; sau cùng đề nghị người dùng, nếu họ muốn, thêm vào `formats/` của skill để lần sau dùng lại.
7. Chỉ khi cảnh thử đạt mới nhân bản.

Đừng nói "không làm được" khi chưa thử: nhiều cảnh tưởng khó (biến hóa trong một cú máy, đổi bối cảnh, đổi trang phục) thực ra làm được nếu mô tả đúng trình tự. Cũng đừng hứa khi chưa thử: nói mức khả thi bằng cao/vừa/thấp và lấy cảnh thử làm bằng chứng.

## 4. Đầu ra bước này
Không có video mẫu thì ở Cổng 1 bạn đưa một "template" 8 mục tự đề xuất (xem SKILL.md). Ghi vào `02-ke-hoach.md` (mục "Dạng video"): công thức chính, công thức phụ (nếu lai), lý do chọn, các khả năng công cụ cần có. Xong sang `references/04-nhan-vat-tai-san.md` và `references/05-kich-ban.md`.
