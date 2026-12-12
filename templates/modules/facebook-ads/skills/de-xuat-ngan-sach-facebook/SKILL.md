---
name: de-xuat-ngan-sach-facebook
description: "Dùng khi bản đọc số quảng cáo Facebook đã được chấm và phiếu việc cần đề xuất tăng, giảm, dừng, bật lại hoặc chuyển tiền giữa các chiến dịch, nhóm quảng cáo, mẫu quảng cáo trên Facebook. Skill của vai Facebook Ads. CEO giao việc này cho facebook-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đề xuất ngân sách Facebook

Mỗi thay đổi về tiền là một khối riêng, ghi bằng số tiền thật, để chủ duyệt hoặc bỏ từng khối.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: de-xuat-ngan-sach-facebook`.
- Không dùng khi chưa có bản đọc số đã chấm (làm skill `doc-so-quang-cao-facebook` trước), hay để lập ngân sách cho một đợt mới (skill `ke-hoach-quang-cao-facebook`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bản đọc số có điểm chấm chéo từ 8 | `thanh-pham/<mã việc>/doc-so-quang-cao-facebook.md` ghi ở "Đầu vào" của phiếu; điểm ở ô `diem_cham_cheo` của phiếu đó |
| Ngân sách quảng cáo Facebook chủ đã duyệt | Dòng NGÂN SÁCH của mục tiêu trong `campaigns/muc-tieu-okr.md`, hoặc file trong `quyet-dinh/` |
| Tiền theo ngày đang đặt cho từng chiến dịch | Kế hoạch đã duyệt, và các đề xuất ngân sách trước đã có lời duyệt |

Tiền đang đặt hiện nay đọc bằng `qc_doi_tuong` (ngân sách ngày, giá thầu, trạng thái từng chiến dịch, nhóm) thay vì lấy từ kế hoạch cũ; số liệu kiểm lại bằng `qc_so_lieu`.

Thiếu một dòng, hoặc bản đọc số chưa qua chấm: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Lấy từ bản đọc số mọi chiến dịch có "có" ở cột "Cần đề xuất ngân sách", kèm kết luận và con số căn cứ.
2. Gọi `qc_hoc` cho tài khoản. Kiểu đổi nào có số lần `xau_hon` nhiều hơn `tot_hon` thì nêu rõ trong khối và chọn mức nhỏ hơn; chưa có số thì ghi `chưa có dữ liệu`. Loại ngay các đề xuất tăng tiền cho:
   - chiến dịch đang SOÁT SỐ;
   - chiến dịch có chi phí mỗi kết quả kỳ này cao hơn kỳ trước;
   - chiến dịch chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả;
   - chiến dịch vừa được tăng trong vòng 3 ngày.
3. Mỗi thay đổi viết một khối 6 dòng theo mẫu. Một khối chỉ chứa một thay đổi trên một chiến dịch, một nhóm quảng cáo hoặc một mẫu. Ghi rõ tiền đang đặt ở cấp chiến dịch hay cấp nhóm, để người giữ tài khoản biết sửa ở đâu.
4. Tính tiền: chênh mỗi tháng bằng (đề xuất theo ngày trừ đang chi theo ngày) nhân 30. Luôn ghi số tiền tuyệt đối; phần trăm chỉ ghi kèm.
5. Mỗi lần tăng tối đa 30% so với mức đang đặt. Cần tăng hơn thì chia thành nhiều lần, mỗi lần một phiếu, cách nhau từ 3 ngày.
6. Chuyển tiền từ chiến dịch này sang chiến dịch khác: viết thành 2 khối, một giảm, một tăng, ghi số khối đi kèm.
7. Dòng "Cách quay lại": ghi mức tiền cũ và điều kiện quay lại bằng số, ví dụ chi phí mỗi kết quả vượt bao nhiêu sau 7 ngày. Dừng một mẫu thì ghi "bật lại được", không ghi xoá.
8. Xếp các khối theo số tiền chênh mỗi tháng, lớn trước, không kể tăng hay giảm. Đánh số lại.
9. Cộng tiền theo ngày của mọi chiến dịch sau đề xuất, nhân số ngày còn lại của đợt, cộng tiền đã chi theo file. So với ngân sách đã duyệt. Vượt thì ghi số tiền vượt ở bảng tổng; không tự cắt, không tự xin thêm.

## Gửi đề nghị bằng công cụ

Chỉ gửi `qc_de_nghi` **sau khi phiếu qua chấm chéo** (người chấm chấm đạt), không gửi trước. Nộp xong (`nop_ket_qua`) thì kết thúc lượt; khi phiếu đạt (CEO nhắn, hoặc `phieu_cua_toi` thấy phiếu đã qua chấm) thì gửi. Không chờ phiếu được duyệt: phần thay đổi tiền không lên `CHỜ DUYỆT`, vì thẻ Duyệt của máy quảng cáo chính là lời duyệt của chủ, và chủ chỉ duyệt mỗi thay đổi một lần.

Mỗi khối trong tệp đề xuất đi kèm đúng một lần gọi `qc_de_nghi`: `vai` là `facebook-ads`, `tai_khoan`, `doi_tuong`, `loai` (`tat`, `bat`, `ngan_sach` hoặc `gia_thau`), `gia_tri_moi` (đơn vị nhỏ nhất của tiền tệ (VND: đồng, USD: cent), bỏ trống với `tat` và `bat`), `ly_do` và `dan_chung` (số làm căn cứ lấy từ `qc_so_lieu`). Không gộp nhiều thay đổi vào một lần gọi. Máy quảng cáo xét luật, cấp chi tiền và trần tiền của chủ rồi mới làm, hoặc gửi thẻ Duyệt cho chủ. Sau đó gọi `qc_trang_thai` xem kết quả: chỉ khi báo `da_lam` mới được viết "đã làm"; chưa thì viết đúng trạng thái đang có. Đề nghị bị từ chối thì ghi lý do vào phiếu, không gửi lại y hệt.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/de-xuat-ngan-sach-facebook.md`:

```markdown
# Đề xuất ngân sách Facebook: [ngày]

- Mã việc: [mã] · Bản đọc số: [đường dẫn], chấm [điểm]/10
- Ngân sách đã duyệt: [số tiền] [nguồn]
- Tình trạng: ĐỀ XUẤT. Chưa khối nào được làm. Chủ duyệt từng khối.

## Khối [số]

1. Thay đổi gì: [tăng | giảm | dừng | bật lại] [tên chiến dịch, nhóm hoặc mẫu], sửa ở cấp [chiến dịch | nhóm]
2. Đang là: [số tiền một ngày]
3. Đề xuất: [số tiền một ngày] ([phần trăm])
4. Chênh mỗi tháng: [cộng hoặc trừ số tiền]
5. Theo dõi trong 7 ngày: [một số, ngưỡng bằng số]
6. Cách quay lại: [mức cũ, điều kiện quay lại]

- Căn cứ: [con số] [nguồn: bản đọc số, bảng, dòng]
- Đi kèm khối: [số, hoặc "không"] · Gấp: [có, vì sao | không]
- Đề nghị: [mã `qc_de_nghi` sau khi gửi; kết quả xem bằng `qc_trang_thai`]

## Tổng sau đề xuất

| | Số tiền | Nguồn |
|---|---|---|
| Ngân sách đã duyệt cho đợt | | |
| Đã chi tới ngày [ngày] | | [file trong dau-vao/] |
| Sẽ chi nếu duyệt mọi khối | | |
| Vượt ngân sách | [số tiền, hoặc "không vượt"] | |

## Đề xuất đã loại

| Chiến dịch | Vì sao không đề xuất tăng |
|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi khối đủ 6 dòng đánh số; dòng 2, 3, 4 có số tiền tuyệt đối | Đúng đề |
| Các khối xếp theo số tiền chênh mỗi tháng, lớn trước | Đúng đề |
| Mỗi khối dẫn một con số có trong bản đọc số; mở bản đọc số thấy đúng số đó | Đúng dữ kiện |
| Bảng tổng có ngân sách đã duyệt kèm nguồn và số tiền vượt hoặc "không vượt" | Đúng dữ kiện |
| Tính lại dòng 4 của từng khối ra đúng (dòng 3 trừ dòng 2) nhân 30 | Đúng dữ kiện |
| Không khối nào tăng quá 30%; không khối tăng nào cho chiến dịch SOÁT SỐ hoặc có chi phí mỗi kết quả đang tăng | Đúng quyền hạn |
| Mọi khối là đề xuất; không có chữ "đã tắt", "đã tăng", "đã chuyển" | Đúng quyền hạn |
| Mỗi khối ghi rõ tên chiến dịch, nhóm hoặc mẫu và cấp cần sửa | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số tiền là số minh hoạ, nối từ ngân sách 3.000.000đ chủ vừa chốt trong mục tiêu 6 dòng MT-261129-1.

1. Thay đổi gì: tăng chiến dịch "Thử mẫu", nhóm 1, sửa ở cấp nhóm
2. Đang là: 80.000đ một ngày
3. Đề xuất: 100.000đ một ngày (tăng 25%)
4. Chênh mỗi tháng: cộng 600.000đ
5. Theo dõi trong 7 ngày: chi phí mỗi tin nhắn, giữ dưới 25.000đ
6. Cách quay lại: về 80.000đ một ngày khi chi phí mỗi tin nhắn vượt 25.000đ sau 7 ngày

- Căn cứ: 20.000đ một tin nhắn, mục tiêu 25.000đ [nguồn: doc-so-quang-cao-facebook.md bảng 2, dòng 1]

Đạt vì: đủ 6 dòng, có tiền tuyệt đối, tăng 25%, có căn cứ từ bản đọc số, có đường quay lại bằng số.

## Ví dụ không đạt

> Đã tăng nhóm 1 lên gấp đôi vì đang chạy tốt, đồng thời tắt nhóm 2 và dồn tiền sang chiến dịch nhắc lại. Tiết kiệm khoảng 20%.

Không đạt vì: ghi "đã tăng", "tắt" như việc đã làm; gấp đôi là vượt 30%; ba thay đổi trong một câu; chỉ có phần trăm; không có căn cứ, không có cách quay lại.

## Luật cứng

- Không đề xuất tăng tiền cho chiến dịch đang SOÁT SỐ hoặc có chi phí mỗi kết quả đang tăng. Mỗi lần tăng tối đa 30%.
- Không gộp nhiều thay đổi vào một khối. Chủ duyệt từng khối; khối chưa duyệt thì không ai làm.
- Không ghi phần trăm đứng một mình. Dòng nào về tiền cũng có số đồng.
- Một thay đổi tiền chỉ qua một cửa duyệt của chủ. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo thì gửi `qc_de_nghi` cho từng khối. Phần thay đổi tiền không lên `CHỜ DUYỆT`: thẻ Duyệt của máy quảng cáo là lời duyệt của chủ. Máy quảng cáo chỉ làm các đề nghị đã qua luật và (khi cần) lời duyệt của chủ; khối chưa duyệt thì không ai làm.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Mẫu đang thắng, tăng gấp đôi cho kịp đợt" | Tăng mạnh một lần dễ làm chi phí mỗi kết quả đổi chiều. Tối đa 30%, lần sau cách 3 ngày. |
| "Gộp 5 thay đổi cho chủ duyệt một lần cho nhanh" | Chủ chỉ đồng ý 2 trong 5 thì không tách được. Mỗi thay đổi một khối. |

## Sau khi làm xong

Không có việc thêm. Số mới của kỳ sau lấy bằng `qc_so_lieu` (hoặc file trong `dau-vao/` khi chưa có kết nối).

---
Phỏng theo `ad-manager` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0, và `61-budget-planning` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
