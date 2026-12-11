---
name: doc-pheu-kpi
description: "Dùng khi có báo cáo kênh mới hoặc khi tới mốc kiểm của một chiến dịch, và cần biết nên giữ, sửa hay dừng từng hướng nội dung dựa trên số thật. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đọc phiếu KPI

Kết luận đi sau con số: số nào cũng có nguồn, và mẫu chưa đủ lớn thì kết luận là "chưa đủ dữ liệu để kết luận".

## Khi nào dùng

- Phiếu việc ghi `loai_viec: doc-pheu-kpi`, kèm đường dẫn báo cáo kênh hoặc tên chiến dịch tới mốc kiểm.
- Không dùng để lập báo cáo kênh từ số thô (skill `bao-cao-kenh` của Social) hay báo cáo tình hình cho chủ (skill `bao-cao-dieu-hanh` của CEO).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Báo cáo kênh do `social` làm | `thanh-pham/<mã việc>/bao-cao-kenh.md`, đường dẫn ghi ở mục "Đầu vào" của phiếu |
| File số liệu gốc | `dau-vao/`, tên có `so-lieu` |
| Chỉ tiêu | `campaigns/muc-tieu-okr.md`; mục 1 và mục 7 của kế hoạch trong `campaigns/chien-dich/` khi phiếu gắn với một chiến dịch |
| Mã nỗi đau của từng bài | `wiki/ngan-hang-hook.md`, `campaigns/lich-noi-dung.md` |

Thiếu báo cáo kênh hoặc file số liệu: đặt phiếu `KẸT`, ghi cần file nào, kênh nào, từ ngày nào tới ngày nào, dừng.

## Các bước

1. Đối chiếu 3 con số bất kỳ trong báo cáo kênh với file số liệu gốc. Lệch: đặt `KẸT`, ghi số nào lệch, cần `social` sửa báo cáo.
2. Chép chỉ tiêu từ mục tiêu và kế hoạch chiến dịch. Chỉ số nào chưa có chỉ tiêu bằng số thì ghi "chưa có dữ liệu" ở cột "Chỉ tiêu"; không tự đặt.
3. Lập bảng 1, tách hai nhóm. Số đo sự chú ý: lượt xem, lượt thích, bình luận, chia sẻ, lượt lưu, người theo dõi mới, tin nhắn hỏi mua. Số đo tiền: đơn đã thu tiền, doanh thu đã thu. Mỗi số ghi nguồn là tên file và mục.
4. Gom bài theo hướng nội dung: các bài cùng một mã nỗi đau là một hướng; bài không có mã thì gom theo dạng bài. Với mỗi hướng ghi số bài, số ngày đo, tổng lượt xem, số đo chính. Số đo chính là số được nêu trong chỉ tiêu.
5. Kiểm mẫu: hướng có dưới 3 bài đã qua 72 giờ, hoặc số liệu chưa đủ 7 ngày kể từ bài đầu tiên, thì kết luận là "chưa đủ dữ liệu để kết luận". So lượt xem với trung vị của chính Trang, không dùng mốc lượt xem tuyệt đối (Trang nhỏ vài chục, vài trăm lượt xem mỗi bài vẫn so được với nhau).
6. Hướng đủ mẫu thì kết luận theo bảng dưới; phiếu gắn với mốc kiểm của một chiến dịch thì dùng ngưỡng ở mục 7 của kế hoạch. Căn cứ viết bằng số: số nào, bao nhiêu, so với gì. Kỳ trước lấy từ file `doc-kpi.md` gần nhất trong `thanh-pham/`; chưa có thì ghi "kỳ đầu".
7. Viết tối đa 3 đề xuất cho tuần sau. Mỗi đề xuất: một việc, một vai làm, đổi đúng một thứ so với kỳ này, và một số sẽ xem để biết có tác dụng.
8. Ghi mục 4: thiếu số gì, kênh nào, kỳ nào, ai xuất được.
9. Đề xuất nào đụng tới ngân sách hoặc dừng chiến dịch: ghi "có" ở cột "Cần chủ quyết". Ghi file.

| Kết luận | Khi |
|---|---|
| Giữ | Số đo chính đạt chỉ tiêu. Chưa có chỉ tiêu: từ mức trung bình các hướng đủ mẫu trên cùng kênh trở lên |
| Dừng | Không đạt 2 kỳ liền, và kỳ trước đã có đề xuất sửa hướng này |
| Sửa | Không đạt mà chưa tới mức dừng. Nêu đúng một thứ cần đổi |
| Chưa đủ dữ liệu để kết luận | Dưới ngưỡng mẫu ở bước 5 |

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/doc-kpi.md`:

```markdown
# Đọc KPI: từ [ngày] đến [ngày]

- Mã việc: [mã] · Mục tiêu hoặc chiến dịch: [mã, tên] · Kỳ trước: [đường dẫn, hoặc "kỳ đầu"]
- Nguồn số: [đường dẫn báo cáo kênh], [file trong dau-vao/]

## 1. Chỉ tiêu và thực tế

