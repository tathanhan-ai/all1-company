---
name: nang-cap
description: "Dùng khi bộ skill all1-company trên máy đã được cập nhật lên bản mới và chủ doanh nghiệp muốn một công ty AI đang chạy nhận luật, hồ sơ, skill và mẫu của bản mới, mà không mất dữ liệu và không mất những gì thương hiệu đã tự sửa. Chạy trong thư mục công ty."
---

# Nâng cấp công ty AI

Skill này đưa một công ty đã dựng lên bản mới của bộ skill. Ba nguyên tắc: sao lưu trước, không đụng tới dữ liệu của thương hiệu, không ghi đè thứ thương hiệu đã tự sửa.

Thư mục khuôn của bộ skill: `${CLAUDE_PLUGIN_ROOT}/templates`

Nếu dòng trên còn nguyên chữ `CLAUDE_PLUGIN_ROOT` chưa được thay bằng đường dẫn thật: lấy thư mục chứa file skill này, đi lên 2 cấp, rồi vào `templates`. Trong các lệnh bên dưới, thay `<KHUÔN>` bằng đường dẫn thật của thư mục khuôn.

## Trước khi bắt đầu

| Thấy gì | Làm gì |
|---|---|
| Không có `brain/doi-ngu/phien-ban.md` | Dừng. Thư mục này chưa phải công ty, hoặc được dựng từ bản quá cũ. Báo chủ |
| "Phiên bản hiện tại" trong file đó bằng `version` trong `<KHUÔN>/../.claude-plugin/plugin.json` | Dừng. Nói với chủ: công ty đã ở bản mới nhất |
| Có phiếu `ĐANG LÀM` trong `brain/tasks/` | Hỏi chủ: đợi các việc đó xong, hay nâng cấp ngay. Chủ chọn mới làm tiếp |
| Hai phiên bản khác nhau, không có việc đang làm | Làm tiếp |

Nói với chủ trong 4 dòng: đang ở bản nào, sẽ lên bản nào, sẽ sao lưu trước, và chủ sẽ duyệt một bảng thay đổi trước khi có file nào bị thay.

## Bước 1: Sao lưu

Chép `CLAUDE.md`, cả thư mục `.claude` và thư mục `brain/doi-ngu` vào `brain/luu-tru/truoc-nang-cap-<YYMMDD>/`.

PowerShell:

```powershell
$d = "brain\luu-tru\truoc-nang-cap-<YYMMDD>"
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item ".\CLAUDE.md" "$d\CLAUDE.md"
Copy-Item ".\.claude" "$d\.claude" -Recurse
Copy-Item ".\brain\doi-ngu" "$d\doi-ngu" -Recurse
```

Bash:

```bash
d="brain/luu-tru/truoc-nang-cap-<YYMMDD>"
mkdir -p "$d" && cp CLAUDE.md "$d/CLAUDE.md" && cp -R .claude "$d/.claude" && cp -R brain/doi-ngu "$d/doi-ngu"
```

**Xong khi:** đọc được `CLAUDE.md` và ít nhất một hồ sơ trong thư mục sao lưu.

## Bước 2: Lập bảng thay đổi

Chỉ xét các file thuộc phạm vi dưới đây. Mọi thứ khác không được đụng tới.

| Trong công ty | Đối chiếu với trong khuôn |
|---|---|
| `CLAUDE.md` | `<KHUÔN>/LUAT-CHUNG.md` |
| `.claude/agents/<vai>.md` của các vai đang `BẬT` | `<KHUÔN>/agents/<vai>.md` |
| `.claude/skills/<skill>/SKILL.md` của skill lõi | `<KHUÔN>/skills/<skill>/SKILL.md` |
| `.claude/skills/<skill>/SKILL.md` của vai module đang `BẬT` | `<KHUÔN>/modules/<vai>/skills/<skill>/SKILL.md` |
| `brain/forms/`, và mọi file `README.md` trong `brain/` | File cùng đường dẫn trong `<KHUÔN>/brain/` |
| `brain/HUONG-DAN-NGUOI-VAN-HANH.md` | `<KHUÔN>/brain/HUONG-DAN-NGUOI-VAN-HANH.md` |
| `.claude/hooks/<file>` | `<KHUÔN>/hooks/<file>` |
| `brain/doi-ngu/so-phien.md`, chỉ khi công ty chưa có | `<KHUÔN>/brain/doi-ngu/so-phien.md` |
| Mục `"hooks"` trong `.claude/settings.json` | Mục `"hooks"` trong `<KHUÔN>/settings.json`. Xem "Hook ghi phiên" bên dưới |

Với mỗi file, xếp vào đúng một nhóm:

| Nhóm | Điều kiện | Sẽ làm |
|---|---|---|
| Mới | Khuôn có, công ty chưa có | Thêm |
| Giống | Nội dung công ty trùng khuôn mới | Bỏ qua |
| Thay được | Nội dung công ty trùng bản gốc trong `brain/luu-tru/khuon-goc/` (hồ sơ thì so bỏ qua dòng `model:`; skill module so với `khuon-goc/modules/<vai>/skills/`), và file không có trong bảng "Thương hiệu đã tự sửa" của `phien-ban.md` | Thay bằng bản mới |
| Thương hiệu đã sửa | Nội dung công ty khác bản gốc, hoặc file có trong bảng "Thương hiệu đã tự sửa" | Giữ nguyên. Ghi 3 dòng tóm tắt bản mới khác gì |
| Không rõ | Không có bản gốc để so | Giữ nguyên. Hỏi chủ |

Riêng dòng `model:` ở đầu hồ sơ luôn giữ theo công ty, kể cả khi thay hồ sơ.

Trang wiki mới có trong khuôn mà công ty chưa có: xếp vào nhóm "Mới". Trang wiki công ty đã có: không xét.

### Bộ não mặc định đã đổi

So dòng `model:` của từng vai đang `BẬT` hoặc `DỰ KIẾN` giữa `brain/luu-tru/khuon-goc/agents/` (gốc lúc dựng) và `<KHUÔN>/agents/` (bản mới). Vai nào bản mới đổi mặc định, mà công ty vẫn dùng đúng mặc định cũ: đưa vào bảng duyệt ở dòng "Bộ não mặc định mới", dạng `vai: cũ → mới`. Công ty đã tự đổi bộ não của vai đó (khác mặc định cũ): giữ nguyên, không đưa vào.

### Sổ nhân sự theo phòng ban (từ bản 0.8.0)

`brain/doi-ngu/bots.md` chưa có mục "## Phòng ban": công ty được dựng trước khi có sơ đồ ba tầng. Đọc mục "Chia phòng" của skill `de-xuat-doi-hinh`, soạn bảng "Phòng ban" cho mọi vai `BẬT` và `DỰ KIẾN`, kèm cột "Người chấm trưởng phòng". Đưa bảng đó vào bảng duyệt ở dòng "Phòng ban đề xuất". Không tự ghi vào `bots.md` trước khi chủ duyệt.

### Cây đoạn chat (từ bản 0.11.0)

Từ bản 0.11.0: thư mục thương hiệu chứa ＠[CEO] và đoạn chat `Phòng <tên phòng>` của từng phòng; đoạn chat phòng chính là trưởng phòng; thành viên là đoạn chat con nằm dưới đoạn chat phòng; tác vụ nằm dưới từng thành viên. Soát công ty:

| Thấy | Đưa vào bảng duyệt ở dòng "Cây đoạn chat" |
|---|---|
| Bảng "Phòng ban" chưa có cột "Đoạn chat của phòng", hoặc có cột "Phiên riêng", "Đoạn chat", "Nhóm trên thanh bên" của bản cũ | Thay bằng cột "Đoạn chat của phòng", mỗi ô `Phòng <tên phòng>`; dòng `Điều hành` ghi `CEO` |
| Bảng vai chưa có cột "Đoạn chat", hoặc dòng của trưởng phòng ghi tên khác `Phòng <tên phòng>` | Thêm hoặc sửa theo `<KHUÔN>/brain/doi-ngu/bots.md` |
| Phiếu `CHỜ GIAO` | Đổi về `MỚI`, ghi một dòng nhật ký |
| `.claude/skills/vao-phong/` | Bỏ; bản sao đã nằm trong thư mục sao lưu |
| `.claude/settings.json` có `"deny"` chứa `"Agent"` hoặc `"Task"` | Bỏ hai mục đó: đoạn chat cần công cụ agent để sinh tác vụ |
| `brain/doi-ngu/so-phien.md` theo mẫu cũ: chưa có cột "Địa chỉ nhắn", dòng "Thương hiệu · Thư mục", bảng "Đoạn chat đã lưu trữ", hoặc còn cột "Nhóm", "Phiên riêng" | Thay phần bảng bằng mẫu mới của khuôn, cột "Nằm dưới" và "Địa chỉ nhắn"; giữ mã phiên đã có. Điền địa chỉ: phiên CEO bằng công cụ xem phiên với `self`; đoạn chat khác bằng công cụ liệt kê phiên, chỉ nhận phiên có `cwd` đúng thư mục công ty và tên đúng ô "Đoạn chat". Trùng hoặc không chắc: để `chưa có dữ liệu`, đoạn chat đó tự điền khi nhận vai lại |
| Thanh bên có nhóm tự đặt `Điều hành` hay `Phòng …` do bản cũ tạo | Sau khi nâng cấp, phần A của `mo-doan-chat` hỏi chủ chuyển đoạn chat ra khỏi nhóm; xoá nhóm để chủ tự làm |
| Đoạn chat đang mở theo bản cũ: thành viên nằm ngang hàng thay vì dưới đoạn chat phòng, hoặc trưởng phòng mang tên vai (ví dụ `Leader`) | Sau khi nâng cấp, mở lại theo `mo-doan-chat`; đoạn chat cũ đổi thành `NGHỈ` trong `so-phien.md`, chủ tự lưu trữ |

