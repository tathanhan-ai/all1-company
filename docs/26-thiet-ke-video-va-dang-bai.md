# 26. Thiết kế: đội tự dựng video và tự đăng bài qua trình duyệt

Ngày: 2026-12-07. Trạng thái: **bản thiết kế, chưa sửa code**, chờ chủ duyệt phương án.
Nguồn yêu cầu: chủ, sau phiếu 261207-07 và 261207-08 của all1.

## 0. Tóm tắt một phút

| | Hôm nay | Sau khi làm theo thiết kế này |
|---|---|---|
| Dựng video | CEO bảo chủ tự gõ `winget install Gyan.FFmpeg`, `pip install -U edge-tts`, rồi gõ `/them-nhan-su` bật vai `san-xuat` | Máy cài sẵn công cụ dựng lúc cài đặt. Thiếu thì web hiện **một thẻ "Cài công cụ dựng video"**, chủ bấm Duyệt, máy tự cài và tự kiểm. Kế hoạch có video thì đội tự giao vai Sản xuất video, dựng ra MP4, trình chủ xem |
| Đăng bài | Chủ phải xin "mở thêm agent điều khiển trình duyệt", rồi tự gõ `/dang-da-kenh-tu-dong` | Vai mới **Đăng bài** (`dang-bai`). Gói đăng được chủ bấm **DUYỆT** thì CEO giao vai này. Vai dùng Chrome của chủ (chủ tự đăng nhập), soạn bài, đăng hoặc hẹn giờ bằng lịch của Facebook, chụp bằng chứng, báo link |
| Làn Đỏ | Chỉ là lời dặn trong `CLAUDE.md`; đoạn chat nào cũng gọi được công cụ Chrome | Thêm **sổ duyệt** do web và hook ghi, cộng **chốt hook** cho công cụ Chrome: không có lượt đăng chủ đã duyệt thì không gõ, không tải tệp, không bấm Đăng được |

Chủ chỉ còn các việc tay: bấm Duyệt trên thẻ; tự đăng nhập Facebook trên Chrome của mình một lần; xem video trước khi duyệt đăng; và khi một vai mới vừa được bật mà chủ duyệt trên web, bấm "Mở đội ngay" một lần ở đoạn chat CEO (app chỉ cho mở đoạn chat mới trong lượt do chủ khởi động; web đã có dải nhắc bước này).

## 1. Mục tiêu và điều kiện xong

1. Kế hoạch của CEO có video thì phiếu dựng tự đến vai Sản xuất video, không cần chủ gõ lệnh hay prompt.
2. Máy thiếu công cụ thì chủ đồng ý **một lần cho mỗi máy**; máy tự cài, tự kiểm, đội tự làm tiếp.
3. Kết quả là `final.mp4` qua nghiệm thu bằng số đo (kích thước, độ dài, độ to, khung đen), kèm ảnh trích để chủ xem trên web.
4. Đăng công khai chỉ chạy khi có lời duyệt của chủ, trỏ đúng mã phiếu, ghi trong sổ duyệt mà vai AI không tự ghi được.
5. AI không bao giờ nhập mật khẩu, mã OTP, không bấm đồng ý điều khoản.
6. Chủ không phải mở cửa sổ lệnh.

Ngoài phạm vi: trả lời bình luận, nhắn khách, chạy quảng cáo (vẫn Làn Đỏ, phiếu riêng); tạo clip bằng AI trả phí (Flow, Kling…): giữ nguyên quy trình `autovideo` hiện có.

## 2. Hiện trạng (đọc code ngày 2026-12-07)

### 2.1 Dựng video

| Phần | Ở đâu | Ghi chú |
|---|---|---|
| Skill đạo diễn `autovideo` | `templates/skills/autovideo/` | `disable-model-invocation: true`: chỉ chủ gõ `/autovideo`. `LUAT-CHUNG.md` mục 9: "Nhân sự không tự gọi" |
| Script dựng | `autovideo/scripts/`: `tao_giong.py` (edge-tts), `dung_clip.py`, `ghep_cuoi.py`, `chuan_am.py`, `kiem_ban_giao.py`, `kiem_moi_truong.py` | Python + FFmpeg. Chưa có script dựng "video khung dọc từ hình + phụ đề" một lệnh |
| Bộ dựng Remotion | `autovideo/remotion-kit/` | Cần Node, `npm install` vài trăm MB, Chrome không đầu, phông tải từ Google Fonts. Giấy phép riêng (mục 4.1) |
| Cầu nối | `ai-office video check-env / lint-prompt / qa-delivery / init-remotion / run`; MCP `video_check_env`, `video_lint_prompt`, `video_qa_delivery` (`src/ai_office/video_pipeline.py`) | Chưa có MCP nào để cài, để bật vai |
| Vai `san-xuat` | `roster_catalog.py` vai 16, `extra_tools=("Bash",)`; `templates/agents/san-xuat.md`; `templates/modules/san-xuat/` (3 skill) | Mặc định `TẮT`. Hồ sơ cấm cài: "Thiếu FFmpeg… đặt `KẸT`, ghi đúng một lệnh cài để chủ tự chạy" |
| Skill của `san-xuat` | `doc-loi-tieng-viet`, `chuan-bi-hinh`, `dung-video-khung-doc` | Viết theo **ZeroTTS + HyperFrames**, trong khi đầu `DANH-MUC-SKILL.md`, `autovideo` và `/them-nhan-su` nói **edge-tts + Remotion**. Hai bộ công cụ lệch nhau |
| Media soạn bộ file dựng | skill `video-mot-khung-hinh`: `loi-doc.txt`, `phu-de.srt`, `prompt-hinh.md`, `huong-dan-dung.md` | Sau đó bàn giao "người vận hành ALL1 WorkFlow" dựng tay |
| Bộ cài | `deploy/windows-vps/cai-dat.ps1`: công cụ portable vào `%USERPROFILE%\.ai-office\tools`, kiểm SHA256, không cần quyền quản trị hay winget. FFmpeg lấy bản GPL của BtbN | `CAI-DAT-NHANH.cmd` chạy **mức 1** (`node`, lõi, `pixel-office`): **không có FFmpeg, không có edge-tts**. Phải mức 2/3 hoặc `-Phan ffmpeg,python` |
| Skill `/cai-dat` | `templates/lifecycle-skills/cai-dat/` | Đã có quy trình "hỏi đúng một lần, rồi máy tự làm hết", nhưng mục 9 chỉ cho chủ chạy |
| Lập kế hoạch | `office_ops.py`: bước "Thiết kế ấn phẩm hình ảnh / video" chọn `san-xuat` nếu đang bật, không thì `media` | |

