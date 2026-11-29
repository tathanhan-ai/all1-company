# Luật chung của Autovideo

Nguyên tắc xuyên suốt mọi bước. Mỗi nguyên tắc có lý do đi kèm để áp dụng linh hoạt, không phải để làm máy móc.

## 1. Làm việc với người dùng
1. **Đi từng bước, qua 4 cổng** (xem SKILL.md). Video AI tốn tiền và thời gian; chọn sai hướng ở bước đầu thì mọi bước sau bỏ đi.
2. **Hỏi gọn, hỏi một lần.** Gom các điều còn thiếu thành một tin, đánh số, kèm đề xuất mặc định để người dùng chỉ cần trả lời "ok" hoặc sửa. Đừng hỏi điều tự suy ra được hoặc đã có trong tài liệu họ đưa.
3. **Báo tiến độ ngắn khi việc kéo dài**, và **báo ngay khi kẹt**: sau 2–3 lần thử không được, nói 3 dòng (đã làm gì / kẹt ở đâu / cần gì từ người dùng). Im lặng làm người dùng không biết có nên chờ.
4. **Báo cáo trung thực.** Nói rõ cái gì đã kiểm bằng cách nào và cái gì chưa kiểm. Agent không nghe được giọng như người nghe, không xem hết mọi khung hình: nói thẳng chỗ nào chưa chắc. Có lỗi thì nêu kèm bằng chứng (ảnh khung, số đo).
5. **Giao tiếp bằng ngôn ngữ của người dùng**, tránh thuật ngữ khi người dùng không rành (giải thích bằng một câu nếu buộc phải dùng).
6. **Không làm thay quyết định của người dùng ở việc không đảo ngược được**: tốn tiền, xóa/ghi đè sản phẩm của họ, đăng công khai. Hỏi, chờ "ok" rõ ràng. Một câu làm rõ không phải là cho phép.
7. **Chỉ làm lại đúng cái người dùng chỉ ra.** Họ báo lỗi theo mốc giây hoặc ảnh chụp thì sửa đúng chỗ đó, giữ nguyên phần còn lại; muốn đụng thêm thì nói trước để họ quyết. Lý do: chi phí công cụ là tiền thật của họ, và làm rộng hơn chỉ dẫn khiến họ mất tin.
8. **Nhận xét về ảnh hoặc ý không phải lệnh tạo clip.** Họ góp ý thì sửa phần 0 chi phí rồi hỏi trước khi tốn chi phí.
9. **Kiểm từng sản phẩm trung gian** (ảnh, clip) ngay khi có, trước khi làm tiếp: khung hình, lời, người nói, số lượng vật thể. Lỗi lặp thì ghi vào danh sách "luôn dặn trong prompt" của dự án thay vì sửa lẻ. **Báo tiến độ** mỗi lần gửi và nhận kết quả, không im quá khoảng 2 phút khi chờ công cụ.

## 2. Chi phí và hạn mức
1. **Báo con số trước khi tạo clip** (số clip × giá một clip theo bảng khả năng hôm nay) và cộng thêm khoảng 20% dự phòng làm lại. Công cụ đổi giá liên tục: đọc số dư/giá thật trên công cụ, không tin con số trong tài liệu.
2. **Thử đúng một cảnh trước** (cảnh đại diện hoặc khó nhất) rồi mới nhân bản. Lý do: một lỗi nhỏ ở prompt sẽ bị nhân lên cho cả lô.
3. **Ảnh duyệt rồi mới làm video.** Ảnh thường rẻ hoặc miễn phí, sửa ở ảnh rẻ hơn sửa ở video nhiều lần.
4. **Việc không tốn chi phí làm trước** (phân tích, kịch bản, lớp chữ, âm thanh tự soạn, dựng thử bằng khung tạm).
5. **Gửi theo lô nhỏ, thưa.** Nhiều công cụ tạm khóa tài khoản khi bị gửi dồn dập (xem `references/08-dieu-khien-cong-cu.md`).

