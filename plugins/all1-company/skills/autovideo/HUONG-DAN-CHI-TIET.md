# Autovideo: hướng dẫn chi tiết (bản đầy đủ)

Bản ngắn để xem nhanh nằm ở `HUONG-DAN-SU-DUNG.md`. File này là bản đầy đủ: từ điển, từng bước chi tiết, sự cố, tùy chỉnh, thư mục dự án.

## Đọc trước 1 phút
Autovideo là một "trợ lý đạo diễn" nằm trong agent (trợ lý AI) của bạn. Bạn nói ý muốn làm video, nó làm lần lượt từng bước và **dừng lại hỏi bạn ở 4 chỗ (gọi là cổng) trước khi tốn tiền**. Bạn không cần biết kỹ thuật. Bạn chỉ làm 4 việc: **nói muốn gì, trả lời câu hỏi, bấm duyệt, đăng nhập công cụ**.
Có hai lối đi, chọn một:
- **Lối A: video mới tinh** (bạn chỉ có ý tưởng hoặc sản phẩm).
- **Lối B: video từ mẫu có sẵn** (bạn có một video muốn làm giống).

Bốn cổng, nói đơn giản:
| Cổng | Nó hỏi bạn | Bạn trả lời |
|---|---|---|
| 1 | "Mình làm theo hướng này nhé?" | "ok" hoặc sửa |
| 2 | "Lời thoại, các cảnh và chi phí như vậy được chưa?" | "OK làm" thì mới bắt đầu tốn tiền |
| 3 | "Xem thử một cảnh, đạt chưa?" | "đạt, làm tiếp" hoặc nói chỗ chưa ưng |
| 4 | "Video xong rồi, bạn thấy sao?" | nhận xét theo giây để sửa |

## Từ điển 1 phút
| Từ | Nghĩa |
|---|---|
| **Agent** | Ứng dụng chat AI chạy trên máy bạn và làm việc thay bạn (Claude Code, Codex, Antigravity…). |
| **Skill** | Gói hướng dẫn cho agent. Autovideo là một skill: chép vào thư mục skills là agent biết cách làm video. |
| **Công cụ** (Flow, Kling, Seedance, Higgsfield…) | Website/ứng dụng tạo ảnh hoặc video bằng AI. Có tài khoản riêng, thường tính phí theo hạn mức hoặc tín dụng. |
| **Câu mô tả (prompt)** | Đoạn chữ mô tả hình/cảnh gửi cho công cụ. Agent viết giúp bạn. |
| **Clip** | Một đoạn video ngắn (vài giây đến chục giây) do công cụ tạo. Video hoàn chỉnh ghép từ nhiều clip. |
| **Khung đầu** | Bức ảnh đầu tiên của một clip; công cụ làm clip bắt đầu từ ảnh này. |
| **Hook** | 3 giây đầu video, làm người xem muốn xem tiếp. |
| **Tín dụng / hạn mức** | "Tiền" của công cụ: mỗi ảnh/clip tốn một phần. Agent luôn báo số trước khi tốn. |

