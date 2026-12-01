---
name: them-nhan-su
description: "Dùng khi công ty AI đã dựng xong và chủ doanh nghiệp muốn bật thêm một vai module như Seeding, Facebook Ads, TikTok Ads, Google Ads, Sale và CSKH, Sản phẩm và Đào tạo, Số liệu và Ngân sách, Tech, Web và Tìm kiếm địa phương, Sản xuất video, muốn tạo một vai hoàn toàn mới, hoặc muốn lập thêm hay tách một phòng ban. Chạy trong thư mục công ty, mỗi lần một vai."
---

# Thêm nhân sự

Skill này dẫn bước 8 trong 10 bước dựng công ty: bật một vai module, mỗi lần đúng một vai. Tin được đầu ra của một vai rồi mới thêm vai kế tiếp.

Thư mục khuôn của bộ skill: `${CLAUDE_PLUGIN_ROOT}/templates`

Nếu dòng trên còn nguyên chữ `CLAUDE_PLUGIN_ROOT` chưa được thay bằng đường dẫn thật: lấy thư mục chứa file skill này, đi lên 2 cấp, rồi vào `templates`. Trong các lệnh bên dưới, thay `<KHUÔN>` bằng đường dẫn thật của thư mục khuôn.

## Trước khi bắt đầu

Đọc `brain/doi-ngu/tien-do-trien-khai.md` và `brain/doi-ngu/bots.md`, rồi kiểm theo bảng:

| Thấy gì | Làm gì |
|---|---|
| Không có hai file đó | Dừng. Thư mục này chưa phải công ty; bảo chủ chạy `/all1-company:khoi-tao` |
| Bước 7 chưa `XONG` | Dừng. Nói với chủ: dây chuyền lõi chưa chạy thử xong, thêm vai lúc này sẽ không ai kiểm nổi. Nêu bước đang dở |
| Một vai module bật lần trước chưa qua huấn luyện | Dừng. Nêu tên vai đó; làm xong vai đó trước |
| Bước 7 đã `XONG` và không có vai nào đang dở | Làm tiếp |

## Bước 1: Chọn vai

1. Chủ đã nêu tên vai: dùng vai đó. Chủ chưa nêu: lấy vai `DỰ KIẾN` đứng đầu trong `brain/doi-ngu/bots.md`. Chưa có vai `DỰ KIẾN` nào: dùng skill `de-xuat-doi-hinh` trước.
2. Tên agent của 10 vai module: `seeding`, `facebook-ads`, `tiktok-ads`, `google-ads`, `sale-cskh`, `san-pham-dao-tao`, `so-lieu`, `tech`, `web-seo`, `san-xuat`.
3. Đọc `<KHUÔN>/modules/<tên agent>/DANH-MUC-SKILL.md`, mục "Cần chuẩn bị trước khi bật". Đọc cho chủ nghe danh sách đó và hỏi từng thứ đã có chưa.
4. Thứ nào chưa có: ghi vào `brain/doi-ngu/tien-do-trien-khai.md` mục "Ghi chú giữa chừng" kèm tên các skill cần thứ đó. Còn ít nhất một skill của vai dùng được ngay và chủ đồng ý: bật vai, các skill kia chờ. Không còn skill nào dùng được: dừng. Bật một vai khi thiếu người vận hành, thiếu dữ liệu hoặc thiếu phần mềm thì vai đó chỉ tạo ra phiếu `KẸT`.
5. Vai là `san-xuat`: nói rõ với chủ ba điều và chờ chủ nói đồng ý. Đây là vai duy nhất có công cụ chạy lệnh trên máy. Phần mềm dựng cài bằng skill `cai-dat` (mức 3, thêm `zerotts`) khi chủ đồng ý. Đường dựng chưa được ALL1 chạy thử, phải dựng thử một video trước khi dùng cho khách.

Vai chủ muốn không nằm trong 10 vai trên: chuyển sang mục "Tạo một vai mới" ở cuối.

**Xong khi:** chủ xác nhận đã có đủ mọi thứ trong "Cần chuẩn bị trước khi bật".

## Bước 2: Chép hồ sơ, danh mục và skill của vai

Báo trước cho chủ: app sẽ hỏi quyền ghi vào thư mục `.claude` vài lần. Chọn cho phép.

PowerShell:

```powershell
$k = "<KHUÔN>"; $v = "<tên agent>"; $g = "brain\luu-tru\khuon-goc"
if (Test-Path ".claude\agents\$v.md") { throw "Hồ sơ $v đã có. Dừng." }
New-Item -ItemType Directory -Force "$g\agents", "$g\modules\$v" | Out-Null
Copy-Item "$k\agents\$v.md" ".claude\agents\$v.md"
Copy-Item "$k\agents\$v.md" "$g\agents\$v.md"
Copy-Item "$k\modules\$v\DANH-MUC-SKILL.md" "brain\doi-ngu\danh-muc\$v.md"
Copy-Item "$k\modules\$v\*" "$g\modules\$v" -Recurse
foreach ($s in Get-ChildItem "$k\modules\$v\skills" -Directory) {
  if (Test-Path ".claude\skills\$($s.Name)") { Write-Output "ĐÃ CÓ, không chép: $($s.Name)" }
  else { Copy-Item $s.FullName ".claude\skills\$($s.Name)" -Recurse }
}
```

