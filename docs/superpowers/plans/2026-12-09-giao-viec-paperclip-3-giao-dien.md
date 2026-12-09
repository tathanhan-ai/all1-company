# Giao việc kiểu Paperclip, kế hoạch 3: giao diện

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Khu quản trị `portal-v2` đổi sang khuôn Paperclip:
- hộp Giao việc mới mở ở mọi trang (nút, phím `C`);
- danh sách và bảng kéo thả phiếu, trang một phiếu có Bình luận / Việc con / Hoạt động, cột Thuộc tính;
- trang Nhân sự AI có lượt chạy và 4 biểu đồ, Tổng quan, Hộp thư, Sơ đồ tổ chức, Dự án, Mục tiêu;
- thanh bên và thanh dưới điện thoại kiểu Paperclip.

Trang chủ shop (`chu`) và máy chủ Python **không đổi**.

**Architecture:**
- Mọi dữ liệu mới đọc qua `/api/v6` (kế hoạch 1 đã có; kế hoạch 2 thêm lượt chạy, nhân sự, tổng quan theo hợp đồng ở dưới). Một lớp gọi API (`api/phieuApi.ts`) và một hook hỏi lại 8 giây (`api/useV6.ts`) thay cho TanStack Query. Đường kế hoạch 2 chưa có (404) thì trang hiện trạng thái rỗng.
- Mỗi màn tách hai phần như `IssueProperties` / `IssuePropertiesLive` đang làm: thành phần trình bày nhận dữ liệu qua props (test bằng `renderToStaticMarkup`), bản `…Live` tự tải. Luật thuần (lọc, gom, kéo thả, chữ) nằm trong tệp `.ts` riêng.
- Mã Paperclip `e77fbbee` được chép, sửa hoặc viết lại theo bố cục; lớp gọi API, router và i18n của họ bỏ hết.
- Proxy cổng 3100 (`pixel-office/server`) mở thêm `/api/v6/` và phương thức `PATCH`; tiêu đề chủ vẫn chỉ thêm khi yêu cầu chứng minh được mã chủ.

**Tech Stack:** React 19, TypeScript ~5.9, Vite, Tailwind 4, shadcn/Radix, `@dnd-kit`, `lucide-react`, vitest (môi trường node, `renderToStaticMarkup`), Fastify (proxy). Không thêm gói npm.

**Spec:** [docs/superpowers/specs/2026-12-09-giao-viec-kieu-paperclip-design.md](../specs/2026-12-09-giao-viec-kieu-paperclip-design.md). Đọc §3, §5.2, §5.4, §5.5; bảng trạng thái ở §5.1; phần chữ hiện trên giao diện ở §5.3. Kế hoạch trước: [kế hoạch 1](2026-12-09-giao-viec-paperclip-1-loi-phieu.md) (API `/api/v6` ở `src/ai_office/webapp/phieu_routes.py`, DTO ở `phieu_kho.phieu_dto`).

## Global Constraints

**Nơi làm, song song với kế hoạch 2**
- Nhánh mới `giao-viec-paperclip-ui`, cắt từ `giao-viec-paperclip` **sau** lượt review cuối của kế hoạch 1. Worktree riêng `C:\Code\VanPhongAI-giao-viec-ui`; ba thư mục `node_modules` (`pixel-office`, `pixel-office\webview-ui`, `pixel-office\server`) là junction trỏ tới `C:\Code\VanPhongAI\pixel-office\…`, như worktree của kế hoạch 1.
- Kế hoạch 2 (nhánh `giao-viec-paperclip-ai`, chỉ Python) chạy cùng lúc. Kế hoạch 3 **chỉ** sửa `pixel-office/`, `THIRD-PARTY-NOTICES.md` và `docs/`. Không sửa tệp Python nào.
- Thứ tự gộp: kế hoạch 2 trước, kế hoạch 3 sau.
- Không đụng `C:\CongTyAI`, bản cài `C:\VanPhongAI-v5.1.5`, `C:\all1-*`, các task Windows đang chạy.
- Bản Paperclip tham khảo nằm ở `C:\Code\tham-khao\paperclip-e77fbbee` (ngoài repo; Task 1 dựng).

**Lệnh** (đứng ở `C:\Code\VanPhongAI-giao-viec-ui\pixel-office\webview-ui`, trừ khi ghi khác)
- Test web: `..\node_modules\.bin\vitest.cmd run test/<tệp> [test/<tệp> …]`
- Lint: `..\node_modules\.bin\eslint.cmd src`
- Kiểm kiểu: `..\node_modules\.bin\tsc.cmd -b`
- Dựng: `npm run build` ở `webview-ui`, rồi `node esbuild.js` ở `pixel-office` (ra `dist/cli.js`).
- Test proxy: đứng ở `pixel-office\server`, `..\node_modules\.bin\vitest.cmd run __tests__/<tệp>`.
- Bước "chạy lại, phải qua" của mọi task gồm: test của task, các test cũ task đó nêu tên, lint, kiểm kiểu.
- Commit: tệp mới thì `git add` trước, tệp xoá thì `git rm`; rồi
  ```
  git -c user.name="tathanhan-ai" -c user.email="tathanhan.ai@gmail.com" commit -m "<…>" -- <tệp>
  ```
  Cuối thông điệp có dòng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

**Chép từ Paperclip** (MIT, Copyright (c) 2025 Paperclip AI, commit `e77fbbee`)
- Mọi tệp có nguồn ở Paperclip, dù chép, sửa hay viết lại theo bố cục, mở đầu bằng một dòng cho mỗi tệp nguồn, đúng mẫu:
  `// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/<đường dẫn gốc>@e77fbbee`
  Các dòng này đứng trước mọi dòng khác của tệp.
- Mỗi task thêm tệp của mình vào danh sách `TEP_CHUYEN_THE` trong `test/portalV2BanQuyen.test.ts` (Task 3 tạo test này).
- Bỏ hết lớp API, `react-router`, `i18n`, `@tanstack/react-query`, cờ tính năng và kiểu `@paperclipai/shared` của họ. Không thêm gói npm.

**Chữ**
- Mọi chữ người dùng thấy, kể cả `aria-label` và `title`, là tiếng Việt có dấu. Không để sót chữ tiếng Anh của Paperclip.
- Mọi chữ gửi lên máy chủ chuẩn hoá NFC (`normalizeNfc`).
- Trạng thái: `backlog` Chờ xếp, `todo` Cần làm, `in_progress` Đang làm, `in_review` Chờ xem lại, `blocked` Kẹt, `done` Xong, `cancelled` Huỷ. Ưu tiên: `critical` Khẩn, `high` Cao, `medium` Vừa, `low` Thấp.
- Thanh bên, đúng thứ tự: Giao việc mới, Tìm kiếm, Tổng quan, Hộp thư; DỰ ÁN; CÔNG VIỆC: Phiếu việc, Lịch tự chạy, Mục tiêu; NHÂN SỰ AI; CÔNG TY: Sơ đồ tổ chức, Kỹ năng, Chi phí, Nhật ký, Cài đặt; chân thanh: PiP 2D/3D, Văn phòng 2D/3D (giữ nguyên hai nút đang có).

**Giữ nguyên**
- `viewLayout` `'crm' | 'crm_pip' | 'spatial'`, nút PiP 2D/3D và Văn phòng 2D/3D (`sidebar-pip-btn`, `sidebar-spatial-btn`, `crm-layout-*`).
- `features/chu/*` không sửa một dòng; test của trang chủ shop qua nguyên. Trên điện thoại vẫn mở trang `chu` trước.
- `data-testid` đang có test bám vào: giữ, hoặc sửa test trong cùng task (task nêu rõ test nào).

**Gọi máy chủ**
- Ghi qua các hàm của `portal-v2` (`postJson`, `patchJson` mới). Proxy 3100 tự thêm tiêu đề chủ khi yêu cầu mang mã chủ; web không bao giờ tự đặt tiêu đề đó.
- Đường của kế hoạch 2 dùng đúng hợp đồng dưới đây. Trong test thì giả lập `fetch`. Lúc chạy mà gặp 404 thì coi như chưa có dữ liệu (trạng thái rỗng), không báo lỗi.
- Đọc lại mỗi 8 giây; sau mỗi lần ghi thì gọi `lamMoiV6()` và `ctx.onRefresh()`.

**Kiểm thử web**
- Theo lối đang có ở `webview-ui/test`: môi trường node, không jsdom. Luật thuần test trực tiếp; thành phần test bằng `renderToStaticMarkup` với props.
- Hộp thoại có cờ `renderInlineForSsr` (như `RoleToggleConfirm`). Trang có thẻ nhận prop `theMacDinh` để test từng thẻ, vì Radix chỉ vẽ thẻ đang mở.
- Hàm gọi API nhận `fetchImpl: typeof fetch = fetch`.

**Không thuộc kế hoạch này**
- Cài thử Paperclip ở cổng riêng (spec §8, cần chủ dự án đồng ý; không cần cho việc chép).
- Nâng số phiên bản (người điều phối quyết), cài vào bản đang chạy.

**Hợp đồng API với kế hoạch 2** (chép nguyên văn từ `.superpowers/sdd/hop-dong-api-ke-hoach-2-3.md`; thư mục đó không vào git)

````markdown
# Hợp đồng API chung cho kế hoạch 2 (AI làm việc) và kế hoạch 3 (giao diện)

Kế hoạch 2 **làm ra** các đường dưới đây; kế hoạch 3 **dùng** chúng, khi chạy test giao diện thì giả lập. Hai kế hoạch chạy song song nên không được đổi tên khoá. Muốn đổi thì sửa tệp này trước, ở cả hai bên.

Mọi đường ghi có `dependencies=[Depends(chi_chu)]`. Chữ hiển thị tiếng Việt. Giờ lưu UTC ISO (`now_iso()`).

## 1. Lượt chạy

`GET /api/v6/luot-chay?vai=<slug>&ma_phieu=<mã>&gioi_han=<n, mặc định 20, tối đa 200>`

Trả về `{"luot_chay": [LuotChay…]}`, mới trước. Mỗi `LuotChay` gồm:

| Khoá | Kiểu | Ghi chú |
|---|---|---|
| `id` | int | |
| `vai` | str | slug |
| `ten_vai` | str | |
| `ma_phieu` | str hoặc null | |
| `ly_do` | str | một trong `giao_viec`, `binh_luan_chu`, `bi_tra_ve`, `viec_con_xong`, `het_bi_chan`, `chay_ngay`, `chu_go`, `khac` |
| `nhan_ly_do` | str | chữ tiếng Việt của `ly_do` |
| `bat_dau_luc` | str | |
| `ket_thuc_luc` | str hoặc null | |
| `ket_qua` | str | một trong `dang_chay`, `thanh_cong`, `loi`, `bi_ngat`, `khong_co_viec` |
| `nhan_ket_qua` | str | Đang chạy / Thành công / Lỗi / Bị ngắt / Không có việc |
| `so_cong_cu` | int | |
| `tom_tat` | str | tối đa 300 ký tự |
| `local_id` | str hoặc null | địa chỉ đoạn chat `local_…`, để mở bằng `claude://claude.ai/epitaxy/<local_id>` |

## 2. Nhân sự

`GET /api/v6/nhan-su`

Trả về `{"nhan_su": [NhanSu…]}` theo thứ tự sơ đồ: CEO, rồi trưởng phòng, rồi chuyên viên. Mỗi `NhanSu` gồm:

| Khoá | Kiểu | Ghi chú |
|---|---|---|
| `slug` | str | |
| `ten` | str | |
| `chuc_danh` | str | |
| `phong` | str | |
| `la_truong_phong` | bool | |
| `bao_cao_cho` | str hoặc null | slug của người quản lý: trưởng phòng báo cho `ceo`, chuyên viên báo cho trưởng phòng cùng phòng |
| `trang_thai` | str | một trong `dang_chay`, `ranh`, `tam_dung`, `chua_co_doan_chat` |
| `nhan_trang_thai` | str | |
| `luot_chay_cuoi` | LuotChay hoặc null | |
| `so_phieu_dang_lam` | int | |
| `so_phieu_cho_cham` | int | |
| `local_id` | str hoặc null | |

`GET /api/v6/nhan-su/{slug}` trả `{"nhan_su": NhanSu, "phieu_gan_day": [dto phiếu… tối đa 10], "luot_chay": [LuotChay… tối đa 20]}`. Slug không có thì 404.

## 3. Hành động trên nhân sự

| Đường | Thân | Trả về | Lỗi |
|---|---|---|---|
| `POST /api/v6/nhan-su/{slug}/tam-dung` (`chi_chu`) | `{"tam_dung": bool}` | `{"ok": true, "nhan_su": NhanSu}` | |
| `POST /api/v6/nhan-su/{slug}/chay-ngay` (`chi_chu`) | không có | `{"ok": true, "da_gui": bool, "ly_do_khong_gui": str hoặc null}` | vai đang tạm dừng thì 409 |

## 4. Thêm vào đường đã có

- `GET /api/v6/thong-ke?vai=`: mỗi phần tử ngày có thêm `"luot_chay": {"thanh_cong": n, "loi": n}`. Ô "Tỉ lệ thành công" do giao diện tự tính từ hai số này.
- DTO phiếu: `dang_chay` là `true` khi có một lượt chạy `ket_qua='dang_chay'` đang giữ phiếu.
- `GET /api/v6/tong-quan` trả `{"nhan_su_dang_bat": n, "viec_dang_lam": n, "chi_tieu_thang_vnd": n, "cho_duyet": n, "dang_chay": n}`:
  - `chi_tieu_thang_vnd` lấy từ `cost_entries` của tháng hiện tại, theo giờ Việt Nam.
  - `cho_duyet` là tổng số mục Hộp thư đang chờ chủ.
````

## Review Focus

1. **Máy chủ chưa có đường của kế hoạch 2 (404).** Trang nhân sự, Tổng quan, Hộp thư, trang phiếu vẫn mở; chỗ lượt chạy ghi "Chưa có lượt chạy nào.", phần còn lại vẫn đúng. (Task 2 `doc_404_la_chua_co`; Task 9 `so_tong_quan_du_phong`; Task 10 `trang_nhan_su_khi_chua_co_api`)
2. **Phím `C` khi không nên mở hộp:** đang gõ trong ô, đang mở hộp thoại hay popover, đang ở trang chủ shop, đang ở Văn phòng 2D/3D toàn màn. Hộp không mở, phím vẫn gõ được chữ. (Task 4 `phim_c_chi_khi_duoc_phep`)
3. **Người nhận hoặc dự án đã nhớ nay đã tắt, đã xoá.** Hộp mở với CEO và "không dự án", không gửi slug chết để nhận 400. (Task 4 `nguoi_nhan_mac_dinh`, `du_an_mac_dinh`)
4. **Thả thẻ vào cột không cho phép, hoặc máy chủ trả 409/403.** Thẻ về chỗ cũ, có câu giải thích tiếng Việt, không để thẻ đứng sai cột tới lần tải sau. (Task 6 `tha_sai_bat_ve`, `may_chu_tu_choi_bat_ve`)
5. **Chữ gõ trên điện thoại (NFD) và tìm không dấu.** Gửi lên là NFC. Gõ "viet bai tet" vẫn ra phiếu "Viết bài Tết". (Task 2 `ghi_dung_phuong_thuc_va_nfc`; Task 5 `tim_khong_dau`)

## Quyết định của người lập kế hoạch (spec và kế hoạch 1 chưa nói)

