# Mô hình công ty và ma trận skill

Tài liệu này mô tả công ty AI mà bộ skill `all1-company` dựng ra: ai làm gì, ai chấm ai, skill nào thuộc vai nào, việc đi qua những khâu nào. Căn cứ nghiên cứu nằm ở `01-bao-cao-nghien-cuu.md`.

## 1. Sơ đồ

Công ty có ba tầng quyết định: chủ doanh nghiệp ⇄ CEO ⇄ trưởng phòng ⇄ thành viên. Từ bản 0.11.0, trên thanh bên của app: thư mục thương hiệu chứa đoạn chat CEO và đoạn chat của từng phòng; đoạn chat phòng chính là trưởng phòng; thành viên là đoạn chat con dưới phòng; tác vụ nằm dưới từng thành viên.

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

Phòng và vai khi bật đủ vai, theo bảng "Phòng ban" lúc dựng:

```
CEO AI
├─ Chiến lược và Nội dung:  leader ── nghien-cuu · content · social · [seeding]
├─ Hình ảnh và Video:       media ── [san-xuat]
├─ Kinh doanh:              [san-pham-dao-tao] ── [sale-cskh]
├─ Quảng cáo và Số liệu:    [so-lieu] ── [facebook-ads] · [tiktok-ads] · [google-ads]
└─ Kỹ thuật:                [tech] ── [web-seo]
[ ] là vai module, bật theo từng thương hiệu
```

Luật của sơ đồ:

- **Một cửa.** Chủ chỉ làm việc với CEO. Nhân sự không hỏi chủ.
- **Phòng do công ty quyết.** Bảng "Phòng ban" trong `brain/doi-ngu/bots.md`, không giới hạn số phòng. Mỗi phòng có đúng một trưởng phòng; mỗi vai thuộc đúng một phòng. `de-xuat-doi-hinh` đề xuất phòng theo mẫu doanh nghiệp; `them-nhan-su` thêm phòng, chuyển vai, tách phòng.
- **Cây đoạn chat (từ 0.11.0, nguyên tắc cố định).**
  - Thư mục thương hiệu là gốc, không dùng nhóm tự đặt. Đoạn chat CEO tên `CEO`. Mỗi phòng là một đoạn chat tên `Phòng <tên phòng>` (cột "Đoạn chat của phòng" của `bots.md`), chính là trưởng phòng. Thành viên là đoạn chat con do đoạn chat phòng mở, tên đúng cột "Đoạn chat".
  - Skill `mo-doan-chat`: CEO mở đoạn chat phòng rồi tách ra cho nằm ngay dưới thư mục thương hiệu; đoạn chat phòng mở đoạn chat con cho thành viên và giữ chúng nằm dưới mình, nên app báo cho đoạn chat phòng khi thành viên làm xong.
  - Tác vụ gắn với từng nhân sự: khi làm phiếu, đoạn chat sinh tác vụ (agent con) mang đúng tên vai của mình; tác vụ hiện ngay dưới đoạn chat đó, chạy với đúng công cụ và skill trong hồ sơ vai, và không gọi tiếp ai. Không sinh tác vụ của vai khác. CEO không sinh tác vụ.
  - CEO giao phiếu phòng, nhắn ＠[Phòng …]. Đoạn chat phòng giao phiếu con, nhắn ＠[thành viên]. Người làm xong nhắn ＠[người chấm].