## 0. Chuẩn bị một lần (lần đầu mất khoảng 30–90 phút, phần lớn là chờ tải)
1. **Có và mở agent.** Agent là ứng dụng chat AI chạy trên máy bạn. Chưa có thì cài một trong ba (Claude Code của Anthropic, Codex của OpenAI, Antigravity của Google) theo hướng dẫn trên trang chính thức của hãng; tùy hãng mà cần tài khoản và có thể phải trả phí.
2. **Cài skill**: chép cả thư mục `autovideo` vào thư mục skills của agent (chưa có thư mục `skills` thì tự tạo), rồi tắt và mở lại agent. Ví dụ Claude Code trên Windows: `C:\Users\<tên bạn>\.claude\skills\autovideo\` (`.claude` là thư mục ẩn: bật "Hiện mục ẩn" trong File Explorer). **Cách kiểm đã nhận skill:** gõ "Autovideo là gì?"; ra hai bản giới thiệu và hướng dẫn là xong.

   | Agent | Chép vào (dùng cho mọi dự án) | Chỉ trong một dự án |
   |---|---|---|
   | Claude Code | `~/.claude/skills/autovideo/` | `.claude/skills/autovideo/` |
   | Codex (OpenAI) | `~/.codex/skills/autovideo/` | xem tài liệu Codex |
   | Antigravity (Google) | `~/.gemini/antigravity/skills/autovideo/` | `.agent/skills/autovideo/` |

   Đường dẫn tra từ tài liệu công khai ngày 15/10/2026 và có thể đổi; không nhận skill thì xem tài liệu của agent đó.
3. **Cài công cụ trên máy**: gõ cho agent *"Kiểm máy giúp tôi và chỉ từng bước cài phần thiếu."* (Agent sẽ xin phép chạy lệnh; bạn đồng ý.) Nó làm theo `CAI-DAT.md` (bản đầy đủ, lệnh cho Windows, macOS, Linux). **Lối A mà chỉ cần lập kế hoạch và viết câu mô tả thì bỏ qua bước này. Lối B (có video mẫu) hoặc cần dựng video thì cần tối thiểu mức B trong `CAI-DAT.md`.**
4. **Có tài khoản công cụ tạo ảnh/video** (Flow, Kling, Seedance, Higgsfield hoặc công cụ khác) và đã đăng nhập sẵn trong trình duyệt (Chrome hoặc Edge). **Chưa có công cụ nào?** Cứ nói "tôi chưa có công cụ nào": agent đề xuất vài lựa chọn kèm ưu nhược, hoặc dạng hoạt hình dựng bằng code gần như không tốn phí. Giá các công cụ đổi liên tục nên tài liệu không ghi số; agent đọc giá và số dư thật rồi báo bạn trước khi tốn.

## Lối A. Làm video MỚI TINH
**Bước 1. Nói bạn muốn gì.** Gõ `/autovideo` và 1–2 câu: làm cho cái gì, để làm gì, đăng ở đâu. (Agent nào không có lệnh gạch chéo thì nói "Dùng Autovideo để …".)
> `/autovideo Làm video giới thiệu nồi cơm điện này cho TikTok, khoảng 40 giây.`
> `/autovideo Làm video quảng cáo khóa học trang điểm, nhân vật nói thẳng với khán giả.`

**Bước 2. Trả lời các câu hỏi.** Agent hỏi **một tin duy nhất** (sản phẩm, khán giả, khổ dọc hay ngang, độ dài, có người nói không, công cụ bạn có…). Mỗi câu đều có đề xuất sẵn, bạn đồng ý thì gõ "ok", muốn đổi thì nói chỗ đổi.

**Bước 3. Cổng 1: chốt hướng.** Agent đưa bản tóm tắt: dạng video, phong cách hình ảnh, ý chính. Bạn: "ok" hoặc sửa.

**Bước 4. Đưa nguyên liệu.** Gửi ảnh nhân vật của bạn (nếu có), ảnh sản phẩm (cả mặt sau), logo. **Cách gửi file:** kéo thả vào khung chat (ứng dụng có giao diện) hoặc dán đường dẫn đầy đủ của file, ví dụ `D:\anh\tra.jpg` (cửa sổ lệnh). Chưa có nhân vật thì nói "tạo nhân vật mới": agent tạo vài ảnh, bạn chọn bằng cách nói số ("chọn ảnh 3").

**Bước 5. Cổng 2: duyệt lời thoại, bảng cảnh và chi phí.** Đây là cổng quan trọng nhất. Bạn sẽ thấy lời thoại, danh sách các cảnh (hình gì, làm gì, nói gì) và số tiền dự kiến (đã cộng khoảng 20% để làm lại clip hỏng). Đọc to lời thoại một lần: sửa chữ thì rẻ, sửa clip thì đắt. **Bạn chưa nói "OK làm" thì chưa tốn một đồng nào.**

**Bước 6. Cổng 3: xem ảnh và một cảnh thử.** Agent tạo ảnh khung đầu (thường miễn phí hoặc rẻ), rồi làm **một** clip thử. Bạn xem: mặt có đúng nhân vật không, trang phục, màu sắc, giọng. Đạt thì nói "làm tiếp". Agent báo đường dẫn file; mở bằng cách bấm đúp vào file trong thư mục `autovideo-<tên>/clips` (clip) hoặc `giao` (video cuối).

**Bước 7. Chờ agent làm cả lô** (vài chục phút đến vài giờ). Agent tự điều khiển công cụ, kiểm từng clip và báo tiến độ. Việc của bạn: khi nó hỏi thì **đăng nhập** hoặc **bấm đồng ý** hộp thoại của công cụ (agent không làm thay phần này). Không cần canh.

**Bước 8. Cổng 4: nhận video và nhận xét.** Nói theo giây: "giây 12–15 giọng hơi chậm", "giây 30 chữ che mặt". Agent sửa theo thứ tự rẻ nhất rồi gửi bản mới.

**Bước 9. Lưu cho lần sau (không bắt buộc).** Nói "lưu phong cách/nhân vật này cho lần sau". Xem phần "Chỉnh Autovideo theo gu của bạn" bên dưới.

## Lối B. Làm video TỪ MẪU CÓ SẴN
**Bước 1. Đưa video mẫu và nói 3 điều.** Gửi **file** video (kéo thả vào khung chat hoặc dán đường dẫn file). Link mạng xã hội thường agent không tải được: nếu bạn có quyền dùng video đó, hãy lưu nó về máy hoặc quay màn hình lại rồi gửi file. Nói: (a) giống phần nào (cách kể, nhịp, hay cả phong cách hình), (b) thay bằng nhân vật/sản phẩm nào của bạn, (c) thích và không thích gì ở mẫu.
> `/autovideo Làm video giống video này nhưng cho sản phẩm của tôi. Giữ cách kể và nhịp, đổi nhân vật sang nhân vật của tôi.` (kèm file)

**Lưu ý trước khi làm:** Autovideo chỉ học cách kể và nhịp của mẫu, không sao chép mặt người, logo, lời thoại nguyên văn hay nhạc. Thông tin sản phẩm (công dụng, giá…) do bạn cung cấp; sản phẩm sức khỏe hoặc thực phẩm thì không nêu công dụng chữa bệnh, và nền tảng có thể yêu cầu gắn nhãn nội dung AI.

**Bước 2. Agent phân tích mẫu (không tốn tiền; cần máy đã cài mức B trong `CAI-DAT.md`).** Nó đếm cảnh, đo nhịp, chép lời, rồi gửi **bảng theo giây**: ai nói câu nào, hành động gì, chuyển cảnh ra sao. **Bạn đọc bảng và kiểm hai thứ: người nói đúng chưa, ý của lời đúng chưa.** Sai thì sửa ngay lúc này, đừng chờ làm xong. Không chắc thì hỏi: "cho tôi xem khung hình ở giây 5".

**Bước 3. Cổng 1: chốt giữ gì, đổi gì.** Giữ cảnh, động tác, nhịp; đổi nhân vật, trang phục, bối cảnh cho hợp người xem của bạn, lời kêu gọi. Mẫu có nhạc thì agent hỏi bạn có dùng lại không (nhạc có bản quyền có thể bị gắn cảnh báo khi chạy quảng cáo).

**Bước 4. Cổng 2: duyệt lời thoại, bảng clip và chi phí.** Như bước 5 của lối A. Lời cho sản phẩm của bạn do agent viết từ thông tin bạn đưa, bám mạch của mẫu; agent không tự thêm tình tiết hay câu thoại ngoài mẫu và ngoài ý bạn.

**Bước 5. Cổng 3: thử trước một cảnh khó nhất.** Đó là cảnh công cụ dễ chặn hoặc làm sai. Bạn xem rồi mới cho làm cả lô.

**Bước 6. Chờ agent làm cả lô.** Giống bước 7 của lối A. Agent kiểm từng clip trước khi sang clip kế.

**Bước 7. Cổng 4: nhận xét và nhận bản cuối.** Giống bước 8 của lối A.

## Bạn đã có một phần rồi?
| Bạn đang có | Gõ | Agent bắt đầu từ |
|---|---|---|
| Kịch bản / lời thoại | `/autovideo Tôi có kịch bản rồi, lập kế hoạch và viết câu mô tả cho Kling.` | Lập kế hoạch và viết câu mô tả |
| Ảnh hoặc clip đã tạo | `/autovideo Tôi có 8 clip rồi, dựng thành video và thêm phụ đề.` | Dựng |
| Chỉ cần câu mô tả (prompt) cho một công cụ | `/autovideo Viết prompt ảnh và video cho Flow từ bảng cảnh này.` | Viết prompt |
| Dự án làm dở | `/autovideo Làm tiếp dự án <tên>.` | Chỗ đã dừng (đọc `tien-do.md`) |
| Muốn dạng video chưa có | `/autovideo Tôi muốn làm dạng video này (kèm ví dụ).` | Học dạng mới, thử một cảnh khó rồi ghi thành công thức |

## Chuẩn bị trước cho nhanh (checklist)
- Ý tưởng hoặc sản phẩm; ai xem; đăng ở đâu. Sản phẩm sức khỏe/thực phẩm: không nêu công dụng chữa bệnh.
- **Sản phẩm**: ảnh nhiều mặt (cả mặt sau) và thông tin chính xác. Agent không tự bịa giá, bảo hành hay thành phần.
- **Nhân vật**: 3–4 ảnh (chính diện, nghiêng, toàn thân), hoặc để agent tạo mới. Người thật thì cần chính chủ đồng ý.
- **Logo, màu thương hiệu, nhạc** nếu có. Điều cấm nói (giá, ngày giờ, cam kết kết quả…).
- **Tài khoản công cụ** đã đăng nhập, biết còn bao nhiêu hạn mức.
- Muốn biết có những dạng video nào: xem `formats/MUC-LUC.md` (mỗi dạng có sẵn công thức).

## Mấy câu hay dùng (chép và dán)
- "ok" / "OK làm" / "đạt, làm tiếp": đồng ý đi tiếp.
- "Sửa: …": quay lại sửa chỗ vừa rồi.
- "Cho tôi xem lại chi phí."
- "Dừng lại, đừng tạo thêm clip nào."
- "Chỉ sửa clip ở giây 12–15, giữ nguyên các clip khác."
- "Làm hai bản hook khác nhau để tôi so."
- "Liệt kê những gì tôi đã tùy chỉnh."

## Chỉnh Autovideo theo gu của bạn
Bạn nói, agent ghi vào thư mục `~/.autovideo/` của bạn (Windows: `%USERPROFILE%\.autovideo\`). Lần đầu nó hỏi trước khi tạo thư mục.
- "Từ nay luôn dùng phong cách chân thật như điện thoại."
- "Thêm phong cách chân thật nhưng ấm hơn một chút." (agent thử một ảnh rồi lưu)
- "Lưu nhân vật này để dùng cho mọi video."
- "Không bao giờ dùng nhạc nền."
- "Chỉ video này thôi, đừng lưu." (chỉ áp dụng trong dự án đó)
Thứ tự ưu tiên: dự án hiện tại, rồi tùy chỉnh của bạn, rồi mặc định của Autovideo. Riêng các luật về bản quyền, an toàn, tài khoản thì tùy chỉnh nào cũng không ghi đè được. Muốn bỏ một tùy chỉnh, nói với agent (nó xóa đúng dòng đó và cất bản cũ thành `.bak`), hoặc tự xóa dòng/file trong thư mục `.autovideo`. Chuyển sang máy khác thì chép cả thư mục.

## Gặp sự cố thì sao?
| Tình huống | Làm gì |
|---|---|
| Hết hạn mức ảnh/clip | Agent báo; đổi model khác của công cụ, chờ, hoặc bạn đổi sang tài khoản khác của chính bạn |
| Công cụ báo "hoạt động bất thường" hoặc đòi xác minh | Agent dừng và báo. Bạn tự xác minh, nghỉ một lúc rồi chạy tiếp, nhịp thưa hơn. Agent không lách |
| Bị chặn nội dung | Agent đổi bối cảnh, vật hoặc cách diễn đạt hợp lệ; không lách bộ lọc |
| Muốn dùng công cụ khác | Nói tên công cụ; agent kiểm khả năng thật, viết lại câu mô tả cho công cụ đó |
| Agent không điều khiển được công cụ | Nhận "gói sản xuất" (hướng dẫn từng bước + câu mô tả), tự chạy, thả clip vào thư mục `clips/` |
| Máy báo thiếu công cụ | Xem `CAI-DAT.md` mục 6 hoặc nói "kiểm máy giúp tôi" |
| Giọng đọc bị lệch vùng miền ở vài clip | Chỉ ra đúng mốc giây; agent làm lại đúng clip đó (không làm lại cả loạt) |

## Thư mục dự án agent tạo ra
`autovideo-<tên>/` trong thư mục làm việc của bạn: `00-phieu.md` (câu trả lời của bạn), `01-phan-tich.md` (phân tích mẫu), `02-ke-hoach.md` (dạng video, công cụ, dự toán), `03-kich-ban.md` (lời thoại đã duyệt), `04-bang-canh.md`, `prompts/`, `clips/`, `dung/`, `giao/` (video cuối), `tien-do.md` (tiến độ và chi phí), `bai-hoc.md`. Phiên làm việc bị ngắt thì mở lại, nói "làm tiếp dự án <tên>".

## Mẹo để ra video tốt
- Có **video mẫu** thì đưa: ví dụ giá trị hơn mô tả bằng lời.
- Nói rõ **điều thích và không thích** ở mẫu bằng một câu.
- **Duyệt lời thoại kỹ** ở cổng 2 và **xem cảnh thử kỹ** ở cổng 3 (mặt nhân vật, trang phục, giọng).
- Để ý **3 giây đầu**: đó là chỗ quyết định người xem có ở lại không.
- Agent chỉ kiểm được giọng bằng phiên âm và số đo, nên **bạn hãy nghe** các đoạn có lời.
- Chỉ ra lỗi theo **mốc giây** hoặc gửi ảnh chụp; agent sẽ sửa đúng chỗ đó.

## Hỏi nhanh
**Tốn bao nhiêu?** Tùy công cụ, số clip và độ dài. Agent luôn báo con số cụ thể ở cổng 2, kèm dự phòng khoảng 20%.
**Mất bao lâu?** Video khoảng một phút thường mất vài giờ cả quy trình, phần lớn là chờ công cụ tạo clip và làm lại clip hỏng.
**Dùng được cho tiếng nước khác không?** Quy trình dùng được; tài liệu và ví dụ viết bằng tiếng Việt; phần giọng đọc phụ thuộc công cụ bạn chọn (không đọc được thì làm clip câm rồi lồng tiếng).
**Bản quyền?** Autovideo học cấu trúc và nhịp từ mẫu, không sao chép mặt người, logo, lời thoại nguyên văn hay nhạc. Nhạc và hiệu ứng ưu tiên tự soạn; nhạc tải ngoài thì agent hỏi bạn trước.