- Proxy 3100 chưa chuyển `/api/v6/` và `PATCH`: Task 1 thêm, vì không có thì web không gọi được API của kế hoạch 1.
- Không thêm TanStack Query hay react-router; `useV6` hỏi lại mỗi 8 giây, cùng nhịp vỏ đang dùng.
- **Tệp đính kèm trong hộp Giao việc: hoãn.** Máy chủ chưa có đường tải tệp lên và kế hoạch 3 không sửa Python. Trang phiếu vẫn hiện tệp từ `/api/v5/phieu/{mã}/tep`.
- Hạn và ngân sách chỉ gửi được trong phần 6 dòng của CEO, vì `TaoPhieuRequest` không có hai trường này. Mở phần 6 dòng thì các ô điền sẵn giá trị đầu của hộp 6 dòng cũ, **trừ ngân sách: mặc định 0** (quyết của điều phối: điền sẵn 1.000.000 đ thì mọi việc giao CEO thành Làn Đỏ ngoài ý chủ). Ngân sách > 0 thì hiện nhãn `giao-viec-lan-do`. Phần mô tả ẩn đi, vì `SixLineGoalRequest` không có mô tả.
- Trang phiếu có thêm thẻ thứ tư "Trò chuyện" (luồng `issue:<mã>` đang có), vì nút "Giao Claude Desktop đăng qua Chrome" trả lời vào luồng này.
- Kéo thả theo luật của `PATCH /api/v6/phieu` (`kiem_doi_trang_thai` của kế hoạch 1), không theo `move_task_kanban_status`.
- Bỏ: nút duyệt trên từng thẻ của bảng 5 cột cũ, chấm chéo tay của chủ trên web. Duyệt nằm ở cột Thuộc tính và Hộp thư; chấm chéo do AI. Giữ nút "Quét phiếu kẹt quá 3 giờ".
- Sơ đồ tổ chức mới kiểu Paperclip là thẻ mặc định. Trang `WorkforcePage` cũ (sơ đồ có luồng giao việc, đoạn chat Desktop, bật/tắt vai, kho vai) giữ nguyên ở thẻ "Luồng giao việc".
- Tổng quan mới (4 ô số, 4 biểu đồ, phiếu gần đây) đặt trên `OverviewPage` cũ (bản tin 21:00, trò chuyện CEO).
- Lượt chạy lỗi hiện trong Hộp thư nhưng không cộng vào số chờ duyệt.
- Trang dự án chỉ hiện đường dẫn thư mục, chưa liệt kê tệp: chưa có đường API đọc thư mục. Dự án thuộc một mục tiêu được suy từ các phiếu của mục tiêu đó.
- Loại hoạt động mà kế hoạch 2 có thể thêm (ví dụ nộp kết quả) hiện dạng chung "<tác giả>: <loại>". Nên thêm tên loại vào hợp đồng.
- Thanh dưới điện thoại bỏ nút 2D/3D (vẫn có ở chân thanh bên, mở qua "Thêm") để có chỗ cho nút Giao việc.
- Nút `+` của NHÂN SỰ AI mở Sơ đồ tổ chức ở bảng bật/tắt vai cũ (`WorkforcePage`, thẻ "Danh bạ"), vì trang mới không làm lại phần bật/tắt vai.

---

### Task 1: Chỗ làm, bản Paperclip tham khảo, proxy cho `/api/v6`

**Files:**
- Modify: `pixel-office/server/src/vnOfficeBridge.ts`: thêm `'/api/v6/'` vào `PROXIED_PREFIXES` (~dòng 1090); thêm `'PATCH'` vào `method` của route `/api/*` (~dòng 1607)
- Test: `pixel-office/server/__tests__/vnOwnerHeaderProxy.test.ts`

**Interfaces:**
- Produces: qua cổng 3100 gọi được `GET`, `POST`, `PATCH` tới `/api/v6/*`. Tiêu đề `x-vanphong-chu` theo đúng luật `requestProvesOwner` cũ.

- [ ] **Step 1: Dựng chỗ làm** (không có test).
  ```
  git -C C:\Code\VanPhongAI-giao-viec worktree add -b giao-viec-paperclip-ui C:\Code\VanPhongAI-giao-viec-ui giao-viec-paperclip
  New-Item -ItemType Junction -Path C:\Code\VanPhongAI-giao-viec-ui\pixel-office\node_modules -Target C:\Code\VanPhongAI\pixel-office\node_modules
  ```
  - Làm tương tự cho `webview-ui\node_modules` và `server\node_modules`.
  - Bản Paperclip: nếu `C:\Users\Administrator\AppData\Local\Temp\claude\s\254976450244\scratchpad\paperclip-ref\repo` còn thì clone từ đó (không cần mạng), không thì từ `https://github.com/paperclipai/paperclip`. Đích là `C:\Code\tham-khao\paperclip-e77fbbee`. Rồi `git -C C:\Code\tham-khao\paperclip-e77fbbee checkout e77fbbee`.
  - Kiểm: `git -C C:\Code\tham-khao\paperclip-e77fbbee rev-parse HEAD` bắt đầu bằng `e77fbbee`, và `ui\src\components\NewIssueDialog.tsx` có mặt.

- [ ] **Step 2: Viết test hỏng.** Trong `setup()` ghi thêm `req.method` và thân nhận được.
  - `forwards PATCH /api/v6 with the owner header`: `PATCH /api/v6/phieu/261209-01`, bearer `TOKEN`, thân `{"trang_thai":"cancelled"}` → 200; bên trên nhận method `PATCH`, url `/api/v6/phieu/261209-01`, tiêu đề `[TOKEN]`, đúng thân.
  - `forwards GET /api/v6 reads`: `GET /api/v6/phieu?trang_thai=todo` kèm cookie `pa_session` → 200, url bên trên y nguyên.
  - `PATCH /api/v6 from bare loopback carries no owner header`: không mã, `remoteAddress: '127.0.0.1'` → bên trên nhận tiêu đề `undefined`.

- [ ] **Step 3: Chạy test, phải hỏng** (`Unknown API endpoint` hoặc 404 cho `PATCH`).
- [ ] **Step 4: Sửa hai chỗ trong `vnOfficeBridge.ts`.**
- [ ] **Step 5: Chạy lại cả tệp test, phải qua.** Ở `pixel-office` chạy `node esbuild.js`; `dist\cli.js` phải chứa cả `/api/v6/` lẫn `x-vanphong-chu`.
- [ ] **Step 6: Commit** `feat(proxy): chuyển /api/v6 và PATCH qua cổng 3100, giữ luật tiêu đề chủ`.

---