- **Mã phiếu (từ 0.13.0).** Phiếu phòng và phiếu lẻ do CEO cấp, dạng `261130-09`. Phiếu con mang mã phiếu cha cộng một chữ, dạng `261130-09a`, `261130-09b`, do đoạn chat phòng cấp. Mỗi dãy mã chỉ có một người cấp nên nhiều đoạn chat tạo phiếu cùng lúc không trùng. Hook báo giờ hiện tại ở mỗi lượt nhắn để nhật ký phiếu ghi đúng giờ.
- **Gọi tên khi điều phối.** Tin nhắn cho chủ, giữa các đoạn chat, và nhật ký phiếu luôn viết ＠[tên đoạn chat]: ＠[CEO], ＠[Phòng Chiến lược và Nội dung], ＠[Nghiên cứu].
- **Sổ phiên.** `brain/doi-ngu/so-phien.md` ghi dòng "Thương hiệu · Thư mục", và mỗi đoạn chat: tên, nằm dưới đâu, vai, địa chỉ nhắn (mã `local_…` của app), mã phiên của hook, bộ não; đoạn chat cũ ở bảng "Đoạn chat đã lưu trữ". Nhắn một đoạn chat luôn gửi tới ô "Địa chỉ nhắn" (mã `local_…` của app) trong `brain/doi-ngu/so-phien.md` của đúng thư mục thương hiệu, không gửi bằng tên, vì nhiều thương hiệu trên cùng máy có thể có đoạn chat trùng tên. `mo-doan-chat` ghi địa chỉ ngay khi mở phiên; đoạn chat tự kiểm lại bằng công cụ xem phiên với `self`. Hook `ghi-phien.sh` đặt tên đoạn chat và ghi vào `brain/nhat-ky/phien-tu-dong.jsonl` lúc đoạn chat mở, lúc nhận vai, mỗi lần sinh tác vụ, mỗi lần tác vụ xong. Không lưu nội dung tin nhắn.
- **Tin nhắn giữa các phiên chỉ là lời báo.** Việc thật nằm trong phiếu; tin nhắn không bao giờ là lời duyệt của chủ.
- **CEO không làm thay.** CEO biết mọi skill để giao cho đúng phòng và đọc bản gộp cho chuẩn.

Trên Claude Code, mỗi đoạn chat là một phiên chính trong cùng thư mục công ty. Phiên mở bằng hồ sơ `ceo`; lệnh `/nhan-vai` chuyển phiên sang vai khác bằng cách đọc hồ sơ vai. Vì vậy dòng `tools:` của hồ sơ không được app khoá cho đoạn chat của vai, nhưng được khoá cho tác vụ của vai. Việc của trưởng phòng nằm trong skill dùng chung `truong-phong`.

## 2. Mười sáu vai

| Vai | Tên agent | Phòng gợi ý | Mảng việc | Bộ não gợi ý | Chủ trang |
|---|---|---|---|---|---|
| CEO AI | `ceo` | Điều hành | Chia việc cho phòng, giám sát | Theo phiên | Hồ sơ doanh nghiệp, sản phẩm, câu hỏi thường gặp, sổ bài học, toàn bộ `doi-ngu/` |
| Leader | `leader` | Chiến lược và Nội dung, trưởng phòng | Giữ chuẩn thương hiệu | opus | Thương hiệu, bằng chứng, chiến dịch |
| Nghiên cứu | `nghien-cuu` | Chiến lược và Nội dung | Tìm nỗi đau, đối thủ | opus | Khách hàng, đối thủ, nguồn nghiên cứu |
| Content | `content` | Chiến lược và Nội dung | Viết kịch bản, bài | sonnet | Ngân hàng hook |
| Media | `media` | Hình ảnh và Video, trưởng phòng | Bộ nhận diện, hướng dẫn dựng | sonnet | Bộ nhận diện |
| Chăm sóc mạng xã hội | `social` | Chiến lược và Nội dung | Đăng, giữ kênh | haiku | Kênh và tài nguyên, lịch nội dung |
| Seeding & Cộng đồng | `seeding` | Chiến lược và Nội dung | Gieo thảo luận thật | sonnet | |
| Facebook Ads | `facebook-ads` | Quảng cáo và Số liệu | Quảng cáo Facebook | haiku | |
| TikTok Ads | `tiktok-ads` | Quảng cáo và Số liệu | Quảng cáo TikTok | haiku | |
| Google Ads | `google-ads` | Quảng cáo và Số liệu | Quảng cáo Google | haiku | |
| Sale & CSKH | `sale-cskh` | Kinh doanh | Chốt đơn, chăm khách | sonnet | Câu hỏi thường gặp, khi được bật |
| Sản phẩm & Đào tạo | `san-pham-dao-tao` | Kinh doanh, trưởng phòng | Đóng gói, đào tạo | opus | Sản phẩm, khi được bật |
| Số liệu & Ngân sách | `so-lieu` | Quảng cáo và Số liệu, trưởng phòng | Đối soát số liệu | opus | |
| Tech | `tech` | Kỹ thuật, trưởng phòng | Giữ hệ thống | opus | |
| Web & Tìm kiếm địa phương | `web-seo` | Kỹ thuật | Trang đích, hồ sơ Google, đánh giá | sonnet | |
| Sản xuất video | `san-xuat` | Hình ảnh và Video | Đọc lời, chuẩn bị hình, dựng MP4 | sonnet | |

