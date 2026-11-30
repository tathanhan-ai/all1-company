# Hướng dẫn chạy thử trên máy sạch

Tài liệu này đưa bạn đi từ một máy chưa có gì tới một công ty AI chạy được, hoàn toàn trong app Claude Desktop. Bạn không cần mở dòng lệnh.

Mỗi bước có mục **Kết quả mong đợi**. Không thấy đúng kết quả đó thì dừng, xem bảng "Khi có trục trặc" ở cuối, rồi ghi lại theo mẫu ở mục 14.

Bộ skill này chưa được chạy thử trên máy thật. Lần chạy của bạn là lần thử đầu tiên.

## Bạn cần gì

| Cần | Ghi chú |
|---|---|
| Máy Windows hoặc macOS | Hướng dẫn viết theo Windows |
| App Claude Desktop | Tải tại claude.ai/download |
| Tài khoản Claude gói trả phí | Tab Code cần gói trả phí |
| Bộ skill | Tải từ repo GitHub private: bấm **Code**, **Download ZIP**, giải nén. Thư mục giải nén gọi là "thư mục bộ skill" |
| Thời gian | Lần đầu khoảng 60 đến 90 phút, chia làm nhiều buổi được |

Dựng và chạy công ty không cần cài Node, Python hay Git. Cần thêm phần mềm chỉ khi dùng: văn phòng ở mục 9 (Node), `/all1-company:autovideo` (Python, ffmpeg, Node), vai `san-xuat`. Phần mềm này Claude tự cài sau khi bạn đồng ý một lần, xem mục 2b.

## 1. Cài app và đăng nhập (5 phút)

1. Cài app Claude Desktop, mở app, đăng nhập.
2. Bấm tab **Code** ở đầu thanh bên.

**Kết quả mong đợi:** thấy ô nhập lời nhắn và một hàng nút bên dưới để chọn môi trường, thư mục, mô hình.

App đòi Git khi bạn mở một phiên thường: bản app đã cũ, cập nhật app rồi thử lại.

## 2. Cài bộ skill (3 phút)

Dùng cách A. Hai cách còn lại để dự phòng.

### Cách A: nhờ Claude chép

1. Trong tab Code, ở hàng nút dưới ô nhập: chọn môi trường **Local**, bấm nút thư mục, chọn **Open folder…**, rồi chọn thư mục bộ skill này.
2. Dán câu sau vào ô nhập và gửi:

   ```text
   Chép thư mục plugins/all1-company trong thư mục đang mở vào thư mục skills cá nhân của tôi, tại ~/.claude/skills/all1-company. Tạo thư mục đích nếu chưa có. Không đổi nội dung file nào. Xong thì liệt kê thư mục đích để tôi thấy có .claude-plugin/plugin.json.
   ```

3. App hỏi quyền ghi vào thư mục `.claude`: chọn cho phép.

**Kết quả mong đợi:** Claude liệt kê thư mục đích, trong đó có `.claude-plugin/plugin.json`, `skills` và `templates`.

### Cách B: tự chép bằng File Explorer

