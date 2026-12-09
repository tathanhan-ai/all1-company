# Tích hợp ALL1 WorkFlow vào VanPhongAI: cài sẵn, đội tự làm video, tự đăng: thiết kế

Ngày 2026-12-09. Trạng thái: **chờ chủ dự án duyệt**. Chưa sửa code.

Tài liệu gốc, đọc trước khi làm:
- [docs/26](../../26-thiet-ke-video-va-dang-bai.md) mục 5b: đường ALL1 WorkFlow hiện có trong khuôn (skill `bang-canh-flow`, `dung-video-flow`).
- [docs/27](../../27-thiet-ke-fanpage-tu-chay.md): Fanpage tự chạy, vòng tuần, nấc tin cậy, mười hai quyết định.
- [docs/28](../../28-cai-dat-tai-cho-va-thu-tay.md): danh sách việc của người cài đặt tại chỗ.
- Phiếu all1 `tasks/261208-02a.md`: lượt chạy thật đầu tiên của đội trên ALL1 WorkFlow (sáng 08/12), không ra clip nào.
- Phiên Claude "TTA flow" (07–08/12/2026): chủ dự án dùng skill `tta-flow` làm tay ra video chảo Sunhouse 24 giây (có chữ giá, hiệu ứng) và 5 cảnh Uniqlo. Bài học của phiên này ở mục 6.6.

Tên gọi trong tài liệu: **ứng dụng** = ALL1 WorkFlow (tên trên máy: TTA VideoFlow). **MCP** = máy chủ `tta-videoflow`. **Kiểu A** = video nhân vật AI nói tiếng Việt, làm bằng Google Flow trong ứng dụng. **Kiểu B** = video dựng bằng FFmpeg từ ảnh thật, giọng đọc, phụ đề (đường `khung-doc` của docs/26).

## 1. Ý định

Lời chủ dự án trong phiên thiết kế này:

> "tôi muốn tích hợp tta flow về chung với VanPhongAI, tức là khi lần đầu cài trên vps cho khách hàng (chủ doanh nghiệp), tôi sẽ cài và bật sẵn cả workflow sẵn trên vps, và khách hàng chỉ cần thao tác trên web là có thể vận hành 100%"

> "bên app All1 Flow sẽ gánh phần flow rồi"

Đặt cạnh ý định đã chốt ở docs/27 (Fanpage đăng đều mà chủ shop không phải làm, chủ chỉ duyệt), việc cần có là:

1. Người cài đặt đến VPS của khách **một lần**, cài và bật sẵn ứng dụng, MCP và mọi thứ cần để đội làm video bằng Flow.
2. Đội AI tự làm video kiểu A đạt chất lượng như video chảo của phiên TTA flow, rồi đưa vào lô bài tuần. Vai Đăng bài hẹn giờ lên Fanpage.
3. Chủ shop chỉ dùng web (điện thoại hoặc máy tính): duyệt lô bài kèm trần tín dụng, xem video, xem đèn trạng thái. Chủ không mở VPS.

Vì sao bây giờ: khách đầu dự kiến 12–19/12/2026. Sáng 08/12 đội đã chạy thử ALL1 WorkFlow trên all1 và đứt ba lần, trong khi chiều cùng ngày phiên TTA flow làm tay thì ra video tốt. Cần đưa cách làm tay đó vào đội, và cài sẵn ở khách để không phải quay lại.

## 2. Đã chốt với chủ dự án (09/12/2026)

| # | Quyết định |
|---|---|
| 1 | **Hướng C, trộn hai kiểu:** mỗi tuần một video kiểu A cho bài chốt đơn, các video còn lại kiểu B. |
| 2 | **Cài sẵn, bật sau:** lần cài đầu cài, đăng nhập và kiểm đủ. Tuần đầu đội chỉ làm kiểu B. Kiểu A bật từ xa bằng một lần cập nhật, sau khi all1 làm ra vài video Flow đạt. |
| 3 | **Ứng dụng gánh phần chạy Flow:** đội gọi thẳng công cụ của MCP. VanPhongAI không viết bộ điều phối Flow riêng, chỉ thêm vài chốt mỏng bằng mã (mục 6.3–6.5). |
| 4 | **Video trên 9,5 MB:** chủ dự án báo phía đăng bài đã có cách tải tệp lớn hơn (cách cửa sổ bật lên, thử thật 19,9 MB ngày 08/12, ghi ở `C:\Code\research_notes\Đăng ảnh video Fanpage qua Chrome\thu_that_08-12-2026.md`). Ngày 09/12 mã trên mọi nhánh vẫn chặn ở 9,5 MB (`bai_tuan.TEP_TOI_DA`, `office_hook._CHROME_TEP_TOI_DA`). Thiết kế này dùng cách đó khi đã gộp; chưa gộp thì nén bản đăng xuống 9,5 MB như hiện nay. |
| 5 | **Cài ứng dụng:** người cài đặt tự cài ALL1 WorkFlow và MCP bằng tay khi cài cho khách ("tôi sẽ là người cài 2 cái luôn"). VanPhongAI không tự cài ứng dụng, chỉ nối vào và kiểm. |
| 6 | **Trần tín dụng thường trực:** chủ shop đặt một con số mỗi tuần một lần lúc bật kiểu A, sửa trên web bất cứ lúc nào. Thay cho "duyệt trần mỗi tuần cùng lô" của docs/27 quyết định 5, vì tín dụng đã tiêu trước lúc duyệt lô. |
| 7 | **Ảnh nhân vật ứng viên:** chạy cảnh thử quay cận mặt bằng công cụ chạy bảng cảnh, lấy khung đầu làm ảnh nhân vật. Không nới luật cấm `flow_run_tool`. |

Ý định docs/27 vẫn giữ: chủ không duyệt thì không đăng; bài có giá là bài đỏ (quyết định 12); chỉ Fanpage; không TikTok, Zalo, quảng cáo.

## 3. Mục tiêu, không làm, thất bại dù chạy được

**Mục tiêu**

