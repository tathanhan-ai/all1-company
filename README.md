# ALL1 Company

<p align="center"><img src="plugins/all1-company/.claude-plugin/icon.jpg" alt="ALL1" width="180"></p>

Plugin cho Claude Code dựng một **công ty AI xây dựng thương hiệu**: một CEO AI điều phối đội nhân sự AI theo vai, có bộ não chung bằng file Markdown, cổng duyệt cho mọi việc chi tiền hay đăng công khai. Dựng một lần cho mỗi thương hiệu, dùng lại cho thương hiệu khác.

**Tình trạng: bản 0.14.0.** Đội hỏi và xin duyệt bằng biểu mẫu chọn đáp án của app, không gửi dãy câu hỏi dài. Phiếu con mang mã phiếu phòng cha cộng một chữ (ví dụ `261130-09a`) để không trùng mã khi nhiều đoạn chat cùng tạo phiếu; hook báo giờ hiện tại ở mỗi lượt nhắn. Thư mục thương hiệu chứa ＠[CEO] và đoạn chat của từng phòng; đoạn chat phòng chính là trưởng phòng; thành viên là đoạn chat con dưới phòng; tác vụ nằm dưới từng thành viên. Đội được duyệt thì đoạn chat tự mở; sổ phiên lưu địa chỉ nhắn của từng đoạn chat để gọi đúng khi có nhiều thương hiệu. Đã chạy thật trên Windows Server 2022: cài đặt, cập nhật plugin, tự mở cây đoạn chat và hook ghi phiên ở văn phòng ALL1.VN. Chưa chạy thử trọn: huấn luyện đội, một mục tiêu thật, hai thương hiệu trên một máy. `claude plugin validate` chưa chạy lại từ bản 0.7.0.

| Tài liệu | Dùng khi |
|---|---|
| [Danh sách skill chia theo nhóm](docs/00-danh-sach-skill.md) | Muốn biết có skill gì |
| [Hướng dẫn sử dụng từng bước](HUONG-DAN-MAY-SACH.md) | Cài, dựng công ty, đưa đội vào việc, nhiều thương hiệu, khắc phục trục trặc; mỗi bước có kết quả mong đợi |
| [Rà soát: còn thiếu, còn yếu](docs/06-ra-soat-va-bo-sung.md) | Biết trước chỗ dễ vấp |

---

## 1. Cài trên máy mới (khoảng 5 phút)

Cần: app Claude Desktop, tài khoản Claude gói trả phí, tài khoản GitHub xem được repo này. **Không cần** cài trước Git, Node, Python hay quyền quản trị.

### Cách A: nhờ Claude cài (nên dùng)

Mở app Claude Desktop, tab **Code**, mở một thư mục bất kỳ, dán đoạn này và gửi:

```text
Cài giúp tôi plugin ALL1 Company: tải bản ZIP của nhánh main từ https://github.com/tathanhan-ai/all1-company, chép thư mục plugins/all1-company vào ~/.claude/skills/all1-company (có bản cũ thì sao lưu trước), rồi đọc skills/cai-dat/SKILL.md trong đó và làm theo: kiểm máy, hỏi tôi một lần chọn mức cài, tôi đồng ý thì chạy script cài. Tôi tự đăng nhập GitHub.
```

Claude hỏi bạn **một lần** chọn mức cài phần mềm (bảng "Mức cài phần mềm" bên dưới). Nhắn "có" là xong. Sau đó mở **phiên mới**, gõ `/all1`: phải thấy 8 lệnh bắt đầu bằng `/all1-company:`.

Repo đang để riêng tư nên cần đăng nhập GitHub. Claude đưa lệnh `gh auth login`, bạn tự làm theo trên trình duyệt. Không dán mật khẩu hay mã vào chat.

### Cách B: tự tải ZIP, không cần dòng lệnh