Bash:

```bash
k="<KHUÔN>"; v="<tên agent>"; g="brain/luu-tru/khuon-goc"
[ -e ".claude/agents/$v.md" ] && { echo "Hồ sơ $v đã có. Dừng."; exit 1; }
mkdir -p "$g/agents" "$g/modules/$v"
cp -n "$k/agents/$v.md" ".claude/agents/$v.md"
cp -n "$k/agents/$v.md" "$g/agents/$v.md"
cp -n "$k/modules/$v/DANH-MUC-SKILL.md" "brain/doi-ngu/danh-muc/$v.md"
cp -Rn "$k/modules/$v/." "$g/modules/$v/"
for s in "$k/modules/$v/skills"/*/; do
  n=$(basename "$s")
  if [ -e ".claude/skills/$n" ]; then echo "ĐÃ CÓ, không chép: $n"; else cp -R "$s" ".claude/skills/$n"; fi
done
```

Rồi:

1. Sửa dòng `model:` trong `.claude/agents/<tên agent>.md` theo gói Claude của chủ, dùng bảng "Bộ não theo độ khó việc" của skill `de-xuat-doi-hinh`. Vai sẽ làm trưởng phòng (bước 3) mà đang `sonnet` hay `haiku`: đề xuất chủ nâng một bậc.
2. Đọc mục `skills:` ở đầu hồ sơ vừa chép. Mỗi tên trong đó phải có thư mục cùng tên trong `.claude/skills/`. Thiếu tên nào: chép lại đúng skill đó. Vẫn thiếu: dừng, báo chủ nguyên văn lỗi.
3. Có dòng "ĐÃ CÓ, không chép": báo chủ tên skill đó. Công ty đã tự viết skill trùng tên; giữ bản của công ty.

**Xong khi:** đọc được hồ sơ, danh mục, và mọi skill ghi trong mục `skills:` của hồ sơ ở chỗ mới.

## Bước 3: Xếp phòng

Đọc bảng "Phòng ban" của `brain/doi-ngu/bots.md`. Hỏi chủ bằng một câu biểu mẫu (công cụ hỏi có lựa chọn của app, nếu có), đề xuất của bạn ở lựa chọn đầu, mỗi lựa chọn là một dòng dưới đây:

| Lựa chọn | Khi nào hợp | Ghi vào bảng "Phòng ban" |
|---|---|---|
| Vào một phòng đang có | Phòng gợi ý của vai đã có, hoặc việc của vai nối thẳng vào một phòng | Thêm vai vào cột "Thành viên" của phòng đó |
| Lập phòng mới | Không phòng nào hợp, hoặc vai này là trưởng phòng gợi ý của một phòng chưa có | Thêm một dòng: tên phòng, trưởng phòng, người chấm trưởng phòng (mặc định `leader`; việc kỹ thuật hay tiền thì `ceo`), đoạn chat ＠[Phòng <tên phòng>] |
| Lập phòng mới và chuyển vai sang | Vai mới là trưởng phòng gợi ý của những vai đang tạm ở phòng khác, ví dụ bật `so-lieu` khi các vai quảng cáo đang tạm ở phòng của `leader` | Thêm dòng phòng mới, chuyển các vai đó sang, nêu rõ từng vai cho chủ |

Đề xuất lấy từ cột "Phòng gợi ý" của `bots.md` và mục "Phòng gợi ý" của mẫu doanh nghiệp đã chọn. Không có giới hạn số phòng. Mỗi phòng có đúng một trưởng phòng; mỗi vai thuộc đúng một phòng.

Chủ muốn **tách một phòng** đang quá tải (từ 5 thành viên, hoặc hai mảng việc không dùng chung đầu vào): làm bước này mà không cần bật vai mới. Đề xuất phòng mới, trưởng phòng, những vai chuyển sang, người chấm trưởng phòng; chủ duyệt thì ghi bảng và file quyết định. Phiếu đang chạy giữ nguyên phòng cũ tới khi `XONG`.

Bật vai xong, hoặc vừa lập phòng mới, tách phòng, chuyển vai: mở đoạn chat theo `.claude/skills/mo-doan-chat/SKILL.md`. Phòng mới: phần A, mở đoạn chat `Phòng <tên phòng>`. Thành viên mới của phòng đã có: nhắn ＠[Phòng <tên phòng>] mở đoạn chat con theo phần B. Vai chuyển phòng: đoạn chat con cũ đổi thành `NGHỈ` trong `brain/doi-ngu/so-phien.md`, đoạn chat phòng mới mở đoạn chat con mới; nhắn ＠[trưởng phòng] cũ và mới biết.

**Xong khi:** chủ đã nói duyệt phòng của vai mới.

## Bước 4: Ghi sổ

