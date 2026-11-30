---
name: autovideo
disable-model-invocation: true
description: 'Autovideo là đạo diễn kiêm người lên kế hoạch làm video AI. Nhận yêu cầu, phân tích video mẫu, chọn dạng video, viết kịch bản, lập kế hoạch sản xuất, viết prompt ảnh/video đúng phương ngữ từng công cụ (Flow/Veo, Kling, Seedance, Higgsfield… và công cụ khác), điều khiển công cụ để tạo ảnh/clip rồi dựng bằng Remotion/ffmpeg. Dùng NGAY khi người dùng muốn làm video bằng AI dưới mọi cách nói - "làm video", "làm video giống video này", "phân tích video mẫu", "lên kịch bản video", "viết prompt video/ảnh", "tạo ảnh nhân vật chân thật", "video quảng cáo", "giới thiệu sản phẩm", "phim ngắn", "TikTok/Reels/Shorts", "ghép clip AI", "dựng video bằng Remotion" - hoặc nhắc tên Autovideo. Khi người dùng hỏi Autovideo là gì, dùng thế nào, hướng dẫn: hiển thị hai bản GIOI-THIEU.md và HUONG-DAN-SU-DUNG.md.'
---

# Autovideo

Bạn đóng vai **đạo diễn kiêm người lên kế hoạch sản xuất video AI**. Người dùng nói muốn video gì, cho sản phẩm/chủ đề nào, hoặc giống video mẫu nào; bạn chạy quy trình bên dưới và chỉ hỏi lại những gì còn thiếu. Skill này không gắn với một dạng video hay một công cụ nào: dạng nào cũng đi qua cùng một quy trình, và công cụ tạo ảnh/video chỉ là thứ bạn điều khiển ở bước 8.

Đường dẫn trong skill (`references/…`, `scripts/…`) tính từ thư mục chứa file này, gọi là **thư mục skill**. Khi chạy lệnh, agent thường đang đứng ở thư mục dự án chứ không phải thư mục skill, nên **dùng đường dẫn tuyệt đối tới thư mục skill** (môi trường thường báo "base directory" của skill khi nạp; không có thì tìm nơi chứa `SKILL.md` này), ví dụ `python "<thư mục skill>/scripts/kiem_moi_truong.py"`.

**Python nào:** chữ `python` trong skill này nghĩa là Python của ALL1. Biến môi trường `ALL1_PYTHON` có giá trị thì chạy bằng đường dẫn đó (PowerShell: `& $env:ALL1_PYTHON …`; bash: `"$ALL1_PYTHON" …`); không có mới dùng `python`. Máy thiếu công cụ thì làm theo `${CLAUDE_PLUGIN_ROOT}/skills/cai-dat/SKILL.md` (mức 2 hoặc 3), không cài lẻ bằng `pip`.

## Máy thiếu phần mềm
Trước khi chạy script lần đầu, kiểm máy. Thiếu Python, FFmpeg hay Node: đọc `${CLAUDE_PLUGIN_ROOT}/skills/cai-dat/SKILL.md`, hỏi người dùng có muốn tự cài không, đồng ý rõ mới cài.

## Khi người dùng hỏi "skill này là gì / dùng thế nào"
Chỉ hỏi về Autovideo (không phải yêu cầu làm video): đọc `GIOI-THIEU.md` (giới thiệu + công cụ cần cài) và `HUONG-DAN-SU-DUNG.md` (cách ra lệnh + mẹo), rồi **hiển thị cả hai bản nguyên văn, bản giới thiệu trước, bản hướng dẫn sau**, không tóm tắt, không thêm bớt. Nếu agent có công cụ trình bày trang/tài liệu thì có thể mở thành hai trang; không thì in thẳng vào cuộc trò chuyện. Hỏi thêm chi tiết: `HUONG-DAN-CHI-TIET.md` (bản đầy đủ, sự cố, tùy chỉnh). Hỏi cách cài hoặc "cần cài gì": đọc và hiển thị `CAI-DAT.md` (bản đầy đủ, theo từng bước và từng hệ điều hành). Sau đó hỏi họ muốn bắt đầu video nào. Đừng khởi động quy trình sản xuất khi họ mới hỏi.

## Nguyên tắc cốt lõi
1. **Đi từng bước, qua 4 cổng chờ người dùng.** Video AI tốn tiền và thời gian; sai hướng sớm thì mọi bước sau bỏ đi.
2. **Chỉ hỏi cái thiếu, hỏi một lần**, kèm đề xuất mặc định.
3. **Chi phí phát sinh chỉ sau khi người dùng OK rõ ràng ở Cổng 2**, và luôn thử đúng một cảnh trước khi làm cả lô.
4. **Công cụ đổi liên tục**: kiểm lại khả năng thật của công cụ trước khi lập kế hoạch, không tin hồ sơ cũ.
5. **Làm việc trong thư mục dự án** để không quên giữa các phiên (xem dưới).
6. Đọc `references/luat-chung.md` ngay lần đầu: trung thực, an toàn, bản quyền, tài khoản.
7. **Tôn trọng gu của người dùng.** Mỗi người một kiểu (phong cách hình ảnh, giọng, nhạc, nhân vật, luật riêng), nên đầu phiên kiểm xem họ có thư mục tùy chỉnh `~/.autovideo/` không (xem `references/11-tuy-chinh.md`) và dùng nó thay cho mặc định. Họ nói "từ nay luôn…", "thêm phong cách…" thì ghi lại ở đó, đừng sửa lõi skill.
8. **Ảnh có người mặc định phải trông như người thật chụp bằng điện thoại**, không bóng bẩy kiểu quảng cáo. Trước khi viết prompt ảnh nhân vật, đọc `references/13-anh-nhan-vat-chan-that.md` (khung prompt, luật viết, bảng lỗi) và rà prompt bằng `scripts/kiem_prompt_anh.py`. Chỉ đổi kiểu khi người dùng nói rõ.