Sáu vai đầu là vai lõi. Mười vai sau là vai module. Mọi vai đều có skill đầy đủ. Skill của vai module nằm riêng trong khuôn và chỉ được chép vào công ty khi bật vai đó, để CEO không phải chọn giữa những skill chưa dùng tới.

Đội hình cho từng doanh nghiệp bắt đầu từ một trong 6 mẫu ở `brain/doi-ngu/mau-doanh-nghiep/`: bán hàng online, dịch vụ địa phương, ăn uống, giáo dục và chuyên gia, dịch vụ cho doanh nghiệp, phần mềm và ứng dụng. Mỗi mẫu có bảng "Phòng gợi ý".

**Bộ não theo độ khó việc.** Vai phải chấm, lập kế hoạch hoặc suy luận nhiều bước dùng opus; vai làm theo khuôn dùng sonnet; vai việc lặp, nhanh dùng haiku. Cột "Bộ não gợi ý" được `de-xuat-doi-hinh` đặt lại theo gói Claude của chủ. Vai được chọn làm trưởng phòng mà đang sonnet hay haiku thì được đề xuất nâng một bậc.

**Ai chấm ai.** Thành viên do trưởng phòng chấm. Trưởng phòng và bản gộp phòng do người ghi ở cột "Người chấm trưởng phòng" chấm: mặc định `leader`, vì Leader giữ chuẩn thương hiệu và soát chỗ lệch giữa các phòng; phòng của chính `leader`, phòng kỹ thuật và phòng số liệu thì `ceo`.

Công cụ: mọi nhân sự có đọc, ghi, sửa và tìm file. Chỉ `nghien-cuu`, `seeding`, `tech` và `web-seo` có thêm tìm và đọc web. Chỉ `san-xuat` có công cụ chạy lệnh, để gọi phần mềm dựng do chủ cài; vai này tắt mặc định.

## 3. Ma trận skill

### Skill của CEO (14)

