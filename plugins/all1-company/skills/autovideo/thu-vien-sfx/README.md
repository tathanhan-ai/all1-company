# Thư viện hiệu ứng âm thanh (SFX) kèm theo Autovideo

86 file mp3 ngắn (khoảng 5 MB), chia 9 nhóm theo việc dùng. Nguồn: [Mixkit Sound Effects](https://mixkit.co/free-sound-effects/). Dùng để agent chọn nhanh SFX cho video thay vì tự tổng hợp mọi thứ.

## Giấy phép: đọc trước khi dùng thương mại
- Các file này là bản **mp3 xem trước** lấy từ Mixkit. Theo thông tin công khai trên trang Mixkit, SFX miễn phí của họ dùng được cho dự án thương mại và không bắt buộc ghi nguồn, nhưng **không được bán lại file nguyên bản**.
- Người đóng gói Autovideo chưa đọc được nguyên văn "Sound Effects Free License" trên trang chính thức, và chưa xác minh điều khoản Content ID cho video chạy quảng cáo. Họ đưa thư viện vào gói như một tiện ích và tự chịu trách nhiệm về lựa chọn đó.
- **Bạn tự đọc giấy phép** tại [mixkit.co/license](https://mixkit.co/license/) trước khi chạy quảng cáo có tiền hoặc chia sẻ lại thư viện cho người khác. Không muốn dùng thì xóa cả thư mục `thu-vien-sfx/`: skill vẫn chạy, `scripts/soan_sfx.py` vẫn tự tổng hợp được các hiệu ứng.
- Mỗi file có mã Mixkit trong tên và trong `MUC-LUC.csv` để bạn đối chiếu nguồn.

## Cách dùng nhanh
1. **Tìm** bằng script: `python "<thư mục skill>/scripts/tim_sfx.py" --nhom hook --toi-da 1.5` (xem `scripts/README.md`).
2. **Đặt** vào dòng thời gian SFX (`sfx.json`) bằng mã Mixkit hoặc đường dẫn trong thư viện:
   ```json
   [{"t": 0.3, "id": 1489, "g": 0.5},
    {"t": 2.0, "file": "05-giao-dien/<tên-file>.mp3", "g": 0.4}]
   ```
3. **Ghép** thành một file WAV bằng `scripts/soan_sfx.py sfx.json -o sfx.wav`, rồi đưa vào `scripts/ghep_cuoi.py --sfx sfx.wav`.
Có thể trộn hiệu ứng tự tổng hợp (`"f": "boom"`...) và file thư viện trong cùng một `sfx.json`.

## Cấu trúc
| Thư mục | Dùng khi | Số file |
|---|---|---|
| `01-chuyen-canh` | cắt cảnh, chữ bay vào (whoosh, swoosh, whip, zoom, slide) | 12 |
| `02-nhan-manh` | tiêu đề, con số, chốt ý (impact, hit, boom, thud) | 10 |
| `03-dan-len` | dồn trước một cú nhấn (swell, countdown) | 8 |
| `04-hook-choi-tai` | 1–2 giây đầu video (glitch, alarm, siren, laser, static, tones, horror, sci-fi) | 12 |
| `05-giao-dien` | hiện chữ, bấm nút, thông báo (click, pop, ding, notification, bleep, tap) | 12 |
| `06-go-phim-may-anh` | cảnh gõ phím, chụp ảnh | 6 |
| `07-dung-sai` | so sánh đúng/sai, bắt lỗi | 6 |
| `08-vui-meme` | tình huống hài (funny, cartoon, record-scratch, rewind, game-over, cheer, wow) | 12 |
| `09-tich-cuc-tuy-chon` | quảng cáo (sparkle, magic, chimes, win, coin) | 8 |

Tên file: `<số nhóm>_<mã Mixkit>_<tên>.mp3`. Clip ngắn: từ 0,05 s đến 6,5 s.

## Mục lục
- `MUC-LUC.csv` (mở bằng Excel): tên, thể loại, mã Mixkit, độ dài, peak/RMS (dB), trọng tâm phổ (Hz), % năng lượng trên 2 kHz, cột `cao_do`:
  - `CAO`: trọng tâm phổ từ 3000 Hz trở lên (chói, hợp làm hook)
  - `vua`: 1500–3000 Hz
  - `tram`: dưới 1500 Hz
- `_tai_ve.csv`: link nguồn của từng file.

## Cách dùng hiệu quả (quy tắc khởi điểm, đo hiệu quả rồi chỉnh)
1. Video mở đầu hoàn toàn im lặng nghe "kì kì": chỉ vài SFX nhỏ cũng khác hẳn.
2. Hook quảng cáo/giải thích: 1–2 SFX **chói, tần số cao** (nhóm `04-hook-choi-tai`, `cao_do = CAO`) ở 1–2 giây đầu để người xem dừng lại.
3. Sau đó **xen kẽ tinh tế, không spam**: khoảng 7 giây tối đa một SFX căng thẳng; SFX phụ bám nhịp cắt, hợp lý là được, không cần giống âm thật. Con số 7 giây là kinh nghiệm cá nhân, không có nguồn.
4. Phim kịch tính (không phải quảng cáo): tự tổng hợp kiểu phim (nền trầm, tim đập, hít thở, boom siêu trầm; `scripts/soan_sfx.py`) thay vì âm "ting/sparkle" sẵn có; nhóm `09-tich-cuc-tuy-chon` chỉ dành cho quảng cáo.

## Lưu ý kỹ thuật
- Một số file có đỉnh vượt 0 dBFS sau khi giải mã. `soan_sfx.py` tự chuẩn hóa đỉnh theo hệ số `g` (g = 1,0 ứng với đỉnh khoảng -9 dBFS; hạ g xuống 0,4–0,6 cho SFX dịu khi trộn với giọng).
- Trong nhóm hook, các file đo cao nhất: 2595 "Small electric glitch", 900 "Sci fi click", 1670 "Short laser gun shot", 1033 "Glitch roar". Nghe thử trước khi chốt: vài file là âm giao diện chứ không căng thẳng.
- Muốn thêm file của riêng bạn: tạo thư mục `~/.autovideo/thu-vien-sfx/` có cùng cấu trúc `MUC-LUC.csv`; `scripts/tim_sfx.py` và `scripts/soan_sfx.py` tìm thư viện của bạn trước (xem `references/11-tuy-chinh.md`).
