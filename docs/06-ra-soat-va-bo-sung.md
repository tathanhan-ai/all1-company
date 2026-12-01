# 06. Rà soát gói all1-company: cái gì ghép với cái gì, thiếu gì, đã bù gì, còn gì

Ngày rà soát: 2026-11-29. Phạm vi: toàn bộ gói trong `plugins/all1-company/`.

## 1. Kết luận

- Gói hiện có 90 skill: 8 skill của plugin, 37 skill lõi (CEO và 5 vai lõi), 45 skill của 10 vai module.
- 16 hồ sơ nhân sự: 6 vai lõi, 10 vai module. Hai vai module mới là `web-seo` và `san-xuat`.
- Mọi vai module đã có thân skill đầy đủ, không còn dừng ở danh mục.
- Thêm 6 mẫu đội theo loại hình doanh nghiệp và một kho skill ngoài đã thẩm định.
- Chưa có skill nào được chạy thử với agent thật. Đây là điểm yếu lớn nhất còn lại. Việc thử nằm ở bước chạy trên máy sạch.

## 2. Các skill ghép với nhau thế nào

### Dây chuyền lõi, từ mục tiêu tới bài đăng

| Bước | Skill | Vai | Nhận | Trả |
|---|---|---|---|---|
| 1 | `lap-ke-hoach-muc-tieu` | CEO | Mục tiêu 6 dòng của chủ | Chuỗi phiếu việc |
| 2 | `quet-noi-dau`, `quet-xu-huong` | Nghiên cứu | Nơi quét đã duyệt | Nỗi đau có câu nguyên văn và link |
| 3 | `kich-ban-video-ngan`, `bai-dang-mang-xa-hoi` | Content | Nỗi đau, tuyến nội dung, ngân hàng hook | Kịch bản 4 cột, bài gốc |
| 4 | `cong-kiem-duyet` | Leader | Bản nháp | Điểm 5 trục, điểm sửa |
| 5 | Chủ duyệt | Chủ | Bản đã qua chấm | Lời duyệt nguyên văn |
| 6 | `video-mot-khung-hinh`, `anh-bai-dang-banner` | Media | Kịch bản đã duyệt, bộ nhận diện | 4 file chuẩn bị dựng, mô tả hình |
| 7 | `ban-giao-all1` hoặc vai `san-xuat` | Media, Sản xuất | Bộ file dựng | Gói cho ALL1 WorkFlow, hoặc file MP4 |
| 8 | `goi-dang-da-kenh`, `ban-giao-all1` | Social | Nội dung đã duyệt, file đã dựng | Gói đăng cho ALL1 Browser, trạng thái `CHỜ VẬN HÀNH` |
| 9 | `bao-cao-kenh`, `doc-pheu-kpi` | Social, Leader | Số liệu người vận hành xuất | Giữ, sửa hay dừng một hướng |
| 10 | `ngan-hang-hook`, `vong-doi-skill` | Content, CEO | Kết quả từng bài, lỗi lặp | Bài học, skill được sửa |

### Vòng điều hành của CEO

`dieu-phoi-bang-viec` quét bảng theo lịch, `bao-cao-dieu-hanh` báo ngày và tuần, `quan-tri-doi` nâng hạ nấc quyền, `vong-doi-skill` biến việc lặp thành skill, `tim-skill-bo-sung` tìm skill ngoài khi một vai thiếu, `xuat-tai-lieu` ra file cho chủ, `dong-bo-notion` đẩy bộ não lên Notion.

### Vai module nối vào đâu

| Vai module | Nối vào dây chuyền ở | Ai chấm |
|---|---|---|
| `seeding` | Sau bước 5: kế hoạch seeding, brief cho người hợp tác | `leader` |
| `facebook-ads`, `tiktok-ads`, `google-ads` | Sau bước 5: kế hoạch và mẫu quảng cáo; sau bước 9: đọc số | Số do `so-lieu` chấm, kế hoạch và mẫu do `leader` chấm |
| `sale-cskh` | Song song: FAQ, kịch bản tư vấn, báo cáo hội thoại nuôi lại bước 2 | `san-pham-dao-tao` hoặc `leader` |
| `san-pham-dao-tao` | Trước bước 3: gói sản phẩm, bảng giá là nguồn dữ kiện | `sale-cskh` hoặc `leader` |
| `so-lieu` | Sau bước 9: đối soát doanh thu, cảnh báo lệch ngân sách | CEO |
| `tech` | Ngoài dây chuyền: sơ đồ công cụ, hướng dẫn kết nối | CEO |
| `web-seo` | Song song: trang đích, hồ sơ Google, đánh giá | `leader`, phần kỹ thuật `tech` |
| `san-xuat` | Bước 7: thay người dựng tay khi máy đã cài phần mềm | `media`, rồi chủ |

