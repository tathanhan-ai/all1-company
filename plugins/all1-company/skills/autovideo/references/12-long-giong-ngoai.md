# Giọng đọc ngoài công cụ video (lồng tiếng, đổi giọng, giọng của chính người dùng)

Khi nào cần: (1) công cụ video không đọc hoặc khớp môi được ngôn ngữ của bạn; (2) muốn **giọng thống nhất** cả video; (3) muốn giọng vùng miền cụ thể mà công cụ không cho; (4) người dùng muốn **giọng của chính họ**. Mặc định vẫn là giọng do công cụ video tự sinh; chỉ dùng lồng tiếng khi có lý do trên và người dùng đồng ý.

Mục lục: 1 Bốn cách · 2 Quy trình lồng · 3 Căn khớp mốc · 4 Chất lượng · 5 Chi phí và quyền · 6 Lỗi hay gặp

## 1. Bốn cách (từ rẻ đến sát giọng thật)
| Cách | Là gì | Ưu | Nhược |
|---|---|---|---|
| **TTS miễn phí** (`scripts/tao_giong.py`) | Máy đọc lời, nhiều giọng sẵn | Miễn phí, nhanh, tự động | Giọng "máy"; tiếng Việt chỉ có hai giọng (nữ, nam), không chọn được vùng miền |
| **TTS dịch vụ trả phí** (ví dụ ElevenLabs và tương tự) | Giọng thư viện hoặc clone | Chất lượng cao, đúng vùng miền | Tốn hạn mức theo ký tự |
| **Đổi giọng (Speech-to-Speech)** | Lấy clip có giọng công cụ, đổi sang giọng khác | Giữ ngữ điệu và nhịp của clip | Còn **lai giọng gốc** (người nghe nhận ra); phát âm sai cứng đầu một số từ |
| **Giọng clone của chính người dùng** | Clone từ mẫu giọng của họ | Giọng thật của họ | Cần **sự đồng ý của chính chủ giọng**, thường cần gói trả phí; người dùng tự đăng ký |
Giọng của người khác chỉ dùng khi họ cho phép. Cần giọng vùng miền cụ thể (ví dụ miền Nam) hoặc giọng trẻ em: dùng dịch vụ giọng trả phí có thư viện giọng theo vùng, và kiểm thư viện có đúng giọng đó không trước khi hứa với người dùng.

## 2. Quy trình lồng (làm từng bước, thử nhỏ trước)
1. Clip hình làm như thường (hoặc clip câm). Lời từng câu **ngắn**, một câu một đoạn.
2. **Ước chi phí trước** (nhiều dịch vụ có chế độ ước tính theo ký tự) và kiểm hạn mức còn lại.
3. Tạo giọng từng câu (một bản mỗi câu).
4. **Căn khớp mốc**: lấy mốc từng từ của clip gốc (`scripts/moc_tu.py`), chỉnh tốc độ giọng mới cho vừa khoảng nói (tốc độ của dịch vụ + `atempo`, khoảng ±12–15%), đặt đúng thời điểm.
5. Tắt giọng gốc của công cụ video, ghép từng đoạn, trộn nền/SFX (`scripts/ghep_cuoi.py --giong`).
6. Kiểm: chép lời bản cuối bằng ASR để bắt sai từ; xem khớp miệng; nhờ người dùng nghe.
Làm thử trên một đoạn 15–20 giây trước khi làm cả video.

## 3. Căn khớp mốc: giới hạn thực tế
Khớp hoàn hảo không có; lệch nhẹ (khoảng 30–90 ms đầu từ) là chấp nhận được nếu làm tỉ mỉ từng đoạn ngắn. Ưu tiên cảnh không cận miệng, cảnh xa, cảnh tay/vật. Không kéo giãn quá ±15% (nghe mất tự nhiên).

## 4. Chất lượng giọng
- Không chỉnh cao độ hậu kỳ trừ khi người dùng muốn (hạ cao độ làm giọng nghe "như giọng máy"). Muốn giọng cao/to hơn: nâng cao độ giữ formant (độ dài không đổi nên miệng vẫn khớp), cộng EQ nhẹ; nghe thử nhiều mức.
- Phát âm sai cứng đầu một từ: cắt đúng từ đó từ một lần đọc khác ghép vào, cắt ở chỗ năng lượng thấp.
- Cache chép lời theo **tên file**: xóa cache khi đổi nội dung cùng tên.
- Không đặt `loudnorm` trong chuỗi nối khi cần khớp hình (trễ khoảng 0,4 s).

## 5. Chi phí và quyền
- Hạn mức dịch vụ giọng hết giữa chừng: **dừng và báo**, người dùng nạp hoặc cung cấp tài khoản khác; không tự mua gói, không tự tạo tài khoản.
- Không đăng nhập thêm tài khoản/đồng ý OAuth thay người dùng.
- Thông tin giọng (mã giọng, khóa) là của người dùng: không ghi vào file chia sẻ.

## 6. Lỗi hay gặp
| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Giọng nghe lai giọng gốc | Dùng đổi giọng (Speech-to-Speech) | Chuyển sang TTS từng câu + căn khớp |
| Hết hạn mức giữa chừng | Ước chi phí thiếu | Ước trước; chia đoạn; báo người dùng |
| Lệch miệng dần về cuối | Không căn từng đoạn | Căn từng đoạn ngắn theo mốc từ |
| Câu cuối bị cụt | `-t` theo độ dài hình cắt đuôi | `atrim` theo độ dài hình, kiểm cuối câu |
| Một từ đọc sai mãi | Dịch vụ phát âm cố định | Ghép từ từ lần đọc khác |