| Skill | Dùng khi | Kết quả |
|---|---|---|
| `phong-van-thuong-hieu` | Hồ sơ doanh nghiệp chưa có hoặc đã cũ | Hồ sơ doanh nghiệp một trang, chủ đã duyệt |
| `de-xuat-doi-hinh` | Cần quyết bật, tắt vai nào | Đội hình và thứ tự bật, chủ đã duyệt |
| `mo-doan-chat` | Đội vừa duyệt hay thay đổi | Đoạn chat phòng dưới thư mục thương hiệu, đoạn chat con cho thành viên, dòng trong `so-phien.md` |
| `dua-doi-vao-viec` | Nạp trí nhớ, huấn luyện, kiểm tra đội | Bộ não đã duyệt, mỗi vai lên nấc 3, qua 3 bài kiểm |
| `lap-ke-hoach-muc-tieu` | Chủ giao mục tiêu 6 dòng | Chuỗi phiếu việc có người làm, người chấm, hạn, cổng duyệt |
| `phoi-hop-doi` | Mục tiêu từ hai vai, câu hỏi giữa các vai, đóng mục tiêu | Bản chung của mục tiêu |
| `chon-va-cham-mo-hinh` | Giao phiếu, phiếu trượt, soát hằng tuần | Mô hình cho từng lần gọi, sổ chấm, đề xuất đổi mức |
| `dieu-phoi-bang-viec` | Quét bảng, có việc kẹt hoặc quá hạn | Việc được mở tiếp, giao lại, hoặc chuyển chủ |
| `bao-cao-dieu-hanh` | Cuối ngày, cuối tuần | Báo cáo ngày 4 mục, tổng kết tuần |
| `quan-tri-doi` | Soát đội, nấc quyền, lịch, chi phí | Đề xuất chờ chủ quyết |
| `vong-doi-skill` | Có lỗi, việc lặp lần ba, soát skill | Sổ bài học, skill nháp chờ duyệt |
| `dong-bo-notion` | Đã kết nối Notion | Bộ não được đẩy một chiều lên Notion |
| `xuat-tai-lieu` | Chủ cần file Word, slide, Excel, PDF, HTML | File trong thư mục thành phẩm |
| `tim-skill-bo-sung` | Một vai thiếu skill hoặc công cụ | Đề xuất đã thẩm định theo 8 câu, chờ chủ duyệt |

### Skill của nhân sự lõi (23) và skill dùng chung (2)

| Vai | Skill | Đầu vào chính | Đầu ra |
|---|---|---|---|
| `leader` | `chien-luoc-thuong-hieu` | Hồ sơ doanh nghiệp, khách hàng, đối thủ | `brain/wiki/thuong-hieu.md` |
| `leader` | `ke-hoach-chien-dich` | Một mục tiêu, thương hiệu, khách hàng | Một file trong `brain/du-an/chien-dich/` |
| `leader` | `cong-kiem-duyet` | Phiếu việc và thành phẩm của vai khác | Điểm và tối đa 3 điểm sửa trong phiếu |
| `leader` | `doc-pheu-kpi` | Báo cáo kênh, mục tiêu | `doc-kpi.md`: giữ, sửa hay dừng |
| `leader` | `tuyen-noi-dung` | Thương hiệu, khách hàng, mục tiêu | `brain/wiki/tuyen-noi-dung.md` |
| `leader` | `xu-ly-khung-hoang` | Phản ứng xấu, lỗi đã tới tay khách | `khung-hoang.md`: mức độ, việc dừng ngay, nháp phản hồi chờ chủ duyệt |
| `nghien-cuu` | `quet-xu-huong` | Nơi quét đã duyệt | `xu-huong.md`, hộp ý tưởng |
| `nghien-cuu` | `quet-noi-dau` | Nơi quét đã duyệt, file trong `brain/dau-vao/` | `noi-dau.md`, sổ trích dẫn, bảng nỗi đau, hộp ý tưởng |
| `nghien-cuu` | `ho-so-doi-thu` | Trang công khai của đối thủ | `brain/wiki/doi-thu.md` |
| `nghien-cuu` | `chan-dung-khach-hang` | Sổ trích dẫn | `brain/wiki/khach-hang.md` |
| `content` | `kich-ban-video-ngan` | Một nỗi đau có nguồn | `kich-ban.md`: bảng 4 cột, 3 câu mở đầu |
| `content` | `bai-dang-mang-xa-hoi` | Một nỗi đau hoặc một kịch bản đã duyệt | `bai-dang.md`: bài gốc bản đầy đủ và bản ngắn |
| `content` | `ngan-hang-hook` | Câu mở đầu mới, báo cáo kênh | `brain/wiki/ngan-hang-hook.md` |
| `content` | `tai-che-noi-dung` | Một nội dung đã duyệt | `tai-che.md`: dạng mới, không thêm dữ kiện |
| `content` | `bien-tap-giong-that` | Bản nháp đủ dữ kiện, giọng và từ cấm | Bản đã biên tập và bảng chỗ sửa |
| `media` | `bo-nhan-dien-thuong-hieu` | Thương hiệu, file chủ gửi | `brain/wiki/bo-nhan-dien.md` |
| `media` | `video-mot-khung-hinh` | Kịch bản đã duyệt, bộ nhận diện | Bốn file: hướng dẫn dựng, lời đọc, phụ đề, câu lệnh tạo hình |
| `media` | `anh-bai-dang-banner` | Bài đã duyệt, bộ nhận diện | `brief-anh.md` |
| `social` | `goi-dang-da-kenh` | Nội dung đã duyệt, quy ước kênh | `goi-dang.md`: chú thích từng kênh, giờ đăng |
| `social` | `lich-noi-dung-tuan` | Mục tiêu, hộp ý tưởng, thành phẩm chờ đăng | `brain/du-an/lich-noi-dung.md` |
| `social` | `phan-loai-binh-luan` | File bình luận trong `brain/dau-vao/` | `phan-loai.md` |
| `social` | `bao-cao-kenh` | File số liệu trong `brain/dau-vao/` | `bao-cao-kenh.md` |
| `social` | `thiet-lap-kenh` | Hồ sơ kênh do người vận hành đưa vào | `thiet-lap-kenh.md`, `brain/wiki/kenh-tai-nguyen.md` |
| `media`, `social`, `ceo` | `ban-giao-all1` | Thành phẩm đã có lời duyệt của chủ | Một gói trong `brain/ban-giao/` |
| Mọi trưởng phòng | `truong-phong` | Phiếu phòng, bảng "Phòng ban" | Phiếu con `MỚI`, điểm chấm phiếu con, `ban-gop.md` |
| Mọi vai | `nhan-vai` | Lệnh `/nhan-vai` của chủ, bảng vai trong `bots.md` | Dòng trong `so-phien.md`, phiếu đang chờ được nhận |