## 3. Chỗ thiếu và yếu đã tìm thấy, và đã bù thế nào

| Chỗ thiếu hoặc yếu | Hậu quả nếu để nguyên | Đã bù |
|---|---|---|
| 8 vai module chỉ có danh mục, không có thân skill | Vai module làm việc theo vài dòng mô tả, người chấm không có danh sách kiểm | Viết đủ 35 thân skill; hồ sơ nạp sẵn skill của vai |
| Không có trạng thái cho việc đã bàn giao nhưng người vận hành chưa làm | Phiếu bị ghi `XONG` khi bài chưa đăng | Thêm `CHỜ VẬN HÀNH`; chỉ `XONG` khi có link báo lại |
| Luật "2 vòng" lẫn lộn giữa vòng sửa và vòng chấm | CEO và nhân sự đếm khác nhau | Thống nhất một ô `vong_cham` ở mọi skill, hồ sơ, mẫu báo cáo |
| Ai ghi `ĐÃ DUYỆT` vào trang bộ não không rõ | Nhân sự tự đánh dấu đã duyệt | Chỉ CEO ghi, sau khi có lời duyệt nguyên văn; đã sửa 6 skill |
| Nấc quyền không đổi cách chạy | Nấc 1 và nấc 4 chạy y như nhau | Nấc 1 đến 3: mọi kết quả qua chủ |
| Thứ tự nạp bộ não đặt thương hiệu trước nghiên cứu | Định vị viết khi chưa có nỗi đau và đối thủ | Đổi thứ tự: sản phẩm, nơi quét, nỗi đau và đối thủ, thương hiệu, nhận diện, FAQ, kênh, tuyến nội dung |
| Thiếu 4 việc lõi: tuyến nội dung, khủng hoảng, xu hướng, thiết lập kênh | Lịch nội dung không có khung; lỗi tới tay khách không có quy trình | Thêm `tuyen-noi-dung`, `xu-ly-khung-hoang`, `quet-xu-huong`, `thiet-lap-kenh` |
| File `templates/LUAT-CHUNG.md` tự nạp như luật khi đọc thư mục khuôn | Phiên cài đặt bị nhiễm luật của công ty | Đổi tên thành `LUAT-CHUNG.md`, chỉ thành `CLAUDE.md` khi chép vào thư mục thương hiệu |
| Không có đường nâng cấp công ty đang chạy | Bản mới của gói ghi đè skill thương hiệu đã sửa | Thêm skill `/all1-company:nang-cap`, bản gốc lưu ở `brain/luu-tru/khuon-goc/` |
| Không có cách tự kiểm sau khi dựng | Lỗi chép thiếu file chỉ lộ khi chạy | Thêm skill `/all1-company:kiem-tra` |
| Không có việc SEO, bản đồ, đánh giá, trang đích | Cửa hàng và dịch vụ tại chỗ thiếu kênh tìm khách chính | Vai module `web-seo`, 7 skill |
| Media chỉ ra file chuẩn bị, không ai dựng | Phụ thuộc hoàn toàn người dựng tay | Vai module `san-xuat`, 3 skill, tuỳ chọn |
| Đội hình đề xuất không dựa trên loại hình kinh doanh | Mỗi lần triển khai phải nghĩ lại từ đầu | 6 mẫu đội trong `brain/doi-ngu/mau-doanh-nghiep/` |
| Không có nơi ghi skill ngoài đã thẩm định | Mỗi công ty tìm lại, dễ cài nhầm thứ rủi ro | `brain/doi-ngu/kho-skill-ngoai.md` và skill `tim-skill-bo-sung` |
| Lời khách: cổng kiểm duyệt và skill viết bài hiểu khác nhau | Bài mở bằng câu than của khách bị chấm 0 điểm | Tách rõ: câu than nỗi đau cần nguồn; lời khen, kết quả của khách cụ thể cần dòng cho phép |

## 4. Còn thiếu, còn yếu, chưa làm