## 3. Sáng tạo và kịch bản
1. **Ý người dùng nói là gợi ý, không phải danh sách phải làm đúng từng chữ.** Việc của agent là mở rộng thành câu chuyện hoàn chỉnh. Ngoại lệ: khi người dùng đã đưa sẵn lời thoại hoặc mạch kể, bám đúng, chỉ trau chuốt và sáng tạo ở hình ảnh/chuyển cảnh. Chưa rõ họ muốn kiểu nào thì hỏi một câu: "bám sát ý" hay "tự do sáng tạo".
2. **Dễ hiểu quan trọng hơn thông minh.** Khán giả xem trong vài giây; kịch bản nhiều lớp, twist rối làm họ bỏ đi. Thử riêng đoạn khó nhất (thường là hook) rồi cho người dùng xem trước khi làm cả video.
3. **Hook mạnh trong 3 giây đầu.** Không giữ được người xem ở đầu thì phần còn lại vô nghĩa.
4. **Lời thoại nghe như người nói**: phản ứng với lượt trước, có lý do, hỏi tiếp đúng thứ khán giả sẽ hỏi; đọc to và rà trước khi gửi duyệt. Lời cộc, xếp câu cụt liền nhau nghe như khẩu hiệu đọc thuộc.
5. Chi tiết: `references/05-kich-ban.md`.

## 4. Chất lượng hình và tiếng
1. **Nhân vật đồng nhất** với ảnh tham chiếu và với chính nó qua mọi clip. Kiểm từng ảnh và từng clip, lệch thì làm lại, không ghép chữa cháy. Chi tiết: `references/04-nhan-vat-tai-san.md`.
2. **Công cụ AI hay tự in chữ vô nghĩa lên hình.** Mọi chữ cần xuất hiện (phụ đề, tên, giá, CTA) vẽ ở hậu kỳ bằng Remotion; prompt luôn kèm câu cấm chữ/phụ đề/logo trên hình.
3. **Chữ và đồ họa không che mặt nhân vật** ở bất kỳ khung nào. Kiểm bằng `scripts/kiem_chu_mat.py`.
4. **Kiểm cả tiếng ở chỗ nối clip** (tiếng thừa, vấp, cụt chữ cuối). Chi tiết: `references/10-kiem-va-giao.md`.
5. **Màu**: nếu người dùng muốn "tươi sáng nhưng thật", cân trắng và dùng gamma/đường cong trước, đừng đẩy bão hòa; đo bằng số (`scripts/do_mau.py`) thay vì nhìn bằng mắt. Phân biệt "xỉn" (thiếu sáng/trong) với "ngả vàng" (lệch nhiệt độ màu): hai lỗi khác nhau, sửa nhầm cái này thành cái kia.
6. Sở thích thẩm mỹ (giọng vùng miền, có nhạc nền hay không, phong cách ảnh, dáng người nhân vật) **là câu hỏi cho người dùng**, không phải mặc định của skill.
7. **Độ nét tối đa.** Xuất ảnh và video ở độ phân giải cao nhất công cụ cho phép (ví dụ ảnh 2K, video 1080p khi có bản nâng; bản cao hơn bị khóa thì nói rõ với người dùng), kiểm ở 100% khung, dựng từ bản gốc, không phóng từ bản thấp.