Thành phẩm không ghi đường dẫn đầy đủ nằm trong `brain/thanh-pham/<mã việc>/`.

Tên skill cũng là tên loại việc trong phiếu. Mỗi vai có một nấc quyền riêng cho từng loại việc.

### Skill của vai module

Mỗi vai module có một danh mục (điều kiện chuẩn bị, thứ tự huấn luyện) và thân skill đầy đủ trong `templates/modules/<vai>/skills/`. Lệnh `/all1-company:them-nhan-su` chép chúng vào công ty khi bật vai.

| Vai | Tên agent | Số skill | Skill |
|---|---|---|---|
| Facebook Ads | `facebook-ads` | 4 | `bo-mau-quang-cao-facebook`, `de-xuat-ngan-sach-facebook`, `doc-so-quang-cao-facebook`, `ke-hoach-quang-cao-facebook` |
| Google Ads | `google-ads` | 4 | `doc-so-quang-cao-google`, `ke-hoach-quang-cao-google`, `mau-quang-cao-tim-kiem`, `nghien-cuu-tu-khoa` |
| Sale & CSKH | `sale-cskh` | 5 | `bao-cao-hoi-thoai`, `bo-cau-hoi-thuong-gap`, `chuyen-khieu-nai`, `kich-ban-tu-van-chot-don`, `xu-ly-phan-doi` |
| Sản phẩm & Đào tạo | `san-pham-dao-tao` | 5 | `bang-gia-va-chinh-sach`, `cau-hoi-thuong-gap-nhap`, `dong-goi-san-pham`, `tai-lieu-cho-nguoi-ban`, `van-hanh-gian-hang-san` |
| Sản xuất video | `san-xuat` | 3 | `chuan-bi-hinh`, `doc-loi-tieng-viet`, `dung-video-khung-doc` |
| Seeding & Cộng đồng | `seeding` | 5 | `brief-nguoi-sang-tao`, `cham-soc-cong-dong`, `ke-hoach-seeding-minh-bach`, `theo-doi-ket-qua-seeding`, `tuyen-koc-cong-tac-vien` |
| Số liệu & Ngân sách | `so-lieu` | 4 | `bang-chi-phi-va-hieu-qua`, `canh-bao-lech-ngan-sach`, `doi-soat-doanh-thu`, `tinh-chi-tieu-nguoc` |
| Tech | `tech` | 4 | `de-xuat-tu-dong-hoa`, `huong-dan-ket-noi`, `so-do-cong-cu`, `soat-cau-hinh` |
| TikTok Ads | `tiktok-ads` | 4 | `bo-mau-quang-cao-tiktok`, `de-xuat-ngan-sach-tiktok`, `doc-so-quang-cao-tiktok`, `ke-hoach-quang-cao-tiktok` |
| Web & Tìm kiếm địa phương | `web-seo` | 7 | `dung-trang-dich`, `ho-so-google-doanh-nghiep`, `ke-hoach-trang-dich`, `lam-moi-trang-hien-co`, `seo-co-ban-trang-thuong-hieu`, `soat-trang-truoc-khi-dang`, `xin-va-tra-loi-danh-gia` |