### Task 2: Lớp gọi API `/api/v6` và hook hỏi lại

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/api/phieuApi.ts`, `pixel-office/webview-ui/src/portal-v2/api/useV6.ts`
- Test: `pixel-office/webview-ui/test/portalV2PhieuApi.test.ts`

**Interfaces:**
- Produces, trong `phieuApi.ts` (khoá đúng `phieu_dto` của kế hoạch 1 và hợp đồng):

```ts
export type TrangThai = 'backlog' | 'todo' | 'in_progress' | 'in_review' | 'blocked' | 'done' | 'cancelled';
export type UuTien = 'critical' | 'high' | 'medium' | 'low';
export interface PhieuDto {
  ma: string; tieu_de: string; mo_ta: string;
  trang_thai: TrangThai; nhan_trang_thai: string; buoc_con: string | null; bi_tra_ve: boolean; trang_thai_goc: string;
  uu_tien: UuTien; nhan_uu_tien: string;
  nguoi_nhan: string; ten_nguoi_nhan: string; nguoi_cham: string; ten_nguoi_cham: string; nguoi_tao: string;
  du_an_id: number | null; muc_tieu_id: number | null; phieu_cha: string | null; chan_boi: string | null;
  loai_phieu: string; loai_viec: string | null; lan_do: boolean; decision_id: string | null;
  han: string; ngan_sach: number; diem_tu_cham: number | null; diem_cham_cheo: number | null; vong_cham: number;
  link_van_hanh: string | null; tao_luc: string | null; bat_dau_luc: string | null; xong_luc: string | null;
  cap_nhat_luc: string | null; so_binh_luan: number; so_viec_con: number; dang_chay: boolean;
}
export interface BinhLuan { id: number; ma_phieu: string; tac_gia_loai: 'chu' | 'vai' | 'he_thong'; tac_gia: string; noi_dung: string; nguon: string; tao_luc: string }
export interface HoatDong { id: number; ma_phieu: string; loai: string; tu: string | null; den: string | null; tac_gia: string; chi_tiet: string; tao_luc: string }
export interface DuAn { id: number; ten: string; mau: string; mo_ta: string; trang_thai: string; thu_muc: string; dac_biet: string; tao_luc: string; so_phieu?: number; so_xong?: number }
export interface MucTieu { id: number; ten: string; mo_ta: string; trang_thai: string; nguon_goal_title: string | null; tao_luc: string; so_phieu?: number; so_xong?: number }
export interface NgayThongKe { ngay: string; theo_trang_thai: Partial<Record<TrangThai, number>>; theo_uu_tien: Partial<Record<UuTien, number>>; luot_chay?: { thanh_cong: number; loi: number } }
export interface LuotChay {
  id: number; vai: string; ten_vai: string; ma_phieu: string | null;
  ly_do: 'giao_viec' | 'binh_luan_chu' | 'bi_tra_ve' | 'viec_con_xong' | 'het_bi_chan' | 'chay_ngay' | 'chu_go' | 'khac';
  nhan_ly_do: string; bat_dau_luc: string; ket_thuc_luc: string | null;
  ket_qua: 'dang_chay' | 'thanh_cong' | 'loi' | 'bi_ngat' | 'khong_co_viec';
  nhan_ket_qua: string; so_cong_cu: number; tom_tat: string; local_id: string | null;
}
export interface NhanSu {
  slug: string; ten: string; chuc_danh: string; phong: string; la_truong_phong: boolean; bao_cao_cho: string | null;
  trang_thai: 'dang_chay' | 'ranh' | 'tam_dung' | 'chua_co_doan_chat'; nhan_trang_thai: string;
  luot_chay_cuoi: LuotChay | null; so_phieu_dang_lam: number; so_phieu_cho_cham: number; local_id: string | null;
}
export interface NhanSuChiTiet { nhan_su: NhanSu; phieu_gan_day: PhieuDto[]; luot_chay: LuotChay[] }
export interface TongQuan { nhan_su_dang_bat: number; viec_dang_lam: number; chi_tieu_thang_vnd: number; cho_duyet: number; dang_chay: number }
export type KetQuaDoc<T> = { trang: 'co'; data: T } | { trang: 'chua_co' } | { trang: 'loi'; status: number };
export interface KetQuaGhi<T> { ok: boolean; status: number; data: T & { detail?: unknown } }
export interface SauDong { muc_tieu: string; han: string; ngan_sach_vnd: number; rang_buoc: string; xong_khi: string; can_toi_duyet: string }
export interface TaoPhieuBody { tieu_de: string; mo_ta: string; nguoi_nhan: string; uu_tien: UuTien; du_an_id: number | null; phieu_cha: string | null; trang_thai: 'todo' | 'backlog'; sau_dong?: SauDong }
export type KetQuaGiao = { ok: true; loai: 'phieu'; phieu: PhieuDto } | { ok: true; loai: 'muc_tieu'; ma_phieu: string[]; muc_tieu_id: number | null };
export type SuaPhieuBody = Partial<{ tieu_de: string; mo_ta: string; uu_tien: UuTien; nguoi_nhan: string; du_an_id: number | null; muc_tieu_id: number | null; trang_thai: TrangThai }>;
```

  - Hàm đọc (mọi hàm nhận thêm `fetchImpl` ở cuối), mỗi hàm bóc khoá bọc ngoài:
    - `layDanhSachPhieu(loc?: { nguoi_nhan?: string; du_an_id?: number; muc_tieu_id?: number }): Promise<KetQuaDoc<PhieuDto[]>>`
    - `layPhieu(ma): Promise<KetQuaDoc<{ phieu: PhieuDto; viec_con: PhieuDto[] }>>`
    - `layBinhLuan(ma)`, `layHoatDong(ma)`, `layDuAn()`, `layMotDuAn(id): KetQuaDoc<{ du_an: DuAn; phieu: PhieuDto[] }>`, `layMucTieu()`, `layThongKe(vai?)`
    - `layLuotChay(loc: { vai?: string; ma_phieu?: string; gioi_han?: number })`, `layNhanSu()`, `layMotNhanSu(slug): KetQuaDoc<NhanSuChiTiet>`, `layTongQuan()`
  - Hàm ghi, đều trả `Promise<KetQuaGhi<…>>`:
    - `taoPhieu(than: TaoPhieuBody)`: thân là `KetQuaGiao`.
    - `suaPhieu(ma, than: SuaPhieuBody)`: `PATCH`, thân là `{ ok, phieu }`.
    - `guiBinhLuan(ma, noiDung: string, moLai: boolean)`: thân là `{ ok, id, mo_lai, trang_thai }`.
    - `taoDuAn({ ten, mau?, mo_ta?, thu_muc? })`, `taoMucTieu({ ten, mo_ta? })`.
    - `tamDungNhanSu(slug, tamDung: boolean)`, `chayNgay(slug)`.
  - `patchJson<T>(url, payload, fetchImpl)`: cùng hình dạng `postJson`.
  - `loiGhi(status: number, detail: unknown, macDinh: string): string`:
    - 403: "Chỉ chủ mới làm được việc này. Mở lại trang bằng đường dẫn có mã của chủ."
    - 0: "Không kết nối được máy chủ."
    - `detail` là chuỗi: trả nguyên `detail`.
    - còn lại: `macDinh`.
  - `danhSach<T>(k: KetQuaDoc<T[]> | null): T[]`: trả `[]` khi `null`, `chua_co` hoặc `loi`.
- Produces, trong `useV6.ts`:
  - `useV6<T>(khoa: string | null, nap: (f: typeof fetch) => Promise<KetQuaDoc<T>>, chuKyMs = 8000): KetQuaDoc<T> | null`: `khoa` null thì không tải. Đổi `khoa` thì tải lại từ đầu.
  - `gopKetQua<T>(cu: KetQuaDoc<T> | null, moi: KetQuaDoc<T>): KetQuaDoc<T>`: `moi` là `loi` mà `cu` là `co` thì giữ `cu`.
  - `lamMoiV6(): void`, `dangKyLamMoi(cb: () => void): () => void`.

- [ ] **Step 1: Viết test hỏng** (fetch giả ghi lại `url`, `method`, thân):
  - `goi_dung_duong_v6`: gọi lần lượt các hàm đọc. Các url phải là:
    - `/api/v6/phieu`, `/api/v6/phieu?muc_tieu_id=3`
    - `/api/v6/phieu/261209-03a`, `/api/v6/phieu/261209-03a/binh-luan`, `/api/v6/phieu/261209-03a/hoat-dong`
    - `/api/v6/du-an`, `/api/v6/du-an/7`, `/api/v6/muc-tieu`, `/api/v6/thong-ke`, `/api/v6/thong-ke?vai=ceo`
    - `/api/v6/luot-chay?vai=content&ma_phieu=261209-01&gioi_han=20`, `/api/v6/luot-chay`
    - `/api/v6/nhan-su`, `/api/v6/nhan-su/content`, `/api/v6/tong-quan`

    Slug `'a b'` thành `a%20b`. `layPhieu` trả `{ trang: 'co', data: { phieu, viec_con } }`.
  - `doc_404_la_chua_co`: 404 → `{ trang: 'chua_co' }`; 500 → `{ trang: 'loi', status: 500 }`; fetch ném lỗi → `{ trang: 'loi', status: 0 }`.
  - `ghi_dung_phuong_thuc_va_nfc`:
    - `taoPhieu` với `tieu_de` NFD → `POST /api/v6/phieu`, `tieu_de` là NFC.
    - `suaPhieu('261209-01', { trang_thai: 'cancelled' })` → method `PATCH`, thân đúng `{ trang_thai: 'cancelled' }`.
    - `guiBinhLuan` → thân `{ noi_dung: <NFC>, mo_lai: true }`.
    - `tamDungNhanSu('content', true)` → `POST /api/v6/nhan-su/content/tam-dung`, thân `{ tam_dung: true }`.
    - `chayNgay('content')` → `POST /api/v6/nhan-su/content/chay-ngay`.
  - `loi_ghi`: 403, 0, `detail` chuỗi, `detail` không phải chuỗi → đúng bốn câu ở trên.
  - `gop_ket_qua_giu_du_lieu_cu`:
    - `gopKetQua({trang:'co',data:[1]}, {trang:'loi',status:500})` → `co` `[1]`;
    - `gopKetQua(null, loi)` → `loi`;
    - `gopKetQua(co, {trang:'chua_co'})` → `chua_co`.
  - `lam_moi_goi_nguoi_dang_ky`: `lamMoiV6()` gọi `cb` đúng một lần; sau khi huỷ đăng ký thì không gọi nữa.
- [ ] **Step 2: Chạy test, phải hỏng** (chưa có module).
- [ ] **Step 3: Viết hai tệp.**
  - `docV6` dùng `buildStandaloneAuthHeaders()` như `getJson`, nhưng giữ mã trạng thái.
  - Hàm ghi chuẩn hoá NFC mọi trường chữ.
  - `useV6`: `useEffect` gồm tải ngay, `setInterval` theo `chuKyMs`, và `dangKyLamMoi`; mỗi lần nhận kết quả thì qua `gopKetQua`.
- [ ] **Step 4: Chạy lại, phải qua.**
- [ ] **Step 5: Commit** `feat(web): lớp gọi API /api/v6 và hook hỏi lại`.

---

### Task 3: Trạng thái, ưu tiên, biểu tượng; kiểm ghi chú bản quyền

**Files:**
- Create: `src/portal-v2/features/phieu/trangThai.ts`
- Create: `src/portal-v2/components/phieu/StatusIcon.tsx`, nguồn `ui/src/components/StatusIcon.tsx` và `ui/src/components/StatusGlyph.tsx`
- Create: `src/portal-v2/components/phieu/PriorityIcon.tsx`, nguồn `ui/src/components/PriorityIcon.tsx`
- Test: `test/portalV2TrangThai.test.tsx`, `test/portalV2BanQuyen.test.ts`

(Từ task này, đường dẫn `src/…` và `test/…` tính từ `pixel-office/webview-ui/`.)

**Interfaces:**
- Consumes: `TrangThai`, `UuTien` (Task 2).
- Produces, trong `trangThai.ts`:
  - `NHAN_TRANG_THAI: Record<TrangThai, string>`, `NHAN_UU_TIEN: Record<UuTien, string>`
  - `THU_TU_NHOM: TrangThai[]` = `['in_progress', 'in_review', 'blocked', 'todo', 'backlog', 'done', 'cancelled']`: thứ tự nhóm của danh sách.
  - `COT_BANG: TrangThai[]` = `['backlog', 'todo', 'in_progress', 'in_review', 'blocked', 'done', 'cancelled']`: thứ tự cột của bảng.
  - `THU_TU_UU_TIEN: UuTien[]` = `['critical', 'high', 'medium', 'low']`
  - `trangThaiTuGoc(goc: string): TrangThai`: bản TS của `trang_thai_hien_thi` ở kế hoạch 1, bỏ phần bước con.
  - `nhanGocChiTiet(goc: string): string`:
    - `review`, `peer_reviewed` → "Đang chấm chéo"
    - `awaiting_ceo` → "Chờ anh/chị duyệt"
    - `awaiting_ops` → "Chờ dán link"
    - `needs_revision` → "Bị trả về"
    - còn lại: `NHAN_TRANG_THAI[trangThaiTuGoc(goc)]`
  - `CAU_KHONG_KEO_TAY` = `"Bước này do nhân sự và người chấm làm, không kéo tay được."` (đúng câu của máy chủ)
  - `buocChu(tu: TrangThai, den: TrangThai): 'giu_nguyen' | 'duoc' | 'khong_duoc'`: đúng bảng `kiem_doi_trang_thai`:
    - `backlog→todo`, `todo→backlog` được;
    - mọi trạng thái trừ `done`, `cancelled` sang `cancelled` được;
    - `done`/`cancelled` → `todo` được;
    - cùng trạng thái là `giu_nguyen`;
    - còn lại không được.
  - `dichChuChon(tu: TrangThai): TrangThai[]`: các `den` được, theo thứ tự `COT_BANG`.
- Produces, các thành phần:
  - `StatusIcon({ trangThai: TrangThai; size?: 'sm' | 'md' | 'lg'; hienChu?: boolean; onChange?: (t: TrangThai) => void; choPhep?: readonly TrangThai[] })`. Có `onChange` thì thành nút mở popover chỉ liệt kê `choPhep`. `aria-label` là "Đổi trạng thái (hiện tại: <nhãn>)".
  - `PriorityIcon({ uuTien: UuTien; hienChu?: boolean; onChange?: (u: UuTien) => void })`
- Produces, `test/portalV2BanQuyen.test.ts`:
  - `TEP_CHUYEN_THE: Record<string, string[]>`: đường dẫn trong `src/portal-v2` → các đường gốc `ui/src/…`.
  - Kiểm hai chiều: tệp có trong danh sách phải mở đầu đúng các dòng mẫu; tệp nào trong `src/portal-v2` chứa chữ `Chuyển thể từ paperclipai/paperclip` thì phải có trong danh sách.

- [ ] **Step 1: Viết test hỏng.**
  - `nhan_dung_bo`: hai bảng nhãn bằng đúng bộ ở Global Constraints.
  - `trang_thai_tu_goc`:
    - `not_started`, `pending` → `todo`; `backlog` → `backlog`; `needs_revision` → `in_progress`;
    - `review`, `peer_reviewed`, `awaiting_ceo`, `awaiting_ops` → `in_review`;
    - `blocked`, `done`, `cancelled` giữ nguyên; `'la-lung'` → `in_progress`.
  - `buoc_chu`:
    - được: `backlog→todo`, `todo→backlog`, `in_progress→cancelled`, `done→todo`, `cancelled→todo`;
    - không được: `in_progress→done`, `done→cancelled`, `in_review→in_progress`;
    - `todo→todo` là `giu_nguyen`.
  - `dich_chu_chon`: `dichChuChon('todo')` = `['backlog', 'cancelled']`; `dichChuChon('done')` = `['todo']`.
  - `bieu_tuong_tieng_viet`: `<StatusIcon trangThai="in_review" hienChu />` chứa "Chờ xem lại"; `<PriorityIcon uuTien="critical" hienChu />` chứa "Khẩn". HTML của cả hai không chứa `In review`, `Critical`, `Change`.
  - `portalV2BanQuyen.test.ts`: danh sách ban đầu gồm hai tệp biểu tượng.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `trangThai.ts` và hai biểu tượng.**
  - Hình theo `StatusGlyph`: `backlog` CircleDashed, `todo` Circle, `in_progress` vòng hở có quay, `in_review` CircleDot, `blocked` CircleMinus, `done` CircleCheck, `cancelled` Ban.
  - Màu bằng lớp Tailwind thay cho biến `--status-task-*` của họ.
  - Popover dùng `@v2/components/ui/popover.js`.
- [ ] **Step 4: Chạy lại, phải qua.**
- [ ] **Step 5: Commit** `feat(web): trạng thái, ưu tiên và biểu tượng kiểu Paperclip`.

---

### Task 4: Hộp Giao việc mới và phím `C`

**Files:**
- Create: `src/portal-v2/features/giao-viec/mauMucTieu.ts`. Chuyển nguyên `GOAL_TEMPLATES`, `DEADLINE_CHIPS`, `BUDGET_CHIPS` từ `TasksPage.tsx` sang; thêm `SAU_DONG_BAN_DAU` là đúng giá trị đầu của hộp 6 dòng cũ:
  - `han` "3 ngày", `nganSach` "0";
  - `rangBuoc` "Đúng sự thật bảng giá công ty, không dùng từ sáo rỗng";
  - `xongKhi` "Đạt từ 8/10 điểm chấm chéo và có link nghiệm thu thật";
  - `canDuyet` "Bài chốt cuối và ngân sách chạy thử".
- Create: `src/portal-v2/features/giao-viec/giaoViec.ts` (luật thuần)
- Create: `src/portal-v2/features/giao-viec/GiaoViecDialog.tsx`, nguồn `ui/src/components/NewIssueDialog.tsx`. Viết lại, chỉ theo bố cục: tiêu đề lớn, mô tả, hàng chip thuộc tính, nút Giao.
- Create: `src/portal-v2/lib/phimTat.ts`, nguồn `ui/src/lib/keyboardShortcuts.ts`
- Create: `src/portal-v2/hooks/usePhimTat.ts`, nguồn `ui/src/hooks/useKeyboardShortcuts.ts`. Chỉ giữ phím `C`.
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - state `giaoViec: MauGiaoViec | null`, gắn `ctx.onNewIssue`;
  - nút đầu thanh bên mở hộp (thay cho chuyển trang);
  - tải `layNhanSu`, `layDuAn` bằng `useV6` và đưa vào `ctx.nhanSu`, `ctx.duAn`;
  - đặt `<GiaoViecDialog>` trong vỏ quản trị;
  - giao xong thì hiện dải `giao-viec-thong-bao` (các dòng của `cauSauKhiGiao` và nút "Mở phiếu <mã>"), chỗ dải `crm-ceo-channel-banner`.
- Modify: `src/portal-v2/features/tasks/TasksPage.tsx`: xoá hộp 6 dòng cùng state của nó. Nút đầu trang thành "Giao việc mới" (`tasks-new-issue`), gọi `ctx.onNewIssue?.()`.
- Modify: `src/portal-v2/features/goals/GoalsPage.tsx`: nút "Giao mục tiêu 6 dòng" gọi `ctx.onNewIssue?.({ nguoiNhan: 'ceo', moSauDong: true })`.
- Test: `test/portalV2GiaoViec.test.tsx`; sửa `test/portalV2AppAndModules.test.tsx`: đổi kỳ vọng "Giao mục tiêu 6 dòng" của `TasksPage` thành "Giao việc mới".

**Interfaces:**
- Consumes: Task 2 (`taoPhieu`, `TaoPhieuBody`, `KetQuaGiao`, `DuAn`, `NhanSu`, `loiGhi`, `lamMoiV6`, `useV6`, `danhSach`); Task 3 (`NHAN_UU_TIEN`, `PriorityIcon`).
- Produces, thêm vào `PortalV2Context` (đều không bắt buộc): `onNewIssue?: (mau?: MauGiaoViec) => void`, `nhanSu?: readonly NhanSu[]`, `duAn?: readonly DuAn[]`.
- Produces, trong `giaoViec.ts`:
  - `interface MauGiaoViec { nguoiNhan?: string; phieuCha?: string | null; duAnId?: number | null; moSauDong?: boolean }`
  - `KHOA_NGUOI_NHAN = 'vn_v2_giao_viec_nguoi_nhan'`, `KHOA_DU_AN = 'vn_v2_giao_viec_du_an'`
  - `interface FormGiaoViec { tieuDe: string; moTa: string; nguoiNhan: string; uuTien: UuTien; duAnId: number | null; phieuCha: string | null; trangThai: 'todo' | 'backlog'; sauDongMo: boolean; sauDong: { han: string; nganSach: string; rangBuoc: string; xongKhi: string; canDuyet: string } }`
  - `nguoiNhanMacDinh(roster: readonly RosterRoleItem[], daLuu: string | null, mau?: string): string`: lấy vai đang bật đầu tiên trong thứ tự `mau`, `daLuu`, `'ceo'`, rồi vai bật đầu tiên trong danh sách; không có thì `''`.
  - `duAnMacDinh(duAn: readonly DuAn[], daLuu: string | null, mau?: number | null): number | null`:
    - `mau` khác `undefined` thì dùng `mau`, nếu có trong danh sách (`null` vẫn là `null`);
    - không thì `daLuu`, nếu là dự án đang có và không phải `dac_biet === 'khoi_tao'`;
    - còn lại `null`.
  - `formBanDau(roster, duAn, storage: Pick<Storage, 'getItem'> | null, mau?: MauGiaoViec): FormGiaoViec`
  - `loiForm(f: FormGiaoViec): string | null`:
    - tiêu đề rỗng sau khi bỏ khoảng trắng: "Cần tiêu đề";
    - dài hơn 200 ký tự: "Tiêu đề tối đa 200 ký tự";
    - phần 6 dòng đang dùng mà ngân sách không phải số nguyên ≥ 0: "Ngân sách phải là số không âm".
  - `thanGiao(f: FormGiaoViec): TaoPhieuBody`: có `sau_dong` chỉ khi `nguoiNhan === 'ceo' && sauDongMo`. Khi đó `muc_tieu = tieuDe`, `mo_ta = ''`, `ngan_sach_vnd = Number(nganSach)`.
  - `cauSauKhiGiao(kq: KetQuaGiao, f: FormGiaoViec, nhanSu?: NhanSu | null): string[]`:
    - dòng đầu: "Đã giao <mã>"; loại `muc_tieu` thì "Đã giao <mã>, <mã>"; danh sách rỗng thì "Đã giao mục tiêu cho CEO";
    - `trangThai === 'backlog'`: thêm "Chờ xếp: chưa đánh thức ai.";
    - nhân sự `tam_dung`: thêm "<tên> đang tạm dừng: việc bắt đầu khi bỏ tạm dừng.";
    - nhân sự `chua_co_doan_chat`: thêm "Chưa ai nhận: <tên> chưa có đoạn chat đang mở."
- Produces, trong `GiaoViecDialog.tsx`:
  - `GiaoViecForm(props: { form; onChange: (f: FormGiaoViec) => void; roster; duAn; dangGui: boolean; loi: string | null; onGiao: () => void; onHuy: () => void })` có `data-testid`:
    - ô nhập: `giao-viec-tieu-de`, `giao-viec-mo-ta`, `giao-viec-nguoi-nhan`, `giao-viec-uu-tien`, `giao-viec-du-an`, `giao-viec-trang-thai`;
    - phần 6 dòng: `giao-viec-sau-dong-toggle` (chỉ khi người nhận là CEO), `giao-viec-han`, `giao-viec-ngan-sach`, `giao-viec-rang-buoc`, `giao-viec-xong-khi`, `giao-viec-can-duyet`;
    - `giao-viec-lan-do` khi ngân sách > 0;
    - nút `giao-viec-gui` chữ "Giao", `disabled` khi `dangGui`.

    Ctrl/⌘+Enter trong form cũng là Giao.
  - `GiaoViecDialog({ mau: MauGiaoViec | null; roster; duAn; nhanSu; renderInlineForSsr?; onClose: () => void; onDaGiao: (dong: string[], ma: string | null) => void })`. Giao thành công thì:
    - ghi `KHOA_NGUOI_NHAN`, `KHOA_DU_AN`;
    - gọi `lamMoiV6()`;
    - gọi `onDaGiao`, rồi đóng hộp.

    Lỗi thì hiện `loiGhi(status, detail, 'Không giao được, thử lại.')` trong hộp.
- Produces, trong `lib/phimTat.ts` và `hooks/usePhimTat.ts`:
  - `lamPhimGiaoViec(e: { key: string; metaKey: boolean; ctrlKey: boolean; altKey: boolean; dangGo: boolean; coHopThoai: boolean }): boolean`
  - `dangGoChu(target: EventTarget | null): boolean`: ô `input`, `textarea`, `select` hoặc `contenteditable`.
  - `coHopThoaiMo(root?: ParentNode): boolean`: có `[role="dialog"]` hoặc `[role="alertdialog"]`.
  - `phimTatBat(section: CrmSectionId, viewLayout: CrmViewLayout): boolean`: đúng khi `section !== 'chu' && viewLayout !== 'spatial'`.
  - `usePhimTat({ bat: boolean; onGiaoViec: () => void }): void`

- [ ] **Step 1: Viết test hỏng** (`test/portalV2GiaoViec.test.tsx`):
  - `nguoi_nhan_mac_dinh`: roster gồm `ceo` bật, `content` bật, `video` tắt.
    - `daLuu 'content'` → `'content'`; `daLuu 'video'` → `'ceo'`;
    - `mau 'content'` thắng `daLuu 'ceo'`;
    - roster không có `ceo`, `daLuu null` → `'content'`.
  - `du_an_mac_dinh`: danh sách `[{id:1, dac_biet:'khoi_tao'}, {id:2}]`.
    - `daLuu '2'` → 2; `'9'` → `null`; `'1'` → `null`; `'x'` → `null`;
    - `mau null` cùng `daLuu '2'` → `null`.
  - `than_giao_thuong`: tiêu đề NFD "Viết 3 bài", người nhận `content`, Chờ xếp, dự án 2 → đúng `{ tieu_de: <NFC>, mo_ta, nguoi_nhan: 'content', uu_tien: 'medium', du_an_id: 2, phieu_cha: null, trang_thai: 'backlog' }`, không có khoá `sau_dong`.
  - `than_giao_ceo_sau_dong`:
    - CEO, `sauDongMo`, ngân sách "500000" → `sau_dong.ngan_sach_vnd === 500000` và `sau_dong.muc_tieu === tieu_de`;
    - `sauDongMo` tắt thì không có `sau_dong`;
    - người nhận `content` dù `sauDongMo` vẫn không có `sau_dong`.
  - `loi_form`: ba câu lỗi ở trên; ngân sách "-1" và "abc" đều lỗi; form hợp lệ → `null`.
  - `cau_sau_khi_giao`:
    - loại `phieu` → `['Đã giao 261209-04']`;
    - Chờ xếp có dòng "Chờ xếp: chưa đánh thức ai.";
    - `tam_dung` có "đang tạm dừng";
    - `chua_co_doan_chat` có đúng "Chưa ai nhận: Biên tập chưa có đoạn chat đang mở.";
    - loại `muc_tieu` với `['a','b']` → dòng đầu "Đã giao a, b".
  - `phim_c_chi_khi_duoc_phep`:
    - `'c'` và `'C'` → `true`;
    - có `ctrlKey`, `metaKey` hoặc `altKey` → `false`;
    - `dangGo` → `false`; `coHopThoai` → `false`; `'x'` → `false`;
    - `phimTatBat('chu', 'crm')` và `phimTatBat('tasks', 'spatial')` → `false`; `phimTatBat('tasks', 'crm_pip')` → `true`.
  - `form_ve_dung_o`:
    - CEO, `sauDongMo`: có đủ testid ở trên, ba nhãn `GOAL_TEMPLATES`, chữ "Cần làm", "Chờ xếp", nút "Giao", không có `giao-viec-lan-do` khi ngân sách "0"; nhập ngân sách "1000000" thì có `giao-viec-lan-do`; không có `giao-viec-mo-ta`.
    - Người nhận `content`: không có `giao-viec-sau-dong-toggle`, có `giao-viec-mo-ta`.
    - `dangGui` thì nút `giao-viec-gui` có `disabled`.
  - `hop_tat_khong_ve_gi`: `<GiaoViecDialog mau={null} renderInlineForSsr …/>` ra chuỗi rỗng.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp và nối vỏ.**
  - Chọn người nhận và dự án bằng `@v2/components/ui/select.js`. Danh sách dự án bỏ dự án `khoi_tao`, có mục "Không thuộc dự án".
  - Hộp dùng `Credenza` như `RoleToggleConfirm`.
  - `usePhimTat` nghe `keydown` trên `document`. Khi `lamPhimGiaoViec` đúng thì `preventDefault()` và mở hộp với `{}`.
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2AppAndModules.test.tsx`, `test/portalV2ThreeColumn.test.tsx`, `test/portalV2ChuHome.test.tsx`.
- [ ] **Step 5: Thêm vào `TEP_CHUYEN_THE`** ba tệp có nguồn Paperclip; chạy `test/portalV2BanQuyen.test.ts`.
- [ ] **Step 6: Commit** `feat(web): hộp Giao việc mới, phím C, bỏ hộp 6 dòng riêng`.

