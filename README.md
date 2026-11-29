# all1-company

<p align="center"><img src="plugins/all1-company/.claude-plugin/icon.jpg" alt="ALL1" width="180"></p>

Bộ skill cho Claude Code để dựng và vận hành một **công ty AI xây dựng thương hiệu**: một CEO AI điều phối đội nhân sự AI theo vai, có bộ não chung, cổng duyệt, và văn phòng trực quan. Dựng một lần cho mỗi thương hiệu, dùng lại cho thương hiệu khác.

Tình trạng: bản 0.2.0. Đã qua kiểm tĩnh. **Chưa chạy thử trên máy thật.** Lần thử đầu tiên làm theo [HUONG-DAN-MAY-SACH.md](HUONG-DAN-MAY-SACH.md).

## Dùng thế nào

1. Cài bộ skill vào app Claude Desktop. Cách nhanh nhất: chép thư mục `plugins/all1-company` vào `~/.claude/skills/`.
2. Mở một thư mục trống cho thương hiệu trong tab Code, gõ `/all1-company:khoi-tao`.
3. Trả lời phần phỏng vấn, duyệt hồ sơ doanh nghiệp và đội hình. Skill dựng văn phòng ngay trong thư mục đó.
4. Mở một phiên mới trong thư mục đó. Phiên này là CEO AI; nó dẫn tiếp các bước nạp trí nhớ, huấn luyện, kiểm tra và vận hành.

Hướng dẫn từng bước, có kết quả mong đợi: [HUONG-DAN-MAY-SACH.md](HUONG-DAN-MAY-SACH.md).

## Trong gói có gì

```
.claude-plugin/marketplace.json     marketplace tên all1, để cài bằng lệnh hoặc từ GitHub
plugins/all1-company/                 plugin
  .claude-plugin/plugin.json
  skills/
    khoi-tao/                       bước 1 đến 3: khảo sát, thiết kế đội, dựng văn phòng
    them-nhan-su/                   bước 8: bật một vai module
    kiem-tra/                       tự kiểm công ty đã dựng: cấu trúc, dữ liệu, 3 bài thử
    nang-cap/                       đưa công ty đang chạy lên bản skill mới, không ghi đè phần đã sửa
    dang-da-kenh-tu-dong/           đăng nhiều kênh theo bảng đã duyệt (dùng riêng cũng được)
    autovideo/                      đạo diễn video AI, từ video mẫu tới bản dựng (dùng riêng cũng được)
    van-phong/                      mở văn phòng Pixel Agents trong app (tuỳ chọn, cần Node)
  templates/                        khuôn công ty, được chép vào thư mục thương hiệu
    LUAT-CHUNG.md                   luật chung, thành CLAUDE.md của công ty
    settings.json                   CEO là agent mặc định, quyền ghi, cổng duyệt
    agents/                         16 hồ sơ nhân sự: 6 vai lõi, 10 vai module
    skills/                         35 skill lõi: 11 của CEO, 23 của 5 vai lõi, 1 dùng chung
    modules/                        danh mục và 45 skill của 10 vai module, chỉ chép khi bật vai
    brain/                          mẫu bộ não, các form, 6 mẫu đội theo loại hình, kho skill ngoài
    van-phong/                      cấu hình và bố cục cho văn phòng trực quan
  THIRD-PARTY-NOTICES.md            nguồn và giấy phép của các skill phỏng theo
docs/
  01-bao-cao-nghien-cuu.md          báo cáo nghiên cứu, có dẫn nguồn
  02-mo-hinh-va-ma-tran-skill.md    mô hình công ty, ma trận vai và skill
  03-hop-dong-tich-hop-all1.md      chuẩn kết nối đề xuất cho ALL1 Browser, WorkFlow, Chat
  04-van-phong-truc-quan.md         văn phòng trực quan: phương án, giới hạn, lộ trình 3D
  05-quy-trinh-trien-khai-cho-khach-hang.md   14 ngày triển khai cho một doanh nghiệp
  06-ra-soat-va-bo-sung.md          skill ghép với nhau thế nào, đã bù gì, còn thiếu gì
  07-sang-loc-kho-skill.md          sàng lọc 87 link skill và công cụ ngoài, chia 4 nhóm
HUONG-DAN-MAY-SACH.md               cài, chạy thử, kết quả mong đợi ở từng bước
```

## Mô hình