Tổng: 45 skill của 10 vai module.

## Phối hợp giữa các vai

Nhân sự không gọi nhau. Phối hợp đi qua CEO, trưởng phòng và file, theo skill `phoi-hop-doi` và `truong-phong`:

1. Bản chung của mục tiêu: một thông điệp, một chân dung khách, bảng "ai cần gì của ai".
2. Vòng bàn song song với trưởng phòng của các phòng tham gia, tối đa 2 vòng; CEO giải quyết chỗ lệch.
3. Mỗi phòng nhận một phiếu phòng, trưởng phòng chia phiếu con. Mỗi phiếu có mục "Gửi vai kế tiếp".
4. Vai sau hỏi ngược khi không dùng được, tối đa 2 lượt, rồi chuyển chủ. Cần phòng khác: trưởng phòng ghi `KẸT`, CEO mở phiếu phòng cho phòng kia.
5. Đóng mục tiêu: mỗi trưởng phòng nói phòng mình giữ gì, làm khác gì.

Chưa dùng tính năng agent teams của Claude Code (các agent nhắn thẳng cho nhau): tài liệu ghi là thử nghiệm, tắt mặc định, tốn token hơn nhiều, và không khôi phục được đồng đội khi mở lại phiên.

## 4. Dây chuyền lõi

Một mục tiêu "ra một video ngắn" đi qua các phiếu phòng dưới đây. Trưởng phòng chia mỗi phiếu phòng thành phiếu con.

| Phiếu phòng | Phòng (trưởng phòng) | Phiếu con: vai, skill | Người chấm phiếu con | Chấm bản gộp | Chủ duyệt |
|---|---|---|---|---|---|
| 1. Nỗi đau và kịch bản | Chiến lược và Nội dung (`leader`) | `nghien-cuu` `quet-noi-dau`; `content` `kich-ban-video-ngan` | `leader`, bằng `cong-kiem-duyet` | `ceo` | Có: kịch bản |
| 2. Dựng | Hình ảnh và Video (`media`) | `media` `video-mot-khung-hinh`, rồi `ban-giao-all1` | `leader`, vì trưởng phòng tự làm | `leader` | Người vận hành dựng trên ALL1 WorkFlow |
| 3. Đăng | Chiến lược và Nội dung (`leader`) | `social` `goi-dang-da-kenh`, rồi `ban-giao-all1` | `leader`, bằng `cong-kiem-duyet` | `ceo` | Có: gói đăng. Người vận hành đăng trên ALL1 Browser |
| 4. Đo và đọc số | Chiến lược và Nội dung (`leader`) | `social` `bao-cao-kenh`; `leader` `doc-pheu-kpi` | `leader`; phần của `leader` do `ceo` | `ceo` | Có: mọi đề xuất đổi hướng |

