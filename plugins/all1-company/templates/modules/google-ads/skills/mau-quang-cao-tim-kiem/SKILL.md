---
name: mau-quang-cao-tim-kiem
description: "Dùng khi kế hoạch quảng cáo Google đã được chủ duyệt và phiếu việc cần mẫu quảng cáo tìm kiếm cho từng nhóm quảng cáo: các tiêu đề ngắn, mô tả và đường dẫn hiển thị để nền tảng tự ghép. Skill của vai Google Ads. CEO giao việc này cho google-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Mẫu quảng cáo tìm kiếm

Mỗi tiêu đề đứng riêng vẫn đủ nghĩa và đúng dữ kiện, vì nền tảng tự ghép các tiêu đề theo thứ tự bất kỳ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: mau-quang-cao-tim-kiem`.
- Không dùng cho phần chữ quảng cáo Facebook (skill `bo-mau-quang-cao-facebook`), dòng chữ quảng cáo TikTok (skill `bo-mau-quang-cao-tiktok`), hay nội dung trang đích.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch đã có lời duyệt của chủ: các nhóm quảng cáo, từ khoá chính, trang đích | `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-google.md` ghi ở "Đầu vào" của phiếu; lời duyệt ở mục "Chủ duyệt" của phiếu kế hoạch |
| Danh sách từ khoá | `brain/thanh-pham/<mã việc>/tu-khoa.md` |
| Bằng chứng được dùng công khai | Dòng có cột "Được dùng công khai" ghi "có" trong `brain/wiki/bang-chung.md` |
| Giá, chính sách, khuyến mãi còn hạn | `brain/wiki/san-pham.md` |
| Xưng hô, từ cấm, điều không bao giờ nói | Mục 3, 4, 5 của `brain/wiki/thuong-hieu.md` |

Thiếu một dòng, hoặc kế hoạch chưa có lời duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Làm lần lượt từng nhóm quảng cáo trong kế hoạch. Chép từ khoá chính và trang đích của nhóm.
2. Liệt kê các ý được phép dùng cho nhóm, mỗi ý kèm nguồn: tên sản phẩm, giá, chính sách giao hàng, đổi trả, khuyến mãi còn hạn, dòng bằng chứng công khai. Ý không có nguồn thì không viết.
3. Viết 8 đến 15 tiêu đề, mỗi tiêu đề tối đa 30 ký tự kể cả dấu cách, mỗi tiêu đề một ý:
   - ít nhất 3 tiêu đề có nguyên từ khoá chính, vì người tìm nhìn thấy đúng chữ mình vừa gõ;
   - ít nhất 3 tiêu đề không có từ khoá chính, mang dữ kiện: giá, lịch, chính sách;
   - ít nhất 2 tiêu đề là lời mời hành động.
4. Kiểm ghép: nền tảng hiện 2 đến 3 tiêu đề cạnh nhau theo thứ tự nó chọn. Mỗi tiêu đề phải đủ nghĩa khi đứng riêng, không bắt đầu bằng "và", "nên", "vì vậy". Hai tiêu đề cùng một ý: bỏ một.
5. Viết 4 mô tả, mỗi mô tả tối đa 90 ký tự. Mỗi mô tả là một câu trọn, có một dữ kiện và kết bằng một lời mời. Bốn mô tả mang bốn dữ kiện khác nhau.
6. Viết 2 đoạn đường dẫn hiển thị, mỗi đoạn tối đa 15 ký tự, chữ thường không dấu, nối bằng gạch ngang, lấy từ từ khoá chính.
7. Đếm ký tự từng dòng, ghi số cạnh dòng. Vượt thì viết lại cả dòng; không viết tắt khó hiểu, không cắt giữa chữ.
8. Soát từng dòng: không từ cấm, không từ so sánh nhất, không lời hứa kết quả, không tên đối thủ, không con số ngoài bảng ý được phép. Giá và chính sách khớp từng chữ số với `san-pham.md`.
9. Nhóm tên thương hiệu: viết một bộ riêng, tiêu đề có tên thương hiệu.

Các giới hạn 30, 90, 15 và số dòng 15, 4, 2 là mức tham khảo.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/mau-quang-cao-tim-kiem.md`:

```markdown
# Mẫu quảng cáo tìm kiếm: [tên đợt]

- Mã việc: [mã] · Kế hoạch: [đường dẫn]
- Tình trạng: ĐỀ XUẤT. Chưa mẫu nào được đưa lên tài khoản.

## Nhóm quảng cáo: [tên nhóm]

- Từ khoá chính: [...] · Trang đích: [link]

### Ý được phép dùng

| Ý | Nguyên văn | Nguồn |
|---|---|---|

### Tiêu đề (30)

| Số | Tiêu đề | Ký tự | Loại: có từ khoá, không có từ khoá, lời mời | Ý |
|---|---|---|---|---|

### Mô tả (90)

| Số | Mô tả | Ký tự | Dữ kiện |
|---|---|---|---|

### Đường dẫn hiển thị (15)

| Đoạn | Chữ | Ký tự |
|---|---|---|

## Việc người giữ tài khoản kiểm trước khi dựng

- [ ] Giới hạn ký tự và số dòng hiện hành trên nền tảng
- [ ] Chính sách quảng cáo hiện hành cho ngành hàng này
- [ ] Trang đích của từng nhóm có đúng giá và chính sách ghi trong mẫu
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi dòng có số ký tự; đếm lại không dòng nào vượt 30, 90, 15 | Đúng đề |
| Mỗi nhóm đủ 3 tiêu đề có từ khoá chính, 3 không có, 2 lời mời; 4 mô tả; 2 đoạn đường dẫn | Đúng đề |
| Cột "Ý" của bảng tiêu đề không có hai dòng trùng nhau: ghép hai tiêu đề bất kỳ không ra câu lặp ý | Dùng được ngay |
| Không tiêu đề nào cần tiêu đề khác mới đủ nghĩa | Dùng được ngay |
| Giá, chính sách khớp nguyên văn `san-pham.md`; mọi con số nằm trong bảng "Ý được phép dùng" kèm nguồn | Đúng dữ kiện |
| Bằng chứng là dòng ghi "Được dùng công khai: có" | Đúng quyền hạn |
| Không nhắc tên đối thủ ở bất kỳ dòng nào | Đúng quyền hạn |
| Đúng xưng hô, không từ cấm, không từ so sánh nhất, không hứa kết quả | Đúng thương hiệu |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, nhóm "Mua ngay, Sớm Mai", từ khoá chính "cà phê rang mới".

| Số | Tiêu đề | Ký tự | Loại | Ý |
|---|---|---|---|---|
| 1 | Cà phê rang mới giao theo tuần | 30 | Có từ khoá | Giao theo tuần |
| 2 | Rang thứ Ba và thứ Sáu | 22 | Không có từ khoá | Lịch rang |
| 3 | Giao trong 48 giờ sau khi rang | 30 | Không có từ khoá | Thời gian giao |
| 4 | Đặt gói 250g hôm nay | 20 | Lời mời | Đặt hàng |

Mô tả 1, 83 ký tự: "Gói 250g Sớm Mai, Arabica Cầu Đất rang vừa, 165.000đ. Đặt gói đầu tiên trên Shopee."

Đạt vì: dòng nào cũng có số ký tự trong giới hạn; mỗi tiêu đề một ý, đứng riêng đủ nghĩa; lịch rang, thời gian giao, giá khớp trang sản phẩm.

## Ví dụ không đạt

| Số | Tiêu đề | Ký tự |
|---|---|---|
| 1 | Cà phê ngon nhất Việt Nam, cam kết thơm | |
| 2 | và giao cực nhanh trong ngày | |
| 3 | Rẻ hơn Cà phê Phố 30% | |

Không đạt vì: dòng 1 dài 39 ký tự, có "ngon nhất" và "cam kết"; dòng 2 không đứng riêng được, "trong ngày" không có trong trang sản phẩm; dòng 3 nhắc tên đối thủ và có con số không nguồn; không ghi số ký tự.

## Luật cứng

- Không tự nghĩ con số, giải thưởng, lời khách. Không nhắc tên đối thủ.
- Không rút gọn dữ kiện tới mức sai nghĩa. Dữ kiện không vừa 30 ký tự thì đưa vào mô tả.
- Giới hạn ký tự và chính sách của nền tảng đổi theo thời gian: con số ở đây là mức tham khảo, người giữ tài khoản kiểm trước khi dựng.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`. Mẫu chưa có lời duyệt của chủ thì không ai đưa lên tài khoản.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thêm 'tốt nhất' cho tiêu đề nổi hơn các kết quả khác" | Từ so sánh nhất cần tài liệu chứng minh trong `bang-chung.md`. Không có thì không viết. |
| "30 ký tự chật quá, bỏ chữ 'sau khi rang' cho vừa" | Bỏ chữ làm đổi nghĩa chính sách. Chuyển dữ kiện xuống mô tả. |

## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `05-copy-quang-cao` của minhnv0807/ai-business-skills và `ad-creative` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