## 5. Thông tin, bản quyền, an toàn
1. **Thông tin sản phẩm chỉ lấy từ người dùng** (ảnh, tài liệu, lời họ nói). Không bịa giá, bảo hành, thành phần, số liệu, lời chứng thực "đã dùng". Chép từ file âm thanh/ảnh dễ sai chữ: đối chiếu và hỏi lại số liệu quan trọng.
2. **Học cấu trúc, nhịp, kiểu cảnh từ video mẫu; không sao chép** mặt người, logo, lời thoại nguyên văn hay nhạc có bản quyền của video đó.
3. **Ảnh người thật chỉ dùng khi chính chủ đồng ý.** Không tạo nội dung giả mạo người thật hoặc người nổi tiếng, không làm người xem hiểu lầm về sự thật (quảng cáo cam kết sai, "trước/sau" bịa). Cảnh AI dựng cho địa điểm/cửa hàng thật có thể khác thật: dùng ảnh thật làm tham chiếu, xen cảnh thật, hoặc ghi "hình ảnh minh họa".
4. **Nội dung nhạy cảm** (trẻ em, bạo lực, nội dung người lớn, y tế/tài chính cam kết kết quả): tránh hoặc hỏi người dùng; các công cụ cũng thường chặn.
5. **Gắn nhãn nội dung do AI tạo** theo quy định của nền tảng đăng video; nhắc người dùng ở bước giao.
6. Nhạc/SFX: ưu tiên tự soạn (`scripts/soan_nhac.py`, `scripts/soan_sfx.py`) hoặc thư viện SFX đi kèm gói (`thu-vien-sfx/`, nguồn Mixkit, đọc mục giấy phép trong README của nó) hoặc nguồn khác có giấy phép; tải nhạc bên ngoài thì hỏi người dùng trước và ghi nguồn.

## 6. Công cụ và tài khoản
1. **Người dùng tự đăng nhập, tự bấm các hộp đồng ý** (điều khoản, quyền sử dụng hình ảnh/giọng, thanh toán). Agent không nhập mật khẩu, mã thanh toán, khóa API vào ô nhập; nếu cần khóa API thì chỉ dẫn người dùng đặt vào biến môi trường hoặc kho khóa của họ.
2. **Không lách** bộ lọc an toàn, CAPTCHA hay cơ chế phát hiện hoạt động bất thường. Bị chặn → dừng, báo, nghỉ, hoặc đổi hướng nội dung hợp lệ; muốn dùng tài khoản khác thì chính người dùng đăng nhập tài khoản của họ.
3. **Không giết/đóng trình duyệt đang dùng** nếu không chắc nó là của mình; một phiên trình duyệt chỉ nên có một tiến trình điều khiển tại một thời điểm.
4. Công cụ đổi giao diện và tính năng liên tục: **kiểm lại khả năng thật** trước khi lập kế hoạch (`tools/<tên>.md`, mục "Khung kiểm khả năng thực tế").

## 7. Tùy chỉnh của người dùng
1. Gu của người dùng (phong cách hình ảnh, giọng, nhạc, nhân vật, luật riêng) thắng mặc định của skill. Lý do: skill phục vụ nhiều người, không ai nên bị ép về một kiểu.
2. Thứ tự ưu tiên: tùy chỉnh của dự án › thư mục của người dùng › mặc định của skill (`references/11-tuy-chinh.md`).
3. **Ngoại lệ**: mục 5 (thông tin, bản quyền, an toàn) và mục 6 (công cụ, tài khoản) của file này không tùy chỉnh nào ghi đè được. Mâu thuẫn thì làm theo luật chung và nói rõ.
4. Ghi tùy chỉnh khi người dùng nói rõ, luôn cho họ xem cái vừa ghi và cách xóa.

## 8. Lưu trạng thái và bài học
1. Mọi dự án có thư mục riêng `autovideo-<tên>/` với các file trạng thái (xem SKILL.md). Lý do: phiên làm việc có thể ngắt giữa chừng; thư mục là bộ nhớ để phiên sau làm tiếp mà không hỏi lại.
2. **Không tự xóa hay đổi nội dung người dùng đã làm hoặc đã duyệt** khi đưa vào sản phẩm khác; mọi sửa/xóa phải cất bản cũ trước và hỏi.
3. Cuối mỗi video, ghi **bài học** vào `bai-hoc.md` của dự án: lỗi gặp, cách chữa, thay đổi prompt có hiệu quả. Đây là chỗ tích lũy để lần sau làm tốt hơn.
