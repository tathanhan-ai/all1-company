import sys

from khung import anh, bang, buoc, cat_het, chat, form, hai, hop, mh, so, trang, xuat

cat_het()
P = 'PHẦN A · CÀI ĐẶT'
trang(P, 'Chuẩn bị trước khi cài',
      bang(['Cần có', 'Ghi chú'], [
          ['<b>Máy Windows</b>', 'Windows 10, 11 hoặc Windows Server 2022. Máy phải bật suốt ngày thì đội AI mới làm việc suốt ngày.'],
          ['<b>Claude Desktop</b>', 'Tải ở <b>claude.ai/download</b>, cài và đăng nhập trước. Cần gói Claude trả phí, nên dùng gói Max vì cả đội cùng làm.'],
          ['<b>Gói cài</b>', 'Tệp <code>VanPhongAI-v5.3.91.zip</code> do người cài đặt gửi.'],
          ['<b>Điện thoại có Telegram</b>', 'Để nhận việc cần duyệt và giao việc từ xa.'],
          ['<b>Tài khoản GitHub</b>', 'Miễn phí, đăng ký bằng email của doanh nghiệp. Dùng để sao lưu bộ nhớ AI mỗi đêm.'],
          ['<b>Thông tin cửa hàng</b>', 'Link fanpage, website, bảng giá, chính sách đổi trả. AI đọc trước thì hỏi ít hơn.']], '27% 73%'),
      '<h2>Chỉnh Windows một lần</h2>',
      buoc('<b>Không cho máy ngủ:</b> Settings → System → Power &amp; sleep → Sleep chọn <b>Never</b>.',
           '<b>Múi giờ:</b> chọn <b>(UTC+07:00) Bangkok, Hanoi, Jakarta</b>. Sai múi giờ thì lịch làm việc và giờ đăng bài sai theo.',
           '<b>Máy thuê từ xa (VPS):</b> khi rời máy, chỉ đóng cửa sổ Remote Desktop. Không chọn <b>Sign out</b>, vì Claude Desktop sẽ tắt theo.'),
      hop('luu', 'Mật khẩu Windows, mật khẩu Claude, mã Telegram và mã GitHub đều do anh/chị tự gõ. Không gửi những mã này vào đoạn chat nào, kể cả đoạn chat với AI.'),
      muc='A1', dan='Chuẩn bị đủ các thứ dưới đây thì phần cài đặt chỉ còn bấm và chờ.')

trang(P, 'Bước 1. Giải nén gói cài',
      buoc('Nhấp chuột phải vào <code>VanPhongAI-v5.3.91.zip</code>, chọn <b>Extract All…</b>, chọn ổ <code>C:\\</code>.',
           'Đổi tên thư mục vừa giải nén thành <code>C:\\VanPhongAI</code>. Từ nay không dời và không xoá thư mục này.',
           'Mở thư mục ra, kiểm thấy bốn tệp được đánh số trong ảnh.'),
      anh('w0-thumuc', chu='Thư mục cài sau khi giải nén', dau=[(1, 34, 63.5), (2, 37.3, 67.8), (3, 34, 72), (4, 37.3, 76.2)]),
      bang(['', 'Tệp', 'Dùng khi nào'], [
          [so(1), '<b>CAI-DAT-NHANH</b>', 'Cài lần đầu trên máy mới.'],
          [so(2), '<b>CAP-NHAT</b>', 'Lên bản mới. Không mất dữ liệu.'],
          [so(3), '<b>KHOI-DONG-VAN-PHONG</b>', 'Mở lại văn phòng, web và đoạn chat CEO.'],
          [so(4), '<b>KHOI-PHUC-BO-NHO</b>', 'Lấy bộ nhớ cũ từ GitHub khi đổi máy hoặc cài lại.']], '7% 37% 56%'),
      hop('cam', 'Phải giải nén ra rồi mới chạy. Nhấp đúp tệp ngay bên trong cửa sổ .zip thì sẽ báo thiếu tệp.'), muc='A2')

trang(P, 'Bước 2. Chạy bộ cài',
      buoc('Nhấp đúp <b>CAI-DAT-NHANH</b>. Nếu Windows hiện cảnh báo màu xanh, bấm <b>More info</b> → <b>Run anyway</b>.',
           'Cửa sổ đen hiện ra và tự tải những thứ còn thiếu: Python, Node.js, Git, công cụ video. Để yên, đừng đóng. Thường mất vài phút; mạng chậm thì lâu hơn.',
           'Thấy dòng <b>Hoàn tất</b> ' + so(1) + ' là xong phần mềm. Cửa sổ sẽ hỏi tiếp tên thương hiệu ở bước 3.'),
      anh('w1-cai', chu='Bộ cài đang chạy. Số bản và đường dẫn trên máy anh/chị có thể khác', dau=[(1, 91, 93)]),
      hop('ok', 'Có dòng <b>Hoàn tất</b> và không có dòng nào bắt đầu bằng chữ <b>LỖI</b>.'),
      hop('luu', 'Dòng “chưa thấy lệnh claude trên PATH” là bình thường. Plugin sẽ được tải lên ở bước 5.'),
      '<h2>Nếu thấy chữ LỖI</h2><p>Kiểm lại mạng rồi nhấp đúp <b>CAI-DAT-NHANH</b> lần nữa. Phần nào đã cài xong thì bộ cài tự bỏ qua. Vẫn lỗi thì chụp màn hình gửi người cài đặt.</p>',
      muc='A3')

trang(P, 'Bước 3. Đặt tên công ty',
      '<p>Cửa sổ hỏi lần lượt các câu dưới đây. Câu nào không chắc thì bấm <b>Enter</b> để lấy lựa chọn có sẵn.</p>',
      anh('w2-ten', chu='Ví dụ với thương hiệu “Mỹ Phẩm Xanh”', dau=[(1, 63, 28), (2, 39, 63), (3, 52, 71), (4, 95, 94)]),
      bang(['', 'Câu hỏi', 'Trả lời'], [
          [so(1), 'Tên thương hiệu', 'Gõ tên cửa hàng, có dấu bình thường.'],
          [so(2), 'Mẫu ngành', 'Gõ một số từ 1 đến 6.'],
          [so(3), 'Thư mục chứa công ty', 'Bấm Enter để dùng <code>C:\\CongTyAI</code>.'],
          [so(4), 'Đã từng sao lưu lên GitHub chưa?', 'Cài lần đầu: bấm Enter. <b>Cài lại hoặc đổi máy: gõ <code>c</code></b> rồi xem phần F2.']], '7% 40% 53%'),
      hop('cam', 'Cài lại cho công ty cũ thì phải gõ <b>đúng tên cũ</b>, để bộ nhớ lấy về khớp với công ty.'), muc='A4')

trang(P, 'Bước 4. Văn phòng sẵn sàng',
      buoc('Câu <b>Đăng ký việc chạy nền</b> ' + so(1) + ': bấm <b>Enter</b> (Có). Windows hỏi quyền thì bấm <b>Yes</b>. Nhờ bước này mà bot Telegram, truy cập từ xa và sao lưu tự chạy.',
           'Câu <b>Bật tự đăng nhập Windows</b> ' + so(2) + ': bấm <b>Enter</b> (Không). Chỉ bật khi anh/chị chấp nhận việc ai mở được máy là vào được Windows.',
           'Trình duyệt tự mở trang văn phòng, Claude Desktop tự mở đoạn chat CEO.'),
      anh('w3-sansang', chu='Khung “ĐÃ SẴN SÀNG” là cài xong', dau=[(1, 97, 13), (2, 97, 57.5), (3, 30, 71)]),
      hop('ok', 'Có khung <b>VĂN PHÒNG AI 2D/3D ĐÃ SẴN SÀNG!</b> ' + so(3) + ' và trang web mở ra.'),
      hop('cam', 'Địa chỉ web trong cửa sổ này có kèm mã đăng nhập. Không chụp gửi cho người khác. Muốn vào từ điện thoại thì làm phần B2.'), muc='A5')

CAY = ('<div class="app"><div class="tb"><b>my-pham-xanh</b><u>CEO</u><u>Phòng Chiến lược và Nội dung</u><em>Nghiên cứu</em><em>Content</em><em>Social</em>'
       '<u>Phòng Hình ảnh và Video</u><em>Sản xuất video</em><u>Số liệu</u></div><div class="nd"><div class="o1">Thư mục<br>C:\\CongTyAI\\my-pham-xanh</div>'
       '<div class="o2">/truc-ban<span>Enter</span></div></div></div>' + mh('Claude Desktop sau khi mở đội'))
trang(P, 'Bước 5. Cho đội AI vào ca',
      hai(buoc('Claude Desktop mở sẵn đoạn chat của công ty, ô chat đã có chữ <code>/truc-ban</code>. App hỏi có tin cậy thư mục không thì bấm <b>Tin cậy</b>.',
               'Nhấn <b>Enter</b>. Đoạn chat này trở thành <b>CEO</b>, người nhận mọi việc của anh/chị.',
               'CEO tự mở đoạn chat cho từng phòng và từng nhân sự. Mỗi lần app hỏi quyền, bấm <b>cho phép</b>.',
               'Chờ vài phút tới khi thanh bên trái có đủ các phòng.'), CAY),
      '<h2>Tải plugin lên Claude Desktop</h2>',
      buoc('Trong Claude Desktop, mở <b>Plugins</b>, bấm <b>Tải lên Plugin</b>.',
           'Chọn đúng tệp <code>C:\\VanPhongAI\\vanphong-ai-plugin.zip</code>. Không chọn gói cài <code>VanPhongAI-v….zip</code>.'),
      hop('ok', 'Trên web không còn dòng “Trực ban chưa trực”. Từ lúc này anh/chị giao việc ở đâu cũng được: trên web, Telegram hoặc ngay đoạn chat CEO.'),
      hop('luu', 'Claude Desktop phải luôn mở trên máy chủ. App chỉ cho khoảng 5 đoạn chat chạy cùng lúc, nên đội làm lần lượt là bình thường.'), muc='A6')

