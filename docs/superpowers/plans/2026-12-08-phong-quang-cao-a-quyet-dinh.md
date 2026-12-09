# Phòng Quảng cáo, giai đoạn A: các quyết định đã tự đặt khi làm Task 1–11

Ngày 08/12/2026. Đây là các quyết định người điều phối đặt thay chủ dự án trong lúc làm. Mỗi dòng có ghi "nếu sai thì mất gì" để chủ dự án kiểm và yêu cầu sửa. Sổ gốc (tiếng Anh) nằm ở `.superpowers/sdd/2026-12-08-phong-quang-cao-a/progress.md`.

## Cách làm việc

1. Không commit. Mỗi task chỉ `git add`, và phần thay đổi của từng task được so giữa hai "ảnh chụp" của vùng chuẩn bị. Nếu sai: chủ dự án commit một lần sau, không mất gì.
2. Máy chủ Meta giả dùng để test có thêm hai chức năng: ngắt kết nối sau khi đã ghi, và chạy một hàm ngay khi nhận yêu cầu. Nếu sai: chỉ phải sửa phần hỗ trợ test.
3. Bảng cấp tin cậy `skill_trust_levels` vẫn do `office_ops` tạo. Mã quảng cáo không tự tạo bảng này. Nếu sai: chỉ đổi cách dựng dữ liệu test.

## Trần tiền và tổng ngân sách

4. Tổng ngân sách đang chạy tính cả nhóm đang chạy nằm dưới chiến dịch đã tạm dừng. Tính dư thì an toàn hơn. Nếu sai: trần chặn sớm hơn một chút.
5. Nhóm con có ngân sách được cộng khi chiến dịch cha của nó không được tính (cha tạm dừng, không thuộc văn phòng quản lý, hoặc khác tiền tệ). Nếu sai: trần chặt hơn.
6. Khi kiểm "bật lại", tổng được tính như thể đối tượng đã chạy. Như vậy không cộng trùng các nhóm con. Nếu sai: không có.
7. Việc giảm ngân sách không bao giờ bị trần chặn, kể cả khi tổng đang vượt trần. Chỉ chặn việc làm tổng vượt trần và tăng lên. Nếu sai: không có.
8. Thay đổi đã gửi đi nhưng chưa rõ kết quả vẫn được tính vào trần (lấy số lớn hơn giữa cũ và mới). Nếu sai: trần chặn sớm trong tối đa 5 phút.
9. Ở giai đoạn A, không động vào cây chiến dịch có ngân sách trọn đời: từ chối tăng tiền và bật lại, và lệnh `giao` không nhận cây đó. Nếu sai: người cài đặt phải dùng ngân sách ngày cho các chiến dịch giao cho văn phòng.
10. "Hôm nay" tính theo độ lệch giờ của tài khoản quảng cáo mà Meta báo, không theo giờ Việt Nam. Không tính giờ mùa hè. Nếu sai: lệch tối đa 1 giờ với tài khoản dùng giờ mùa hè.
11. Thiếu trần cứng của người cài đặt thì chủ không chỉnh trần được trên web. Nếu sai: chủ phải nhờ người cài đặt đặt trần cứng trước.

## Bộ luật và cấp tin cậy

