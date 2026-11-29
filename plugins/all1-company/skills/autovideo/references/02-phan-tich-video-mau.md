# Bước 2: Phân tích video mẫu

Mục tiêu: hiểu video mẫu **làm bằng cách nào** để làm lại cấu trúc/nhịp/kiểu cảnh cho nội dung mới (không sao chép mặt, logo, lời thoại, nhạc). Bước này không tốn chi phí công cụ AI.

Mục lục: 1 Cách xem · 2 Số đo bằng máy · 3 Báo cáo 8 tiêu chí · 4 Chi tiết từng cảnh · 5 Khả thi với công cụ AI · 6 Báo cho người dùng · 7 File đầu ra

## 1. Cách xem video
Dùng cách mạnh nhất đang có, theo thứ tự:
1. **Gemini API: TỰ CHẠY NGAY khi nhận video mẫu**, không chờ người dùng nhắc: `python "<thư mục skill>/scripts/xem_video_gemini.py" mau.mp4 --tieu-chi -o gemini.md` cho 8 tiêu chí + bảng từng cảnh + lời thoại có mốc giây. Đây là nguồn chính để làm theo mẫu.
   - Có khóa `GEMINI_API_KEY`: chạy luôn, chỉ báo một dòng "Đang cho Gemini xem mẫu (video tải lên Google rồi tự xóa)". Chỉ bỏ qua khi người dùng đã dặn không gửi video lên dịch vụ ngoài.
   - Chưa có khóa: báo ngay, chỉ cách lấy (`CAI-DAT.md` mục 4, miễn phí, 2 phút), vẫn làm cách 2 trong lúc chờ; có khóa thì chạy bổ sung.
   - Quá tải / hết lượt: chờ rồi chạy lại; vẫn không được thì dựa vào cách 2 và ghi rõ trong báo cáo.
   Cách khác: **công cụ xem video đa phương thức** (hiểu cả hình và tiếng): ví dụ mô hình có khả năng xem video, hoặc skill/MCP xem video. Chú ý video có thể bị gửi lên dịch vụ ngoài: nếu mẫu không công khai hoặc người dùng không muốn, hỏi trước.
2. **Tự đo + xem khung** (luôn làm, kể cả khi có cách 1 để đối chiếu): tờ khung hình, ghi phụ đề tự động (whisper), phát hiện cú cắt.
Ghi rõ trong báo cáo điều nào do công cụ xem video quan sát, điều nào máy đo, điều nào suy đoán.

## 2. Số đo bằng máy (không cảm tính)
Dùng `scripts/` (xem `scripts/README.md`):
- `to_khung.py`: tờ khung hình toàn video (khoảng 1 khung/1,5–3 giây) để nhìn nhịp, cỡ cảnh, chữ.
- `cat_shot.py`: số cú cắt, độ dài trung bình một cảnh, mốc từng cảnh. Thử thêm ngưỡng thấp nếu mẫu dùng chuyển cảnh mờ.
- `moc_tu.py`: chép lời + mốc từng từ + tốc độ nói (từ/giây), khoảng lặng.
- `do_mau.py`: sáng, bão hòa, tông màu chủ đạo.
- Số đo cần có: số cú cắt · độ dài cảnh trung bình · tỉ lệ cỡ cảnh (toàn/trung/cận/chi tiết) · tỉ lệ cảnh có mặt người · số cảnh có chuyển động camera · độ dài hook (đến cú cắt đầu tiên) · có/không phụ đề · âm lượng và nhịp nhạc (BPM nếu đo được).

## 3. Báo cáo PHẦN I: 8 tiêu chí (trả lời cụ thể, không chung chung)
Đóng vai chuyên gia phân tích video quảng cáo/nội dung. Mỗi mục dựa trên điều quan sát được.

| # | Tiêu chí | Cần trả lời |
|---|---|---|
| 1 | Lĩnh vực / ngành hàng | gia dụng, thời trang, mỹ phẩm, ăn uống, giáo dục, giải trí, nội dung cảm xúc… |
| 2 | Chủ đề / sản phẩm cụ thể | tên sản phẩm hoặc chủ đề chính xuất hiện |
| 3 | Mục tiêu video | bán hàng, thương hiệu, truyền cảm hứng, giáo dục, giải trí (kèm vì sao) |
| 4 | Khán giả | suy từ giọng điệu, hình ảnh, ngôn từ |
| 5 | Số cảnh | đếm chính xác, liệt kê mốc từng cảnh |
| 6 | Thời lượng | tổng và trung bình mỗi cảnh |
| 7 | Phong cách hình ảnh | màu, ánh sáng, góc quay, tốc độ chuyển cảnh, tạo bằng gì (quay thật / AI / hoạt hình / đồ họa) |
| 8 | Phong cách nhân vật | người thật, nhân vật AI, hoạt hình, MC, hay chỉ giọng đọc; ai, phong thái, trang phục, cách nói |

Sau bảng: **bảng tóm tắt "template sản xuất"**: lặp lại 8 mục thành dạng điền chỗ trống để làm video cùng dạng (ví dụ "Số cảnh: ~12, mỗi cảnh 2–4 s; Phong cách: …").