trang(P, 'Bước 6. Trả lời phỏng vấn và duyệt hồ sơ',
      hai(anh('t-phong-van', chu='Khung phỏng vấn tự mở ở lần đầu vào web', dau=[(1, 55, 85.5), (2, 5, 52)]),
          buoc('Dán link fanpage, website hoặc bảng giá vào ô chat ' + so(1) + ' để AI đọc trước.',
               'AI hỏi lần lượt <b>6 chủ đề</b>: doanh nghiệp, sản phẩm, khách hàng, giọng nói, kênh và ngân sách, mục tiêu.',
               'Hết mỗi chủ đề có một thẻ tóm tắt. Đọc rồi bấm <b>Duyệt</b> ' + so(2) + '. Sai thì bấm <b>Yêu cầu sửa</b> và ghi chỗ sai.',
               'Cuối cùng có thẻ <b>Tổng kết</b> gồm hồ sơ và đội hình. Duyệt thẻ này thì đội bắt đầu nhận việc.')),
      '<h2>Lỡ đóng khung phỏng vấn?</h2><p>Thẻ chờ duyệt luôn nằm đầu trang <b>Hộp thư</b> ' + so(3) + ' và trong trang <b>Nhắn CEO</b>. Bấm <b>Duyệt</b> ' + so(4) + ' ngay tại đó.</p>',
      anh('t-hop-thu', '88%', dau=[(3, 18.3, 34.6), (4, 19.6, 47.6)], cls='giua'), muc='A7')

P = 'PHẦN B · KẾT NỐI'
trang(P, 'Bot Telegram: tạo bot',
      hai(buoc('Mở Telegram, tìm <b>@BotFather</b> (có dấu tích xanh), bấm <b>Start</b>.', 'Gửi <code>/newbot</code>.',
               'Gõ tên hiển thị, ví dụ <b>Văn phòng Mỹ Phẩm Xanh</b>.',
               'Gõ tên đăng nhập của bot, không dấu và kết thúc bằng <code>bot</code>, ví dụ <code>my_pham_xanh_bot</code>.',
               'BotFather trả lời một tin có mã bot. <b>Chép cả tin đó.</b>'),
          chat('BotFather', [('toi', '/newbot'), ('ho', 'Alright, a new bot. How are we going to call it?'), ('toi', 'Văn phòng Mỹ Phẩm Xanh'),
                             ('ho', 'Now choose a username. It must end in <b>bot</b>.'), ('toi', 'my_pham_xanh_bot'),
                             ('ho', 'Done! Use this token to access the HTTP API:<br><code>1234567890:••••••••••••</code>')]) + mh('Chữ của BotFather có thể khác đôi chút')),
      hop('cam', 'Ai có mã bot thì điều khiển được bot. Không gửi mã cho ai. Lỡ lộ thì gửi <code>/revoke</code> cho BotFather để đổi mã.'),
      '<h2>Dán mã vào web</h2><p>Làm ngay trên máy chủ: vào <b>Cài đặt → Bot Telegram</b>, dán tin vừa chép vào ô <b>Mã bot</b> ' + so(1) + ' rồi bấm <b>Cài bot</b> ' + so(2) + '. Web tự lấy đúng mã trong tin.</p>',
      anh('s-tele-1', '82%', dau=[(1, 60, 73), (2, 15, 88)], cls='giua'), muc='B1',
      dan='Bot chỉ nhắn khi có việc cần anh/chị duyệt hoặc địa chỉ web đổi, và chỉ nghe đúng một tài khoản là của anh/chị.')

trang(P, 'Bot Telegram: ghép điện thoại',
      buoc('Cài bot xong, web hiện mã QR. Mở camera điện thoại, quét mã, bấm vào link để mở Telegram.',
           'Bấm <b>Bắt đầu</b> (Start) trong Telegram. Mã chỉ dùng trong 10 phút; hết hạn thì bấm <b>Tạo mã mới</b>.'),
      anh('s-tele-2', '78%', chu='Mã QR ghép điện thoại. Mã trong ảnh là mã mẫu', cls='giua'),
      anh('s-tele-3', '78%', chu='Ghép xong, nhãn đổi thành “Đang chạy”', cls='giua'),
      hai('<h2>Bot nhắn gì cho anh/chị</h2><ul><li>Địa chỉ web mới khi link đổi.</li><li>Hồ sơ, bài đăng, kết quả chờ duyệt.</li><li>Câu hỏi của nhân sự AI, bấm chọn ngay trong tin.</li>'
          '<li>Việc quan trọng: thẻ có nút <b>Duyệt</b>, <b>Yêu cầu sửa</b>, <b>Bác bỏ</b>.</li></ul>',
          '<div style="height:4mm"></div>' + chat('Văn phòng Mỹ Phẩm Xanh', [('ho', '🔔 2 việc mới chờ anh/chị<br><br>📋 Hồ sơ doanh nghiệp chờ duyệt<br>• Sản phẩm &amp; chính sách<br>• Khách hàng &amp; khác biệt')]) + mh('Một tin báo việc')),
      hop('ok', 'Gõ <code>/trangthai</code> cho bot và bot trả lời.'))

trang(P, 'Truy cập từ xa: mở web trên điện thoại',
      buoc('Trên máy chủ, vào <b>Cài đặt → Truy cập từ xa</b>.',
           'Gõ mật khẩu hai lần, ít nhất 8 ký tự, bấm <b>Đặt mật khẩu</b> ' + so(1) + '. Nên dùng mật khẩu dài, không trùng mật khẩu khác.',
           'Bấm <b>Cài cloudflared</b> ' + so(2) + ', chờ dòng “Đã có trên máy”.',
           'Chọn <b>Địa chỉ nhanh</b> ' + so(3) + ', bấm <b>Lưu cấu hình</b>.',
           'Bấm <b>Bật truy cập từ xa</b> ' + so(4) + '. Khoảng 10 giây sau nhãn đổi thành <b>Đang mở</b>.'),
      anh('s-tx-1', '84%', chu='Thẻ Truy cập từ xa lúc chưa bật', dau=[(1, 20.5, 40.5), (2, 22, 57), (3, 2.6, 69.5), (4, 2.6, 94.3)], cls='giua'),
      hop('luu', 'Nên làm phần Telegram trước. Địa chỉ nhanh đổi mỗi lần máy khởi động lại hoặc cập nhật, và bot sẽ tự nhắn địa chỉ mới.'), muc='B2',
      dan='Dùng Cloudflare Tunnel: không phải mở cổng mạng, và ai vào cũng phải nhập mật khẩu.')

trang(P, 'Truy cập từ xa: đăng nhập',
      hai(anh('s-tx-2a', chu='Khi đã bật: có địa chỉ và mã QR. Địa chỉ trong ảnh là ví dụ', dau=[(1, 43, 35), (2, 30, 66)])
          + buoc('Quét mã QR ' + so(2) + ', hoặc bấm link ' + so(1) + ' do bot Telegram gửi.', 'Nhập mật khẩu vừa đặt, bấm <b>Đăng nhập</b>.', 'Thêm trang vào màn hình chính điện thoại để mở cho nhanh.'),
          anh('m-dang-nhap', chu='Trang đăng nhập trên điện thoại'), 'rong'),
      '<h2>Khi cần</h2>',
      bang(['Muốn', 'Làm thế nào'], [
          ['Đổi mật khẩu, đăng xuất mọi máy', 'Trong thẻ này bấm <b>Đổi mật khẩu, đăng xuất mọi máy</b>.'],
          ['Tắt hẳn truy cập từ xa', 'Bấm <b>Tắt truy cập từ xa</b>. Trên máy chủ vẫn vào web bình thường.'],
          ['Link cũ không mở được', 'Dùng link mới nhất bot gửi, hoặc gõ <code>/web</code> cho bot.'],
          ['Nhập sai mật khẩu nhiều lần', 'Bị khoá tạm. Chờ rồi thử lại.']], '38% 62%'),
      hop('ok', 'Tắt wifi trên điện thoại, dùng mạng di động vẫn mở được web và đăng nhập được.'),
      hop('cam', 'Vào từ xa thì chỉ xem được thẻ Bot Telegram và thẻ Truy cập từ xa. Muốn đổi hai thẻ này phải ngồi ở máy chủ.'))

trang(P, 'Truy cập từ xa: dùng tên miền riêng',
      buoc('Vào <b>dash.cloudflare.com</b> → <b>Networking → Tunnels</b> → <b>Create a tunnel</b>, đặt tên, bấm <b>Create Tunnel</b>.',
           'Cloudflare hiện một lệnh cài có đoạn mã dài bắt đầu bằng <code>eyJ</code>. <b>Chỉ chép đoạn mã đó</b>, không cần chạy lệnh.',
           'Trên web văn phòng, chọn <b>Tên miền riêng</b> ' + so(1) + ', điền tên miền ' + so(2) + ', dán mã ' + so(3) + ', bấm <b>Lưu cấu hình</b> rồi <b>Bật truy cập từ xa</b> ' + so(4) + '.',
           'Quay lại Cloudflare, mở tunnel vừa tạo, thẻ <b>Routes</b> → <b>Add route</b> → <b>Published application</b>. Chọn đúng tên miền, ô <b>Service URL</b> điền <code>http://localhost:3100</code>, bấm <b>Add route</b>.'),
      anh('s-tx-3', '84%', chu='Thẻ Truy cập từ xa khi dùng tên miền riêng', dau=[(1, 36, 64.5), (2, 46, 74.5), (3, 95, 74.5), (4, 24, 92)], cls='giua'),
      hop('ok', 'Mở tên miền trên điện thoại thấy trang nhập mật khẩu.'),
      hop('luu', 'Tên miền phải được thêm vào Cloudflare từ trước. Cloudflare đôi khi đổi tên mục trong trang quản trị, nên chữ có thể khác đôi chút.'), muc='B3',
      dan='Không bắt buộc. Làm khi anh/chị có tên miền và muốn địa chỉ không bao giờ đổi.')