CEO tạo phiếu phòng và nhắn ＠[trưởng phòng]; trưởng phòng nhắn ＠[thành viên] theo phiếu con. Rồi CEO đọc bản gộp, mở phiếu phòng kế tiếp.

## 5. Kiểm ba lớp

| Lớp | Ai | Qua khi |
|---|---|---|
| Tự chấm | Người làm | Tự chấm từ 8 điểm, có bằng chứng |
| Chấm chéo | Một vai khác | Từ 8 điểm. Dưới 8 thì trả về với tối đa 3 điểm sửa. Tối đa 2 vòng |
| Chủ duyệt | Chủ doanh nghiệp | Chỉ việc thuộc cổng duyệt, và chỉ sau hai lớp trên |

Thang điểm chung, 5 trục, mỗi trục 0 đến 2 điểm: Đúng đề, Đúng dữ kiện, Đúng thương hiệu, Dùng được ngay, Đúng quyền hạn. Mỗi skill có danh sách kiểm riêng, mỗi dòng kiểm thuộc một trục. Trục "Đúng dữ kiện" hoặc "Đúng quyền hạn" bằng 0 thì trượt, bất kể tổng điểm.

## 6. Nấc quyền và cổng duyệt

| Nấc | Tên | Kết quả đi đâu | Lên nấc khi |
|---|---|---|---|
| 1 | Kèm sát | Chủ xem từng bước | Vai làm hết các bước không kẹt |
| 2 | Chỉnh nếp | Chủ xem từng bài, mỗi lần sửa thành quy tắc | Làm đúng 3 lần liền |
| 3 | Chạy ổn | Qua chấm chéo, chủ duyệt từng kết quả | 10 lần liền đạt từ 8 điểm |
| 4 | Duyệt mẫu | Qua chấm chéo là dùng, chủ xem 1 trong 5 | 2 tuần không có lỗi tới tay khách |
| 5 | Tự chạy | Chạy theo lịch, chủ đọc báo cáo | |

Một lỗi tới tay khách, hoặc một việc bị trả về quá 2 vòng: loại việc đó về nấc 3.

Bảy loại việc luôn dừng ở `CHỜ DUYỆT` và không bao giờ lên nấc 5: chi tiền và đổi ngân sách; đưa nội dung ra ngoài; gửi khách nội dung chưa duyệt; xoá dữ liệu và đổi tài khoản; sửa luật, hồ sơ, skill, cấu hình; cam kết thay chủ; dùng tên hoặc hình của người thật.

Hai lớp bảo vệ bằng kỹ thuật đi kèm:

- App Claude tự hỏi quyền trước mọi lần ghi vào thư mục `.claude`, nơi chứa hồ sơ và skill. Luật cho phép trong cấu hình không vượt được lớp này.
- Cấu hình của công ty buộc hỏi quyền trước khi sửa `CLAUDE.md`.

## 7. Bộ não

```
brain/
  wiki/        hồ sơ doanh nghiệp · thương hiệu · bộ nhận diện · sản phẩm · khách hàng · đối thủ
               nguồn nghiên cứu · câu hỏi thường gặp đã duyệt · bằng chứng · ngân hàng hook
               kênh và tài nguyên · sổ bài học
  du-an/       mục tiêu · hộp ý tưởng · lịch nội dung · chien-dich/
  tasks/       mỗi việc một file phiếu việc
  thanh-pham/  mỗi việc một thư mục thành phẩm
  doi-ngu/     sổ đội ngũ · sổ kỹ năng · tiến độ dựng · lịch chạy · danh-muc/ · mau/
  dau-vao/     file người vận hành và chủ đưa vào
  ban-giao/    gói cho người thao tác trên ALL1
  quyet-dinh/  nhat-ky/  de-xuat/  luu-tru/  forms/
```

