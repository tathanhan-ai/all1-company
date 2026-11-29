# Bước 5: Kịch bản

Mục tiêu: một **câu chuyện hoàn chỉnh, dễ hiểu, giữ chân người xem**, không phải danh sách các ý người dùng xếp hàng. Kịch bản là chỗ tạo ra sự khác biệt giữa video xem được và video bị lướt qua.

## 1. Xác định chế độ trước khi viết
Hỏi một câu nếu chưa rõ:
- **Bám ý**: người dùng đã có lời/mạch. Bám đúng, chỉ trau chuốt từ ngữ và sáng tạo ở hình ảnh/chuyển cảnh. Không thêm twist, không đổi thông điệp.
- **Mở rộng sáng tạo**: người dùng chỉ đưa ý chính/gợi ý. Mình là biên kịch kiêm đạo diễn: tự nghĩ thêm tình huống, nhân vật phụ, đạo cụ, chi tiết hài/duyên/bất ngờ, câu thoại có cá tính. Không hỏi lại từng chi tiết ("bạn muốn cảnh nào?"), tự quyết rồi cho họ duyệt.
Mặc định khi không rõ: mở rộng vừa phải và giữ mạch đơn giản.

## 2. Triển khai (treatment) trước khi viết lời
1. **Ý tưởng chủ đạo + một công cụ kể chuyện xuyên suốt** (một đạo cụ lặp lại, một nhân vật phụ theo suốt, một trò đùa chạy xuyên video, một cú twist cuối). Phải khác các video người dùng đã làm (hỏi/kiểm danh sách video cũ).
2. **Hook 2–3 giây gây tò mò/bất ngờ thật sự** (hình lạ, câu hỏi, đảo định kiến, số liệu), không chỉ "montage + chữ". Tự phản biện hook: nếu người xem lướt ở giây thứ hai thì hook này có giữ được không? Khi đổi mở đầu so với bản trước, giao **2 bản** (có hook mới / như cũ) để người dùng so.
3. **Mạch cảm xúc leo thang**: mỗi đoạn có một mini-câu chuyện và một khoảnh khắc "ăn tiền" (hài, duyên, hồi hộp, đẹp); đoạn sau hơn đoạn trước hoặc lật nghĩa đoạn trước.
4. **Payoff + CTA gắn với câu chuyện**: video chứng minh điều nó nói, không dán CTA lạc lõng cuối video.
5. **Tự kiểm**: nếu đọc lên chỉ thấy các ý của người dùng xếp hàng, hoặc mỗi cảnh là một dáng đứng đọc thoại một mình → viết lại, thêm nhân vật phụ, đạo cụ, tình huống nhỏ, chuyển cảnh có ý nghĩa kể chuyện.
6. **Dễ hiểu hơn thông minh**: bản nhiều lớp, twist rối thường bị chê "chẳng hiểu gì". Tóm ý bằng 5 dòng đời thường và gửi **kèm lời thoại ở Cổng 2** (không thêm lượt chờ riêng); riêng hook phức tạp thì cho xem trước một mình.

7. **Hook từ nỗi đau thật của khán giả** (khảo sát, bình luận, câu hỏi họ hay gặp), chưa nhắc sản phẩm hay chương trình. Người xem quảng cáo lạnh chưa quan tâm sản phẩm; thứ giữ họ là thấy đúng vấn đề của mình. Sau hook, mỗi nỗi đau được đáp bằng đúng một phần của giải pháp.
8. **Lời nghe như người nói**: trước khi gửi duyệt, đọc to và rà (hoặc dùng công cụ làm văn tự nhiên nếu có). Mỗi lượt phản ứng với lượt trước ("Ơ", "Chị đừng đùa"), có lý do đi kèm, người đối thoại hỏi đúng thứ khán giả sẽ hỏi; không xếp liền nhiều câu cụt, không câu chốt đối xứng kiểu "A không phải X, A là Y", không gạch dài.