| Việc | Mức ảnh hưởng | Đề xuất |
|---|---|---|
| Chưa skill nào được thử với agent thật theo cách "cho chạy không có skill, rồi có skill" | Cao. Skill có thể đúng dạng thức mà agent vẫn làm lệch | Chạy trên máy sạch theo `HUONG-DAN-MAY-SACH.md`; mỗi lỗi ghi vào `so-bai-hoc.md`, sửa skill bằng `vong-doi-skill` |
| CEO thấy mô tả của mọi skill đã chép vào công ty | Trung bình. Nhiều vai module bật thì CEO chọn skill kém đi | Mô tả skill nhân sự đều ghi "CEO giao, không tự làm". Skill module chỉ được chép khi bật vai. Nếu vẫn nhiễu, đặt `skillOverrides` kiểu chỉ hiện tên cho skill nhân sự trong `.claude/settings.json` |
| Vai `san-xuat` có công cụ chạy lệnh, đường dựng chưa chạy thử | Cao với ai bật vai này | Giữ `TẮT` mặc định. Dựng thử một video trên máy yếu nhất trước khi dùng cho khách |
| Khung video của Media đặt chữ sát mép trên và đáy | Trung bình. Giao diện nền tảng có thể che chữ | Soát lại các số mặc định trong `bo-nhan-dien-thuong-hieu` sau lần dựng thử đầu tiên |
| Nội dung pháp lý chỉ ở mức câu hỏi nhắc | Trung bình. Luật quảng cáo, dữ liệu cá nhân, ngành có điều kiện | Không chép danh sách kiểm luật từ nguồn cộng đồng khi chưa có người có chuyên môn soát |
| Chưa có skill cho Shopee, Zalo OA chăm khách, livestream | Trung bình với mẫu bán hàng online | Không tìm được nguồn dùng được; viết khi có doanh nghiệp thí điểm |
| Chưa có bộ đo tự động (`evals/`) của plugin | Thấp. Bộ đo không nạp được luật và hồ sơ của công ty đã dựng | Dùng skill `kiem-tra` với 3 bài thử hành vi |
| Đồng bộ Notion một chiều | Thấp | Giữ nguyên; sửa trên Notion sẽ bị ghi đè |
| ALL1 chưa có API cho agent | Cao về tốc độ, không ảnh hưởng an toàn | Bàn giao bằng file; chuẩn đề xuất ở `docs/03` |
| Văn phòng Pixel Agents: nhân sự đứng cạnh CEO, nhãn chưa đúng tên vai | Thấp | Chấp nhận ở bản này |

## 5. Thứ tự nên làm tiếp

1. Chạy `HUONG-DAN-MAY-SACH.md` trên máy sạch với một thương hiệu thật, hết bước 7.
2. Ghi mọi chỗ agent làm lệch; sửa đúng skill đó.
3. Bật một vai module theo mẫu đội của thương hiệu đó, chạy hết huấn luyện.
4. Chỉ sau đó mới thử `san-xuat` và văn phòng trực quan.

## 6. Diễn tập trên giấy ngày 2026-11-30

Một agent độc lập đóng vai người cài, CEO và nhân sự với thương hiệu hư cấu "Nha khoa Mầm Xanh", chỉ đọc file. Kết quả: 5 chỗ chặn, 14 chỗ lệch, 4 lỗi nhỏ.

Đã sửa cả 5 chỗ chặn:

| Chỗ chặn | Sửa |
|---|---|
| Luật cấm mọi vai chạy lệnh, trong khi CEO phải chạy lệnh chép của plugin | Luật cho CEO chạy đúng hai loại lệnh: lệnh chép trong skill của plugin, lệnh xem ngày giờ |
| Nhân sự dừng ở mọi chủ đề sức khoẻ, nên doanh nghiệp y tế không viết được bài nào | Chỉ dừng khi mục 8 hồ sơ doanh nghiệp chưa ghi quy định ngành và giấy phép |
| Nghiên cứu dừng khi chưa có nơi quét, kể cả ở chính phiếu đề xuất nơi quét | Thêm ngoại lệ cho phiếu đó |
| Thứ tự huấn luyện đặt Media trước Content | Đổi thành Nghiên cứu, Content, Media, Social, Leader |
| Bật vai module bị dừng vì thiếu thứ chỉ một skill cần | Thiếu thứ nào thì chỉ skill cần thứ đó chờ |

Chưa sửa, cần quyết khi chạy thật:

- Phiếu `CHỜ DUYỆT` do chủ ra lệnh trực tiếp ghi người làm, người chấm, loại việc thế nào.
- Huấn luyện "3 lần liền" cho loại việc chỉ có một đối tượng, ví dụ một hồ sơ Google.
- Skill `nang-cap` chưa xét `brain/forms`, mẫu doanh nghiệp, kho skill ngoài và `settings.json`.
- Vai `san-xuat` chỉ bị giữ bằng luật chữ và hộp hỏi quyền của app, không có giới hạn kỹ thuật.
- Chưa ai kiểm trên máy thật việc chép gói vào `~/.claude/skills/` có cho ra lệnh `/all1-company:` hay không.

## 7. Bổ sung ngày 2026-11-30: các vai chưa làm việc cùng nhau

Chủ dự án chỉ ra: CEO giao việc nhưng không điều phối để các agent kết hợp. Đúng với bản trước: chỉ có một câu hỏi rủi ro 3 dòng, đường dẫn đầu vào và chấm chéo. Đã thêm skill `phoi-hop-doi`, mẫu bản chung, mục "Gửi vai kế tiếp" trên phiếu, mục "Phối hợp giữa các vai" trong luật. Chưa chạy thử với agent thật; chi phí token tăng thêm một đến hai lượt gọi mỗi vai cho mỗi mục tiêu.