- G1. Sau lần cài đầu (người cài tự cài ứng dụng, VanPhongAI nối vào), kiểm `ai-office video check-env --muc flow` báo đủ: ứng dụng chạy ở chế độ cửa sổ, đã bật Tự động hóa, có dự án mở, Google Flow đã đăng nhập, MCP đăng ký cho cả Claude Code và Claude Desktop.
- G2. VPS khởi động lại thì ứng dụng tự mở lại, không cần ai vào VPS.
- G3. Web có đèn ALL1 WorkFlow và nút "Khởi động lại ALL1 WorkFlow". Chủ shop đọc được đèn bằng lời thường.
- G4. Khi kiểu A đã bật: mỗi tuần đội tự làm một video kiểu A từ thông tin sản phẩm thật của shop, đưa vào lô bài tuần với tệp đã nghiệm thu. Chủ không gõ lệnh, không viết prompt.
- G5. Tín dụng Flow không bao giờ vượt trần tuần chủ đã duyệt, và mã chặn điều này chứ không phải lời dặn.
- G6. Video kiểu A được hẹn giờ lên Fanpage qua vai Đăng bài như mọi bài khác.

**Không làm**

- Không viết lại phần chạy Flow (nạp, chạy, thử lại, chờ, xuất): ứng dụng làm.
- Không đọc mã nguồn, tệp cài đặt của ứng dụng và MCP (rules của ứng dụng cấm). Mọi việc với ứng dụng đi qua công cụ MCP.
- Không cài ba skill TTA (`tta-flow`, `autovideo` bản TTA, `humanizer`) ở mức máy trên VPS của khách. VPS phát triển này giữ nguyên vì chủ dự án đang dùng `tta-flow`.
- Không đổi đường kiểu B, không đổi phần giao việc kiểu Paperclip đang làm ở phiên song song.
- Không đăng ngay; vẫn hẹn giờ trên Business Suite.

**Thất bại dù chạy được**

- Một lượt chạy Flow tốn tín dụng mà không có trần đã duyệt cho tuần đó.
- Một cảnh bị tạo hai lần vì đội chạy lại khi cảnh đang ở trạng thái "chưa rõ".
- Chủ shop phải mở Remote Desktop để làm một việc thường ngày (đăng nhập lại Google là ngoại lệ, mục 6.2).
- Video lên Fanpage với giá đã hết hạn, hoặc thiếu dòng "Video có sử dụng AI".
- Video của bài này bị nối vào đuôi video bài khác (chuyện đã xảy ra ở dự án ND-01 Flow).

## 4. Ràng buộc đã biết

| Ràng buộc | Bằng chứng | Hệ quả |
|---|---|---|
| Ứng dụng dựng trên Concat (AGPL-3.0); `server/LICENSE` của MCP là AGPL-3.0; Slint GPL-3.0 | docs/26 mục 5b | Cài cho khách là phân phối: phải kèm cách lấy mã nguồn tương ứng. Ứng dụng là của chủ dự án nên chủ dự án tự lo phần này. Người cài tự cài ứng dụng (quyết định 5); gói VanPhongAI không chứa nhị phân nào của TTA |
| Các công cụ `flow_*` chỉ chạy ở chế độ `window`: ứng dụng mở cửa sổ, đang ở trong một dự án, đã bật Tự động hóa | `videoflow_version`, rules ứng dụng | Ứng dụng phải chạy trong phiên Windows đang đăng nhập, như Claude Desktop |
| Ứng dụng chỉ ghi tệp xuất trong `C:\Users\<người dùng>` | Phiếu 261208-02a lượt 3: `...is outside where this API writes (\\?\C:\Users\Administrator) (code: refused)` | Thư mục công ty (`C:\CongTyAI\…`) nằm ngoài: cần bước chép về |
| Mọi đoạn chat trong thư mục công ty chạy dưới hồ sơ CEO (`"agent": "ceo"`), mà `ceo.md` chặn `mcp__tta-videoflow__*` và `Bash` | `.claude/settings.json` của all1; `templates/agents/ceo.md` dòng 4 | Chỉ tác vụ con `san-xuat` gọi được công cụ ứng dụng, **nếu** tác vụ con thấy công cụ MCP khi hồ sơ chính chặn. Chưa kiểm (docs/26 ghi rõ). Lượt chạy sáng 08/12 gọi công cụ thẳng từ đoạn chat chỉ vì lúc đó `ceo.md` chưa có dòng chặn (dòng chặn có từ 10:15 cùng ngày), nên không chứng minh được gì. Phải thử trước (mục 9, việc S1) |
| `creditsLeft` luôn `null` | Mọi lượt `flow_get_plan` ngày 07–08/12 | Sổ tín dụng chỉ đếm được theo `estimatedCredits` và `creditCap`, không theo số dư thật |
| `flow_run_plan` chạy mọi cảnh chưa làm, không chọn riêng một cảnh | Phiếu 261208-02a, nhật ký 08:58 | Muốn thử một cảnh thì bảng chỉ được có cảnh đó |
| Lượt chạy có thể dừng giữa chừng, cảnh ở trạng thái `unknown` (có thể đã tốn tín dụng) | 261208-02a lượt 4, 5; phiên TTA flow "Đã dừng. Xong 1/5 cảnh" | Không bao giờ chạy lại cảnh `unknown` trước khi xem thư viện Flow |
| Lệnh xuất có thể báo dừng ở 75% trong khi vẫn đang chạy | Phiên TTA flow, lần xuất video có chữ | Kiểm tệp trên đĩa (kích thước không đổi, `ffprobe` đọc được) trước khi bấm xuất lại |
| Rules ứng dụng: lời thoại cảnh 8 giây **32–35 âm tiết**; skill `bang-canh-flow` đang ghi 25–28 | `mcp_rules` điều 12; `bang-canh-flow` bước 3 | Theo rules ứng dụng. Phiên TTA flow dùng 32–34 âm tiết, chưa nghe kiểm vì máy thiếu whisper |
| Thiếu ô `characters` thì ứng dụng đổi nhãn `NV1:` thành `presenter:` và không có giọng | 261208-02a lượt 1, 2 | Bảng cảnh kiểu A luôn có nhân vật kèm ảnh và giọng |
| Ba skill TTA ở `~/.claude/skills` thắng skill cùng tên của công ty; `autovideo` bản TTA không có `disable-model-invocation` | docs/26 mục 5b | Trên VPS này all1 vẫn bị ảnh hưởng. Chặn bằng hook (mục 6.5) |
| Bật Tự động hóa thì chương trình khác trên máy cũng điều khiển được ứng dụng bằng tài khoản Flow đang đăng nhập | `ceo.md` bước 15 | Chủ dự án chọn bật sẵn. Ghi rủi ro này vào thẻ bàn giao cho khách |
| Phiên song song đang đổi lõi phiếu sang kiểu Paperclip (`docs/superpowers/specs/2026-12-09-giao-viec-kieu-paperclip-design.md`, nhánh `giao-viec-paperclip`) | Phạm vi của họ loại trừ `portal-v2/features/chu`, `so_duyet`, `vong_tuan`, chốt Chrome | Phần skill ghi phiếu làm sau khi lõi phiếu mới gộp. Phần cài đặt, đèn, sổ tín dụng không đụng họ |

