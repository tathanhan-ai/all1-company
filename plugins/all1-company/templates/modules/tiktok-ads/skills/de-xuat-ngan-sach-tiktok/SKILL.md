---
name: de-xuat-ngan-sach-tiktok
description: "Dùng khi bản đọc số quảng cáo TikTok đã được chấm và phiếu việc cần đề xuất tăng, giảm, dừng, bật lại hoặc chuyển tiền giữa các chiến dịch, nhóm quảng cáo và video quảng cáo trên TikTok, kể cả dừng video đã mỏi. Skill của vai TikTok Ads. CEO giao việc này cho tiktok-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đề xuất ngân sách TikTok

Tiền đi theo số kết quả, không đi theo lượt xem; mỗi thay đổi là một khối riêng để chủ duyệt hoặc bỏ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: de-xuat-ngan-sach-tiktok`.
- Không dùng khi chưa có bản đọc số đã chấm (làm skill `doc-so-quang-cao-tiktok` trước), hay để lập ngân sách cho một đợt mới (skill `ke-hoach-quang-cao-tiktok`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bản đọc số có điểm chấm chéo từ 8 | `brain/thanh-pham/<mã việc>/doc-so-quang-cao-tiktok.md` ghi ở "Đầu vào" của phiếu; điểm ở ô `diem_cham_cheo` của phiếu đó |
| Ngân sách quảng cáo TikTok chủ đã duyệt | Dòng NGÂN SÁCH của mục tiêu trong `brain/du-an/muc-tieu-okr.md`, hoặc file trong `brain/quyet-dinh/` |
| Tiền theo ngày đang đặt cho từng chiến dịch, nhóm | Kế hoạch đã duyệt, và các đề xuất ngân sách trước đã có lời duyệt |

Thiếu một dòng, hoặc bản đọc số chưa qua chấm: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Lấy từ bảng 2 và bảng 3 của bản đọc số mọi dòng có "có" ở cột "Cần đề xuất ngân sách", kèm kết luận và con số căn cứ.
2. Loại ngay các đề xuất tăng tiền cho chiến dịch, nhóm hoặc video:
   - đang SOÁT SỐ;
   - có chi phí mỗi kết quả kỳ này cao hơn kỳ trước;
   - chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả;
   - được ghi "đã mỏi";
   - vừa được tăng trong vòng 3 ngày;
   - chỉ có căn cứ là lượt xem, lượt thích hoặc tỷ lệ xem hết.
3. Mỗi thay đổi viết một khối 6 dòng theo mẫu. Một khối chỉ chứa một thay đổi trên một chiến dịch, một nhóm quảng cáo hoặc một video.
4. Trên TikTok, tiền thường đặt ở nhóm quảng cáo, còn video nằm trong nhóm. Vì vậy:
   - Dừng một video: ghi rõ đây là dừng video, tiền của nhóm giữ nguyên hay giảm bao nhiêu. Nhóm còn dưới 3 video sau khi dừng thì ghi cần video thay nào; chưa có thì ghi cần `content` và `media` làm gì.
   - Dồn tiền cho video thắng: đề xuất chuyển video đó sang chiến dịch "Video đã thắng" với mức tiền riêng, không tăng tiền cả nhóm thử.
5. Tính tiền: chênh mỗi tháng bằng (đề xuất theo ngày trừ đang chi theo ngày) nhân 30. Luôn ghi số tiền tuyệt đối; phần trăm chỉ ghi kèm.
6. Mỗi lần tăng tối đa 30% so với mức đang đặt. Cần tăng hơn thì chia nhiều lần, mỗi lần một phiếu, cách nhau từ 3 ngày.
7. Chuyển tiền viết thành 2 khối, một giảm, một tăng, ghi số khối đi kèm.
8. Dòng "Cách quay lại": ghi mức tiền cũ và điều kiện quay lại bằng số. Dừng video thì ghi "bật lại được", không ghi xoá.
9. Xếp các khối theo số tiền chênh mỗi tháng, lớn trước. Đánh số lại.
10. Cộng tiền theo ngày của mọi nhóm sau đề xuất, nhân số ngày còn lại của đợt, cộng tiền đã chi theo file. So với ngân sách đã duyệt. Vượt thì ghi số tiền vượt; không tự cắt, không tự xin thêm.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/de-xuat-ngan-sach-tiktok.md`:

```markdown
# Đề xuất ngân sách TikTok: [ngày]

- Mã việc: [mã] · Bản đọc số: [đường dẫn], chấm [điểm]/10
- Ngân sách đã duyệt: [số tiền] [nguồn]
- Tình trạng: ĐỀ XUẤT. Chưa khối nào được làm. Chủ duyệt từng khối.

## Khối [số]

1. Thay đổi gì: [tăng | giảm | dừng | bật lại | chuyển video] [tên chiến dịch, nhóm hoặc video]
2. Đang là: [số tiền một ngày]
3. Đề xuất: [số tiền một ngày] ([phần trăm])
4. Chênh mỗi tháng: [cộng hoặc trừ số tiền]
5. Theo dõi trong 7 ngày: [một số, ngưỡng bằng số]
6. Cách quay lại: [mức cũ, điều kiện quay lại]

- Căn cứ: [con số] [nguồn: bản đọc số, bảng, dòng]
- Video thay, nếu dừng video: [tên video hoặc mã việc, hoặc "cần làm mới"]
- Đi kèm khối: [số, hoặc "không"] · Gấp: [có, vì sao | không]
- Chủ duyệt: [để trống cho CEO ghi]

## Tổng sau đề xuất

| | Số tiền | Nguồn |
|---|---|---|
| Ngân sách đã duyệt cho đợt | | |
| Đã chi tới ngày [ngày] | | [file trong brain/dau-vao/] |
| Sẽ chi nếu duyệt mọi khối | | |
| Vượt ngân sách | [số tiền, hoặc "không vượt"] | |

## Đề xuất đã loại

| Chiến dịch, nhóm hoặc video | Vì sao không đề xuất tăng |
|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi khối đủ 6 dòng đánh số; dòng 2, 3, 4 có số tiền tuyệt đối | Đúng đề |
| Các khối xếp theo số tiền chênh mỗi tháng, lớn trước | Đúng đề |
| Mỗi khối dẫn một con số về kết quả có trong bản đọc số; không khối nào chỉ dẫn lượt xem | Đúng dữ kiện |
| Bảng tổng có ngân sách đã duyệt kèm nguồn và số tiền vượt hoặc "không vượt" | Đúng dữ kiện |
| Tính lại dòng 4 của từng khối ra đúng (dòng 3 trừ dòng 2) nhân 30 | Đúng dữ kiện |
| Không khối nào tăng quá 30%; không khối tăng nào cho thứ đang SOÁT SỐ, đã mỏi, hoặc có chi phí mỗi kết quả đang tăng | Đúng quyền hạn |
| Mọi khối là đề xuất; không có chữ "đã tắt", "đã tăng", "đã thay" | Đúng quyền hạn |
| Khối dừng video nào cũng có dòng "Video thay" đã điền | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số tiền là số minh hoạ, nối từ ngân sách 2.000.000đ chủ vừa chốt trong mục tiêu 6 dòng MT-261129-2.

1. Thay đổi gì: dừng video "Không phải do bạn pha dở" trong nhóm thử
2. Đang là: nhóm thử 200.000đ một ngày
3. Đề xuất: nhóm thử 200.000đ một ngày (giữ nguyên, 0%)
4. Chênh mỗi tháng: 0đ
5. Theo dõi trong 7 ngày: chi phí mỗi tin nhắn của nhóm, giữ dưới 20.000đ
6. Cách quay lại: bật lại video này khi chi phí mỗi tin nhắn của nhóm vượt 20.000đ sau 7 ngày

- Căn cứ: đã mỏi, tỷ lệ bấm giảm 27% so với tuần đầu [nguồn: doc-so-quang-cao-tiktok.md bảng 3, dòng 1]
- Video thay: kịch bản 261203-02, đã duyệt

Đạt vì: một thay đổi một khối; tiền nhóm ghi rõ không đổi; có căn cứ, video thay và đường quay lại.

## Ví dụ không đạt

> Video pha phin vừa lên 80.000 lượt xem, đã tăng tiền gấp ba để đẩy tiếp. Tắt hết video còn lại cho tập trung. Tổng chi tăng khoảng 150%.

Không đạt vì: căn cứ là lượt xem; gấp ba là vượt 30%; ghi "đã tăng" như việc đã làm; hai thay đổi một câu; chỉ có phần trăm; không có cách quay lại.

## Luật cứng

- Không đề xuất tăng tiền cho thứ đang SOÁT SỐ, đã mỏi, hoặc có chi phí mỗi kết quả đang tăng. Mỗi lần tăng tối đa 30%.
- Lượt xem và lượt thích không phải căn cứ để tăng tiền.
- Không gộp nhiều thay đổi vào một khối. Chủ duyệt từng khối; khối chưa duyệt thì không ai làm.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`. Người giữ tài khoản chỉ làm các khối có lời duyệt của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Video đang lên, phải đẩy tiền ngay kẻo hết đà" | Đà lượt xem không phải đà đơn hàng. Căn cứ là chi phí mỗi kết quả, tăng tối đa 30%. |
| "Video mỏi rồi, tắt luôn cho đỡ tốn" | Tắt là thay đổi về tiền. Viết khối, ghi gấp; chủ duyệt thì người giữ tài khoản làm. |

## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `ad-manager` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0, và `61-budget-planning` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