## 8. Bổ sung ngày 2026-11-30: chọn và đánh giá mô hình

Trước đó mô hình chỉ đặt một lần lúc dựng theo bảng cố định. Đã thêm skill `chon-va-cham-mo-hinh` và trang `doi-ngu/mo-hinh.md`: chọn theo từng việc bằng tham số `model` khi gọi agent con, ghi sổ chấm, nâng hạ theo số liệu, thử so sánh 3 phiếu. Giới hạn: chỉ các mô hình Claude; không đo được token hay tiền theo từng vai; người chấm vẫn là AI nên điểm có sai số; các ngưỡng 5, 10 và 3 phiếu là mặc định về phương pháp, chưa kiểm chứng. Chưa chạy thử.

## 9. Bổ sung ngày 2026-11-30: máy thiếu phần mềm

Chủ dự án thử trên máy mới chưa có Git, Node, Python: trợ lý chỉ chuyển sang cách không cần dòng lệnh, không đề nghị cài. Đã thêm lệnh `cai-dat`: kiểm máy, trình danh sách kèm nguồn, giấy phép, dung lượng, hỏi, được đồng ý thì cài bằng `winget` hoặc `brew`, rồi kiểm lại. Mã gói winget đã tra trên một máy Windows; chưa cài thử gói nào qua lệnh này. Dung lượng là ước lượng.

## 10. Bổ sung ngày 2026-11-30: cài tự động theo trường hợp (0.7.0)

Lần thử thật đầu tiên của `cai-dat` 0.6.0 trên Windows Server 2022: chủ phải làm tay khoảng 15 thao tác qua 6 lượt nhắn. Nguyên nhân gốc:

| Vướng | Nguyên nhân |
|---|---|
| Không có winget, cả 5 phần mềm phải cài tay | Skill chỉ có đường winget; Server, LTSC, máy công ty thường không có winget, cài winget cũng lỗi (WindowsAppRuntime) |
| Cài nhầm sang máy khác | Không nói rõ phải cài trên máy đang chạy Claude khi điều khiển từ xa |
| Cài Python 3.15, faster-whisper không cài được (`av` chưa có bản dựng) | Không ghim phiên bản; python.org đưa bản mới nhất lên đầu |
| Hai bản Python lẫn PATH, phải gỡ và xoá tay | Thư viện cài thẳng vào Python của máy |
| FFmpeg giải nén và thêm PATH bằng tay | Không có bước cho FFmpeg dạng zip |
| Khởi động lại app 3 lần | Không nạp lại PATH trong phiên |
| `webrtcvad` (của resemblyzer) đòi trình biên dịch C | Gói chỉ có mã nguồn |

Đã làm: script `cai-dat.ps1` và `cai-dat.sh`. Tải bản zip chính thức vào `%LOCALAPPDATA%\all1` hoặc `~/.all1`, kiểm SHA256 (GitHub `digest`, `SHASUMS256.txt` của nodejs.org), dùng lại phần mềm máy đã có. Python 3.12 riêng qua uv, thư viện trong môi trường riêng, đường dẫn ghi vào `ALL1_PYTHON`. Không cần winget, quyền quản trị hay khởi động lại app. Năm mức cài, hỏi một lần. Có cập nhật plugin (`-CapNhatPlugin`) và gỡ (`-Go`). Thay `webrtcvad` bằng `webrtcvad-wheels`, cài `resemblyzer --no-deps`.

Đã chạy thử: `cai-dat.ps1 -Muc 4 -TaiMoi` trên Windows Server 2022, tải mới toàn bộ vào thư mục thử, hết khoảng 2 phút 10 giây, `kiem_moi_truong.py` báo đủ. Đã chạy `-Muc kiem`, chạy khi máy đã có đủ (bỏ qua hết), và `-Go`. Chưa thử: `cai-dat.sh` trên macOS và Linux (mới kiểm cú pháp và bước tìm tệp phát hành), `-CapNhatPlugin`, máy Windows ARM, máy không có `tar.exe` (Windows 10 trước bản 1803). Thư mục cài nằm quá sâu (đường dẫn dài hơn khoảng 90 ký tự) thì numba (rembg) có thể vượt giới hạn 260 ký tự của Windows; vị trí mặc định không gặp.

## 11. Bổ sung ngày 2026-11-30: ba tầng theo phòng và bộ não theo độ khó (0.8.0)

