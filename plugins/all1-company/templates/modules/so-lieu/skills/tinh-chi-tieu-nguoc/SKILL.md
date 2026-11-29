---
name: tinh-chi-tieu-nguoc
description: "Dùng khi chủ đã có một mục tiêu doanh thu và cần biết phải có bao nhiêu đơn, bao nhiêu khách hỏi, và được chi tối đa bao nhiêu cho một đơn, tính từ số thật của các kỳ trước. Dấu hiệu: chủ hỏi muốn đạt chừng này thì cần gì. Skill của vai Số liệu & Ngân sách. CEO giao việc này cho so-lieu và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Tính ngược chỉ tiêu

Đi từ mục tiêu ngược về từng bước, mỗi bước dùng một tỷ lệ thật của chính thương hiệu. Thiếu tỷ lệ nào thì dừng ở bước đó.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: tinh-chi-tieu-nguoc`.
- Chưa có bản đối soát đã chấm của kỳ nào: làm `doi-soat-doanh-thu` trước.
- Không dùng để chia ngân sách cho từng kênh hay đề xuất ngân sách (các vai quảng cáo, chủ quyết).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu doanh thu và kỳ của nó, kèm mã mục tiêu | `brain/du-an/muc-tieu-okr.md` |
| Số đơn và doanh thu thật của ít nhất một kỳ trước | Bản đối soát đã chấm trong `brain/thanh-pham/`, ghi ở phiếu |
| Số khách hỏi của cùng kỳ | Bảng chi phí đã chấm, hoặc file tin nhắn trong `brain/dau-vao/` có số đếm do người vận hành ghi |
| Giá vốn và phí từng đơn | Phiếu việc hoặc `brain/quyet-dinh/` |

Thiếu mục tiêu doanh thu, hoặc không có bản đối soát đã chấm của kỳ nào: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu các dòng còn lại: vẫn làm, dừng phép tính ở bước thiếu.

## Các bước

1. Chép nguyên văn mục tiêu, hạn và mã mục tiêu. Mục tiêu không phải một con số doanh thu: đặt `KẸT`.
2. Lập bảng số đầu vào: mỗi dòng một số, kỳ đo, nguồn. Chỉ lấy số của chính thương hiệu.
3. Tính giá trị đơn trung bình của từng kỳ: doanh thu chia số đơn đã có tiền về.
4. Bước A, số đơn cần: doanh thu mục tiêu chia giá trị đơn trung bình. Làm tròn lên số nguyên.
5. Tính tỷ lệ chốt của từng kỳ: số đơn đã có tiền về chia số khách hỏi. Chưa có số khách hỏi: ghi `chưa có dữ liệu`, viết cách đo trong 2 tuần tới, bỏ qua bước B.
6. Bước B, số khách hỏi cần: số đơn cần chia tỷ lệ chốt. Làm tròn lên.
7. Bước C, chi tối đa cho một đơn: giá trị đơn trung bình trừ giá vốn trừ phí một đơn. Thiếu giá vốn hoặc phí: ghi `chưa có dữ liệu` và thiếu số nào.
8. Có từ 3 kỳ: thêm hai cột, tính lại A, B, C bằng số của kỳ thấp nhất và kỳ cao nhất. Dưới 3 kỳ: ghi "chỉ có [số] kỳ, chưa có khoảng dao động".
9. Mỗi bước ghi công thức bằng chữ rồi phép tính bằng số. Gắn nhãn `[GIẢ ĐỊNH]` cho mọi kết quả A, B, C.
10. Viết mục "Điều kiện để phép tính này đúng": các tỷ lệ kỳ tới giống kỳ đã đo.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/tinh-chi-tieu-nguoc.md`:

```markdown
# Tính ngược chỉ tiêu: [mã mục tiêu]

- Mã việc: [mã] · Lập ngày: [YYYY-MM-DD]
- Mục tiêu: [nguyên văn] [nguồn: brain/du-an/muc-tieu-okr.md]
- Mọi kết quả dưới đây là phép tính, không phải cam kết. Không dùng trong nội dung ra ngoài.

## Số đầu vào

| Số | Giá trị | Kỳ đo | Nguồn |
|---|---|---|---|
| Doanh thu, đơn đã có tiền về | | | |
| Số đơn đã có tiền về | | | |
| Số khách hỏi | | | |
| Giá vốn một đơn | | | |
| Phí một đơn | | | |

## Phép tính

| Bước | Công thức | Phép tính bằng số | Kết quả | Kỳ thấp nhất | Kỳ cao nhất |
|---|---|---|---|---|---|
| Giá trị đơn trung bình | doanh thu / số đơn | | | | |
| Tỷ lệ chốt | số đơn / số khách hỏi | | | | |
| A. Số đơn cần | mục tiêu / giá trị đơn trung bình | | [GIẢ ĐỊNH] | | |
| B. Số khách hỏi cần | số đơn cần / tỷ lệ chốt | | [GIẢ ĐỊNH] | | |
| C. Chi tối đa cho một đơn | giá trị đơn trung bình - giá vốn - phí | | [GIẢ ĐỊNH] | | |

## Chưa tính được

| Bước | Thiếu số nào | Cách đo trong 2 tuần tới | Ai cấp |
|---|---|---|---|

## Điều kiện để phép tính này đúng
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mục tiêu chép nguyên văn, có mã mục tiêu | Đúng đề |
| Có chi tối đa cho một đơn, hoặc ghi rõ thiếu số nào nên chưa tính được | Đúng đề |
| Mỗi số đầu vào có nguồn và kỳ đo | Đúng dữ kiện |
| Không tỷ lệ nào lấy từ trung bình ngành | Đúng dữ kiện |
| Mọi kết quả A, B, C có nhãn `[GIẢ ĐỊNH]` | Đúng dữ kiện |
| Mỗi bước ghi công thức và phép tính bằng số | Dùng được ngay |
| Bước chưa tính được có cách đo trong 2 tuần tới và người cấp | Dùng được ngay |
| Không có câu hứa đạt doanh thu | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, mục tiêu minh hoạ 5.900.000đ một tháng từ gói "Mỗi tuần một mẻ" 590.000đ. Mới có một kỳ đã đối soát.

| Bước | Phép tính bằng số | Kết quả |
|---|---|---|
| Giá trị đơn trung bình | 590.000đ, mọi đơn của gói này cùng giá | 590.000đ |
| A. Số đơn cần | 5.900.000 / 590.000 | 10 đơn [GIẢ ĐỊNH] |
| B. Số khách hỏi cần | chưa có dữ liệu: chưa có số khách hỏi | chưa tính được |
| C. Chi tối đa cho một đơn | chưa có dữ liệu: chưa có giá vốn, phí giao | chưa tính được |

Cách đo trong 2 tuần tới: người vận hành ALL1 Chat đếm mỗi ngày số khách hỏi về gói đăng ký, ghi vào file tin nhắn.

Đạt vì: bước A có phép tính kiểm được, bước B và C dừng đúng chỗ thiếu số, có cách đo.

## Ví dụ không đạt

> Muốn đạt 5,9 triệu cần 10 đơn. Tỷ lệ chốt ngành cà phê khoảng 10% nên cần 100 khách hỏi. Chi tối đa mỗi đơn 150.000đ. Làm đúng là chắc chắn đạt mục tiêu.

Không đạt vì: tỷ lệ chốt lấy từ trung bình ngành; chi tối đa không có phép tính, không có giá vốn; không có nhãn `[GIẢ ĐỊNH]`; hứa đạt doanh thu.

## Luật cứng

- Không điền tỷ lệ cho đủ bảng. Bảng dừng giữa chừng kèm `chưa có dữ liệu` là bảng đúng.
- Kết quả là phép tính, không phải cam kết. Không đưa vào nội dung ra ngoài.
- Không lập kịch bản "lạc quan", "thận trọng" bằng tỷ lệ tự nghĩ. Khoảng dao động chỉ lấy từ kỳ thật thấp nhất và cao nhất.
- Không tính ra tổng ngân sách cần chi. Ngân sách là quyết định của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thiếu tỷ lệ chốt, lấy 10% cho chủ có con số" | Con số đó sẽ thành chỉ tiêu của cả đội. Ghi cách đo, 2 tuần sau tính lại. |
| "Một kỳ là đủ để suy ra" | Một kỳ không cho biết dao động. Ghi rõ chỉ có một kỳ. |

## Sau khi làm xong

Ghi vào phần trả lời CEO: bước nào chưa tính được và cần ai đo gì trong 2 tuần tới.

---
Phỏng theo `10-tinh-kpi-nguoc` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