trang(P, 'Sao lưu GitHub: tạo nơi cất',
      '<h2>Tạo tổ chức và kho riêng tư</h2>',
      buoc('Đăng ký <b>github.com</b> bằng email doanh nghiệp, xác minh email.',
           'Bấm ảnh đại diện → <b>Settings</b> → <b>Organizations</b> → <b>New organization</b>, chọn gói <b>Free</b>, đặt tên doanh nghiệp.',
           'Bấm dấu <b>+</b> góc trên phải → <b>New repository</b>. Điền như hình bên trái rồi bấm <b>Create repository</b>.'),
      hai(form('Create a new repository', [('Owner', 'my-pham-xanh ▾', ''), ('Repository name', 'bo-nho-ai', ''), ('Visibility', '◉ <b>Private</b>', 'chon')], 'Create repository') + mh('Owner là tên tổ chức, Visibility là Private'),
          form('Add people to bo-nho-ai', [('Tìm người', 'tài khoản của bên cài đặt', ''), ('Role', '◉ <b>Read</b>', 'chon')], 'Add') + mh('Cho bên cài đặt quyền chỉ đọc')),
      '<h2>Cho bên cài đặt xem bản sao lưu</h2><p>Trong kho vừa tạo: <b>Settings → Collaborators and teams → Add people</b>, chọn quyền <b>Read</b> như hình bên phải. Nhờ vậy khi máy hỏng, bên cài đặt dựng lại giúp được.</p>',
      hop('cam', 'Kho phải là <b>Private</b>. Trong đó có toàn bộ bộ nhớ và cách làm của doanh nghiệp.'),
      hop('luu', 'Vì sao cần tổ chức: kho của tài khoản cá nhân không có mức “chỉ đọc”, ai được mời cũng sửa được. Kho thuộc tổ chức mới chọn được quyền Read.'), muc='B4',
      dan='Mỗi đêm lúc 03:00, văn phòng tự cất bộ nhớ AI lên kho riêng của doanh nghiệp. Máy hỏng vẫn dựng lại được.')

trang(P, 'Sao lưu GitHub: lấy mã kết nối',
      buoc('Bấm ảnh đại diện → <b>Settings</b> → cuối cột trái chọn <b>Developer settings</b>.',
           'Chọn <b>Personal access tokens → Fine-grained tokens</b> → <b>Generate new token</b>.',
           'Điền theo hình dưới, bấm <b>Generate token</b>.',
           'Mã bắt đầu bằng <code>github_pat_</code> chỉ hiện <b>một lần</b>. Chép ngay và dán vào web theo trang sau.'),
      '<div class="rongform">' + form('New fine-grained personal access token', [
          ('Token name', 'Sao luu van phong AI', ''), ('Resource owner', 'my-pham-xanh ▾ (tên tổ chức)', 'chon'), ('Expiration', 'Chọn thời hạn dài', ''),
          ('Repository access', '◉ <b>Only select repositories</b> → <b>bo-nho-ai</b>', 'chon'),
          ('Permissions', 'Repository permissions → <b>Contents</b>: <b>Read and write</b>', 'chon')], 'Generate token') + mh('Ba ô viền đỏ là ba ô dễ chọn sai nhất') + '</div>',
      hop('cam', 'Chỉ cấp quyền <b>Contents</b> cho đúng một kho. Nhờ vậy nếu lộ mã, người khác không đụng được kho nào khác.'),
      hop('luu', 'Mã có thời hạn thì web sẽ báo khi sắp hết. Lúc đó tạo mã mới và dán lại.'),
      '<h2>Lỗi hay gặp</h2>',
      bang(['Hiện tượng', 'Nguyên nhân'], [
          ['Không thấy kho trong danh sách', 'Ô <b>Resource owner</b> đang là tài khoản cá nhân, đổi sang tên tổ chức.'],
          ['Web báo mã không ghi được vào kho', 'Quyền <b>Contents</b> đang là Read-only.']], '42% 58%'))

trang(P, 'Sao lưu GitHub: gắn vào văn phòng',
      '<p>Trên web, vào <b>Cài đặt → Sao lưu</b>, hoặc bấm <b>Gắn kho sao lưu</b> ở đầu trang Tổng quan.</p>',
      hai(anh('s-gh-1', chu='Trước khi gắn', dau=[(1, 88, 44.5), (2, 60, 60.5), (3, 5, 78), (4, 31, 78), (5, 85, 80.5)]),
          anh('s-gh-2', chu='Sau khi gắn: có giờ đồng bộ gần nhất', dau=[(6, 72, 4.8)])),
      buoc('Dán địa chỉ kho ' + so(1) + ' và mã ' + so(2) + '.', 'Bấm <b>Kiểm tra kết nối</b> ' + so(3) + ', chờ báo thành công.', 'Bấm <b>Lưu cài đặt</b> ' + so(4) + '.',
           'Bấm <b>Sao lưu lên GitHub ngay</b> ' + so(5) + ' để có bản đầu tiên.'),
      hop('ok', 'Nhãn đổi thành <b>Đã kết nối GitHub</b> ' + so(6) + '. Mở kho trên GitHub thấy thư mục <code>wiki</code>, <code>tasks</code>, và mục <b>Releases</b> có <code>latest-backup</code>.'),
      bang(['Có trong bản sao lưu', 'Không có, phải nhập lại khi đổi máy'],
           [['Bộ nhớ AI, kinh nghiệm riêng của từng nhân sự, điều anh/chị đã chốt, sổ tay, phiếu việc, kỹ năng đã học, bài viết dạng chữ', 'Mã bot Telegram, mật khẩu truy cập từ xa, mã Google, kết nối quảng cáo, ảnh và video']], '50% 50%'))

P = 'PHẦN C · SỬ DỤNG HẰNG NGÀY'
trang(P, 'Làm quen màn hình chính',
      anh('t-doi', chu='Trang Đội AI làm việc: ai đang làm gì, việc đi từ người nào sang người nào',
          dau=[(1, 12, 10.3), (2, 11, 15), (3, 11, 28.6), (4, 13.2, 3.7), (5, 11, 43), (6, 47, 31)]),
      bang(['', 'Mục', 'Để làm gì'], [
          [so(1), '<b>Giao việc mới</b>', 'Giao một việc bằng lời bình thường.'], [so(2), '<b>Nhắn CEO</b>', 'Hỏi và trao đổi trực tiếp với CEO.'],
          [so(3), '<b>Hộp thư</b>', 'Mọi việc đang chờ anh/chị. Con số là số việc còn chờ.'],
          [so(4), '<b>Tên công ty</b>', 'Bấm để đổi sang công ty khác hoặc tạo công ty mới (phần E).'],
          [so(5), '<b>Phiếu việc</b>', 'Danh sách việc đã giao và tình trạng.'], [so(6), '<b>Sơ đồ đội</b>', 'Bấm vào một nhân sự để xem việc của người đó.']], '7% 27% 66%'),
      hai('<h2 style="margin-top:0">Văn phòng 2D / 3D</h2><p>Nút ở góc trên phải mở văn phòng dạng hình, xem từng nhân sự AI ngồi làm việc. Phần này để xem, không ảnh hưởng công việc.</p>',
          anh('t-3d', '78%')), muc='C1')

trang(P, 'Giao việc cho đội',
      hai(anh('t-giao-viec', chu='Cửa sổ Giao việc', dau=[(1, 88, 29), (2, 54, 55.5), (3, 89, 59), (4, 3, 72.3), (5, 96, 90.5)]),
          buoc('Bấm <b>Giao việc mới</b>.', 'Viết việc cần làm ' + so(1) + '.', 'Để <b>Giao cho CEO</b> ' + so(2) + ', CEO sẽ tự chia cho đúng người. Chọn hạn ' + so(3) + '.',
               'Việc còn mơ hồ thì đánh dấu <b>CEO hỏi lại cho rõ</b> ' + so(4) + '.', 'Bấm <b>Giao</b> ' + so(5) + '.')),
      '<h2>Viết sao cho đội làm đúng ý</h2>',
      bang(['Nên có', 'Ví dụ'], [['Làm gì, bao nhiêu', 'Viết 4 bài Fanpage'], ['Để làm gì', 'để khách da nhạy cảm nhắn tin hỏi tư vấn'], ['Hạn', 'xong trước thứ Sáu'],
                                 ['Điều không được làm', 'không nhắc giá, không hứa trị khỏi']], '34% 66%'),
      hop('luu', 'Giao từ Telegram cũng được: nhắn thẳng nội dung cho bot như nhắn một nhân viên. Tin sẽ vào CEO.'),
      '<h2>Làm video có người hoặc sản phẩm của shop</h2><p>Vào <b>Nhân vật, sản phẩm</b>, thêm ảnh chân dung và ảnh sản phẩm nền sạch một lần. Khi giao việc, bấm <b>Video AI</b> rồi chọn từ thư viện.</p>', muc='C2')