---

### Task 5: Danh sách phiếu

**Files:**
- Create: `src/portal-v2/features/phieu/locPhieu.ts` (luật thuần)
- Create: `src/portal-v2/components/phieu/IssueRow.tsx`, nguồn `ui/src/components/IssueRow.tsx`
- Create: `src/portal-v2/features/issues/IssuesPage.tsx`, nguồn `ui/src/components/IssuesList.tsx` (viết lại theo bố cục). Có `IssuesPage` (trình bày) và `IssuesPageLive({ ctx })`.
- Modify: `src/portal-v2/PortalV2App.tsx`: trang `issues` vẽ `IssuesPageLive`.
- Delete: `src/portal-v2/features/tasks/TasksPage.tsx`, `src/portal-v2/features/tasks/taskClickMode.ts`
- Test: `test/portalV2DanhSachPhieu.test.tsx`. Sửa các test cũ đang vẽ `TasksPage`:
  - `test/portalV2AppAndModules.test.tsx`: phần Phiếu việc vẽ `IssuesPage` với danh sách phiếu giả, kỳ vọng mã phiếu và "Giao việc mới".
  - `test/portalV2Chat.test.tsx`: bỏ hai test `TasksPage still lists…` và `taskClickMode picks…`.
  - `test/portalV2MotChoDuyet.test.tsx`:
    - test "trang Cần duyệt và Kanban…" vẽ `IssuesPage` thay `TasksPage` (truyền `soBaiChoDuyet={2}`), vẫn kỳ vọng câu `CAU` và "Mở Tuần này";
    - hai test nút trên thẻ (`kanban-action-approve-…`, `kanban-action-revise-…`) đổi thành: với `coBai = phieuCoBai(lo)`, dòng `CT-07` có `issue-row-tuan-nay-CT-07`, dòng `CT-08` không có;
    - test `classifyKanbanDropIntent` giữ tới Task 6.

**Interfaces:**
- Consumes: Task 2 (`PhieuDto`, `layDanhSachPhieu`, `useV6`, `danhSach`); Task 3 (`StatusIcon`, `PriorityIcon`, `THU_TU_NHOM`, `THU_TU_UU_TIEN`, `NHAN_*`); Task 4 (`ctx.onNewIssue`, `ctx.duAn`); `usePhieuCoBai`, `useChoDuyet`, `moTuanNay`, `KhoiBaiChoDuyet` của `features/chu` (chỉ nhập).
- Produces, trong `locPhieu.ts`:
  - `type Gom = 'trang_thai' | 'uu_tien' | 'nguoi_nhan' | 'du_an' | 'khong'`
  - `type SapXep = 'cap_nhat' | 'tao_luc' | 'uu_tien' | 'ma'`
  - `interface CheDoXem { cheDo: 'danh_sach' | 'bang'; gom: Gom; sapXep: SapXep; loc: { trangThai: TrangThai[]; uuTien: UuTien[]; nguoiNhan: string[]; duAn: (number | 'khong')[] }; tim: string; thuGon: string[] }`
  - `XEM_MAC_DINH`: danh sách, gom theo trạng thái, sắp theo cập nhật, không lọc, `thuGon: ['done', 'cancelled']`.
  - `KHOA_XEM = 'vn_v2_phieu_xem'`
  - `docCheDoXem(storage: Pick<Storage, 'getItem'> | null): CheDoXem`: JSON hỏng thì trả `XEM_MAC_DINH`, thiếu khoá thì lấy mặc định. `ghiCheDoXem(storage, x): void`.
  - `boDau(s: string): string`: NFD, bỏ dấu, `đ` → `d`, chữ thường.
  - `locPhieu(ds: readonly PhieuDto[], x: CheDoXem): PhieuDto[]`: các chiều lọc nối bằng VÀ, trong một chiều là HOẶC. `tim` so `boDau(ma + ' ' + tieu_de)` với `boDau(tim)`.
  - `sapXepPhieu(ds, s: SapXep): PhieuDto[]`:
    - `cap_nhat`, `tao_luc`: mới trước, giá trị `null` xếp cuối;
    - `uu_tien`: theo `THU_TU_UU_TIEN`, bằng nhau thì theo `cap_nhat`;
    - `ma`: tăng dần.
  - `interface NhomPhieu { khoa: string; nhan: string; phieu: PhieuDto[] }`
  - `gomPhieu(ds, gom: Gom, tenDuAn: (id: number) => string): NhomPhieu[]`:
    - theo trạng thái thì theo `THU_TU_NHOM`; theo ưu tiên thì theo `THU_TU_UU_TIEN`; chỉ giữ nhóm có phiếu;
    - theo người nhận: xếp theo `ten_nguoi_nhan`;
    - theo dự án: xếp theo tên, nhóm "Không thuộc dự án" (khoá `khong`) đứng cuối;
    - không gom: một nhóm `tat_ca`, nhãn "Tất cả".
  - `ngayNgan(iso: string | null): string`: `dd/MM` giờ Việt Nam (`timeZone: 'Asia/Ho_Chi_Minh'`), `null` thì `''`.
  - `ngayGioVn(iso: string | null): string`: `dd/MM/yyyy HH:mm` giờ Việt Nam, `null` thì "Chưa có".
- Produces, các thành phần:
  - `IssueRow({ phieu: PhieuDto; tenDuAn?: string; coBai?: boolean; onOpen: (ma: string) => void })`, mỗi dòng `issue-row-<mã>`, gồm:
    - biểu tượng trạng thái, mã (chữ đơn cách), tiêu đề;
    - dòng phụ: `buoc_con`, hoặc "Bị trả về" khi `bi_tra_ve`;
    - biểu tượng ưu tiên, `ten_nguoi_nhan`, ngày `ngayNgan(cap_nhat_luc)`;
    - nhãn "Đang chạy" (`issue-row-live-<mã>`) khi `dang_chay`;
    - chip "Có bài đăng" (`issue-row-tuan-nay-<mã>`) khi `coBai`.
  - `IssuesPage(props: { phieu: readonly PhieuDto[]; trang: 'dang_tai' | 'co' | 'chua_co' | 'loi'; duAn: readonly DuAn[]; coBai: ReadonlyMap<string, string>; soBaiChoDuyet: number; xemBanDau?: CheDoXem; onOpenIssue; onNewIssue: () => void; onMoTuanNay: () => void })`. Gồm:
    - thanh công cụ: tìm, Lọc, Sắp xếp, Gom (nút dạng popover);
    - nút "Giao việc mới" (`issues-new-issue`) và "Quét phiếu kẹt quá 3 giờ" (`issues-quet-ket`, gọi `POST /api/v4/tasks/scan-3h`);
    - khối `KhoiBaiChoDuyet` khi `soBaiChoDuyet > 0`;
    - mỗi nhóm có đầu nhóm `issue-group-<khoá>` kèm số phiếu; bấm đầu nhóm để thu gọn hoặc mở.

    Cách xem ghi vào `localStorage` khi đổi.

- [ ] **Step 1: Viết test hỏng** (`test/portalV2DanhSachPhieu.test.tsx`), với 5 phiếu giả đủ khoá `PhieuDto`:
  - `loc_nhieu_chieu`: lọc trạng thái `['todo', 'in_review']` và người nhận `['content']` → đúng các mã mong đợi; thêm `duAn: ['khong']` thì chỉ còn phiếu `du_an_id === null`.
  - `tim_khong_dau`: "viet bai tet" và "Tết" dạng NFD đều ra phiếu "Viết bài Tết"; "261209-0" ra phiếu theo mã.
  - `sap_xep`:
    - `uu_tien`: `critical` trước, hai phiếu `high` theo `cap_nhat_luc` mới trước;
    - `cap_nhat`: phiếu `cap_nhat_luc: null` đứng cuối.
  - `gom`:
    - theo trạng thái: các khoá nhóm theo đúng thứ tự `THU_TU_NHOM` (chỉ nhóm có phiếu), nhãn "Đang làm", "Chờ xem lại";
    - theo dự án: nhóm "Không thuộc dự án" đứng cuối.
  - `doc_che_do_xem`: chuỗi `'{hỏng'` → `XEM_MAC_DINH`; ghi rồi đọc lại ra đúng giá trị; JSON thiếu `thuGon` → có `['done', 'cancelled']`.
  - `trang_ve_dung`, `IssuesPage` với `trang 'co'`:
    - có `issue-group-in_progress` kèm số; `issue-row-<mã>` cho phiếu đang làm;
    - nhóm `done` chỉ có đầu nhóm, không có dòng (đang thu gọn);
    - có `issue-row-live-<mã>` cho phiếu `dang_chay`; có chữ "Chờ anh/chị duyệt" và "Bị trả về";
    - có `issues-new-issue`; có câu khối bài khi `soBaiChoDuyet = 2`.
  - `trang_rong_va_loi`:
    - `'chua_co'` hoặc danh sách rỗng → "Chưa có phiếu nào. Bấm Giao việc mới để bắt đầu.";
    - `'loi'` → "Không tải được danh sách phiếu.";
    - `'dang_tai'` → "Đang tải…".
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp, nối vỏ, xoá `TasksPage` và `taskClickMode`.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm ba tệp test cũ đã sửa và `test/portalV2ThreeColumn.test.tsx`.
- [ ] **Step 5: Thêm `IssueRow.tsx`, `IssuesPage.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): danh sách phiếu kiểu Paperclip (lọc, sắp xếp, gom), bỏ trang phiếu cũ`.

---

### Task 6: Bảng kéo thả

**Files:**
- Create: `src/portal-v2/features/phieu/keoTha.ts` (luật thuần)
- Create: `src/portal-v2/components/phieu/BangKeoTha.tsx`, nguồn `ui/src/components/KanbanBoard.tsx` (`@dnd-kit` như bản gốc)
- Modify: `src/portal-v2/features/issues/IssuesPage.tsx`:
  - nút chuyển chế độ `issues-view-list` / `issues-view-board`, ghi vào `CheDoXem.cheDo`;
  - ở chế độ bảng thì vẽ `BangKeoTha`, áp bộ lọc và tìm nhưng không gom.
- Delete: `src/portal-v2/components/kanban/KanbanBoard.tsx`
- Test: `test/portalV2BangPhieu.test.tsx`. Sửa test cũ:
  - `test/portalV2CoreComponents.test.tsx`: bỏ hai đoạn vẽ `KanbanBoard`.
  - `test/portalV2DualOrgAndContainers.test.tsx`: bỏ phần `kanban-column-jump-bar`, giữ phần Tổng quan và Wiki của test đó.
  - `test/portalV2MotChoDuyet.test.tsx`: bỏ các dòng `classifyKanbanDropIntent`.

**Interfaces:**
- Consumes: Task 2 (`suaPhieu`, `loiGhi`, `lamMoiV6`); Task 3 (`buocChu`, `COT_BANG`, `CAU_KHONG_KEO_TAY`, `NHAN_TRANG_THAI`, `StatusIcon`, `PriorityIcon`); Task 5 (`CheDoXem`, `locPhieu`, `IssuesPage`). Thẻ trên bảng là thành phần riêng trong `BangKeoTha.tsx`, không dùng `IssueRow`.
- Produces:
  - `type KetQuaTha = { loai: 'bo_qua' } | { loai: 'gui'; than: { trang_thai: TrangThai } } | { loai: 'bat_ve'; cau: string }`
  - `ketQuaTha(phieu: PhieuDto, den: TrangThai): KetQuaTha`: `buocChu` là `giu_nguyen` thì bỏ qua; `duoc` thì gửi; `khong_duoc` thì bật về kèm `CAU_KHONG_KEO_TAY`.
  - `apGhiDe(ds: readonly PhieuDto[], ghiDe: Readonly<Record<string, TrangThai>>): PhieuDto[]`: đổi `trang_thai` và `nhan_trang_thai` của các mã có trong `ghiDe`.
  - `BangKeoTha(props: { phieu: readonly PhieuDto[]; coBai?: ReadonlyMap<string, string>; thongBao: string | null; onTha: (ma: string, den: TrangThai) => void; onOpen: (ma: string) => void })`:
    - 7 cột `kanban-col-<trạng thái>` theo `COT_BANG`, đầu cột có nhãn tiếng Việt và số phiếu;
    - thẻ `kanban-card-<mã>` (mã, tiêu đề, ưu tiên, người nhận, "Đang chạy");
    - dải `kanban-thong-bao` khi `thongBao` khác `null`.