## 3. Viết lời thoại
- **Ngắn, liền mạch, có logic**: câu sau tiếp ý câu trước; không cộc, không "Không A, không B, không C" kiểu gạch đầu dòng đọc thành tiếng.
- **Có cá tính nhân vật**: nói như người thật kể chuyện, có nhịp, có điểm nhấn, có tương tác với người/vật xung quanh. Lồng ý người dùng yêu cầu một cách tự nhiên.
- **Giới hạn theo công cụ**: tốc độ đọc tối đa của công cụ (thường khoảng 3–4 chữ/giây, lời cảm xúc chậm hơn) và độ dài clip quyết định số chữ mỗi cảnh (xem `tools/<tên>.md` mục 5). Vượt thì công cụ cắt cụt câu cuối hoặc nói líu. Tốc độ nhanh hơn làm ở hậu kỳ (`atempo`), đừng dặn công cụ "nói nhanh".
- Ví dụ giới hạn một công cụ (tại thời điểm tra): clip 6 s ≤ 18 chữ, 8 s ≤ 24, 10 s ≤ 30; đếm bằng máy sau mỗi lần sửa lời.
- **Nếu lời do giọng ngoài đọc** (clip câm + lồng tiếng): tính khoảng 2,5–3,5 chữ/giây ở tốc độ mặc định (đo với giọng tiếng Việt của edge-tts; giọng khác khác nhau); tạo thử bằng `scripts/tao_giong.py` (nó in chữ/giây từng đoạn) rồi chỉnh lời theo độ dài clip, không làm ngược lại.
- **Không dùng chữ số** trong lời đọc (viết thành chữ): công cụ đọc số dễ sai. Không ký hiệu lạ.
- **Giọng vùng miền**: chèn từ đặc trưng của vùng (xem `references/04-nhan-vat-tai-san.md` mục 2).
- **Mỗi câu đọc đúng một lần**, mỗi cảnh một khối lời rõ ràng.
- **Điều cấm**: giá, ngày giờ, số suất, cam kết kết quả, so sánh đối thủ, thông tin sản phẩm chưa được người dùng xác nhận. Quảng cáo không khẳng định sai sự thật.
- Người dùng đưa lời bằng giọng/ file âm thanh: phiên âm có thể sai chữ → chỉnh tay và hỏi lại số liệu.

## 4. Định dạng đưa người dùng duyệt (Cổng 2)
- **Kịch bản duyệt = chỉ LỜI THOẠI** (tên nhân vật + câu nói), không kèm dẫn truyện, mô tả hình, ghi chú máy quay lẫn vào. Lý do: người dùng chỉ cần quyết "nói gì"; lẫn mô tả khiến họ khó đọc và khó duyệt.
- Mô tả hình/bối cảnh/hành động nằm ở **bảng cảnh** (file riêng, bước 6).
- Kèm một dòng: tổng số chữ, thời lượng ước tính, hook là gì.

## 5. Theo nền tảng
| Nền tảng | Gợi ý |
|---|---|
| Video dọc ngắn (TikTok, Reels, Shorts) | Hook trong 3 giây; cú cắt/tình huống mới mỗi ~3–6 giây; kết gọn có CTA; 20–60 s (đến 90 s tùy nội dung) |
| Facebook/Zalo | Hiểu được cả khi tắt tiếng → phụ đề ngắn; chữ CTA rõ |
| YouTube/ngang | Mở bằng lời hứa; thân dài hơn; chương/đoạn rõ |
| Quảng cáo trả phí | Tuân thủ chính sách nền tảng; không cam kết gây hiểu lầm |

## 6. Đầu ra
`03-kich-ban.md` (lời thoại đã duyệt) và, nếu có biến thể hook, `03-kich-ban-bien-the.md`. Ghi trạng thái "chờ duyệt / đã duyệt" vào `tien-do.md`. Chỉ sang bước 6 khi người dùng duyệt lời (hoặc đã dặn "làm một mạch").