Điểm kỹ thuật quyết định: `.claude/settings.json` của công ty có `"agent": "ceo"`. Theo tài liệu Claude Code [18], khoá này cho **mọi phiên** trong thư mục công ty chạy dưới hồ sơ `ceo` (lời nhắc, công cụ, bộ não), mà `ceo.md` cấm `Bash`. Vậy mọi đoạn chat của công ty (CEO, phòng, thành viên) đều không chạy lệnh được; chỉ **tác vụ con** (subagent) mang hồ sơ `san-xuat` mới có `Bash`. Kiểm trên all1: 9 bản ghi phiên trong `~\.claude\projects\C--CongTyAI-all1\` không có lần gọi `Bash` nào. Hệ quả: lệnh vòng đời cần `Bash` (`/them-nhan-su`, `/cai-dat`) cũng không chạy được trong đoạn chat CEO.

### 2.2 Đăng bài

| Phần | Ở đâu | Ghi chú |
|---|---|---|
| Vai `social` | `templates/agents/social.md` | Soạn gói đăng, lịch tuần, phân loại bình luận. **Không đăng**: người vận hành đăng tay trên ALL1 Browser rồi báo link |
| Lệnh `/dang-da-kenh-tu-dong` | `templates/lifecycle-skills/dang-da-kenh-tu-dong/` | Quy trình đăng đầy đủ qua Claude in Chrome: bảng duyệt, `DUYET.md`, khoá chống trùng, bấm Đăng đúng 1 lần, kiểm bài lên sóng, `DA-DANG.md`, `complete-ops`. Nhưng `disable-model-invocation: true` và "nhân sự AI không tự gọi" |
| Hook | `src/ai_office/hooks/office_hook.py` | Không có chốt nào cho `mcp__claude-in-chrome__*`. Hook chỉ chặn/cho phép: hộp hỏi chủ (đưa lên web), công cụ mở phiên, cảnh báo giao tác vụ sai vai, sửa trang wiki |
| Làn Đỏ `publish_live_production` | `LUAT-CHUNG.md` mục 8; `office_ops.RED_LANE_HARD_CAPPED_ACTIONS` | Khoá nấc quyền `<= Lv.3`; phần đăng thật chỉ dựa vào lời dặn |

Claude in Chrome **đã chạy được** trên VPS này từ đoạn chat công ty: phiếu 261207-09, đoạn chat ＠[Nghiên cứu] (phiên `2fae3956…`, luồng chính, không phải tác vụ con) gọi 39 lần công cụ Chrome để đọc Fanpage all1vn: `computer` 30 lần (phần lớn là cuộn, có vài lần bấm, phím, chụp màn hình), `get_page_text` 3, `find` 2, `navigate` 2, `tabs_context_mcp` 1, `tabs_close_mcp` 1. Tức là đọc trang cần đăng nhập cũng phải bấm.

## 3. Chỗ kẹt, có bằng chứng (all1, 2026-12-07)

1. **CEO đưa lệnh cài sai đường.** Phiếu 261207-07 bảo chủ `winget install Gyan.FFmpeg` và `pip install -U edge-tts` "trong venv của ai-office". Bộ cài chính thức đã có `cai-dat.ps1 -Phan ffmpeg,python` (không cần winget, không cần biết venv ở đâu). Nguồn của lệnh sai: `autovideo/scripts/kiem_moi_truong.py` (sau `video_check_env`) in sẵn ô `cach_cai` = `winget install Gyan.FFmpeg`, `winget install OpenJS.NodeJS.LTS`, `pip install -U edge-tts` (qua `_chung.goi_y_cai_ffmpeg()`), viết cho người dùng skill độc lập, không cho VanPhongAI. Trên Windows Server 2022 winget còn không được hỗ trợ (mục 4.1).
2. **Chủ đồng ý mà máy vẫn không cài.** 08:52 chủ trả lời "duyệt và tự cài giúp tôi"; CEO từ chối vì mục 9 ("chỉ chủ chạy bộ cài"), và CEO cũng không có `Bash`.
3. **Bật vai phải gõ lệnh vòng đời.** `san-xuat` vẫn `TẮT`; `/them-nhan-su` cần `Bash`, mà đoạn chat CEO không có.
4. **Không ai dựng.** Phiếu 261207-04 `KẸT`: Media soạn xong bộ file dựng, chờ "người vận hành ALL1 WorkFlow"; công ty chưa có người này.
5. **Hai bộ công cụ dựng lệch nhau** (ZeroTTS/HyperFrames trong skill vai, edge-tts/Remotion ở chỗ khác). Vai sẽ `KẸT` vì "lệnh không khớp bản đang cài".
6. **Đăng bài phải chủ tự đòi.** Chủ phải viết "tự mở thêm agent điều khiển trình duyệt…"; CEO tách phiếu 261207-08; phần đăng vẫn chờ chủ gõ `/dang-da-kenh-tu-dong`.
7. **Không có chốt kỹ thuật cho Làn Đỏ đăng bài.** Vì hồ sơ `ceo` không cấm công cụ Chrome, đoạn chat nào cũng gõ được vào ô soạn bài và bấm Đăng nếu làm sai luật.

## 4. Nghiên cứu (tóm tắt; chi tiết và nguồn ở mục 11)

### 4.1 Công cụ dựng video trên Windows

Tra tài liệu ngày 2026-12-07. Chi tiết: `nghien-cuu-cai-cong-cu-video.md` trong thư mục ghi chú chung. Số có chữ "ước tính" là chưa đo.

| Điều | Kết luận | Hệ quả cho thiết kế |
|---|---|---|
| winget | Trên Windows Server 2019/2022 winget chỉ "chạy thử, không hỗ trợ"; không chạy dưới tài khoản SYSTEM; gói portable cần mở cửa sổ lệnh mới mới thấy PATH [19][20][21] | **Không dùng winget** (bỏ hẳn khỏi lời CEO và khỏi `kiem_moi_truong.py`). Lệnh `winget install Gyan.FFmpeg` của phiếu 261207-07 nhiều khả năng không chạy trên VPS này |
| Chocolatey | Cài chuẩn cần quyền quản trị, thêm một trình quản lý gói [22] | Không dùng |
| Zip portable | gyan.dev và BtbN đều có tệp mã băm SHA-256 đi kèm; bản essentials của gyan (zip khoảng 113 MB) có libass, freetype, fribidi, harfbuzz, x264, **không có fontconfig**; zip GPL của BtbN khoảng 195 MiB; liên kết tải BtbN có vẻ đã chuyển sang tổ chức `FFmpeg-Builds` [23][24] | Giữ cách của bộ cài hiện có (zip BtbN, kiểm SHA-256, không cần quyền quản trị). Nên ghim phiên bản và kiểm lại liên kết. Tải lúc cài từ nguồn gốc nên VanPhongAI không phân phối lại tệp GPL [25] |
| PATH | Mọi lệnh của agent là con của Claude Desktop, chỉ mang biến môi trường lúc app khởi động [21] | Script gọi FFmpeg bằng **đường dẫn tuyệt đối** trong `AI_OFFICE_HOME\tools`, không chờ PATH |
| MSIX | Tài liệu Microsoft: ghi mới vào `AppData` và `HKCU` từ app đóng gói bị ảo hoá [26]. Thực tế đo trên VPS (VPS-07): `AppData\Local` bị ảo hoá, gốc `%USERPROFILE%` thì không, ghi `HKCU\Environment` vẫn tới registry thật | Công cụ ở `%USERPROFILE%\.ai-office\tools` như hiện nay; cài khi cần chạy qua task ngoài app cho chắc |
| edge-tts | Bản 7.4.2 (30/11/2026), Python ≥ 3.9; giọng `vi-VN-HoaiMyNeural`, `vi-VN-NamMinhNeural`; xuất mp3 và phụ đề SRT; **cần mạng** [27][28]. Lỗi 403 lặp lại theo đợt từ 10/2024 tới 11/2026, token tính theo giờ máy (đồng hồ lệch cũng gây 403); 7.4.x có thay đổi phá vỡ và tự thử lại khi tiếng bị cụt [29][30]. Chạy song song nhiều luồng dễ bị chặn (cộng đồng) | Ghim phiên bản; đọc tuần tự từng câu; lỗi thì đồng bộ giờ, thử lại, rồi mới nâng bản qua thẻ cài |
| Điều khoản edge-tts | Không phải API công khai; Microsoft không xác nhận cho dùng thương mại [28][31]. Đường chính thức cùng giọng là Azure AI Speech (trả phí, cần khoá) [32] | Ghi rõ trên thẻ bật vai: giọng miễn phí là vùng xám khi dùng thương mại; khách muốn chắc thì dùng Azure Speech (Làn Đỏ `spend_money`) |
| TTS không cần mạng | Windows chỉ có giọng "An" kiểu cũ, chất lượng thấp [33]; Piper có 3 giọng `vi_VN`, GPL-3.0, mức hỗ trợ Windows chưa rõ [34] | Để dự phòng, chưa làm |
| Remotion | Cần Node; tự tải Chrome Headless Shell ở lần dựng đầu (`npx remotion browser ensure`), Windows chỉ x64; tự kèm FFmpeg; không cần GPU nhưng hiệu ứng mờ, bóng chậm hẳn khi không có GPU [35][36][37]. `node_modules` khoảng 300–600 MB mỗi dự án (ước tính) | Nặng hơn FFmpeg thuần nhiều |
| **Giấy phép Remotion** | Miễn phí cho cá nhân và công ty tối đa 3 người; **từ 4 người phải mua Company License** (đếm cả người không dùng Remotion). Creators 25 USD/người/tháng; Automators 0,01 USD/lần dựng, tối thiểu 100 USD/tháng. Người dùng cuối xem và sửa được mã Remotion thì phải tự có giấy phép; ai đóng gói Remotion trong ứng dụng phải giữ giấy phép ít nhất 1 năm sau bản phát hành cuối [38][39][40] | Agent viết mã Remotion ngay trên máy khách, chủ mở được thư mục đó: **doanh nghiệp khách từ 4 người phải tự mua**. Không đưa Remotion vào đường mặc định; bật riêng khi khách ≤ 3 người hoặc đã mua |
| FFmpeg thuần | `zoompan` (phóng chậm ảnh), `xfade` (chuyển cảnh), phụ đề ASS qua libass, trộn tiếng: đủ cho video dọc 9:16 [41]. Tiếng Việt: luôn chỉ đường dẫn phông (`fontfile=`, `fontsdir=`) vì bản không có fontconfig; chuẩn hoá chữ về NFC; đường dẫn Windows trong bộ lọc phải thoát `:` và `\`, dễ nhất là chạy trong thư mục phiếu với đường dẫn tương đối [41][42]. Dựng 45 giây 1080 × 1920 trên 2–4 vCPU khoảng 0,5–3 phút (ước tính) | Đường mặc định. Script `dung_khung_doc.py` gói sẵn các bẫy này |
| Sản phẩm khác | Pictory, Make (Creatomate, Shotstack) dựng trên đám mây; MoneyPrinterTurbo (gần mô hình VanPhongAI nhất) giao gói Windows một chạm, tự tải FFmpeg, giọng mặc định là Edge TTS [43][44]. `imageio-ffmpeg` có FFmpeg trong gói pip nhưng **không có ffprobe**; `static-ffmpeg` tải tệp từ kho cá nhân ở lần chạy đầu [45][46] | Cách "bộ cài tự tải FFmpeg + edge-tts" của VanPhongAI đúng hướng thị trường; không đổi sang gói pip kèm FFmpeg |

### 4.2 Claude in Chrome và đăng Fanpage

Tra tài liệu ngày 2026-12-07, chưa thử trên máy nào ngoài lần đọc Fanpage của phiếu 261207-09. Chi tiết: `nghien-cuu-dang-bai-trinh-duyet.md` trong thư mục ghi chú chung của phiên.

| Điều | Kết luận | Hệ quả cho thiết kế |
|---|---|---|
| Gói | Bản chính thức từ 26/08/2026, mọi gói trả phí. Claude Code phải đăng nhập tài khoản; dùng khoá API thì tính năng Chrome tự tắt [1][2] | Khách dùng gói Claude tự mua, đăng nhập Desktop: đủ điều kiện |
| Trình duyệt | Các nguồn chính thức nói khác nhau (Chrome, Edge, Chromium khác); điểm chung là Google Chrome bản desktop [1][2][3] | Chỉ hỗ trợ Google Chrome |
| Kết nối | Tab Code của Desktop tự nối tiện ích; Chrome phải đang mở; lần đầu Claude Code cài *native messaging host* vào `HKCU`, phải khởi động lại Chrome. `settings.json` của dự án không bật hộ được [2][3] | Bộ cài không bật được; bước "nối Chrome" là việc của người cài tại chỗ, kiểm bằng ô sẵn sàng |
| Nhiều phiên một Chrome | Lỗi đã biết, còn mở: một phiên chọn trình duyệt kéo theo mọi phiên khác; nhiều nơi chỉ một phiên dùng được [4][5] | Cần **khoá "một phiên cầm Chrome"** ở hook; ưu tiên phiên Đăng bài |
| Quyền | Ba chế độ: duyệt tay, tự duyệt có bộ phân loại, bỏ qua mọi duyệt. Luôn hỏi khi: đổi quyền, OAuth, thông tin nhạy cảm, xoá vĩnh viễn, tải xuống. **Đăng bài không nằm trong danh sách luôn hỏi** [6] | Cổng DUYỆT phải do VanPhongAI tự chốt (mục 6.4) |
| Đăng nhập, CAPTCHA | Gặp trang đăng nhập hay CAPTCHA thì dừng, chờ người; được thiết kế để không thấy ô mật khẩu, nhưng thừa nhận không bắt được hết [2][7] | Vai dừng, thẻ nhắc chủ; không bao giờ gõ vào ô mật khẩu |
| Tải tệp lên | Tối đa **10 MB mỗi lần**; phiên phải đọc được tệp [2]. Báo lỗi cộng đồng: trên Desktop có lúc báo "only files the user has shared with this session can be uploaded" (đóng, không sửa) [8]; ô chọn tệp sinh động có thể báo "Not allowed" [9]. Chưa thấy báo cáo đăng thành công trên trình soạn của Facebook | Video đăng phải ≤ 10 MB (`ban-dang.mp4`, mục 5.3); **phải thử trên VPS**; hỏng thì đường dự phòng: chủ kéo tệp vào, hoặc đăng qua API |
| Điều khoản Facebook | Cấm truy cập, thu thập bằng phương tiện tự động khi chưa được phép (mục 3.2.3) [10]; tài liệu nhà phát triển: chỉ API của nền tảng là đường lập trình được phép [11] | Tự động hoá giao diện để đăng là **vùng xám**, có thể bị checkpoint. Chủ phải biết và đồng ý ở lần đầu; nhịp đăng thấp; về lâu dài chuyển sang API |
| Graph API | Đăng bài, ảnh, video, Reels (30 Reels qua API mỗi 24 giờ); quyền `pages_manage_posts`, `publish_video`; ứng dụng riêng của chủ có Standard Access cho người có vai trò trên ứng dụng (suy luận), phải chuyển ứng dụng sang Live [12][13][14] | Ổn định, đúng luật, nhưng chủ phải làm thủ tục nhà phát triển: để giai đoạn sau |
| Buffer, Postiz, Make | Buffer: video tới 1 GB, 35 bài/ngày, trả phí [15]; Postiz tự cài vẫn phải tạo ứng dụng Meta [16] | Phương án D3 |
| Computer use | Trình duyệt chỉ ở mức "View only", không đổi được [17] | Không dùng để bấm Đăng |

## 5. Phương án cho dựng video

### 5.1 Ba phương án

| | V1. Giữ cách cũ, sửa lời | V2. Cài sẵn lúc cài đặt | V3. Cài khi cần, qua thẻ duyệt |
|---|---|---|---|
| Làm gì | CEO đưa đúng lệnh `cai-dat.ps1 -Phan …`; chủ tự chạy, tự gõ `/them-nhan-su` | `CAI-DAT-NHANH` cài luôn FFmpeg + edge-tts; vai `san-xuat` bật sẵn khi phỏng vấn có kênh video | Máy thiếu thì web hiện thẻ "Cài công cụ dựng video"; chủ bấm, **dịch vụ của máy** chạy bộ cài; vai bật qua thẻ duyệt kế hoạch |
| Chủ phải làm | Mở cửa sổ lệnh, chạy lệnh, gõ lệnh vòng đời | Không gì (người cài tại chỗ chọn) | Bấm Duyệt một lần |
| Thời gian cài tại chỗ | Không đổi | Thêm một lần tải zip FFmpeg khoảng 195 MiB (BtbN GPL) và gói edge-tts nhỏ; vài phút tuỳ mạng (ước tính) | Không đổi |
| Máy đã cài trước đây (all1) | Như hôm nay | Không giúp | Giúp |
| Hỏng sau cập nhật, bị xoá, đổi máy | Chủ tự sửa | Không tự sửa | Tự sửa bằng cùng thẻ |
| Công sức làm | Rất ít | Ít | Vừa: thẻ, việc chạy nền, sổ duyệt |
| Rủi ro | Chủ không làm được, đội kẹt | Máy không cần video vẫn tốn chỗ | AI xin cài lung tung (chặn bằng danh sách phần cho phép) |

### 5.2 Đề xuất: V2 + V3, dựng bằng FFmpeg thuần, Remotion để tuỳ chọn

**Bộ công cụ mặc định ("video khung dọc"):** FFmpeg (đã có trong bộ cài) + edge-tts (thư viện Python trong venv của VanPhongAI) + một phông đủ dấu tiếng Việt đóng kèm. Không Node, không trình duyệt không đầu, không `npm install`. Lý do: nhẹ, không giấy phép trả phí, đủ cho dạng video công ty đang làm (nền màu hoặc ảnh thật, chữ, phụ đề, logo, giọng đọc, không lộ mặt).

**Remotion và HyperFrames:** tuỳ chọn, chủ bật riêng khi cần hoạt hình phức tạp. Remotion phải hỏi chủ về giấy phép công ty (mục 4.1). Không cài mặc định.

**Cài lúc nào:**

- Lúc cài đặt (V2): thêm phần `video-co-ban` = `ffmpeg` + `giong-doc` (gói `edge-tts`, không kéo `faster-whisper`, `opencv`). `CAI-DAT-NHANH.cmd` cài mặc định; người cài tại chỗ bỏ được bằng `-KhongVideo`. Tải thêm khoảng 200 MB, chiếm khoảng 500 MB sau giải nén (ước tính, đo lại khi làm). `edge-tts` ghim phiên bản (7.4.2 lúc viết) trong venv của VanPhongAI, không cài kiểu `uv tool` (mặc định nằm trong `AppData`).
- Lúc cần (V3): khi vai báo thiếu, hoặc bảng kiểm sẵn sàng (mục 5.4) đỏ.

**Ai cài khi cần (V3):** không phải AI. Đoạn chat chỉ **xin**: gọi MCP `yeu_cau_cai_cong_cu(phan=["video-co-ban"], ma_phieu)`. Web tạo thẻ duyệt. Chủ bấm Duyệt (trên web, trên điện thoại qua tunnel, hoặc trong hộp hỏi của Desktop) thì máy chủ web chạy task Windows `AI-Office-CaiCongCu`, task này gọi `cai-dat.ps1 -Phan <danh sách cho phép>`. Chạy bằng task để nằm **ngoài vùng chứa MSIX** của Claude Desktop (bài học VPS-07: thư mục mới trong `%LOCALAPPDATA%` tạo từ trong app thì bên ngoài không thấy). Kết quả ghi `<AI_OFFICE_HOME>\state\cai-cong-cu.json` và `logs\cai-cong-cu.log`; web hiện tiến độ; xong thì báo CEO qua cầu nối Trực ban (`nhan_lenh_web`).

Danh sách phần được xin qua thẻ, cố định trong code: `video-co-ban`, `ffmpeg`, `giong-doc`, `video-phan-tich` (opencv, faster-whisper), `remotion` (Node + bộ dựng, kèm câu hỏi giấy phép). Không có lệnh tuỳ ý, không đường dẫn tuỳ ý.

### 5.3 Ai gọi, lúc nào

```
Chủ giao mục tiêu có video
  └─ CEO lập kế hoạch (MT-…)
       ├─ vai san-xuat TẮT → thẻ duyệt kế hoạch có thêm dòng
       │    "Bật vai Sản xuất video (Làn Đỏ: đổi đội hình), 0đ"
       │    Chủ bấm Duyệt kế hoạch → web ghi sổ duyệt → CEO gọi MCP bat_vai(san-xuat)
       │    → đoạn chat "Sản xuất video" mở dưới ＠[Phòng Hình ảnh và Video]
       │      (chủ duyệt trong Desktop: mở ngay; duyệt trên web: dải "Mở đội ngay"
       │       nhắc chủ bấm một lần ở đoạn chat CEO, như lúc mở đội đầu tiên)
       ├─ ＠[Content] viết kịch bản → chủ duyệt lời (như hôm nay)
       ├─ ＠[Phòng Hình ảnh và Video] (media) soạn bộ file dựng
       │    + huong-dan-dung.json (máy đọc được)
       └─ ＠[Sản xuất video] nhận phiếu, sinh tác vụ san-xuat (có Bash):
            1. nang_luc_may("video-khung-doc") → thiếu? KẸT mã THIEU_CONG_CU
            │    → CEO gọi yeu_cau_cai_cong_cu → thẻ "Cài công cụ dựng video"
            │    → chủ bấm → máy cài → báo CEO → CEO giao lại phiếu
            2. tao_giong.py: loi-doc.txt → giọng từng câu, đo thời lượng
            3. khớp phụ đề theo giọng thật
            4. dung_khung_doc.py: hình/nền + chữ ASS + logo + thanh tiến trình + tiếng
               → nhap.mp4, final.mp4, ban-dang.mp4 (≤ 9,5 MB: giới hạn tải tệp
                 của Claude in Chrome là 10 MB; video 45 giây hình tĩnh + chữ
                 nén hai lượt khoảng 1,5 Mbit/s là vừa)
            5. video_qa_delivery + trích 3 khung → nghiem-thu.md
            6. nhắn ＠[Phòng Hình ảnh và Video] chấm → CEO trình thẻ
               "Xem video 2612xx" (phát ngay trên web) → chủ duyệt
