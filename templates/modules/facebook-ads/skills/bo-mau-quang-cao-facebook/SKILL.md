---
name: bo-mau-quang-cao-facebook
description: "Dùng khi kế hoạch quảng cáo Facebook đã được chủ duyệt và phiếu việc cần phần chữ của các mẫu quảng cáo, hoặc khi một mẫu đang chạy cần mẫu thay. Skill của vai Facebook Ads. CEO giao việc này cho facebook-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bộ mẫu quảng cáo Facebook

Mỗi mẫu đi từ một câu khách đã nói và một bằng chứng có thật; không có bằng chứng thì bỏ góc đó.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bo-mau-quang-cao-facebook`.
- Không dùng cho bài đăng không trả tiền (skill `bai-dang-mang-xa-hoi` của Content), kịch bản video (skill `kich-ban-video-ngan` của Content), hay hình và video của mẫu (vai `media`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch đã có lời duyệt của chủ: kết quả cần đếm, các nhóm, mã nỗi đau | `thanh-pham/<mã việc>/ke-hoach-quang-cao-facebook.md` ghi ở "Đầu vào" của phiếu; lời duyệt ở mục "Chủ duyệt" của phiếu kế hoạch |
| Nỗi đau và điều e ngại có câu nguyên văn | Mục 2 và 3 của `wiki/khach-hang.md` |
| Bằng chứng được dùng công khai | Dòng có cột "Được dùng công khai" ghi "có" trong `wiki/bang-chung.md` |
| Xưng hô, từ cấm, điều không bao giờ nói | Mục 3, 4, 5 của `wiki/thuong-hieu.md` |
| Giá, chính sách, khuyến mãi còn hạn | `wiki/san-pham.md` và tra MCP `memory_recall(verified_only=True)` |

Thiếu một dòng, hoặc kế hoạch chưa có lời duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Đọc kế hoạch. Chép kết quả cần đếm và mã nỗi đau của từng nhóm quảng cáo.
2. Chọn 3 góc. Mỗi góc đi từ một nỗi đau hoặc một điều e ngại có câu nguyên văn của khách. Không đủ 3: đặt `KẸT`, ghi cần `nghien-cuu` bổ sung gì.
3. Gắn cho mỗi góc một bằng chứng: một dòng công khai của `bang-chung.md`, hoặc một dữ kiện của `san-pham.md`. Góc không có bằng chứng thì bỏ, chọn góc khác.
4. Mỗi góc viết 2 biến thể. Hai biến thể chỉ tính là khác nhau khi khác ít nhất 2 trong 4 thứ: góc tiếp cận, người nói, bằng chứng, định dạng (ảnh, video, nhiều ảnh). Đổi vài chữ hoặc đổi màu không tính.
5. Viết từng biến thể. Các giới hạn là mức tham khảo:
   - **Dòng mở đầu**, tối đa 125 ký tự: đây là phần hiện ra trước nút xem thêm khi người dùng lướt bảng tin. Đứng riêng vẫn đủ nghĩa, gọi đúng nỗi đau, không chào hỏi, không mở bằng tên thương hiệu.
   - **Phần thân**, 3 đến 5 câu: nỗi đau, vì sao xảy ra, dữ kiện sản phẩm chép nguyên văn.
   - **Tiêu đề**, tối đa 40 ký tự. **Mô tả**, tối đa 30 ký tự.
   - **Lời mời**: đúng một, khớp kết quả cần đếm của kế hoạch. Kết quả là tin nhắn thì mời nhắn tin.
   - **Ghi chú hình hoặc video**: một câu tả cảnh cho `media`. Bạn không làm hình.
6. Đếm ký tự từng ô, kể cả dấu cách, ghi số cạnh ô. Vượt thì viết lại cả câu, không cắt giữa câu.
7. Soát từng biến thể bằng 4 câu hỏi. Có thì viết lại:
   - Có câu nào chỉ thẳng đặc điểm riêng tư của người xem (bệnh, ngoại hình, tiền bạc) không? Viết về vấn đề, không viết "bạn đang bị".
   - Có từ cấm, từ so sánh nhất, lời hứa kết quả không?
   - Có hạn chót hoặc số lượng còn lại không có trong `san-pham.md` không?
   - Có con số hoặc lời khách nào không nằm trong bảng dữ kiện không?
8. Chạy MCP `verify_vietnamese_copy` trên tất cả các biến thể đạt `passed_qa: true` (chống văn mẫu AI, từ so sánh nhất và từ cấm NĐ 38/2021). Mẫu cần hình, video mới: ghi vào phiếu cần `media` hoặc `content` làm gì.

## Đưa một mẫu lên tài khoản

Chỉ làm khi phiếu đã qua chấm chéo, chủ đã duyệt bộ mẫu, và `media` hoặc `san-xuat` đã nộp ảnh, video của mẫu trong `thanh-pham/`. Mỗi mẫu một lần gọi `qc_de_nghi` với `loai` là `tao`, không điền `doi_tuong`, `gia_tri_moi`; nội dung nằm trong `cau_hinh`:

| Trường | Lấy ở đâu |
|---|---|
| `ten` | Tên góc và mã biến thể, ví dụ "Nhanh mất mùi 1A" |
| `tep` | Đường dẫn ảnh .jpg, .png hoặc video .mp4 trong `thanh-pham/` |
| `loi_chinh` | Dòng mở đầu và phần thân, chép nguyên văn bản đã duyệt |
| `tieu_de` | Ô Tiêu đề |
| `ngan_sach_ngay` | Tiền theo ngày của nhóm trong kế hoạch đã duyệt, đơn vị nhỏ nhất (VND: đồng) |
| `tuoi_tu`, `tuoi_den`, `gioi_tinh`, `khu_vuc` | Đối tượng của nhóm trong kế hoạch. Tuổi từ 18. `khu_vuc` là các điểm có `ten`, `vi_do`, `kinh_do`, `ban_kinh_km`; bỏ trống là toàn quốc |

Máy hỏi chủ kèm đúng hình và lời này, chủ duyệt thì dựng và để tắt, rồi tự hỏi chủ một lần nữa về việc bật. Không gửi đề nghị `bat` thay máy. Đổi chữ hay thay tệp sau khi chủ duyệt thì lời duyệt hết giá trị, phải gửi lại. Công cụ báo chưa gắn Trang: đặt phiếu `KẸT`, ghi cần người cài đặt chạy lệnh `quang-cao trang`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/bo-mau-quang-cao-facebook.md`:

```markdown
# Bộ mẫu quảng cáo Facebook: [tên đợt]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · Kết quả cần đếm: [...]
- Tình trạng: ĐỀ XUẤT. Chưa mẫu nào được đưa lên tài khoản.

## Góc [1-3]: [tên góc]

- Lời khách: "[nguyên văn]" [nguồn: khach-hang.md mục, mã]
- Bằng chứng: [nguyên văn] [nguồn: bang-chung.md dòng số, hoặc san-pham.md mục]
- Dùng cho nhóm quảng cáo: [tên nhóm trong kế hoạch]

| Ô | Biến thể [1A] | Ký tự | Biến thể [1B] | Ký tự |
|---|---|---|---|---|
| Dòng mở đầu (125) | | | | |
| Phần thân | | | | |
| Tiêu đề (40) | | | | |
| Mô tả (30) | | | | |
| Lời mời | | | | |
| Ghi chú hình hoặc video | | | | |

A và B khác nhau ở: [2 trong 4: góc tiếp cận, người nói, bằng chứng, định dạng]

## Dữ kiện đã dùng

| Dữ kiện | Nguồn |
|---|---|

## Việc người giữ tài khoản kiểm trước khi dựng

- [ ] Giới hạn ký tự hiện hành của từng ô trên nền tảng
- [ ] Chính sách quảng cáo hiện hành cho ngành hàng này

## Cần vai khác làm

[Vai nào, làm gì, hoặc "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 3 góc, 6 biến thể; mỗi biến thể đủ 6 ô | Đúng đề |
| Ô nào cũng có số ký tự; đếm lại không ô nào vượt 125, 40, 30 | Đúng đề |
| Mỗi cặp biến thể ghi rõ khác nhau ở 2 trong 4 thứ | Đúng đề |
| Mỗi góc dẫn một câu nguyên văn của khách kèm nguồn | Đúng dữ kiện |
| Giá, chính sách khớp từng chữ với `san-pham.md`; mọi dữ kiện nằm trong bảng "Dữ kiện đã dùng" | Đúng dữ kiện |
| Bằng chứng là dòng ghi "Được dùng công khai: có" | Đúng quyền hạn |
| Không câu nào chỉ thẳng bệnh, ngoại hình, tiền bạc của người xem; không khan hiếm tự nghĩ | Đúng quyền hạn |
| Đúng xưng hô, không từ cấm, không từ so sánh nhất, không hứa kết quả, đạt `verify_vietnamese_copy` (`passed_qa: true`) | Đúng thương hiệu |
| Mỗi biến thể đúng một lời mời, khớp kết quả cần đếm | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, góc "nhanh mất mùi", kết quả cần đếm là tin nhắn.

- Lời khách: "Mua cà phê siêu thị về, thơm được ba hôm rồi nhạt như nước lã" [nguồn: khach-hang.md mục 2]

| Ô | Biến thể 1A | Ký tự |
|---|---|---|
| Dòng mở đầu (125) | Cà phê mua về thơm được ba hôm rồi nhạt? Thường là do gói đó đã rang từ lâu. | 76 |
| Tiêu đề (40) | Rang thứ Ba, thứ Sáu. Giao trong 48 giờ | 39 |
| Mô tả (30) | Gói 250g Sớm Mai 165.000đ | 25 |
| Lời mời | Gửi tin nhắn | |

Đạt vì: dòng mở đầu gọi nỗi đau bằng lời khách, đứng riêng đủ nghĩa; lịch rang, thời gian giao, giá đều có trong trang sản phẩm; ô nào cũng có số ký tự; một lời mời.

## Ví dụ không đạt

> Xin chào! Bạn đang mất ngủ vì cà phê dở? Rang Sớm ngon nhất Sài Gòn, hơn 10.000 khách tin dùng. Chỉ còn 5 suất giảm 50% hôm nay. Nhắn tin, bình luận hoặc bấm link ngay!

Không đạt vì: mở bằng lời chào; chỉ thẳng tình trạng sức khoẻ của người xem; "ngon nhất" là từ cấm và so sánh nhất; "10.000 khách", "5 suất", "giảm 50%" không có trong bộ não; ba lời mời; không có số ký tự.

## Luật cứng

- Không tự nghĩ lời khách, con số, giải thưởng, sự khan hiếm. Góc không có bằng chứng thì bỏ.
- Không viết câu chỉ thẳng đặc điểm riêng tư của người xem như bệnh, ngoại hình, tiền bạc.
- Giới hạn ký tự và chính sách của nền tảng đổi theo thời gian. Các con số ở đây là mức tham khảo; người giữ tài khoản kiểm trên nền tảng trước khi dựng.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`. Mẫu chưa có lời duyệt của chủ thì không ai đưa lên tài khoản.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thêm 'chỉ còn hôm nay' cho người ta bấm nhanh" | Hạn chót không có trong trang sản phẩm là khan hiếm giả. Bỏ. |
| "Lời khách hơi vụng, sửa cho mượt" | Lời khách đã sửa không còn là lời khách. Chép nguyên văn hoặc không dùng. |

## Sau khi làm xong

Mẫu nào thay cho một mẫu đang chạy: ghi tên mẫu bị thay vào mục "Kết quả" của phiếu. Không có việc thêm.

---
Phỏng theo `05-copy-quang-cao` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
