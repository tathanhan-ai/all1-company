---
name: ngan-hang-hook
description: "Dùng khi vừa viết xong câu mở đầu cần lưu lại, khi có báo cáo kênh hoặc file số liệu mới cần ghi kết quả cho câu đã đăng, hoặc khi phiếu việc yêu cầu đề xuất câu mở đầu cho một nỗi đau. Skill của vai Content. CEO giao việc này cho content và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Ngân hàng hook

Câu mở đầu nào cũng được lưu, nhưng chỉ con số trong báo cáo kênh mới được nói câu nào hiệu quả.

## Khi nào dùng

- Vừa viết xong câu mở đầu trong một kịch bản hoặc bài đăng: làm phần "Thêm câu" trong chính phiếu đó.
- Phiếu việc ghi `loai_viec: ngan-hang-hook`, giao ghi kết quả từ báo cáo kênh hoặc đề xuất câu mở đầu cho một nỗi đau.
- Không dùng để lập báo cáo kênh (skill `bao-cao-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bảng hiện tại | `brain/wiki/ngan-hang-hook.md` |
| Thêm câu: câu mở đầu, kiểu, câu được đề xuất | File vừa viết: `kich-ban.md`, `bai-dang.md` hoặc `tai-che.md` |
| Mã nỗi đau | Cột "Mã", mục 2 của `brain/wiki/khach-hang.md` |
| Ghi kết quả: số liệu của bài đã đăng | File ghi ở mục "Đầu vào" của phiếu: `bao-cao-kenh.md` của Social, `doc-kpi.md` của Leader, hoặc file số liệu trong `brain/dau-vao/` |
| Đề xuất: nỗi đau kèm câu nguyên văn của khách | Phiếu việc |

Thiếu thứ cần cho việc đang làm: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu file số liệu thì ghi cần file của kênh nào, từ ngày nào tới ngày nào.

## Các bước

**Thêm câu**

1. Với mỗi câu mới, dùng Grep tìm 2 từ khoá chính của câu trong bảng. Trùng là khi cùng mã nỗi đau, cùng kiểu, cùng ý, chỉ khác cách diễn đạt.
2. Trùng: không thêm dòng, ghi thêm mã việc đang làm vào cột "Mã việc" của dòng cũ.
3. Không trùng: thêm một dòng cuối bảng theo mẫu. Mã là `HK-` cộng số kế tiếp sau số lớn nhất, viết 3 chữ số. Trạng thái `chưa dùng`; cột "Kết quả" và "Bài học" ghi `chưa có dữ liệu`. Câu được đề xuất: thêm "(đề xuất)" sau mã việc. Nỗi đau chưa có mã: ghi `chưa có dữ liệu` và ghi vào mục "Đề xuất sửa bộ não" của phiếu.

**Ghi kết quả**

4. Dòng `chưa dùng` có "(đề xuất)" mà phiếu `brain/tasks/<mã việc>-*.md` đã có nguyên văn lời duyệt của chủ: đổi thành `đã duyệt`.
5. Lấy từng dòng ở bảng "Từng bài" của `bao-cao-kenh.md`; cột "Mã hook" cho biết câu đã dùng. Không có mã hook: tra theo mã việc, hoặc theo link ở cột "Link sau khi đăng" của `brain/du-an/lich-noi-dung.md`; câu đã dùng là dòng có "(đề xuất)". Không tra được: ghi vào phiếu.
6. Với mỗi câu tra được: đổi thành `đã đăng`, chép vào cột "Kết quả" tên số đo, con số, kênh, kỳ đo, đường dẫn file.
7. Cột "Bài học": chỉ viết khi có số để so, là một bài khác cùng kênh, cùng kỳ, hoặc khi `doc-kpi.md` của Leader có kết luận cho nỗi đau đó. Viết một câu nêu cả hai con số, hoặc chép kết luận kèm số căn cứ.
8. Rút quy tắc chỉ khi ít nhất hai mã HK có số, cùng kênh, cùng cho một kết luận. Thêm một dòng vào "Quy tắc rút ra": ngày, kênh, kiểu, kết luận kèm con số, các mã HK căn cứ.
9. Câu bị người chấm hoặc chủ bỏ, hoặc chứa dữ kiện hết hiệu lực: đổi thành `loại`, ghi lý do ở cột "Bài học".

**Đề xuất câu mở đầu**

10. Lọc các dòng cùng mã nỗi đau, trạng thái khác `loại`.
11. Xếp ba kiểu: kiểu có quy tắc rút ra, hoặc có mã HK với số cao hơn mức so sánh, đứng trước, kèm mã căn cứ. Chưa kiểu nào có số: ghi `chưa có dữ liệu` ở cột căn cứ.
12. Đưa ra 3 câu, mỗi kiểu một câu. Dùng lại câu `chưa dùng` trước; thiếu kiểu nào thì viết mới theo bảng dưới, rồi thêm vào bảng như bước 1 đến 3.

| Kiểu | Người xem dừng lại vì | Chỉ dùng khi |
|---|---|---|
| lời khách | Thấy chính mình trong câu nói | Câu có trong sổ trích dẫn, chép từng chữ |
| nói ngược | Muốn biết lời giải của câu hỏi vừa mở ra | Phần thân trả lời đúng câu hỏi đó, không chê người xem |
| kết quả trước | Thấy cái "sau" thì cái "trước" hiện rõ | Kết quả có nguồn trong `brain/` |

## Mẫu đầu ra

Một dòng trong bảng của `brain/wiki/ngan-hang-hook.md`; dòng đầu tiên thay dòng `chưa có dữ liệu` có sẵn:

```markdown
| HK-[3 chữ số] | [câu nguyên văn] | [lời khách, nói ngược hoặc kết quả trước] | [mã nỗi đau] | [mã việc, kèm "(đề xuất)" với câu được chọn] | [chưa dùng, đã duyệt, đã đăng hoặc loại] | [số đo]: [con số], [kênh], [kỳ đo] [nguồn: đường dẫn file] | [một câu có hai con số để so] |
```

Phiếu giao đề xuất thì ghi thêm `brain/thanh-pham/<mã việc>/de-xuat-hook.md`:

```markdown
# Đề xuất câu mở đầu [mã việc]

Nỗi đau [mã]: "[câu nguyên văn của khách]" [nguồn]

| Thứ tự | Mã HK | Câu mở đầu | Kiểu | Căn cứ: mã HK và con số |
|---|---|---|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi câu mới có một dòng riêng đủ 8 cột, không ô nào để trống; mã HK nối tiếp số lớn nhất, không trùng | Dùng được ngay |
| Không có hai dòng cùng mã nỗi đau, cùng kiểu, cùng ý | Đúng đề |
| Mỗi con số ở cột "Kết quả" có tên số đo, kênh, kỳ đo, đường dẫn file; mở file thấy đúng số đó | Đúng dữ kiện |
| Dòng chưa có số ghi `chưa có dữ liệu`, không có nhận xét thay cho số | Đúng dữ kiện |
| Mỗi quy tắc rút ra có ít nhất hai mã HK làm căn cứ, cả hai mã đều có số | Đúng dữ kiện |
| Câu mới đúng cách xưng hô, không có từ cấm của trang thương hiệu | Đúng thương hiệu |
| Không dòng nào bị xoá, không câu nào đã ghi bị sửa chữ | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, thêm 2 câu của kịch bản `261129-01` khi video chưa đăng.

```markdown
| HK-004 | Cà phê nhạt không phải do bạn pha dở. | nói ngược | ND-01 | 261129-01 (đề xuất) | chưa dùng | chưa có dữ liệu | chưa có dữ liệu |
| HK-005 | Mua cà phê siêu thị về, thơm được ba hôm rồi nhạt như nước lã. | lời khách | ND-01 | 261129-01 | chưa dùng | chưa có dữ liệu | chưa có dữ liệu |
```

Đạt vì: mỗi câu một dòng đủ 8 cột, câu lời khách chép từng chữ, chưa đăng nên hai cột cuối ghi `chưa có dữ liệu`.

## Ví dụ không đạt

Rang Sớm, thêm một dòng sau hai dòng trên:

> HK-006 · Cà phê nhạt không phải tại bạn pha dở đâu! · nói ngược · ND-01 · 261129-01 · đã đăng · Khoảng 10.000 lượt xem, rất ổn · Kiểu nói ngược luôn hiệu quả nhất

Không đạt vì: trùng ý với HK-004, phải ghi vào dòng cũ; "khoảng 10.000 lượt xem" không có kênh, kỳ đo, file nguồn; "rất ổn" và "luôn hiệu quả nhất" là tự đánh giá từ một câu.

## Luật cứng

- Không ước lượng số, không ghi nhận xét thay cho số. Số chỉ đến từ file do Social hoặc người vận hành đưa vào.
- Không xoá dòng, không sửa chữ của câu đã ghi. Câu viết lại là câu mới, mã mới.
- Câu kiểu lời khách phải trùng từng chữ với câu trong bộ não.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Câu này rõ ràng mạnh hơn, ghi nhận xét luôn" | Mạnh hoặc yếu do người xem quyết định. Chưa có số thì ghi `chưa có dữ liệu`. |
| "Một video nhiều lượt xem là đủ rút quy tắc" | Một video có thể nhờ giờ đăng hoặc hình. Đợi mã thứ hai cùng kết luận. |

## Sau khi làm xong

Sửa dòng "Cập nhật" ở đầu trang thành ngày hôm nay. Ghi vào mục "Kết quả" của phiếu: đã thêm mã nào, đã ghi số cho mã nào, đang cần file số liệu của kênh nào.

---
Phỏng theo `04-script-video` của minhnv0807/ai-business-skills, giấy phép MIT, và `marketing-psychology` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
