---
name: vong-doi-skill
description: "Dùng khi có một lỗi cần học do chủ thấy, khách phản ánh hoặc bài bị chấm trượt, khi một việc đã lặp tới lần thứ ba mà chưa có skill, khi cần sửa một skill hay hồ sơ đang dùng, hoặc khi soát skill hằng tuần. Skill của CEO."
---

# Vòng đời skill

Mỗi lỗi sửa ở đúng một chỗ gốc. Không dòng nào trong `.claude/` hay `CLAUDE.md` đổi khi chủ chưa duyệt đúng mã phiếu.

## Khi nào dùng

- Có lỗi do chủ thấy, khách phản ánh, hoặc bị chấm trượt: luồng A.
- Một việc lặp tới lần thứ ba mà chưa có skill, hoặc cần sửa một skill đang dùng, kể cả bản ghép sau nâng cấp nằm trong `de-xuat/`: luồng B.
- Soát skill hằng tuần: luồng C.
- Không dùng để tạo vai mới (skill `de-xuat-doi-hinh`) hay đổi nấc quyền (skill `quan-tri-doi`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Lỗi: ai thấy, việc nào | `so_loi(viec="xem")`, lời chủ trong chat, file trong `dau-vao/` |
| Skill và hồ sơ đang dùng | `.claude/skills/`, `.claude/agents/`, `ops/so-ky-nang.md` |

Thiếu: hỏi chủ đúng một câu.

## Các bước

### Luồng A: Học từ lỗi

**Lỗi lặp từ 2 phiếu** (chấm chéo bắt sửa, chủ bắt sửa, lỗi tới khách): máy đã ghi đủ các điểm sửa, đã bỏ mã và tên.

1. Gọi `so_loi(viec="xem")`. Máy chỉ đưa ra kỹ năng có lỗi ở từ 2 phiếu.
2. Tìm các dòng là cùng một lỗi, ở ít nhất 2 phiếu khác nhau. Một dòng nói hai lỗi thì dùng được cho hai luật. Lỗi mới thấy ở một phiếu thì để yên, máy giữ lại chờ lặp. Không ghép cho có.
3. Viết một luật chung: làm gì, lúc nào, so với cái gì. Người chưa đọc phiếu nào vẫn hiểu. Tối đa 200 ký tự, không mã, tên, đường dẫn, giá. Mỗi lần tối đa 3 luật, chọn lỗi lặp nhiều phiếu nhất.
   - Câu lỗi: "Thiếu nguồn cho giá ở cảnh 3, link sai". Luật: "Mỗi con số trong lời đọc có tên trang sổ tay và mục đi kèm, mở ra đúng số đó".
4. Gọi `so_loi(viec="ghi_luat", cac_so=[…], luat="…")`; thêm `loai="buoc_lam"` khi skill thiếu hẳn một bước. Luật vào trí nhớ ngay, và vào skill khi chủ duyệt trong danh sách `viec_cho_chu`. Không phải lập phiếu.

**Lỗi khác** (chủ kể trong chat, khách phản ánh, hoặc cần sửa dữ liệu trong bộ não):

1. Ghi lại: thêm một dòng vào `wiki/so-bai-hoc.md`: lỗi gì, mã việc, vai làm, ảnh hưởng. Ô chưa biết ghi "chưa có dữ liệu".
2. Tìm nguyên nhân gốc. Hỏi lần lượt, dừng ở câu đầu tiên trả lời "không":
   - Dữ kiện đúng có trong `wiki/` lúc làm không? Không: thiếu dữ liệu trong bộ não.
   - Skill có bước bảo làm điều đúng không? Không: skill thiếu bước.
   - Còn lại: danh sách kiểm chưa bắt được lỗi.
3. Đề xuất sửa đúng chỗ đó, gửi chủ duyệt. Thiếu dữ liệu: nêu trang nào, dòng nào, ai cấp. Skill hoặc danh sách kiểm: làm luồng B từ bước 2.
4. Chủ duyệt: sửa đúng chỗ đó, trang wiki thì mở phiếu cho chủ trang. Điền cột "Sửa ở đâu" và "Chủ duyệt ngày". Từ đó ghi đường dẫn sổ bài học vào "Đầu vào" mọi phiếu sau của vai liên quan.

Ghi quy tắc rút ra vào bảng "Quy tắc đã nhắc nhiều lần". Quy tắc đủ 3 số dòng: đề xuất thêm vào hồ sơ của vai, qua phiếu `CHỜ DUYỆT` như luồng B.

### Luồng B: Lần ba thành skill, hoặc sửa skill

1. Gom 3 mã việc cùng loại làm căn cứ.
2. Soạn `SKILL.md` nháp trong `de-xuat/<YYMMDD>-<tên skill>/`. Phiên có skill `skill-creator` thì dùng nó để soạn. Bản nháp đủ 10 mục, đúng thứ tự:
   1. `# Tên skill` và một câu nguyên tắc.
   2. `## Khi nào dùng`, kèm khi nào không dùng.
   3. `## Đầu vào bắt buộc`: bảng "Cần có | Lấy ở đâu"; thiếu thì đặt phiếu `KẸT`.
   4. `## Các bước`: đánh số, mỗi bước một hành động, làm được bằng công cụ vai được dùng (không nằm trong dòng `disallowedTools:` của hồ sơ).
   5. `## Mẫu đầu ra`: đường dẫn file và khối mẫu có sẵn ô để điền.
   6. `## Danh sách kiểm`: bảng "Kiểm | Trục", 6 đến 9 dòng đếm được, trục là một trong 5 trục của `CLAUDE.md`.
   7. `## Ví dụ đạt`, kèm "Đạt vì", lấy từ bài thật.
   8. `## Ví dụ không đạt`, kèm "Không đạt vì".
   9. `## Luật cứng`: 3 đến 6 dòng.
   10. `## Sau khi làm xong`.

   Đầu file: `name` trùng tên thư mục; `description` một dòng trong nháy kép, bắt đầu bằng "Dùng khi", chỉ nói khi nào dùng; `user-invocable: false`. Dữ kiện của thương hiệu không chép vào skill, chỉ trỏ tới trang trong `wiki/`.
3. Điền `forms/de-xuat-skill.md`, lưu cùng thư mục.
4. Sửa một skill đang dùng: giao hai phiếu thử cùng một đề cho vai giữ skill, một phiếu theo bản cũ, một phiếu dặn làm theo bản nháp ghi ở "Đầu vào". Cả hai phiếu dặn người chấm dùng danh sách kiểm của bản nháp. Bản mới cao hơn ít nhất 1 điểm mới đề xuất. Xong thì đặt hai phiếu thử `HUỶ`.
5. Tạo phiếu `CHỜ DUYỆT`, gửi chủ tóm tắt theo mẫu dưới.
6. Chủ duyệt đúng mã phiếu, làm theo thứ tự:
   - **Nếu là tinh chỉnh một skill khởi điểm có bản gốc trong `luu-tru/khuon-goc/.claude/skills/<tên>/SKILL.md`:** giữ nguyên `SKILL.md` gốc để không cản trở `/nang-cap`; chép `rieng-cong-ty.md` cũ (nếu có) vào `luu-tru/skills/<tên>-rieng-<YYMMDD>/`; ghi quy tắc/dòng kiểm đã duyệt vào `.claude/skills/<tên>/rieng-cong-ty.md` (`<= 2.500 byte`, tối đa 3 lưu ý bước làm, 3 tiêu chí kiểm bổ sung, 2 ví dụ đạt thực tế đã ẩn thông tin cá nhân); ghi một file trong `quyet-dinh/`; đặt phiếu `XONG`.
   - **Nếu là tạo skill mới hoàn toàn của riêng doanh nghiệp:** chép bản nháp vào `.claude/skills/<tên>/SKILL.md`, app hỏi quyền ghi thì chủ tự trả lời; thêm tên skill vào `skills:` trong hồ sơ của vai; cập nhật `so-ky-nang.md`, bảng nấc quyền của `bots.md` (nấc 1), bảng "Thương hiệu đã tự sửa" của `ops/phien-ban.md`; ghi một file trong `quyet-dinh/`; đặt phiếu `XONG`.
7. Chủ từ chối: chuyển thư mục đề xuất vào `luu-tru/de-xuat/` kèm lý do, đặt phiếu `HUỶ`.

### Luồng C: Soát skill hằng tuần

1. Với mỗi skill của nhân sự trong `so-ky-nang.md`: tìm phiếu gần nhất có dòng "Skill dùng" là skill đó, trong `tasks/` và `luu-tru/tasks/`.
2. 14 ngày không phiếu nào dùng: ghi "cũ" vào cột "Trạng thái". 30 ngày: đề xuất cất vào `luu-tru/skills/` bằng một phiếu `CHỜ DUYỆT`.

## Mẫu đầu ra

Một dòng trong `wiki/so-bai-hoc.md`, và thư mục `de-xuat/<YYMMDD>-<tên skill>/` gồm `SKILL.md` nháp cùng mẫu đề xuất đã điền. Gửi chủ:

```markdown
## Đề xuất [tạo mới | sửa | cất kho] `[tên skill hoặc file]`, phiếu [mã]

- Căn cứ: [3 mã việc, hoặc các số dòng trong sổ bài học]
- Đổi gì: [chỗ nào, từ gì thành gì, tối đa 3 dòng]
- So bản cũ với bản mới: [điểm cũ], [điểm mới], đề [mã việc]. Tạo mới thì ghi "không áp dụng"
- Bản nháp: [đường dẫn]. Duyệt thì ghi vào: [các file]

Anh/chị duyệt phiếu [mã] chứ?
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Dòng mới trong sổ bài học đủ 9 cột; ô chưa biết ghi "chưa có dữ liệu" | Đúng đề |
| Cột "Nguyên nhân gốc" ghi đúng một trong ba; đề xuất chỉ sửa một chỗ khớp nguyên nhân đó | Đúng đề |
| Căn cứ là 3 mã việc hoặc số dòng sổ bài học; sửa skill đang dùng thì có điểm hai bản trên cùng một đề | Đúng dữ kiện |
| Skill nháp đủ 10 mục đúng thứ tự, thân dưới 10.000 byte, không chép dữ kiện của thương hiệu | Dùng được ngay |
| Sau khi duyệt: hồ sơ vai, `so-ky-nang.md`, `bots.md`, `phien-ban.md` đều có skill mới | Dùng được ngay |
| Luật rút từ lỗi lặp nói việc phải làm, không chép câu lỗi, không mã, tên, đường dẫn | Dùng được ngay |
| `.claude/` và `CLAUDE.md` chỉ đổi sau lời duyệt trên đúng mã phiếu; không skill nào bị xoá hay tự cất | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, dòng 3 của sổ bài học:

> 3 · 2026-12-05 · Kịch bản ghi "giao toàn quốc" · 261204-02 · `content` · Chủ thấy trước khi đăng · Danh sách kiểm chưa bắt được lỗi · Skill `kich-ban-video-ngan`, thêm dòng kiểm "Phạm vi giao hàng khớp trang sản phẩm" · chờ duyệt phiếu 261205-01

Trang sản phẩm đã ghi giao nội thành TP.HCM, skill đã có bước chép chính sách, nên nguyên nhân gốc là danh sách kiểm.

Đạt vì: một nguyên nhân gốc, một chỗ sửa, skill chưa đổi khi chủ chưa duyệt.

## Ví dụ không đạt

> Content lại viết sai phạm vi giao hàng. Đã sửa luôn skill kịch bản và hồ sơ content, thêm 5 quy tắc cho chắc.

Không đạt vì: sửa `.claude/` khi chủ chưa duyệt; không ghi sổ bài học; không tìm nguyên nhân gốc; sửa hai nơi và thêm 5 quy tắc cho một lỗi; không so bản cũ với bản mới.

## Luật cứng

- Không sửa `.claude/` hay `CLAUDE.md` khi chủ chưa duyệt đúng mã phiếu.
- Một lỗi, một nguyên nhân gốc, một chỗ sửa.
- Không xoá, không tự cất skill. Chủ ra lệnh sửa skill thì làm ngay theo skill `lam-theo-lenh-chu`, không lập phiếu. Không ghi đè khi chưa chép bản cũ vào `luu-tru/skills/`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chỉ thêm một dòng vào skill, khỏi phiền chủ" | Một dòng trong skill đổi cách làm của mọi phiếu sau. Lập phiếu `CHỜ DUYỆT` mất 1 phút. |
| "Chủ đã than về lỗi này, tức là muốn sửa" | Than phiền không phải lời duyệt. Chủ duyệt đúng mã phiếu, sau khi thấy bản sửa. |

## Sau khi làm xong

Đã có một skill được sửa hoặc tạo mới từ sổ bài học và chủ đã duyệt: đặt bước 10 của tiến độ `XONG`.

---
Phỏng theo `skill-creator` của anthropics/skills, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