```
Chủ doanh nghiệp: đặt mục tiêu, duyệt, chốt tiền
└─ CEO AI: cửa duy nhất, chỉ chia việc, nắm toàn bộ skill
   ├─ Chiến lược:   Leader · Nghiên cứu thị trường & đối thủ
   ├─ Sáng tạo:     Content · Media
   ├─ Kênh:         Chăm sóc mạng xã hội · [Seeding & Cộng đồng]
   ├─ Quảng cáo:    [Facebook Ads] · [TikTok Ads] · [Google Ads]
   ├─ Kinh doanh:   [Sale & CSKH] · [Sản phẩm & Đào tạo]
   ├─ Vận hành:     [Số liệu & Ngân sách] · [Tech]
   └─ Mở rộng:      [Web & Tìm kiếm địa phương] · [Sản xuất video]
[ ] là vai module, bật theo từng thương hiệu
```

Năm điều quyết định thiết kế:

1. CEO nắm toàn bộ skill; mỗi nhân sự chỉ có skill của vai mình.
2. Bắt đầu với 6 vai lõi, bật vai module dần.
3. Chỉ 2 tầng: CEO và nhân sự. Nhân sự không giao việc cho nhau.
4. Kiểm 3 lớp: tự chấm, chấm chéo từ 8 điểm, chủ duyệt.
5. Nhân sự AI soạn sẵn, người chốt. Chi tiền, đăng bài, nhắn khách, xoá dữ liệu luôn chờ chủ duyệt. Seeding chỉ ở dạng minh bạch.

Chi tiết: [docs/02-mo-hinh-va-ma-tran-skill.md](docs/02-mo-hinh-va-ma-tran-skill.md).

## Chọn đội theo loại hình doanh nghiệp

Sáu mẫu đội có sẵn trong bộ não của mỗi công ty (`brain/doi-ngu/mau-doanh-nghiep/`): bán hàng online, dịch vụ địa phương, ăn uống, giáo dục và chuyên gia, dịch vụ cho doanh nghiệp, phần mềm và ứng dụng. Mỗi mẫu ghi vai module nên bật theo thứ tự, skill huấn luyện trước, tuyến nội dung, khung mục tiêu, số đo và điều dễ sai. CEO dùng mẫu làm điểm xuất phát; căn cứ bật vai vẫn lấy từ hồ sơ doanh nghiệp. Khi một vai thiếu skill, CEO dùng `tim-skill-bo-sung` và tra `brain/doi-ngu/kho-skill-ngoai.md`.

## Ba phần mềm ALL1

ALL1 Browser, ALL1 WorkFlow và ALL1 Chat là phần thực thi. Hiện chưa có đường nối bằng lệnh, nên nhân sự AI để gói bàn giao trong `brain/ban-giao/`, người vận hành thao tác rồi báo lại. Chuẩn kết nối đề xuất cho đội phát triển: [docs/03-hop-dong-tich-hop-all1.md](docs/03-hop-dong-tich-hop-all1.md).

## Chưa có trong bản này

- Bản chạy thường trực trên Hermes Agent hoặc OpenMausBot.
- Văn phòng 3D. Bản này dùng Pixel Agents, 2D.
- Đường nối bằng lệnh tới ALL1. Vai Media ra hướng dẫn dựng và câu lệnh tạo hình. Muốn máy tự dựng video thì bật vai module `san-xuat`, sau khi tự cài phần mềm dựng; đường này chưa được chạy thử.
- Skill cho Shopee, Zalo OA chăm khách, livestream.
- Đồng bộ Notion hai chiều.
- Chạy thử hai lệnh đăng bài và `autovideo`.
- Chạy thử từng skill với agent thật. Xem [docs/06-ra-soat-va-bo-sung.md](docs/06-ra-soat-va-bo-sung.md).
- Bất kỳ skill nào cho tài khoản giả, đánh giá giả, hay né cơ chế chống spam. Không làm.

## Dành cho người phát triển gói

Kiểm sau mỗi lần sửa:

```powershell
claude plugin validate .
```

```powershell
claude plugin validate ./plugins/all1-company
```

Bốn giới hạn giữ đường lui cho bản chạy trên nền khác:

| Giới hạn | Mức |
|---|---|
| Mỗi skill | Một file `SKILL.md` tự đủ |
| Mô tả của skill | Một dòng, tối đa 1.024 ký tự |
| Mỗi hồ sơ nhân sự | Tối đa 24.000 byte |
| Mỗi vai | Tối đa 30 skill |

Tên: plugin là `all1-company`, marketplace là `all1`, nên mã cài là `all1-company@all1`. Đổi tên marketplace ở `.claude-plugin/marketplace.json`.

File luật chung trong khuôn tên là `LUAT-CHUNG.md`, không phải `CLAUDE.md`, để Claude Code không coi nó là luật của chính thư mục gói khi bạn mở thư mục này để sửa.

Giấy phép của gói: chưa chọn. Các skill phỏng theo nguồn mở được ghi trong [plugins/all1-company/THIRD-PARTY-NOTICES.md](plugins/all1-company/THIRD-PARTY-NOTICES.md).
