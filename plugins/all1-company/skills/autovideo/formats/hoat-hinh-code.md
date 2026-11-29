# Hoạt hình / người que / đồ họa dựng bằng code (Remotion)

## 1. Dạng này là gì, khi nào dùng
Video không cần cảnh người thật do AI tạo: giải thích khái niệm, mẹo, bản tin, "cách làm từng bước", quảng cáo hoạt hình/người que, ráp clip quay màn hình, đồ họa thương hiệu cho khách nghiêm túc (giáo dục, tài chính, y tế). Dựng bằng code nên **gần như không tốn chi phí công cụ ảnh/video AI**, kết quả ổn định, dễ lặp lại và sửa.
Khi nào chọn thay vì video AI: ngân sách hạn chế; cần kết quả chính xác (chữ, số liệu, sơ đồ, giao diện phần mềm); nội dung giải thích hơn là cảm xúc; người dùng không muốn nhân vật người thật.

## 2. Nhận biết khi xem video mẫu
Nhân vật hoạt hình/người que hoặc không nhân vật; chữ lớn là trung tâm; chuyển động phẳng (2D); cảnh thay theo từng câu nói; icon, sơ đồ, thẻ chữ; thường có giọng đọc ngoài hình + phụ đề.

## 3. Cấu trúc và nhịp
Năm định dạng đã có sẵn trong `remotion-kit` (mô tả chi tiết ở `remotion-kit/references/formats.md`):
| Định dạng | Hợp với |
|---|---|
| Explainer cast: hook → các điểm (point) → CTA, nhân vật cartoon + chip + phụ đề | mẹo, bản tin, cách làm, giải thích |
| Người que theo cảnh: mỗi câu thoại là một cảnh diễn minh họa | quảng cáo nêu vấn đề → giải pháp |
| Ráp footage: clip quay màn hình/demo + zoom, vòng highlight, chữ bật theo giọng | demo phần mềm/sản phẩm |
| Đồ họa thương hiệu: icon vẽ SVG, màu thương hiệu, listicle "N lý do" | khách nghiêm túc |
| Montage ffmpeg (không Remotion) | ghép clip/ảnh có sẵn + nhạc |
Nhịp mặc định: hook ngay frame đầu (không tấm bìa riêng), đổi cảnh theo câu nói, nhân vật luôn có chuyển động (đứng im nhìn "chết").

## 4. Cách chia cảnh
Một cảnh = một ý/câu thoại. Timeline tự co giãn theo độ dài giọng đọc thật (`buildTimeline`). Có thể trộn: đoạn có footage dùng footage, đoạn không có dùng nhân vật.

## 5. Khả năng cần có ở công cụ
- [ ] Công cụ AI ảnh/video: **không bắt buộc**. Có thể thêm ảnh AI làm nền/minh họa nếu người dùng muốn.
- [x] Giọng đọc: dịch vụ giọng (TTS) hoặc người dùng tự thu; xem `remotion-kit/references/voice-audio.md`.
- [x] Node.js, Python, ffmpeg (chạy `scripts/kiem_moi_truong.py`).

## 6. Khung kịch bản
Hook một câu gây tò mò hoặc nêu nỗi đau → 3–6 điểm ngắn (mỗi điểm một ý, một hình) → CTA. Mỗi cảnh một ý; tránh tường chữ. Quy tắc viết: `remotion-kit/references/script-rules.md`.

## 7. Khung "prompt"
Không có prompt ảnh/video. Thay vào đó điền dữ liệu: danh sách cảnh (`script.tsx`) và lời đọc (`SEGMENTS`); màu thương hiệu, logo (PNG của người dùng), nhạc nếu có. Chọn nhân vật và cảm xúc theo `remotion-kit/references/cast.md`.

## 8. Rủi ro và cách tránh
- Chỉ có chữ không nhân vật: người xem thấy khô → thêm nhân vật/icon/chuyển động.
- Nhân vật hoạt hình tự vẽ từ đầu: xấu, tốn thời gian → dùng bộ nhân vật có sẵn.
- Chữ tràn khung: giảm cỡ chữ theo độ dài dòng.
- Giọng đọc tiếng Việt đọc sai từ tiếng Anh/viết tắt: phiên âm trước (`remotion-kit/references/voice-audio.md`).
- Nhạc: chọn nhạc bản quyền hợp lệ hoặc tự soạn.

## 9. Hậu kỳ
Render ra mp4 bằng Remotion; chuẩn âm; kiểm bằng `scripts/kiem_ban_giao.py`. Nếu ghép thêm clip AI, xem `references/09-dung-hau-ky.md`.

## 10. Dự toán thô
Chi phí công cụ AI: gần 0 (chỉ giọng đọc nếu dùng dịch vụ trả phí). Thời gian: một video 30–60 s thường vài chục phút đến vài giờ tùy số cảnh mới phải dựng tay. Cảnh mới = thêm một component; nên tái dùng mẫu cảnh có sẵn.
