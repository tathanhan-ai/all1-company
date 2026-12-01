---
name: khoi-tao
description: "Dùng khi chủ doanh nghiệp muốn dựng một công ty AI mới cho một thương hiệu trong thư mục đang mở, hoặc muốn làm tiếp việc dựng còn dang dở. Chạy trong một thư mục trống dành riêng cho thương hiệu đó."
---

# Khởi tạo công ty AI

Skill này dẫn 3 bước đầu trong 10 bước dựng công ty: khảo sát thương hiệu, thiết kế đội, dựng văn phòng. Xong 3 bước, thư mục đang mở trở thành văn phòng, và phiên mới mở trong thư mục đó là CEO AI.

Thư mục khuôn của bộ skill: `${CLAUDE_PLUGIN_ROOT}/templates`

Nếu dòng trên còn nguyên chữ `CLAUDE_PLUGIN_ROOT` chưa được thay bằng đường dẫn thật: lấy thư mục chứa file skill này, đi lên 2 cấp, rồi vào `templates`. Trước khi làm gì tiếp, đọc thử `LUAT-CHUNG.md` trong thư mục khuôn. Không đọc được thì dừng và báo chủ đường dẫn đã thử.

Trong các lệnh bên dưới, thay `<KHUÔN>` bằng đường dẫn thật của thư mục khuôn.

## Trước khi bắt đầu

Kiểm tra thư mục đang mở, theo đúng thứ tự:

| Thấy gì | Làm gì |
|---|---|
| Có `brain/doi-ngu/tien-do-trien-khai.md`, và bước 1, 2 hoặc 3 chưa `XONG` | Đây là lần chạy tiếp. Nhảy tới bước đầu tiên chưa `XONG`. Không chép lại thứ gì đã có |
| Có file đó, và cả 3 bước đầu đã `XONG` | Dừng. Nói với chủ: văn phòng đã dựng xong, các bước sau do CEO dẫn, hãy nhắn "Bắt đầu bước 4" |
| Là thư mục gốc ổ đĩa, thư mục người dùng, Desktop, Documents hoặc Downloads | Dừng. Bảo chủ tạo một thư mục riêng cho thương hiệu rồi mở phiên mới ở đó |
| Đã có `CLAUDE.md` hoặc `.claude/agents/` mà không có `brain/` | Dừng. Thư mục này đang dùng cho việc khác; bảo chủ chọn thư mục trống |
| Có file khác nhưng không thuộc hai dòng trên | Liệt kê tối đa 5 file, hỏi chủ bằng biểu mẫu: `Dùng thư mục này`, `Chọn thư mục khác` (Đề xuất). Chủ đồng ý mới làm tiếp |
| Trống | Làm tiếp |

Rồi nói với chủ trong 4 dòng: sẽ làm 3 bước, mất khoảng 30 đến 40 phút, chủ cần trả lời 6 lượt câu hỏi và duyệt 2 lần, dừng giữa chừng được.

Mọi câu hỏi và lần duyệt trong skill này hỏi bằng công cụ hỏi có lựa chọn của app (`AskUserQuestion`) nếu phiên có: mỗi lần tối đa 4 câu, mỗi câu 2 đến 4 lựa chọn, phương án đề xuất đứng đầu, app tự thêm ô "Khác". Không gửi dãy câu hỏi dài bằng chữ. Không có công cụ đó thì hỏi từng câu, lựa chọn đánh số.

## Bước 0: Tạo bộ não trống

Chép thư mục `brain` trong khuôn vào thư mục đang mở.

PowerShell:

```powershell
Copy-Item -Path "<KHUÔN>\brain" -Destination ".\brain" -Recurse
```

Bash:

```bash
cp -R "<KHUÔN>/brain" ./brain
```

Không có công cụ chạy lệnh: đọc từng file trong `<KHUÔN>/brain` và ghi lại đúng đường dẫn tương ứng trong `./brain`.