## 4. PHẦN II: chi tiết để làm lại từng cảnh
Chỉ điền khi cần làm theo mẫu sát; mục nào không áp dụng thì bỏ.
1. **Thông tin video**: độ dài, khổ, fps, có tiếng không, tạo bằng gì.
2. **Lời thoại và giọng**: giọng (vùng miền, giới tính, cảm xúc), tốc độ, ngắt nghỉ; chép lời theo mốc `[mm:ss – mm:ss]`.
3. **Cấu trúc kịch bản**: hook (3 giây đầu: câu hỏi, đảo định kiến, số liệu, hình lạ…), thân (mỗi ý bao lâu), kết/CTA.
4. **Từng cảnh** (một dòng mỗi cú cắt): mốc · cỡ cảnh/góc · chuyển động camera · hành động · trang phục · bối cảnh và ánh sáng · lời nói · có mặt hay không.
5. **Chữ và đồ họa**: phụ đề (kiểu), chữ chồng hình (nội dung, font, màu, vị trí, hiệu ứng), thẻ/icon, màn kết.
6. **Âm thanh và nhịp**: nhạc (thể loại, BPM, to bao nhiêu so với giọng), SFX, nhịp cắt, kiểu chuyển cảnh, tốc độ phát.
7. **Đánh giá**: điểm giữ chân người xem, điểm yếu, dấu hiệu video do AI tạo (môi, ngón tay, chữ vô nghĩa, nhân bản).
8. **Bộ style đề xuất**: bảng màu, font, kiểu phụ đề/thẻ chữ, chuyển cảnh, biên độ zoom, chất âm thanh, nhạc.

### Danh sách cảnh dạng máy đọc (`danh-sach-canh.json`)
Làm đầu vào cho kịch bản mới và prompt từng cảnh:
```json
{
  "video": "mau.mp4", "duration": 74.3, "aspect": "9:16",
  "shots": [
    {"t0": 0.0, "t1": 2.0, "size": "MCU", "angle": "eye-level", "camera": "dolly-in",
     "face": true, "action": "...", "outfit": "...", "set": "...", "light": "...",
     "speech": "...", "text_on_screen": null, "sfx": ["whoosh"]}
  ],
  "audio": {"music": "...", "bpm": 110, "voice": "..."},
  "style": {"palette": ["#..."], "font": "...", "captions": false, "transitions": ["whip-pan"]}
}
```

## 5. Đánh giá khả thi với công cụ AI (mức tham khảo; kiểm lại bằng thử 1 cảnh)
| Loại cảnh | Mức | Ghi chú |
|---|---|---|
| Nhân vật nói thẳng camera, trung cận | Cao | Ép khung trung cận trong prompt, nền quá trắng làm nhân vật nhỏ |
| Cảnh phụ: tay, vật, sản phẩm, không mặt | Cao | Dễ làm, ít rủi ro nhận dạng |
| Đi qua cửa/vòm đổi phòng, đổi bối cảnh trong một cú máy | Vừa–cao | Mô tả theo trình tự trong MỘT cú máy; có vật che làm màn |
| Toàn thân xa | Vừa–thấp | Mặt nhỏ, dễ trôi mặt, chân tay méo |
| Hai người cùng khung | Thấp–vừa | Camera cố định; ghi rõ "cùng khuôn mặt/dáng/trang phục" cho từng người |
| Đi tới camera, quay lưng, catwalk, chuyển động nhanh | Hay lỗi | Thử ảnh khung đầu khác |
| Đồ vật cơ khí (mở vung, trượt nồi) | Vừa | Cuối clip đồ dễ biến mất/dịch chuyển: cắt theo khung |
| Chữ / số / logo trong cảnh | Không dùng | Công cụ in chữ vô nghĩa; vẽ ở hậu kỳ |
| Nước, lửa, trẻ em, người nổi tiếng, trang phục hở | Hay bị chặn | Đổi hướng hợp lệ (xem hồ sơ công cụ) |
| Bản tin / phát thanh viên | Một số công cụ chặn | Đổi bối cảnh và lời |
| Đổi trang phục ngay giữa bước chân | Thấp | Dùng cắt + chuyển cảnh che ở hậu kỳ |
| Sao chép chính xác một điệu nhảy/chuyển động | Cần công cụ có tham chiếu chuyển động | Xem `formats/chep-chuyen-dong.md` |

## 6. Báo cho người dùng (Cổng 1) — ngắn
1. 8 tiêu chí tóm tắt (1 dòng mỗi mục).
2. Thuộc dạng nào (xem `references/03-chon-dang-video.md`) hay lai.
3. Cảnh nào AI làm tốt/vừa/khó; phần nào thay bằng Remotion.
4. Ước tính thô số clip và chi phí.
5. Câu còn thiếu từ phiếu đầu vào.
Chờ người dùng chốt hướng.

## 7. File đầu ra
`01-phan-tich.md` (báo cáo) và `danh-sach-canh.json` trong thư mục dự án.