trang(P, 'Ra lệnh cho CEO: nói là làm',
      hai(anh('t-ceo', chu='Trang Nhắn CEO', dau=[(1, 97, 55), (2, 4, 68), (3, 3, 81)]),
          buoc('Vào <b>Nhắn CEO</b>, gõ lệnh vào ô ' + so(3) + ' rồi bấm <b>Gửi CEO</b>. Gõ trong bot Telegram hoặc trong đoạn chat CEO trên Claude Desktop cũng được.',
               'Lệnh rõ ràng ' + so(1) + ' thì CEO làm ngay, không bắt anh/chị bấm duyệt thêm lần nữa.',
               'Xong việc, CEO báo <b>“Đã làm theo lệnh của anh/chị”</b> ' + so(2) + ' kèm đúng những gì đã làm.'), 'rong'),
      '<h2>Ví dụ những câu làm được ngay</h2>',
      bang(['Anh/chị nói', 'CEO làm'], [
          ['“Duyệt bài thứ Tư rồi đăng luôn đi”', 'Duyệt bài và hẹn giờ đăng. Bài lên sau khoảng 50 phút, trong khung 6:30 đến 22:00.'],
          ['“Gỡ bài thứ Năm, đăng bài mới thay vào”', 'Chuyển bài cũ về bản nháp trên Facebook, hẹn bài mới vào đúng giờ đó.'],
          ['“Bật vai Chốt Sale nhé”', 'Bật nhân sự đó. Cần thì CEO nhắc anh/chị bấm <b>Mở đội ngay</b> trên Claude Desktop.'],
          ['“Từ nay bài viết đừng dùng quá 2 biểu tượng cảm xúc”', 'Ghi vào cách làm riêng của công ty, các lần sau theo đó.'],
          ['“Dừng quảng cáo ngay”', 'Dừng mọi việc AI tự làm với quảng cáo.'],
          ['“Cài phần mềm nén video đi”', 'Cài từ nguồn chính thức rồi báo lại.'],
          ['“Xoá thư mục ảnh tháng 10 đi”', 'Đưa vào kho giữ, vẫn lấy lại được.'],
          ['“Hoàn tác LC-…”', 'Trả lại việc CEO vừa làm. Mã nằm trong tin CEO báo.']], '42% 58%'),
      hop('luu', 'Một câu nhiều việc cũng được. Có tiền thì nói rõ số tiền, ví dụ “chạy bài 2 với 200.000đ một ngày”.'), muc='C3',
      dan='Lời anh/chị là lời duyệt. Không cần đi tìm nút bấm.')

trang(P, 'Ra lệnh cho CEO: khi nào CEO không làm',
      '<h2>CEO sẽ hỏi lại hoặc chưa làm</h2>',
      bang(['Trường hợp', 'Vì sao'], [
          ['Câu có chữ <b>đừng</b>, <b>khoan</b>, <b>chưa</b>', '“Khoan đăng bài 3” nghĩa là không đăng. CEO không coi đó là lệnh làm.'],
          ['Câu hỏi', '“Đăng bài này được chưa?” thì CEO trả lời, chưa đăng.'],
          ['Thiếu số tiền hoặc không rõ bài nào', 'CEO hỏi lại một câu có sẵn đề xuất. Trả lời “ừ, làm đi” là đủ.'],
          ['Bài có giá, khuyến mãi hoặc ngày', 'CEO đọc lại đúng các con số đó để anh/chị xác nhận một lần.'],
          ['Tin anh/chị chuyển tiếp từ người khác', 'Đó là lời người khác, không phải lệnh của anh/chị.']], '40% 60%'),
      '<h2>Bốn việc luôn do anh/chị tự làm</h2>',
      buoc('Gõ mật khẩu, mã đăng nhập, số thẻ.', 'Chuyển tiền, đổi cách thanh toán hoặc tài khoản nhận tiền.',
           'Nâng trần tiền quảng cáo, hoặc cho quảng cáo tự chạy ở bậc cao hơn.', 'Sửa sổ duyệt, tắt các chốt an toàn.'),
      '<p>Những việc này sai một lần là không lấy lại được. CEO sẽ mở sẵn đúng trang và chỉ chỗ bấm.</p>',
      hop('cam', 'Ai gõ được vào tài khoản web hoặc Telegram của anh/chị thì cũng ra lệnh được. Đặt mật khẩu dài, bật khoá màn hình điện thoại, không cho mượn máy đang đăng nhập.'),
      '<h2>Việc không cần ra lệnh</h2><p>Nghiên cứu, viết nháp, thiết kế, chấm chéo: đội tự làm. Việc ra bên ngoài mà anh/chị chưa nói thì vẫn dừng ở <b>Hộp thư</b> chờ duyệt như trang sau.</p>')

trang(P, 'Duyệt việc',
      '<p>Đội tự làm phần nghiên cứu và bản nháp. Những việc ảnh hưởng ra bên ngoài luôn dừng lại chờ anh/chị: <b>đăng bài, tiền quảng cáo, giá bán, gửi tin cho khách, xoá dữ liệu</b>.</p>',
      hai(anh('t-bai', chu='Bài Fanpage chờ duyệt tự bật lên khi mở web', dau=[(1, 4, 89), (2, 26, 82.6), (3, 49, 82.6)]),
          bang(['', 'Nút', 'Kết quả'], [[so(1), 'Đồng ý', 'Bài được hẹn giờ đăng.'], [so(2), 'Nhắn AI sửa', 'Ghi chỗ cần sửa, AI gửi lại bản mới.'], [so(3), 'Để sau', 'Bài chờ ở trang <b>Tuần này</b>.']], '14% 36% 50%'), 'rong'),
      hop('luu', 'Chưa bấm <b>Đồng ý</b> thì bài không được đăng, kể cả khi đã tới giờ.'),
      '<h2>Phiếu và câu hỏi chờ duyệt</h2><p>Nằm ở <b>Hộp thư</b>. Đọc xong bấm <b>Duyệt</b>, <b>Bác bỏ</b>, hoặc ghi chỗ cần sửa rồi bấm <b>Yêu cầu sửa</b>.</p><h2>Xem lịch bài trong tuần</h2><p>Vào trang <b>Tuần này</b>, bấm từng ngày để xem bài. Bấm <b>Duyệt ngay</b> ' + so(4) + ' để duyệt lần lượt.</p>',
      anh('t-tuan-nay', '60%', dau=[(4, 84.5, 22.7), (5, 79.5, 82.7)], cls='giua'),
      '<p>Cần dừng gấp mọi bài sắp đăng thì bấm <b>Tạm dừng đăng bài</b> ' + so(5) + '. Bài đã nằm trong lịch của Facebook thì bấm <b>Gỡ khỏi lịch</b> ở bài đó, hoặc nhắn CEO gỡ.</p>', muc='C4')

trang(P, 'Duyệt ngay trong đoạn chat CEO',
      hai(chat('CEO · Claude Desktop', [('toi', 'Còn gì cần duyệt không?'),
               ('ho', 'Còn 4 việc chờ anh/chị:<br>1. Hỏi: Khiếu nại (chờ 1 giờ), Chốt Sale: khách báo hũ kem hở nắp, xin đổi. Chọn: Đổi hũ mới / Để tôi gọi<br>'
                      '2. <b>⚠ Duyệt</b> (ra ngoài hoặc động tới tiền): Tặng mẫu thử cho 50 khách cũ, tốn tối đa 1.500.000đ<br>'
                      '3. Bài Fanpage chờ đồng ý: Thứ Tư, 8 giờ tối: Da khô mùa lạnh<br>4. Cho xong một lượt: 6 việc nội bộ đã đạt chấm chéo, chờ quá 2 ngày'),
               ('toi', '1 đổi hũ mới cho khách. Duyệt 3, 4, bỏ 2'), ('ho', 'Đã làm theo lệnh của anh/chị: …')]) + mh('Danh sách thật của mỗi công ty sẽ khác'),
          bang(['Anh/chị gõ', 'CEO làm'], [
              ['“Còn gì cần duyệt không?”', 'Đọc danh sách có đánh số, mỗi lần 5 việc.'],
              ['“ok”', 'Duyệt luôn, khi danh sách chỉ có một việc.'],
              ['“Duyệt 1, 3, bỏ 2”', 'Duyệt và bỏ đúng các số đó.'],
              ['“Số 4 sửa cho ngắn lại”', 'Trả về cho đội sửa, kèm lời dặn.'],
              ['“1 đổi hũ mới cho khách”', 'Chuyển câu trả lời tới người đang hỏi.'],
              ['“Duyệt hết”', 'Duyệt mọi việc, <b>trừ</b> việc ⚠ và bài đăng.'],
              ['“Duyệt hết, cả bài và làn đỏ”', 'Duyệt cả việc ⚠ và bài đăng.']], '45% 55%')),
      hop('ok', 'Quyết trong chat rồi mở web, thẻ của việc đó đã tự mất. Không phải bấm lại lần nữa.'),
      hop('cam', 'Việc có dấu ⚠ sẽ ra bên ngoài hoặc động tới tiền. Số tiền nằm ngay trong dòng, đọc kỹ rồi hãy duyệt. “Duyệt cả 4 việc” là gồm luôn việc ⚠. Đề nghị quảng cáo thì bấm trên web hoặc Telegram.'),
      '<h2>Việc nào cần anh/chị duyệt</h2>',
      bang(['Đội tự làm xong', 'Luôn chờ anh/chị'], [
          ['Nghiên cứu, viết nháp, gom số liệu, soát lỗi. Một nhân sự khác chấm đạt là xong, anh/chị đọc trong báo cáo ngày.',
           'Đăng bài, tiền và quảng cáo, giảm giá, tặng quà, hứa với khách, xoá dữ liệu, đổi luật và kỹ năng của đội.']], '50% 50%'),
      '<p>Muốn tự duyệt từng việc thì nhắn CEO: <b>“Từ nay việc nào cũng chờ tôi duyệt.”</b></p>',
      hop('luu', 'Số chỉ đúng với danh sách CEO vừa đọc. Để qua hôm sau thì hỏi lại “còn gì cần duyệt” để lấy số mới.'), muc='C5',
      dan='Không cần mở web. Hỏi CEO còn việc gì chờ, rồi trả lời bằng số.')