- Cách xử lý một lần thả trong `IssuesPage`:
  - `bat_ve`: đặt `thongBao` là câu đó.
  - `gui`: đặt ghi đè tạm rồi gọi `suaPhieu`.
    - Lỗi: bỏ ghi đè, `thongBao = loiGhi(status, detail, CAU_KHONG_KEO_TAY)`.
    - Thành công: `lamMoiV6()`. Ghi đè được xoá khi danh sách mới về.

- [ ] **Step 1: Viết test hỏng:**
  - `tha_hop_le_gui_patch`: `todo→backlog` → `{ loai: 'gui', than: { trang_thai: 'backlog' } }`; `in_progress→cancelled` gửi; `done→todo` gửi.
  - `tha_sai_bat_ve`: `in_progress→done` và `in_review→in_progress` → `{ loai: 'bat_ve', cau: CAU_KHONG_KEO_TAY }`.
  - `tha_cung_cot_bo_qua`.
  - `ap_ghi_de`: thẻ chuyển sang cột mới, kèm nhãn mới; ghi đè rỗng thì danh sách y nguyên.
  - `may_chu_tu_choi_bat_ve`: `loiGhi(409, CAU_KHONG_KEO_TAY, …)` trả đúng câu; `loiGhi(403, …)` trả câu chủ của Task 2. Đây là hai câu dải thông báo hiện khi bật về.
  - `bang_ve_dung`:
    - 7 `kanban-col-*` đúng thứ tự `COT_BANG`, có "Chờ xếp" và "Huỷ";
    - có `kanban-card-<mã>`; có dải `kanban-thong-bao` khi truyền câu;
    - không có chữ `Backlog`, `Todo`, `Done`.
  - `trang_che_do_bang`: `IssuesPage` với `xemBanDau.cheDo = 'bang'` có `kanban-col-todo`, không có `issue-group-`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `keoTha.ts`, `BangKeoTha.tsx`, nối vào `IssuesPage`, xoá `KanbanBoard.tsx`.** Thẻ thả vào cột không cho phép thì không đổi chỗ trong state nào, nên tự về cột cũ.
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm ba tệp test cũ đã sửa.
- [ ] **Step 5: Thêm `BangKeoTha.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): bảng kéo thả phiếu, bước không cho phép thì bật về kèm lời giải thích`.

---

### Task 7: Trang một phiếu: mô tả, lượt chạy, Bình luận / Việc con / Hoạt động

**Files:**
- Create: `src/portal-v2/features/issues/usePhieu.ts`
- Create: `src/portal-v2/features/issues/hoatDong.ts`, `src/portal-v2/features/issues/binhLuan.ts` (luật thuần)
- Create: `src/portal-v2/features/issues/BinhLuanTab.tsx`, nguồn `ui/src/components/CommentThread.tsx`
- Rewrite: `src/portal-v2/features/issues/IssueDetailView.tsx`, nguồn `ui/src/pages/IssueDetail.tsx` (chỉ phần đầu trang, thẻ và luồng bình luận). Giữ tên `IssueDetailView` và các `data-testid` `issue-detail`, `issue-status-chip`, `issue-doc`. Thêm `IssueDetailLive`.
- Delete: `src/portal-v2/features/issues/issueTimeline.ts`
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - gọi `usePhieu(issueCode)` một lần trong vỏ, đưa kết quả cho cả cột giữa và (ở Task 8) cột Thuộc tính;
  - xem phiếu thì vẽ `IssueDetailLive`;
  - nút "Thêm việc con" gọi `onNewIssue({ phieuCha: ma })`.
- Test: `test/portalV2TrangPhieu.test.tsx`. Sửa `test/portalV2Chat.test.tsx`: hai test `IssueDetailView renders …` viết lại theo props mới. Các dòng `issue-timeline-*` thay bằng kiểm `dongHoatDong`.

**Interfaces:**
- Consumes: Task 2 (`layPhieu`, `layBinhLuan`, `layHoatDong`, `layLuotChay`, `guiBinhLuan`, `useV6`, `lamMoiV6`, `loiGhi`); Task 3 (`StatusIcon`, `nhanGocChiTiet`); Task 4 (`ctx.onNewIssue`, `ctx.nhanSu`); Task 5 (`IssueRow`, `ngayGioVn`); `IssueMeta`, `useIssueMeta`, `ChatThreadView`, `issueThreadKey`, `TaskFilesPanel`, `fetchTaskFiles`, `ExecutiveMarkdownReader` đang có.
- Produces:
  - `usePhieu(ma: string | null): { phieu: PhieuDto | null; viecCon: PhieuDto[]; trang: 'dang_tai' | 'co' | 'chua_co' | 'loi' }`
  - `interface DongHoatDong { khoa: string; luc: string; chu: string }`
  - `dongHoatDong(hd: readonly HoatDong[], issue: IssueMeta | null, luot: readonly LuotChay[], tenVai: (slug: string) => string): DongHoatDong[]`, sắp theo `luc` tăng dần. Tác giả `'chu'` là "Chủ", `''` là "Hệ thống", còn lại `tenVai(slug)`. Từng loại dòng:
    - `tao`: "<tác giả> tạo phiếu"
    - `doi_trang_thai`: "<tác giả> đổi trạng thái: <nhanGocChiTiet(tu)> → <nhanGocChiTiet(den)>"
    - `giao_lai`: "<tác giả> giao lại: <tên tu> → <tên den>"
    - `mo_lai`: "<tác giả> mở lại phiếu", có `decision_id` trong `chi_tiet` (JSON) thì thêm " (tách mã quyết định <id>)"
    - loại khác: "<tác giả>: <loai, `_` thành khoảng trắng>", có `chi_tiet` thì thêm " — <chi_tiet cắt 200>"
    - mỗi `peer_reviews`: "Chấm chéo vòng <n>: <tên người chấm> · <điểm>/10 · Đạt|Chưa đạt", lúc `created_at`
    - mỗi lượt chạy: "Lượt chạy của <ten_vai> (<nhan_ly_do>): <nhan_ket_qua>", có `tom_tat` thì thêm " — <tom_tat>", lúc `bat_dau_luc`
  - Trong `binhLuan.ts`:
    - `tacGiaBinhLuan(bl: BinhLuan, tenVai): string`: `chu` là "Chủ", `vai` là tên vai, `he_thong` là "Hệ thống".
    - `hienOMoLai(t: TrangThai): boolean`: chỉ `done`, `cancelled`.
    - `ghiChuBinhLuan(t: TrangThai): string | null`:
      - `blocked`: "Bình luận sẽ mở lại phiếu thành Cần làm."
      - `backlog`: "Phiếu đang Chờ xếp: bình luận không đánh thức ai."
      - còn lại: `null`
    - `cauSauBinhLuan(kq: { mo_lai: boolean }): string`: "Đã mở lại phiếu." hoặc "Đã gửi bình luận."
  - `BinhLuanTab({ ma; trangThai: TrangThai; binhLuan: readonly BinhLuan[] | null; tenVai; onGui: (noiDung: string, moLai: boolean) => Promise<{ ok: boolean; cau: string }> })`:
    - mỗi bình luận `issue-comment-<id>` có tác giả, giờ `ngayGioVn`, nội dung Markdown;
    - ô `issue-comment-input`, nút `issue-comment-send` "Gửi";
    - ô tích `issue-comment-mo-lai` "Mở lại phiếu" (mặc định không tích, chỉ khi `hienOMoLai`);
    - ghi chú `issue-comment-ghi-chu`.
  - `IssueDetailView(props)`, với props:
    ```
    { ma; phieu: PhieuDto | null; viecCon: readonly PhieuDto[]; issue: IssueMeta | null;
      binhLuan: readonly BinhLuan[] | null; hoatDong: readonly HoatDong[] | null; luotChay: readonly LuotChay[] | null;
      nhanSuNhan?: NhanSu | null; files?: TaskFiles | null; tenVai;
      theMacDinh?: 'binh_luan' | 'viec_con' | 'hoat_dong' | 'tro_chuyen';
      onOpenIssue; onThemViecCon: (ma: string) => void; onGuiBinhLuan }
    ```
    Trang gồm:
    - đầu trang: biểu tượng, mã, tiêu đề, chip trạng thái kèm `buoc_con`, "Đang chạy" khi `dang_chay`;
    - "Mô tả" (Markdown `mo_ta`, rỗng thì "Chưa có mô tả.");
    - "Kết quả" (`issue-doc`, từ `issue.draft_output`), tệp (`TaskFilesPanel`);
    - thẻ `issue-live-run` khi có lượt `dang_chay`: tên vai, lý do, giờ bắt đầu, liên kết "Mở đoạn chat" tới `claude://claude.ai/epitaxy/<local_id>`;
    - cảnh báo `issue-chua-ai-nhan` "Chưa ai nhận: <tên> chưa có đoạn chat đang mở" khi `trang_thai === 'todo'` và `nhanSuNhan?.trang_thai === 'chua_co_doan_chat'`;
    - bốn thẻ: "Bình luận (n)", "Việc con (n)", "Hoạt động", "Trò chuyện" (`ChatThreadView` của `issue:<mã>`).

    Thẻ Việc con là danh sách `IssueRow` cùng nút `issue-them-viec-con` "Thêm việc con".
  - `IssueDetailLive({ ma; ctx; phieu; viecCon; issueMeta })`: tự tải bình luận, hoạt động, lượt chạy (`layLuotChay({ ma_phieu: ma, gioi_han: 20 })`) và tệp; gửi bình luận rồi `lamMoiV6()`.

- [ ] **Step 1: Viết test hỏng:**
  - `dong_hoat_dong`: `tenVai` giả gồm `content` "Biên tập", `social` "Mạng xã hội", `qa` "Kiểm định". Hoạt động `tao` (chu), `doi_trang_thai not_started→in_progress` (tác giả rỗng), `giao_lai content→social` (chu), `mo_lai` với `chi_tiet '{"decision_id":"RED-261209-01","review_score":7}'`. Thêm một lượt chấm `qa` vòng 1, 7 điểm, chưa đạt, và một lượt chạy của `content` `thanh_cong` với `nhan_ly_do` "Được giao việc", `tom_tat` rỗng, giờ xen kẽ. Phải ra đúng thứ tự giờ các câu:
    - "Chủ tạo phiếu"
    - "Hệ thống đổi trạng thái: Cần làm → Đang làm"
    - "Chủ giao lại: Biên tập → Mạng xã hội"
    - "Chấm chéo vòng 1: Kiểm định · 7/10 · Chưa đạt"
    - "Chủ mở lại phiếu (tách mã quyết định RED-261209-01)"
    - "Lượt chạy của Biên tập (Được giao việc): Thành công"
  - `doi_trang_thai_chi_tiet`: `review → awaiting_ceo` cho chữ "Đang chấm chéo → Chờ anh/chị duyệt".
  - `loai_la`: `{ loai: 'nop_ket_qua', chi_tiet: 'điểm 8', tac_gia: 'content' }` → "Biên tập: nop ket qua — điểm 8".
  - `binh_luan_luat`: ba loại tác giả; `hienOMoLai` đúng cho `done`, `cancelled` và sai cho `blocked`; hai câu ghi chú; hai câu sau khi gửi.
  - `the_binh_luan`:
    - phiếu `done`: có `issue-comment-mo-lai` chữ "Mở lại phiếu", không ở trạng thái đã tích;
    - phiếu `blocked`: không có ô tích, có câu ghi chú;
    - `binhLuan` null: "Chưa có bình luận nào.".
  - `trang_phieu`, `theMacDinh 'viec_con'`, phiếu `in_review` với `buoc_con` "Chờ anh/chị duyệt":
    - có `issue-detail`, "[261209-01]" và tiêu đề, `issue-status-chip` chứa "Chờ xem lại" và "Chờ anh/chị duyệt";
    - có các dòng `issue-row-<mã con>` và `issue-them-viec-con`;
    - đủ bốn nhãn thẻ.
  - `trang_phieu_luot_chay`:
    - lượt `dang_chay` với `local_id 'local_abc'` → có `issue-live-run` và `href="claude://claude.ai/epitaxy/local_abc"`;
    - `luotChay null` → không có `issue-live-run`, không lỗi.
  - `chua_ai_nhan`: phiếu `todo` cùng `nhanSuNhan.trang_thai 'chua_co_doan_chat'` → có `issue-chua-ai-nhan`; phiếu `in_progress` thì không.
  - `the_hoat_dong`: `theMacDinh 'hoat_dong'` vẽ đủ các câu của `dong_hoat_dong`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp, nối vỏ, xoá `issueTimeline.ts`.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2Chat.test.tsx`.
- [ ] **Step 5: Thêm `BinhLuanTab.tsx`, `IssueDetailView.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): trang một phiếu kiểu Paperclip, bình luận có mở lại phiếu, hoạt động và lượt chạy`.

---

### Task 8: Cột Thuộc tính của phiếu

**Files:**
- Create: `src/portal-v2/features/properties/NutPhanQuyet.tsx`: tách nút Duyệt / Yêu cầu sửa / Bác bỏ ra khỏi `IssueProperties.tsx` hiện tại, giữ nguyên hành vi (`issueVerdict.ts`, `POST /api/v4/tasks/{mã}/ceo-verdict`, Bác bỏ hai bước).
- Rewrite: `src/portal-v2/features/properties/IssueProperties.tsx`, nguồn `ui/src/components/issue-properties/IssueProperties.tsx`. Giữ tên `IssueProperties`, `IssuePropertiesLive`.
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - tải `layMucTieu` bằng `useV6`, đưa vào `ctx.mucTieu`;
  - cột Thuộc tính của phiếu nhận `phieu` từ `usePhieu` của vỏ (Task 7).
- Test: `test/portalV2ThuocTinhPhieu.test.tsx`. Sửa các test `IssueProperties` trong `test/portalV2Chat.test.tsx` theo props mới; giữ mọi kỳ vọng `data-testid` cũ.

**Interfaces:**
- Consumes: Task 2 (`suaPhieu`, `loiGhi`, `lamMoiV6`, `DuAn`, `MucTieu`); Task 3 (`StatusIcon`, `PriorityIcon`, `dichChuChon`); Task 5 (`ngayGioVn`); `verdictAllowed`, `rejectClick`, `VERDICT_HINT`, `sendChatMessage`, `GoiYTuanNay`, `usePhieuCoBai` đang có.
- Produces:
  - `NutPhanQuyet({ ma: string; trangThaiGoc: string; tienTo: string; onDone: () => void })`. Các `data-testid` có tiền tố `tienTo`: `-action-approve`, `-action-reject`, `-action-reject-confirm`, `-revise-note`, `-action-revise`, `-verdict-hint`, `-action-error`.
  - `IssueProperties(props)`, với props:
    ```
    { ma: string; phieu: PhieuDto | null; issue?: IssueMeta | null; roster: readonly RosterRoleItem[];
      duAn: readonly DuAn[]; mucTieu: readonly MucTieu[]; desktopOnline: boolean; role?: RosterRoleItem;
      phieuCoBai?: ReadonlyMap<string, string>; onOpenTuanNay?; onJumpToAgentDesk; onOpenAgent; onOpenIssue; onDone }
    ```
    (Bản đồ phiếu có bài đổi tên từ `phieu` thành `phieuCoBai`.)

    Các dòng của cột:
    - Trạng thái (`issue-prop-trang-thai`): `StatusIcon` với `choPhep = dichChuChon(...)`, đổi thì gửi `{ trang_thai }`; dòng phụ `buoc_con` hoặc "Bị trả về".
    - Ưu tiên (`issue-prop-uu-tien`), đổi thì gửi `{ uu_tien }`.
    - Người nhận: chọn trong vai đang bật, đổi thì gửi `{ nguoi_nhan }`; tên là liên kết `issue-assignee-link`.
    - Người chấm.
    - Dự án (`issue-prop-du-an`) → `{ du_an_id }`. Mục tiêu (`issue-prop-muc-tieu`) → `{ muc_tieu_id }`.
    - Phiếu cha (nút mở phiếu), Chặn bởi, Loại việc (`loai_viec`, rỗng thì "Chưa có"; thay dòng "Kỹ năng" cũ).
    - Làn Đỏ ("Có" hoặc "Không"), Mã quyết định (`issue-decision-id`).
    - Hạn, Ngân sách (`toLocaleString('vi-VN')` + " ₫").
    - Điểm: "Tự chấm <n> · Chấm chéo <n>/10 · Vòng <n>".
    - Người tạo ("Chủ" hoặc tên vai), Tạo lúc, Bắt đầu, Xong, Cập nhật.

    Dưới các dòng, theo thứ tự:
    - `GoiYTuanNay` khi phiếu có bài;
    - `NutPhanQuyet` với `tienTo 'issue'` và `trangThaiGoc = phieu.trang_thai_goc`;
    - nút `issue-action-chrome` "Giao Claude Desktop đăng qua Chrome" kèm `issue-desktop-status`, giữ nguyên cách gửi lệnh `/dang-da-kenh-tu-dong <mã>` qua luồng `desktop_chrome`;
    - dán link nghiệm thu (`issue-evidence-url`, `issue-evidence-submit` khi `trang_thai_goc === 'awaiting_ops'`);
    - `issue-jump-desk-btn`.

    Lỗi khi đổi thuộc tính hiện ở `issue-prop-error`, câu từ `loiGhi(…, 'Không đổi được, thử lại.')`. `phieu` null thì vẽ "Đang tải…".
  - `PortalV2Context.mucTieu?: readonly MucTieu[]`

- [ ] **Step 1: Viết test hỏng:**
  - `cho_chu_duyet`: phiếu `trang_thai_goc 'awaiting_ceo'`, `buoc_con` "Chờ anh/chị duyệt", `lan_do`, `decision_id 'RED-1'`:
    - có "Chờ xem lại", "Chờ anh/chị duyệt", `issue-decision-id` chứa `RED-1`;
    - `issue-action-approve` không `disabled`;
    - có "Giao Claude Desktop đăng qua Chrome", `issue-assignee-link`, đủ bốn `issue-prop-*`.
  - `chua_toi_buoc_duyet`: `in_progress` → `issue-action-approve` có `disabled`, có `issue-verdict-hint`.
  - `cho_dan_link`: `awaiting_ops` → có `issue-evidence-submit`.
  - `phieu_co_bai_van_duyet_duoc`: `phieuCoBai` có mã, `awaiting_ceo` → có `issue-goi-y-tuan-nay` và nút duyệt không `disabled` (thay cho test nút trên thẻ bảng cũ).
  - `dang_tai`: `phieu null` → "Đang tải…", không lỗi.
  - `nut_phan_quyet_tien_to`: `<NutPhanQuyet tienTo="inbox-261209-01" trangThaiGoc="awaiting_ceo" …/>` có `inbox-261209-01-action-approve`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết hai tệp và nối vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2Chat.test.tsx`, `test/portalV2MotChoDuyet.test.tsx`.
