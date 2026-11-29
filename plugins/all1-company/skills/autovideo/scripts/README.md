# Bộ script dòng lệnh dùng chung (`scripts/`)

Công cụ nhỏ bằng Python + ffmpeg để **kiểm, dựng, làm âm thanh và kiểm giao** video AI. Không script nào gắn với một công cụ tạo video cụ thể
(giao diện công cụ đổi liên tục), nên chúng chỉ làm việc trên **tệp video/ảnh/âm thanh bạn đã có**.

**Mục lục:** [Bắt đầu](#bắt-đầu) · [Bảng script](#bảng-script) · [Thứ tự dùng điển hình](#thứ-tự-dùng-điển-hình) · [Dữ liệu trao đổi](#dữ-liệu-trao-đổi-giữa-các-script) · [Quy ước](#quy-ước-chung) · [Bẫy đã gói sẵn](#bẫy-kỹ-thuật-script-đã-xử-lý-sẵn) · [Giới hạn](#giới-hạn-đã-biết)

## Bắt đầu
1. Chạy `python scripts/kiem_moi_truong.py` (trên Windows có thể `py scripts/kiem_moi_truong.py`). Nó kiểm Python, Node, ffmpeg/ffprobe, numpy, opencv, faster-whisper và in đúng lệnh cài phần thiếu.
2. Mỗi script có `--help` tiếng Việt kèm ví dụ: `python scripts/dung_clip.py --help`.
3. Khi agent đứng ở thư mục dự án, **gọi script bằng đường dẫn tuyệt đối tới thư mục skill**: `python "<thư mục skill>/scripts/dung_clip.py" ...`. Các ví dụ dưới đây viết ngắn gọn `python dung_clip.py` cho dễ đọc. Script chạy được từ **thư mục bất kỳ**, đường dẫn có dấu tiếng Việt hay khoảng trắng đều được. Script trong `scripts/` **không ghi vào thư mục skill**; mọi tệp ra do bạn chỉ định bằng `-o`. (Riêng `remotion-kit/kit/` là dự án khởi đầu: hãy **sao chép ra thư mục dự án** rồi mới chạy lệnh trong đó.)
4. Hai tệp `_chung.py` và `_tong_hop.py` là mã dùng chung, **phải nằm cạnh** các script; không chạy trực tiếp.

## Bảng script
| Script | Làm gì | Ví dụ | Cần |
|---|---|---|---|
| `kiem_moi_truong.py` | Kiểm máy đủ đồ nghề chưa, in cách cài | `python kiem_moi_truong.py` | python |
| `xem_video_gemini.py` | Cho Gemini "xem" video mẫu (hiểu hình và tiếng): 8 tiêu chí + bảng từng cảnh có mốc giây, hoặc câu hỏi tùy ý | `python xem_video_gemini.py mau.mp4 --tieu-chi -o gemini.md` | Python, khóa `GEMINI_API_KEY` |
| `kiem_prompt_anh.py` | Rà PROMPT ảnh trước khi gửi: từ làm ảnh ra kiểu quảng cáo, khối thiếu (tỉ lệ, giữ mặt hai lần, nước ảnh, cấm chữ, vật có màu, tuổi người lớn), chỗ `⟨…⟩` chưa điền, độ dài | `python kiem_prompt_anh.py prompts/C01.txt --toi-da 3700` | Python |
| `to_khung.py` | Tờ khung hình có nhãn thời gian (liếc cả clip) | `python to_khung.py clip.mp4 --so-khung 24 -o khung.jpg` | ffmpeg, numpy, opencv |
| `cat_shot.py` | Tìm ranh giới shot, đánh dấu "mảnh", đề xuất điểm cắt theo lời | `python cat_shot.py clip.mp4 --loi clip-moc-tu.json -o shots.json` | ffmpeg |
| `moc_tu.py` | Mốc từng từ bằng whisper; căn với kịch bản; ngôn ngữ chọn được | `python moc_tu.py clip.mp4 --loi-kich-ban kb.txt -o clip-moc-tu.json` | ffmpeg, faster-whisper |
| `do_mau.py` | Đo sáng/bão hòa/R-B trung tính/màu da; so hai clip ở chỗ nối | `python do_mau.py --so-sanh a.mp4 b.mp4` | ffmpeg, numpy, opencv |
| `dung_clip.py` | Cắt theo giây/khung, chuẩn kích thước-fps-thẻ màu, cân tiếng, nối ra master + giọng | `python dung_clip.py -o dung/ --edit edit.json` | ffmpeg, numpy |
| `chuan_am.py` | Chuẩn độ lớn loudnorm 2 lượt cho tệp hay đoạn | `python chuan_am.py giong.wav -o giong-chuan.wav --muc -17` | ffmpeg |
| `kiem_chu_mat.py` | Lớp chữ/đồ họa có che mặt không (từng khung) | `python kiem_chu_mat.py video-goc.mp4 chu/ --anh-loi loi/` | ffmpeg, numpy, opencv |
| `kiem_tieng.py` | Khoảng lặng, từ lặp/vấp, tiếng thừa và cắt giữa từ ở chỗ nối | `python kiem_tieng.py master.mp4 --moc-clip dung/moc-clip.json` | ffmpeg, numpy (+ faster-whisper nếu `--chep`) |
| `kiem_nhan_dang.py` | Xếp ảnh tham chiếu cạnh mặt cắt từ clip để NGƯỜI đối chiếu | `python kiem_nhan_dang.py -t nv.png -o so-sanh.jpg c1.mp4@2 c2.mp4@3` | ffmpeg, numpy, opencv |
| `tao_giong.py` | Tạo giọng đọc ngoài công cụ video (clip câm + lồng tiếng) bằng edge-tts; đo chữ/giây, nối liền | `python tao_giong.py -o giong/ --file loi.json --noi-lien` | ffmpeg, edge-tts (+ numpy nếu `--noi-lien`) |
| `tim_sfx.py` | Tìm hiệu ứng âm trong thư viện `thu-vien-sfx/` theo nhóm, từ khóa, độ dài, cao độ (CAO = chói, hợp hook) | `python tim_sfx.py --nhom hook --cao-do CAO --toi-da 1.5` | Python |
| `soan_sfx.py` | Tự tổng hợp hiệu ứng âm và/hoặc xếp file thư viện SFX (cue có `id` hoặc `file`) theo dòng thời gian JSON | `python soan_sfx.py sfx.json -o sfx.wav --tong 30` | numpy |
| `soan_nhac.py` | Tự soạn nhạc nền theo BPM/khóa/tâm trạng, hợp âm chốt đúng giây | `python soan_nhac.py -o nhac.wav --do-dai 30 --tam-trang sang-nhe --chot 27.2` | numpy |
| `ghep_cuoi.py` | Master + chữ PNG alpha + giọng + SFX + nhạc, chuẩn âm, giữ khung cuối, bản 720p | `python ghep_cuoi.py dung/master.mp4 -o cuoi.mp4 --giong dung/giong.wav --overlay chu/ --nhac nhac.wav` | ffmpeg |
| `che_goc_logo.py` | Cắt-phóng nhẹ và/hoặc phủ logo của bạn lên góc có dấu công cụ | `python che_goc_logo.py clip.mp4 -o ra.mp4 --goc duoi-phai --cat 0.065` | ffmpeg |
| `kiem_ban_giao.py` | Kiểm bản cuối: độ dài, fps, kích thước, LUFS, khung đen, đứng hình, lệch tiếng-hình | `python kiem_ban_giao.py cuoi.mp4 --kich-thuoc 1080x1920 --fps 24 --tuong-quan` | ffmpeg (+ numpy nếu `--tuong-quan`) |

Cài thư viện: `python -m pip install numpy opencv-python-headless==4.10.0.84 faster-whisper`. Opencv bản 5.x không kèm mô hình dò mặt Haar nên cần bản 4.10.
Mô hình whisper tự tải ở lần chạy đầu (cần mạng): `small` ~0,5 GB (nhanh), `large-v3-turbo` ~1,6 GB (chính xác hơn). Các con số này tra tại thời điểm viết, kiểm lại khi cài.

## Thứ tự dùng điển hình
**1. Phân tích video mẫu** (xem `references/02-phan-tich-video-mau.md`): đo bằng máy để khỏi đoán.
```
python to_khung.py mau.mp4 --so-khung 24 -o mau-khung.jpg        # nhìn nhịp cảnh, bố cục
python cat_shot.py mau.mp4 -o mau-shots.json                      # số shot, độ dài shot trung bình
python moc_tu.py mau.mp4 -o mau-moc-tu.json                       # tốc độ nói = số từ / thời gian nói
python do_mau.py mau.mp4 ; python chuan_am.py mau.mp4 --chi-do    # màu, độ lớn tiếng
```
**1b. Rà prompt ảnh nhân vật trước khi tốn credit** (xem `references/13-anh-nhan-vat-chan-that.md`): bắt từ cấm và khối thiếu bằng máy, 0 chi phí.
```
python kiem_prompt_anh.py prompts/C01.txt --toi-da 3700                 # Flow: prompt ảnh <= ~3.700 ký tự
python kiem_prompt_anh.py prompts/*.txt --nghiem -o kiem-prompt.json    # cả lô; còn LỖI/CẢNH BÁO thì thoát mã 3
```
**2. Kiểm từng clip AI vừa tạo** (xem `references/08-dieu-khien-cong-cu.md`): loại clip hỏng sớm, trước khi tốn công dựng.
```
python to_khung.py clip.mp4                                       # méo tay/mặt, chữ lạ, dấu công cụ ở góc?
python kiem_nhan_dang.py -t tham-chieu.png -o so-sanh.jpg c1.mp4 c2.mp4 c3.mp4   # nhân vật có trôi không (người nhìn)
python moc_tu.py clip.mp4 --loi-kich-ban kb.txt -o clip-moc-tu.json              # nói đúng kịch bản chưa
python kiem_tieng.py clip.mp4 --moc-tu clip-moc-tu.json           # lặng ngắt mạch, từ lặp; thêm --chep --cham để soi kỹ
python do_mau.py --so-sanh clipA.mp4 clipB.mp4                    # hai clip CÙNG cảnh có nhảy màu không
python cat_shot.py clip.mp4 --loi clip-moc-tu.json -o shots.json  # điểm cắt vào/ra không dính mảnh shot
```
**3. Dựng master** (xem `references/09-dung-hau-ky.md`): lấy `ss`/`to` từ bước trước đưa vào `edit.json`.
```
python che_goc_logo.py clip.mp4 -o clip-sach.mp4 --goc duoi-phai --cat 0.065   # nếu bản tải về có dấu ở góc và không có bản không dấu
python dung_clip.py -o dung/ --edit edit.json --thu-muc-clip clip-sach --kich-thuoc 1080x1920 --fps 24
python kiem_tieng.py dung/master.mp4 --moc-clip dung/moc-clip.json     # tiếng thừa/cụt ở từng chỗ nối; nghe lại các chỗ bị báo
python do_mau.py --so-sanh dung/master.mp4@6.1 dung/master.mp4@6.7 --cua-so 0.4   # nhảy màu quanh chỗ nối 6.4 s (cùng cảnh)
```

**4. Lớp chữ**: dựng chữ trên nền trong suốt (bộ Remotion trong `remotion-kit/`, xuất chuỗi PNG), rồi kiểm có che mặt không:
```
python kiem_chu_mat.py dung/master.mp4 chu/ --anh-loi loi/       # mục tiêu: 0 khung bị che
```
**5. Âm thanh**: soạn hiệu ứng và nhạc đúng mốc rồi ghép.
```
python soan_sfx.py sfx.json -o sfx.wav --tong 32
python soan_nhac.py -o nhac.wav --do-dai 32 --tam-trang am-ap --chot 29.5
python ghep_cuoi.py dung/master.mp4 -o cuoi.mp4 --giong dung/giong.wav --overlay chu/ --sfx sfx.wav --nhac nhac.wav --nhac-db -11 --giu-khung-cuoi 2 --ban-nhe-720
```
**6. Kiểm giao** (xem `references/10-kiem-va-giao.md`): máy kiểm xong thì xem và nghe lại một lần từ đầu đến cuối.
```
python kiem_ban_giao.py cuoi.mp4 --kich-thuoc 1080x1920 --fps 24 --do-dai 32 --tuong-quan -o kiem-giao.json
python to_khung.py cuoi.mp4 --so-khung 24
```

## Dữ liệu trao đổi giữa các script
| Tệp | Do | Dùng bởi | Hình dạng |
|---|---|---|---|
| mốc từ `*.json` | `moc_tu.py` | `cat_shot.py --loi`, `kiem_tieng.py --moc-tu` | `{"cau":[{s,e,text}], "tu":[{"w","s","e"}], "can_loi":{...}}` (đọc được cả danh sách `[{w,s,e}]` kiểu cũ) |
| `shots.json` | `cat_shot.py` | người/agent, để lập `edit.json` | `{"clips":{"a.mp4":{"shots":[{bat_dau,ket_thuc,do_dai,manh}], "diem_cat_de_xuat":{"ss","to"}}}}` |
| `edit.json` | agent viết | `dung_clip.py --edit` | `[{"clip":"C01","ss":0,"to":6.4}, {"clip":"C02","khung":157,"khop_tong":true}, {"clip":"C03","tat_tieng":true}]` |
| `moc-clip.json` | `dung_clip.py` | `kiem_tieng.py --moc-clip` | `[{"stt","clip","ss","to","t0","t1","so_khung"}]` (t0/t1 = giờ trong master) |
| `sfx.json` | agent viết | `soan_sfx.py` | `[{"t":6.3,"f":"boom","g":1.0}, ...]`; loại: whoosh, boom, braam, tick, inhale, drone, ding, heart, bloom, pop, riser |
| chuỗi PNG alpha | Remotion | `kiem_chu_mat.py`, `ghep_cuoi.py` | `element-0000.png, element-0001.png...` cùng fps với master |

`dung_clip.py` nhận đoạn ngay trên dòng lệnh: `clip.mp4#1.2-8.5` (giây), `clip.mp4@157` (giữ 157 khung đầu), `clip.mp4#2@100` (kết hợp).

## Quy ước chung
- **Mã thoát**: 0 = chạy xong (kể cả khi có cảnh báo trong nội dung); 1 = lỗi chạy (thiếu tệp/thư viện, ffmpeg báo lỗi); 2 = sai tham số; 3 = chỉ khi bạn thêm `--nghiem` và script thấy vấn đề. Kết quả đọc ở dòng `KẾT LUẬN` và ở JSON (`-o`).
- Các script kiểm (`kiem_*`, `do_mau`) là **phép đo thô để chỉ chỗ cần nhìn/nghe lại**, không thay cho mắt và tai. Báo lỗi nào thì mở đúng khung/đoạn đó xem rồi mới sửa.
- Tên tham số tiếng Việt không dấu (`--kich-thuoc`, `--nhac-db`...), giây là số thập phân với dấu chấm (`6.4`).
- Mọi bước ghi tệp mới, không sửa tệp nguồn. Tệp trung gian của `dung_clip.py` nằm ở `<thư-mục-ra>/doan/` và được xóa khi xong (giữ bằng `--giu-doan`).

## Bẫy kỹ thuật script đã xử lý sẵn
- **Mảnh shot**: clip AI tự có nhiều shot; cắt giữa chừng dễ dính mảnh 0,1-0,5 s của cảnh khác thành cú chớp. `cat_shot.py` tìm ranh giới và đề xuất điểm cắt.
- **Thẻ màu lẫn lộn làm chữ biến mất**: nối clip gắn thẻ màu khác nhau thành một master khiến ffmpeg dựng lại bộ lọc ở chỗ đổi thẻ; lớp chữ chồng lên **mất sạch từ đó trở đi** mà không báo lỗi. `dung_clip.py` chuyển mọi đoạn về BT.709 (giữ màu thật bằng bộ lọc `colorspace`, vì `scale` không đổi được ma trận màu) và `ghep_cuoi.py` tự phát hiện master lẫn thẻ để xử lý.
- **Tiếng thừa / cụt chữ ở chỗ nối**: `dung_clip.py` mờ vào/ra 20/50 ms; `--duoi-tieng` giữ thêm đuôi tiếng khi chữ cuối bị cụt; `kiem_tieng.py` đo lại.
- **Whisper gộp từ lặp** ("ngồi ngồi" thành "ngồi"): `kiem_tieng.py --chep --cham` nghe nửa tốc độ.
- **Độ lớn**: cân từng clip trước khi nối (2 lượt, tuyến tính, không "bơm"), rồi chuẩn tổng một lần ở `ghep_cuoi.py`. Nhạc đặt theo LUFS thấp hơn giọng, không theo đỉnh.
- **Đường dẫn có dấu**: script đọc khung hình bằng ffmpeg (không dùng `cv2.VideoCapture`) và ảnh bằng `cv2.imdecode`, vì opencv trên Windows hay hỏng với đường dẫn chữ có dấu.

## Giới hạn đã biết
- `kiem_prompt_anh.py` chỉ đọc chữ trong prompt (từ cấm, khối thiếu, độ dài): không biết ảnh ra sao, hiểu phủ định bằng quy tắc đơn giản ("no/not/never" trong cùng câu) nên có thể báo nhầm hoặc sót. Chỉ rà prompt ảnh bằng tiếng Anh theo khung 14 khối; JSON được đếm ở dạng nén gọn một dòng.
- Dò mặt bằng Haar (đi kèm opencv): ổn với mặt nhìn thẳng, kém với mặt nghiêng nhiều/nhỏ/ngược sáng. Không dò được thì script nói rõ chứ không báo "đạt".
- `kiem_nhan_dang.py` chỉ cắt và xếp ảnh, không kết luận giống/khác.
- `do_mau.py --so-sanh` và `dung_clip.py --khop-tong` chỉ có nghĩa với hai clip **cùng một cảnh**; đổi cảnh thật thì màu lệch là bình thường. `--khop-tong` chỉnh tối đa 3 %/kênh; lệch hơn thì tạo lại clip.
- `dung_clip.py` không khử nhấp nháy sáng/tông **bên trong** một clip (chỉ `do_mau.py` báo chỗ nhảy). Không xử lý nguồn HDR/BT.2020.
- `kiem_ban_giao.py --tuong-quan` ước lượng lệch tiếng-hình qua nhịp động của hình và nhịp tiếng trong +-0,6 s: chỉ đáng tin khi hình có sự kiện rõ (miệng nói, đóng cửa, vỗ tay, chớp sáng).
- Nhạc/SFX tự soạn là loại **đệm tối giản** (đàn tổng hợp bằng sóng đơn giản): tốt để chừa chỗ cho giọng và chốt đúng mốc, không thay nhạc sản xuất chuyên nghiệp. Luôn nghe thử trước khi ghép.
- `che_goc_logo.py` không xóa/vá dấu công cụ. Cách tốt nhất vẫn là xuất bản không dấu từ gói trả phí của công cụ.