```

Đổi so với hôm nay:

- Vai `san-xuat` hết cảnh "ghi một lệnh cài để chủ tự chạy": thiếu công cụ thì `KẸT` với mã `THIEU_CONG_CU` và tên phần thiếu; CEO biết mã này thì xin thẻ cài, **không bao giờ đưa lệnh cho chủ**.
- Skill `video-mot-khung-hinh` (media) ghi thêm `huong-dan-dung.json` theo một lược đồ cố định (khung, màu, phông, các cảnh, mốc giây, hình, vị trí logo, lớp chữ). Script dựng đọc tệp này, nên vai không phải tự ghép câu lệnh FFmpeg (ít lỗi, kiểm thử được).
  Bộ file thật của phiếu 261207-04 (`thanh-pham/261207-04/video-nd01/huong-dan-dung.md`) đã đều đặn đúng kiểu này: 5 vùng có toạ độ y (tiêu đề, hình, phụ đề, tên kênh, thanh tiến trình), màu, phông Be Vietnam Pro và Noto Sans; dòng thời gian 5 hình, mỗi hình phóng chậm 100 → 110%, mờ chuyển 0,5 giây, logo hiện ở giây 36,5. Bản JSON chỉ là các bảng đó viết cho máy đọc, ví dụ rút gọn:

  ```json
  {"khung": "1080x1920", "do_dai": 45, "nen": "#F8FAF7",
   "vung": {"tieu_de": {"y": [288, 480], "phong": "BeVietnamPro-Bold", "mau": "#1F2937"},
            "hinh": {"y": [480, 1056]}, "phu_de": {"y": [1056, 1200], "co": 60},
            "tien_trinh": {"y": [280, 288], "mau": "#047857"}},
   "tieu_de": "Rep chậm là khách chê",
   "canh": [{"tu": 0, "den": 12, "hinh": "hinh/hinh-1.png", "phong_to": [1.0, 1.1], "chuyen": "mo-dan", "giay_chuyen": 0.5}],
   "logo": {"tu": 36.5, "tep": "logo.png"}, "giong": "loi-doc.wav", "phu_de": "phu-de-khop.srt"}
  ```
- Script mới `autovideo/scripts/dung_khung_doc.py`: một lệnh FFmpeg dựng từ `huong-dan-dung.json`, phụ đề ASS với phông đóng kèm (`subtitles=…:fontsdir=…`), ảnh tĩnh chuyển động nhẹ (`zoompan`), chuyển cảnh (`xfade`), logo (`overlay`), thanh tiến trình, chuẩn độ to (`loudnorm`). Gọi qua `ai-office video dung-khung-doc`.
- Ba skill của `san-xuat` viết lại theo edge-tts + FFmpeg (đường mặc định). ZeroTTS (giọng không gửi ra mạng) và HyperFrames/Remotion thành mục tuỳ chọn.
- **Hình lấy ở đâu** (mỗi video cần 3 đến 5 hình theo `prompt-hinh.md`), theo thứ tự của skill `chuan-bi-hinh`: (1) ảnh thật của thương hiệu chủ để trong `dau-vao/`; (2) hình vẽ bằng SVG theo màu bộ nhận diện, đổi sang PNG bằng chính FFmpeg của bộ cài (bản BtbN có librsvg, đã thử ngày 2026-12-07), không cần trình duyệt; (3) công cụ tạo ảnh trả phí: Làn Đỏ `spend_money`, phiếu riêng. Thiếu hình thì vẫn dựng được bản nền màu + chữ để chủ xem nhịp, ghi rõ "chưa có hình".
- Giọng đọc mặc định ghi một lần vào `wiki/kenh-tai-nguyen.md` mục 3 lúc bật vai (ví dụ `vi-VN-HoaiMyNeural` hoặc `vi-VN-NamMinhNeural`), để Media không còn ghi "tên giọng: chưa có dữ liệu" như phiếu 261207-04.
- Đoạn chat CEO không cần `Bash`: bật vai và xin cài đều qua MCP có kiểm sổ duyệt.

### 5.4 Kiểm sẵn sàng

Một hàm `video_san_sang(muc)` trong `video_pipeline.py`, dùng chung cho MCP `nang_luc_may`, web và `ai-office video check-env --muc khung-doc`:

| Kiểm | Cách | Đạt khi |
|---|---|---|
| FFmpeg, ffprobe | Tìm theo thứ tự `AI_OFFICE_HOME\tools\ffmpeg\bin` rồi `PATH` (khỏi lỗi "mới cài mà phiên cũ chưa thấy") | Chạy `-version` ra số phiên bản; có bộ lọc `subtitles`, `zoompan`, `xfade`, `loudnorm` |
| edge-tts | Thư viện nạp được trong Python của VanPhongAI | Đọc thử "xin chào" ra tệp mp3 > 0 byte (bắt lỗi 403, mất mạng) |
| Phông | Tệp phông đóng kèm tồn tại | Dựng thử 1 khung có chữ "Đặng Ước Mơ" không lỗi |
| Ổ đĩa | Ổ chứa thư mục công ty | Trống ít nhất 2 GB |
| Dựng thử | Video 3 giây 1080 × 1920 có chữ và tiếng | `kiem_ban_giao.py` đạt |

Web trang "Nhân sự" hoặc "Tổng quan" có ô **"Dựng video: Sẵn sàng / Thiếu FFmpeg [Cài]"**. Bước dựng thử chạy một lần sau khi cài, lưu kết quả, không chạy lại mỗi phiếu.

### 5.5 Làn Đỏ và quyền

| Việc | Làn | Ai quyết |
|---|---|---|
| Cài công cụ (0đ, bộ cài chính thức, danh sách phần cố định) | Đồng ý một lần mỗi máy, ghi sổ duyệt | Chủ bấm thẻ |
| Bật vai `san-xuat` | Đỏ `modify_rules_agents_skills` | Chủ, qua thẻ duyệt kế hoạch hoặc thẻ riêng |
| Dựng video | Xanh (tạo tệp trong `thanh-pham/`) | Đội; chủ xem trước khi dùng |
| Lời đọc gửi ra máy chủ Microsoft (edge-tts); dịch vụ không chính thức, dùng thương mại là vùng xám | Ghi rõ trên thẻ bật vai; muốn chắc thì Azure Speech (trả phí, Làn Đỏ `spend_money`) | Chủ |
| Bật Remotion | Hỏi số người của doanh nghiệp; từ 4 người phải có giấy phép công ty | Chủ |
| Gương mặt, giọng người thật | Đỏ `use_real_person_likeness_or_quote` | Chủ, từng phiếu |
| Đăng video | Đỏ `publish_live_production` | Mục 6 |

### 5.6 Lỗi thường gặp và cách xử lý

| Lỗi | Phát hiện | Xử lý |
|---|---|---|
| Thiếu FFmpeg / edge-tts | Kiểm sẵn sàng | `KẸT THIEU_CONG_CU` → thẻ cài |
| edge-tts báo 403 hoặc mất mạng | Đọc thử | Kiểm giờ máy (token tính theo giờ), thử lại tuần tự; vẫn lỗi thì cài lại phần `giong-doc` bản mới qua thẻ; vẫn lỗi thì `KẸT`, đề xuất Azure Speech (trả phí) hoặc giọng không cần mạng |
| edge-tts trả tiếng cụt (`IncompleteAudio`) | Bản 7.4.1+ tự báo | Đọc lại câu đó; đo thời lượng từng câu bằng ffprobe |
| Mới cài mà lệnh báo "not recognized" | — | Script tìm FFmpeg theo đường dẫn tuyệt đối trong `AI_OFFICE_HOME`, không dựa vào `PATH` của phiên |
| Chữ mất dấu, ô vuông | Trích khung | Luôn dùng phông đóng kèm qua `fontsdir`, không dựa vào phông của máy |
| Lời dài hơn kịch bản quá 3 giây | Đo thời lượng giọng | Trả về Content, không cắt lời, không tăng tốc |
| Máy yếu, dựng chậm | Đo lúc dựng thử | Ghi thời gian dựng thử lên web; dựng bản nháp 720p trước |
| Hết ổ đĩa | Kiểm sẵn sàng | Báo chủ, không dựng |
| Cài lỗi giữa chừng | `cai-cong-cu.json` = `loi` | Thẻ hiện dòng LỖI nguyên văn và nút Thử lại; bộ cài đã tự bỏ qua phần đã có |

## 5b. Đường ALL1 WorkFlow (TTA VideoFlow, Google Flow), thêm ngày 2026-12-08

Chủ đưa hai gói của ứng dụng ALL1 WorkFlow (tên trên máy: TTA VideoFlow) để đưa vào phòng Hình ảnh & Video: `All1-Flow-Skills` (skill `tta-flow`, `autovideo` bản gốc, `humanizer`) và `All1-VideoFlow-MCP` (máy chủ MCP `tta-videoflow`, `mcp-rules.md`, bộ cài).

| Thành phần | Giấy phép, nguồn | Đưa vào gói VanPhongAI? |
|---|---|---|
| Ứng dụng TTA VideoFlow | Theo TTA; dựng trên Concat (github.com/jub0t/concat, AGPL-3.0-or-later) | Không. Chủ tự cài |
| `tta-videoflow-mcp.exe`, `VCRUNTIME140.dll` | `server/LICENSE` là AGPL-3.0; `THIRD_PARTY_NOTICES.md` ghi Concat, Slint (GPL-3.0-only), FFmpeg LGPL, phông OFL | Không: đóng kèm bản nhị phân AGPL thì phải kèm cách lấy mã nguồn tương ứng, gói chưa có. Bộ cài chỉ kiểm (`-Phan videoflow`) |
| `mcp-rules.md` | Của TTA, chủ sửa được | Không chép. Vai gọi công cụ `mcp_rules` lúc chạy |
| Skill `tta-flow` | Của TTA, không có tệp giấy phép; có đường dẫn máy riêng và giọng nhân vật "Mẫn Nhi" | Không chép nguyên văn. Viết lại thành `bang-canh-flow` (Media) và `dung-video-flow` (Sản xuất video) theo phiếu việc và cổng duyệt |
| Skill `autovideo` bản gốc | Của TTA, cùng gốc với `templates/skills/autovideo/` đã đóng kèm (228 tệp so với 235; 38 tệp chung khác nội dung) | Không thay. Bản của gói đã bỏ `mo_chrome.py` (mở Chrome thật qua cổng gỡ lỗi để chạy Flow nhiều tài khoản song song) và thêm `disable-model-invocation` |
| Skill `humanizer` | blader/humanizer 2.8.0, MIT, Copyright (c) 2025 Siqi Chen | Không thêm: `bien-tap-giong-that` của Content đã phỏng theo |

Phân việc: Content viết kịch bản; Media làm bảng cảnh 8 hoặc 10 giây (lời thoại gắn nhãn `NV1:`, 25 đến 28 âm tiết mỗi cảnh 8 giây, `imagePrompt` và `videoPrompt` tiếng Anh kết thúc "no text", ảnh tham chiếu có quyền dùng); Sản xuất video, trong tác vụ con, gọi `mcp_rules`, `videoflow_version` (phải ở chế độ `window`), `flow_status` (đã đăng nhập), nạp C01 bằng `flow_set_plan` (không tốn tín dụng), ghi dự toán, đặt `CHỜ DUYỆT` Làn Đỏ `spend_money`; chủ duyệt đúng mã phiếu kèm số tín dụng thì `flow_run_plan` với `creditCap` không quá số đó; chủ xem C01 đạt thì nạp đủ cảnh, xin duyệt lần hai; xuất vào thư mục phiếu, `ai-office video ban-dang`, `qa-delivery`.

Chọn đường: video chữ, ảnh tĩnh, giọng đọc đi đường FFmpeg + edge-tts (không tốn tín dụng); người nói, nhân vật, cảnh quay do AI tạo đi đường ALL1 WorkFlow; phim phong cách nghệ thuật đi Lemo-Opuscar.

Khớp quyết định của chủ trên all1 (phiếu 261207-16, 261208-01, đề xuất `de-xuat/261208-san-xuat-tta-videoflow/` của CEO, kế hoạch của vai Sản xuất video):

- Tên skill của vai là `dung-video-flow`, theo kế hoạch chủ đã duyệt.
- Phiếu ghi ô `duong_dung: flow` hoặc `duong_dung: khung-doc`.
- Trần chi tiêu 0đ: mỗi lượt tốn tín dụng là một lời duyệt kèm số tín dụng. Lượt đầu chỉ thử một cảnh.
- Nhân vật do AI tạo, không giống người thật nào: được dùng khi chủ cho phép, ghi ở phiếu hoặc dòng "Nhân vật do AI tạo" của `wiki/kenh-tai-nguyen.md`. Người thật vẫn là Làn Đỏ `use_real_person_likeness_or_quote`.
- Luật công ty và phiếu thắng rules của MCP: không hỏi thẳng chủ, không chạy khi chưa có lời duyệt trên mã phiếu.
- Giữ bản `autovideo` của công ty.
- CEO không tự sửa `.claude/`. Hồ sơ vai tới công ty qua `upgrade-company`.

Chủ chọn giữ bản `autovideo` của công ty, nhưng trên VPS bản ở `~/.claude/skills/autovideo` vẫn thắng. Quyết định đó chỉ có hiệu lực khi thư mục ấy được chuyển ra khỏi `~/.claude/skills`.

Chặn: mọi hồ sơ vai trừ `san-xuat` có `mcp__tta-videoflow__*` trong `disallowedTools` (tài liệu Claude Code cho phép chặn cả máy chủ bằng mẫu này). Không ai bật Tự động hóa, đăng nhập Flow, giải CAPTCHA, đọc mã nguồn hay tệp cài đặt của ứng dụng; không gọi `flow_run_tool`.

Rủi ro đã thấy trên VPS: gói `TTA-Flow-Skills` chép `autovideo`, `tta-flow`, `humanizer` vào `~/.claude/skills`. Skill mức máy thắng skill cùng tên của dự án (trang Skills của Claude Code, mục "Resolve skills that share a name"), nên `autovideo` của TTA đè bản của công ty trong mọi phiên, và tự bật khi chủ nói "làm video" vì bản gốc không có `disable-model-invocation`. `check-env --muc flow` và `cai-dat.ps1 -Phan videoflow` báo dòng LƯU Ý; gỡ hay giữ là chủ quyết. Gói `TTA-VideoFlow-MCP` khi cài còn sửa `claude_desktop_config.json`, đăng ký MCP cho Claude Code và thêm luật chặn đọc vào `~/.claude/settings.json`.

## 6. Phương án cho đăng bài

### 6.1 Ba phương án

| | D1. Giữ lệnh chủ gõ | D2. Vai Đăng bài dùng Chrome của chủ | D3. Đăng qua API (Meta Graph, Postiz) |
|---|---|---|---|
| Làm gì | CEO nhắc chủ gõ `/dang-da-kenh-tu-dong` khi gói đăng đã duyệt | Vai module mới `dang-bai` chạy skill đăng bài qua Claude in Chrome, sau khi chủ bấm DUYỆT; hook chặn thao tác ghi khi chưa có lượt đăng | Tạo ứng dụng Meta, lấy token Trang, đăng bằng API hoặc qua Postiz tự cài |
| Chủ phải làm | Gõ lệnh, ngồi xem | Bấm DUYỆT; đăng nhập Facebook trên Chrome một lần | Tạo ứng dụng nhà phát triển, cấp quyền, giữ token |
| Cài đặt | Không | Claude in Chrome (đã có trên máy all1); một hồ sơ Chrome riêng cho Trang | Nặng: tạo ứng dụng Meta, cấp quyền, chuyển Live, giữ token (Buffer thì trả phí) |
| Ổn định | Như D2 | Trung bình: rớt kết nối, đụng phiên, giới hạn 10 MB, giao diện Facebook đổi | Cao |
| Video | Như D2 | ≤ 10 MB mỗi lần tải; trên Desktop có thể bị chặn tải tệp (phải thử) | Video lớn, Reels |
| Rủi ro điều khoản Meta | Như D2 | Vùng xám (tự động hoá giao diện), có thể checkpoint | Thấp (đường chính thức) |
| Chốt Làn Đỏ | Lời chủ gõ | Sổ duyệt + hook | Sổ duyệt + khoá token ngoài workspace |

### 6.2 Đề xuất: D2 ngay, D3 để sau

D2 dùng thứ máy đã có và quy trình đã viết sẵn trong `/dang-da-kenh-tu-dong`; chỉ đổi người gọi và thêm chốt cứng. D3 ổn định hơn và đúng điều khoản Meta, nhưng bắt chủ làm thủ tục nhà phát triển, để giai đoạn sau, khi khách đăng nhiều hoặc D2 bị chặn tải video. Thiết kế vai và sổ duyệt dưới đây dùng lại nguyên cho D3: chỉ thay "bấm trên Chrome" bằng "gọi API".

Lần đầu bật vai, thẻ duyệt nói rõ với chủ: Facebook không cho phép tự động hoá giao diện, có thể bị checkpoint hoặc hạn chế tài khoản; nên thử trên Trang phụ trước; mỗi ngày đăng ít bài. Chủ đồng ý thì mới bật.

**Vì sao vai riêng, không giao `social`:** người soạn chú thích không phải người bấm Đăng (tách quyền); `social` chạy bộ não `haiku`, còn điều khiển trình duyệt cần đọc kỹ từng ô nên dùng `sonnet`; hook chỉ cần cho đúng một vai được gõ và tải tệp lên trình duyệt.

**Vai `dang-bai` (Đăng bài):**

- Vai module chuẩn số 17 trong `roster_catalog.py`, phòng gợi ý Chiến lược và Nội dung, người chấm `leader`, bộ não `sonnet`, đoạn chat "Đăng bài".
- `disallowedTools: Bash, NotebookEdit, WebSearch, WebFetch`. Công cụ Chrome để mở; hook quyết từng lần gọi.
- Skill `dang-bai-trinh-duyet`: chép từ `/dang-da-kenh-tu-dong` (bảng duyệt, khoá chống trùng, đăng đúng 1 lần, kiểm bài lên sóng, sổ `DA-DANG.md`), bỏ phần "chủ gõ lệnh", thêm bước kiểm sổ duyệt, bắt đầu với **Fanpage Facebook**; kênh khác thêm sau.
- Bật cùng lúc với bước dựng công ty khi phỏng vấn có Fanpage; công ty đã dựng thì bật qua thẻ duyệt (như `san-xuat`).
- Lệnh `/dang-da-kenh-tu-dong` giữ làm đường dự phòng cho chủ tự chạy.

### 6.3 Luồng và các bước chủ bấm

```
＠[Social] soạn gói đăng → ＠[Phòng Chiến lược và Nội dung] chấm
  └─ CEO trình thẻ Làn Đỏ "Đăng 261207-05"
       bảng: kênh, tên Trang, giờ, tệp (ảnh bìa), chú thích nguyên văn, nhãn AI/quảng cáo
       [DUYỆT đăng] [Sửa] [Để sau]
  └─ Chủ bấm DUYỆT đăng → web ghi sổ duyệt:
       mã phiếu, hành động publish_live_production, kênh, tên Trang, giờ,
       mã băm từng tệp và chú thích, hạn hiệu lực
  └─ CEO nhắn ＠[Đăng bài] mã phiếu
  └─ Đăng bài:
       1. Kiểm sổ duyệt (MCP so_duyet_kiem) — không có thì dừng
       2. Kiểm Chrome đã nối (list_connected_browsers / tabs_context_mcp)
          chưa nối → KẸT CHROME_CHUA_NOI → thẻ "Mở Chrome, bật Claude in Chrome"
       3. Mở Trang, đọc tên đang dùng (Trang hay hồ sơ cá nhân)
          chưa đăng nhập / sai Trang → KẸT CHUA_DANG_NHAP → thẻ "Đăng nhập Facebook
          trên Chrome của anh/chị rồi bấm Đã xong" (AI không nhập gì)
       4. Tạo khoá DANG-<bài>.lock; mở trình soạn, bấm vào ô soạn, gõ chú thích
          (không dùng form_input: ô soạn của Facebook là ô React), tải ban-dang.mp4
          tải tệp lỗi → KẸT TAI_TEP_LOI → thẻ "Kéo tệp X vào ô đang mở trên Chrome
          rồi bấm Đã xong" (đường dự phòng, không vòng qua bằng JavaScript)
       5. Đọc lại ô soạn, so mã băm với sổ duyệt; lệch thì sửa, vẫn lệch thì dừng
       6. Chụp ảnh trình soạn. Ba lượt đầu của công ty (nấc Lv.1): dừng ở đây,
          thẻ "Xem lần cuối" hiện ảnh chụp, chủ bấm [Đăng] hoặc [Dừng]
       7. Đăng ngay, hoặc hẹn giờ bằng lịch có sẵn của Facebook (máy không cần mở tới giờ đăng)
       8. Bấm đúng 1 lần; mở lại Trang tìm bài; lấy link; chụp màn hình
       9. Ghi DA-DANG.md, complete-ops --evidence-url, nhả khoá Chrome, báo CEO → web
