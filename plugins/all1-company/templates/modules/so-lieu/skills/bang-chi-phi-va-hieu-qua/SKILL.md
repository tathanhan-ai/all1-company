---
name: bang-chi-phi-va-hieu-qua
description: "Dùng khi cần biết trong một kỳ mỗi kênh đã chi bao nhiêu và thu về bao nhiêu, sau khi bản đối soát doanh thu của cùng kỳ đã được chấm. Dấu hiệu: chủ hỏi kênh nào đang ăn tiền, vai quảng cáo cần số thật để soạn đề xuất. Skill của vai Số liệu & Ngân sách. CEO giao việc này cho so-lieu và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bảng chi phí và hiệu quả

Mỗi ô là một số có nguồn hoặc là `chưa có dữ liệu`. Vai báo số, không xếp hạng kênh thiếu số, không đề xuất ngân sách.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bang-chi-phi-va-hieu-qua`.
- Chưa có bản đối soát đã chấm của cùng kỳ: làm `doi-soat-doanh-thu` trước.
- Không dùng để so chi tiêu với ngân sách giữa kỳ (skill `canh-bao-lech-ngan-sach`).
- Không dùng để tìm vì sao quảng cáo kém hay đề xuất đổi ngân sách (các vai quảng cáo).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kỳ: từ ngày, đến ngày | Phiếu việc |
| Bản đối soát doanh thu của cùng kỳ, phiếu đã qua chấm chéo | `brain/thanh-pham/<mã việc trước>/doi-soat-doanh-thu.md`, ghi ở phiếu |
| File chi tiêu của từng kênh trong kỳ | `brain/dau-vao/<YYYY-MM-DD>-so-lieu-<kênh>.csv`, file quảng cáo, và file chi phí khác do chủ đưa vào |
| Cột nguồn đơn trong file đơn hàng | File đơn hàng mà bản đối soát đã dùng |
| Giá vốn và phí từng đơn | Phiếu việc hoặc `brain/quyet-dinh/`. Không có vẫn làm |
| Bảng kỳ trước | `brain/thanh-pham/`, ghi ở phiếu. Không có vẫn làm |

Thiếu bản đối soát đã chấm, hoặc không có file chi tiêu nào của kỳ: đặt phiếu `KẸT`, ghi thiếu gì, dừng. File chi tiêu trên 300 dòng chưa có bản cộng theo ngày: đặt `KẸT`.

## Các bước

1. Ghi bảng "Nguồn đã dùng": tên file, kênh, khoảng ngày, số dòng; mã việc của bản đối soát và điểm chấm chéo của nó.
2. Cộng chi của từng kênh từ file chi tiêu. Ghi phép cộng thành dòng số. Kênh không có file: `chưa có dữ liệu`.
3. Cộng tổng chi của kỳ. Kiểm: tổng chi các kênh bằng tổng chi của kỳ.
4. File đơn hàng có cột nguồn đơn: đếm số đơn đã có tiền về và doanh thu của từng kênh theo cột đó. Đơn không ghi nguồn xếp vào dòng "Không rõ nguồn".
5. Không có cột nguồn đơn: chỉ ghi dòng tổng chung. Ô số đơn và doanh thu của từng kênh ghi `chưa có dữ liệu`.
6. Kiểm: tổng doanh thu các dòng bằng tổng trong bản đối soát. Lệch thì dò lại, không nộp.
7. Tính cho mỗi kênh đủ số: chi phí mỗi đơn bằng chi chia số đơn; doanh thu trên mỗi đồng chi bằng doanh thu chia chi. Ghi tử số và mẫu số. Kênh có chi bằng 0 hoặc số đơn bằng 0: ô đó ghi "không tính được", kèm lý do.
8. Có giá vốn và phí từng đơn: phần còn lại của một đơn bằng giá trị đơn trung bình trừ giá vốn trừ phí. Kênh có chi phí mỗi đơn thấp hơn phần còn lại thì ghi "trên hoà vốn", cao hơn thì ghi "dưới hoà vốn". Chưa có: `chưa có dữ liệu`.
9. Có bảng kỳ trước: thêm cột chênh lệch bằng số tuyệt đối cho chi, số đơn, doanh thu.
10. Viết tối đa 3 dòng "Số nói gì", mỗi dòng dẫn một ô trong bảng. Không có câu nên tăng, nên giảm, nên dừng.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/chi-phi-hieu-qua.md`:

```markdown
# Chi phí và hiệu quả: [từ ngày] đến [đến ngày]

- Mã việc: [mã] · Lập ngày: [YYYY-MM-DD]
- Doanh thu lấy từ: [đường dẫn bản đối soát], chấm chéo [điểm]

## Nguồn đã dùng

| File | Kênh | Khoảng ngày | Số dòng |
|---|---|---|---|

## Bảng theo kênh

| Kênh | Chi | Số đơn đã có tiền về | Doanh thu | Chi phí mỗi đơn | Doanh thu trên mỗi đồng chi | So với hoà vốn |
|---|---|---|---|---|---|---|
| Không rõ nguồn | | | | | | |
| **Tổng** | | | | | | |

## Phép tính

| Ô | Tử số | Mẫu số | Kết quả |
|---|---|---|---|

## Điểm hoà vốn

- Giá trị đơn trung bình: [doanh thu] / [số đơn] = [số]
- Giá vốn và phí một đơn: [số, nguồn; hoặc: chưa có dữ liệu]
- Phần còn lại của một đơn: [phép trừ; hoặc: chưa có dữ liệu]

## So với kỳ trước

| Kênh | Chi: chênh | Số đơn: chênh | Doanh thu: chênh |
|---|---|---|---|

## Số nói gì

## Chưa có dữ liệu

[Ô nào, cần file nào, từ ngày nào tới ngày nào.]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi kênh có chi trong kỳ có một dòng; có dòng tổng | Đúng đề |
| Kênh chưa đủ dữ liệu không bị xếp tốt hay kém | Đúng đề |
| Mỗi ô có nguồn hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Doanh thu lấy từ bản đối soát đã chấm, không lấy số nền tảng tự báo | Đúng dữ kiện |
| Tổng chi các kênh bằng tổng chi của kỳ; tổng doanh thu bằng bản đối soát | Đúng dữ kiện |
| Mỗi phép chia ghi rõ tử số và mẫu số | Dùng được ngay |
| Chênh lệch với kỳ trước ghi bằng số tuyệt đối | Dùng được ngay |
| Không có câu đề xuất tăng, giảm, dừng ngân sách | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm chưa có ngân sách quảng cáo. Kỳ này file đơn hàng không có cột nguồn đơn (số trong ví dụ là số minh hoạ).

| Kênh | Chi | Số đơn đã có tiền về | Doanh thu | Chi phí mỗi đơn |
|---|---|---|---|---|
| Shopee | 0đ | chưa có dữ liệu | chưa có dữ liệu | không tính được |
| TikTok | 0đ | chưa có dữ liệu | chưa có dữ liệu | không tính được |
| **Tổng** | 0đ | 3 | 450.000đ | không tính được: chi bằng 0 |

Chưa có dữ liệu: cột nguồn đơn trong file đơn hàng, cần người vận hành xuất thêm.

Đạt vì: không chia đơn cho kênh khi thiếu cột nguồn, tổng khớp bản đối soát, không xếp hạng kênh nào.

## Ví dụ không đạt

> TikTok hiệu quả nhất vì nhiều lượt xem nhất, ước tính mang về 60% đơn. Chi phí mỗi đơn khoảng 30.000đ, thấp hơn trung bình ngành. Nên dồn ngân sách sang TikTok.

Không đạt vì: gắn đơn cho kênh bằng lượt xem; "ước tính 60%" không có nguồn; dùng trung bình ngành để xếp hạng; không có tử số, mẫu số; đề xuất dồn ngân sách.

## Luật cứng

- Không dùng số trung bình ngành để điền ô trống hay để xếp hạng.
- Không đề xuất tăng, giảm, dừng ngân sách. Câu "Số nói gì" chỉ mô tả.
- Không chia đều đơn cho các kênh khi thiếu cột nguồn đơn.
- Không lấy doanh thu từ bảng điều khiển quảng cáo.
- Mỗi kết quả chia làm tròn tới đồng, ghi phép tính để người chấm kiểm lại.

## Sau khi làm xong

Thiếu cột nguồn đơn hoặc thiếu giá vốn: ghi vào phần trả lời CEO đúng một dòng cần ai cấp gì.

---
Phỏng theo `03-danh-gia-hieu-suat` và `61-budget-planning` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