**Xong khi:** đọc được `brain/README.md` và `brain/doi-ngu/tien-do-trien-khai.md` trong thư mục đang mở.

## Bước 1: Khảo sát thương hiệu

1. Đọc `<KHUÔN>/skills/phong-van-thuong-hieu/SKILL.md`.
2. Làm đúng và đủ mọi bước trong skill đó, kể cả mục "Sau khi làm xong".
3. Trong `brain/doi-ngu/tien-do-trien-khai.md`: đặt bước 1 là `XONG`, ghi ngày.

**Xong khi:** `brain/wiki/ho-so-doanh-nghiep.md` ghi `ĐÃ DUYỆT` do chính chủ nói duyệt.

## Bước 2: Thiết kế đội

1. Đọc `<KHUÔN>/skills/de-xuat-doi-hinh/SKILL.md`.
2. Làm đúng và đủ mọi bước trong skill đó.
3. Trong `brain/doi-ngu/tien-do-trien-khai.md`: đặt bước 2 là `XONG`, ghi ngày.

**Xong khi:** chủ đã nói duyệt đội hình, và `brain/doi-ngu/bots.md` ghi đúng đội hình đó cùng gói Claude của chủ.

## Bước 3: Dựng văn phòng

1. Báo trước cho chủ: app sẽ hỏi quyền ghi vào thư mục `.claude` vài lần. Chọn cho phép trong phiên này.
2. Chép khuôn. Chỉ chép 6 vai lõi; vai module được bật sau bằng `/all1-company:them-nhan-su`.

   PowerShell:

   ```powershell
   $k = "<KHUÔN>"
   if (Test-Path ".claude\agents\ceo.md") { throw "Văn phòng đã được chép. Không chép lại." }
   New-Item -ItemType Directory -Force ".claude\agents", ".claude\skills", ".claude\hooks", "brain\luu-tru\khuon-goc\agents" | Out-Null
   Copy-Item "$k\LUAT-CHUNG.md" ".\CLAUDE.md"
   Copy-Item "$k\settings.json" ".claude\settings.json"
   Copy-Item "$k\hooks\*" ".claude\hooks"
   foreach ($v in "ceo","leader","nghien-cuu","content","media","social") {
     Copy-Item "$k\agents\$v.md" ".claude\agents\$v.md"
     Copy-Item "$k\agents\$v.md" "brain\luu-tru\khuon-goc\agents\$v.md"
   }
   Copy-Item "$k\skills\*" ".claude\skills" -Recurse
   Copy-Item "$k\skills" "brain\luu-tru\khuon-goc\skills" -Recurse
   Copy-Item "$k\LUAT-CHUNG.md" "brain\luu-tru\khuon-goc\LUAT-CHUNG.md"
   Copy-Item "$k\..\THIRD-PARTY-NOTICES.md" ".\THIRD-PARTY-NOTICES.md"
   ```

   Bash:

   ```bash
   k="<KHUÔN>"
   mkdir -p .claude/agents .claude/skills .claude/hooks brain/luu-tru/khuon-goc/agents
   cp -n "$k/LUAT-CHUNG.md" ./CLAUDE.md
   cp -n "$k/settings.json" .claude/settings.json
   cp -n "$k/hooks/"* .claude/hooks/
   for v in ceo leader nghien-cuu content media social; do
     cp -n "$k/agents/$v.md" .claude/agents/
     cp -n "$k/agents/$v.md" brain/luu-tru/khuon-goc/agents/
   done
   cp -Rn "$k/skills/." .claude/skills/
   cp -Rn "$k/skills" brain/luu-tru/khuon-goc/skills
   cp -n "$k/LUAT-CHUNG.md" brain/luu-tru/khuon-goc/LUAT-CHUNG.md
   cp -n "$k/../THIRD-PARTY-NOTICES.md" ./THIRD-PARTY-NOTICES.md
   ```

   Thư mục `brain/luu-tru/khuon-goc/` là bản gốc của khuôn lúc dựng. Lần nâng cấp sau dùng nó để biết thương hiệu đã tự sửa file nào. Không ai sửa thư mục này.