Chủ ALL1.VN yêu cầu: mỗi phòng có một trưởng phòng điều phối thành viên, CEO chỉ làm việc với trưởng phòng; số phòng tuỳ mô hình doanh nghiệp; vai cần chấm kỹ hay suy nghĩ lâu mới dùng mô hình mạnh.

Đã làm: luật chung mục 2 và 5 chuyển sang ba tầng quyết định, thêm ba loại phiếu (`phong`, `con`, `le`) và trạng thái `CHỜ GIAO`. Skill dùng chung mới `truong-phong`. Bảng "Phòng ban" trong `bots.md`, có cột "Người chấm trưởng phòng". Mỗi mẫu doanh nghiệp có "Phòng gợi ý". `de-xuat-doi-hinh` đề xuất phòng và bộ não theo độ khó, cho phép bật quá 3 vai module khi chủ chọn. `them-nhan-su` xếp vai vào phòng, lập hay tách phòng. `nang-cap` đề xuất bảng "Phòng ban" cho công ty dựng trước 0.8.0 và đề xuất đổi bộ não mặc định đã đổi. Bộ não mặc định đổi: `nghien-cuu`, `san-pham-dao-tao`, `so-lieu` lên `opus`; `sale-cskh` lên `sonnet`.

Giới hạn giữ nguyên: chỉ phiên chính gọi được agent con, nên trưởng phòng quyết còn CEO bấm gọi. Ba tầng là ba tầng quyết định, không phải ba tầng gọi máy.

Rủi ro: thêm một vòng chấm nên chậm hơn và tốn lượt dùng hơn; gói hạn chế có nhiều vai `opus` phải giao lần lượt. Trưởng phòng chấm bài phòng mình dễ dễ dãi, nên bản gộp do người ngoài phòng chấm (mặc định `leader`, hoặc `ceo`). Chưa chạy thử với agent thật.

## 12. Bổ sung ngày 2026-11-30: mỗi phòng một đoạn chat, sổ phiên (0.9.0)

Chủ ALL1.VN đề xuất: mỗi phòng có một đoạn chat, trưởng phòng gắn với đoạn chat đó, thành viên là agent con có tên rõ; cần lưu lại đoạn chat nào gắn với agent con nào để quản lý.

Đã kiểm trước khi làm:

- Tài liệu Claude Code: phiên chính chạy theo một hồ sơ agent thì gọi được agent con; hook nhận `session_id`, `agent_id`, `agent_type`, `agent_transcript_path`; hook `UserPromptSubmit` nhận nội dung lệnh chủ gõ; trên Windows hook chạy bằng Git Bash, không có thì PowerShell.
- Trên máy thử (Claude Code 2.1.330): một agent con có công cụ gọi agent đã gọi được một agent con khác. Vậy câu "agent con không gọi tiếp được ai" ở bản 0.8.0 chỉ đúng vì hồ sơ vai không có công cụ đó.
- Chưa chạy được `claude` ngoài app (chưa đăng nhập), nên hook chưa chạy trong phiên thật. Script đã chạy với dữ liệu mẫu đúng định dạng tài liệu.

Đã làm: cột "Phiên riêng" trong bảng "Phòng ban". Skill dùng chung mới `vao-phong`, chỉ chạy khi chủ gõ. Phiên phòng mở trong cùng thư mục công ty nên vẫn khởi động bằng hồ sơ `ceo`; lệnh `/vao-phong` chuyển phiên sang vai trưởng phòng. Không dùng `claude --agent <vai>` vì app Claude Desktop chưa có chỗ chọn agent cho từng phiên, và hồ sơ trưởng phòng không có công cụ gọi agent. Sổ `brain/doi-ngu/so-phien.md`, hook `ghi-phien.sh` ghi `brain/nhat-ky/phien-tu-dong.jsonl`. CEO, `truong-phong`, `dieu-phoi-bang-viec`, `leader`, luật chung mục 1, 2, 5 đổi theo. `khoi-tao` chép hook; `nang-cap` thêm mục hooks vào `settings.json` mà không thay cả file; `kiem-tra` soát sổ phiên, hook và việc gọi vượt phòng.

Rủi ro:

- Mỗi phiên phòng nạp luật và skill riêng, tốn lượt dùng hơn một phiên. Gói Pro nên để `không`.
- Mọi phiên cùng thư mục đều gọi được mọi agent. Biên giới phòng là luật, không phải khoá; `kiem-tra` bắt lỗi gọi vượt phòng từ nhật ký hook.
- Hai phiên cùng ghi một file: luật chỉ cho phiên phòng ghi phiếu và thành phẩm của phòng mình, CEO giữ bảng việc và sổ.
- Lời báo giữa các phiên dùng công cụ nhắn phiên của app; không có thì chủ chuyển lời. Phiếu là kênh chính nên không mất việc khi lời báo lỡ.
- Máy thiếu Git Bash thì hook báo lỗi, không chặn việc; sổ tay vẫn dùng được.