Không tự ghi trước khi chủ duyệt.

### Mã phiếu con (từ bản 0.13.0)

Phiếu con tạo từ bản này mang mã phiếu phòng cha cộng một chữ, ví dụ `261130-09a`. Phiếu con cũ giữ nguyên mã, không đổi tên. Soát `brain/tasks/`: hai file cùng ô `ma` thì đưa vào bảng duyệt ở dòng "Trùng mã phiếu", đề xuất đổi mã phiếu tạo sau sang mã kế tiếp còn trống và chuyển thư mục thành phẩm theo. Không tự đổi trước khi chủ duyệt.

### Hook ghi phiên (từ bản 0.9.0)

So mục `"hooks"` của `.claude/settings.json` với khuôn:

| Thấy | Xếp |
|---|---|
| Công ty chưa có mục `"hooks"` | Mới: thêm nguyên mục `"hooks"` của khuôn, giữ mọi mục khác của công ty |
| Trùng khuôn | Giống |
| Công ty đã có mục `"hooks"` mà mọi hook đều chỉ gọi `.claude/hooks/ghi-phien.sh` (do bản 0.9.0 thêm) | Thay được: thay cả mục `"hooks"` bằng mục của khuôn, chép đè `ghi-phien.sh` |
| Công ty đã có mục `"hooks"` có hook khác | Không rõ: hỏi chủ. Có thể là hook chủ tự thêm |

Không thay cả file `settings.json`. Chỉ thêm mục `"hooks"`, và thêm `"Edit(/.claude/hooks/**)"` vào `"ask"` nếu chưa có. Sau khi ghi, đọc lại file bằng công cụ đọc JSON; lỗi cú pháp thì chép lại bản trong thư mục sao lưu và báo chủ.

## Bước 3: Chủ duyệt

Gửi chủ bảng sau, rồi hỏi duyệt bằng biểu mẫu theo mục 12 của `CLAUDE.md`: câu chính có lựa chọn `Duyệt cả bảng` (Đề xuất), `Duyệt từng dòng`, `Chưa nâng cấp`. Có dòng "Bộ não mặc định mới" hay "Cần anh/chị quyết" thì thêm một câu chọn nhiều cho các vai hay file đó. Chủ chọn `Duyệt từng dòng`: hỏi tiếp bằng câu chọn nhiều, mỗi lựa chọn một dòng của bảng.

```markdown
## Nâng cấp từ bản [cũ] lên bản [mới]

Đã sao lưu ở: brain/luu-tru/truoc-nang-cap-[YYMMDD]/

| Nhóm | Số file | File |
|---|---|---|
| Thêm mới | | |
| Thay bằng bản mới | | |
| Giữ nguyên vì thương hiệu đã sửa | | |
| Cần anh/chị quyết | | |
| Bộ não mặc định mới | | [vai: cũ → mới, mỗi vai một dòng; anh/chị chọn vai nào đổi] |
| Phòng ban đề xuất | | [bảng Phòng ban, nếu công ty chưa có] |
| Trùng mã phiếu | | [mã trùng, file, đề xuất đổi] |
| Cây đoạn chat | | [cột Đoạn chat của phòng, cột Đoạn chat, bỏ vao-phong, số phiếu CHỜ GIAO đổi về MỚI, đoạn chat cũ cần mở lại] |
| Hook ghi phiên | | [thêm mục hooks vào .claude/settings.json, chép .claude/hooks/ghi-phien.sh; hoặc: cần anh/chị quyết] |

Với mỗi file giữ nguyên: bản mới khác ở [3 dòng].
Không đụng tới: dữ liệu trong brain/wiki, brain/tasks, brain/thanh-pham, brain/nhat-ky, brain/quyet-dinh, brain/dau-vao, brain/ban-giao.
```

Chủ muốn nhận bản mới cho một file "thương hiệu đã sửa": chép bản mới vào `brain/de-xuat/<YYMMDD>-nang-cap-<tên file>/` để CEO ghép phần thương hiệu đã sửa vào, bằng skill `vong-doi-skill`. Không thay thẳng.

**Xong khi:** chủ nói duyệt.

## Bước 4: Thay file