trang(P, 'Gỡ, thay bài đang hẹn và dọn việc tồn',
      '<h2>Gỡ một bài, đăng bài khác vào giờ đó</h2>',
      hai(chat('CEO · Claude Desktop', [('toi', 'Gỡ bài cũ thứ Năm, đăng bài mới thay vào'),
               ('ho', 'Đã làm theo lệnh của anh/chị: bỏ bài cũ, đồng ý bài mới. Đội đang chuyển bài cũ về bản nháp, xong thì bài mới tự vào lịch Thứ Năm, 8 giờ tối.')])
          + mh('Câu trả lời thật có thể khác đôi chút'),
          buoc('Nhắn CEO: gỡ bài nào, thay bằng bài nào.', 'Đội chuyển bài cũ về <b>bản nháp</b> trên Facebook. Bản nháp vẫn lấy lại được.',
               'Bài mới tự vào lịch, thường trong vòng 1 giờ, trong khung 6:30 đến 22:00.', 'Mở trang <b>Tuần này</b>: bài mới ghi <b>Đã hẹn trên Facebook</b> là xong.')),
      bang(['Trang Tuần này ghi', 'Nghĩa là'], [
          ['Đang gỡ khỏi lịch', 'Đội đang chuyển bài về bản nháp.'],
          ['Đã gỡ khỏi lịch', 'Bài không lên nữa.'],
          ['Chưa vào lịch', 'Anh/chị đã đồng ý, nhưng bài cũ còn giữ đúng giờ đó: mỗi giờ chỉ hẹn một bài. Nhắn CEO gỡ bài cũ, hoặc duyệt dòng <b>Gỡ bài cũ để đăng bài mới</b> trong danh sách.']], '30% 70%'),
      hop('cam', 'Bài sắp lên trong ít phút thì đội có thể gỡ không kịp. Lúc đó tự gỡ trong Meta Business Suite cho chắc, rồi nhắn CEO biết.'),
      '<h2>Việc chờ lâu ngày được gộp lại</h2>',
      bang(['Dòng trong danh sách', 'Duyệt dòng này thì'], [
          ['<b>Cho xong một lượt</b>', 'Các việc nội bộ đã chấm đạt mà chờ quá 2 ngày được đóng là xong.'],
          ['<b>Đóng một lượt</b>', 'Các việc kẹt đã quá hạn, hoặc đã có việc khác làm thay, được đóng lại.'],
          ['<b>Đang kẹt, cần anh/chị</b>', 'Trả lời ngay trong chat, ví dụ “số 2 dùng ảnh cũ cũng được”. Việc đó chạy tiếp.']], '34% 66%'),
      hop('luu', 'Muốn biết dòng gộp gồm những việc nào thì hỏi CEO “số 4 gồm việc gì?”. Việc ra ngoài, động tới tiền và khiếu nại không bao giờ nằm trong dòng gộp.'),
      dan='Cũng nhắn trong đoạn chat CEO, không phải vào Facebook hay mở web.')

trang(P, 'Theo dõi công việc',
      '<h2>Phiếu việc</h2><p>Mỗi việc là một phiếu. Bấm vào phiếu để đọc kết quả, viết bình luận hoặc yêu cầu làm lại.</p>', anh('t-phieu', '84%', cls='giua'),
      '<h2>Tổng quan và Lịch tự chạy</h2>',
      hai(anh('t-tong-quan', chu='Tổng quan: số việc đang làm, chi tiêu, việc chờ duyệt'), anh('t-lich', chu='Lịch tự chạy: những việc đội tự làm theo giờ')),
      '<h2>Phiếu bị kẹt</h2><p>Phiếu kẹt vì cần anh/chị sẽ nằm ở <b>Hộp thư → Cần anh/chị</b>. Làm xong phần của mình thì bấm <b>Cho chạy lại</b>, không cần nữa thì bấm <b>Huỷ việc</b>. Trả lời CEO trong chat cũng được.</p>',
      hop('luu', 'Muốn biết nhanh tình hình, nhắn CEO: “Hôm nay đội làm được gì, còn vướng gì?”'), muc='C6')

trang(P, 'Bật, tắt nhân sự AI',
      '<p>Vào <b>Đội AI làm việc → Vai mở rộng và kỹ năng</b>. Sáu vai lõi luôn bật. Mười một vai còn lại bật khi cần.</p>',
      anh('t-vai-mo-rong', '84%', chu='Gạt nút ở góc mỗi thẻ để bật hoặc tắt', dau=[(1, 89, 43.3)], cls='giua'),
      hai(buoc('Gạt nút của vai cần bật ' + so(1) + '.', 'Đọc hộp thoại, bấm <b>Bật vai</b>.', 'Trên Claude Desktop, vào đoạn chat CEO bấm <b>Mở đội ngay</b> để mở đoạn chat cho vai mới.'),
          anh('t-bat-vai', chu='Hộp thoại hỏi lại trước khi bật')),
      '<h2>CEO cũng tự bật, tắt được</h2>',
      bang(['Vai', 'CEO tự làm tới đâu'], [
          ['Quảng cáo Facebook, TikTok, Google', 'Chỉ anh/chị bật, tắt.'],
          ['Chốt Sale &amp; CSKH, Sản xuất video', 'Anh/chị bật lần đầu, sau đó CEO tự bật, tắt.'],
          ['Các vai mở rộng khác', 'CEO tự bật khi có việc, rồi báo anh/chị trên web. Tối đa 3 lần đổi mỗi ngày.'],
          ['Vai anh/chị đã tắt', 'CEO không tự bật lại.']], '40% 60%'),
      hop('luu', 'Nói thẳng với CEO “bật vai…” thì vai nào cũng bật được ngay. Nên bật ít một: Claude Desktop chỉ chạy khoảng 5 đoạn chat cùng lúc.'), muc='C7')

trang(P, 'Dạy AI hiểu cửa hàng',
      '<h2>Sổ tay doanh nghiệp</h2><p>Vào <b>Cài đặt → Sổ tay doanh nghiệp</b>. Mọi nhân sự AI đọc sổ này trước khi làm, nên sổ đúng thì bài mới đúng.</p>',
      anh('t-cai-dat', '64%', dau=[(1, 4, 83.8), (2, 62, 31.5), (3, 83, 31.5)], cls='giua'),
      buoc('Chọn trang cần xem ' + so(1) + ', ví dụ <b>Hồ sơ Doanh nghiệp</b>.', 'Bấm <b>Giao 01. CEO Điều hành soạn trang này</b> ' + so(2) + ' để AI viết nháp, hoặc <b>Tự điền trực tiếp</b> ' + so(3) + '.',
           'Đọc lại và xác nhận. Dòng mới chưa xác nhận thì AI chưa dùng; phần đã duyệt vẫn dùng bình thường.'),
      '<h2>Ba cách dạy nhanh nhất</h2>',
      bang(['Cách', 'Ví dụ'], [
          ['Nói một câu cho CEO', '“Từ nay gọi khách là <b>chị</b>, không gọi <b>bạn</b>.” CEO ghi lại ngay, cả đội theo luôn.'],
          ['Yêu cầu sửa có lý do', '“Câu mở đầu dài quá, khách lướt mất. Ngắn dưới 12 chữ.”'],
          ['Đưa bảng giá, chính sách mới', 'Dán vào ô nhắn CEO, dặn “cập nhật sổ tay”.']], '36% 64%'),
      '<h2>Đội tự học từ lỗi</h2><p>Một lỗi lặp ở hai việc trở lên thì CEO viết thành quy tắc và xin anh/chị duyệt trong danh sách việc chờ. Duyệt rồi, lần sau cả đội làm theo.</p>',
      hop('ok', 'Hỏi CEO “chính sách đổi trả của shop là gì?” và CEO trả lời đúng.'), muc='C8')

trang(P, 'AI trả lời tin nhắn của khách',
      hai('<h2 style="margin-top:0">Bật lần đầu</h2>' + buoc('Nhờ người cài đặt nối <b>ALL1 Chat</b> với Claude.', 'Điền đủ giá, phí giao, đổi trả vào <b>Sổ tay doanh nghiệp</b> (phần C8).',
               'Nhắn CEO: <b>“Bật vai Chốt Sale”</b>, rồi vào đoạn chat CEO bấm <b>Mở đội ngay</b>.',
               'Nhắn tiếp: <b>“Soát xem ai đang nhắn khách trên Fanpage”</b>. AI kê hết các bên đang trả lời khách và chỉ ra chỗ báo sai giá.'),
          chat('CEO · Claude Desktop', [('ho', '1 khiếu nại của khách chờ anh/chị quyết đã quá 2 giờ: khách báo hũ kem hở nắp, xin đổi.'), ('toi', 'Đổi hũ mới, shop chịu phí giao'),
                                        ('ho', 'Đã chuyển cho Chốt Sale trả lời khách.')]) + mh('CEO nhắc khi khách chờ lâu')),
      bang(['AI tự trả lời', 'AI hỏi anh/chị trước'], [
          ['Giá, còn hàng, phí giao, cách đặt, giờ làm việc. Khách xin bớt thì nói hiện chưa có chương trình giảm. Khách đủ thông tin thì lên đơn nháp trả tiền khi nhận hàng.',
           'Khách nói đã được hứa giảm hoặc cứ nhắc lại một mức giá, khiếu nại, đổi trả, hoàn tiền, đơn chuyển khoản, chuyện sức khoẻ, câu chưa có trong sổ tay.']], '50% 50%'),
      '<h2>Máy canh giúp anh/chị</h2>',
      bang(['Lúc nào', 'Làm gì'], [
          ['Mỗi giờ, ban ngày', 'Tìm khách đã cho đủ thông tin mà chưa có đơn, và khách nhân viên hẹn trả lời mà quên.'],
          ['Khiếu nại quá 2 giờ', 'Bot Telegram nhắn và CEO nhắc trong đoạn chat, tối đa 3 lần. Ban đêm thì đợi tới 7 giờ sáng.'],
          ['Khách hỏi rồi im', 'AI chỉ nhắc bằng bộ câu anh/chị đã duyệt. Không nhắc khách đã mua, đã huỷ hay đang khiếu nại.']], '34% 66%'),
      hop('luu', 'Đoạn chat Chốt Sale phải đang mở. AI xem tin mỗi 5 phút ban ngày, 1 phút khi đang có khách, 15 phút ban đêm; lượt nào cũng tính vào gói Claude. Kênh đã có AI khác trả lời trước thì nhắn CEO <b>“để Sale xem lại thôi”</b> cho đỡ tốn.'),
      hop('cam', 'Phần rà mỗi giờ và nhắc khiếu nại mới thử bằng tình huống giả lập. Tuần đầu hãy đọc lại câu AI đã trả lời.'), muc='C9',
      dan='Không bắt buộc. Dùng khi cửa hàng nhận tin Zalo, Fanpage, Telegram qua ALL1 Chat.')