12. Dừng khẩn cấp lưu dạng `{"bat", "ly_do", "luc"}`. Dòng hỏng thì coi như đang dừng. Nếu sai: không có.
13. Trong lúc dừng khẩn cấp, đề nghị mới của phòng được giữ nguyên chờ, không bị từ chối, vẫn hết hạn sau 24 giờ. Chỉ lệnh tắt có chủ duyệt mới chạy. Nếu sai: đề nghị dồn lại tới khi chủ bỏ dừng.
14. Đối tượng đang có câu hỏi chờ chủ thì mọi đề nghị khác trên nó đều phải hỏi chủ. Nếu sai: chủ bị hỏi nhiều hơn.
15. Mức tăng cộng dồn 24 giờ tính từ giá trị cũ nhất trong 24 giờ, có tính cả thay đổi chưa rõ kết quả. Sau khi giảm rồi tăng lại thì được về lại mức của 24 giờ trước. Nếu sai: hồi phục nhanh hơn dự kiến.
16. Lv.4 chỉ tự bật lại một mục khi thay đổi gần nhất của mục đó là do văn phòng tắt trong 7 ngày. Thứ do cầu chì tắt, chủ bấm "Tắt hết", hay người ngoài bật hoặc tắt trong Ads Manager đều phải hỏi chủ. Nếu sai: chủ phải bấm thêm một lần.
17. Thay đổi bật/tắt do người ngoài làm trong Ads Manager được ghi vào sổ là "bên ngoài". Nếu sai: sổ có thêm dòng.
18. Quyền chi tiền đi theo dòng cấp riêng `chi-tien-quang-cao`, bắt đầu ở Lv.1. Sự cố ghi theo giờ. Dữ liệu sự cố hỏng thì tính là có sự cố. Nếu sai: lên cấp chậm hơn.
19. "Duyệt không sửa" và chuỗi liền đạt chỉ tính đề nghị gốc. Bị bỏ, bị sửa số hay hết hạn đều làm đứt chuỗi. Nếu sai: lên cấp chậm hơn.
20. Lời cho lên Lv.4 hay Lv.5 mất hiệu lực khi: có sự cố mới hơn lời cho phép, quá 7 ngày, hoặc chủ bấm lúc chưa đủ điều kiện (API từ chối). Việc lên cấp cũng phải chờ qua 10 giây hoàn tác. Nếu sai: chủ phải bấm lại.
21. Lệnh "Tắt hết" của chủ được phép tắt trên mọi nền tảng, kể cả khi đang dừng khẩn cấp. Ngoại lệ này chỉ áp cho lệnh tắt. Nếu sai: không có.

## Thực hiện và đối soát

22. Sổ được ghi trước khi gửi lệnh. Không bao giờ gửi lại khi đã có dòng "đã gửi" hoặc "chưa rõ". Đề nghị chỉ đổi trạng thái khi có kết quả cuối, còn lỗi tạm thời thì để vòng sau thử lại. Nếu sai: không có.
23. Thay đổi chưa rõ kết quả: thấy số mới là ghi "xong" ngay. Chỉ kết luận "lỗi" sau 5 phút. Dòng "đã gửi" kẹt quá 5 phút cũng được đối soát. Nếu sai: lỗi thật chậm 5 phút mới thử lại.
24. Bật/tắt luôn dùng giá trị 1/0 cố định, không phụ thuộc số AI đưa. Nếu sai: không có.
25. Meta báo lỗi 5xx, hoặc mã 1 hay 2, thì coi là "không rõ", không coi là bị từ chối. Nếu sai: đọc lại thêm một lần.
26. Kết quả quảng cáo lấy loại hành động đầu tiên có mặt trong danh sách ưu tiên, không cộng dồn các loại trùng nhau. Nếu sai: đếm thiếu kết quả, nên tắt quảng cáo sớm hơn một chút.
27. Đi theo trang kế tiếp của Meta thì bỏ token khỏi đường dẫn, và dừng sau 50 trang. Nếu sai: không có.
28. Đề nghị quá 24 giờ thì hết hạn, không làm muộn. Đề nghị lỗi thì chờ 60 giây mới thử lại. Kết nối hỏng thì bỏ qua đề nghị đó, không chặn các đề nghị khác. Nếu sai: thử lại chậm hơn.
29. Quy tắc "đề nghị y hệt vừa bị từ chối thì chặn 24 giờ" chỉ áp cho đề nghị của phòng. Cầu chì, "Tắt hết" và "Sửa số" không bị chặn. Nếu sai: không có.

## Cầu chì tiền và báo cáo