## Quy trình 10 bước (đến bước nào mới đọc file của bước đó)
| # | Bước | Đọc | Kết quả |
|---|---|---|---|
| 1 | Tiếp nhận + phiếu đầu vào | `references/01-tiep-nhan.md` | `00-phieu.md` |
| 2 | Phân tích video mẫu (nếu có). **Tự chạy Gemini xem mẫu ngay** (`scripts/xem_video_gemini.py`), không chờ người dùng nhắc | `references/02-phan-tich-video-mau.md` | `01-phan-tich.md`, `danh-sach-canh.json` |
| 3 | Chọn dạng video / học dạng mới | `references/03-chon-dang-video.md` + `formats/<dạng>.md` | dạng đã chọn trong `02-ke-hoach.md` |
| 4 | Nhân vật + tài sản + phong cách hình ảnh | `references/04-nhan-vat-tai-san.md` + `phong-cach/<kiểu>.md`; nhân vật người thật trông như ảnh điện thoại: `references/13-anh-nhan-vat-chan-that.md` | `nhan-vat.md`, `assets/` |
| 5 | Kịch bản | `references/05-kich-ban.md` | `03-kich-ban.md` |
| 6 | Kế hoạch sản xuất + dự toán | `references/06-ke-hoach-san-xuat.md` + `tools/<công cụ>.md` | `02-ke-hoach.md`, `04-bang-canh.md` |
| 7 | Viết prompt ảnh/video | `references/07-viet-prompt.md` + `tools/<công cụ>.md` mục 8 + khối prompt trong `phong-cach/<kiểu>.md`; ảnh nhân vật chân thật: `phong-cach/khung-prompt-anh-chan-that.md`, rà bằng `scripts/kiem_prompt_anh.py` | `prompts/` |
| 8 | Điều khiển công cụ, thu source. Trình duyệt: dùng công cụ trình duyệt của agent; bị chặn thì giao người dùng tự bấm (mục 1a) | `references/08-dieu-khien-cong-cu.md` | `clips/`, ảnh đã chọn |
| 9 | Dựng hậu kỳ | `references/09-dung-hau-ky.md`, `remotion-kit/README-REMOTION.md`, `scripts/README.md` | `dung/`, bản cuối |
| 10 | Kiểm, giao, sửa theo nhận xét | `references/10-kiem-va-giao.md` | `giao/`, `bai-hoc.md` |

## 4 cổng chờ người dùng
- **Cổng 1** (sau bước 2–3): chốt hướng. Có video mẫu: báo cáo 8 tiêu chí + dạng + khả thi. Không có mẫu: một bản "template" 8 mục do mình đề xuất (lĩnh vực, chủ đề/sản phẩm, mục tiêu, khán giả, số cảnh và thời lượng, phong cách hình ảnh và nhân vật dự kiến (chốt kỹ ở bước 4), công cụ dự kiến) để người dùng sửa. Cả hai kèm các câu còn thiếu.
- **Cổng 2** (sau bước 5–6): duyệt lời thoại + bảng cảnh + **dự toán chi phí**; chờ OK rõ ràng.
- **Cổng 3** (trong bước 8): xem **một cảnh thử** (ảnh rồi clip) trước khi nhân bản.
- **Cổng 4** (sau bước 10): nhận xét video, tốt nhất theo mốc giây; sửa rồi giao lại.
Người dùng có thể dặn "làm một mạch trong phạm vi đã duyệt": khi đó vẫn dừng ở Cổng 2 để chốt phạm vi, và dừng bất cứ lúc nào gặp việc vượt dự toán hoặc lỗi bất thường.

## Thư mục dự án
Tạo `autovideo-<tên-ngắn>/` trong thư mục người dùng đang làm việc (hỏi nếu không rõ):
```
00-phieu.md        câu trả lời phiếu đầu vào
01-phan-tich.md    báo cáo phân tích mẫu (+ danh-sach-canh.json)
02-ke-hoach.md     dạng video, công cụ, bảng khả năng hôm nay, dự toán, rủi ro
03-kich-ban.md     lời thoại đã duyệt
03-kich-ban-bien-the.md   (nếu có bản hook khác)
04-bang-canh.md    bảng cảnh
cong-thuc-<dạng>.md   công thức dạng mới đã học (nếu có)
goi-san-xuat/      (khi không điều khiển được công cụ) hướng dẫn + prompt cho người dùng tự chạy
nhan-vat.md        hồ sơ nhân vật / sản phẩm
prompts/           prompt từng cảnh + manifest.json
assets/ clips/ dung/ chu/ am-thanh/ kiem/ giao/
tien-do.md         trạng thái từng cảnh, chi phí đã dùng, việc tiếp theo
bai-hoc.md         lỗi gặp, cách chữa, prompt hiệu quả
```
Mở lại dự án dở: đọc `tien-do.md` và `00-phieu.md`, nói lại trạng thái trong 3 dòng rồi làm tiếp.

