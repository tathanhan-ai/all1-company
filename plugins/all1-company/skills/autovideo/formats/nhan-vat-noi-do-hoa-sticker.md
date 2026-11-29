# Nhân vật nói ~40 giây kèm đồ họa kiểu sticker (quảng cáo ngắn)

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc và nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán
Trạng thái: đã dùng thực tế với một công cụ video (clip nói) và Remotion cho đồ họa. Biến thể nhẹ hơn của `formats/nhan-vat-noi-truoc-camera.md`.

## 1. Dạng này là gì, khi nào dùng
Một nhân vật nói thẳng camera 35–45 giây, xen **đồ họa chữ dày kiểu sticker** (nhãn, dấu "đóng mộc", dải màu quét che chỗ cắt), nhạc tự soạn và SFX bám từ. Hợp: quảng cáo khóa học/dịch vụ/sản phẩm số trên mạng xã hội, nội dung nhanh, nhiều chữ nhấn.

## 2. Nhận biết khi xem video mẫu
Người nói gần như liên tục; đổi cảnh/nền mỗi 3–6 giây; chữ khóa tô nền, phông tròn dày, bảng màu tươi sáng; mép chuyển cảnh là dải màu quét; phụ đề một dòng, chữ đang nói đổi màu.

## 3. Cấu trúc và nhịp
- 35–45 s, 9–10 clip nói 4–8 s, mỗi clip ≤ khoảng 20 chữ.
- Hook trong 3 giây đầu (câu mở của người dùng giữ nguyên văn nếu họ đã đưa); thân 3–4 ý; kêu gọi cuối.
- Nhạc nhịp 100–115 BPM, có "drop" đúng điểm đổi cảnh chính; SFX bám từ/đồ họa, tối đa khoảng 1 cái mỗi 7 giây sau phần hook.
- Style khác video trước bằng **địa điểm, màu áo, ngôn ngữ đồ họa, thể loại nhạc**, không bằng ánh sáng đẹp.

## 4. Cách chia clip
Một clip = một ý = một khung đầu **tạo mới từ ảnh tham chiếu** (không nối khung cuối). Chạy **hai luồng song song** nếu người dùng có hai tài khoản/hồ sơ riêng của chính họ (giữ nhịp thưa, mỗi hồ sơ một tiến trình). Mỗi clip gửi **một bản**, không bản dự phòng hàng loạt: nếu đạt ngay thì tiết kiệm đáng kể.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: kiểm `tools/<công cụ>.md` mục 5; không hỗ trợ thì xem `references/12-long-giong-ngoai.md`.)
Bắt buộc: ảnh → video với tiếng nói tự sinh · clip 4–8 s · tham chiếu nhân vật.
Nên có: nhiều clip chạy song song · xuất 1080p.
Phần đồ họa không cần công cụ AI: Remotion (`remotion-kit/`).

## 6. Khung kịch bản
Lời chỉ gồm lời thoại; mỗi clip ≤ khoảng 20 chữ; số viết thành chữ; giọng vùng miền theo lựa chọn của người dùng; chạy qua bước làm lời tự nhiên (đọc to, bỏ câu cụt xếp liền). Câu hook xuất phát từ nỗi đau thật của khán giả.

## 7. Khung prompt
- **Ảnh khung đầu (0 chi phí hoặc rẻ)**: 4 ứng viên/cảnh, xem tờ, chọn tay: mặt rõ, dấu nhận dạng thấy được, tránh ảnh cười hở răng nếu có bản khác; đồ họa sẽ chèn sau nên **chừa chỗ**, né tay và mặt (đo trên ảnh chọn).
- **Clip**: chỉ có khung hình, cử chỉ, câu thoại trong ngoặc kép, "She says ONLY this", "each phrase said exactly once", cấm chữ/phụ đề, "No music". **Không viết gì về giọng** (xem `references/07-viet-prompt.md` mục 5).

## 8. Rủi ro đã gặp và cách tránh
- ASR nghe sai từ riêng (Zoom → "dùm", capcut → "các cất"): chỉ dùng ASR để dò mốc và lời thừa.
- Công cụ phân tích giọng bằng AI luôn cho cùng một vùng miền dù người nghe thấy khác: không dùng làm bằng chứng; người dùng nghe tai quyết, khoảng 1/5 clip có thể lệch giọng dù prompt sạch → để dành ngân sách làm lại 1–2 clip.
- Sửa không tốn chi phí trước: cắt đoạn lặp/thừa bằng `drop`/`cut` trong file spec dựng (thử bằng ffmpeg `atrim`, kiểm bằng rà lặp); cắt giữa âm tiết làm mất chữ nên thử vài điểm.
- Sửa HTML/TSX bằng thay chuỗi dùng regex tham lam làm hỏng thẻ đóng: sửa tay từng chỗ.
- Đổi lời một clip thì cập nhật chỉ số từ trong lớp chữ và bộ trộn âm.

## 9. Hậu kỳ
1. Master: `scripts/dung_clip.py` (tốc độ 1,0–1,1×, cân tiếng từng clip, **không chỉnh cao độ**).
2. Mốc từ theo **chỉ số từ** của lời (`scripts/moc_tu.py`), không theo giây cứng.
3. Nhạc tự soạn (`scripts/soan_nhac.py`, drop đúng điểm đổi cảnh), SFX (`scripts/soan_sfx.py` hoặc thư viện có giấy phép của người dùng).
4. Đồ họa Remotion (`remotion-kit/`): bảng màu tươi (kem/mực/san hô/vàng/bạc hà), phông tròn dày có dấu tiếng Việt, hiệu ứng lò xo, dấu đóng mộc, dải quét 4 màu che chỗ cắt (mỗi dải khoảng 0,36 s, so le 0,05 s). Phụ đề một dòng, chữ đang nói tô màu, từ khóa nền màu. Render chuỗi PNG alpha.
5. Ghép cuối `scripts/ghep_cuoi.py` (nhạc dưới giọng khoảng 11 dB, loudnorm), bản nhẹ 720p để gửi xem nhanh.
6. Rà lặp trước khi giao (nghe chậm 0,5× hoặc `scripts/kiem_tieng.py`) và so đồng bộ chữ–hình.

## 10. Dự toán thô
9–10 clip × 4–8 s; ảnh 9–10 cảnh × 4 ứng viên; thời gian từ lệnh đến giao khoảng 2 giờ nếu công cụ sẵn và đạt gần hết ngay. Chi phí tuỳ công cụ; luôn cộng 20% dự phòng.
