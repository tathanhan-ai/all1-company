# Autovideo: hướng dẫn ra lệnh

**Cài skill:** chép thư mục `autovideo` vào thư mục skills của agent (Claude Code: `~/.claude/skills/` · Codex: `~/.codex/skills/` · Antigravity: `~/.gemini/antigravity/skills/`), mở lại agent, gõ "Autovideo là gì?" để kiểm.
**Cổng** = chỗ agent dừng hỏi bạn trước khi làm tiếp. Có 4 cổng.

## Nếu CHƯA có mẫu
1. Gõ `/autovideo` + 1–2 câu: làm cho ai, để làm gì, đăng ở đâu.
   *Ví dụ: `/autovideo Làm video giới thiệu trà thảo mộc cho TikTok, 30 giây.`*
2. Trả lời một tin hỏi của agent. Đồng ý đề xuất thì gõ "ok".
3. **Cổng 1:** duyệt hướng đi (dạng video, phong cách). "ok" hoặc sửa.
4. Gửi ảnh sản phẩm, nhân vật, logo (kéo thả vào chat). Chưa có nhân vật thì gõ "tạo nhân vật mới".
5. **Cổng 2:** duyệt lời thoại, bảng cảnh và chi phí. Đồng ý thì gõ **"OK làm"**.
6. **Đăng nhập công cụ (lần đầu):** agent mở một cửa sổ Chrome mới. Bạn đăng nhập Flow (hoặc công cụ khác) trong cửa sổ đó rồi gõ "đăng nhập xong". Agent tự cho chạy ngầm, lần sau khỏi đăng nhập lại.
7. **Cổng 3:** xem ảnh và một clip thử. Đạt thì gõ "làm tiếp".
8. Chờ agent làm. Nó hỏi thì bạn bấm đồng ý hộp thoại của công cụ.
9. **Cổng 4:** xem video, nhận xét theo giây ("giây 12–15 giọng chậm"). Agent sửa và gửi bản cuối.

## Nếu CÓ mẫu
1. Gửi file video mẫu (kéo thả) + nói: giống phần nào (cách kể, nhịp, hay cả phong cách), thay bằng sản phẩm/nhân vật nào.
   *Ví dụ: `/autovideo Làm video giống video này nhưng cho sản phẩm của tôi, đổi sang nhân vật của tôi.`*
2. Agent **tự cho Gemini xem mẫu** (bạn không cần nhắc) và đo thêm bằng máy, rồi gửi **bảng chi tiết theo giây**. Bạn kiểm: **ai nói câu nào, ý lời đúng chưa**. Sai thì sửa ngay. *Cần khóa Gemini miễn phí (xem `CAI-DAT.md` mục 4); chưa có thì agent chỉ cách lấy.*
3. **Cổng 1:** chốt giữ gì, đổi gì (nhân vật, trang phục, bối cảnh, lời kêu gọi, có dùng nhạc mẫu không).
4. **Cổng 2:** duyệt lời, bảng clip, chi phí. Gõ "OK làm".
5. **Đăng nhập công cụ (lần đầu):** như bước 6 phần trên.
6. **Cổng 3:** agent thử một cảnh khó nhất trước. Đạt thì "làm tiếp".
7. Chờ làm, rồi **Cổng 4:** nhận xét theo giây, nhận bản cuối.

*Đã có kịch bản, clip hay dự án làm dở?* Nói thẳng: "Tôi có kịch bản rồi, viết prompt cho Kling", "Tôi có 8 clip, dựng và thêm phụ đề", "Làm tiếp dự án <tên>". Agent bắt đầu từ chỗ bạn đang có.

## Mẹo để ra video đúng ý, nhanh, đỡ tốn credit
- **Đưa video mẫu** nếu có, và nói một câu thích/không thích gì ở mẫu.
- **Duyệt lời thật kỹ ở Cổng 2:** sửa chữ thì rẻ, sửa clip thì đắt.
- **Luôn thử một cảnh khó trước** rồi mới làm cả lô.
- **Ảnh đạt rồi mới làm clip:** ảnh rẻ hoặc miễn phí, clip tốn credit.
- **Nhân vật trông như người thật chụp bằng điện thoại** là mặc định. Đưa 3–4 ảnh rõ mặt để giữ giống, và nói chỗ nào chưa thật ("da bóng", "hậu cảnh mờ", "ngả vàng"): agent viết lại cả prompt chứ không vá.
- **Chỉ sửa đúng clip bị lỗi:** nói "chỉ sửa giây 12–15, giữ nguyên các clip khác". Đừng bảo làm lại cả loạt.
- **Sửa không tốn credit trước:** cắt đoạn, chữ, âm thanh, nhạc ở khâu dựng; chỉ làm lại clip khi hết cách.
- **Lời vừa giới hạn:** lời quá dài làm clip bị cụt rồi phải làm lại.
- **Chạy nhanh hơn:** gõ "mở thêm Chrome cho tôi đăng nhập tài khoản thứ 2". Mỗi tài khoản một cửa sổ, chạy song song; mỗi lần gửi lô nhỏ và thưa để khỏi bị khóa tạm.
- **Tự nghe giọng:** agent chỉ kiểm giọng bằng phiên âm, bạn nghe tai để bắt giọng lệch.
- **Lưu lại gu:** gõ "lưu phong cách/nhân vật này" để lần sau khỏi nhắc.
- **Sau MỖI video, bảo agent:** *"Xem lại lần làm này: bước nào lâu nhất và tốn credit nhất, vì sao, lần sau làm thế nào để nhanh và rẻ hơn. Ghi vào bai-hoc.md."* Làm đều đặn, mỗi video sau sẽ nhanh hơn video trước.

Bản đầy đủ, có xử lý sự cố, tùy chỉnh và thư mục dự án: `HUONG-DAN-CHI-TIET.md`.