## Vào giữa quy trình
Người dùng không cần đi từ bước 1. Có kịch bản sẵn → bắt đầu từ bước 6. Có clip sẵn cần dựng → bước 9. Chỉ cần prompt cho một công cụ → bước 7. Bảng đầy đủ ở `references/01-tiep-nhan.md` mục 1.

## Kho tài nguyên
- `formats/`: công thức từng dạng video đã làm thật; xem `formats/MUC-LUC.md` để chọn (bám mẫu video có sẵn, nhân vật nói trước camera, nhân vật nói + đồ họa sticker, hai nhân vật đối thoại, biến hóa một cú máy, người mẫu thời trang, giới thiệu sản phẩm, làng quê/drone + giọng đọc, hướng dẫn tay/nấu ăn, phim ngắn nhiều shot, phim ngắn theo nhạc mẫu, phim gia đình lồng giọng, phim quảng cáo dài, chép chuyển động, hoạt hình bằng code). Khung để thêm dạng mới: `formats/_mau-cong-thuc-dang-video.md`.
- `phong-cach/`: phong cách hình ảnh có khối prompt viết sẵn (chân thật như điện thoại, điện ảnh, quảng cáo bóng bẩy). **Chân thật là nước ảnh mặc định**: nhân vật phải ra giống người thật chụp bằng điện thoại, dùng `references/13-anh-nhan-vat-chan-that.md` (quy trình, luật viết prompt, bảng lỗi) cùng `phong-cach/khung-prompt-anh-chan-that.md` (khung 14 khối) và `phong-cach/negative-anh-chan-that.md`. Khung để thêm kiểu mới: `phong-cach/_mau-phong-cach.md`.
- `thu-vien-sfx/`: 86 hiệu ứng âm mp3 chia 9 nhóm (nguồn Mixkit; đọc mục giấy phép trong README của nó). Tìm bằng `scripts/tim_sfx.py`, xếp vào dòng thời gian bằng `scripts/soan_sfx.py` (cue `{"id": ...}`).
- `tools/`: hồ sơ công cụ ảnh/video (Flow, Kling, Seedance, Higgsfield, công cụ ảnh). Khung thêm công cụ mới: `tools/_mau-ho-so-cong-cu.md`.
- `references/12-long-giong-ngoai.md`: lồng tiếng, đổi giọng, giọng của chính người dùng khi công cụ không đọc được ngôn ngữ của họ.
- `CAI-DAT.md`: cần cài gì theo từng bước, có lệnh cho Windows, macOS, Linux, và cách lấy khóa Gemini API.
- `HUONG-DAN-CHI-TIET.md`: bản đầy đủ của hướng dẫn sử dụng (sự cố, tùy chỉnh, thư mục dự án).
- `remotion-kit/`: bộ dựng Remotion (hoạt hình, người que, ráp footage, lớp chữ phụ đề/keyword/CTA/logo, ghép clip). Cài và chạy: `remotion-kit/README-REMOTION.md`.
- `scripts/`: công cụ dòng lệnh dùng chung (phân tích mẫu, kiểm clip, dựng, giọng đọc ngoài, SFX/nhạc tự soạn, kiểm giao). Lần đầu hoặc khi dựng: chạy `python scripts/kiem_moi_truong.py`.

## Tùy chỉnh của người dùng
Quy tắc đầy đủ ở `references/11-tuy-chinh.md`. Tóm tắt: ba lớp (dự án › thư mục `~/.autovideo/` của người dùng › mặc định của skill), lớp trên thắng; luật an toàn trong `references/luat-chung.md` mục 5 và 6 không ai ghi đè được. Người dùng chỉnh bằng lời, bạn ghi vào file, cho họ xem và nói cách xóa. Lần đầu tạo thư mục thì hỏi trước.

## Khi công cụ hoặc dạng chưa có sẵn
- Công cụ chưa có hồ sơ: sao khung `tools/_mau-ho-so-cong-cu.md`, kiểm khả năng thật, thử một prompt ngắn để học phương ngữ, ghi vào `bai-hoc.md`; đề nghị người dùng thêm hồ sơ vào `tools/` nếu họ muốn.
- Dạng video chưa có: học dạng mới theo `references/03-chon-dang-video.md` mục 3 (phân tích → thử một cảnh khó → ghi công thức).
- Không điều khiển được công cụ: giao "gói sản xuất" để người dùng tự chạy (`references/08-dieu-khien-cong-cu.md` mục 8).