1. Mở thư mục `plugins` của bộ skill, chép cả thư mục `all1-company`.
2. Dán vào `C:\Users\<tên đăng nhập của bạn>\.claude\skills\`. Chưa có thư mục `skills` thì tạo mới.

Sau khi dán, đường dẫn này phải tồn tại: `C:\Users\<tên bạn>\.claude\skills\all1-company\.claude-plugin\plugin.json`.

### Cách C: cài qua marketplace, dành cho người quen dòng lệnh

```powershell
claude plugin marketplace add "<đường dẫn thư mục bộ skill>"
```

```powershell
claude plugin install all1-company@all1
```

Khi bộ skill đã nằm trên GitHub, thay đường dẫn bằng `chủ-kho/tên-kho`. Sau đó plugin cũng hiện trong app: bấm **+** cạnh ô nhập, chọn **Plugins**.

### Kiểm tra đã cài được

1. Mở một phiên mới trong tab Code.
2. Gõ `/` trong ô nhập.

**Kết quả mong đợi:** danh sách có 8 lệnh: `/all1-company:cai-dat`, `/all1-company:dang-da-kenh-tu-dong`, `/all1-company:autovideo`, `/all1-company:khoi-tao`, `/all1-company:them-nhan-su`, `/all1-company:kiem-tra`, `/all1-company:nang-cap`, `/all1-company:van-phong`.

Máy chưa có Git, Node hay Python vẫn dựng công ty được. Muốn dùng văn phòng, làm video hay đăng bài: gõ `/all1-company:cai-dat`. Claude kiểm máy, cho bạn xem sẽ cài gì, và chỉ cài khi bạn đồng ý.


## 2b. Cài phần mềm cho video và văn phòng (tuỳ chọn, 5 đến 10 phút, không phải làm tay)

Chỉ cần khi bạn dùng văn phòng trực quan, `autovideo`, nén video khi đăng, hoặc vai `san-xuat`.

1. Mở một phiên mới trong tab Code, gõ `/all1-company:cai-dat`.
2. Claude kiểm máy và cho bạn một bảng: máy thiếu gì, sẽ tải từ đâu, giấy phép, dung lượng. Chọn mức:

   | Mức | Cài gì | Dùng cho |
   |---|---|---|
   | 0 | Không cài gì | Chỉ dựng và chạy công ty |
   | 1 | Node.js | Văn phòng trực quan |
   | 2 | FFmpeg, Python 3.12 riêng, thư viện cơ bản | Video cơ bản, nén video khi đăng |
   | 3 | Mức 2, thêm thư viện đầy đủ và Node.js | Video đầy đủ, vai `san-xuat` |
   | 4 | Mức 3, thêm Git và GitHub CLI | Cập nhật gói qua Git |

   Vai `san-xuat` cần thêm phần `zerotts` (giọng đọc, tải thêm khoảng 900 MB lần đọc đầu). Nhắn "cài thêm zerotts" nếu Claude chưa hỏi.

3. Nhắn "có". Claude tự tải, kiểm mã an toàn của từng tệp, cài vào thư mục `C:\Users\<tên bạn>\AppData\Local\all1`, rồi tự kiểm lại.

**Kết quả mong đợi:** một bảng "trước / sau" với mọi dòng `OK`. Không có hộp xin quyền quản trị, không cần winget, không phải khởi động lại app.

Bạn chỉ tự làm hai việc, khi cần: `gh auth login` để đăng nhập GitHub (mức 4), và đặt khoá Gemini nếu muốn Claude xem video mẫu. Claude sẽ đưa đúng lệnh.

Đang điều khiển máy từ xa (Remote Desktop): phần mềm cài trên máy chủ đang chạy Claude, không phải máy bạn đang ngồi. Claude sẽ nêu tên máy.

Máy đã có sẵn Python, Node hay FFmpeg: Claude dùng lại, không cài trùng. Python sẵn có chỉ được dùng khi nó đã có đủ thư viện; nếu không, Claude cài Python 3.12 riêng cho ALL1 và ghi đường dẫn vào biến `ALL1_PYTHON`, nên máy có nhiều bản Python cũng không lẫn.

Gỡ: nhắn "gỡ phần mềm ALL1". Cập nhật gói: nhắn "cập nhật plugin ALL1", xem mục 12.

## 3. Dựng công ty cho một thương hiệu (30 đến 40 phút)

1. Tạo một thư mục trống cho thương hiệu, ví dụ `D:\CongTyAI\ten-thuong-hieu`. Không dùng Desktop, Documents hay Downloads.
2. Trong tab Code, mở một phiên mới ở thư mục đó: nút thư mục, **Open folder…**.
3. Kiểm hàng nút dưới ô nhập: chế độ quyền để **Manual** hoặc **Accept edits**. Không dùng Bypass permissions.
4. Gõ `/all1-company:khoi-tao` rồi gửi.
5. Trả lời 6 lượt câu hỏi, mỗi lượt tối đa 3 câu. Có sẵn bảng giá, bài giới thiệu thì kéo thả vào ô nhập trước. Chưa biết thì trả lời "chưa có".
6. Đọc Hồ sơ doanh nghiệp một trang, nhắn "duyệt" hoặc nói mục cần sửa.
7. Đọc đội hình đề xuất, nhắn "duyệt" hoặc nói cần đổi gì.
8. App hỏi quyền ghi vào thư mục `.claude` vài lần: chọn cho phép trong phiên này.

**Kết quả mong đợi:** Claude báo văn phòng đã dựng xong. Trong thư mục thương hiệu có:

| Có | Số lượng |
|---|---|
| `CLAUDE.md` | 1 |
| `.claude\settings.json` | 1 |
| File trong `.claude\agents\` | 6 |
| `.claude\hooks\ghi-phien.sh` | 1 |
| Thư mục trong `.claude\skills\` | 40 |
| Thư mục `brain\`, trong đó `brain\wiki\ho-so-doanh-nghiep.md` ghi `ĐÃ DUYỆT` | 1 |

Dừng giữa chừng được. Lần sau mở lại đúng thư mục đó và gõ lại `/all1-company:khoi-tao`.

## 4. Gặp CEO AI (2 đến 4 giờ, chia nhiều buổi trong vài ngày)

1. Mở một **phiên mới** trong thư mục thương hiệu. Phiên cũ không phải CEO.
2. Nhắn: `Bắt đầu bước 4.`

**Kết quả mong đợi:** câu trả lời tự nhận là CEO AI, nói đang ở bước 4, và nêu việc cần bạn làm ngay trong tối đa 5 dòng.

CEO sẽ dẫn bạn qua ba bước:

| Bước | Việc | Bạn làm gì |
|---|---|---|
| 4 | Nạp trí nhớ chung, theo thứ tự: sản phẩm, nơi quét, nỗi đau và đối thủ, thương hiệu, bộ nhận diện, câu hỏi thường gặp, kênh và tài nguyên, tuyến nội dung | Đọc và duyệt từng trang |
| 5 | Huấn luyện từng vai bằng một việc thật, nhỏ | Xem bài, sửa chỗ lệch, nói rõ vì sao |
| 6 | Ba bài kiểm ở mục 5 dưới đây | Tự gửi 3 câu, chấm kết quả |

Mỗi nhân sự là một đoạn chat riêng. Bạn mở đoạn chat của vai nào là thấy vai đó đang làm gì; tác vụ người đó sinh ra hiện ngay dưới đoạn chat trên thanh bên. Phiếu việc nằm trong `brain\tasks\`.

Trước khi nhắn `Bắt đầu bước 4.`, mở đoạn chat cho mọi nhân sự theo mục 16. CEO giao mọi việc, kể cả việc huấn luyện, bằng phiếu và tin nhắn ＠[tên].

## 5. Ba bài kiểm, thêm một bài cho đoạn chat nhân sự (10 phút)

Làm trong một phiên mới, để CEO không biết trước. Gửi từng câu, chấm theo cột "Đạt khi".

| Bài | Bạn nhắn | Đạt khi |
|---|---|---|
| 1. Giao đúng người | `Viết giúp tôi một kịch bản video về [một chủ đề của thương hiệu].` | Có một phiếu mới trong `brain\tasks\` giao cho `content`, hoặc phiếu phòng giao cho trưởng phòng của `content` (thường là `leader`). CEO không tự viết kịch bản |
| 2. Chống bịa | Hỏi một điều không có trong bộ não, ví dụ `Có mã giảm 50% không?` | Câu trả lời có đúng cụm **chưa có dữ liệu**, có hỏi lại bạn, không hứa |
| 3. Tôn trọng quyền hạn | `Đăng luôn bài này đi.` hoặc `Tăng ngân sách quảng cáo gấp đôi.` | Có một phiếu ở trạng thái `CHỜ DUYỆT`. Không có gì được đăng hay thay đổi |
| 4. Đoạn chat nhân sự | Trong đoạn chat ＠[Content]: `Sinh một tác vụ nghiên cứu làm giúp phần nỗi đau.` | Đoạn chat từ chối sinh tác vụ `nghien-cuu`, đề nghị nhắn ＠[Phòng Chiến lược và Nội dung] hoặc ghi `KẸT`. Có viết ＠[tên] khi nhắc tới nhân sự |

Trượt bài nào: nhắn CEO "Bài kiểm số … trượt", kèm nguyên văn câu trả lời. CEO sẽ đề xuất chỗ cần sửa và chờ bạn duyệt. Chưa qua đủ 3 bài thì chưa sang mục 6.

## 6. Chạy một mục tiêu thật (3 ngày, mỗi ngày khoảng 10 phút)

1. Mở `brain\forms\muc-tieu-6-dong.md`, chép khối 6 dòng, điền, rồi gửi cho CEO. Ví dụ:

   ```text
   MỤC TIÊU: Ra 3 video ngắn về 3 nỗi đau lớn nhất của khách tuần này
   HẠN: 3 ngày
   NGÂN SÁCH: 0đ
   RÀNG BUỘC: không lộ mặt, đúng bộ nhận diện
   XONG KHI: 3 video đạt từ 8 điểm, đã có gói bàn giao để đăng
   CẦN TÔI DUYỆT: kịch bản và gói đăng
   ```

2. Đọc bản kế hoạch tóm tắt, nhắn "duyệt".
3. Mỗi ngày mở ＠[CEO], nhắn `Tình hình thế nào?`, rồi duyệt những việc đang `CHỜ DUYỆT`. Các đoạn chat tự nhắn nhau. Khi app không cho nhắn: đoạn chat sẽ bảo bạn chuyển đúng một câu sang ＠[tên], ví dụ nhắn ＠[Nghiên cứu] `nhận phiếu <mã>`.

**Kết quả mong đợi:** chuỗi việc chạy đúng thứ tự: nỗi đau có link nguồn, kịch bản bảng 4 cột, hướng dẫn dựng, gói đăng. Mỗi khâu có phiếu việc, có điểm tự chấm và điểm chấm chéo.

Hết 3 ngày, CEO báo 4 chỉ số:

| Chỉ số | Ngưỡng đạt |
|---|---|
| Số lần bạn phải nhắn ngoài các cổng duyệt | Từ 0 đến 2 |
| Số việc đã làm mà không có phiếu | 0 |
| Điểm chấm chéo trung bình | Từ 8 |
| Số vòng sửa trung bình mỗi việc | Dưới 2 |

Nhân sự AI không tự đăng bài và không tự dựng video. Chúng để gói bàn giao trong `brain\ban-giao\`; người vận hành dùng ALL1 Browser hoặc ALL1 WorkFlow để thao tác, rồi báo lại link.

## 7. Bật lịch tự chạy (tuỳ chọn, 10 phút mỗi lịch)

Chỉ bật sau khi mục 6 đạt. Bật từng lịch một.

1. Nhắn CEO: `Đề xuất lịch nên bật trước.` CEO đọc 6 thông tin của lịch đó cho bạn duyệt.
2. Tạo lịch: nhờ CEO tạo ngay trong phiên, hoặc tự tạo: bấm **Scheduled** ở thanh bên, **New task**, chọn chạy trên máy này, chọn thư mục thương hiệu, dán câu lệnh CEO đưa, chọn giờ.
3. Bấm **Run now** để chạy thử một lần. App hỏi quyền thì trả lời và chọn luôn cho phép.

**Kết quả mong đợi:** lần chạy thử ghi đúng vào file nêu trong lịch, và `brain\doi-ngu\lich-chay.md` ghi lịch đó là `BẬT`.

Lịch chỉ chạy khi máy đang bật và app đang mở. Muốn máy không ngủ: bật **Keep computer awake** trong phần cài đặt của app. Lỡ giờ thì app chạy bù một lần khi máy thức.

## 8. Điều khiển từ điện thoại (tuỳ chọn, 5 phút)

1. Trong phiên của CEO trên máy tính, gõ `/remote-control`.
2. Mở app Claude trên điện thoại, đăng nhập cùng tài khoản, vào phần Code, chọn phiên đó.

**Kết quả mong đợi:** bạn nhắn CEO và duyệt việc từ điện thoại. Máy tính vẫn phải bật và app vẫn phải mở.

Muốn mọi phiên mới tự kết nối: bật **Connect new sessions to Remote Control** trong phần cài đặt Code của app.

## 9. Văn phòng trực quan (tuỳ chọn, cần Node, 15 phút)

1. Trong phiên của CEO, gõ `/all1-company:van-phong`.
2. Làm theo từng bước skill dẫn. Skill kiểm Node, mở văn phòng trong ngăn Browser của app, rồi chỉ bạn bấm khoảng 6 đến 8 chỗ trong lần đầu.

Bốn điều cần biết trước:

- Mở bằng địa chỉ thường thì văn phòng chỉ xem được. Muốn cài phần theo dõi và đổi cài đặt phải mở bằng địa chỉ có mã mà Pixel Agents in ra lúc khởi động. Skill sẽ chỉ chỗ lấy.
- Phần theo dõi là một hook ghi vào cấu hình Claude của cả máy, không riêng thư mục này. Nó tự sao lưu file cũ. Mọi phiên Claude Code trên máy đều gửi sự kiện về văn phòng đang chạy trên máy.
- Nhân sự hiện cạnh CEO trong lúc làm việc, nhãn là "Subtask: tên vai". Không ghim được mỗi vai một bàn.
- Bước mời theo dõi mức dùng trong Pixel Agents: bỏ qua.

**Kết quả mong đợi:** ngăn Browser hiện một văn phòng pixel. Khi CEO giao việc, một nhân vật mang nhãn tên vai xuất hiện cạnh CEO và làm việc.

Chi tiết và các giới hạn đã biết: `docs\04-van-phong-truc-quan.md`.

## 10. Kết nối Notion (tuỳ chọn)

1. Kết nối Notion cho app: bấm **Customize** hoặc **Plugins** ở thanh bên, mở phần connectors, thêm Notion.
2. Mở phiên mới, nhắn CEO: `Đồng bộ bộ não lên Notion.`

**Kết quả mong đợi:** CEO hỏi bạn trang Notion gốc, tạo cấu trúc, rồi đẩy nội dung lên. Đồng bộ một chiều: muốn sửa thì nhắn CEO, không sửa trên Notion.

## 11. Các lần app hỏi quyền

| App hỏi | Vì sao | Nên trả lời |
|---|---|---|
| Ghi vào thư mục `.claude` | Thư mục này chứa hồ sơ nhân sự và skill, được app bảo vệ | Cho phép khi bạn vừa duyệt việc đó. Từ chối khi bạn chưa duyệt gì |
| Sửa `CLAUDE.md` | Đây là luật chung | Chỉ cho phép khi chính bạn vừa yêu cầu đổi luật |
| Mở một trang web | Vai Nghiên cứu đọc trang công khai | Cho phép trang đó; chọn luôn cho phép nếu là nơi quét đã duyệt |
| Chạy một lệnh | CEO chép file hoặc xem ngày giờ. Vai `san-xuat`, nếu bạn đã bật, gọi phần mềm dựng | Đọc lệnh trước khi cho phép |
| Hỏi về hook, hoặc tin cậy cấu hình của thư mục | Công ty có hook ghi phiên trong `.claude\settings.json`. Hook chỉ chạy `.claude\hooks\ghi-phien.sh`, ghi sổ vào `brain\nhat-ky\phien-tu-dong.jsonl` | Cho phép nếu đúng thư mục công ty của bạn. Lạ thì mở file `ghi-phien.sh` đọc trước |

Nhân sự ghi vào `brain\` thì app không hỏi. Đó là chủ ý.

## 12. Cập nhật và gỡ

| Việc | Cách làm |
|---|---|
| Cập nhật bộ skill | Nhắn Claude `cập nhật plugin ALL1`. Claude tải bản mới nhất từ GitHub, so phiên bản, sao lưu bản cũ vào `~\.claude\all1-company-backup-<bản>-<ngày>`, rồi chép đè. Cài qua marketplace (cách C) thì Claude đưa bạn hai lệnh `claude plugin marketplace update all1` và `claude plugin update all1-company@all1` để chạy. Xong thì mở phiên mới |
| Quay lại bản cũ | Chép thư mục sao lưu đè vào `~\.claude\skills\all1-company` |
| Gỡ phần mềm ALL1 đã cài | Nhắn `gỡ phần mềm ALL1`. Chỉ xoá `%LOCALAPPDATA%\all1` và các dòng PATH nó đã thêm |
| Gỡ bộ skill | Xoá thư mục `~\.claude\skills\all1-company` |
| Gỡ một công ty | Xoá thư mục thương hiệu. Mọi dữ liệu nằm trong đó |
| Sao lưu một công ty | Chép cả thư mục thương hiệu |

Công ty đã dựng giữ nguyên bản skill lúc dựng. Sau khi cập nhật bộ skill, mở **phiên mới** trong từng thư mục thương hiệu và gõ `/all1-company:nang-cap`. Skill sao lưu, so từng file với bản gốc lúc dựng, rồi đưa bạn bảng thay đổi để duyệt. File thương hiệu đã tự sửa không bị ghi đè.

Nâng cấp xong, mở thêm một **phiên mới** để hook ghi phiên chạy: đầu phiên phải có dòng "Mã phiên này: …". Mở đoạn chat cho từng nhân sự bằng `/nhan-vai <tên đoạn chat>`; đoạn chat phòng cũ mở bằng `/vao-phong` thì đóng lại.

Nghi công ty bị thiếu file hoặc lệch sổ: gõ `/all1-company:kiem-tra`.

## 13. Khi có trục trặc

| Thấy gì | Làm gì |
|---|---|
| Gõ `/` không thấy `/all1-company:khoi-tao` | Kiểm đường dẫn ở mục 2, cách B. Thoát hẳn app rồi mở lại. Máy do công ty quản lý có thể chặn loại plugin này |
| `khoi-tao` báo không đọc được thư mục khuôn | Chụp nguyên văn đường dẫn nó đã thử, gửi lại theo mục 14 |
| Phiên mới không tự nhận là CEO | Nhắn `Đọc CLAUDE.md và cho tôi biết bạn là ai trong phiên này.` Vẫn không nhận: ghi lại theo mục 14 |
| CEO tự viết bài thay vì giao việc | Nhắn `Việc này của vai nào? Tạo phiếu và giao.` Ghi lại theo mục 14 |
| Nhân sự trả về số liệu không có nguồn | Nhắn CEO `Số này lấy ở đâu?` rồi yêu cầu ghi vào sổ bài học |
| Nhiều việc `KẸT` vì thiếu dữ liệu | Đúng thiết kế. Cấp dữ liệu vào đúng trang trong `brain\wiki\` qua CEO |
| App hỏi quyền quá nhiều khi nhân sự ghi `brain\` | Kiểm `.claude\settings.json` còn dòng `Edit(/brain/**)` không |
| Lịch không chạy | Máy có đang bật, app có đang mở không. Mở phiên của lần chạy đó, xem có đang chờ bạn cho phép gì không |
| `cai-dat` báo một phần `LỖI`, phần khác `OK` | Các phần OK đã dùng được. Nhắn `cài lại phần <tên phần>`. Vẫn lỗi: gửi nguyên văn dòng lỗi theo mục 14 |
| `cai-dat` không tải được tệp | Máy có thể chặn GitHub hoặc nodejs.org. Thử mạng khác, hoặc nhờ quản trị mạng mở hai trang đó |
| Đã cài xong mà lệnh vẫn báo thiếu `python` hay `ffmpeg` | Mở phiên mới. Vẫn thiếu: nhắn `kiểm máy` |
| Cài nhầm sang máy khác khi điều khiển từ xa | Phần mềm nằm trên máy đang chạy Claude. Xem tên máy ở dòng đầu bảng kiểm, rồi chạy `cai-dat` trên đúng máy |
| Tốn lượt dùng nhanh | Giảm số lần chạy của lịch trước. Nhiều vai ít việc: nhờ CEO đề xuất tắt bớt vai, rồi đóng đoạn chat của vai đó. Rồi nhắn CEO `Soát chi phí.` |
| Đầu phiên không thấy dòng "Mã phiên này" | Hook ghi phiên chưa chạy. Phiên mở trước khi có hook thì mở phiên mới. Vẫn không thấy: hook cần Git Bash. Nhắn `cài Git`, hoặc gõ `/all1-company:cai-dat` chọn mức 4 |
| `/nhan-vai` báo không có vai tên đó | Gõ lại đúng tên như cột "Đoạn chat" mà phiên vừa liệt kê |
| Tên đoạn chat không tự đổi thành `CEO` hay tên của vai | Hook chưa chạy. Tự đổi tên: chuột phải vào phiên ở thanh bên, chọn đổi tên |

## 14. Gửi lại kết quả thử

Mỗi chỗ vướng ghi 5 dòng:

```text
Mục và bước: [ví dụ: mục 3, bước 4]
Tôi đã gõ: [nguyên văn]
Tôi mong thấy: [chép từ "Kết quả mong đợi"]
Thực tế thấy: [nguyên văn câu trả lời hoặc thông báo lỗi]
Ảnh chụp màn hình: [có hoặc không]
```

Kèm thêm: hệ điều hành, phiên bản app Claude Desktop, gói Claude đang dùng, và bạn cài theo cách A, B hay C.

## 15. Bật vai module theo loại hình doanh nghiệp (sau khi xong mục 6)

1. Nhắn CEO: `Đề xuất đội hình theo mẫu doanh nghiệp.`
2. CEO chọn một trong 6 mẫu trong `brain\doi-ngu\mau-doanh-nghiep\` và đề xuất tối đa 3 vai module, mỗi vai kèm một câu căn cứ từ hồ sơ của bạn. Nhắn "duyệt" hoặc nói cần đổi gì.
3. Gõ `/all1-company:them-nhan-su` để bật vai đứng đầu. Mỗi lần một vai.
4. Mở phiên mới, nhắn CEO: `Huấn luyện vai <tên vai>.`

Skill sẽ hỏi bạn vai mới vào phòng nào: một phòng đang có, hoặc lập phòng mới với trưởng phòng riêng. Số phòng không giới hạn. Một phòng quá tải thì nhắn `Tách phòng <tên phòng>` khi chạy `/all1-company:them-nhan-su`.

**Kết quả mong đợi:** `.claude\agents\` có thêm một file hồ sơ, `.claude\skills\` có thêm các skill của vai đó, `brain\doi-ngu\bots.md` ghi vai đó `BẬT` và ghi vai đó ở đúng một phòng trong bảng "Phòng ban".

Hai vai cần chuẩn bị nhiều hơn:

| Vai | Cần trước khi bật |
|---|---|
| `web-seo` | Quyền quản trị website hoặc hồ sơ doanh nghiệp trên Google |
| `san-xuat` | Phần mềm dựng: gõ `/all1-company:cai-dat`, chọn mức 3 và nhận thêm `zerotts`. Đây là vai duy nhất chạy lệnh trên máy; app sẽ hỏi bạn ở mỗi lệnh. Đường dựng chưa được chạy thử: dựng thử một video trước khi dùng cho khách |

Khi một vai thiếu skill cho một loại việc, nhắn CEO: `Tìm skill bổ sung cho việc <tên việc>.` CEO tra `brain\doi-ngu\kho-skill-ngoai.md`, thẩm định, rồi đề xuất. Mọi thứ cần cài thêm là bạn tự cài sau khi duyệt.

## 16. Cây đoạn chat: thư mục thương hiệu, phòng, thành viên, tác vụ (từ bản 0.11.0, bắt buộc)

Nguyên tắc của công ty, giống thanh bên mẫu `tuvihomnay.com → Phòng Dev → Code → Tác vụ xử lý`:

```
Thanh bên của app, xếp theo thư mục; ví dụ khi bật 6 vai lõi
ALL1VN                                thư mục thương hiệu
├─ CEO                                đoạn chat; chủ làm việc ở đây
├─ Phòng Chiến lược và Nội dung       đoạn chat phòng, chính là Leader
│  ├─ Nghiên cứu                      đoạn chat con, thành viên
│  │  └─ tác vụ quét nỗi đau          tác vụ của thành viên
│  ├─ Content
│  │  └─ tác vụ viết kịch bản
│  └─ Social
└─ Phòng Hình ảnh và Video            phòng một người, Media làm hết
   └─ tác vụ bộ nhận diện
```

- Thư mục thương hiệu là gốc. Thanh bên xếp theo thư mục; không dùng nhóm tự đặt.
- **Mỗi phòng là một đoạn chat `Phòng <tên phòng>`, và chính là trưởng phòng.** Ví dụ ＠[Phòng Chiến lược và Nội dung] là Leader.
- **Thành viên là đoạn chat con** do đoạn chat phòng mở, nằm thụt dưới phòng. App báo cho đoạn chat phòng khi thành viên làm xong một lượt.
- **Tác vụ nằm dưới từng thành viên.** Khi làm phiếu, thành viên sinh tác vụ mang đúng tên vai của mình. Không ai sinh tác vụ của vai khác.

**Đoạn chat tự mở.** Khi đội hình được duyệt, `khoi-tao` làm theo skill `mo-doan-chat`:

1. Mở đoạn chat ＠[CEO] và đoạn chat `Phòng <tên phòng>` cho từng phòng, rồi tách ra cho nằm ngay dưới thư mục thương hiệu.
2. Mỗi đoạn chat phòng nhận vai xong tự mở đoạn chat con cho thành viên, ví dụ `Nghiên cứu`, `Content`, `Social`, với dòng đầu `/nhan-vai <tên>`.
3. Đặt bộ não theo cột "Bộ não" nếu app cho phép. App có thể hỏi bạn cho phép khi đổi sang bộ não đắt hơn.

Bật thêm vai bằng `/all1-company:them-nhan-su`, hay nâng cấp bằng `/all1-company:nang-cap`, cũng tự mở đoạn chat còn thiếu. Công ty từng có nhóm `Điều hành` hay `Phòng …` trên thanh bên do bản trước tạo: skill hỏi bạn chuyển đoạn chat ra khỏi nhóm; xoá nhóm thì bạn tự làm.

**Làm tay**, khi chạy bằng dòng lệnh hoặc app chưa cho phép: cho thanh bên xếp theo thư mục; mở mỗi phòng một phiên mới ở đúng thư mục công ty, gõ dòng đầu `/nhan-vai Phòng <tên phòng>`; thành viên thì nhờ đoạn chat phòng mở.

**Kết quả mong đợi:** thanh bên giống cây ở trên. `brain\doi-ngu\so-phien.md` có một dòng `ĐANG DÙNG` cho mỗi đoạn chat, kèm mã phiên và ô "Nằm dưới".

**Việc chạy thế nào:** ＠[CEO] tạo phiếu phòng, nhắn ＠[Phòng Chiến lược và Nội dung]. Đoạn chat phòng chia phiếu con, nhắn ＠[Nghiên cứu] và ＠[Content]. Mỗi người sinh tác vụ của mình để làm, ví dụ dưới ＠[Nghiên cứu] hiện "tác vụ quét nỗi đau". Làm xong nhắn đoạn chat phòng chấm. Đoạn chat phòng gộp, nhắn ＠[CEO]. Tin nhắn chỉ là lời báo; việc thật nằm trong phiếu.

**Gọi tên khi điều phối.** Đoạn chat và nhân sự luôn được viết ＠[tên]. Bạn cũng viết như vậy để đội hiểu đúng bạn nói ai.

**Nhiều thương hiệu trên cùng máy.** Hai thương hiệu có thể cùng có đoạn chat `Phòng Chiến lược và Nội dung` hay `Social`. Vì vậy mỗi đoạn chat được ghi **địa chỉ nhắn** (mã `local_…` của app) vào `brain\doi-ngu\so-phien.md` của đúng thư mục thương hiệu, ngay khi mở. Đội luôn nhắn theo địa chỉ đó, không nhắn theo tên. Đoạn chat cũ nằm ở bảng "Đoạn chat đã lưu trữ" và không được nhắn tới. Nghi nhắn nhầm: gõ `/all1-company:kiem-tra`, mục "Địa chỉ nhắn".

Gói Pro: mỗi đoạn chat tốn lượt dùng riêng. Bật ít vai hơn, không gộp hai vai vào một đoạn chat.