| Nhóm | Chỉ số | Chỉ tiêu | Thực tế | Đạt chưa | Nguồn số |
|---|---|---|---|---|---|
| Sự chú ý | | | | | |
| Tiền | Đơn đã thu tiền | | | | |

## 2. Từng hướng nội dung

| Hướng, mã ND | Số bài | Số ngày đo | Lượt xem | Số đo chính | Kết luận | Căn cứ là số |
|---|---|---|---|---|---|---|
| | | | | | [giữ, sửa, dừng, hoặc chưa đủ dữ liệu để kết luận] | |

## 3. Đề xuất cho tuần sau, tối đa 3

| Số | Việc | Vai làm | Đổi đúng một thứ gì | Xem số nào để biết có tác dụng | Cần chủ quyết |
|---|---|---|---|---|---|

## 4. Chưa kết luận được vì thiếu số

| Thiếu số gì | Kênh, kỳ | Ai xuất được |
|---|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bảng 1 tách hai nhóm: sự chú ý và tiền; chỉ số chưa có chỉ tiêu ghi "chưa có dữ liệu" | Đúng đề |
| Mỗi hướng nội dung có đúng một kết luận trong 4 loại, kèm căn cứ là số | Đúng đề |
| Mỗi số ở cột "Thực tế" có nguồn là một file; mở file thấy đúng số đó | Đúng dữ kiện |
| Hướng dưới 3 bài đã qua 72 giờ hoặc dưới 7 ngày đều ghi "chưa đủ dữ liệu để kết luận" | Đúng dữ kiện |
| Không kết luận nào về bán hàng chỉ dựa trên số đo sự chú ý | Đúng dữ kiện |
| Tối đa 3 đề xuất; đề xuất nào cũng có một vai làm và một số để kiểm | Dùng được ngay |
| Mục 4 nêu rõ thiếu số gì, ai xuất được; không có thì ghi "Không có" | Dùng được ngay |
| Đề xuất đụng ngân sách hoặc dừng chiến dịch đều ghi "có" ở cột "Cần chủ quyết"; không câu nào ra lệnh dừng hoặc đổi tiền | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, chỉ tiêu tuần là 10 tin nhắn hỏi gói 250g:

| Hướng, mã ND | Số bài | Số ngày đo | Lượt xem | Số đo chính | Kết luận | Căn cứ là số |
|---|---|---|---|---|---|---|
| ND-01, nhanh mất mùi | 3 | 9 | 4.200 | 14 tin nhắn | giữ | 14 tin nhắn, chỉ tiêu 10 [nguồn: bao-cao-kenh.md mục 2] |
| ND-02, hôm chua hôm đắng | 1 | 3 | 380 | 1 tin nhắn | chưa đủ dữ liệu để kết luận | 1 bài, 3 ngày đo |

Đơn đã thu tiền: chưa có dữ liệu, cần người vận hành Shopee xuất đơn theo ngày.

Đạt vì: mỗi kết luận có số và nguồn; hướng mẫu nhỏ không bị kết luận; không suy ra đơn hàng từ lượt xem.

## Ví dụ không đạt

> Video về cà phê hôm chua hôm đắng được 380 lượt xem sau 3 ngày, quá kém, dừng hướng này. Video kia nhiều lượt thích nên chắc chắn bán tốt, tăng ngân sách quảng cáo gấp đôi từ mai.

Không đạt vì: một bài đo 3 ngày là dưới ngưỡng mẫu mà vẫn kết luận dừng; suy ra "bán tốt" từ lượt thích; không có nguồn số; tự quyết tăng ngân sách thay chủ.

## Luật cứng

- Không viết con số nào không có trong báo cáo kênh hoặc file `dau-vao/`. Không ước lượng, không lấy số trung bình của ngành.
- Dưới 3 bài đã qua 72 giờ hoặc dưới 7 ngày: chỉ được viết "chưa đủ dữ liệu để kết luận".
- Lượt xem, lượt thích, tin nhắn không phải tiền. Không suy ra đơn hàng hay doanh thu từ số đo sự chú ý.
- Chỉ đề xuất. Đổi ngân sách, dừng chiến dịch là việc của chủ; CEO lập phiếu `CHỜ DUYỆT`.
- Không sửa báo cáo kênh, không sửa file số liệu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Video này rõ ràng hỏng, dừng luôn khỏi phí công" | Dưới ngưỡng mẫu thì chưa biết. Ghi "chưa đủ dữ liệu để kết luận". |
| "Nhiều lượt xem thế chắc bán được" | Lượt xem là sự chú ý. Chưa có số đơn đã thu tiền thì ghi "chưa có dữ liệu". |

## Sau khi làm xong

Hướng có kết luận "giữ" hoặc "dừng": ghi vào "Đề xuất sửa bộ não" của phiếu, để Content cập nhật cột "Kết quả" và "Bài học" trong `wiki/ngan-hang-hook.md`.

---
Phỏng theo `03-danh-gia-hieu-suat` của minhnv0807/ai-business-skills, giấy phép MIT, và `performance-report` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