- [ ] **Step 5: Thêm `IssueProperties.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): cột Thuộc tính phiếu kiểu Paperclip, đổi tại chỗ, giữ nút duyệt và nút Chrome`.

---

### Task 9: Bốn biểu đồ 14 ngày và trang Tổng quan

**Files:**
- Create: `src/portal-v2/features/phieu/bieuDo.ts` (luật thuần)
- Create: `src/portal-v2/components/phieu/BieuDo14Ngay.tsx`, nguồn `ui/src/components/ActivityCharts.tsx` (cột CSS, không dùng recharts)
- Create: `src/portal-v2/components/phieu/MetricCard.tsx`, nguồn `ui/src/components/MetricCard.tsx`
- Create: `src/portal-v2/features/overview/tongQuan.ts` (luật thuần: `soTongQuan`)
- Create: `src/portal-v2/features/overview/TongQuanPage.tsx`, nguồn `ui/src/pages/Dashboard.tsx` (bố cục). Có `TongQuanPage` và `TongQuanLive({ ctx })`.
- Modify: `src/portal-v2/PortalV2App.tsx`: trang `overview` vẽ `TongQuanLive`.
- Test: `test/portalV2TongQuan.test.tsx`

**Interfaces:**
- Consumes: Task 2 (`NgayThongKe`, `TongQuan`, `KetQuaDoc`, `layThongKe`, `layTongQuan`, `layDanhSachPhieu`); Task 3 (`NHAN_*`, `THU_TU_UU_TIEN`, `COT_BANG`); Task 5 (`IssueRow`, `sapXepPhieu`); `formatVnd`, `inboxCountOf`, `OverviewPage` đang có.
- Produces:
  - `nhanNgay(ngay: string): string`: `'2026-12-09'` → `'09/12'`.
  - `coLuotChay(ngay: readonly NgayThongKe[]): boolean`: có ngày nào mang khoá `luot_chay`.
  - `tiLeNgay(n: NgayThongKe): number | null`: phần trăm thành công làm tròn; tổng 0 hoặc không có khoá thì `null`.
  - `tiLeTong(ngay): number | null`
  - `ChartCard({ tieuDe, phuDe?, children })`, `BieuDoLuotChay({ ngay })`, `BieuDoUuTien({ ngay })`, `BieuDoTrangThai({ ngay })`, `BieuDoTiLe({ ngay })`, `BonBieuDo({ ngay: readonly NgayThongKe[] | null })`. Bốn tiêu đề: "Lượt chạy theo ngày", "Phiếu theo ưu tiên", "Phiếu theo trạng thái", "Tỉ lệ lượt chạy thành công"; phụ đề "14 ngày qua". Mỗi cột ngày có `data-testid="bieu-do-cot"`.
    - Không có lượt chạy: "Chưa có lượt chạy nào."
    - Không có phiếu: "Chưa có phiếu nào."
  - `MetricCard({ icon, giaTri, nhan, moTa?, onClick?, testId? })`
  - `soTongQuan(tq: KetQuaDoc<TongQuan> | null, duPhong: { nhanSuDangBat: number; viecDangLam: number; choDuyet: number; dangChay: number }): { nhanSuDangBat: number; viecDangLam: number; chiTieu: string; choDuyet: number; dangChay: number }`. Là `co` thì lấy số của máy chủ, `chiTieu = formatVnd(chi_tieu_thang_vnd)`; không thì lấy `duPhong`, `chiTieu = '–'`.
  - `TongQuanPage({ ctx; tongQuan: KetQuaDoc<TongQuan> | null; ngay: readonly NgayThongKe[] | null; phieuGanDay: readonly PhieuDto[] })`:
    - bốn ô `tong-quan-o-nhan-su`, `tong-quan-o-dang-lam`, `tong-quan-o-chi-tieu`, `tong-quan-o-cho-duyet`, nhãn "Nhân sự đang bật", "Việc đang làm", "Chi tiêu tháng", "Chờ duyệt";
    - `BonBieuDo`; "Phiếu gần đây" (5 phiếu theo cập nhật);
    - khối `tong-quan-ban-tin` chứa `OverviewPage` cũ.
  - Số dự phòng trong `TongQuanLive`:
    - nhân sự đang bật: số vai `active`;
    - việc đang làm: phiếu v4 có `status` là `in_progress`, `working` hoặc `needs_revision`;
    - chờ duyệt: `inboxCountOf(ctx)`;
    - đang chạy: số `ctx.nhanSu` có `dang_chay`.

- [ ] **Step 1: Viết test hỏng:**
  - `bieu_do_thuan`: `nhanNgay`; `tiLeNgay({…luot_chay:{thanh_cong:3,loi:1}})` = 75; tổng 0 → `null`; không khoá → `null`; `tiLeTong` cộng dồn 14 ngày.
  - `bieu_do_ve`:
    - `BieuDoLuotChay` với 14 ngày không có `luot_chay` → "Chưa có lượt chạy nào.";
    - có dữ liệu → đúng 14 `bieu-do-cot`, chú thích "Thành công" và "Lỗi";
    - `BieuDoUuTien` có "Khẩn", "Cao", "Vừa", "Thấp"; `BieuDoTrangThai` có "Chờ xếp" và "Huỷ";
    - không có `Succeeded`, `Failed`, `No runs`, `Critical`.
  - `so_tong_quan_du_phong`:
    - `{trang:'chua_co'}` → đúng số dự phòng, `chiTieu '–'`;
    - `co` với `chi_tieu_thang_vnd 1500000` → `formatVnd(1500000)`;
    - `null` cũng dùng dự phòng.
  - `trang_tong_quan`: có bốn `tong-quan-o-*` và bốn nhãn, `tong-quan-ban-tin`, và `v2-overview-page` (trang cũ vẫn ở dưới).
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp và nối vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2AppAndModules.test.tsx`, `test/portalV2DualOrgAndContainers.test.tsx`.
- [ ] **Step 5: Thêm ba tệp có nguồn Paperclip vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): Tổng quan kiểu Paperclip với 4 ô số và 4 biểu đồ 14 ngày`.

---

### Task 10: Nhân sự AI: danh sách và trang từng vai

**Files:**
- Create: `src/portal-v2/features/agents/nhanSu.ts` (luật thuần)
- Create: `src/portal-v2/features/agents/AgentsPage.tsx`, nguồn `ui/src/pages/Agents.tsx`
- Create: `src/portal-v2/features/agents/AgentPage.tsx`, nguồn `ui/src/pages/AgentDetail.tsx`. Có `AgentPage` và `AgentPageLive({ slug, ctx, thread })`.
- Modify: `src/portal-v2/lib/portalNav.ts`:
  - `PortalPageId` thêm `'agents'`, `PAGE_TITLES.agents = 'Nhân sự AI'`;
  - `sectionForView` cho `agents` là `'departments'`;
  - dòng breadcrumb đầu của view `agent` trỏ `page('agents')`.
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - view `agent` vẽ `AgentPageLive`, trang `agents` vẽ `AgentsPage`;
  - `ctx.nhanSu = nhanSuHienCo(...)`.
- Test: `test/portalV2NhanSu.test.tsx`

**Interfaces:**
- Consumes: Task 2 (`NhanSu`, `LuotChay`, `layMotNhanSu`, `layDanhSachPhieu`, `layThongKe`, `tamDungNhanSu`, `chayNgay`, `useV6`, `lamMoiV6`); Task 5 (`IssueRow`, `ngayGioVn`); Task 9 (`BonBieuDo`, `MetricCard`); `AgentChatView`, `agentThreadKey` đang có.
- Produces, trong `nhanSu.ts`:
  - `NHAN_TRANG_THAI_NHAN_SU`: `dang_chay` "Đang chạy", `ranh` "Rảnh", `tam_dung` "Đang tạm dừng", `chua_co_doan_chat` "Chưa có đoạn chat".
  - `nhanSuTuRoster(roster: readonly RosterRoleItem[], threads: Readonly<Record<string, ChatThread>>): NhanSu[]`: chỉ vai đang bật. Thứ tự CEO, trưởng phòng (`is_department_head`), rồi chuyên viên.
    - `bao_cao_cho`: CEO là `null`; trưởng phòng là `'ceo'`; chuyên viên là trưởng phòng cùng `department_name`, không có thì `'ceo'`.
    - `trang_thai`: luồng `agent:<slug>` đang `running` thì `'dang_chay'`, không thì `'ranh'` (không bao giờ đoán `chua_co_doan_chat`).
  - `nhanSuHienCo(kq: KetQuaDoc<NhanSu[]> | null, roster, threads): NhanSu[]`: `co` thì lấy dữ liệu máy chủ, không thì `nhanSuTuRoster`.
  - `linkDoanChat(localId: string | null): string | null`: `claude://claude.ai/epitaxy/<localId>`.
  - `luotChayNoiBat(ds: readonly LuotChay[]): LuotChay | null`: có lượt `dang_chay` thì lấy, không thì lượt mới nhất.
  - `cauChayNgay(status: number, data: { da_gui?: boolean; ly_do_khong_gui?: string | null }, ten: string): string`:
    - 200 có `da_gui`: "Đã gọi <ten> chạy ngay."
    - 200 không `da_gui`: `ly_do_khong_gui`, không có thì "Chưa gọi được."
    - 409: "Nhân sự đang tạm dừng: bỏ tạm dừng trước."
    - 404: "Máy chủ chưa có nút Chạy ngay (cần bản cập nhật)."
    - còn lại: `loiGhi(status, data.detail, 'Chưa gọi được.')`.
- Produces, các thành phần:
  - `AgentsPage({ nhanSu: readonly NhanSu[]; onOpenAgent; onNewIssue })`: mỗi dòng `agents-row-<slug>` gồm chấm trạng thái, tên, chức danh, phòng, nhãn trạng thái, tóm tắt lượt chạy cuối (cắt 120), "<n> đang làm · <n> chờ chấm".
  - `AgentPage(props)`, với props:
    ```
    { slug; nhanSu: NhanSu | null; role?: RosterRoleItem; phieuGanDay: readonly PhieuDto[];
      luotChay: readonly LuotChay[] | null; ngay: readonly NgayThongKe[] | null; thread?: ChatThread | null;
      theMacDinh?: 'tong_quan' | 'luot_chay' | 'tro_chuyen'; dangBan: boolean; thongBao: string | null;
      onGiaoViec; onChayNgay; onTamDung: (tamDung: boolean) => void; onOpenIssue }
    ```
    Trang gồm:
    - đầu trang: tên, chức danh, chấm trạng thái, nhãn `agent-tam-dung-nhan` "Đang tạm dừng" khi `tam_dung`;
    - nút `agent-giao-viec` "Giao việc", `agent-chay-ngay` "Chạy ngay", `agent-tam-dung` ("Tạm dừng" hoặc "Bỏ tạm dừng");
    - dải `agent-thong-bao`.

    Thẻ "Tổng quan":
    - `agent-luot-chay-cuoi`: kết quả, lý do, giờ, tóm tắt, liên kết "Mở đoạn chat";
    - `BonBieuDo`;
    - "Việc gần đây" (`IssueRow`, tối đa 10).

    Thẻ "Lượt chạy": mỗi dòng `agent-run-<id>` có giờ bắt đầu, lý do, mã phiếu, kết quả, số công cụ, tóm tắt.

    Thẻ "Trò chuyện" là `AgentChatView`.

    Không có lượt chạy thì "Chưa có lượt chạy nào."
  - `AgentPageLive` lấy dữ liệu như sau:
    - `layMotNhanSu(slug)`; nếu không phải `co` thì lấy phiếu bằng `layDanhSachPhieu({ nguoi_nhan: slug })` (10 phiếu đầu), lượt chạy `null`, nhân sự từ `ctx.nhanSu`;
    - biểu đồ từ `layThongKe(slug)`;
    - Giao việc gọi `ctx.onNewIssue({ nguoiNhan: slug })`.