trang(P, 'Dùng trên điện thoại',
      '<div class="bon">' + anh('m-doi', chu='Đội AI') + anh('m-hop-thu', chu='Hộp thư') + anh('m-ceo', chu='Nhắn CEO') + anh('m-bai', chu='Duyệt bài') + '</div>',
      '<p>Thanh dưới cùng có đủ các trang chính. Nút tròn ở giữa là <b>Giao việc</b>, số đỏ là việc đang chờ.</p>',
      '<h2>Các lệnh trong bot Telegram</h2>',
      bang(['Gõ', 'Để làm gì'], [
          ['Tin nhắn bình thường', 'Giao việc hoặc hỏi CEO. CEO trả lời ngay trong Telegram.'], ['<code>/duyet</code>', 'Xem mọi việc đang chờ anh/chị.'],
          ['<code>/web</code>', 'Lấy địa chỉ web đang dùng.'], ['<code>/trangthai</code>', 'Xem CEO có đang trực không.'],
          ['<code>/dungqc</code>', 'AI thôi tự làm quảng cáo. Cho làm lại: <code>/chaylaiqc</code>.'],
          ['<code>/tathetqc</code>', 'Tắt hết quảng cáo văn phòng đang quản lý.']], '30% 70%'),
      '<h2>Một ngày của anh/chị</h2>',
      bang(['Lúc', 'Việc'], [['Sáng, 5 phút', 'Mở Hộp thư, hoặc hỏi CEO “còn gì cần duyệt không?”, rồi duyệt.'], ['Trong ngày', 'Trả lời câu hỏi của đội khi bot nhắn.'], ['Tối, 5 phút', 'Đọc báo cáo của CEO, giao việc cho hôm sau.']], '30% 70%'), muc='C10')

trang(P, 'Mỗi công ty một đoạn chat CEO',
      hai(chat('CEO phụ · Claude Desktop', [('toi', 'Kiểm tra tin nhắn khách giúp tôi'),
               ('ho', 'Đoạn chat này là CEO phụ. CEO chính của công ty ở đoạn chat <b>CEO</b>, anh/chị bấm vào đó rồi nhắn lại câu này giúp em.')]) + mh('Câu trả lời thật có thể khác'),
          '<p>CEO chính giữ sổ, nhận việc từ web và Telegram, điều cả đội. Bấm tạo đoạn chat mới trong thư mục công ty thì đoạn đó là <b>CEO phụ</b>: hỏi đáp được, nhưng không nhắn khách, không giao việc.</p>'
          '<p>Web và Telegram cũng báo <b>“Có hai đoạn chat CEO”</b>, bấm <b>Mở đoạn chat</b> là về đúng CEO.</p>'),
      '<h2>Anh/chị muốn gì thì làm vậy</h2>',
      bang(['Muốn', 'Làm'], [
          ['Nhắn CEO', 'Mở lại đoạn chat <b>CEO</b> cũ ở cột bên trái của Claude Desktop, không bấm tạo đoạn mới. Không thấy thì nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>.'],
          ['Hỏi AI chuyện riêng', 'Tạo đoạn chat ở thư mục khác, không phải thư mục công ty.'],
          ['Chuyển hẳn CEO sang đoạn mới', 'Gõ <code>/truc-ban</code> ở đoạn mới, rồi lưu trữ đoạn CEO cũ.']], '34% 66%'),
      '<h2>Lỡ có hai đoạn thì dọn thế nào</h2>',
      buoc('Ở đoạn CEO phụ, nhắn: <b>“Liệt kê khách đang dở và việc tôi vừa giao.”</b>', 'Chép danh sách đó sang đoạn CEO chính.', 'Lưu trữ đoạn CEO phụ.'),
      hop('luu', 'Máy vừa lên từ bản cũ có thể đang có hai đoạn cùng tên CEO. Đóng hẳn rồi mở lại Claude Desktop, nhắn một câu vào từng đoạn: đoạn nào trả lời mình là CEO phụ thì dọn đoạn đó.'),
      hop('cam', 'Đừng lưu trữ nhầm đoạn CEO chính. Việc web giao, việc hẹn giờ và lời nhắn của các phòng đều về đoạn đó.'), muc='C11',
      dan='Đoạn chat mở thêm không thay được CEO. Nhắn đúng chỗ thì việc mới chạy.')

trang(P, 'Dạy AI bán hàng giỏi hơn',
      '<p>Nhắn CEO từng câu dưới đây, theo đúng thứ tự. Mỗi việc ra một bảng để anh/chị đọc và duyệt một lần, duyệt rồi AI mới dùng với khách.</p>',
      bang(['Nhắn CEO', 'Được gì'], [
          ['“Soạn bảng chọn giúp khách cho nhóm [sản phẩm]”', 'Khách nói gì thì gợi ý món nào, vì sao. Có cả lúc nên nói khách chưa cần mua.'],
          ['“Cho Chốt Sale làm bài thi tư vấn”', '17 tình huống từ dễ tới khó, thêm tình huống riêng của ngành. Người khác chấm, một lỗi nặng là chưa đạt.'],
          ['“Soạn bảng mời thêm”', 'Khách chốt món nào thì mời thêm món gì. Chỉ mời một món, một lần, sau khi chốt.'],
          ['“Soạn tin chăm khách sau mua”', 'Hỏi thăm, nhắc khi tới hạn thay, mời quay lại. AI không tự gửi, anh/chị quyết ai gửi.'],
          ['“Nên nhân rộng cái gì để tăng doanh số?”', 'Leader chỉ ra chỗ đang mất khách, tính lãi từng đơn, rồi mới đề xuất tăng.']], '42% 58%'),
      '<h2>Cần có trước</h2>',
      buoc('Bật vai <b>Chốt Sale</b> (phần C9).', 'Trong <b>Sổ tay doanh nghiệp</b>, trang sản phẩm có đủ giá, các lựa chọn, chính sách đổi trả.',
           'Món nào chỉ anh/chị được tư vấn thì ghi vào trang sản phẩm, AI sẽ chuyển khách cho người thật.'),
      hop('ok', 'Khách hỏi “nên lấy loại nào”, AI chọn đúng một món, có giá và một lý do hợp với khách đó.'),
      hop('cam', 'Phần này mới thử bằng khách giả lập. Hai tuần đầu, nhắn CEO: <b>“Bốc 30 cuộc trò chuyện thật, chấm cách tư vấn”</b> rồi hãy tin số liệu.'), muc='C12',
      dan='Không bắt buộc. Dùng sau khi AI đã trả lời khách ổn ở phần C9.')

P = 'PHẦN D · QUẢNG CÁO FACEBOOK'
trang(P, 'Quảng cáo Facebook: chuẩn bị',
      hop('cam', 'Bản 5.3.91 mới thử bằng tài khoản giả lập, <b>chưa chạy với tiền thật</b>. Lần đầu hãy để chế độ Chạy thử và đặt trần nhỏ, ví dụ 100.000đ một ngày.'),
      '<h2>Cần có trước</h2>',
      bang(['Cần có', 'Ghi chú'], [
          ['<b>Meta Business của shop</b>', 'Anh/chị là người quản trị.'],
          ['<b>Tài khoản quảng cáo</b>', 'Đã gắn vào Business đó, đã có cách thanh toán. Nên để múi giờ Việt Nam.'],
          ['<b>Trang Facebook</b>', 'Nằm trong cùng Business.'],
          ['<b>Chrome trên máy chủ</b>', 'Đã đăng nhập Facebook và đã nối với Claude.']], '36% 64%'),
      '<h2>Nhờ AI chuẩn bị</h2><p>Vào <b>Cài đặt → Quảng cáo Facebook</b>, bấm <b>Nhờ AI chuẩn bị</b> ' + so(1) + '. AI làm trên Chrome các việc dưới đây và hỏi anh/chị trước mỗi lần bấm <b>Tạo</b>.</p>',
      buoc('Tạo ứng dụng loại <b>Business</b>, gắn vào đúng Business của shop.', 'Tạo <b>người dùng hệ thống</b> (System user) tên “Văn phòng AI”.',
           'Giao tài khoản quảng cáo và Trang cho người dùng hệ thống đó, quyền quản lý.'),
      anh('s-qc-a', '70%', chu='Hai bước đầu của thẻ Quảng cáo Facebook', dau=[(1, 24, 45), (2, 62, 90.5)], cls='giua'), muc='D1',
      dan='Không bắt buộc. Làm khi shop đã có tài khoản quảng cáo và muốn AI theo dõi, đề nghị, chỉnh quảng cáo.')

trang(P, 'Quảng cáo Facebook: nối và đặt trần',
      buoc('Trong Business, mở <b>Người dùng hệ thống → Văn phòng AI</b>, tự tay bấm <b>Tạo mã</b>. Chọn ứng dụng vừa tạo, thời hạn <b>Không bao giờ</b>, tích đủ 6 quyền ghi ở bước 2 của thẻ.',
           'Sao chép mã, dán vào ô <b>Dán mã truy cập</b> ở trang trước ' + so(2) + ', bấm <b>Nối</b>. Mã được mã hoá trên máy, AI không đọc được.',
           'Đặt <b>giới hạn chi tiêu trên Meta</b> ' + so(3) + '. Đây là hàng rào cuối cùng, kể cả khi máy lỗi.',
           'Chọn mục tiêu và giá chấp nhận cho mỗi kết quả ' + so(4) + ', tích chiến dịch muốn giao ' + so(5) + ', chọn quyền cho nhân sự ' + so(6) + '.'),
      hai(anh('s-qc-b', chu='Bước 3: tài khoản, giới hạn, mục tiêu', dau=[(3, 41, 33), (4, 68, 46.5), (5, 58, 71.5), (6, 73, 82)]),
          anh('s-qc-c', chu='Bước 4 và 5: trần tiền, bật nhân sự', dau=[(7, 97, 29), (8, 78, 48), (9, 32, 87)])),
      bang(['', 'Mục', 'Nên đặt'], [
          [so(7), '<b>Trần tiền của văn phòng</b>', 'Lần đầu máy đặt sẵn 100.000đ một ngày, trần cứng 150.000đ. Chỉ anh/chị nâng được.'],
          [so(8), '<b>Chạy thử</b>', 'Để bật vài ngày đầu: AI vẫn xét và xin duyệt như thật nhưng không gửi gì lên Facebook.'],
          [so(9), '<b>Bật nhân sự</b>', 'Bật ở bậc 1: mọi thay đổi tiền đều chờ anh/chị duyệt.']], '7% 33% 60%'),
      hop('cam', 'Không gửi mã truy cập cho ai và không dán vào đoạn chat nào. Nghi lộ thì vào Business thu hồi mã, tạo mã mới rồi dán lại.'), muc='D2')