3. Đặt bộ não cho từng vai theo đội hình đã duyệt: sửa dòng `model:` ở đầu mỗi file trong `.claude/agents/`. Giữ `inherit` cho `ceo`.
4. Vai lõi nào chủ đã quyết tắt: giữ file hồ sơ, ghi `TẮT` trong `brain/doi-ngu/bots.md`.
5. Ghi `brain/doi-ngu/phien-ban.md`: "Phiên bản lúc dựng" và "Phiên bản hiện tại" lấy từ dòng `version` trong `<KHUÔN>/../.claude-plugin/plugin.json`; "Ngày dựng" là hôm nay.
6. Kiểm lại bằng cách liệt kê file:

   | Phải có | Số lượng |
   |---|---|
   | `CLAUDE.md` ở thư mục đang mở | 1 |
   | `.claude/settings.json` | 1 |
   | `.claude/hooks/ghi-phien.sh` | 1 |
   | File trong `.claude/agents/` | 6 |
   | Thư mục trong `.claude/skills/`, mỗi thư mục có `SKILL.md` | Bằng số thư mục trong `<KHUÔN>/skills` |
   | `brain/luu-tru/khuon-goc/` | Có `LUAT-CHUNG.md`, `agents`, `skills` |

   Thiếu thứ gì: chép lại đúng thứ đó. Vẫn thiếu thì dừng và báo chủ nguyên văn lỗi.
7. Trong `brain/doi-ngu/tien-do-trien-khai.md`: đặt bước 3 là `XONG`, ghi ngày.
8. Nói với chủ đúng 3 ý, nhắc đoạn chat và nhân sự theo dạng ＠[tên]:
   - Văn phòng đã dựng xong, gồm những vai nào.
   - Việc tiếp theo: mở đoạn chat cho cả đội. Làm ngay phần A của `.claude/skills/mo-doan-chat/SKILL.md`, kể cả đoạn chat ＠[CEO]: mở đoạn chat `CEO` và `Phòng <tên phòng>` cho từng phòng, tách ra cho nằm ngay dưới thư mục thương hiệu. Mỗi đoạn chat phòng nhận vai xong sẽ tự mở đoạn chat con cho thành viên. Đội đã được chủ duyệt ở bước 2 nên không hỏi lại từng đoạn chat. App không có công cụ mở phiên: đưa chủ danh sách ở mục "Làm tay" của skill đó.
   - Phiên đang mở này chỉ dùng để dựng, có thể lưu trữ. Câu đầu tiên nên nhắn cho ＠[CEO]: "Bắt đầu bước 4."

**Xong khi:** bảng kiểm ở mục 6 đủ số lượng và bước 3 đã ghi `XONG`.

## Luật cứng

- Không chép đè. File đã có thì giữ nguyên và báo chủ.
- Không bỏ qua hai lần chủ duyệt ở bước 1 và bước 2, kể cả khi chủ giục làm nhanh. Thiếu duyệt thì cả đội sẽ làm việc trên dữ liệu sai.
- Không giao việc cho nhân sự nào trong phiên này. Phiên này chỉ dựng văn phòng.
- Không sửa nội dung luật, hồ sơ, skill khi chép. Chỉ sửa dòng `model:` ở bước 3.
- Lệnh chép báo lỗi: chép nguyên văn lỗi cho chủ, không tự đoán cách khác rồi làm tiếp.

## Dừng giữa chừng

Chủ muốn dừng: ghi vào mục "Ghi chú giữa chừng" của `brain/doi-ngu/tien-do-trien-khai.md` đang ở bước nào, lượt hỏi nào, còn thiếu gì. Lần sau chủ gõ lại `/all1-company:khoi-tao` trong cùng thư mục là làm tiếp.