- [ ] **Step 1: Viết test hỏng:**
  - `nhan_su_tu_roster`: roster gồm `ceo`, `leader` (trưởng phòng "Nội dung"), `content` ("Nội dung"), `seo` ("SEO", không trưởng phòng), `cu` (tắt).
    - thứ tự `ceo, leader, content, seo`;
    - `bao_cao_cho`: `null`, `'ceo'`, `'leader'`, `'ceo'`;
    - luồng `agent:content` đang chạy → `content` là `dang_chay`.
  - `link_va_luot_noi_bat`: `linkDoanChat('local_abc')`; `null` → `null`; `luotChayNoiBat` ưu tiên `dang_chay` dù cũ hơn.
  - `cau_chay_ngay`: đủ năm nhánh.
  - `trang_nhan_su_tong_quan`: lượt cuối `ket_qua 'loi'`, `nhan_ket_qua` "Lỗi", `local_id` → có `agent-luot-chay-cuoi`, "Lỗi", `href="claude://claude.ai/epitaxy/…"`, ba nút.
  - `trang_nhan_su_tam_dung`: `trang_thai 'tam_dung'` → có `agent-tam-dung-nhan` "Đang tạm dừng", nút chữ "Bỏ tạm dừng".
  - `trang_nhan_su_luot_chay`: `theMacDinh 'luot_chay'` có `agent-run-7`; `ket_qua 'khong_co_viec'` hiện "Không có việc".
  - `trang_nhan_su_khi_chua_co_api`: `luotChay null`, `ngay` không có `luot_chay` → "Chưa có lượt chạy nào." ở cả thẻ lượt chạy cuối và biểu đồ; trang vẫn có `agent-giao-viec`.
  - `danh_sach_nhan_su`: `AgentsPage` có `agents-row-ceo`, `agents-row-content`, "Đang chạy".
  - `dieu_huong_nhan_su`: `breadcrumbsFor({kind:'agent', roleSlug:'content'}, …)` có nhãn `['Nhân sự AI', 'Biên tập']`, dòng đầu trỏ trang `agents`; `sectionForView({kind:'page', page:'agents'})` là `'departments'`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp, sửa `portalNav.ts`, nối vỏ.** Chạy ngay và tạm dừng xong thì gọi `lamMoiV6()`.
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2ThreeColumn.test.tsx`, `test/portalV2Chat.test.tsx`.
- [ ] **Step 5: Thêm `AgentsPage.tsx`, `AgentPage.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): danh sách và trang nhân sự AI với lượt chạy, biểu đồ, Giao việc / Chạy ngay / Tạm dừng`.

---

### Task 11: Sơ đồ tổ chức kiểu Paperclip

**Files:**
- Create: `src/portal-v2/features/org/soDoLayout.ts`, nguồn `ui/src/pages/org-chart/layout.ts`
- Create: `src/portal-v2/components/org-chart/OrgChartControls.tsx`, nguồn `ui/src/components/OrgChartControls.tsx`
- Create: `src/portal-v2/features/org/SoDoToChucPage.tsx`, nguồn `ui/src/pages/OrgChart.tsx` (kéo để di, cuộn hoặc nút để phóng, vừa khung; bỏ lớp việc và cảm ứng nhiều ngón)
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - trang `org` vẽ `SoDoToChucPage` với `theMacDinh` lấy từ state `orgThe` của vỏ;
  - nút `+` của NHÂN SỰ AI (`onAddAgent`) đặt `orgThe = 'them_vai'` rồi mở trang `org`; mọi lần điều hướng khác đặt lại `orgThe = null`.
- Test: `test/portalV2SoDo.test.tsx`

**Interfaces:**
- Consumes: Task 10 (`ctx.nhanSu`, `NHAN_TRANG_THAI_NHAN_SU`); `WorkforcePage` (có prop `defaultTab`) đang có.
- Produces, trong `soDoLayout.ts`:
  - `interface NutSoDo { slug: string; ten: string; chucDanh: string; trangThai: NhanSu['trang_thai']; con: NutSoDo[] }`
  - `cayTuNhanSu(ds: readonly NhanSu[]): NutSoDo[]`: gốc là người có `bao_cao_cho` null hoặc trỏ tới slug không có. Gặp vòng lặp thì cắt ở chỗ thấy lại; mỗi người xuất hiện đúng một lần.
  - `interface ViTri { slug: string; x: number; y: number; rong: number; cao: number }`
  - `xepSoDo(goc: readonly NutSoDo[]): { nut: ViTri[]; rong: number; cao: number }`: chuyển thể `layoutOrganization` với ba bậc thẻ cố định.
  - `zoomKep(z: number): number`: kẹp trong `[0.2, 2]`.
  - `vuaKhung(soDo: { rong: number; cao: number }, khung: { rong: number; cao: number }): { zoom: number; x: number; y: number }`: lề 40 mỗi phía, `zoom ≤ 1`, căn giữa.
- Produces, các thành phần:
  - `OrgChartControls({ onPhongTo, onThuNho, onVuaKhung })`, `aria-label` "Thu nhỏ", "Phóng to", "Vừa khung".
  - `SoDoToChucPage({ ctx; theMacDinh?: 'so_do' | 'luong' | 'them_vai' | null })`:
    - thẻ "Sơ đồ": thẻ vai `org-card-<slug>` (biểu tượng, tên, chức danh, chấm `org-dot-<slug>` màu theo trạng thái), bấm thì mở trang nhân sự; đường nối cha con;
    - thẻ "Luồng giao việc": `<WorkforcePage ctx={ctx} />`; khi `theMacDinh === 'them_vai'` thì `<WorkforcePage ctx={ctx} defaultTab="roster_table" />` (bảng bật/tắt vai).

    Thẻ mặc định:
    - `them_vai` hoặc `luong`: thẻ "Luồng giao việc";
    - không truyền: "Luồng giao việc" khi `ctx.dispatchedSlugs` có phần tử (nút "Xem luồng giao việc (Sơ đồ 2D)" của dải CEO vẫn mở đúng chỗ), không thì "Sơ đồ".

- [ ] **Step 1: Viết test hỏng:**
  - `cay_tu_nhan_su`:
    - CEO có 2 con; trưởng phòng có chuyên viên;
    - `bao_cao_cho: 'khong-co'` thành gốc;
    - vòng `a→b→a` kết thúc, mỗi slug xuất hiện đúng một lần.
  - `xep_so_do_khong_chong`: 1 CEO, 3 trưởng phòng, 5 chuyên viên → không hai hình chữ nhật nào giao nhau; `y` của con lớn hơn `y` của cha.
  - `vua_khung`: sơ đồ 2000×600 trong khung 1000×500 → `rong*zoom ≤ 920`, `cao*zoom ≤ 420`, `x = (1000 - 2000*zoom)/2`; sơ đồ nhỏ thì `zoom = 1`; `zoomKep(5) = 2`, `zoomKep(0) = 0.2`.
  - `so_do_ve`: có `org-card-ceo`, `org-dot-content`, ba `aria-label` tiếng Việt, nhãn hai thẻ "Sơ đồ" và "Luồng giao việc"; không có `Zoom`, `Fit`.
  - `the_mac_dinh_theo_luong`: có `dispatchedSlugs` thì có `v2-workforce-page`; không có thì có `org-card-ceo`, không có `v2-workforce-page`; `theMacDinh 'them_vai'` thì có `v2-workforce-page`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp và nối vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2WorkFlow.test.tsx`, `test/portalV2SkillEvolution.test.tsx`, `test/portalV2AppAndModules.test.tsx`.
- [ ] **Step 5: Thêm ba tệp vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): sơ đồ tổ chức kiểu Paperclip, giữ trang luồng giao việc cũ ở thẻ thứ hai`.

---

### Task 12: Dự án và Mục tiêu

**Files:**
- Create: `src/portal-v2/features/projects/duAn.ts` (luật thuần)
- Create: `src/portal-v2/features/projects/ProjectsPage.tsx`, nguồn `ui/src/pages/Projects.tsx`
- Rewrite: `src/portal-v2/features/projects/ProjectView.tsx`, nguồn `ui/src/pages/ProjectDetail.tsx`
- Rewrite: `src/portal-v2/features/goals/GoalsPage.tsx`, nguồn `ui/src/pages/Goals.tsx`
- Create: `src/portal-v2/features/goals/GoalView.tsx`, nguồn `ui/src/pages/GoalDetail.tsx`
- Create: `src/portal-v2/features/projects/TaoNhanhDialog.tsx`: hộp tạo dự án hoặc mục tiêu.
- Modify: `src/portal-v2/lib/portalNav.ts`:
  - `PortalPageId` thêm `'projects'` ("Dự án");
  - view `project` đổi thành `{ kind: 'project'; duAnId: number }`; thêm `{ kind: 'goal'; mucTieuId: number }`;
  - sửa `sameView`, `sectionForView` (`projects`, `project`, `goal` đều là `'tasks'`), `breadcrumbsFor`;
  - `CrumbLookup` thêm `projectName?(id)` và `goalName?(id)`.
- Modify: `src/portal-v2/components/layout/PortalSidebar.tsx`:
  - prop `projects: OfficeTaskItem[]` thay bằng `duAn: readonly DuAn[]`;
  - dự án `khoi_tao` vẫn là `sidebar-project-onboarding` (mở `OnboardingModalV2`, "<n>/10");
  - các dự án khác là `sidebar-project-<id>`, chấm màu `mau`.
- Modify: `src/portal-v2/PortalV2App.tsx`:
  - vẽ trang `projects`, view `project` và `goal`;
  - state hộp `TaoNhanhDialog`; nút `+` của DỰ ÁN mở hộp;
  - thêm `ctx.onOpenOnboarding`.
- Test: `test/portalV2DuAnMucTieu.test.tsx`. Sửa `test/portalV2ThreeColumn.test.tsx`:
  - prop thanh bên dùng `duAn` (`sidebar-project-7` thay `sidebar-project-P-1`);
  - test "Routines, Goals, Project…" vẽ `GoalsPage`/`ProjectView` mới bằng props.

  Sửa `test/portalV2AdaptiveShell.test.tsx` theo prop mới.

**Interfaces:**
- Consumes: Task 2 (`DuAn`, `MucTieu`, `layMotDuAn`, `layDanhSachPhieu`, `taoDuAn`, `taoMucTieu`, `loiGhi`, `lamMoiV6`); Task 4 (`ctx.onNewIssue`); Task 5 (`IssueRow`).
- Produces, trong `duAn.ts`:
  - `NHAN_TRANG_THAI_DU_AN`: `backlog` "Chờ xếp", `planned` "Đã lên kế hoạch", `in_progress` "Đang làm", `completed` "Hoàn thành", `cancelled` "Huỷ".
  - `NHAN_TRANG_THAI_MUC_TIEU`: `planned` "Đã lên kế hoạch", `active` "Đang theo", `achieved` "Đã đạt", `cancelled` "Huỷ".
  - `MAU_DU_AN` = `['#ec4899', '#3b82f6', '#22c55e', '#8b5cf6', '#f59e0b', '#06b6d4']` (đúng bộ màu của máy chủ)
  - `tienDo(soXong?: number, soPhieu?: number): number`: phần trăm làm tròn, 0 khi không có phiếu.
  - `duAnCuaMucTieu(phieu: readonly PhieuDto[], duAn: readonly DuAn[]): DuAn[]`: các dự án khác nhau theo thứ tự `duAn`.
  - `loiThuMuc(s: string): string | null`: đường tuyệt đối, có ổ đĩa hoặc có `..` thì "Thư mục phải là đường dẫn trong công ty, không có .."; rỗng hoặc hợp lệ thì `null`.
- Produces, các thành phần (vỏ lấy `duAn`, `mucTieu` từ `ctx`):
  - `ProjectsPage({ duAn; soBuocKhoiTao: number; onOpenProject; onOpenOnboarding; onTaoDuAn })`:
    - dòng `project-row-<id>` có chấm màu, tên, trạng thái, "<xong>/<tổng>" và thanh tiến độ;
    - dự án `khoi_tao` là dòng `project-row-khoi-tao`, đứng đầu, có "<n>/10", bấm thì mở `OnboardingModalV2`.
  - `ProjectView({ duAn: DuAn | null; phieu: readonly PhieuDto[]; onOpenIssue; onNewIssue: (mau: MauGiaoViec) => void })` (`project-view`):
    - đầu trang (màu, tên, trạng thái, mô tả, `project-thu-muc` khi có thư mục);
    - thẻ "Phiếu việc" gồm `IssueRow` và `project-task-<mã>`, nút "Giao việc mới" gọi `onNewIssue({ duAnId: duAn.id })`.
  - `ProjectViewLive({ duAnId; ctx })`: tải `layMotDuAn(duAnId)`.
  - `GoalsPage({ mucTieu; onOpenGoal; onTaoMucTieu; onGiaoCeo: () => void })` (`goals-page`):
    - dòng `goal-<id>` có tiến độ "<xong>/<tổng>";
    - nút "Giao việc cho CEO kèm mục tiêu 6 dòng" gọi `onGiaoCeo`; vỏ nối nó với `ctx.onNewIssue({ nguoiNhan: 'ceo', moSauDong: true })`.
  - `GoalView({ mucTieu: MucTieu | null; phieu; duAn; onOpenIssue; onOpenProject })` (`goal-view`): liệt kê phiếu bằng `IssueRow`; mục "Dự án" từ `duAnCuaMucTieu`.
  - `GoalViewLive({ mucTieuId; ctx })`: tải phiếu bằng `layDanhSachPhieu({ muc_tieu_id: mucTieuId })`.
  - `TaoNhanhDialog({ loai: 'du_an' | 'muc_tieu' | null; renderInlineForSsr?; onClose; onDaTao: (id: number) => void })`:
    - ô `tao-nhanh-ten`, `tao-nhanh-mo-ta`;
    - với dự án thêm chip màu `MAU_DU_AN` và `tao-nhanh-thu-muc` (kiểm bằng `loiThuMuc` trước khi gửi);
    - lỗi máy chủ qua `loiGhi`. Tạo xong thì mở trang vừa tạo.

- [ ] **Step 1: Viết test hỏng:**
  - `nhan_va_tien_do`: hai bảng nhãn; `tienDo(1, 2) = 50`; `tienDo(0, 0) = 0`; `tienDo(undefined, undefined) = 0`.
  - `du_an_cua_muc_tieu`: ba phiếu ở dự án 2, 2, `null` → đúng `[dự án 2]`.
  - `loi_thu_muc`: `'../x'`, `'C:\\x'`, `'/x'` đều lỗi; `'campaigns/2612-tet'` và `''` → `null`.
  - `trang_du_an`: `ProjectsPage` có `project-row-khoi-tao` đứng trước `project-row-7`; dòng Khởi tạo có "1/10", dòng 7 có "1/2".
  - `trang_mot_du_an`: `ProjectView` có `project-view`, `project-thu-muc` chứa `campaigns/2612-tet`, `project-task-261209-01`, "Giao việc mới".
  - `trang_muc_tieu`: `GoalsPage` có `goals-page`, `goal-3`, "1/2"; `GoalView` có `goal-view`, mã phiếu, tên dự án.
  - `hop_tao_nhanh`: `loai 'du_an'` có sáu chip màu và `tao-nhanh-thu-muc`; `loai 'muc_tieu'` không có `tao-nhanh-thu-muc`; `null` ra chuỗi rỗng.
  - `dieu_huong_du_an`:
    - breadcrumb của `{kind:'project', duAnId:7}` với `projectName` → `['Dự án', 'Tết 2026']`, dòng đầu trỏ trang `projects`;
    - của `goal` → `['Mục tiêu', …]`;
    - `sameView` phân biệt hai `duAnId`; `sectionForView` của ba view mới là `'tasks'`.
  - `thanh_ben_du_an`: `PortalSidebar` với `duAn` gồm Khởi tạo và id 7 → có `sidebar-project-onboarding`, `sidebar-project-7`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết các tệp, sửa `portalNav`, thanh bên, vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2ThreeColumn.test.tsx`, `test/portalV2AdaptiveShell.test.tsx`.