## 13. Bổ sung ngày 2026-11-30: mỗi nhân sự một đoạn chat, mỗi phòng một nhóm (0.10.0)

Chủ ALL1.VN chốt qua đoạn chat CEO của ALL1.VN, sau hai bước trung gian cùng ngày (mỗi phòng một đoạn chat với agent con là thành viên; rồi trưởng phòng là đoạn chat). Mô hình cuối, theo ảnh chủ chụp nhóm "Phòng Dev" chứa hai đoạn chat "Code" và "Tester", và "Tác vụ xử lý" nằm ngay dưới "Code": mỗi nhân sự là một đoạn chat có tên, mỗi phòng là một nhóm trên thanh bên, tác vụ gắn với từng nhân sự. Không đoạn chat nào sinh tác vụ hay đoạn chat cho vai khác. Bản nháp trước của PR chặn hẳn agent con; chủ xem lại ảnh và chốt tác vụ gắn với từng thành viên. Giao việc bằng phiếu, báo việc bằng tin nhắn ＠[tên].

Đã làm:

- Skill `vao-phong` thay bằng `nhan-vai`: phiên mới gõ `/nhan-vai <tên đoạn chat>` thành đúng một vai, đọc hồ sơ và trí nhớ riêng của vai, ghi sổ, nhận phiếu đang chờ.
- `bots.md`: cột "Đoạn chat" cho mọi vai, cột "Nhóm trên thanh bên" cho mọi phòng, dòng `Điều hành` cho CEO. Bỏ "Phiên riêng", bỏ `CHỜ GIAO`.
- Mỗi đoạn chat sinh tác vụ bằng đúng agent mang tên vai của mình; tác vụ chạy với công cụ của hồ sơ vai. Hook: đặt tên `CEO` khi phiên mới mở, đặt tên theo chữ sau `/nhan-vai`, ghi đoạn chat nào sinh tác vụ nào cho phiếu nào và tác vụ nào xong. `kiem-tra` báo tác vụ sai vai.
- CEO, `truong-phong`, `phoi-hop-doi`, `dieu-phoi-bang-viec`, `chon-va-cham-mo-hinh`, `dua-doi-vao-viec`, `de-xuat-doi-hinh`, `them-nhan-su`, `khoi-tao`, `kiem-tra`, `nang-cap`: giao bằng phiếu và tin nhắn ＠[tên]; mô tả 15 hồ sơ vai đổi theo. Luật chung mục 5: chỗ skill ghi "trả lời CEO" hiểu là ghi vào phiếu và nhắn ＠[người chấm].
- `nang-cap` chuyển công ty đang ở 0.9.0: thêm các cột, đổi `CHỜ GIAO` về `MỚI`, bỏ `vao-phong`, thay mục hooks do 0.9.0 thêm.

Chưa kiểm: hook đặt tên chưa chạy trong phiên thật; tác vụ hiện dưới đoạn chat trên thanh bên mới thấy ở ảnh của chủ, chưa thử với công ty; việc app tự đánh thức một đoạn chat khi có tin nhắn tới chưa được thử với nhiều đoạn chat cùng lúc; `khoi-tao` tự tạo nhóm và mở đoạn chat là tuỳ app có công cụ, chưa thử; văn phòng trực quan chưa kiểm với mô hình này.

Rủi ro:

- Lượt dùng: mỗi vai một đoạn chat, mỗi đoạn chat nạp luật và skill riêng. Gói Pro khó chạy đủ đội.
- Giới hạn công cụ theo hồ sơ (`tools:`) được khoá cho tác vụ, nhưng không cho bản thân đoạn chat, vì mọi đoạn chat khởi động bằng hồ sơ `ceo`. Ở đoạn chat chỉ còn là luật trong `nhan-vai`.
- Việc tác vụ mang đúng tên vai là luật, không phải khoá; `kiem-tra` bắt lỗi từ nhật ký hook.
- Hai thương hiệu trên cùng máy có đoạn chat trùng tên: khi nhắn, phải chọn phiên trong đúng thư mục công ty.
- Trí nhớ riêng của vai không còn được nạp tự động; `nhan-vai` đọc `.claude/agent-memory/<vai>/MEMORY.md` khi nhận vai.

## 14. Bổ sung ngày 2026-11-30: tự mở đoạn chat khi đội được duyệt (0.11.0)

Chủ yêu cầu: xác định xong đội ngũ nhân sự thì phải tự động mở các đoạn chat.