trang(P, 'Quảng cáo Facebook: duyệt và dừng',
      '<p>Mỗi ngày ba lượt (9 giờ, 14 giờ, 20 giờ), AI đọc số. Thấy cần đổi thì gửi đề nghị kèm lý do. Đề nghị hiện khi mở web, ở trang <b>Tuần này</b> và trong Telegram.</p>',
      anh('s-qc-hom-nay', '84%', chu='Thẻ Quảng cáo hôm nay. Số liệu trong ảnh là ví dụ', dau=[(1, 8.5, 79), (2, 15.6, 79), (3, 22.8, 79), (4, 10, 100), (5, 27.5, 100)], cls='giua'),
      bang(['', 'Nút', 'Kết quả'], [
          [so(1), '<b>Duyệt</b>', 'Làm sau 10 giây, trong lúc đó còn bấm <b>Hoàn tác</b> được.'], [so(2), '<b>Bỏ</b>', 'Không làm. AI ghi nhận.'],
          [so(3), '<b>Sửa số</b>', 'Gõ số anh/chị muốn rồi lưu.'], [so(4), '<b>Dừng AI quảng cáo</b>', 'AI thôi tự làm. <b>Quảng cáo đang chạy vẫn chạy.</b>'],
          [so(5), '<b>Tắt hết quảng cáo</b>', 'Tắt mọi quảng cáo văn phòng đang quản lý. Phải gõ <code>TẮT HẾT</code> để chắc chắn.']], '7% 33% 60%'),
      '<h2>Duyệt bằng Telegram</h2>',
      hai(chat('Văn phòng Mỹ Phẩm Xanh', [('ho', 'Quảng cáo chờ duyệt<br>Tăng ngân sách “Tin nhắn · Kem dưỡng tháng 12” lên 100.000đ một ngày<br><br><b>✅ Duyệt</b> &nbsp; <b>🛑 Bỏ</b>'), ('toi', '✅ Duyệt'), ('ho', 'Chắc chắn duyệt? <b>✅ Xác nhận duyệt</b>')]) + mh('Bot luôn hỏi lại một lần'),
          '<ul><li>Đề nghị quá 24 giờ thì hết hạn.</li><li>Số trên Facebook đã đổi thì máy huỷ và đề nghị lại.</li><li>Gấp thì nhắn <code>/dungqc</code> hoặc <code>/tathetqc</code>.</li><li>Nói với CEO “chạy bài 2 với 200.000đ một ngày” cũng được, nhưng không bao giờ vượt trần.</li></ul>'),
      hop('luu', 'Xoá, đổi đối tượng, đổi nội dung và quảng cáo mới luôn chờ anh/chị duyệt.'), muc='D3')

P = 'PHẦN E · NHIỀU CÔNG TY'
trang(P, 'Thêm công ty thứ hai',
      hai(buoc('Trên web, bấm tên công ty ở góc trên trái, chọn <b>Tạo công ty / thương hiệu mới</b>.', 'Gõ tên ' + so(1) + ', chọn ngành ' + so(2) + '.', 'Bấm <b>Tạo &amp; Mở văn phòng mới</b> ' + so(3) + '. Chờ khoảng nửa phút, web tự chuyển sang công ty mới.',
               'Web tự mở Claude Desktop ở thư mục công ty mới; trình duyệt hỏi thì bấm <b>Open Claude</b>. Ô chat đã có chữ <code>/truc-ban</code>, nhấn <b>Enter</b>.', 'CEO mới vào ca. Trả lời phỏng vấn và duyệt hồ sơ như phần A7.'),
          anh('n-tao-cty', chu='Tạo công ty mới', dau=[(1, 93, 27), (2, 96, 57), (3, 97, 90)])),
      '<h2>Riêng và chung</h2>',
      bang(['Mỗi công ty có riêng', 'Dùng chung cả máy'], [
          ['CEO và đội AI', 'Địa chỉ web và mật khẩu từ xa'], ['Bộ nhớ, sổ tay, phiếu việc, cách làm đã học', 'App làm video: mỗi lúc một video'], ['Bot Telegram (cài riêng từng công ty)', 'ALL1 Chat: chỉ công ty chính dùng, trừ khi người cài đặt giao cho công ty khác'],
          ['Lịch tự chạy, bài đăng, quảng cáo', 'Chrome: công ty kia đợi tới khi không ai dùng trong 15 phút'], ['Kho sao lưu GitHub (làm phần B4 cho từng công ty)', 'Tài khoản Claude, tối đa 4 nhân sự làm cùng lúc, không tính CEO']], '50% 50%'),
      hop('ok', 'Bấm tên công ty thấy cả hai đều ghi <b>Đang chạy</b>.'),
      hop('luu', 'Máy 16 GB hợp với 2 đến 3 công ty. Hai khách hàng khác nhau thì nên dùng hai máy riêng.'), muc='E1',
      dan='Các công ty chạy cùng lúc. Tạo công ty mới không làm công ty cũ dừng lại.')

trang(P, 'Quản lý nhiều công ty trên web',
      anh('n-ds-hai', '86%', chu='Danh sách công ty. Đang xem Mỹ Phẩm Xanh, Cà Phê Lá có 1 việc chờ', dau=[(1, 15, 21), (2, 55.8, 15), (3, 64.5, 28.5)], cls='giua'),
      bang(['', 'Muốn', 'Làm thế nào'], [
          [so(1), 'Đổi công ty đang xem', 'Bấm tên công ty ở góc trên trái, chọn công ty kia. Công ty vừa rời đi vẫn làm việc.'],
          [so(2), 'Biết công ty nào đang chờ', 'Số cạnh tên là số việc chờ anh/chị ở công ty đó. Đang xem công ty này vẫn thấy số của công ty kia.'],
          [so(3), 'Cho một công ty nghỉ', 'Bấm nút tạm dừng cạnh tên. Dữ liệu và đoạn chat còn nguyên.'],
          ['', 'Cho chạy lại', 'Bấm vào công ty đang ghi <b>Tạm dừng</b>.']], '7% 31% 62%'),
      hai(anh('n-xem-b', chu='Đang xem Cà Phê Lá: Hộp thư chỉ có việc của Cà Phê Lá') + hop('cam', 'Trước khi bấm <b>Duyệt</b>, liếc tên công ty ở góc trên trái.')
          + hop('luu', 'Công ty chính (thường là công ty tạo đầu tiên) giữ cửa vào chung nên không tạm dừng riêng được.'),
          anh('m-cong-ty', '72%', chu='Trên điện thoại: <b>Thêm</b> → tên công ty', cls='giua'), 'rong'), muc='E2')

trang(P, 'Telegram khi có nhiều công ty',
      hai(chat('Bot Cà Phê Lá', [('ho', 'Đã ghép xong. Đây là bot của công ty Cà Phê Lá. Từ giờ bot chỉ nghe tài khoản này.'), ('ho', 'Đề xuất chờ duyệt: tặng mẫu thử cho 50 khách cũ<br><br><b>✅ Duyệt</b> &nbsp; <b>✏️ Yêu cầu sửa</b> &nbsp; <b>⛔ Bác bỏ</b>'), ('toi', 'Báo cáo hôm nay')]) + mh('Mỗi công ty một bot, một khung chat riêng'),
          '<h2 style="margin-top:0">Cài bot cho công ty mới</h2>' + buoc('Trong Telegram, nhắn <b>@BotFather</b> lệnh <code>/newbot</code>, đặt tên theo công ty, ví dụ “Bot Cà Phê Lá”.', 'Trên web, chọn đúng công ty đó ở góc trên trái, mở <b>Cài đặt → Bot Telegram</b>, dán mã, bấm <b>Cài bot</b>.', 'Quét mã QR bằng điện thoại, bấm <b>Bắt đầu</b>.')),
      bang(['Muốn', 'Làm thế nào'], [
          ['Giao việc cho công ty nào', 'Nhắn vào bot của công ty đó. CEO của đúng công ty đó nhận.'],
          ['Duyệt', 'Bấm nút ngay trong bot. Lời duyệt chỉ vào công ty của bot.'],
          ['Mở web', 'Link trong tin mở đúng công ty của bot.'],
          ['Không muốn nhận tin của một công ty', 'Không cài bot, hoặc tắt bot trong Cài đặt của công ty đó. Việc chờ duyệt vẫn nằm trên web.']], '36% 64%'),
      hop('luu', 'Một bot không dùng được cho hai công ty: dán mã bot đang dùng ở công ty khác thì web báo và không lưu.'),
      hop('luu', 'Công ty đang tạm dừng thì bot của nó báo là chưa gửi được. Bật lại công ty trên web rồi nhắn lại.'),
      '<h2>Trong Claude Desktop</h2><p>Mỗi công ty là một thư mục riêng ở thanh bên trái, bên trong có CEO và các phòng của công ty đó. CEO chỉ làm việc của thư mục mình. Nhờ CEO công ty này làm việc của công ty kia thì CEO sẽ mời anh/chị sang đúng chỗ.</p>',
      hop('ok', 'Gõ <code>/trangthai</code> cho từng bot, bot nào trả lời đúng tên công ty của bot đó.'), muc='E3')