- [ ] **Step 5: Thêm bốn tệp có nguồn Paperclip vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): trang Dự án và Mục tiêu kiểu Paperclip, tạo nhanh dự án và mục tiêu`.

---

### Task 13: Thanh bên kiểu Paperclip và thanh dưới điện thoại

**Files:**
- Modify: `src/portal-v2/components/layout/PortalSidebar.tsx`. Thêm dòng nguồn `ui/src/components/Sidebar.production.tsx` lên đầu tệp.
- Modify: `src/portal-v2/components/layout/MobileBottomNav.tsx`, nguồn `ui/src/components/MobileBottomNav.tsx`
- Modify: `src/portal-v2/lib/portalNav.ts`: `PAGE_TITLES.costs = 'Chi phí'`, `PAGE_TITLES.settings = 'Cài đặt'`.
- Modify: `src/portal-v2/features/agents/nhanSu.ts`: thêm `dangChayVai`.
- Modify: `src/portal-v2/PortalV2App.tsx`: truyền `nhanSu`, `badges.dangChay` cho thanh bên; props mới cho `MobileBottomNav`.
- Test: `test/portalV2DieuHuong.test.tsx`. Sửa `test/portalV2ThreeColumn.test.tsx` (thứ tự khối, props) và `test/portalV2AdaptiveShell.test.tsx`.

**Interfaces:**
- Consumes: Task 4 (`ctx.onNewIssue`); Task 10 (`ctx.nhanSu`, trang `agents`); Task 12 (`duAn`, trang `projects`).
- Produces:
  - `PortalSidebarProps` thêm `nhanSu: readonly NhanSu[]`; `badges: { inboxCount: number; openTasksCount: number; dangChay: number }`.
  - Thứ tự khối thanh bên:
    - Đầu thanh (không tiêu đề):
      - "Giao việc mới" `sidebar-new-issue`;
      - "Tìm kiếm" `sidebar-search-btn` (mục menu, mở bảng lệnh);
      - "Tổng quan" `sidebar-nav-overview`, kèm số `sidebar-overview-running` khi `dangChay > 0`, `title` "đang chạy";
      - "Hộp thư" `sidebar-nav-inbox`.
    - DỰ ÁN `sidebar-group-projects`.
    - CÔNG VIỆC `sidebar-group-work`.
    - NHÂN SỰ AI `sidebar-group-agents`:
      - mục đầu "Tất cả nhân sự" `sidebar-nav-agents`;
      - từng vai đang bật; chấm `sidebar-agent-running-<slug>` khi `dangChayVai`;
      - biểu tượng tạm dừng `sidebar-agent-paused-<slug>` (`title` "Đang tạm dừng") khi nhân sự `tam_dung`;
      - số chưa đọc như cũ.
    - CÔNG TY `sidebar-group-company` gồm "Sơ đồ tổ chức", "Kỹ năng", "Chi phí", "Nhật ký", "Cài đặt".
    - Chân thanh giữ nguyên.
  - `dangChayVai(slug: string, nhanSu: readonly NhanSu[], thread?: ChatThread): boolean` (trong `nhanSu.ts`): nhân sự `dang_chay` hoặc luồng `running`.
  - `MobileBottomNavProps`:
    ```
    { activeView: PortalView; activeSection: CrmSectionId; onNavigate: (v: PortalView) => void;
      onSelectSection: (s: CrmSectionId) => void; onNewIssue: () => void;
      badges: { inboxCount: number; openTasksCount: number } }
    ```
    Các nút theo thứ tự:
    - `mobile-nav-chu` "Trang chính", `mobile-nav-overview` "Tổng quan", `mobile-nav-issues` "Phiếu việc";
    - `mobile-nav-new-issue` "Giao việc" (hành động, nút nổi giữa);
    - `mobile-nav-agents` "Nhân sự", `mobile-nav-inbox` "Hộp thư" (số đỏ);
    - `mobile-nav-more` "Thêm" (mở thanh bên).

    Nút cao từ 48px (`min-h-12`).

- [ ] **Step 1: Viết test hỏng:**
  - `thu_tu_thanh_ben`: vị trí đầu tiên của các chữ "Giao việc mới", "Tìm kiếm", "Tổng quan", "Hộp thư", "DỰ ÁN", "CÔNG VIỆC", "NHÂN SỰ AI", "CÔNG TY" tăng dần. Có "Chi phí", "Cài đặt"; không có "Chi phí & SePay", "Bộ não & Cài đặt".
  - `nhan_su_chay_va_tam_dung`:
    - `nhanSu` cho `seo` `dang_chay` (không có luồng chạy) → có `sidebar-agent-running-seo`;
    - `noi-dung` `tam_dung` → có `sidebar-agent-paused-noi-dung`;
    - `dangChay 2` → `sidebar-overview-running` có chữ 2; có `sidebar-nav-agents`.
  - `giu_nut_cu`: vẫn có `sidebar-pip-btn`, "PiP 2D/3D", `sidebar-spatial-btn`, "Văn phòng 2D / 3D"; vẫn ẩn số chưa đọc của nhân sự đang mở chat (test cũ giữ nguyên).
  - `thanh_duoi`: bảy `mobile-nav-*` đúng thứ tự trên và đúng bảy chữ; mỗi nút có `min-h-12`; không có `mobile-nav-spatial`.
  - `trang_chu_shop_khong_doi`: `test/portalV2ChuHome.test.tsx` qua nguyên (chạy ở Step 4).
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Sửa thanh bên, thanh dưới, `PAGE_TITLES`, vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2ThreeColumn.test.tsx`, `test/portalV2AdaptiveShell.test.tsx`, `test/portalV2ChuHome.test.tsx`.
- [ ] **Step 5: Thêm `PortalSidebar.tsx`, `MobileBottomNav.tsx` vào `TEP_CHUYEN_THE`; chạy `test/portalV2BanQuyen.test.ts`.**
- [ ] **Step 6: Commit** `feat(web): thanh bên và thanh dưới điện thoại kiểu Paperclip`.

---

### Task 14: Hộp thư và các trang cũ trong khuôn trang Paperclip

**Files:**
- Create: `src/portal-v2/components/layout/KhungTrang.tsx`
- Modify: `src/portal-v2/features/inbox/InboxPage.tsx`
- Modify: `src/portal-v2/features/agents/nhanSu.ts`: thêm `loiGanDay`.
- Modify: `src/portal-v2/features/routines/RoutinesPage.tsx`, `src/portal-v2/features/skills/SkillsPage.tsx`, `src/portal-v2/features/activity/ActivityPage.tsx`: thay đầu trang `<h1>` bằng `KhungTrang`, phần thân giữ nguyên.
- Modify: `src/portal-v2/PortalV2App.tsx`: bọc `FinanceReportsPage` và `KnowledgeBackupPage` trong `KhungTrang`:
  - "Chi phí", mô tả "Chi tiêu, doanh thu và đối soát SePay";
  - "Cài đặt", mô tả "Bộ não công ty, sao lưu và kết nối".
- Test: `test/portalV2HopThu.test.tsx`. Sửa test Hộp thư trong `test/portalV2ThreeColumn.test.tsx` nếu đổi chỗ.

**Interfaces:**
- Consumes: Task 8 (`NutPhanQuyet`); Task 10 (`ctx.nhanSu`); `ApprovalsPage`, `inboxCountOf` đang có.
- Produces:
  - `KhungTrang({ tieuDe: string; moTa?: string; hanhDong?: ReactNode; testId?: string; children })`: đầu trang một dòng (tiêu đề, mô tả nhỏ, nút bên phải), đường kẻ dưới, rồi nội dung.
  - `loiGanDay(nhanSu: readonly NhanSu[]): NhanSu[]` (trong `nhanSu.ts`): các nhân sự có `luot_chay_cuoi?.ket_qua === 'loi'`, xếp theo giờ bắt đầu mới trước.
  - `InboxPage({ ctx })`, trong `KhungTrang` "Hộp thư" (giữ `inbox-page`, `inbox-total`). Các mục theo thứ tự:
    - "Phiếu chờ anh/chị duyệt": mỗi phiếu `inbox-task-<mã>` (bấm thì mở phiếu), kèm `NutPhanQuyet` với `tienTo` `inbox-<mã>`;
    - "Lượt chạy lỗi gần đây": mỗi dòng `inbox-loi-<slug>` là "<tên>: <tom_tat>", bấm thì mở trang nhân sự; không có thì ẩn mục;
    - `ApprovalsPage` (thẻ Làn Đỏ, câu hỏi, đề xuất kỹ năng, duyệt wiki) như cũ.

    `inboxCountOf` không đổi: lượt chạy lỗi không cộng vào số chờ.

- [ ] **Step 1: Viết test hỏng:**
  - `loi_gan_day`: ba nhân sự, hai có lượt cuối `loi` → đúng hai, mới trước; nhân sự `luot_chay_cuoi: null` bị bỏ.
  - `hop_thu`, `pageCtx()` như `portalV2ThreeColumn.test.tsx` kèm `nhanSu` có một lượt lỗi:
    - có `inbox-task-T-9` và `inbox-T-9-action-approve`;
    - có `inbox-loi-content` chứa tóm tắt;
    - `inbox-total` vẫn là 5.
  - `hop_thu_khong_loi`: `nhanSu` rỗng → không có chữ "Lượt chạy lỗi gần đây".
  - `khung_trang`: `RoutinesPage`, `SkillsPage`, `ActivityPage` vẫn có `routines-page`, `skills-page`, `activity-page`; mỗi trang có đúng một `<h1>`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Viết `KhungTrang`, sửa các trang và vỏ.**
- [ ] **Step 4: Chạy lại, phải qua.** Chạy thêm `test/portalV2ThreeColumn.test.tsx`, `test/portalV2MotChoDuyet.test.tsx`, `test/portalV2Decisions.test.tsx`.
- [ ] **Step 5: Commit** `feat(web): Hộp thư có duyệt tại chỗ và lượt chạy lỗi; các trang cũ trong khuôn trang Paperclip`.

---

### Task 15: Giấy phép và tài liệu

**Files:**
- Modify: `THIRD-PARTY-NOTICES.md`:
  - Dòng `paperclipai/paperclip` thêm câu phạm vi mới: "Thêm từ đợt giao việc kiểu Paperclip (12/2026, commit `e77fbbee`): biểu tượng trạng thái và ưu tiên, hộp Giao việc mới, phím tắt `C`, danh sách và bảng kéo thả phiếu, trang một phiếu và khung bình luận, cột thuộc tính, trang nhân sự và 4 biểu đồ 14 ngày, ô số Tổng quan, sơ đồ tổ chức, trang Dự án và Mục tiêu, thanh bên, thanh dưới điện thoại trong `portal-v2`; mỗi tệp ghi nguồn ở dòng đầu".
  - Bỏ dòng `usekaneo/kaneo`, vì `KanbanBoard.tsx` đã xoá ở Task 6. Bỏ chữ "kaneo" ở dòng đầu `PortalV2App.tsx`.
- Modify: `docs/30-giao-dien-3-cot-va-chat-2-lan.md`: thêm "## C. Giao diện kiểu Paperclip (kế hoạch 3)" gồm:
  - bản đồ trang và nguồn Paperclip của từng tệp (lấy từ `TEP_CHUYEN_THE`);
  - các quyết định ở đầu kế hoạch này;
  - các đường `/api/v6` mà web dùng.
- Modify: `docs/22-tach-code-va-ban-cai.md`: một dòng tiến độ "Kế hoạch 3 giao việc kiểu Paperclip: giao diện (chưa đóng gói)", kèm số test web.
- Test: `test/portalV2BanQuyen.test.ts` (thêm kiểm).

**Interfaces:**
- Consumes: `TEP_CHUYEN_THE` đã đủ từ các task trước.
- Produces: không có mã mới.

- [ ] **Step 1: Viết test hỏng**, thêm vào `portalV2BanQuyen.test.ts`:
  - `ghi_chu_ban_quyen_co_pham_vi_moi`: `THIRD-PARTY-NOTICES.md` chứa `e77fbbee` và "giao việc kiểu Paperclip"; vẫn còn nguyên đoạn "MIT License" và "Copyright (c) 2025 Paperclip AI".
  - `khong_con_kaneo`: không tệp nào trong `src/portal-v2` chứa `kaneo` thì `THIRD-PARTY-NOTICES.md` không có `usekaneo/kaneo`.
- [ ] **Step 2: Chạy test, phải hỏng.**
- [ ] **Step 3: Sửa ba tài liệu và dòng đầu `PortalV2App.tsx`.**
- [ ] **Step 4: Chạy lại, phải qua.**
- [ ] **Step 5: Commit** `docs: phạm vi chép Paperclip của giao diện mới, tài liệu kế hoạch 3`.

---

### Task 16: Kiểm cuối, đóng gói và chạy thử trên bản sao all1 (danh sách kiểm)

Task này không viết mã mới. Sửa gì phát sinh thì quay lại task sở hữu tệp đó.

- [ ] Ở `webview-ui`: chạy cả bộ `..\node_modules\.bin\vitest.cmd run`, rồi `eslint src`, `tsc -b`, `npm run build`. Tất cả phải qua.
- [ ] Ở `pixel-office\server`: chạy cả bộ `..\node_modules\.bin\vitest.cmd run`, phải qua.
- [ ] Ở `pixel-office`: `node esbuild.js`.
  - `dist\cli.js` chứa `x-vanphong-chu` và `/api/v6/`.
  - Trong `dist\webview` có chữ "Tuần này".

  Đây là hai mốc mà `scripts/package_release.py` kiểm (`PIXEL_BUILD_MARKERS`).
- [ ] `python scripts/package_release.py --dry-run` ở gốc worktree: không báo thiếu mốc dựng.
- [ ] Không nâng số phiên bản trong task này; người điều phối quyết.
- [ ] Chạy thử trên **bản sao** của all1, chỉ sau khi kế hoạch 2 đã gộp và nhánh này đã nhận bản gộp đó. Dựng bản sao theo cách kế hoạch 2 đã dùng (cổng riêng, thư mục nhà riêng); không đụng bản đang chạy. Kiểm bằng mắt:
  - hộp Giao việc mở từ thanh bên, phím `C`, trang Phiếu việc, trang nhân sự ("Giao việc"), trang phiếu ("Thêm việc con");
  - giao cho một chuyên viên thì có "Đã giao <mã>", phiếu hiện ở danh sách; vai đó bắt đầu làm trong 1–2 phút, hoặc có câu "Chưa ai nhận";
  - giao cho CEO kèm 6 dòng thì CEO chia việc con;
  - kéo thẻ sai cột thì thẻ bật về kèm câu giải thích; kéo Chờ xếp → Cần làm thì đánh thức người nhận;
  - bình luận vào phiếu Xong: không tích thì phiếu giữ Xong, tích "Mở lại phiếu" thì về Cần làm;
  - Duyệt / Yêu cầu sửa / Bác bỏ ở Hộp thư và cột Thuộc tính đổi đúng phiếu; nút "Giao Claude Desktop đăng qua Chrome" vẫn gửi lệnh;
  - trang nhân sự có lượt chạy, 4 biểu đồ; Chạy ngay và Tạm dừng có tác dụng;
  - Sơ đồ tổ chức phóng, thu, vừa khung được; thẻ "Luồng giao việc" vẫn chạy;
  - điện thoại: mở link vẫn vào trang chủ shop như cũ; vào khu quản trị thì có thanh dưới bảy nút;
  - PiP 2D/3D và Văn phòng 2D/3D vẫn chạy.
- [ ] Ghi kết quả chạy thử vào `docs/30` phần C, kèm ngày. Commit `docs(30): kết quả chạy thử giao diện kiểu Paperclip trên bản sao all1`.