30. Cầu chì có hai bậc. Bậc 1: chi hôm nay chạm trần thì tắt những gì văn phòng vừa tăng hoặc bật trong 24 giờ. Bậc 2: chi vượt 1,2 lần trần thì tắt mọi thứ văn phòng quản lý. Mỗi ngày tối đa hai bậc. Trạng thái được ghi trước khi nhắn. Nếu sai: tắt nhiều hơn cần.
31. Cầu chì chỉ tính là "đã tắt" khi nền tảng xác nhận. Nó tự thử lại ở mọi vòng (chờ 60 giây sau lỗi tạm), nêu tên mục chưa tắt được, và báo mỗi khi vừa tắt thêm. Nếu sai: gọi Meta nhiều hơn khi Meta đang lỗi.
32. Chi cả tài khoản, kể cả phần người khác chạy, mà chạm trần thì chỉ báo, không tắt đồ của người khác. Báo cáo tối có thêm số chi cả tài khoản. Nếu sai: không có.
33. Báo cáo ngày trả số theo từng tiền tệ. Nếu sai: giao diện cần đọc dạng danh sách.

## Máy quảng cáo, công cụ AI, API cho chủ

34. Máy quảng cáo là một tiến trình riêng chạy cho mọi công ty, giữ khoá một bản. Lệnh chạy tay một vòng cũng phải lấy khoá đó. Công ty có kết nối hỏng thì tạm rơi khỏi vòng chạy. Nếu sai: không có.
35. Địa chỉ Meta là hằng số trong mã, không đọc từ biến môi trường (để tránh bị chuyển hướng lấy mất token). Nếu sai: không có.
36. Lệnh `ket-noi` dùng lại kết nối cùng tên, giữ các tài khoản đã bật. Nếu sai: không có.
37. Lỗi của từng đề nghị được ghi log, chỉ ghi tên loại lỗi, không ghi nội dung. Máy quảng cáo ghi log ra tệp xoay vòng. Nếu sai: không có.
38. Công cụ AI báo lỗi bằng câu tiếng Việt, xem số tối đa 31 ngày, không bao giờ đọc tệp khoá. Nếu sai: không có.
39. Mọi lệnh POST của chủ phải có chữ ký và chỉ dùng được một lần. Gửi lại cùng một yêu cầu thì bị từ chối. Nếu sai: bấm đúp trong cùng một giây thì lần thứ hai bị từ chối.
40. "Sửa số" và "Tắt hết" trả kèm mã để giao diện có nút Hoàn tác. "Tắt hết" nhắm mọi mục văn phòng quản lý, kể cả mục ảnh chụp đang ghi là đã tắt. Nếu sai: không có.

## Để lại cho Task 12–16

41. **Phải làm đầu tiên ở Task 12, trước khi đăng ký máy quảng cáo chạy:**
    - khi huỷ vì đối tượng đã đổi hoặc không còn, cập nhật lại đối tượng theo lần đọc;
    - cầu chì chờ theo từng đối tượng, không theo từng đề nghị;
    - lượt ghi chưa gửi không tính vào giới hạn 10 phút;
    - dọn các dòng "chờ gửi" bị kẹt;
    - sửa thêm các lỗi nhỏ do lần rà cuối nêu.

    Nếu bỏ qua: cầu chì tạo khoảng 720 đề nghị một giờ cho mỗi mục đã tắt sẵn, và khoá giới hạn ghi.
42. AI có quyền dùng lệnh hệ thống vẫn vượt được chốt trong mã (sửa trần qua lệnh, ghi thẳng vào cơ sở dữ liệu, gọi hàm ký). Task 14 phải chặn bằng hook. Task 16 phải bắt buộc đặt giới hạn chi tiêu ngay trên Meta làm chốt cuối.
43. `office_ops` hạ cấp mà không ghi sự cố cho cấp chi tiền: nối ở Task 13.
44. API cho chủ hiện chỉ phục vụ công ty đang mở trên :8080; cần chọn được công ty khi nối Telegram (Task 14).
45. Chữ trên giao diện, lọc thẻ đã bỏ hoặc hết hạn, cách xử lý bấm đúp: Task 15. Kiểm tiền tệ, mã thoát của lệnh và tiền tệ chưa hỗ trợ: Task 16.