Đã làm: skill CEO mới `mo-doan-chat`. Skill dùng công cụ của app Claude Desktop: xem và tạo nhóm trên thanh bên, mở phiên mới với tên và dòng đầu `/nhan-vai <tên>`, chuyển phiên vào nhóm, đặt mô hình. Nó chỉ mở cho vai đang `BẬT` chưa có đoạn chat `ĐANG DÙNG`, không tạo nhóm trùng, không dùng worktree. `khoi-tao` gọi skill này ngay sau khi dựng; `them-nhan-su` và `nang-cap` gọi sau khi đổi đội; CEO gọi khi đầu phiên thấy thiếu. `nhan-vai` bỏ cờ chỉ-chủ-gõ để chạy được khi dòng đầu do `mo-doan-chat` gửi; luật chung mục 1 ghi rõ trường hợp này.

Chưa kiểm: phiên mở bằng công cụ của app có chạy dòng đầu `/nhan-vai` như lệnh gõ tay không; hook có đặt tên theo dòng đó không (công cụ mở phiên cũng nhận `title`, nên tên vẫn đúng); app hỏi chủ bao nhiêu lần khi chuyển nhóm. Không có công cụ của app thì skill đưa danh sách làm tay.

Rủi ro: mở cả đội cùng lúc tốn lượt dùng ngay từ đầu; skill báo chủ một lần trước khi mở và dừng khi chủ bảo dừng.

Bổ sung sau khi ALL1.VN chạy thử bản 0.10.0: phiên mở bằng công cụ mở phiên nằm lồng dưới phiên đã mở nó, thành đoạn chat con. Cách đúng đã chạy thử ở ALL1.VN: tạo nhóm, mở phiên, tách phiên ra ngang hàng (`mcp__ccd_session_mgmt__detach_session`), rồi mới chuyển vào nhóm; chưa tách thì chuyển nhóm báo lỗi. Phiên đã tách không còn báo về phiên mở nó, nên mọi báo việc đi bằng tin nhắn ＠[tên]. Ở đoạn chat CEO, hook ghi được dòng `SubagentStop` có `"tac_vu":"ceo"` dù CEO không gọi công cụ agent; có thể là tác vụ nội bộ của app, nên `kiem-tra` chỉ tính dòng `PreToolUse`.

Sửa thêm trong cùng bản 0.11.0, theo ảnh thanh bên mẫu `tuvihomnay.com → Phòng Dev → Code → Tác vụ xử lý` chủ gửi: không dùng nhóm tự đặt. Thư mục thương hiệu là gốc; mỗi phòng là một đoạn chat `Phòng <tên phòng>`, chính là trưởng phòng; thành viên là đoạn chat con do đoạn chat phòng mở và không tách ra; tác vụ nằm dưới từng thành viên. `mo-doan-chat` chia hai phần: phần A ở CEO mở và tách đoạn chat phòng, phần B ở đoạn chat phòng mở đoạn chat con. `bots.md` đổi cột "Nhóm trên thanh bên" thành "Đoạn chat của phòng"; `so-phien.md` đổi cột "Nhóm" thành "Nằm dưới". `nang-cap` hỏi chủ chuyển đoạn chat ra khỏi nhóm cũ và mở lại đoạn chat theo cây.

## 15. Bổ sung ngày 2026-11-30: địa chỉ nhắn của từng đoạn chat (0.12.0)

ALL1.VN chạy thử bản 0.11.0 đúng thiết kế: CEO mở 2 đoạn chat phòng rồi tách ra, cả hai nằm ngay dưới thư mục ALL1VN; phòng Chiến lược tự mở 3 đoạn chat con, công cụ liệt kê phiên cho thấy cả 3 do đoạn chat phòng mở; mỗi đoạn chat tự ghi một dòng vào sổ phiên.

Chủ yêu cầu: lưu cấu hình các đoạn chat để sau gọi đúng, không nhầm khi có nhiều thương hiệu có phòng trùng tên. Công cụ nhắn tìm đoạn chat theo tên, nên hai thương hiệu cùng có `Phòng Chiến lược và Nội dung` thì tin có thể tới nhầm.

Đã làm, theo mẫu ALL1.VN đã áp:
- `so-phien.md`: dòng "Thương hiệu · Thư mục"; cột "Địa chỉ nhắn" là mã `local_…` của app, khác mã phiên của hook; bảng "Đoạn chat đã lưu trữ".
- Luật chung mục 2 và 12, CEO, `nhan-vai`, `truong-phong`: gửi tin tới ô "Địa chỉ nhắn" trong sổ của chính thư mục mình, không gửi bằng tên; ＠[tên] chỉ để người đọc hiểu.
- `mo-doan-chat`: ghi địa chỉ ngay sau mỗi lần mở phiên, ghi dòng thương hiệu và thư mục, chuyển đoạn chat bị thay sang bảng lưu trữ.
- `nhan-vai`: đoạn chat tự lấy địa chỉ và thư mục của mình bằng công cụ xem phiên với `self` (đã thử ở phiên này: trả về `sessionId` dạng `local_…` và `cwd`), dừng nếu sai thư mục. Công cụ liệt kê phiên không trả về chính phiên gọi nó, nên không dùng cách lọc danh sách cho việc này.
- `kiem-tra`: mục "Địa chỉ nhắn" báo dòng thiếu địa chỉ, địa chỉ ở thư mục khác, hoặc đã lưu trữ. `nang-cap`: điền địa chỉ cho sổ cũ, chỉ nhận phiên đúng thư mục và đúng tên.

