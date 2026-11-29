# Mẫu đề xuất skill

Dùng với skill `vong-doi-skill`. Mỗi đề xuất một thư mục `brain/de-xuat/<YYMMDD>-<tên skill>/`, gồm file này đã điền và bản nháp `SKILL.md`.

```markdown
# Đề xuất: [tạo mới | sửa | cất kho] skill `[tên skill]`

- **Vai giữ skill:** [tên agent]
- **Căn cứ:** [3 mã việc đã lặp lại, hoặc các số dòng trong sổ bài học]
- **Việc này hiện đang làm thế nào:** [2 dòng]
- **Skill mới thay đổi điều gì:** [2 dòng]

## So bản cũ với bản mới

Chỉ điền khi sửa một skill đang dùng. Cho hai bản cùng làm một đề bài, chấm bằng cùng danh sách kiểm.

| | Bản cũ | Bản mới |
|---|---|---|
| Đề bài | [mã việc dùng làm đề] | cùng đề |
| Điểm 5 trục | | |
| Khác nhau ở đâu | | |

Bản mới phải cao điểm hơn thật thì mới đề xuất thay.

## Chờ chủ duyệt

- Mã phiếu `CHỜ DUYỆT`: [mã]
- Sau khi duyệt sẽ chép vào: `.claude/skills/[tên skill]/SKILL.md`
- Cần sửa kèm: [hồ sơ vai nào thêm skill này vào danh sách, dòng nào trong `brain/doi-ngu/so-ky-nang.md` và `brain/doi-ngu/bots.md`]
```

Giới hạn của một skill: một file `SKILL.md` tự đủ; mô tả một dòng, tối đa 1.024 ký tự, nói khi nào dùng; thân dưới 10.000 byte.