1. `brain/doi-ngu/bots.md`: đổi trạng thái của vai thành `BẬT`; ghi phòng và bộ não; sửa bảng "Phòng ban" theo bước 3. Người chấm của vai là trưởng phòng của nó; vai là trưởng phòng thì người chấm là cột "Người chấm trưởng phòng". Người chấm phải là một vai đang `BẬT`.
2. Cùng file, bảng "Nấc quyền theo loại việc": thêm mỗi tên trong mục `skills:` của hồ sơ thành một dòng, kể cả `ban-giao-all1` nếu có, nấc 1, số lần liền đạt là 0.
3. `brain/doi-ngu/so-ky-nang.md`: thêm mỗi skill của vai thành một dòng, lấy "Nhận gì" và "Trả gì" từ danh mục.
4. Vai mới làm chủ trang nào theo `brain/README.md` thì sửa dòng "Chủ trang" ở đầu trang đó. Ví dụ bật `san-pham-dao-tao` thì vai này thành chủ trang của `brain/wiki/san-pham.md`.
5. Ghi một file trong `brain/quyet-dinh/`: chủ quyết bật vai nào, vào phòng nào, ngày nào, chép nguyên văn lời chủ.

**Xong khi:** `bots.md`, `so-ky-nang.md` và file quyết định đều đã có vai mới.

## Bước 5: Giao lại cho CEO

Nói với chủ đúng 3 ý:

- Vai nào vừa được bật, vào phòng nào, ai là trưởng phòng và ai chấm vai đó, vai có mấy skill.
- Vai mới phải qua huấn luyện, kiểm tra và một lần chạy thử như các vai lõi. Việc này do CEO dẫn bằng skill `dua-doi-vao-viec`.
- Vai mới chỉ có trong phiên mở sau lúc này. Mở một phiên mới trong thư mục công ty và nhắn CEO: "Huấn luyện vai <tên vai>."

Trong `brain/doi-ngu/tien-do-trien-khai.md`: đặt bước 8 là `ĐANG LÀM`, ghi vào "Ghi chú giữa chừng" tên vai đang chờ huấn luyện. CEO đặt bước 8 là `XONG` khi mọi vai `DỰ KIẾN` đã bật và đã qua huấn luyện.

## Tạo một vai mới

Chỉ làm khi không vai nào trong 16 vai sẵn có nhận được mảng việc đó.

1. Kiểm ba điều, thiếu một điều thì dừng và giải thích cho chủ: bảng việc và cổng duyệt đang chạy ổn; một vai hiện tại đã quá tải thật, có mã việc làm chứng; gọi tên được mảng việc mới trong vài chữ.
2. Đọc `brain/doi-ngu/kho-skill-ngoai.md` xem đã có nguồn nào hợp mảng việc đó. Có thì ghi vào bản nháp.
3. Soạn hồ sơ theo `brain/forms/ho-so-nhan-su.md`, để trong `brain/de-xuat/<YYMMDD>-vai-<tên agent>/`. Hồ sơ không có công cụ chạy lệnh, không có công cụ gọi skill, không có công cụ giao việc.
4. Soạn danh mục 2 đến 4 skill cho vai theo dạng các file trong `brain/doi-ngu/danh-muc/`. Thân skill viết sau, bằng skill `vong-doi-skill`.
5. Lập phiếu `CHỜ DUYỆT`, gửi chủ đọc cả hai bản nháp.
6. Chủ duyệt: chép hồ sơ vào `.claude/agents/`, chép danh mục vào `brain/doi-ngu/danh-muc/`, rồi làm bước 3, 4 và 5 ở trên.

## Luật cứng

- Mỗi lần chạy chỉ bật một vai.
- Không bật vai khi chủ chưa nói rõ đồng ý bật vai đó.
- Không chép đè hồ sơ hay skill đã có. File đã có thì giữ nguyên và báo chủ.
- Không sửa nội dung hồ sơ, skill khi chép, trừ dòng `model:`.
- Máy thiếu phần mềm mà vai cần: đọc `${CLAUDE_PLUGIN_ROOT}/skills/cai-dat/SKILL.md` và làm theo: hỏi chủ có muốn tự cài không, đồng ý rõ thì cài. Không tự cài khi chưa được đồng ý. Không thêm quy tắc cho phép chạy lệnh vào `.claude/settings.json`.
- Vai `seeding` chỉ làm seeding minh bạch. Chủ yêu cầu tài khoản giả, đánh giá giả hay né chống spam: từ chối, nêu mục 9 của `CLAUDE.md`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bật luôn 3 vai quảng cáo cho đủ bộ" | Ba vai mới cùng lúc là ba vai chưa ai kiểm. Bật vai của nền tảng chính trước. |
| "Chưa có người giữ tài khoản quảng cáo, cứ bật trước" | Vai không có người thao tác chỉ tạo ra phiếu `KẸT`. |
| "Bước 7 gần xong rồi" | Gần xong là chưa xong. Dây chuyền lõi phải đạt 4 chỉ số trước. |
| "Máy chưa cài phần mềm dựng, cứ bật `san-xuat` rồi tính" | Vai sẽ dừng ngay ở bước kiểm máy. Cài và dựng thử trước. |