1. Đăng nhập GitHub trên trình duyệt, mở repo, bấm **Code** rồi **Download ZIP**. Giải nén.
2. Trong thư mục vừa giải nén, chép cả thư mục `plugins\all1-company` vào `C:\Users\<tên của bạn>\.claude\skills\`. Chưa có thư mục `skills` thì tạo mới.
3. Kiểm: file `C:\Users\<tên của bạn>\.claude\skills\all1-company\.claude-plugin\plugin.json` phải tồn tại.
4. Mở tab **Code**, tạo phiên mới, gõ `/all1`. Cần phần mềm thì gõ tiếp `/all1-company:cai-dat`.

### Cách C: cài qua marketplace, cho người quen dòng lệnh

```powershell
gh auth login
```

```powershell
gh auth setup-git
```

```powershell
claude plugin marketplace add tathanhan-ai/all1-company
```

```powershell
claude plugin install all1-company@all1
```

### Mức cài phần mềm

Gõ `/all1-company:cai-dat` bất cứ lúc nào. Claude kiểm máy, hỏi một lần, rồi tự tải từ trang chính thức, kiểm mã SHA256 từng tệp, cài vào `%LOCALAPPDATA%\all1` (macOS, Linux: `~/.all1`). Không cần winget, không cần quyền quản trị, không phải khởi động lại app. Phần máy đã có thì dùng lại.

| Mức | Cài gì | Dùng cho |
|---|---|---|
| 0 | Không cài gì | Chỉ dựng và chạy công ty AI, máy đã có Git (hook ghi phiên cần Git Bash) |
| 1 | Node.js | Văn phòng pixel |
| 2 | FFmpeg, Python 3.12 riêng, thư viện cơ bản | Video cơ bản, nén video khi đăng |
| 3 | Mức 2, thêm thư viện đầy đủ và Node.js | `autovideo` đến video hoàn chỉnh, vai `san-xuat` |
| 4 | Mức 3, thêm Git và GitHub CLI | Máy chưa có Git; cập nhật qua Git, cài kiểu marketplace |

Bạn chỉ tự làm hai việc khi cần: đăng nhập GitHub (`gh auth login`) và đặt khoá Gemini cho `autovideo`. Claude đưa đúng lệnh.

Đang điều khiển máy từ xa (Remote Desktop): phần mềm cài lên máy đang chạy Claude. Claude in tên máy đó trước khi cài.

### Cập nhật và gỡ

| Việc | Nhắn Claude |
|---|---|
| Cập nhật plugin lên bản mới | `cập nhật plugin ALL1`. Claude tải bản mới, sao lưu bản cũ vào `~/.claude/all1-company-backup-<bản>-<ngày>`, rồi chép đè. Cài qua marketplace thì Claude đưa lệnh `claude plugin update` để bạn chạy |
| Cập nhật một công ty đã dựng | Sau khi cập nhật plugin, mở **phiên mới** trong thư mục công ty, gõ `/all1-company:nang-cap`, duyệt bảng thay đổi. Skill tự mở đoạn chat còn thiếu; đoạn chat đang mở chỉ đọc luật mới khi mở lại |
| Kiểm máy còn thiếu gì | `kiểm máy` hoặc `/all1-company:cai-dat` |
| Gỡ phần mềm ALL1 đã cài | `gỡ phần mềm ALL1`. Chỉ xoá thư mục ALL1 tự tạo, không đụng phần mềm khác |

## 2. Dùng thế nào

### Dựng công ty cho một thương hiệu

1. Tạo một thư mục trống, ví dụ `D:\CongTyAI\ten-thuong-hieu`. Mỗi thương hiệu một thư mục.
2. Mở thư mục đó trong tab Code, gõ `/all1-company:khoi-tao`.
3. Trả lời 6 lượt câu hỏi (30 đến 40 phút), duyệt hồ sơ doanh nghiệp và đội hình.
4. Dựng xong, `khoi-tao` **tự mở đoạn chat cho cả đội** theo cây ở mục 4: ＠[CEO] và đoạn chat `Phòng <tên phòng>` nằm ngay dưới thư mục thương hiệu; mỗi đoạn chat phòng tự mở đoạn chat con cho thành viên của mình. Địa chỉ nhắn của từng đoạn chat được ghi vào sổ phiên.
5. Không có công cụ mở phiên (chạy bằng dòng lệnh): mở tay mỗi phòng một phiên mới, gõ `/nhan-vai Phòng <tên phòng>`; thành viên thì mở từ đoạn chat phòng. Chi tiết: mục 5 và 17 của [HUONG-DAN-MAY-SACH.md](HUONG-DAN-MAY-SACH.md).
6. Mở ＠[CEO], nhắn `Bắt đầu bước 4.` CEO dẫn tiếp: nạp bộ não, huấn luyện từng vai bằng phiếu và tin nhắn, 4 bài kiểm (2 đến 4 giờ, chia nhiều buổi).
7. Giao mục tiêu đầu tiên. Bật thêm vai bằng `/all1-company:them-nhan-su`, mỗi lần một vai.

### Câu nhắn CEO thường dùng

| Bạn nhắn | CEO làm |
|---|---|
| `Mục tiêu: <mô tả>, trong <số ngày>` | Chia thành chuỗi phiếu việc, giao đúng vai |
| `Tình hình thế nào` | Báo cáo việc xong, kẹt, chờ duyệt |
| `Duyệt <mã phiếu>` | Ghi lời duyệt, mở việc kế tiếp |
| `Sửa <mã phiếu>: <chỗ cần sửa>` | Trả việc về cho người làm |
| `Đề xuất đội hình theo mẫu doanh nghiệp` | Chọn 1 trong 6 mẫu, đề xuất vai nên bật |
| `Tìm skill bổ sung cho việc <tên việc>` | Tra kho skill đã thẩm định, đề xuất |
| `Mở đoạn chat cho đội` | Mở đoạn chat còn thiếu theo cây, ghi địa chỉ nhắn vào sổ phiên |
| `Phiếu <mã> do ai làm?` | Đọc phiếu và sổ phiên, trả lời theo dạng ＠[Phòng Chiến lược và Nội dung] giao, ＠[Nghiên cứu] làm |

### Làm việc ngay, không cần dựng công ty

| Lệnh | Việc | Cần cài thêm |
|---|---|---|
| `/all1-company:autovideo` | Làm video AI từ video mẫu hoặc ý tưởng: kịch bản, dự toán, prompt, dựng, kiểm | `/all1-company:cai-dat` mức 2 hoặc 3. Chi tiết: [CAI-DAT.md](plugins/all1-company/skills/autovideo/CAI-DAT.md) |
| `/all1-company:tta-flow` | Lên kịch bản theo `autovideo`, nạp bảng cảnh và điều khiển app **TTA VideoFlow** qua MCP `tta-videoflow` (đã tích hợp sẵn trong gói) | `/all1-company:cai-dat` phần `videoflow` |
| `/all1-company:dang-da-kenh-tu-dong` | Soạn caption, hẹn giờ, đăng nhiều kênh sau khi bạn duyệt bảng | Claude in Chrome; ffmpeg nếu phải nén video |

### Các lệnh còn lại

| Lệnh | Dùng khi |
|---|---|
| `/all1-company:cai-dat` | Máy thiếu phần mềm, cập nhật plugin, gỡ phần đã cài |
| `/all1-company:them-nhan-su` | Bật thêm một vai cho công ty đang chạy |
| `/all1-company:kiem-tra` | Nghi công ty thiếu file, lệch sổ, hoặc vừa dựng xong |
| `/all1-company:nang-cap` | Gói có bản mới, muốn cập nhật công ty mà không mất phần đã sửa |
| `/all1-company:van-phong` | Xem đội làm việc trong văn phòng pixel (cần Node, mức 1) |
| `/nhan-vai <tên đoạn chat>` | Lệnh của công ty, gõ ở dòng đầu một phiên mới: biến phiên đó thành đoạn chat của một nhân sự, ví dụ ＠[Nghiên cứu] |

## 3. Skill theo nhóm

Tổng 93 skill. Danh sách đầy đủ kèm "dùng khi nào": **[docs/00-danh-sach-skill.md](docs/00-danh-sach-skill.md)**.

| Nhóm | Vai | Số skill | Bật sẵn |
|---|---|---|---|
| Lệnh bạn tự gõ | | 8 | Có |
| Điều hành | CEO AI, trưởng phòng và nhận vai (dùng chung) | 16 | Có |
| Chiến lược và nghiên cứu | Leader, Nghiên cứu | 10 | Có |
| Nội dung và hình ảnh | Content, Media | 8 | Có |
| Chăm sóc mạng xã hội | Social (kèm skill bàn giao dùng chung) | 6 | Có |
| Seeding minh bạch | Seeding | 5 | Khi bật vai |
| Quảng cáo | Facebook, TikTok, Google | 12 | Khi bật vai |
| Bán hàng và sản phẩm | Sale & CSKH, Sản phẩm & Đào tạo | 10 | Khi bật vai |
| Số liệu và hệ thống | Số liệu, Tech | 8 | Khi bật vai |
| Web và dựng video | Web & Tìm kiếm, Sản xuất video | 10 | Khi bật vai |

### Chọn đội theo loại hình doanh nghiệp

| Mẫu | Vai nên bật đầu tiên |
|---|---|
| [Bán hàng online](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/ban-hang-online.md) | Sale & CSKH, Sản phẩm, Seeding |
| [Dịch vụ địa phương](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/dich-vu-dia-phuong.md) | Web & Tìm kiếm, Sale, Seeding |
| [Ăn uống](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/an-uong.md) | Web & Tìm kiếm, Seeding, Sale |
| [Giáo dục và chuyên gia](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/giao-duc-chuyen-gia.md) | Sản phẩm, Sale, Seeding |
| [Dịch vụ cho doanh nghiệp](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/b2b-dich-vu.md) | Sản phẩm, Web, Sale |
| [Phần mềm và ứng dụng](plugins/all1-company/templates/brain/doi-ngu/mau-doanh-nghiep/phan-mem-ung-dung.md) | Sản phẩm, Sale, Web |

## 4. Mô hình

Giống thanh bên mẫu `tuvihomnay.com → Phòng Dev → Code → Tác vụ xử lý`: thư mục thương hiệu là gốc, mỗi phòng là một đoạn chat và chính là trưởng phòng, thành viên là đoạn chat con nằm dưới phòng, tác vụ nằm dưới từng thành viên.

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

Việc đi theo ba tầng: bạn ⇄ ＠[CEO] ⇄ ＠[trưởng phòng] ⇄ ＠[thành viên]. CEO giao phiếu phòng cho trưởng phòng; trưởng phòng chia phiếu con, nhắn từng thành viên; mỗi người sinh tác vụ của mình để làm, xong thì nhắn người chấm.

Ví dụ khi bật đủ vai: Chiến lược và Nội dung (Leader: Nghiên cứu, Content, Social, [Seeding]) · Hình ảnh và Video (Media: [Sản xuất video]) · Kinh doanh ([Sản phẩm]: [Sale]) · Quảng cáo và Số liệu ([Số liệu]: [3 vai quảng cáo]) · Kỹ thuật ([Tech]: [Web]). `[ ]` là vai bật theo từng thương hiệu.

- **Ba tầng.** CEO giao phiếu phòng cho trưởng phòng. Trưởng phòng chia việc, chọn người, chấm, gộp; CEO chỉ đọc bản gộp.
- **Cây đoạn chat (từ 0.11.0, nguyên tắc cố định).** Thư mục thương hiệu chứa ＠[CEO] và đoạn chat `Phòng <tên phòng>` của từng phòng; đoạn chat phòng chính là trưởng phòng. Thành viên là đoạn chat con do đoạn chat phòng mở, nằm dưới phòng. Khi làm phiếu, mỗi đoạn chat sinh tác vụ mang đúng tên vai của mình, ví dụ ＠[Nghiên cứu] sinh tác vụ `nghien-cuu`; không sinh tác vụ của vai khác. Không dùng nhóm tự đặt trên thanh bên. CEO giao phiếu phòng cho ＠[Phòng …]; đoạn chat phòng giao phiếu con cho ＠[thành viên]; người làm xong nhắn ＠[người chấm].
- **Mã phiếu (từ 0.13.0).** Phiếu phòng và phiếu lẻ do CEO cấp, dạng `261130-09`. Phiếu con mang mã phiếu cha cộng một chữ, dạng `261130-09a`, `261130-09b`, do đoạn chat phòng cấp. Mỗi dãy mã chỉ có một người cấp nên nhiều đoạn chat tạo phiếu cùng lúc không trùng. Hook báo giờ hiện tại ở mỗi lượt nhắn để nhật ký phiếu ghi đúng giờ.
- **Hỏi bằng biểu mẫu (từ 0.14.0).** Khi cần bạn trả lời hay duyệt, đội dùng biểu mẫu chọn đáp án của app: mỗi lần tối đa 4 câu, mỗi câu vài lựa chọn, phương án đề xuất đứng đầu, luôn có ô "Khác" để bạn gõ. Duyệt một việc thì bấm `Duyệt <mã phiếu>`, `Sửa` hoặc `Huỷ`.
- **Gọi tên khi điều phối.** Tin nhắn cho bạn, tin nhắn giữa các đoạn chat và nhật ký phiếu luôn viết ＠[CEO], ＠[Phòng Chiến lược và Nội dung], ＠[Nghiên cứu]. Tin nhắn chỉ là lời báo; việc thật nằm trong phiếu.
- **Sổ phiên.** `brain/doi-ngu/so-phien.md` ghi thương hiệu, thư mục, và mỗi đoạn chat: tên, nằm dưới đâu, vai, **địa chỉ nhắn**, bộ não; đoạn chat cũ chuyển sang bảng đã lưu trữ. Nhắn một đoạn chat luôn gửi tới ô "Địa chỉ nhắn" (mã `local_…` của app) trong `brain/doi-ngu/so-phien.md` của đúng thư mục thương hiệu, không gửi bằng tên, vì nhiều thương hiệu trên cùng máy có thể có đoạn chat trùng tên. Hook tự ghi đoạn chat nào sinh tác vụ nào cho phiếu nào vào `brain/nhat-ky/phien-tu-dong.jsonl`, không lưu nội dung tin nhắn.
- **Phòng ban do bạn quyết**, không giới hạn số phòng. `de-xuat-doi-hinh` đề xuất theo mẫu doanh nghiệp; `/all1-company:them-nhan-su` thêm phòng, chuyển vai, tách phòng.
- **Bộ não theo độ khó việc.** Vai chấm kỹ, lập kế hoạch, suy luận nhiều bước dùng Opus (Leader, Tech, Sản phẩm, Số liệu, Nghiên cứu). Vai làm theo khuôn dùng Sonnet. Việc lặp, nhanh dùng Haiku (Social, 3 vai quảng cáo).
- Các vai tự phối hợp, bạn không phải nhắc. Qua CEO: bản chung cho mỗi mục tiêu, bàn tối đa 2 vòng trước khi làm, ghi lời bàn giao, hỏi ngược khi không dùng được, rút kinh nghiệm khi đóng.
- CEO tự chọn mô hình (Opus, Sonnet, Haiku) cho từng việc, ghi điểm theo mô hình, đề xuất nâng hạ khi đủ số liệu; đổi lâu dài thì chờ bạn duyệt.
- Kiểm 3 lớp: tự chấm, chấm chéo từ 8 điểm, chủ duyệt.
- Nhân sự AI soạn sẵn, người chốt. Chi tiền, đăng bài, nhắn khách, xoá dữ liệu luôn chờ chủ.
- Seeding chỉ ở dạng minh bạch. Không có skill cho tài khoản giả, đánh giá giả, né chống spam.
- ALL1 Browser, WorkFlow, Chat là phần thực thi, hiện bàn giao bằng file. Chuẩn nối đề xuất: [docs/03](docs/03-hop-dong-tich-hop-all1.md).

## 5. Cần biết trước khi dùng

- Đã chạy thật: cài đặt, cập nhật plugin, tự mở cây đoạn chat, hook ghi phiên. Chưa chạy thử trọn: huấn luyện đội, một mục tiêu thật, hai thương hiệu trên một máy, văn phòng trực quan với cây đoạn chat.
- Mỗi đoạn chat nạp luật và skill riêng, nên nhiều nhân sự thì tốn lượt dùng hơn hẳn một phiên. Gói Pro nên bật ít vai hơn.
- Tác vụ của một vai chạy đúng công cụ ghi ở dòng `tools:` trong hồ sơ vai. Bản thân đoạn chat thì khởi động bằng hồ sơ `ceo`, nên giới hạn công cụ ở đoạn chat là luật, không phải khoá; việc cần công cụ nên để tác vụ của vai làm.
- Hook ghi phiên cần Git Bash trên Windows. Thiếu thì hook báo lỗi nhưng không chặn việc; khi đó tên đoạn chat phải đặt tay.
- Vai `san-xuat` và lệnh `autovideo` chạy lệnh trên máy. App sẽ hỏi quyền; đọc lệnh trước khi cho phép.
- Đăng tự động bằng trình duyệt có thể khiến nền tảng hạn chế tài khoản. Thử với kênh phụ trước.
- Âm thanh trong `autovideo` lấy từ Mixkit; Remotion tính phí với công ty trên 3 người. Xem [THIRD-PARTY-NOTICES.md](plugins/all1-company/THIRD-PARTY-NOTICES.md).
- Chưa có skill cho Shopee, Zalo OA chăm khách, livestream.
- Gói chưa chọn giấy phép phát hành.

## 6. Cấu trúc repo

```
.claude-plugin/marketplace.json     marketplace tên all1
plugins/all1-company/
  skills/                           8 lệnh plugin
  templates/                        khuôn công ty: luật chung, 16 hồ sơ vai, skill, bộ não, sơ đồ phòng ban, hook ghi phiên
docs/                               00 danh sách skill, 01 nghiên cứu, 02 mô hình,
                                    03 chuẩn nối ALL1, 04 văn phòng, 05 triển khai 14 ngày,
                                    06 rà soát, 07 sàng lọc skill ngoài
HUONG-DAN-MAY-SACH.md
```

## 7. Sửa gói

Sau mỗi lần sửa:

```powershell
claude plugin validate .
```

```powershell
claude plugin validate ./plugins/all1-company
```

File luật chung trong khuôn tên là `LUAT-CHUNG.md`, không phải `CLAUDE.md`, để Claude Code không coi nó là luật của thư mục gói.