1. Báo trước: app sẽ hỏi quyền ghi vào thư mục `.claude`. Chọn cho phép.
2. Thêm các file nhóm "Mới", thay các file nhóm "Thay được". Không làm gì với ba nhóm còn lại.
3. Chép bản gốc của khuôn mới đè lên `brain/luu-tru/khuon-goc/`, để lần nâng cấp sau có cái mà so.
4. Skill mới thuộc vai nào thì thêm tên skill vào dòng `skills:` trong hồ sơ của vai đó, thêm một dòng vào `brain/doi-ngu/so-ky-nang.md`, và một dòng nấc 1 vào bảng nấc quyền của `brain/doi-ngu/bots.md`. Skill dùng chung không thuộc vai nào, như `truong-phong` và `vao-phong`: chỉ thêm một dòng vào `so-ky-nang.md`, chép nguyên dòng đó từ `<KHUÔN>/brain/doi-ngu/so-ky-nang.md`.
5. Chủ đã chọn đổi bộ não của vai nào: sửa dòng `model:` của vai đó và cột bộ não trong `bots.md`. Vai khác giữ nguyên.
6. Chủ đã duyệt bảng "Phòng ban": chèn mục "## Phòng ban" của `<KHUÔN>/brain/doi-ngu/bots.md` vào `bots.md` của công ty, ngay trên mục "Vai lõi", thay bảng mẫu bằng bảng chủ đã duyệt. Thêm cột "Phòng" vào bảng vai lõi và vai module, đổi cột người chấm theo phòng. Không đụng bảng nấc quyền.
7. Chủ đã duyệt "Cây đoạn chat": sửa `bots.md` đúng như `<KHUÔN>/brain/doi-ngu/bots.md` ở các dòng luật và các cột mới, giữ nguyên tên phòng, trưởng phòng, thành viên, người chấm, bộ não của công ty. Đổi phiếu `CHỜ GIAO` về `MỚI`. Xoá `.claude/skills/vao-phong/`. Sửa `settings.json` và `so-phien.md` như đã duyệt.
8. Chủ đã duyệt "Hook ghi phiên": chép `<KHUÔN>/hooks/*` vào `.claude/hooks/`, thêm mục `"hooks"` vào `.claude/settings.json` như mục "Hook ghi phiên" ở bước 2. Công ty chưa có `brain/doi-ngu/so-phien.md` thì chép từ khuôn.
9. Cập nhật `brain/doi-ngu/phien-ban.md`: phiên bản hiện tại, và một dòng trong "Lịch sử nâng cấp".
10. Ghi một file trong `brain/quyet-dinh/`, chép nguyên văn lời duyệt của chủ.

**Xong khi:** `phien-ban.md` ghi bản mới, và mọi file trong hai nhóm "Mới" và "Thay được" đã ở đúng chỗ.

## Bước 5: Kiểm lại

Nói với chủ đúng 3 ý:

- Đã thay bao nhiêu file, giữ nguyên bao nhiêu, sao lưu nằm ở đâu.
- Mở một phiên mới trong thư mục công ty rồi gõ `/all1-company:kiem-tra`. Hook chỉ chạy ở phiên mở sau khi nâng cấp. Rồi làm phần A của `.claude/skills/mo-doan-chat/SKILL.md` để mở đoạn chat phòng còn thiếu; đoạn chat phòng tự mở đoạn chat con cho thành viên. Đoạn chat cũ của bản trước thì nhắc chủ lưu trữ. Hook chỉ chạy ở phiên mở sau khi nâng cấp.
- Muốn quay lại bản cũ: chép `CLAUDE.md`, `.claude` và `doi-ngu` (về `brain/doi-ngu`) từ thư mục sao lưu về chỗ cũ.

## Luật cứng

- Không thay file nào trước khi chủ duyệt bảng thay đổi.
- Không sửa, không xoá bất cứ thứ gì trong `brain/wiki`, `brain/tasks`, `brain/thanh-pham`, `brain/nhat-ky`, `brain/quyet-dinh`, `brain/dau-vao`, `brain/ban-giao`, `brain/de-xuat`.
- Không ghi đè file thuộc nhóm "Thương hiệu đã sửa" hoặc "Không rõ".
- Không xoá skill hay hồ sơ mà bản mới không còn. Ghi vào bảng để chủ quyết.
- Không bật thêm vai trong lúc nâng cấp. Bật vai là việc của `/all1-company:them-nhan-su`.
- Lệnh chép báo lỗi: dừng, chép nguyên văn lỗi cho chủ. Bản sao lưu vẫn còn nguyên.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bản mới chắc tốt hơn, thay hết cho đồng bộ" | Thứ thương hiệu đã sửa là thứ chủ đã duyệt. Ghi đè là xoá một quyết định của chủ. |
| "Sao lưu rồi nên cứ thay" | Sao lưu để quay lại, không phải để khỏi hỏi. |