- Mỗi trang wiki có một vai làm chủ trang. Vai khác đề xuất sửa qua phiếu việc.
- Chỗ chưa biết ghi "chưa có dữ liệu". Không để trống, không điền tạm.
- Mỗi việc một file, để nhiều nhân sự ghi cùng lúc không đè nhau và để khớp một dòng trên Notion.
- File là bản gốc. Notion là bản soi một chiều.
- Không xoá. Thứ không dùng nữa chuyển vào `luu-tru/`.

## 8. Mười bước dựng một công ty

| Bước | Nội dung | Ai dẫn | Xong khi |
|---|---|---|---|
| 1 | Khảo sát thương hiệu | `/all1-company:khoi-tao` | Hồ sơ doanh nghiệp ghi `ĐÃ DUYỆT` |
| 2 | Thiết kế đội | `/all1-company:khoi-tao` | Chủ duyệt đội hình |
| 3 | Dựng văn phòng | `/all1-company:khoi-tao` | Đủ luật, hồ sơ, skill, bộ não trong thư mục |
| 4 | Nạp trí nhớ chung | CEO, `dua-doi-vao-viec` | Năm trang nền được duyệt, có ít nhất 5 nơi quét |
| 5 | Huấn luyện từng vai | CEO, `dua-doi-vao-viec` | Mỗi vai lõi đúng 3 lần liền, lên nấc 3 |
| 6 | Kiểm tra đội | CEO, `dua-doi-vao-viec` | Qua 3 bài kiểm |
| 7 | Chạy thử 3 ngày | CEO, `lap-ke-hoach-muc-tieu` | Một mục tiêu chạy trọn, đạt 4 chỉ số |
| 8 | Bật vai module | `/all1-company:them-nhan-su` | Mỗi vai mới qua bước 5 đến 7 |
| 9 | Tự vận hành | CEO, `quan-tri-doi` | Lịch cần thiết đã bật và chạy thử |
| 10 | Học từ lỗi | CEO, `vong-doi-skill` | Một skill được sửa hoặc tạo từ sổ bài học |

Tiến độ ghi ở `brain/doi-ngu/tien-do-trien-khai.md`, nên dừng ở đâu cũng làm tiếp được.

## 9. Mở rộng

| Muốn | Làm |
|---|---|
| Thêm một vai có sẵn | `/all1-company:them-nhan-su`, mỗi lần một vai |
| Thêm một vai chưa có | Cùng lệnh, mục "Tạo một vai mới". Cần đủ ba điều kiện |
| Thêm một dòng sản phẩm | Giữ nguyên đội, thêm dữ kiện vào bộ não |
| Thêm một thương hiệu khác hẳn | Tạo thư mục mới, chạy lại `/all1-company:khoi-tao` |
| Thêm một skill | CEO soạn nháp bằng `vong-doi-skill` khi việc lặp tới lần thứ ba; chủ duyệt |

## 10. Đường lui sang nền chạy khác

Bản chạy thường trực trên Hermes Agent hoặc OpenMausBot sẽ làm sau. Để chuyển sang không phải viết lại, gói giữ bốn giới hạn:

| Giới hạn | Mức | Vì sao |
|---|---|---|
| Mỗi skill | Một file `SKILL.md` tự đủ | Các nền khác nạp skill theo từng file |
| Mô tả của skill | Một dòng, tối đa 1.024 ký tự | Giới hạn của chuẩn skill chung |
| Mỗi hồ sơ nhân sự | Tối đa 24.000 byte | Giới hạn phần mô tả nhân sự của OpenMausBot |
| Mỗi vai | Tối đa 30 skill | Giới hạn chỉ mục skill mỗi lượt của OpenMausBot |

Phần gắn với Claude Code, cần chuyển khi sang nền khác: phần đầu máy đọc của hồ sơ và skill, `settings.json`, và bảy skill của plugin. Luật chung, thân hồ sơ, thân skill và bộ não dùng lại được.