```

Chủ bấm đúng các chỗ: **DUYỆT đăng** trên thẻ; ở ba lượt đầu, **Đăng** trên thẻ "Xem lần cuối"; đăng nhập Facebook trên Chrome của mình khi được nhắc (một lần, giữ đăng nhập); bấm "Đã xong" trên thẻ nhắc. Gặp CAPTCHA, xác minh hai bước, cảnh báo của Facebook: vai dừng, thẻ báo chủ tự xử lý.

Cài đặt một lần tại chỗ (người cài làm, chủ ngồi cạnh): tạo hồ sơ Chrome riêng cho Trang (tài liệu an toàn của Anthropic khuyên vậy [7]), cài tiện ích Claude in Chrome đăng nhập đúng tài khoản Claude, chủ đăng nhập Facebook, mở Trang một lần. Quyền theo trang web của tiện ích: chỉ cho `facebook.com` và `business.facebook.com`; không dùng chế độ "bỏ qua mọi duyệt". Mức "luôn cho phép trên trang này" hay "cho phép trong phiên" chọn sau khi thử: mức đầu đỡ bấm, chốt an toàn khi đó là hook của VanPhongAI.

### 6.4 Sổ duyệt và chốt hook

**Sổ duyệt** (bảng `owner_approvals` trong `office_brain.db`, mô-đun mới `so_duyet.py`): chỉ hai chỗ được ghi:

1. Máy chủ web, khi chủ bấm một thẻ duyệt (web, điện thoại qua tunnel, Telegram nếu bật).
2. Hook, khi chủ trả lời hộp hỏi trong Claude Desktop bằng đúng lựa chọn có chữ DUYỆT và mã phiếu.

Đoạn chat AI không có công cụ ghi sổ (không MCP nào ghi, không `Bash` để đụng SQLite). Mỗi dòng: mã phiếu, hành động (`publish_live_production`, `modify_rules_agents_skills`, `cai_cong_cu`…), phạm vi (kênh, tên Trang, tệp + mã băm, giờ), lời chủ nguyên văn, nguồn (web / Desktop), hạn, đã dùng chưa.

**Chốt hook** cho `mcp__claude-in-chrome__*` (thêm nhánh `PreToolUse`, matcher mới trong `settings.json` của công ty, `upgrade-company` tự bổ sung):

| Nhóm công cụ | Ví dụ | Ai được dùng |
|---|---|---|
| Đọc | `tabs_context_mcp`, `tabs_create_mcp`, `navigate`, `read_page`, `find`, `get_page_text`, `computer` với `screenshot`, `scroll`, `zoom`, `wait`, `hover` | Mọi vai; ghi nhật ký |
| Bấm để đọc | `computer` với `left_click`, `key` | Vai có phiếu cho phép đọc trang cần đăng nhập (như 261207-09), và `dang-bai`; ghi nhật ký |
| Ghi | `computer` với `type`, `left_click_drag`, `double_click`, `triple_click`; `form_input`, `file_upload`, `upload_image`, `javascript_tool` | Chỉ phiên của vai `dang-bai`, **khi sổ duyệt có lượt đăng còn hạn**; `navigate` của vai này chỉ tới tên miền trong phạm vi đã duyệt |

Không có quyền thì hook trả `deny` kèm lý do tiếng Việt; vai đặt `KẸT`. Không gõ được, không tải tệp được thì không tạo được bài mới, kể cả khi một cú bấm nhầm lọt qua. Chốt này là lớp thêm; quyền theo trang web của chính Claude in Chrome vẫn giữ (mục 4.2).

Trong phạm vi được phép, hook trả `allow` để app không hỏi chủ từng thao tác (cùng cách hook đang làm với công cụ mở đoạn chat).

Vai của phiên lấy từ sổ vai phiên mà hook ghi lúc nhận `/nhan-vai` (đã có). Để đoạn chat không tự sửa sổ này hay tệp khoá, nhánh `Edit|Write` của hook chặn ghi vào `.claude/state/`.

**Khoá một phiên cầm Chrome** (vì lỗi nhiều phiên dùng chung, mục 4.2): hook ghi `.claude/state/khoa-chrome.json` (mã phiên, vai, mã phiếu, giờ) ở lần gọi công cụ Chrome đầu tiên. Phiên khác gọi trong lúc khoá còn hạn (15 phút kể từ lần gọi cuối) thì bị `deny`: "Chrome đang được ＠[Đăng bài] dùng cho phiếu …, thử lại sau". Phiên Đăng bài có lượt đăng được giành khoá từ phiên chỉ đọc. Vai nhả khoá khi xong (bước 9).

### 6.5 Kiểm sẵn sàng đăng bài

| Kiểm | Cách | Lúc nào |
|---|---|---|
| Claude in Chrome đã nối | `list_connected_browsers` / `tabs_context_mcp` | Trước mỗi lượt; web hiện ô "Đăng bài: Sẵn sàng / Chrome chưa nối" |
| Đúng hồ sơ Chrome của thương hiệu | Hỏi chủ lần đầu, ghi `wiki/kenh-tai-nguyen.md` | Mỗi lượt so lại |
| Đã đăng nhập, đúng Trang | Đọc tên Trang trên trình soạn | Mỗi lượt |
| Tệp vừa giới hạn tải lên | `ban-dang.mp4` ≤ 9,5 MB do `san-xuat` xuất sẵn; ảnh cộng lại ≤ 10 MB mỗi lần tải | Lúc dựng và trước khi tải |
| Không phiên nào khác đang cầm Chrome | Khoá `khoa-chrome.json` | Trước mỗi lượt |
| Chú thích trùng bản duyệt | So mã băm | Ngay trước khi bấm |

### 6.6 Lỗi thường gặp

| Lỗi | Xử lý |
|---|---|
| Chrome tắt, tiện ích mất kết nối | `KẸT CHROME_CHUA_NOI`, thẻ nhắc chủ mở Chrome; không tự thử lại liên tục |
| Đăng ở hồ sơ cá nhân thay vì Trang | Bước 3 đọc tên; sai thì dừng |
| Bấm Đăng xong trang báo lỗi | Coi như có thể đã đăng; mở Trang kiểm, **không bấm lại**; báo chủ |
| Đăng trùng | Khoá `DANG-<bài>.lock` + kiểm Trang trước khi đăng |
| Giao diện Facebook đổi | Tìm theo phần tử, không theo toạ độ; không thấy nút thì dừng, ghi `cau-hinh/ghi-chu-thao-tac.md` |
| CAPTCHA, xác minh, khoá tài khoản | Dừng kênh đó, thẻ báo chủ; không né |
| Quá giờ đã duyệt | Hỏi lại giờ, lượt đăng cũ hết hạn |
| Tệp quá lớn | Dùng `ban-dang.mp4`; vẫn lớn thì `KẸT` gửi `san-xuat` nén lại |
| Tải tệp bị chặn ("only files the user has shared…", "Not allowed") | `KẸT TAI_TEP_LOI`, thẻ nhờ chủ kéo tệp vào; lặp lại nhiều lần thì chuyển phương án D3 |
| Tiện ích ngủ ("Receiving end does not exist") | Thẻ nhắc chủ bấm Reconnect trong mục Chrome của Claude; không tự thử lại liên tục |
| Hộp thoại của trang (alert, confirm) chặn mọi lệnh | Thẻ nhờ chủ tắt hộp thoại |
| Phiên khác đang cầm Chrome | Hook từ chối; vai chờ hoặc `KẸT`, không giành |

## 7. Danh sách file sẽ sửa

Đánh dấu ★: file đang được phiên khác sửa (web hỏi duyệt, sơ đồ, hook). Phần đó làm sau khi phiên kia xong, hoặc giao chính phiên kia.

### 7.1 Dựng video

| File | Sửa gì |
|---|---|
| `deploy/windows-vps/cai-dat.ps1`, `cai-dat.sh` | Phần mới `giong-doc` (chỉ `edge-tts`, ghim phiên bản), gói `video-co-ban` = `ffmpeg` + `giong-doc`; `-KhongVideo`; ghim phiên bản FFmpeg và kiểm lại liên kết BtbN (có vẻ đã chuyển sang `FFmpeg-Builds`), dự phòng zip essentials của gyan.dev |
| `CAI-DAT-NHANH.cmd` | Mặc định thêm `video-co-ban` |
| `deploy/windows-vps/cap-nhat.ps1` | Sau khi đổi bản: thiếu `video-co-ban` thì cài (máy cài trước bản này, như all1) |
| `deploy/windows-vps/cai-cong-cu.ps1` (mới) | Đọc yêu cầu trong `state\yeu-cau-cai.json`, kiểm danh sách phần cho phép, gọi `cai-dat.ps1 -Phan`, ghi `state\cai-cong-cu.json` |
| `deploy/windows-vps/register-tasks.ps1` | Task `AI-Office-CaiCongCu` (chạy khi được gọi, không theo lịch) |
| `src/ai_office/video_pipeline.py` | `video_san_sang(muc)`; tìm FFmpeg trong `AI_OFFICE_HOME\tools`; `dung_khung_doc` |
| `src/ai_office/so_duyet.py` (mới) | Sổ duyệt: ghi (chỉ từ web/hook), kiểm, đánh dấu đã dùng |
| `src/ai_office/mcp_server.py` | `nang_luc_may`, `yeu_cau_cai_cong_cu`, `trang_thai_cai`, `bat_vai` (kiểm sổ duyệt), `so_duyet_kiem` |
| `src/ai_office/webapp/server.py` ★ | `/api/v5/nang-luc`, `/api/v5/cong-cu/cai`, `/api/v5/so-duyet`; thẻ duyệt loại `cai_cong_cu`, `bat_vai` |
| `pixel-office/webview-ui/src/portal-v2/…` ★ | Ô sẵn sàng; thẻ cài có tiến độ; thẻ "Xem video" phát MP4 |
| `src/ai_office/cli.py` | `ai-office video dung-khung-doc`, `ai-office video check-env --muc khung-doc` |
| `templates/skills/autovideo/scripts/dung_khung_doc.py` (mới) + `templates/skills/autovideo/phong-chu/` (Be Vietnam Pro [47], Noto Sans: giấy phép OFL, đủ dấu, kèm tệp giấy phép) | Dựng một lệnh từ `huong-dan-dung.json`; cờ `--ban-dang` xuất bản ≤ 9,5 MB |
| `templates/skills/autovideo/scripts/khop_phu_de.py` (mới) | Giữ nguyên chữ của `phu-de.srt`, mốc giờ theo `giong.json` của `tao_giong.py --noi-lien` |
| `templates/skills/autovideo/scripts/kiem_moi_truong.py`, `_chung.py` | Khi chạy trong VanPhongAI (có `AI_OFFICE_HOME`), ô `cach_cai` ghi "thẻ Cài công cụ dựng video, phần …" thay cho `winget`/`pip` |
| `templates/modules/san-xuat/DANH-MUC-SKILL.md` và 3 skill | Viết lại theo edge-tts + FFmpeg; ZeroTTS, HyperFrames, Remotion thành tuỳ chọn |
| `templates/agents/san-xuat.md` | Bỏ "ghi lệnh cài cho chủ"; mã `KẸT THIEU_CONG_CU`; xuất thêm `ban-dang.mp4` |
| `templates/skills/video-mot-khung-hinh/SKILL.md` | Ghi thêm `huong-dan-dung.json`; giao `san-xuat` khi vai đang bật thay vì người vận hành |
| `templates/agents/ceo.md`, skill `lap-ke-hoach-muc-tieu`, `dieu-phoi-bang-viec` | Kế hoạch có video mà vai tắt → dòng bật vai trong thẻ; gặp `THIEU_CONG_CU` → xin thẻ cài; cấm đưa lệnh cài cho chủ |
| `templates/skills/de-xuat-doi-hinh`, `phong-van-web` | Phỏng vấn có kênh video → đề xuất `san-xuat` |
| `templates/ops/bots.md` | Dòng `san-xuat`: "Nên bật khi có kênh video; công cụ tự cài sau một lần chủ đồng ý" |
| `templates/LUAT-CHUNG.md` mục 9 | Ngoại lệ mới: bộ cài chạy bởi dịch vụ của máy sau khi chủ bấm thẻ |
| `templates/lifecycle-skills/them-nhan-su`, `cai-dat` | Trỏ sang thẻ; vẫn chạy được khi chủ tự gõ |
| `src/ai_office/office_ops.py` ★ | Bước dựng giao `san-xuat`; bước Media chỉ soạn bộ file |

### 7.2 Đăng bài

| File | Sửa gì |
|---|---|
| `src/ai_office/roster_catalog.py` | Vai 17 `dang-bai`, ghế, màu |
| `templates/agents/dang-bai.md` (mới) | Hồ sơ vai, giới hạn cứng, chuyển chủ khi nào |
| `templates/modules/dang-bai/DANH-MUC-SKILL.md`, `skills/dang-bai-trinh-duyet/` (mới) | Skill đăng Fanpage, dùng chung `references/thao-tac-dang.md` với lệnh dự phòng |
| `src/ai_office/hooks/office_hook.py` ★ | Nhánh `PreToolUse` cho `mcp__claude-in-chrome__*` (nhóm công cụ, lượt đăng, khoá Chrome); chặn `Edit/Write` vào `.claude/state/`; ghi sổ duyệt khi chủ trả lời hộp hỏi |
| `src/ai_office/workspace_manager.py` ★, `workspace_upgrade.py` | Matcher mới trong `settings.json` của công ty; bổ sung cho công ty cũ |
| `templates/agents/social.md` | Gói đăng giao ＠[Đăng bài] khi vai bật; ALL1 Browser còn là đường tay |
| `templates/ops/bots.md`, `templates/skills/mo-doan-chat` | Dòng vai mới, tên đoạn chat "Đăng bài" |
| `templates/LUAT-CHUNG.md` mục 8–9 | Đăng công khai chỉ qua vai `dang-bai` với lượt đăng trong sổ duyệt |
| `src/ai_office/webapp/server.py` ★, `portal-v2` ★ | Thẻ "Đăng <mã>" (bảng kênh, tệp, chú thích), thẻ nhắc đăng nhập, ô sẵn sàng |
| `pixel-office` (ghế 2D/3D) ★ | Ghế cho vai 17 |

## 8. Kiểm thử cần có

Tự động (pytest, chạy trên máy phát triển):

1. `cai-dat.ps1 -Phan giong-doc -Muc kiem`: chỉ đọc, báo đúng trạng thái.
2. `cai-cong-cu.ps1` từ chối phần lạ, đường dẫn lạ; chạy đúng phần cho phép (thay bộ cài bằng bản giả).
3. `video_san_sang`: PATH thiếu FFmpeg nhưng có trong `AI_OFFICE_HOME\tools` → đạt; edge-tts giả trả 403 → báo đúng lỗi.
4. `dung_khung_doc.py` dựng video 3 giây có chữ "Đặng Ước Mơ" và tiếng; `kiem_ban_giao.py` đạt 1080 × 1920; trích khung có chữ (bỏ qua khi máy không có FFmpeg).
5. Sổ duyệt: MCP không ghi được; web ghi được; hết hạn, đã dùng, sai mã băm → từ chối.
6. Hook Chrome: vai khác gọi `type` → `deny`; `dang-bai` không có lượt → `deny`; có lượt → cho; lượt hết hạn → `deny`; `navigate` ngoài tên miền đã duyệt → `deny`; công cụ đọc → cho, có ghi nhật ký.
7. `bat_vai` không có dòng sổ duyệt → từ chối; có → bật, `bots.md` đổi đúng.
8. `upgrade-company` thêm matcher Chrome vào `settings.json` cũ, giữ hook chủ tự thêm.
9. Hồ sơ vai mới hợp lệ (bộ kiểm hồ sơ hiện có).
10. Khoá Chrome: phiên B gọi khi phiên A còn khoá → `deny`; quá 15 phút → B được; Đăng bài có lượt giành được khoá của phiên chỉ đọc.
11. `dung_khung_doc.py --ban-dang`: video 45 giây ra ≤ 9,5 MB.
12. Hook chặn `Write`/`Edit` vào `.claude/state/` (sổ vai phiên, khoá Chrome).
13. `kiem_moi_truong.py` chạy với `AI_OFFICE_HOME`: không còn chữ `winget`, `pip install` trong ô `cach_cai`.

Tay, trên VPS này với all1 (chủ có mặt):

1. Bấm thẻ cài trên máy chưa có FFmpeg → cài xong, ô sẵn sàng xanh, task chạy ngoài app.
2. Phiếu 261207-04: dựng thật 1 video 45 giây, đo thời gian dựng, chủ xem trên web.
3. Đăng thử lên **một Trang phụ** (không phải all1vn): đăng ngay một bài chữ, một bài ảnh, một video ≤ 9,5 MB; hẹn giờ một bài. Đây là bài thử quyết định D2 có dùng được cho video không (lỗi tải tệp trên Desktop ở mục 4.2). Thử cố tình: Chrome tắt, đăng xuất, sai Trang, hai phiên cùng gọi Chrome.
4. Trên Windows Server 2022 qua RDP: đăng khi cửa sổ RDP đang mở, và khi đã ngắt RDP mà Chrome vẫn chạy (tài liệu chính thức không nói tới Windows Server).
   **Kết quả thật trên all1 (đối chiếu nhật ký phiên vai Đăng bài với sự kiện ngắt/nối RDP của Windows, 11/12/2026): ĐẠT khi ngắt.** 10/12 18:32–18:34 (RDP ngắt 18:28–18:39) và 19:35–19:39 (RDP ngắt 19:30–20:16): mở Business Suite, bấm, nhập, gắn video `final-v2.mp4` bằng `file_upload`, hẹn giờ, đóng tab, không lỗi lần nào; 11/12 18:02 (RDP ngắt) cũng chạy. Điều kiện: chỉ **ngắt kết nối** (đóng cửa sổ RDP); **đăng xuất** Windows (sự kiện 23, như 11/12 17:11) thì Claude Desktop và Chrome tắt theo phiên, không ai thao tác được; khởi động lại máy cần tự đăng nhập (docs/28 dòng 2) để phiên và Chrome tự lên. Chưa thử: ngắt liền nhiều giờ ban đêm rồi đăng.
5. Gỡ bộ cài rồi cài lại từ gói: `CAI-DAT-NHANH` có video, đội dựng được ngay.

## 9. Thứ tự làm đề xuất

1. **Trước khách đầu (12–19/12):** V2 (cài sẵn `video-co-ban`), `dung_khung_doc.py` + phông, viết lại 3 skill `san-xuat`, sửa hồ sơ CEO/`san-xuat` và `kiem_moi_truong.py` (không đưa lệnh cài cho chủ). Máy đã cài (all1): `cap-nhat.ps1` tự cài `video-co-ban` khi thiếu, cùng lần cập nhật. Bật vai tạm qua công tắc có sẵn ở trang Nhân sự trên web (`/api/v4/roster/enable`), CEO chỉ chủ bấm thay vì gõ `/them-nhan-su`; công tắc này cần hộp xác nhận (docs/22 ghi nó từng bật vai không hỏi lại). Đủ để đội dựng được video mà chủ không gõ lệnh nào.
2. Sổ duyệt + `bat_vai` + thẻ cài (V3), làm cùng phiên đang sửa web hỏi duyệt.
3. Thử tay trên Trang phụ **trước khi viết code đăng bài**: tải ảnh và video 9,5 MB lên trình soạn Facebook từ một đoạn chat Code trên VPS. Tải được thì làm vai `dang-bai` + chốt hook Chrome; không tải được video thì vai chỉ đăng bài chữ và ảnh, video đi theo D3.
4. Sau: đăng qua API (D3), thêm kênh khác ngoài Facebook.

## 10. Câu hỏi cho chủ

1. Duyệt V2 + V3 cho video, FFmpeg thuần làm mặc định, Remotion để tuỳ chọn?
2. Duyệt vai mới `dang-bai` (vai 17) thay vì cho `social` đăng?
3. Đăng: mặc định **hẹn giờ bằng lịch của Facebook** (máy không phải mở tới giờ đăng) hay **đăng ngay khi duyệt**?
4. Thử đăng trên Trang phụ nào (chủ tạo hoặc chỉ định)?

## 11. Nguồn tham khảo

Ghi chú nghiên cứu đầy đủ (từng nhận định kèm nguồn, điểm chưa kiểm chứng đánh dấu riêng) nằm trong thư mục ghi chú chung của nhóm phiên: `nghien-cuu-dang-bai-trinh-duyet.md`, `nghien-cuu-cai-cong-cu-video.md`.

Claude Code, Claude in Chrome, đăng bài:

1. Get started with Claude in Chrome: https://support.claude.com/en/articles/12012173-get-started-with-claude-in-chrome
2. Claude Code, Chrome: https://code.claude.com/docs/en/chrome
3. Claude Desktop, browser: https://claude.com/docs/third-party/claude-desktop/browser.md
4. Issue #88057 (chọn trình duyệt ảnh hưởng mọi phiên): https://github.com/anthropics/claude-code/issues/88057
5. Issue #26120, #15193 (chỉ một phiên Desktop dùng được Chrome): https://github.com/anthropics/claude-code/issues/26120, https://github.com/anthropics/claude-code/issues/15193
6. Claude in Chrome permissions guide: https://support.claude.com/en/articles/12902446-claude-in-chrome-permissions-guide
7. Use Claude in Chrome safely: https://support.claude.com/en/articles/12902428-use-claude-in-chrome-safely
8. Issue #80632 (tải tệp trên Desktop): https://github.com/anthropics/claude-code/issues/80632
9. Issue #56734 (ô chọn tệp sinh động): https://github.com/anthropics/claude-code/issues/56734
10. Điều khoản Facebook: https://www.facebook.com/terms.php
11. Meta, thu thập dữ liệu tự động: https://developers.facebook.com/docs/development/terms-and-policies/automated-data-collection/
12. Pages API, đăng bài: https://developers.facebook.com/documentation/pages-api/posts.md
13. Reels publishing: https://developers.facebook.com/docs/video-api/guides/reels-publishing
14. Mức truy cập Graph API: https://developers.facebook.com/documentation/development/graph-api/overview/access-levels
15. Buffer với Facebook: https://support.buffer.com/articles/using-facebook-with-buffer-jY1AM9fz2G
16. Postiz, Facebook: https://docs.postiz.com/providers/facebook.md
17. Computer use: https://code.claude.com/docs/en/computer-use.md
18. Khoá `agent` trong settings, công cụ của subagent: https://code.claude.com/docs/en/settings-reference, https://code.claude.com/docs/en/sub-agents

Công cụ dựng video:

19. WinGet: https://learn.microsoft.com/en-us/windows/package-manager/winget/
20. winget-cli README (Windows Server 2019/2022 không hỗ trợ): https://github.com/microsoft/winget-cli
21. WinGet troubleshooting (không chạy dưới SYSTEM): https://learn.microsoft.com/en-us/windows/package-manager/winget/troubleshooting; PATH cần mở lại cửa sổ lệnh: https://devblogs.microsoft.com/commandline/windows-package-manager-1-3/
22. Chocolatey setup: https://docs.chocolatey.org/en-us/choco/setup/
23. FFmpeg builds của gyan.dev: https://www.gyan.dev/ffmpeg/builds/
24. BtbN FFmpeg-Builds: https://github.com/BtbN/FFmpeg-Builds, https://github.com/BtbN/FFmpeg-Builds/releases/tag/latest
25. FFmpeg, giấy phép: https://www.ffmpeg.org/legal.html
26. MSIX, ảo hoá tệp và registry: https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes
27. edge-tts trên PyPI: https://pypi.org/project/edge-tts/
28. edge-tts README: https://github.com/rany2/edge-tts
29. edge-tts issue #290 (403, Sec-MS-GEC): https://github.com/rany2/edge-tts/issues/290
30. edge-tts releases: https://github.com/rany2/edge-tts/releases
31. Microsoft Q&A về edge-tts không chính thức: https://learn.microsoft.com/en-us/answers/questions/2392491/unofficial-edge-tts-api
32. Azure AI Speech, ngôn ngữ và giọng: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts
33. Giọng có sẵn của Windows: https://support.microsoft.com/en-us/windows/appendix-a-supported-languages-and-voices-4486e345-7730-53da-fcfe-55cc64300f01
34. Piper: https://github.com/OHF-Voice/piper1-gpl, giọng tiếng Việt: https://huggingface.co/rhasspy/piper-voices/tree/main/vi/vi_VN
35. Remotion, Chrome Headless Shell: https://www.remotion.dev/docs/miscellaneous/chrome-headless-shell
36. Remotion kèm FFmpeg: https://www.remotion.dev/docs/cli/ffmpeg
37. Remotion và GPU: https://www.remotion.dev/docs/gpu
38. Remotion, bảng giá: https://www.remotion.dev/docs/license/pricing
39. Remotion, hỏi đáp giấy phép: https://www.remotion.dev/docs/license/faq
40. Remotion, điều khoản: https://www.remotion.dev/docs/terms (trang giấy phép: https://www.remotion.dev/docs/license)
41. FFmpeg filters (drawtext, ass, subtitles, zoompan, xfade): https://ffmpeg.org/ffmpeg-filters.html
42. Thoát đường dẫn Windows trong bộ lọc: https://trac.ffmpeg.org/ticket/3334
43. MoneyPrinterTurbo: https://github.com/harry0703/MoneyPrinterTurbo
44. Pictory: https://pictory.ai/online-video-editor; Make + Creatomate: https://www.make.com/en/integrations/creatomate
45. imageio-ffmpeg: https://github.com/imageio/imageio-ffmpeg
46. static-ffmpeg: https://pypi.org/project/static-ffmpeg/
47. Be Vietnam Pro (OFL): https://github.com/google/fonts/tree/main/ofl/bevietnampro

## 12. Tiến độ

Chủ duyệt phương án và bảo làm bước 1 ngày 2026-12-07; chủ đồng ý cài FFmpeg và edge-tts lên VPS này để dựng thử thật.

| Việc | Trạng thái |
|---|---|
| Bộ cài: phần `giong-doc` (edge-tts ghim 7.4.2), gói `video-co-ban` (= `ffmpeg` + `giong-doc`), mức 1 cài kèm video (bỏ bằng `-KhongVideo`), tìm FFmpeg trong `tools\ffmpeg\bin` khi PATH chưa có | Xong (`cai-dat.ps1`, `cai-dat.sh`) |
| `cap-nhat.ps1` cài bổ sung `video-co-ban` khi máy thiếu, sau bước nâng cấp công ty, lỗi chỉ cảnh báo; `-KhongVideo` để bỏ; chạy thử in dòng "Công cụ video" | Xong |
| Sự cố khi cài trên VPS này: bộ cài đặt FFmpeg vào `AppData\Local\ai-office` (vào kho ảo hoá của app) thay vì `%USERPROFILE%\.ai-office`. Nguyên nhân: Claude Desktop giữ `AI_OFFICE_HOME` cũ trỏ vào AppData; lúc 08:48 một tiến trình mang biến cũ đã tạo lại `secrets\` ở đó (trong kho ảo hoá), nên phép kiểm "thư mục không tồn tại" của bộ cài không bỏ qua biến cũ | Đã dời FFmpeg về `%USERPROFILE%\.ai-office\tools\ffmpeg`, sửa PATH người dùng, xoá thư mục rỗng và tệp đánh dấu do lần cài này tạo (giữ `secrets\`). **Đã sửa** `_common.ps1` và `cai-dat.ps1`: chỗ cũ trong AppData chỉ được dùng khi ở đó có bản cài thật (`workspaces.json` hoặc venv); không thì lấy biến người dùng trong registry. Còn lại: `workspace_manager.resolve_registry_dir` (Python) vẫn tin biến cũ và là nơi tạo `secrets\` sai chỗ; file này phiên khác đang sửa nên chưa đụng |
| Cài thật trên VPS: FFmpeg 9.1 (BtbN GPL, có libass, librsvg, zoompan, xfade, loudnorm) ở `%USERPROFILE%\.ai-office\tools\ffmpeg`; edge-tts 7.4.2 trong venv của VanPhongAI | Xong; biến người dùng `AI_OFFICE_*` không đổi |
| Script `dung_khung_doc.py` (một lệnh FFmpeg từ `huong-dan-dung.json`, phụ đề ASS với phông đóng kèm, ảnh phóng chậm, chuyển cảnh, chữ phụ, logo, thanh tiến trình, chuẩn độ to; `--nhap`, `--ban-dang`, `--trich-khung`, `--kiem`, `--tu-kiem`), `khop_phu_de.py`, phông OFL trong `autovideo/phong-chu/` | Xong |
| Dựng thử thật bằng lời của video ND-01 (phiếu 261207-04, chép sang thư mục tạm, không ghi vào all1): 8 câu edge-tts mất 50 giây; giọng nối liền 33,2 giây; khớp 20 dòng phụ đề, chữ lệch 0,0%; dựng 35 giây (ảnh thử, ô màu, chữ phụ, logo) mất 26 giây gồm cả bản đăng; `final.mp4` 3,3 MB, `ban-dang.mp4` 9,0 MB; nghiệm thu đạt, −16,1 LUFS; dấu tiếng Việt đúng ở mọi khung đã xem | Xong. Cảnh báo "đứng hình" chỉ ở cảnh ô màu (đúng dự kiến) |
| Phát hiện từ ND-01: giọng thật 33,2 giây trong khi kịch bản dựng 45 giây. Theo skill, phiếu đọc lời sẽ `KẸT` và CEO hỏi chủ dựng theo giọng hay nhờ Content viết thêm lời. Lời có "Anh/chị", "24/7": edge-tts có thể đọc lệch, người chấm phải nghe | Chờ dựng thật trên all1 |
| `kiem_moi_truong.py`: `--muc khung-doc`, `--thu` (dựng thử 3 giây, đọc thử một câu), kiểm phông; trong VanPhongAI ô cách cài trỏ về phần của bộ cài và JSON có `phan_thieu`, không còn `winget`/`pip`; `tao_giong.py` báo lỗi 403 theo cùng cách | Xong |
| Cầu nối: `ai-office video check-env --muc khung-doc [--thu]`, `ai-office video dung-khung-doc`, `ai-office video khop-phu-de`; MCP `video_check_env` thêm `scope`, `trial`, trả `missing_parts` | Xong |
| Khuôn: hồ sơ `san-xuat` (mã `KẸT THIEU_CONG_CU`, không gửi lệnh cài), 3 skill của vai viết lại theo edge-tts + FFmpeg, `DANH-MUC-SKILL.md`; CEO bước 12 (xử lý `THIEU_CONG_CU`) và 13 (kế hoạch có video giao `san-xuat`, chủ bật vai bằng công tắc ở trang Nhân sự); Media ghi thêm `huong-dan-dung.json` và giao `san-xuat` khi vai bật; dòng vai trong `ops/bots.md`; `LUAT-CHUNG.md` mục 9; `/them-nhan-su`, `/cai-dat` | Xong |
| Test: `tests/test_39_dung_video_khung_doc.py`, 13 test (bộ cài, biến cũ, lệnh cập nhật với bộ cài giả, khớp phụ đề, kiểm JSON, đếm đầu vào FFmpeg, dựng thật 3 giây và bản đăng, cầu nối CLI, khuôn) | 13 đạt |
| Bộ test đầy đủ | 399 đạt, 1 bỏ qua, 1 lỗi ở lượt đầu: `test_13` đếm cứng 21 script của `autovideo/scripts/` (giờ 23) và đòi danh mục nhắc đường dẫn bộ cài, skill nhắc `autovideo`, `remotion-kit`; hai tệp giấy phép OFL tải về có xuống dòng CRLF. Đã sửa test, khuôn và tệp; chạy lại `test_12`, `test_13`, `test_14`, `test_39`: 76 đạt |
| Sửa sau khi chạy thật trên all1 (2026-12-07): đoạn chat Sản xuất video (chạy dưới hồ sơ CEO, không Bash) xin chủ cấp công cụ thay vì giao tác vụ con `san-xuat`; CEO bảo chủ tải phông rồi tự tải bằng `Invoke-WebRequest` | Xong: hồ sơ `san-xuat` có mục "Chạy lệnh ở đâu", `nhan-vai`, CEO, 3 skill, Media, khuôn bộ nhận diện dùng phông đi kèm `.claude/skills/autovideo/phong-chu/`. Còn mở: hồ sơ CEO cấm `Bash` nhưng không cấm công cụ `PowerShell` (chủ quyết) |
| Chủ yêu cầu (2026-12-07): vai Sản xuất video cố định bộ não `opus` | Xong: `roster_catalog.FIXED_MODEL_ROLES = {"san-xuat": "opus"}`, mặc định của vai, `model: opus` trong hồ sơ, `ops/bots.md`; `upgrade-company` ghi đè dòng `model:` của vai có bộ não cố định (vai khác vẫn giữ model của công ty), kể cả khi chủ đã sửa thân hồ sơ (chỉ dòng model đổi). Đoạn chat giao tác vụ con không truyền `model`. Công ty cũ còn phải đổi cột "Bộ não" trong `ops/bots.md` và bộ não của đoạn chat đang mở (việc của CEO) |
| Chủ yêu cầu gắn skill `lemomo-ai/lemo-opuscar` | **Không đóng gói.** Tài liệu và skill (mọi `.md`, `STYLE.md`) theo CC BY-NC 4.0; tệp `LICENSE` của repo ghi rõ đưa tài liệu, nguyên bản hay đã sửa, vào sản phẩm hoặc dịch vụ vì lợi ích thương mại phải có giấy phép thương mại (liên hệ lemomo.studio@gmail.com). Code MIT nhưng vô dụng khi thiếu tài liệu phong cách. Kỹ thuật: dựng bằng trình duyệt không đầu (Node ≥ 20, `playwright-core`, Chromium, khoảng 350 MB lõi), lúc chạy tự `git clone` thư viện từ GitHub (trái luật "không tải và chạy script từ mạng" của vai). Doanh nghiệp được tự dùng tài liệu để làm phim của chính mình (quyền bổ sung trong `LICENSE`), nên all1 có thể tự cài plugin cho mình nếu chủ chấp nhận ngoại lệ đó | Chủ chọn nút cài theo từng doanh nghiệp (dòng dưới) |
| Chủ quyết (2026-12-07): không tích hợp sẵn; gắn nút cài trên web, chủ doanh nghiệp bấm và đồng ý thì cài cho công ty đó. Chủ chấp nhận rủi ro mục giấy phép thương mại của LemoLab có thể bị hiểu là bao cả việc gắn nút cài vào dịch vụ | Xong phần của phiên video: `ai_office/lemo_opuscar.py` (tải từ kho của LemoLab đúng commit `439b98a` bằng sparse clone giống `setup.sh` của họ, không đặt cờ tự cập nhật; chép nguyên văn skill vào `.claude/skills/lemo-opuscar/` của công ty kèm `NOTICE.txt`; chạy `setup.sh deps` của họ; ghi lời đồng ý vào `quyet-dinh/`; nhật ký ở `<AI_OFFICE_HOME>/logs/lemo-opuscar.log`). Route `webapp/lemo_opuscar_routes.py` (`GET /api/v5/ky-nang-ngoai/lemo-opuscar`, `POST .../cai` cần `dong_y: true`). Thẻ web `LemoOpuscarCard` (điều khoản, ô đồng ý, tên người đồng ý, tiến độ, nhật ký). CLI `ai-office ky-nang lemo-opuscar trang-thai` và `ai-office ky-nang lemo-opuscar cai --dong-y`. `ai-office video ban-dang <mp4>` làm bản đăng dưới 9,5 MB từ phim bất kỳ. Khuôn: hồ sơ `san-xuat` mục "Kỹ năng phim phong cách Lemo-Opuscar" (khung dọc `--size 1080x1920`, `LEMO_FETCH=0`, phông đi kèm, giọng edge-tts, cấm `setup.sh deps`, cấm `tools/` của thư viện), danh mục skill, CEO bước 14, `LUAT-CHUNG.md` mục 9. Cài thật trên VPS vào thư mục thử: thư viện 100 phong cách, gói npm, Chromium, venv Python đạt `san_sang`; chụp thử khung 1080 × 1920 có chữ tiếng Việt bằng `still.mjs` của họ đạt. Test: `tests/test_43_ky_nang_lemo_opuscar.py` (10), `webview-ui/test/portalV2LemoOpuscar.test.tsx` (4). Còn: phiên gốc gắn route vào `create_app` và thẻ vào trang web; chưa cài cho all1 |
| Chủ yêu cầu (2026-12-08, qua phiên gốc): đưa bộ skill và MCP của ALL1 WorkFlow (TTA VideoFlow) vào phòng Hình ảnh & Video | Xong phần khuôn (mục 5b): skill `bang-canh-flow` (Media) và `dung-video-flow` (Sản xuất video), `roster_catalog`, `ops/bots.md`, hồ sơ Media, Sản xuất video, CEO bước 15, `LUAT-CHUNG.md` mục 9, `ban-giao-all1`, danh mục skill (bảng chọn đường), `kho-skill-ngoai.md`, `THIRD-PARTY-NOTICES.md`; mọi hồ sơ khác chặn `mcp__tta-videoflow__*`. `check-env --muc flow` và `cai-dat.ps1 -Phan videoflow` chỉ kiểm: trên VPS thấy ứng dụng, máy chủ MCP, MCP đã đăng ký ở Claude Code và hai bản Claude Desktop, ba skill TTA ở mức máy. Test `tests/test_44_all1_workflow_flow.py` (9). Chưa chạy thật trên all1; chưa kiểm tác vụ con `san-xuat` có thấy công cụ MCP khi hồ sơ chính chặn (tài liệu không nói). Chờ chủ: quyền dùng `tta-flow` và quyền với bản dựng TTA VideoFlow; giữ hay gỡ ba skill TTA ở `~/.claude/skills` |
| Nâng cấp all1 lên khuôn ALL1 WorkFlow (bản 5.1.11) | all1 có hai tệp do CEO sửa tay ngày 2026-12-08 theo phiếu 261208-01: `.claude/agents/san-xuat.md` (nhóm `custom_modified`: mục "Nhánh dựng TTA VideoFlow", câu ngoại lệ, dòng `dung-video-flow` trong `skills:`) và `.claude/skills/dung-video-flow/SKILL.md` (nhóm `unknown`). Mọi chỗ sửa tay đã có trong khuôn mới, nên khi nâng cấp chủ duyệt `--approve` đúng hai tệp: `ai-office --workspace C:/CongTyAI/all1 upgrade-company --apply --approve .claude/agents/san-xuat.md --approve .claude/skills/dung-video-flow/SKILL.md`. Đã thử trên bản sao của all1: áp 17 tệp; hai tệp thành bản khuôn (`model: opus` giữ); bản sửa tay vào `luu-tru/truoc-nang-cap-<ngày>/`; dry-run sau đó còn 0 `custom_modified`, 0 `unknown`. Skill `nang-cap` thêm hướng dẫn cho trường hợp này. Trang `wiki/kenh-tai-nguyen.md` không thuộc phạm vi nâng cấp: lời cho phép nhân vật AI của all1 nằm ở phiếu 261208-01 |
| Chưa làm trong bước 1: đóng gói và cập nhật all1 (file mới chưa `git add`, gói chỉ lấy file git theo dõi); công tắc bật vai trên web chưa có hộp xác nhận (file web của phiên khác); mở đoạn chat thành viên mới vẫn cần chủ bấm "Mở đội ngay" khi duyệt trên web | Bước sau |
| ALL1 WorkFlow giai đoạn 1 (kiểm máy `--muc flow` đọc trạng thái thật, trình khách MCP chỉ đọc, bộ cài `-Phan videoflow`, hướng dẫn cài tại chỗ ở docs/28) | Đã làm trên nhánh `all1-workflow-1` (chưa gộp). Thiết kế: `docs/superpowers/specs/2026-12-09-tich-hop-all1-workflow-design.md`; kế hoạch: `docs/superpowers/plans/2026-12-09-tich-hop-all1-workflow-1.md` |