P = 'PHẦN F · BẢO TRÌ'
trang(P, 'Cập nhật lên bản mới',
      buoc('Giải nén gói <code>.zip</code> mới ra chỗ bất kỳ.', 'Nhấp đúp <b>CAP-NHAT</b> trong thư mục vừa giải nén.',
           'Tệp tự nhận ra bản đang cài ' + so(1) + ' và làm luôn. Bấm <b>Yes</b> nếu Windows hỏi quyền, chờ tới dòng <b>ĐÃ CẬP NHẬT</b> ' + so(2) + '.', 'Khi đội rảnh, đóng hẳn rồi mở lại Claude Desktop. Chưa mở lại thì CEO vẫn dùng cách làm của bản cũ. Cửa sổ có dòng <b>Plugin đã đổi</b> thì vào <b>Plugins</b>, gỡ VanPhongAI cũ, tải lên lại <code>vanphong-ai-plugin.zip</code>.'),
      anh('w4-capnhat', chu='Cửa sổ cập nhật, số bản trong ảnh là ví dụ', dau=[(1, 20.5, 29.5), (2, 30.5, 78)]),
      bang(['Giữ nguyên', 'Thay đổi'], [['Dữ liệu công ty, bot Telegram, mật khẩu, kho sao lưu, các đoạn chat', 'Web ngừng khoảng 1 phút. Địa chỉ nhanh từ xa đổi, bot sẽ nhắn link mới. Tab web còn hiện biểu tượng cũ thì bấm Ctrl + F5.']], '50% 50%'),
      hop('luu', 'Bản mới được đặt vào đúng thư mục cũ nên tên thư mục không đổi. Từ lần sau, có thể nhấp đúp <b>CAP-NHAT</b> ngay trong <code>C:\\VanPhongAI</code>: tệp tự tìm gói mới ở Tải xuống và Màn hình nền.'),
      '<h2>Lỡ xoá thư mục C:\\VanPhongAI?</h2><p>Công ty và bộ nhớ nằm ở <code>C:\\CongTyAI</code> nên vẫn còn. Giải nén gói mới rồi nhấp đúp <b>CAP-NHAT</b> như trên: tệp tự cài lại phần mềm vào đúng chỗ cũ, vài phút là xong. Máy cần có mạng.</p>',
      hop('cam', 'Đừng dùng CAI-DAT-NHANH để lên bản mới, và không cần gỡ bản cũ. Cập nhật lỗi giữa chừng thì máy tự quay về bản đang dùng.'), muc='F1')

trang(P, 'Đổi máy hoặc cài lại: lấy bộ nhớ cũ',
      '<p>Chỉ làm được khi máy cũ đã sao lưu lên GitHub (phần B4).</p>',
      buoc('Trên máy mới, cài như phần A, đặt <b>đúng tên công ty cũ</b>.', 'Khi được hỏi <b>“Công ty này đã từng sao lưu…”</b>, gõ <code>c</code>. Lỡ bỏ qua thì nhấp đúp <b>KHOI-PHUC-BO-NHO</b>.',
           'Nhập địa chỉ kho ' + so(1) + ', dán mã GitHub ' + so(2) + ' rồi bấm Enter.', 'Xem ngày sao lưu và số trang có đúng công ty mình không ' + so(3) + '.',
           'Gõ <code>KHOI PHUC</code> ' + so(4) + ' rồi bấm Enter.'),
      anh('w5-khoiphuc', chu='Cửa sổ khôi phục, số liệu trong ảnh là ví dụ', dau=[(1, 82, 33.5), (2, 49, 48), (3, 60, 67), (4, 42, 97)]),
      '<h2>Sau khi khôi phục</h2>',
      buoc('Mở đoạn chat CEO, gõ <code>/truc-ban</code>. CEO không hỏi lại những phần đã duyệt.', 'Làm lại phần B1 (Telegram), B2 (truy cập từ xa) và gắn lại kho ở B4.', 'Xem trang <b>Tuần này</b>, bài cũ nào không đăng nữa thì bỏ.'),
      hop('cam', 'Khôi phục sẽ <b>thay</b> dữ liệu đang có trên máy. Bản đang có được cất vào thư mục <code>luu-tru</code> trước khi thay. Đoạn chat của máy cũ không chuyển sang được.'), muc='F2')

trang(P, 'Trục trặc với CEO và đội AI',
      bang(['Hiện tượng', 'Cách xử lý'], [
          ['Web báo “Trực ban chưa trực”', 'Mở Claude Desktop, vào đoạn chat CEO, gõ <code>/truc-ban</code>, nhấn Enter.'],
          ['Có đoạn chat tên <b>CEO phụ</b>', 'Nhắn việc ở đoạn CEO chính, rồi lưu trữ đoạn phụ (phần C11).'],
          ['Lịch chạy sai giờ, chênh nhiều tiếng', 'Đồng hồ máy chủ sai. Vào Cài đặt Windows → Ngày và giờ, bấm <b>Đồng bộ ngay</b>.'],
          ['Lỡ xoá đoạn chat CEO', 'Nhờ người cài đặt chạy <code>KHOI-DONG-VAN-PHONG.cmd -CeoMoi</code> để mở CEO mới.'],
          ['Đã quyết trong chat mà web vẫn hiện thẻ', 'Tải lại trang web. Vừa cập nhật bản mới thì đóng hẳn rồi mở lại Claude Desktop.'],
          ['Giao việc nhưng chưa ai làm', 'Xem Claude Desktop có đang chờ bấm cho phép không. Đội chỉ chạy khoảng 5 đoạn chat cùng lúc nên có thể đang xếp hàng.'],
          ['Dải đỏ “Đang tạm dừng đăng bài”', 'Đọc lý do ghi trên dải. Ghi “máy văn phòng đang gặp sự cố” thì gọi người cài đặt.'],
          ['CEO báo công ty khác đang dùng Chrome', 'Bình thường: hai công ty dùng chung một Chrome nên phải đợi lượt.']], '36% 64%'),
      hop('luu', 'Chưa thấy đúng hiện tượng thì xem tiếp phần F4.'), muc='F3')

trang(P, 'Trục trặc với web, kết nối và máy',
      bang(['Hiện tượng', 'Cách xử lý'], [
          ['Web trên máy chủ không mở được', 'Nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>, chờ khoảng 1 phút.'],
          ['Lỡ xoá thư mục <code>C:\\VanPhongAI</code>', 'Giải nén gói mới, nhấp đúp <b>CAP-NHAT</b>. Phần mềm được cài lại, công ty giữ nguyên.'],
          ['Bot báo “Đang khởi động” quá 2 phút', 'Nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>, bấm <b>Yes</b> khi Windows hỏi quyền.'],
          ['Link từ xa không mở được', 'Gõ <code>/web</code> cho bot để lấy link mới. Không có link thì kiểm máy chủ còn bật không.'],
          ['Quên mật khẩu từ xa', 'Ngồi ở máy chủ, vào <b>Cài đặt → Truy cập từ xa</b>, đặt mật khẩu mới.'],
          ['Tổng quan báo sao lưu GitHub bị lỗi', 'Thường do mã hết hạn. Tạo mã mới theo phần B4, dán lại, bấm <b>Sao lưu lên GitHub ngay</b>.'],
          ['Sao lưu báo kho đã có bộ nhớ cũ', 'Máy mới đang gắn vào kho của lần cài trước. Làm phần F2 để lấy bộ nhớ về trước.'],
          ['Một công ty ghi mãi “Đang khởi động”, công ty kia vẫn chạy', 'Chờ vài phút, máy tự bật lại. Quá 10 phút thì nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>.'],
          ['Máy vừa khởi động lại', 'Đăng nhập Windows một lần để Claude Desktop chạy. Các phần khác tự lên.']], '36% 64%'),
      hop('luu', 'Khi nhờ hỗ trợ, chụp màn hình và nói rõ lúc mấy giờ. Che địa chỉ web có chữ <code>token</code> trước khi gửi.'), muc='F4')

KIEM = ['Web mở được trên máy chủ, không báo “Trực ban chưa trực”.', 'Claude Desktop có đoạn chat CEO và đủ các phòng.', 'Đã duyệt 6 chủ đề và thẻ Tổng kết.',
        'Bot Telegram trả lời khi gõ <code>/trangthai</code>.', 'Điện thoại mở được web bằng mạng di động và đăng nhập được.',
        'Thẻ Sao lưu ghi “Đã kết nối GitHub”, kho có bản <code>latest-backup</code>.', 'Máy không tự ngủ, đồng hồ máy đúng giờ Việt Nam.', 'Đã giao thử một việc nhỏ và nhận được kết quả.']
trang(P, 'Kiểm tra lần cuối', '<p>Làm đủ các dòng dưới đây là văn phòng đã sẵn sàng.</p><ul class="kiem">' + ''.join(f'<li>{x}</li>' for x in KIEM) + '</ul>',
      '<h2>Năm điều giữ an toàn</h2>',
      buoc('Không gửi mã bot, mã GitHub, mật khẩu từ xa cho ai, kể cả dán vào đoạn chat với AI.', 'Không gửi ảnh chụp địa chỉ web có chữ <code>token</code>.', 'Kho GitHub luôn để <b>Private</b>.',
           'Đọc kỹ trước khi bấm <b>Duyệt</b>, nhất là giá bán và tiền quảng cáo.', 'Nghi lộ mật khẩu thì vào <b>Truy cập từ xa</b>, đổi mật khẩu và đăng xuất mọi máy.'),
      '<div class="ghi"><b>Ghi lại để dùng sau</b><table>' + ''.join(f'<tr><td>{x}</td><td></td></tr>' for x in ('Tên công ty khi cài', 'Tên bot Telegram', 'Địa chỉ kho GitHub', 'Ngày hết hạn mã GitHub', 'Người cài đặt, số điện thoại'))
      + '</table>Không ghi mật khẩu hay mã vào đây.</div>', muc='F5')
xuat(sys.argv[1])