## 5. Phương án đã cân nhắc

**Cài đặt.** Người thiết kế đề xuất cho bộ cài VanPhongAI chạy bộ cài của TTA. Chủ dự án chọn tự cài ứng dụng và MCP bằng tay tại chỗ (quyết định 5): VanPhongAI chỉ nối vào và kiểm. Cách này cũng tránh việc VanPhongAI phải biết bên trong gói TTA (rules ứng dụng cấm) và không đụng AGPL trong gói VanPhongAI. Bỏ cách chép nhị phân ứng dụng vào gói VanPhongAI vì vướng AGPL và làm gói nặng.

**Đội điều khiển Flow.**

| | Cách 1 có chốt (chọn) | Cách 2: mã điều phối | Cách 3: mã tự viết prompt |
|---|---|---|---|
| Làm gì | Tác vụ con `san-xuat` gọi thẳng công cụ MCP; VanPhongAI thêm chốt tiền ở hook, công cụ chép tệp, đèn | Máy chủ Python tự nạp, chạy, chờ, xuất; AI chỉ làm bảng cảnh và soi khung | Như cách 2, prompt cũng do mã gọi Claude API |
| Được | Ít việc; ứng dụng đã gánh độ bền của lượt chạy | Độ bền nằm trong mã VanPhongAI | Không cần đoạn chat |
| Mất | Phụ thuộc tác vụ con thấy công cụ MCP (thử S1) | Làm lại việc ứng dụng đã làm | Cần khoá API trả tiền riêng |
| Kết luận | **Chủ dự án chọn** ("bên app All1 Flow sẽ gánh phần flow rồi") | Bỏ | Bỏ |

**Phương án dự phòng nếu thử S1 thất bại** (tác vụ con không thấy công cụ MCP khi hồ sơ chính chặn): bỏ `mcp__tta-videoflow__*` khỏi `disallowedTools` của `ceo.md`, thay bằng chốt hook chỉ cho phiên của vai `san-xuat` (theo sổ phiên, như cách chốt Chrome xác định vai Đăng bài). Người làm ghi kết quả S1 vào mục 12 rồi chọn.

## 6. Thiết kế

### 6.1 Cài đặt tại chỗ (giai đoạn 1, trước khách đầu)

**Ai cài ứng dụng.** Người cài đặt (chủ dự án) tự cài ứng dụng ALL1 WorkFlow và gói MCP của TTA bằng tay tại chỗ, như đang làm trên VPS này (quyết định 5). VanPhongAI **không** chạy bộ cài của TTA và không cần biết bên trong gói.

**Phần của VanPhongAI.** `deploy/windows-vps/cai-dat.ps1 -Phan videoflow` vẫn không cài ứng dụng, nhưng sau khi người cài đã cài xong thì làm thêm phần nối vào VanPhongAI rồi kiểm:

1. Kiểm MCP đã đăng ký cho Claude Code: thiếu mục `mcpServers.tta-videoflow` trong `~/.claude.json` thì thêm đúng khai báo như phiên TTA flow đã làm (`type: stdio`, `command: %USERPROFILE%\TTA-VideoFlow-MCP\tta-videoflow-mcp.exe`, `args: ["auto"]`), có bản sao lưu. Thiếu ở `claude_desktop_config.json` thì chỉ báo, không sửa (bộ cài của TTA lo).
2. Nếu bộ cài TTA đã chép skill vào `~/.claude/skills/{tta-flow,autovideo,humanizer}`: trên máy khách thì dời ba thư mục sang `%USERPROFILE%\.ai-office\luu-tru\skill-tta-<ngày>\` và in một dòng. Tham số `-GiuSkillTta` để giữ (máy của chủ dự án).
3. Lấy đường dẫn tệp chạy của ứng dụng để watchdog mở lại: đọc đích của lối tắt "TTA VideoFlow" trong Start Menu (không đọc thư mục cài đặt); không thấy thì nhận tham số `-AppVideoflow <đường dẫn .exe>` do người cài đưa. Ghi vào `<AI_OFFICE_HOME>\config\videoflow.json`.
4. Tạo thư mục làm việc của ứng dụng: `%USERPROFILE%\VanPhongAI-Flow\<mã công ty>\` (trong vùng ứng dụng ghi được), gồm `du-an\` (mỗi video một dự án) và `xuat\`. Tạo dự án nền `du-an\nen` bằng `project_create` qua `all1_workflow.py` (hàm riêng của bộ cài), hoặc người cài tạo tay trong ứng dụng; người cài mở dự án này trong cửa sổ.
5. Ghi `company.json`: `"video_flow": {"kieu_a": false, "thu_muc": "<đường dẫn bước 4>"}`. `kieu_a` mặc định `false` (quyết định 2).

**Tự mở lại.** Tác vụ `AI-Office-Desktop` (watchdog 2 phút, kiểu Interactive, `register-tasks.ps1` số 8) thêm việc: ứng dụng không chạy thì mở lại. Mở lại xong mà `videoflow_version` không có `openProject` thì gọi `project_open` vào dự án gần nhất trong thư mục bước 4. Riêng watchdog được gọi thêm `project_open` ngoài ba công cụ chỉ đọc của `all1_workflow.py` (hàm riêng `mo_du_an`, test ghim chỉ watchdog dùng). Ứng dụng có tự nhớ dự án cuối hay không: thử khi làm (việc S2). VPS cần tự đăng nhập Windows (`tu-dang-nhap.ps1`, đã có) để watchdog chạy sau khi khởi động lại; danh sách việc của người cài đặt đã có bước này cho Claude Desktop.

**Người cài làm tay tại chỗ** (thêm vào docs/28 mục 1):

- Cài ứng dụng ALL1 WorkFlow và gói MCP của TTA (trước khi chạy `cai-dat.ps1 -Phan videoflow`).
- Bật Cài đặt > Tự động hóa > Script và ứng dụng. Giải thích với chủ shop rủi ro ở mục 4 (một câu, đã viết sẵn trong docs/28).
- Chủ shop tự gõ mật khẩu đăng nhập Google Flow bằng tài khoản Google AI Plus đứng tên shop (docs/27 bảng chi phí). AI và người cài không gõ mật khẩu.
- Chạy `ai-office video check-env --muc flow --thu`: phải xanh hết, gồm `flow_status.loggedIn: true`.

**Kiểm.** `check-env --muc flow` thêm: ứng dụng đang chạy, chế độ `window`, có `openProject`, `flow_status.loggedIn`, thư mục bước 4 ghi được, skill TTA không còn ở mức máy (máy khách). Để đọc trạng thái ứng dụng, VanPhongAI thêm mô-đun `ai_office/all1_workflow.py` với một trình khách MCP tối giản: chạy `tta-videoflow-mcp.exe auto` qua stdio, gửi `initialize` rồi `tools/call` cho đúng ba công cụ chỉ đọc `videoflow_version`, `flow_status`, `flow_get_plan`. Mô-đun này không gọi công cụ nào khác (test ghim danh sách).

### 6.2 Đèn và nút trên web (giai đoạn 1)

- `GET /api/v5/chu/den` (`den_trang_thai.py`) thêm trạng thái ALL1 WorkFlow, đọc từ lần kiểm gần nhất của người gác (`vong_tuan` bước `gac`, mỗi 30 phút, gọi `all1_workflow.trang_thai()`):
  - `phuc_vu`: ứng dụng chạy, chế độ cửa sổ, đã đăng nhập. Không đổi màu đèn.
  - `mat_ket_noi`: ứng dụng không phục vụ hai lần kiểm liền nhau. Đèn đỏ khi `kieu_a` bật và tuần này còn video kiểu A chưa làm; còn lại vàng.
  - `can_dang_nhap`: `loggedIn` là `false`. Đèn đỏ như trên. Báo người cài đặt qua `thong_bao` (kênh người cài đặt).
  - `chua_cai`: không có MCP. Không hiện cho chủ shop; chỉ báo người cài đặt.
- Lời cho chủ shop qua bộ lọc `thong_bao.loi_ky_thuat` (không từ kỹ thuật). Ví dụ: "Ứng dụng làm video đang tắt, em đang mở lại" / "Cần đăng nhập lại tài khoản Google làm video, anh {tên người cài đặt} đã được báo".
- `POST /api/v5/chu/khoi-dong-lai-workflow` (chỉ chủ, tiêu đề `X-VanPhong-Chu` như các nút chủ khác): ghi tệp cờ `<AI_OFFICE_HOME>\state\khoi-dong-lai-workflow.json` (giờ bấm, người bấm). Watchdog `AI-Office-Desktop` thấy cờ thì đóng và mở lại ứng dụng trong phiên Windows (ngoài vùng chứa MSIX của Claude Desktop, bài học VPS-07), rồi xoá cờ và ghi kết quả. Không dùng lệnh `he_thong`, vì lệnh đó đi vào đoạn chat Trực ban chứ không tới tác vụ lịch. Không cho bấm lại trong 5 phút.
- Đăng nhập lại Google: web không làm được. Cách xử lý giống Facebook (docs/27 quyết định 9): người cài đặt hướng dẫn chủ shop dùng ứng dụng điều khiển từ xa trên điện thoại, chủ shop tự gõ mật khẩu. Đây là việc duy nhất nằm ngoài "100% trên web".

### 6.3 Trần tín dụng tuần (giai đoạn 2)

- **Bảng mới** `flow_tin_dung` trong `office_brain.db` (mô-đun `ai_office/tin_dung_flow.py`): một dòng mỗi tuần (`tuan` = thứ Hai, `tran`, `nguon_duyet`, `luc_duyet`), và bảng `flow_luot_chay` (`tuan`, `ma_phieu`, `credit_cap`, `estimated`, `luc`, `ket_qua`, `phien`).
- **Trần thường trực** (quyết định 6): lúc bật kiểu A, web hiện thẻ "Video nhân vật: tối đa N tín dụng mỗi tuần", N gợi ý 150 (một video 3 cảnh dự toán khoảng 72, cộng một lần làm lại cả 3 cảnh). Chủ bấm đồng ý là ghi trần; trần giữ nguyên các tuần sau. Chủ hạ, tăng hoặc đặt 0 trên web bất cứ lúc nào bằng cú bấm của chủ (tiêu đề `X-VanPhong-Chu`); mỗi lần đổi ghi một dòng mới, không sửa dòng cũ.
- **Tuần tính trần** là tuần lịch lúc tiêu tín dụng (thứ Hai 00:00 đến Chủ nhật 23:59 giờ Việt Nam, `VN_TZ`), không phải tuần của lô đăng. Lý do: video của lô tuần sau làm từ thứ Sáu đến Chủ nhật tuần này và phải xong trước 17:00 Chủ nhật (mã băm bài tính cả tệp), nên tín dụng tiêu trước khi chủ duyệt lô.
- Thẻ duyệt lô Chủ nhật chỉ hiện "Video nhân vật tuần này đã dùng X/N tín dụng", không có ô duyệt trần.
- Lượt tạo ảnh nhân vật ứng viên (mục 6.4 bước 0) cũng tính vào trần của tuần đó.
- **Chốt ở hook**: `PreToolUse` cho `mcp__tta-videoflow__flow_run_plan` và `mcp__tta-videoflow__flow_redo_scene`:
  - từ chối khi `company.json` `video_flow.kieu_a` là `false`;
  - từ chối khi không phải phiên của vai `san-xuat` (sổ phiên, như chốt Chrome);
  - với `flow_run_plan`: hook tự đọc `estimatedCredits` hiện tại bằng `all1_workflow.ke_hoach()` (công cụ chỉ đọc `flow_get_plan`), không tin con số do AI đưa. Từ chối khi tuần này không có trần, khi `creditCap` thiếu hoặc lớn hơn `estimatedCredits` + 30, hoặc khi `estimatedCredits` lớn hơn phần trần còn lại. Phần còn lại = trần trừ tổng `estimated` các lượt đã cho phép trong tuần. Trừ theo dự toán chứ không theo `creditCap`: nếu trừ theo `creditCap` (dự toán + 30) thì lề 30 của lượt đầu ăn hết phần dư và đội không bao giờ tự làm lại được cảnh nào (người đọc thử chỉ ra). Ứng dụng không báo số đã dùng thật, nên dự toán là con số tốt nhất có;
  - không đọc được `flow_get_plan` (ứng dụng không phục vụ) thì từ chối;
  - `flow_redo_scene` không có `creditCap` và tự nó không tốn tín dụng (chỉ đưa cảnh về hàng chờ; lượt `flow_run_plan` sau mới tốn và bị chốt như trên). Hook chỉ chặn nó khi cảnh đang `unknown` mà phiếu chưa ghi chủ đã xem thư viện Flow (mục 6.4 bước 4.5);
  - cho phép thì ghi một dòng `flow_luot_chay`.
- `flow_run_tool` bị chặn cho mọi vai (đã có trong rules ứng dụng; thêm vào hook cho chắc).
- Luật chung mục 9 và `ceo.md` bước 15 đổi: không còn "mỗi lượt một lời duyệt"; trong trần tuần thì đội tự chạy.

### 6.4 Đội làm video kiểu A (giai đoạn 2)

**Bước 0, một lần khi bật kiểu A (không phải lúc cài): chọn nhân vật** (quyết định 7).

1. Media viết 3 mô tả nhân vật khác nhau (người Việt, tuổi, tóc, trang phục hợp ngành hàng của shop, không giống người thật nào) theo `autovideo/references/13-anh-nhan-vat-chan-that.md`.
2. Sản xuất video chạy 3 cảnh thử, mỗi cảnh 8 giây: quay cận mặt, nhân vật nói một câu chào giới thiệu shop (32–35 âm tiết), để chủ thấy cả mặt lẫn giọng. Mỗi ứng viên một dự án hoặc một lượt nạp riêng, vì `flow_run_plan` chạy mọi cảnh chưa làm. Khoảng 24 tín dụng mỗi ứng viên, tính vào trần tuần (hook chốt như mọi lượt). Bảng cảnh thử chưa có ảnh nhân vật: ứng dụng có nhận mục `characters` không có ảnh (để chọn giọng) hay không thì thử khi làm (việc S3); không nhận thì nạp không có nhân vật, chấp nhận nhãn `presenter:` riêng cho cảnh thử.
3. Web hiện 3 ứng viên (khung đầu và clip 8 giây). Chủ shop chọn một, hoặc bấm "Làm thêm 3 người khác" (trong trần).
4. Khung đầu của ứng viên được chọn (ảnh `flow-frames` của cảnh, chép về `dau-vao/nhan-vat/`) thành ảnh chân dung NV1. Giọng chọn từ `voices` của `flow_get_plan` cho khớp giọng chủ vừa nghe. Ghi vào dòng "Nhân vật do AI tạo" của `wiki/kenh-tai-nguyen.md` kèm lời chọn của chủ. Mọi video kiểu A sau dùng lại nhân vật này.

**Mỗi tuần:**

1. **Kế hoạch (thứ Sáu, `lap-ke-hoach`):** khi `kieu_a` bật, ô Thứ Sáu 11:30 ("hàng về hoặc ưu đãi", bài đỏ duy nhất của tuần mẫu) thành "video chốt đơn kiểu A". Video kiểu A có giá và có người do AI tạo nên luôn đỏ (`rui_ro.ep_mau`); đặt vào ô đỏ sẵn có thì tuần vẫn đúng một bài đỏ như `TUAN_MAU`, `vong_tuan.py` và docs/27. Ô "video lai" Thứ Ba giữ nguyên (kiểu B). Bài này ghi thêm vào `lo-bai.json`: `duong_dung: "flow"`, `san_pham` (tên, giá, nguồn giá, ngày hết hạn giá `gia_het_han`), `du_toan_tin_dung`. Sản phẩm lấy từ bảng sản phẩm thật của shop; không bịa công dụng, giá (rules ứng dụng điều 8; luật chung).
2. **Content:** viết lời 3 cảnh × 8 giây (24 giây) theo dạng "nhân vật nói trước camera + giới thiệu sản phẩm" của `autovideo` (như phương án C của phiên TTA flow), **32–35 âm tiết mỗi cảnh**, số viết bằng chữ, giá đọc đúng giá trong `san_pham`.
3. **Media (`bang-canh-flow`):** bảng cảnh có nhân vật NV1 (ảnh bước 0, giọng đã chọn, `dialect` theo `wiki/kenh-tai-nguyen.md`), `productImages` là ảnh chụp riêng sản phẩm không có người mẫu (ảnh shop, hoặc ảnh trang sản phẩm như cách phiên TTA flow lấy ảnh Uniqlo), câu khoá tóc và trang phục chép y hệt mọi cảnh, khung đầu có mặt NV1 rõ, `imagePrompt` kết thúc "no text, no captions, no logo". Bảng "Chữ dựng sau" ghi các dòng chữ giá, gạch giá cũ, phần trăm giảm, lời kêu gọi, dòng "Giá tham khảo tại … đến ngày …" và dòng "Video có sử dụng AI".
4. **Sản xuất video (`dung-video-flow`, tác vụ con `san-xuat`):**
   1. `mcp_rules`, `videoflow_version` (`window`, có `openProject`), `flow_status` (`loggedIn`).
   2. Tạo dự án riêng cho bài: `project_create(location = <thu_muc>\du-an, name = <ma_bai>)`, khung 1080×1920. Cách chuyển cửa sổ sang dự án mới: thử khi làm (việc S2). Không bao giờ nạp vào dự án đã có cảnh của bài khác. Nếu S2 cho thấy không chuyển được cửa sổ bằng công cụ: dùng chung dự án `nen`, mỗi video một dòng thời gian (timeline) riêng nếu ứng dụng cho tạo qua công cụ; không được thì sau khi video đã xuất và đã chép về công ty, xoá đúng các clip của video đó khỏi dòng thời gian (phiếu ghi sẵn danh sách xoá, đúng luật "chỉ xoá khi được bảo"). Không phương án nào cần người mở VPS.
   3. `flow_set_plan` với bảng cảnh, `flow_get_plan` đối chiếu: nhãn `NV1:` còn nguyên (không thành `presenter:`), có giọng, `errors` rỗng. Ghi `estimatedCredits`.
   4. `flow_run_plan` với `creditCap` = `estimatedCredits` + 30 nhưng không quá phần trần còn lại (hook kiểm). Rồi `flow_wait_plan` lặp tới khi xong, mỗi lần tối đa 1.800 giây.
   5. Lượt dừng giữa chừng: đọc `flow_get_plan` và `flow_downloads_list`. Cảnh `done` giữ nguyên. Cảnh `unknown`: **không chạy lại**; ghi phiếu `KẸT XEM_THU_VIEN_FLOW`, CEO báo chủ (web) xem thư viện Flow. Chủ trả lời "chưa có" thì đội được chạy tiếp (trong trần). Cảnh lỗi rõ ràng: `flow_redo_scene` rồi `flow_run_plan`, trong trần.
   6. Soi khung đầu từng cảnh cạnh ảnh NV1 (ghép ảnh bằng `ffmpeg`, mở bằng Read): mặt, tóc, trang phục, sản phẩm đúng dáng. Lệch nặng thì làm lại đúng cảnh đó, trong trần.
   7. Nghe kiểm lời: `faster-whisper` (phần `video-phan-tich` của bộ cài) so lời đọc với `dialogue`: không lặp câu, không sót câu, đúng giá. Lệch thì làm lại cảnh, trong trần. Máy thiếu whisper: ghi "chưa nghe kiểm", bài sang đỏ để chủ nghe.
   8. Chữ trên hình: `timeline_read`, `title_add` theo bảng "Chữ dựng sau" (phông Bangers cho chữ giá, như video chảo; từ khoá vàng, giá đỏ), gạch giá cũ bằng hình đường thẳng, `preview_frame` ở từng mốc để chữ không che mặt, rồi `project_save`.
   9. Xuất: `flow_export_project` vào `<thu_muc>\xuat\<ma_bai>\`, tên `final-flow`, không ghi đè; `flow_wait_plan`; kiểm tệp trên đĩa (kích thước đứng yên 5 giây, `ffprobe` đọc được). Báo dừng mà chưa có tệp thì chờ thêm, không bấm xuất lại khi ứng dụng còn báo đang xuất.
   10. Chép về công ty bằng công cụ MCP mới `video_nhan_tu_flow(ma_phieu, tep)` (mục 6.5). Rồi `ai-office video qa-delivery` và, khi chưa có đường tải tệp lớn, `ai-office video ban-dang` (≤ 9,5 MB).
5. **Lô bài:** `tep` trỏ tệp đã nghiệm thu; `co_ai: true`; chú thích có "Video có sử dụng AI"; bài có giá là bài đỏ. `bai_tuan.validate` từ chối bài kiểu A khi hôm nay đã qua `gia_het_han`, và `vong_tuan` bước `hen-gio` không hẹn bài có giờ đăng sau `gia_het_han`.
6. **Chủ duyệt (Chủ nhật), Đăng bài hẹn giờ:** không đổi so với docs/27.

### 6.5 Mã mới và mã sửa

| Phần | Tệp | Việc |
|---|---|---|
| Trình khách MCP chỉ đọc | `src/ai_office/all1_workflow.py` (mới) | `trang_thai()`, `ke_hoach()`; chỉ ba công cụ chỉ đọc |
| Sổ tín dụng | `src/ai_office/tin_dung_flow.py` (mới) | bảng, `ghi_tran`, `con_lai`, `ghi_luot` |
| Chốt tiền | `src/ai_office/hooks/office_hook.py` | nhánh `PreToolUse` cho `flow_run_plan`, `flow_redo_scene`, `flow_run_tool` (mục 6.3); nhánh chặn công cụ `Skill` với `tta-flow`, `autovideo`, `humanizer` trong thư mục công ty (bản công ty của `autovideo` đã chỉ cho chủ gõ, nên chặn không mất gì) |
| Chép tệp | `src/ai_office/mcp_server.py` | công cụ `video_nhan_tu_flow(ma_phieu, tep)`: nguồn phải nằm trong `video_flow.thu_muc\xuat\`, đuôi `.mp4`, ≤ 500 MB; đích `thanh-pham/<ma_phieu>/final.mp4`, không ghi đè (thêm số); trả `sha256`, kích thước, thời lượng |
| Đèn, nút | `den_trang_thai.py`, `webapp/chu_routes.py`, `vong_tuan.py` (bước `gac`), trang `portal-v2/features/chu` | mục 6.2 |
| Thẻ trần tuần | `chu_routes.py`, `so_duyet.py` (hoặc `tin_dung_flow.py`), trang chủ | mục 6.3 |
| Lô bài | `bai_tuan.py`, `vong_tuan.py` | khoá mới của bài kiểu A, kiểm `gia_het_han` |
| Bộ cài | `cai-dat.ps1` (`-Phan videoflow`: nối MCP, dời skill TTA, lấy đường dẫn ứng dụng, thư mục làm việc, `company.json`), `_common.ps1`, `register-tasks.ps1` (watchdog), `cap-nhat.ps1` (bật `kieu_a` khi người cài chạy với `-BatKieuA`) | mục 6.1 |
| Chọn nhân vật | `chu_routes.py`, trang chủ (`portal-v2/features/chu`), `tin_dung_flow.py` (thẻ trần lúc bật) | mục 6.4 bước 0, mục 6.3 |
| Kiểm máy | `autovideo/scripts/kiem_moi_truong.py` (`--muc flow`) | mục 6.1 |
| Khuôn | `bang-canh-flow`, `dung-video-flow`, `lich-noi-dung-tuan`, `kich-ban-video-ngan`, `ceo.md` bước 15, `san-xuat.md`, `media.md`, `LUAT-CHUNG.md` mục 9, `DANH-MUC-SKILL.md`, `ban-giao-all1` | mục 6.4, 6.6 |
| Tài liệu | docs/28 mục 1, docs/26 mục 5b và 12, docs/27 mục Video | ghi thay đổi |

### 6.6 Bài học từ phiên TTA flow đưa vào skill

| Bài học | Bằng chứng | Đưa vào |
|---|---|---|
| Luôn có ô nhân vật kèm ảnh và giọng (giọng chọn từ `voices` của `flow_get_plan`, ví dụ Kore cho nữ miền Bắc) | Video chảo: nhãn NV1 giữ nguyên, có giọng | `bang-canh-flow`, `dung-video-flow` |
| Ảnh sản phẩm chụp riêng món đồ, không người mẫu; cắt logo hợp tác; tối đa 8 ảnh | 5 bộ Uniqlo | `bang-canh-flow` |
| Câu tả tóc, trang phục cố định chép y hệt mọi cảnh | NV1 đồng nhất 3 cảnh chảo, 5 cảnh Uniqlo | `bang-canh-flow` |
| Lời 32–35 âm tiết mỗi cảnh 8 giây | rules ứng dụng; 32–34 âm tiết đã chạy | `bang-canh-flow` bước 3, `kich-ban-video-ngan` |
| Mỗi video một dự án | Uniqlo nối sau video chảo ở ND-01 Flow | `dung-video-flow` |
| Soi khung đầu cạnh ảnh nhân vật; ghi lệch (mặt trẻ hơn, bóng người lạ trong gương) | kiem-nv1.jpg của hai video | `dung-video-flow` |
| Chữ giá: một phông Bangers, từ khoá vàng, giá đỏ, gạch giá cũ, sao phần trăm, nút giỏ hàng, chữ ở 20% trên hoặc 25% dưới khung; hiệu ứng mạnh tối đa 3 lần | Video chảo có chữ | `dung-video-flow` bước "Chữ trên hình" (đổi phông Be Vietnam Pro thành Bangers cho chữ giá, giữ Be Vietnam Pro cho chữ thường) |
| Dòng "Giá tham khảo tại … đến ngày …" | Giá MediaMart, giá Uniqlo hết hạn 10/12 | `bang-canh-flow` bảng "Chữ dựng sau" |
| Xuất báo dừng ở 75% nhưng vẫn chạy | Lần xuất có chữ | `dung-video-flow` bước xuất |
| Cảnh `unknown` có thể đã tốn tín dụng; không chạy lại | Clip nhảy C02 | `dung-video-flow`, chốt hook |
| Tránh cảnh có lửa (Flow hay chặn); dùng bếp từ | Video chảo | `bang-canh-flow` |

Video nhảy đổi đồ theo nhịp (video tham chiếu, đường cong tốc độ, khung hình) chưa làm xong ở phiên TTA flow: không đưa vào lần này.

## 7. Lỗi thường gặp và cách xử lý

| Lỗi | Ai thấy | Xử lý |
|---|---|---|
| `TTA VideoFlow is not open or not serving` | Tác vụ con, người gác | Phiếu `KẸT CHO_MAY`; watchdog mở lại; đèn `mat_ket_noi`; sau khi phục vụ lại, đội chỉ đọc `flow_get_plan`, không chạy lại khi có cảnh `unknown` |
| Màn hình Bắt đầu (không có `openProject`) | Tác vụ con | Watchdog mở dự án gần nhất (S2); đội không tự `project_open` khi đang chạy lượt khác |
| `loggedIn: false`, CAPTCHA, xác minh Google | Tác vụ con, người gác | Dừng; đèn `can_dang_nhap`; báo người cài đặt; không đăng nhập hộ |
| `...is outside where this API writes` | Tác vụ con | Không xảy ra nếu xuất vào `<thu_muc>\xuat\`; xảy ra thì `KẸT`, ghi nguyên văn |
| Quá thời gian chờ Google Flow kết xuất (cảnh `unknown`) | Tác vụ con | `KẸT XEM_THU_VIEN_FLOW`, mục 6.4 bước 5 |
| Hook từ chối vì hết trần | Tác vụ con | Bài kiểu A chuyển sang kiểu B tuần này (CEO giao lại), báo chủ trong lô |
| Lời đọc lệch `dialogue` (whisper) | Tác vụ con | Làm lại cảnh trong trần; hết trần thì bài đỏ, chủ nghe trước khi duyệt |
| Giá hết hạn trước giờ đăng | `bai_tuan.validate`, `hen-gio` | Không hẹn; báo chủ "giá đã hết hạn, bài này không đăng" |

## 8. Kiểm thử cần có

- Hook: `flow_run_plan` bị từ chối khi `kieu_a` tắt, khi không phải `san-xuat`, khi không có trần, khi `creditCap` vượt phần còn lại, khi thiếu `creditCap`; cho phép và ghi sổ khi đủ điều kiện; `flow_run_tool` luôn bị từ chối; `Skill` `tta-flow` bị từ chối trong thư mục công ty, cho phép ngoài.
- `video_nhan_tu_flow`: từ chối nguồn ngoài thư mục cho phép, đường dẫn có `..`, đuôi khác `.mp4`; không ghi đè; trả đúng mã băm.
- `all1_workflow`: với máy chủ MCP giả (stdio), đọc đúng ba trạng thái; không gọi công cụ ngoài danh sách (test ghim).
- Sổ tín dụng: trần theo tuần giờ Việt Nam (dùng `VN_TZ`), hạ trần giữa tuần, lượt bị từ chối không trừ trần.
- `bai_tuan.validate` với `gia_het_han`.
- Bộ cài: `-Phan videoflow` với `~/.claude.json` thiếu và đủ mục MCP (có bản sao lưu), lối tắt Start Menu giả và `-AppVideoflow`, `-DryRun`; dời skill TTA; `-GiuSkillTta`.
- Trần thường trực: đổi trần giữa tuần ghi dòng mới; tuần lịch tính đúng ở ranh giới Chủ nhật 23:59 / thứ Hai 00:00.
- Web: đèn đủ bốn trạng thái, lời không có từ kỹ thuật, nút khởi động lại chỉ chủ bấm được và không bấm lại trong 5 phút.
- Thử thật trên all1 (mục 9).

## 9. Thứ tự làm và phụ thuộc

**Giai đoạn 1: trước khách đầu (12–19/12)**

1. Việc thử S2 trên VPS này: ứng dụng có tự mở lại dự án cuối không; `project_create` có chuyển cửa sổ sang dự án mới không; lối tắt Start Menu của ứng dụng tên gì.
2. `cai-dat.ps1 -Phan videoflow` phần nối vào VanPhongAI (mục 6.1), watchdog, `check-env --muc flow` đọc trạng thái qua `all1_workflow.py`.
3. Đèn và nút khởi động lại (mục 6.2).
4. docs/28: thêm việc tại chỗ; thẻ bàn giao ghi rủi ro Tự động hóa.
5. `company.json` `video_flow.kieu_a: false`. Tuần đầu khách chỉ có kiểu B.

**Giai đoạn 2: kiểu A, làm và chạy trên all1 trước**

1. Việc thử S1: trong all1, đoạn chat Sản xuất video giao tác vụ con `san-xuat`; tác vụ con gọi `videoflow_version`. Thấy công cụ thì giữ cách 1 như trên; không thấy thì dùng phương án dự phòng ở mục 5.
2. Sổ tín dụng, chốt hook, `video_nhan_tu_flow`, thẻ trần tuần.
3. Sửa khuôn (mục 6.4, 6.6) **sau khi lõi phiếu kiểu Paperclip đã gộp** (phiên song song, nhánh `giao-viec-paperclip`), để skill ghi phiếu theo khuôn mới.
4. Chạy thật trên all1: một video kiểu A trọn vòng từ kế hoạch tới hẹn giờ trên Trang phụ. Đo tín dụng thật, số lần làm lại, thời gian. Điều kiện bật cho khách: hai video liên tiếp không phải làm lại quá một cảnh, không có cảnh `unknown` bị chạy lại, nghe kiểm đạt.
5. Bật cho khách: người cài chạy `cap-nhat.ps1 -BatKieuA` từ xa; chủ shop duyệt trần tuần đầu và chọn nhân vật trên web.

Phụ thuộc ngoài: đường tải video lớn hơn 9,5 MB của phía đăng bài (quyết định 4). Chưa gộp thì bước 4.10 nén bản đăng.

## 10. Phần để người làm tự quyết

- Tên hàm, cấu trúc bảng chi tiết, cách hiện thẻ trên trang chủ (theo khuôn ba thẻ hiện có).
- Cách hook xác định phiên `san-xuat` (dùng lại cách chốt Chrome đang xác định vai Đăng bài).
- Cách ghép ảnh soi khung, số khung trích.
- Thời gian chờ, số lần thử của trình khách MCP chỉ đọc.
- Câu chữ thông báo cho chủ shop (qua bộ lọc `loi_ky_thuat`).

## 11. Quyết của người thiết kế (chủ dự án xem lại khi đọc)

- Trần thường trực gợi ý 150 tín dụng mỗi tuần; chủ sửa được (mục 6.3).
- Trừ trần theo `estimatedCredits` do hook tự đọc từ ứng dụng, không theo `creditCap` và không theo số AI đưa (mục 6.3).
- `flow_redo_scene` chỉ bị chặn theo trạng thái cảnh; tín dụng bị chốt ở lượt `flow_run_plan` sau đó (mục 6.3).
- Nút khởi động lại đi qua tệp cờ cho watchdog, không qua lệnh `he_thong` (mục 6.2).
- Riêng watchdog được gọi `project_open` (mục 6.1).
- Chủ shop chọn nhân vật AI một lần lúc bật kiểu A, không phải lúc cài (mục 6.4 bước 0).
- Video kiểu A nằm ở ô đỏ Thứ Sáu 11:30, giữ đúng một bài đỏ mỗi tuần (mục 6.4 bước 1).
- `project_create` không chuyển được cửa sổ thì dùng dòng thời gian riêng hoặc xoá clip của video đã xuất (mục 6.4 bước 4.2).
- Dời ba skill TTA khỏi mức máy trên VPS của khách; VPS này giữ (mục 6.1 bước 3).
- Chặn công cụ `Skill` với ba skill TTA trong thư mục công ty (mục 6.5).
- Video kiểu A thay ô "video lai" Thứ Ba trong tuần mẫu (mục 6.4 bước 1).
- Lời 32–35 âm tiết theo rules ứng dụng thay cho 25–28 của skill (mục 4).
- Điều kiện bật kiểu A cho khách (mục 9 giai đoạn 2 bước 4).

## 13. Câu hỏi sau lượt đọc thử (đã trả lời 09/12)

1. Gói cài TTA cài thế nào → người cài tự cài ứng dụng và MCP bằng tay; VanPhongAI chỉ nối vào (quyết định 5, mục 6.1).
2. Trần tín dụng duyệt lúc nào → trần thường trực đặt lúc bật kiểu A, tính theo tuần lịch tiêu tín dụng (quyết định 6, mục 6.3).
3. Tạo ảnh nhân vật ứng viên → cảnh thử quay cận mặt, lấy khung đầu (quyết định 7, mục 6.4 bước 0).

Người đọc thử còn nêu hai điểm, người thiết kế đã tự quyết (mục 11): lề làm lại (trừ trần theo dự toán), ô của video kiểu A (Thứ Sáu).

## 12. Kết quả các việc thử (người làm điền)

| Việc | Kết quả | Ngày |
|---|---|---|
| S1: tác vụ con `san-xuat` thấy công cụ `mcp__tta-videoflow__*` khi hồ sơ CEO chặn | | |
| S2: ứng dụng tự mở dự án cuối; `project_create` chuyển cửa sổ; tên lối tắt Start Menu | chưa thử: chờ chủ dự án đồng ý đóng mở ứng dụng thật trên VPS (ruling R3) | 2026-12-09 |
| S3: `flow_set_plan` nhận mục `characters` không có ảnh (chỉ giọng) cho cảnh thử chọn nhân vật | | |
