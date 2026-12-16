import sys

from khung import anh, bang, buoc, cat_het, chat, form, hai, hop, mh, so, trang, xuat

cat_het()
P = 'PHẦN A · CÀI ĐẶT'
trang(P, 'Chuẩn bị trước khi cài',
      bang(['Cần có', 'Ghi chú'], [
          ['<b>Máy Windows</b>', 'Windows 10, 11 hoặc Windows Server 2022. Máy phải bật suốt ngày thì đội AI mới làm việc suốt ngày.'],
          ['<b>Claude Desktop</b>', 'Tải ở <b>claude.ai/download</b>, cài và đăng nhập trước. Cần gói Claude trả phí, nên dùng gói Max vì cả đội cùng làm.'],
          ['<b>Gói cài</b>', 'Tệp <code>VanPhongAI-v5.3.71.zip</code> do người cài đặt gửi.'],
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
      buoc('Nhấp chuột phải vào <code>VanPhongAI-v5.3.71.zip</code>, chọn <b>Extract All…</b>, chọn ổ <code>C:\\</code>.',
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
           'Cửa sổ đen hiện ra và tự tải những thứ còn thiếu. Để yên, đừng đóng. Lần cài thử gần nhất mất khoảng 3 phút; mạng chậm thì lâu hơn.',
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
          [so(4), 'Đã từng sao lưu lên GitHub chưa?', 'Cài lần đầu: bấm Enter. <b>Cài lại hoặc đổi máy: gõ <code>c</code></b> rồi xem phần D2.']], '7% 40% 53%'),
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
      hop('ok', 'Trên web không còn dòng “Trực ban chưa trực”. Từ lúc này anh/chị giao việc trên web hoặc Telegram, không cần gõ trong Claude Desktop nữa.'),
      hop('luu', 'Claude Desktop phải luôn mở trên máy chủ. App chỉ cho khoảng 5 đoạn chat chạy cùng lúc, nên đội làm lần lượt là bình thường.'), muc='A6')

trang(P, 'Bước 6. Trả lời phỏng vấn và duyệt hồ sơ',
      hai(anh('t-phong-van', chu='Khung phỏng vấn tự mở ở lần đầu vào web', dau=[(1, 62, 94), (2, 5, 61)]),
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
           [['Bộ nhớ AI, sổ tay doanh nghiệp, phiếu việc, kỹ năng đã học, bài viết dạng chữ', 'Mã bot Telegram, mật khẩu truy cập từ xa, mã Google, kết nối quảng cáo, ảnh và video']], '50% 50%'))

P = 'PHẦN C · SỬ DỤNG HẰNG NGÀY'
trang(P, 'Làm quen màn hình chính',
      anh('t-doi', chu='Trang Đội AI làm việc: ai đang làm gì, việc đi từ người nào sang người nào',
          dau=[(1, 12, 10.3), (2, 11, 15), (3, 11, 28.3), (4, 80, 10.2), (5, 11, 43), (6, 60, 45)]),
      bang(['', 'Mục', 'Để làm gì'], [
          [so(1), '<b>Giao việc mới</b>', 'Giao một việc bằng lời bình thường.'], [so(2), '<b>Nhắn CEO</b>', 'Hỏi và trao đổi trực tiếp với CEO.'],
          [so(3), '<b>Hộp thư</b>', 'Mọi việc đang chờ anh/chị. Con số là số việc còn chờ.'],
          [so(4), '<b>Dải vàng</b>', 'Có hồ sơ chờ duyệt. Bấm <b>Xem và duyệt</b> để tới thẳng nơi duyệt.'],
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

trang(P, 'Duyệt việc',
      '<p>Đội tự làm phần nghiên cứu và bản nháp. Những việc ảnh hưởng ra bên ngoài luôn dừng lại chờ anh/chị: <b>đăng bài, tiền quảng cáo, giá bán, gửi tin cho khách, xoá dữ liệu</b>.</p>',
      hai(anh('t-bai', chu='Bài Fanpage chờ duyệt tự bật lên khi mở web', dau=[(1, 4, 89), (2, 26, 82.6), (3, 49, 82.6)]),
          bang(['', 'Nút', 'Kết quả'], [[so(1), 'Đồng ý', 'Bài được hẹn giờ đăng.'], [so(2), 'Nhắn AI sửa', 'Ghi chỗ cần sửa, AI gửi lại bản mới.'], [so(3), 'Để sau', 'Bài chờ ở trang <b>Tuần này</b>.']], '14% 36% 50%'), 'rong'),
      hop('luu', 'Chưa bấm <b>Đồng ý</b> thì bài không được đăng, kể cả khi đã tới giờ.'),
      '<h2>Xem lịch bài trong tuần</h2><p>Vào trang <b>Tuần này</b>, bấm từng ngày để xem bài. Bấm <b>Duyệt ngay</b> ' + so(4) + ' để duyệt lần lượt.</p>',
      anh('t-tuan-nay', '80%', dau=[(4, 82.5, 31.3), (5, 79, 89)], cls='giua'),
      '<p>Cần dừng gấp mọi bài sắp đăng thì bấm <b>Tạm dừng đăng bài</b> ' + so(5) + '. Bài đã nằm trong lịch của Facebook thì phải gỡ trên Facebook.</p>', muc='C3')

trang(P, 'Theo dõi công việc',
      '<h2>Phiếu việc</h2><p>Mỗi việc là một phiếu. Bấm vào phiếu để đọc kết quả, viết bình luận hoặc yêu cầu làm lại.</p>', anh('t-phieu', '84%', cls='giua'),
      '<h2>Tổng quan và Lịch tự chạy</h2>',
      hai(anh('t-tong-quan', chu='Tổng quan: số việc đang làm, chi tiêu, việc chờ duyệt'), anh('t-lich', chu='Lịch tự chạy: những việc đội tự làm theo giờ')),
      '<h2>Phiếu bị kẹt</h2><p>Phiếu kẹt vì cần anh/chị sẽ nằm ở <b>Hộp thư → Cần anh/chị</b>. Làm xong phần của mình thì bấm <b>Cho chạy lại</b>, không cần nữa thì bấm <b>Huỷ việc</b>.</p>',
      hop('luu', 'Muốn biết nhanh tình hình, nhắn CEO: “Hôm nay đội làm được gì, còn vướng gì?”'), muc='C4')

trang(P, 'Dùng trên điện thoại',
      '<div class="bon">' + anh('m-doi', chu='Đội AI') + anh('m-hop-thu', chu='Hộp thư') + anh('m-ceo', chu='Nhắn CEO') + anh('m-bai', chu='Duyệt bài') + '</div>',
      '<p>Thanh dưới cùng có đủ các trang chính. Nút tròn ở giữa là <b>Giao việc</b>, số đỏ là việc đang chờ.</p>',
      '<h2>Các lệnh trong bot Telegram</h2>',
      bang(['Gõ', 'Để làm gì'], [
          ['Tin nhắn bình thường', 'Giao việc hoặc hỏi CEO. CEO trả lời ngay trong Telegram.'], ['<code>/duyet</code>', 'Xem mọi việc đang chờ anh/chị.'],
          ['<code>/web</code>', 'Lấy địa chỉ web đang dùng.'], ['<code>/trangthai</code>', 'Xem CEO có đang trực không.'],
          ['<code>/dungqc</code>', 'Dừng mọi việc AI tự làm với quảng cáo. Quảng cáo đang chạy vẫn chạy.'], ['<code>/chaylaiqc</code>', 'Cho AI làm việc với quảng cáo trở lại.'],
          ['<code>/tathetqc</code>', 'Tắt hết quảng cáo văn phòng đang quản lý.']], '30% 70%'),
      '<h2>Một ngày của anh/chị</h2>',
      bang(['Lúc', 'Việc'], [['Sáng, 5 phút', 'Mở Hộp thư, duyệt những gì đang chờ.'], ['Trong ngày', 'Trả lời câu hỏi của đội khi bot nhắn.'], ['Tối, 5 phút', 'Đọc báo cáo của CEO, giao việc cho hôm sau.']], '30% 70%'), muc='C5')

P = 'PHẦN D · BẢO TRÌ'
trang(P, 'Cập nhật lên bản mới',
      buoc('Giải nén gói <code>.zip</code> mới ra chỗ bất kỳ.', 'Nhấp đúp <b>CAP-NHAT</b> trong thư mục vừa giải nén.',
           'Bấm <b>Enter</b> để đồng ý ' + so(1) + ', bấm <b>Yes</b> nếu Windows hỏi quyền. Chờ tới dòng <b>ĐÃ CẬP NHẬT</b> ' + so(2) + '.', 'Khi đội rảnh, đóng hẳn rồi mở lại Claude Desktop.'),
      anh('w4-capnhat', chu='Cửa sổ cập nhật, số bản trong ảnh là ví dụ', dau=[(1, 36, 56.5), (2, 31, 74.5)]),
      bang(['Giữ nguyên', 'Thay đổi'], [['Dữ liệu công ty, bot Telegram, mật khẩu, kho sao lưu, các đoạn chat', 'Web ngừng khoảng 1 phút. Địa chỉ nhanh từ xa đổi, bot sẽ nhắn link mới.']], '50% 50%'),
      hop('luu', 'Bản mới được đặt vào đúng thư mục cũ nên tên thư mục không đổi. Từ lần sau, có thể nhấp đúp <b>CAP-NHAT</b> ngay trong <code>C:\\VanPhongAI</code>: tệp tự tìm gói mới ở Tải xuống và Màn hình nền.'),
      hop('cam', 'Đừng dùng CAI-DAT-NHANH để lên bản mới, và không cần gỡ bản cũ. Cập nhật lỗi giữa chừng thì máy tự quay về bản đang dùng.'), muc='D1')

trang(P, 'Đổi máy hoặc cài lại: lấy bộ nhớ cũ',
      '<p>Chỉ làm được khi máy cũ đã sao lưu lên GitHub (phần B4).</p>',
      buoc('Trên máy mới, cài như phần A, đặt <b>đúng tên công ty cũ</b>.', 'Khi được hỏi <b>“Công ty này đã từng sao lưu…”</b>, gõ <code>c</code>. Lỡ bỏ qua thì nhấp đúp <b>KHOI-PHUC-BO-NHO</b>.',
           'Nhập địa chỉ kho ' + so(1) + ', dán mã GitHub ' + so(2) + ' rồi bấm Enter.', 'Xem ngày sao lưu và số trang có đúng công ty mình không ' + so(3) + '.',
           'Gõ <code>KHOI PHUC</code> ' + so(4) + ' rồi bấm Enter.'),
      anh('w5-khoiphuc', chu='Cửa sổ khôi phục, số liệu trong ảnh là ví dụ', dau=[(1, 82, 33.5), (2, 49, 48), (3, 60, 67), (4, 42, 97)]),
      '<h2>Sau khi khôi phục</h2>',
      buoc('Mở đoạn chat CEO, gõ <code>/truc-ban</code>. CEO không hỏi lại những phần đã duyệt.', 'Làm lại phần B1 (Telegram), B2 (truy cập từ xa) và gắn lại kho ở B4.', 'Xem trang <b>Tuần này</b>, bài cũ nào không đăng nữa thì bỏ.'),
      hop('cam', 'Khôi phục sẽ <b>thay</b> dữ liệu đang có trên máy. Bản đang có được cất vào thư mục <code>luu-tru</code> trước khi thay. Đoạn chat của máy cũ không chuyển sang được.'), muc='D2')

trang(P, 'Khi gặp trục trặc',
      bang(['Hiện tượng', 'Cách xử lý'], [
          ['Web trên máy chủ không mở được', 'Nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>, chờ khoảng 1 phút.'],
          ['Web báo “Trực ban chưa trực”', 'Mở Claude Desktop, vào đoạn chat CEO, gõ <code>/truc-ban</code>, nhấn Enter.'],
          ['Lỡ xoá đoạn chat CEO', 'Nhờ người cài đặt chạy <code>KHOI-DONG-VAN-PHONG.cmd -CeoMoi</code> để mở CEO mới.'],
          ['Giao việc nhưng chưa ai làm', 'Xem Claude Desktop có đang chờ bấm cho phép không. Đội chỉ chạy khoảng 5 đoạn chat cùng lúc nên có thể đang xếp hàng.'],
          ['Bot báo “Đang khởi động” quá 2 phút', 'Nhấp đúp <b>KHOI-DONG-VAN-PHONG</b>, bấm <b>Yes</b> khi Windows hỏi quyền.'],
          ['Link từ xa không mở được', 'Gõ <code>/web</code> cho bot để lấy link mới. Không có link thì kiểm máy chủ còn bật không.'],
          ['Quên mật khẩu từ xa', 'Ngồi ở máy chủ, vào <b>Cài đặt → Truy cập từ xa</b>, đặt mật khẩu mới.'],
          ['Tổng quan báo sao lưu GitHub bị lỗi', 'Thường do mã hết hạn. Tạo mã mới theo phần B4, dán lại, bấm <b>Sao lưu lên GitHub ngay</b>.'],
          ['Sao lưu báo kho đã có bộ nhớ cũ', 'Máy mới đang gắn vào kho của lần cài trước. Làm phần D2 để lấy bộ nhớ về trước.'],
          ['Dải đỏ “Đang tạm dừng đăng bài”', 'Đọc lý do ghi trên dải. Ghi “máy văn phòng đang gặp sự cố” thì gọi người cài đặt.'],
          ['Máy vừa khởi động lại', 'Đăng nhập Windows một lần để Claude Desktop chạy. Các phần khác tự lên.']], '36% 64%'),
      hop('luu', 'Khi nhờ hỗ trợ, chụp màn hình và nói rõ lúc mấy giờ. Che địa chỉ web có chữ <code>token</code> trước khi gửi.'), muc='D3')

KIEM = ['Web mở được trên máy chủ, không báo “Trực ban chưa trực”.', 'Claude Desktop có đoạn chat CEO và đủ các phòng.', 'Đã duyệt 6 chủ đề và thẻ Tổng kết.',
        'Bot Telegram trả lời khi gõ <code>/trangthai</code>.', 'Điện thoại mở được web bằng mạng di động và đăng nhập được.',
        'Thẻ Sao lưu ghi “Đã kết nối GitHub”, kho có bản <code>latest-backup</code>.', 'Máy không tự ngủ, đúng múi giờ Việt Nam.', 'Đã giao thử một việc nhỏ và nhận được kết quả.']
trang(P, 'Kiểm tra lần cuối', '<p>Làm đủ các dòng dưới đây là văn phòng đã sẵn sàng.</p><ul class="kiem">' + ''.join(f'<li>{x}</li>' for x in KIEM) + '</ul>',
      '<h2>Năm điều giữ an toàn</h2>',
      buoc('Không gửi mã bot, mã GitHub, mật khẩu từ xa cho ai, kể cả dán vào đoạn chat với AI.', 'Không gửi ảnh chụp địa chỉ web có chữ <code>token</code>.', 'Kho GitHub luôn để <b>Private</b>.',
           'Đọc kỹ trước khi bấm <b>Duyệt</b>, nhất là giá bán và tiền quảng cáo.', 'Nghi lộ mật khẩu thì vào <b>Truy cập từ xa</b>, đổi mật khẩu và đăng xuất mọi máy.'),
      '<div class="ghi"><b>Ghi lại để dùng sau</b><table>' + ''.join(f'<tr><td>{x}</td><td></td></tr>' for x in ('Tên công ty khi cài', 'Tên bot Telegram', 'Địa chỉ kho GitHub', 'Ngày hết hạn mã GitHub', 'Người cài đặt, số điện thoại'))
      + '</table>Không ghi mật khẩu hay mã vào đây.</div>', muc='D4')
xuat(sys.argv[1])