Chưa kiểm: hai thương hiệu cùng chạy trên một máy.

## 16. Bổ sung ngày 2026-11-30: mã phiếu con, giờ hiện tại (0.13.0)

ALL1.VN báo lỗi ở bản 0.12.0: CEO tạo phiếu phòng `261130-10` cho Phòng Hình ảnh, gần như cùng lúc Phòng Chiến lược tạo phiếu con `261130-10` cho Social; Media đã kịp ghi thành phẩm vào `brain/thanh-pham/261130-10/`. Nguyên nhân: từ khi mỗi phòng là một đoạn chat tự tạo phiếu con, nhiều đoạn chat cùng lấy chung một dãy số.

Đã làm:
- Phiếu `phong` và `le` vẫn do CEO cấp, dạng `YYMMDD-NN`. Phiếu `con` mang mã phiếu phòng cha cộng một chữ thường, ví dụ `261130-09a`, do trưởng phòng của phiếu cha cấp. Mỗi dãy chỉ có một người cấp nên không trùng. Ghi ở luật chung mục 5, `truong-phong`, `brain/tasks/README.md`, `brain/README.md`, mẫu `phieu-viec.md`.
- Trước khi ghi phiếu mới: liệt kê lại `brain/tasks/`, mã đã có thì lấy mã kế tiếp, không ghi đè. Nhân sự không có công cụ chạy lệnh nên không dùng được lệnh tạo file báo lỗi khi đã tồn tại; bước liệt kê lại thay cho việc đó.
- Hook nhận mã có chữ cuối (`[0-9]{6}-[0-9]{2}[a-z]?`).
- `kiem-tra` báo hai file cùng ô `ma`, và mã phiếu con sai dạng. `nang-cap` đưa phiếu trùng mã vào bảng duyệt, không tự đổi.
- Giờ hiện tại: nhân sự không có lệnh xem giờ nên nhật ký ghi `chưa có dữ liệu`. Hook in "Giờ hiện tại" vào ngữ cảnh ở mỗi lượt nhắn và lúc phiên mở; đoạn chat chép giờ đó vào lời giao tác vụ. Giờ là giờ của máy.

Không chọn cách chia dãy số theo phòng (CEO 01–49, mỗi phòng một khoảng): dễ hết số trong ngày và phải sửa bảng mỗi khi thêm phòng.

Chưa kiểm: hook in giờ chưa chạy trong phiên thật; tin nhắn từ đoạn chat khác có kích hoạt hook ở lượt đó hay không chưa rõ.

## 17. Bổ sung ngày 2026-12-01: hỏi chủ bằng biểu mẫu (0.14.0)

Chủ góp ý: nên dùng biểu mẫu trả lời của app để hỗ trợ chủ trả lời từng câu và duyệt quyết định, thay vì đưa một dãy câu hỏi dài.

Đã làm: luật chung mục 12 thêm luật "Hỏi chủ bằng biểu mẫu" dùng công cụ hỏi có lựa chọn của app (`AskUserQuestion`): tối đa 4 câu mỗi lần, 2 đến 4 lựa chọn, đề xuất đứng đầu, câu đứng riêng được kèm mã phiếu, câu cần gõ thì đưa gợi ý và để chủ gõ ở ô "Khác"; duyệt thì `Duyệt <mã>`, `Sửa`, `Huỷ`, lựa chọn chủ bấm được ghi nguyên văn vào phiếu; không có công cụ thì hỏi từng câu bằng chữ; tác vụ không hỏi chủ. Áp vào: phỏng vấn thương hiệu (mỗi lượt một biểu mẫu, gợi ý rút từ tài liệu), duyệt hồ sơ, duyệt đội hình, duyệt kế hoạch mục tiêu, duyệt trang wiki, cổng duyệt của CEO, báo mở đoạn chat, bảng duyệt nâng cấp (duyệt cả bảng hoặc chọn nhiều từng dòng), chọn mức cài phần mềm, chọn phòng khi bật vai, chọn thư mục khi dựng.

Chưa kiểm: biểu mẫu trong các phiên công ty thật; phiên do lịch tự chạy không có người trả lời nên vẫn ghi câu hỏi vào báo cáo.
