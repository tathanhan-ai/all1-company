# Báo cáo nghiên cứu: công ty AI xây dựng thương hiệu (gói `all1-company`)

> Ghi chú: báo cáo này viết cho bản 0.1.0 (6 vai lõi, 8 vai module, 28 skill lõi). Bản 0.2.0 có 10 vai module và 87 skill; xem `06-ra-soat-va-bo-sung.md` và `07-sang-loc-kho-skill.md`.

Ngày khảo sát: 29 tháng 11 năm 2026. Người đọc: chủ dự án và người đem gói đi triển khai cho các thương hiệu.

Báo cáo này gom và đối chiếu kết quả của phiên nghiên cứu đã chốt kế hoạch. Nó không nghiên cứu lại từ đầu. Phần luật trong báo cáo không phải tư vấn pháp lý, cần kiểm văn bản gốc trước khi áp dụng.

Cách đọc ký hiệu nguồn:
- `G` là nguồn gốc: trang chính thức, bài báo khoa học, văn bản luật, repo, tài liệu sản phẩm.
- `T` là nguồn thứ cấp: bài báo, bài tóm tắt.
- Con số đi sau là số thứ tự trong bảng ở mục 12. Bấm vào ký hiệu để mở link.
- Số sao GitHub và phiên bản phần mềm đều ghi tại thời điểm khảo sát, tháng 11 năm 2026.

## 1. Tóm tắt một trang

Năm kết luận dưới đây quyết định thiết kế của gói.

1. **CEO nắm toàn bộ skill, nhân sự chỉ có skill của vai mình.** Trên Claude Code, CEO là phiên chính nên thấy và mở được mọi skill trong thư mục thương hiệu. Mỗi nhân sự được nạp sẵn 3 đến 6 skill của vai và không có công cụ gọi skill khác. Nguồn mạnh nhất: tài liệu agent con của Claude Code [G14](https://code.claude.com/docs/en/sub-agents.md), cùng nghiên cứu cho thấy thư viện skill càng lớn và càng trùng nghĩa thì chọn skill càng dễ sai [G5](https://arxiv.org/abs/2601.04748).
2. **Bắt đầu 6 vai lõi, bật module dần.** Anthropic và OpenAI đều khuyên bắt đầu đơn giản, ít agent [G1](https://www.anthropic.com/engineering/building-effective-agents) [G3](https://developers.openai.com/api/docs/guides/agents/orchestration). Hệ đa agent tốn khoảng 15 lần token so với chat thường [G2](https://www.anthropic.com/engineering/multi-agent-research-system).
3. **Tối đa 2 tầng: CEO, rồi tới nhân sự.** Nhân sự không giao việc cho nhau. Leader là người giữ chuẩn, không phải tầng giao việc thứ ba. Mặc định Claude Code cho agent con lồng tới 3 tầng, nên gói tự chặn bằng cách không cấp công cụ giao việc cho nhân sự [G14](https://code.claude.com/docs/en/sub-agents.md). *Bổ sung 2026-11-30, bản 0.8.0:* theo yêu cầu của chủ, gói chuyển sang ba tầng quyết định (CEO, trưởng phòng, thành viên). Nhân sự vẫn không có công cụ giao việc: trưởng phòng ghi phiếu con, CEO gọi. Xem `02-mo-hinh-va-ma-tran-skill.md` mục 1.
4. **Kiểm ba lớp, có người kiểm độc lập.** Tự chấm, chấm chéo, rồi chủ duyệt. Nghiên cứu MAST xếp lỗi kiểm chứng là một trong ba nhóm lỗi của hệ đa agent [G4](https://arxiv.org/html/2503.13657v3).
5. **Seeding chỉ làm bản minh bạch.** Meta và TikTok cấm tài khoản giả và tương tác giả [G44](https://transparency.meta.com/policies/community-standards/inauthentic-behavior) [G45](https://www.tiktok.com/community-guidelines/en/integrity-authenticity/). Luật Quảng cáo sửa đổi 2025 buộc người chuyển tải quảng cáo cho biết đó là quảng cáo, theo nguồn thứ cấp [T42](https://luatvietnam.vn/linh-vuc-khac/kols-quang-cao-san-pham-can-luu-y-04-quy-dinh-moi-tu-01-01-2026-883-106335-article.html).

Ba điều cần nhớ khi dùng báo cáo:
- Chưa có gì được chạy thử trên máy thật. Nhận định về Claude Code, Pixel Agents, Hermes đều đến từ tài liệu và mã nguồn.
- Phần luật Việt Nam dựa trên bài tóm tắt và kết quả tìm kiếm. Chưa ai đọc toàn văn.
- Vài con số nghiên cứu chưa được đối chiếu trực tiếp. Chúng được ghi "chưa xác minh" ngay tại chỗ.

## 2. Câu hỏi nghiên cứu và cách làm

Sáu câu hỏi:
1. Tổ chức nhiều agent thành một "công ty" thế nào: mấy vai, mấy tầng, ai kiểm ai?
2. "CEO sở hữu toàn bộ skill, nhân sự có skill riêng" làm được bằng cơ chế nào?
3. Skill nghề cho từng vai lấy ở đâu, kết hợp ra sao trên một máy chưa có gì?
4. Seeding và quảng cáo bị luật và nền tảng giới hạn những gì?
5. Chạy trên nền nào: Claude Code, Hermes Agent hay OpenMausBot?
6. Có cách nào xem đội làm việc trực quan, và nối với phần mềm ALL1 ra sao?

Cách làm: bảy nhánh nghiên cứu chỉ đọc, chạy song song, cộng một nhánh phản biện kỹ thuật. Bảy nhánh gồm: OpenMausBot, mô hình tổ chức đa agent, skill và công cụ theo vai, skill có sẵn, văn phòng trực quan, Pixel Agents với app Desktop, bổ trợ ngang Hermes. Agent chính tự kiểm lại các điểm quyết định từ tài liệu gốc.

| Đã đọc | Cách đọc | Độ chắc |
|---|---|---|
| Ebook "Đội quân AI kiếm tiền", 78 trang [G72] | Đọc toàn văn | Cao. Chỉ lấy nguyên tắc, không chép |
| Tài liệu Claude Code [G32](https://code.claude.com/docs/llms.txt) | Tải bản Markdown của hơn 20 trang, đọc trực tiếp | Cao |
| Hermes Agent | README, 4 trang tài liệu, 2 file tài liệu trong repo | Cao |
| OpenMausBot | Bản toàn văn tài liệu, file tài liệu và một phần mã nguồn | Cao, nhưng sản phẩm đổi gần như hằng ngày |
| Bài của Anthropic và OpenAI, tài liệu Paperclip, hai bài arXiv | Mở trang gốc qua công cụ tóm tắt trang | Khá. Có một lớp tóm tắt ở giữa |
| Luật Việt Nam, chính sách Meta và TikTok | Kết quả tìm kiếm và một bài tóm tắt | Trung bình. Chưa đọc toàn văn |
| Repo trên GitHub | Số sao và giấy phép qua API GitHub, README, cây file | Cao về số liệu. Chưa chạy thử repo nào |
| Hệ sinh thái ALL1 | Mở trang chính thức. Phần mềm trên máy chỉ xem ở mức cấu trúc, không đọc thông tin bí mật | Đủ để đề xuất chuẩn kết nối |

Tóm lại về mức kiểm:
- **Kiểm trực tiếp trên nguồn gốc:** tài liệu Claude Code, Hermes Agent, OpenMausBot, số liệu và README của các repo.
- **Nguồn gốc nhưng qua một lớp tóm tắt:** bài của Anthropic và OpenAI, tài liệu Paperclip, hai bài arXiv.
- **Chỉ nguồn thứ cấp hoặc kết quả tìm kiếm:** luật Việt Nam, chính sách Meta và TikTok, vài con số nghiên cứu.

Giới hạn của đợt nghiên cứu:
- Công cụ thu thập web hết hạn mức giữa chừng. Phần sau dùng tìm kiếm và tải trực tiếp.
- Không cài và không chạy thử phần mềm nào.
- Bộ skill Việt: lúc lập kế hoạch mới đọc kỹ 2 skill. Khi viết gói mới tải các skill liên quan về để phỏng theo (hơn 80 file của cả bốn kho, tính tới lúc viết báo cáo).
- Khi viết báo cáo, các điểm về Claude Code ở mục 7 được đối chiếu lại với bản tài liệu đã tải. Mọi link trong mục 12 được mở thử lại. Một link bị trang từ chối công cụ tự động, có ghi trong bảng.

## 3. Mô hình tổ chức đa agent

**Kết luận:** một CEO điều phối, 6 vai lõi lúc đầu, tối đa 2 tầng, mỗi việc bàn giao bằng một file. CEO thấy mọi skill. Nhân sự chỉ mang skill của vai.

### 3.1 Bắt đầu ít agent

- Anthropic khuyên chọn giải pháp đơn giản nhất, chỉ thêm độ phức tạp khi cần. Có khi không cần dựng hệ agent [G1](https://www.anthropic.com/engineering/building-effective-agents).
- OpenAI viết: "Start with one agent whenever you can." Chỉ thêm agent chuyên môn khi nó cải thiện rõ một trong bốn thứ: tách năng lực, tách chính sách, độ rõ của lời nhắc, khả năng đọc lại dấu vết [G3](https://developers.openai.com/api/docs/guides/agents/orchestration).
- Tài liệu agent teams của Claude Code khuyên bắt đầu với 3 đến 5 thành viên [G13](https://code.claude.com/docs/en/agent-teams.md).
- Suy ra: bật ngay 11 đến 15 nhân sự là đi ngược lời khuyên của cả ba nguồn. Ebook cũng khuyên chỉ thêm bot khi đã tin được kết quả của bot đầu tiên [G72]. Gói bật 6 vai lõi, các vai còn lại là module.

### 3.2 Người điều phối và người làm

- Anthropic mô tả mẫu người điều phối và người làm: một agent dẫn đầu chia việc, các agent con chạy song song rồi trả kết quả [G1](https://www.anthropic.com/engineering/building-effective-agents) [G2](https://www.anthropic.com/engineering/multi-agent-research-system).
- Lời giao việc mơ hồ gây trùng việc và bỏ sót. Mỗi agent con cần bốn thứ: mục tiêu, dạng đầu ra, hướng dẫn về công cụ và nguồn, ranh giới việc [G2](https://www.anthropic.com/engineering/multi-agent-research-system). Trong gói, bốn thứ này nằm trong phiếu việc.
- OpenAI tách hai kiểu. Kiểu chuyển giao: agent chuyên môn nhận hẳn cuộc trò chuyện. Kiểu agent làm công cụ: người quản lý gọi agent chuyên môn rồi tự tổng hợp câu trả lời cuối [G3](https://developers.openai.com/api/docs/guides/agents/orchestration). Gói theo kiểu thứ hai, vì chủ chỉ làm việc với CEO.
- Hệ đa agent không hợp với việc cần chung ngữ cảnh hoặc phụ thuộc chặt giữa các agent [G2](https://www.anthropic.com/engineering/multi-agent-research-system). Gói tách các việc không phụ thuộc nhau và bàn giao bằng file.
- Anthropic cho agent con lưu kết quả ra ngoài rồi chỉ trả về tham chiếu gọn [G2](https://www.anthropic.com/engineering/multi-agent-research-system). Hai nguồn sau mới đọc qua kết quả tìm kiếm: Cognition khuyên chia sẻ dấu vết đầy đủ thay cho lời nhắn tóm tắt [G10](https://cognition.ai/blog/dont-build-multi-agents); LangChain đo thấy người điều phối kể lại làm giảm chất lượng [G11](https://blog.langchain.com/benchmarking-multi-agent-architectures). Vì vậy CEO chuyển nguyên file cho chủ và cho người chấm, không kể lại.

### 3.3 Chi phí token

- Anthropic: một agent dùng khoảng 4 lần token so với chat. Hệ đa agent dùng khoảng 15 lần [G2](https://www.anthropic.com/engineering/multi-agent-research-system). Con số đo trên hệ nghiên cứu của chính Anthropic. Với gói này chỉ nên hiểu là bậc độ lớn.
- Paperclip: agent thức dậy mỗi 15 phút tốn khoảng 4 lần số lượt gọi so với mỗi giờ [G8](https://docs.paperclip.ing/guides/board-operator/costs-and-budgets).
- Hệ quả: ít vai, lịch chạy thưa, việc lặp dùng model rẻ.

### 3.4 Nghiên cứu MAST về các nhóm lỗi

- Bài "Why Do Multi-Agent LLM Systems Fail?" đưa ra 14 kiểu lỗi, xếp thành 3 nhóm: lỗi thiết kế hệ thống, lệch pha giữa các agent, lỗi kiểm chứng [G4](https://arxiv.org/html/2503.13657v3). Nhóm tác giả thuộc UC Berkeley, theo tóm tắt kết quả tìm kiếm của phiên trước.
- Nhóm kiểm chứng gồm: dừng sớm 6,2%, không kiểm hoặc kiểm thiếu 8,2%, kiểm sai 9,1%. Số theo bản v3, đọc qua công cụ tóm tắt trang.
- Hai kiểu lỗi hay gặp khác: lặp lại bước 15,7%, không biết lúc nào dừng 12,4% [G4](https://arxiv.org/html/2503.13657v3). Gói đáp lại bằng mục "Xong khi" trong mỗi phiếu việc và giới hạn chấm chéo 2 vòng.
- Số liệu can thiệp: thêm bước kiểm mục tiêu thì tỉ lệ thành công tăng 15,6% (bản v1 ghi 14%). Con số 9,4% cho việc làm rõ vai: chưa xác minh, hai lần đọc cho hai kết quả khác nhau. Báo cáo không dùng các số này làm căn cứ.

### 3.5 Chọn skill kém đi khi thư viện lớn

- Bài arXiv 2601.04748 gộp một hệ đa agent thành một agent chọn skill từ thư viện. Cách này giảm token và độ trễ. Độ chính xác khi chọn skill giữ ổn tới một cỡ thư viện, rồi giảm mạnh [G5](https://arxiv.org/abs/2601.04748).
- Nguyên nhân chính là các skill na ná nhau gây nhầm, hơn là số lượng. Chia tầng khi chọn có thể giúp. Tác giả coi đây là bằng chứng ban đầu [G5](https://arxiv.org/abs/2601.04748).
- Các con số ngưỡng: chưa xác minh. Cụ thể là trên 90% khi không quá 20 skill, giảm dần sau 30, còn khoảng 20% ở 200 skill, tiết kiệm 54% token. Chúng đến từ tóm tắt kết quả tìm kiếm, và một bài tổng quan khác dẫn số khác.
- Hệ quả: mô tả skill ngắn, mỗi skill một nghĩa. Mỗi vai 3 đến 6 skill. Không cài nguyên các bộ skill ngoài.

### 3.6 Paperclip

- Paperclip là phần mềm mã nguồn mở, giấy phép MIT, 118.098 sao tại thời điểm khảo sát, tháng 11 năm 2026. Nó quản lý agent theo sơ đồ tổ chức: có vai, tuyến báo cáo, mục tiêu, ngân sách [G6](https://github.com/paperclipai/paperclip).
- Ba loại việc phải được người duyệt: tuyển agent mới, chiến lược của CEO, vượt ngân sách [G7](https://docs.paperclip.ing/guides/day-to-day/approvals/).
- Ngân sách theo tháng cho cả công ty và cho từng agent. Tới 80% thì cảnh báo, tới 100% thì dừng [G8](https://docs.paperclip.ing/guides/board-operator/costs-and-budgets).
- Gói xuất ra không kèm khoá bí mật. Agent nhập vào bắt đầu ở trạng thái tạm dừng [G9](https://docs.paperclip.ing/guides/power/export-import.md).
- Gói học ba điều: việc hệ trọng phải có chủ duyệt, lịch và vai mới mặc định chưa bật, không đóng kèm thông tin bí mật. Gói không có trần ngân sách tự động, vì Claude Code không báo chi phí theo từng agent (mục 8).

### 3.7 Rút ra cho thiết kế

| Quyết định | Căn cứ | Cách làm trên Claude Code |
|---|---|---|
| Tối đa 2 tầng | Ebook [G72]. Managed Agents chỉ cho giao việc một cấp, mới đọc qua kết quả tìm kiếm [G12](https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration). Agent teams không cho lồng đội [G13](https://code.claude.com/docs/en/agent-teams.md) | Hồ sơ nhân sự không có công cụ `Agent` [G14](https://code.claude.com/docs/en/sub-agents.md) |
| 6 vai lõi, 8 vai module | [G1](https://www.anthropic.com/engineering/building-effective-agents) [G3](https://developers.openai.com/api/docs/guides/agents/orchestration) [G2](https://www.anthropic.com/engineering/multi-agent-research-system) | Skill `khoi-tao` đề xuất đội. Skill `them-nhan-su` bật module |
| CEO thấy mọi skill, nhân sự 3 đến 6 skill | [G5](https://arxiv.org/abs/2601.04748) [G14](https://code.claude.com/docs/en/sub-agents.md) | Trường `skills` nạp sẵn. Hồ sơ nhân sự không có công cụ `Skill`. Sổ kỹ năng giúp CEO giao đúng người |
| Kiểm ba lớp, thêm cổng của Leader | [G4](https://arxiv.org/html/2503.13657v3) | Thang tự chấm trong luật chung. Skill `cong-kiem-duyet` |
| Chủ duyệt việc hệ trọng | [G7](https://docs.paperclip.ing/guides/day-to-day/approvals/) [G72] | Trạng thái `CHỜ DUYỆT` trên phiếu việc |

**Điểm còn căng.** Nhánh nghiên cứu đề xuất CEO chỉ giữ mục lục vai, vì CEO càng thấy nhiều skill càng dễ chọn sai. Kế hoạch chọn cho CEO thấy toàn bộ skill, đúng yêu cầu của chủ dự án. Lý do chấp nhận được: Claude Code chỉ nạp tên và mô tả của skill vào danh sách, thân skill chỉ mở khi cần [G15](https://code.claude.com/docs/en/skills.md). Rủi ro còn lại: CEO thấy 28 skill của thư mục thương hiệu, 3 skill của plugin, cộng skill sẵn có của máy. Con số này nằm quanh vùng 20 đến 30 mà bài arXiv cảnh báo (số chưa xác minh). Cách giảm: mô tả ngắn, không trùng nghĩa, và bài kiểm "giao đúng người".

## 4. Nguyên tắc vận hành lấy ý từ ebook

**Kết luận:** bảy nguyên tắc của ebook [G72] được giữ. Năm nguyên tắc có nguồn độc lập ủng hộ. Ba mốc cụ thể (lần thứ ba, 8 trên 10 điểm, năm nấc) chỉ có trong ebook. Các nguyên tắc dưới đây viết bằng lời của báo cáo, không trích nguyên văn và không chép mẫu của ebook.

| Nguyên tắc | Nguồn độc lập | Gói áp dụng |
|---|---|---|
| Một cửa: chủ chỉ làm việc với một đầu mối | Khớp. Người quản lý giữ câu trả lời cuối [G3](https://developers.openai.com/api/docs/guides/agents/orchestration) | CEO là phiên chính và là agent mặc định của thư mục thương hiệu |
| Một vai: mỗi nhân sự chỉ giữ một mảng việc, có tên và trí nhớ riêng | Khớp. Agent con có trí nhớ riêng [G14](https://code.claude.com/docs/en/sub-agents.md) | 14 hồ sơ nhân sự, mỗi hồ sơ bật trí nhớ riêng |
| Lần thứ ba thành quy trình | Không tìm thấy nguồn cho mốc "ba lần". Anthropic có thêm bước thử skill trước khi dùng [G37](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Skill `vong-doi-skill` |
| Kiểm ba lớp: nhân sự tự chấm, người khác chấm lại, rồi chủ duyệt | Khớp về hướng [G4](https://arxiv.org/html/2503.13657v3) [G1](https://www.anthropic.com/engineering/building-effective-agents). Ngưỡng 8 trên 10 điểm chỉ có trong ebook | Thang 10 điểm trong luật chung, chấm chéo tối đa 2 vòng |
| Người đứng đầu chỉ chia việc | Khớp. Tài liệu agent teams cảnh báo người dẫn đầu hay tự làm thay [G13](https://code.claude.com/docs/en/agent-teams.md) | Hồ sơ CEO, bài kiểm "giao đúng người" |
| Năm nấc giao quyền | Không tìm thấy thang năm nấc nào được công bố | Nấc quyền theo loại việc, ghi trong sổ đội ngũ |
| Bot chỉ đề xuất, người quyết việc tiền | Khớp [G7](https://docs.paperclip.ing/guides/day-to-day/approvals/) [G8](https://docs.paperclip.ing/guides/board-operator/costs-and-budgets) | Chi tiền, xuất bản, gửi nội dung mới cho khách, xoá dữ liệu luôn dừng ở `CHỜ DUYỆT` |

Chỗ gói làm khác ebook:

| Điểm | Ebook | Gói | Vì sao |
|---|---|---|---|
| Nền chạy | OpenMausBot và Notion | Claude Code, đóng thành plugin | Chi phí cố định, cài dễ (mục 7) |
| Quy mô đội | Văn phòng 11 nhân sự, thêm bot dần sau khi tin được bot đầu | 6 vai lõi trước, 8 vai module bật dần theo từng thương hiệu | Cùng hướng với ebook, chặt hơn theo mục 3.1 và 3.3 |
| Đổi skill | Tới lần lặp thứ ba, cách làm được ghi lại thành một file kỹ năng | Agent chỉ soạn bản nháp vào `brain/de-xuat/` và tạo việc `CHỜ DUYỆT`. Chủ duyệt mới đưa vào dùng | Thư mục `.claude` là đường dẫn được bảo vệ [G28](https://code.claude.com/docs/en/permission-modes.md). Đội chưa qua huấn luyện thì chưa nên tự đổi luật |
| Bảng việc | Một bảng trên Notion | Mỗi việc một file trong `brain/tasks/`. Notion chỉ là bản soi một chiều | Máy mới không cần Notion. Nhiều agent ghi cùng lúc không đè nhau |
| Trí nhớ chung | Notion | Các trang Markdown trong `brain/wiki/`, mỗi trang một vai làm chủ | Như trên |
| Nhân sự | Bot sống lâu | Agent con sinh theo từng việc. Danh tính nằm ở hồ sơ, bộ não và trí nhớ riêng | Cách Claude Code vận hành [G14](https://code.claude.com/docs/en/sub-agents.md) |
| Người kiểm | Nhân sự chấm chéo nhau | Thêm cổng kiểm duyệt của Leader cho mọi thứ hướng ra ngoài | [G4](https://arxiv.org/html/2503.13657v3). Nhận định "người kiểm chuyên trách ít điểm mù chung hơn" là suy luận của nhánh nghiên cứu, không có nguồn |
| Seeding | Không bàn | Chỉ làm bản minh bạch | Mục 6 |

## 5. Skill theo vai và các nguồn có sẵn

**Kết luận:** phần lớn skill nghề của 5 vai lõi đã có bản tốt, giấy phép cho dùng lại. Gói phỏng theo, chỉnh cho đúng vai, rồi đóng kèm. Phần điều hành của CEO không kho nào có, phải viết mới.

### 5.1 Bốn kho nguồn

Số sao ghi tại thời điểm khảo sát, tháng 11 năm 2026, lấy qua API GitHub.

| Kho | Sao | Giấy phép | Có gì | Vai trò |
|---|---|---|---|---|
| `minhnv0807/ai-business-skills` [G33](https://github.com/minhnv0807/ai-business-skills) | 719 | MIT | 147 file skill marketing song ngữ, làm cho thị trường Việt Nam trước: kịch bản video, caption, lịch nội dung, seeding minh bạch, KOC, sàn thương mại điện tử, chatbot sale, Zalo OA | Nguồn chính để phỏng theo |
| `coreyhaines31/marketingskills` [G34](https://github.com/coreyhaines31/marketingskills) | 63.293 | MIT | 53 skill nghề marketing: nghiên cứu khách, hồ sơ đối thủ, quảng cáo, tâm lý mua hàng | Bổ sung chiều sâu nghề |
| `anthropics/knowledge-work-plugins` [G35](https://github.com/anthropics/knowledge-work-plugins) | 37.294 | Apache-2.0 | Các plugin theo nghề, trong đó có `marketing`, `small-business`, `customer-support`; `brand-voice` do đối tác xây | Khung báo cáo, kiểm duyệt thương hiệu, phân loại và trả lời khách |
| `anthropics/skills` [G36](https://github.com/anthropics/skills) | 202.176 | Apache-2.0 theo từng skill | 19 skill, trong đó có `skill-creator`, `theme-factory`, `canvas-design` và bộ xuất Word, slide, Excel, PDF | Xem bảng cách kết hợp |

Ghi chú về con số 147: README của kho ghi 147. Cây file có đúng 147 file skill, gồm 78 file tiếng Việt và 69 file tiếng Anh. Phần mô tả kho trên GitHub lại ghi 138. Kho `anthropics/skills` không có giấy phép chung ở cấp kho; mỗi thư mục skill có file giấy phép riêng.

### 5.2 Ba cách kết hợp

| Cách | Dùng cho | Vì sao |
|---|---|---|
| Phỏng theo, chỉnh cho đúng vai, đóng kèm trong gói | Skill nghề của từng vai | Máy mới không có gì. Cài nguyên các bộ trên là thêm hơn 200 skill, làm CEO chọn skill kém đi (mục 3.5). Gói kèm file ghi nguồn và giấy phép |
| Cài thêm tuỳ chọn, ghi trong hướng dẫn | `skill-creator` cho CEO khi tạo skill mới [G37](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Nằm trong marketplace chính thức. Không có thì `vong-doi-skill` vẫn chạy theo quy trình rút gọn |
| Dùng khi máy có sẵn | Bộ xuất Word, slide, Excel, PDF và `canvas-design` | Chúng cần Python, LibreOffice hoặc Node. Máy không có thì gói xuất Markdown và HTML |

### 5.3 Vì sao không khai báo plugin phụ thuộc

- Mặc định Claude Code từ chối cài phụ thuộc nằm ở marketplace khác. Muốn cho phép, marketplace của gói phải liệt kê marketplace kia trong `allowCrossMarketplaceDependenciesOn` [G21](https://code.claude.com/docs/en/plugins/dependencies.md).
- Một phụ thuộc không đáp ứng được thì plugin cài không xong, hoặc cài xong nhưng ở trạng thái tắt [G22](https://code.claude.com/docs/en/plugins/troubleshooting.md).
- Marketplace chính thức được thêm tự động ở lần đầu mở một phiên dòng lệnh tương tác [G20](https://code.claude.com/docs/en/plugins/install.md). Với máy chỉ dùng app Desktop, tài liệu không nói rõ: chưa xác minh.
- Hệ quả: gói không có phụ thuộc bắt buộc. Thiếu một plugin ngoài không làm hỏng cả gói.

### 5.4 Skill của gói phỏng theo skill nào

Bảng này là dự kiến theo kế hoạch. Nguồn thật của từng skill ghi ở dòng cuối của skill đó và trong `THIRD-PARTY-NOTICES.md`. Quy ước viết của gói giới hạn mỗi skill tối đa 2 nguồn.

| Skill của gói | Phỏng theo | Kho |
|---|---|---|
| `quet-noi-dau`, `chan-dung-khach-hang` | `09-insight-khach-hang`, `15-social-listening`; `customer-research` | Bộ Việt; marketingskills |
| `ho-so-doi-thu` | `08-nghien-cuu-doi-thu`; `competitor-profiling` | Bộ Việt; marketingskills |
| `chien-luoc-thuong-hieu` | `35-brand-voice`, `46-brand-guideline`; `product-marketing` | Bộ Việt; marketingskills |
| `ke-hoach-chien-dich` | `00-ke-hoach-mkt`, `02-brief-chien-dich`; `campaign-plan` | Bộ Việt; knowledge-work-plugins |
| `cong-kiem-duyet` | `62-marketing-review`, phần pháp lý của bộ Việt; `brand-review` | Bộ Việt; knowledge-work-plugins |
| `doc-pheu-kpi`, `bao-cao-kenh` | `03-danh-gia-hieu-suat`, `10-tinh-kpi-nguoc`; `performance-report` | Bộ Việt; knowledge-work-plugins |
| `kich-ban-video-ngan`, `ngan-hang-hook` | `04-script-video` và công thức hook tiếng Việt; `marketing-psychology` | Bộ Việt; marketingskills |
| `bai-dang-mang-xa-hoi`, `tai-che-noi-dung`, `lich-noi-dung-tuan` | `37-caption-social`, `01-lich-noi-dung`; `social` | Bộ Việt; marketingskills |
| `bo-nhan-dien-thuong-hieu`, `anh-bai-dang-banner` | `46-brand-guideline`, `45-brief-canva`; `theme-factory` | Bộ Việt; anthropics/skills |
| `video-mot-khung-hinh` | `44-brief-video-editor` | Bộ Việt |
| `phan-loai-binh-luan` | `ticket-triage`, `draft-response`, `review-reputation` | knowledge-work-plugins |
| `vong-doi-skill` | `skill-creator` | anthropics/skills |
| Module Seeding và Cộng đồng | `38-seeding-plan`, `75-hop-tac-koc-affiliate`, `06-brief-ugc-egc`; `influencer-marketing` | Bộ Việt; marketingskills |
| Module quảng cáo (3 vai) | `54-media-plan`, `21-audit-ads-performance`, `05-copy-quang-cao`; `ads`, `ad-creative` | Bộ Việt; marketingskills |
| Module Sale và chăm sóc khách | `77-kich-ban-sale-chatbot`; `ticket-triage`, `kb-article` | Bộ Việt; knowledge-work-plugins |
| Module Sản phẩm và Đào tạo, Số liệu | `76-van-hanh-san-tmdt`, `61-budget-planning`; `offers`, `pricing` | Bộ Việt; marketingskills |

Viết mới hoàn toàn, vì không kho nào có thứ hợp: 8 skill điều hành của CEO, `goi-dang-da-kenh`, `ban-giao-all1`, luật chung, bộ não, các form, và ba skill của plugin.

Kết nối quảng cáo cho các module quảng cáo cần tài khoản và đăng nhập, nên không đóng kèm:
- Máy chủ MCP quảng cáo của Meta, công bố tháng 7 năm 2026 [G38](https://developers.facebook.com/blog/post/2026/07/16/meta-ads-mcp-server/).
- MCP của TikTok for Business. Phạm vi đọc và ghi, cùng việc dùng được ở Việt Nam hay chưa: chưa xác minh [G39](https://ads.tiktok.com/business/en-US/blog/tiktok-agentic-hub-ai-agents-skills-mcp).
- MCP của Google Ads, giấy phép Apache-2.0, cần Python. Nó đọc báo cáo và chỉ ghi một số thứ hẹp qua bước đề xuất rồi xác nhận [G40](https://github.com/googleads/google-ads-mcp).

## 6. Giới hạn pháp lý và chính sách nền tảng với seeding và quảng cáo

Phần này không phải tư vấn pháp lý, cần kiểm văn bản gốc. Nội dung chỉ nêu ở mức kế hoạch đã ghi.

**Kết luận:** gói chỉ làm seeding minh bạch. Gói không có skill tạo tài khoản giả đóng vai khách, đánh giá giả, hay né cơ chế chống spam.

| Văn bản hoặc chính sách | Nội dung ở mức kế hoạch ghi | Nguồn và mức kiểm |
|---|---|---|
| Luật số 75/2025/QH15 sửa đổi Luật Quảng cáo, hiệu lực từ 1/1/2026 | Buộc công khai nội dung quảng cáo. Người chuyển tải sản phẩm quảng cáo phải cho biết mình đang quảng cáo (Điều 15a, theo bài tóm tắt) | Bài tóm tắt [T42](https://luatvietnam.vn/linh-vuc-khac/kols-quang-cao-san-pham-can-luu-y-04-quy-dinh-moi-tu-01-01-2026-883-106335-article.html). Toàn văn [G41](https://luatvietnam.vn/thuong-mai/luat-quang-cao-sua-doi-2025-so-75-2025-qh15-404208-d1.html) chưa được đọc |
| Luật Bảo vệ quyền lợi người tiêu dùng 2023, số 19/2023/QH15, hiệu lực từ 1/7/2024 | Cấm lừa dối, gây nhầm lẫn cho người tiêu dùng bằng thông tin sai, thiếu hoặc không chính xác | Bài của Bộ Công Thương [T43](https://moit.gov.vn/tin-tuc/bao-chi-voi-nguoi-dan/mot-so-quy-dinh-moi-tai-luat-bao-ve-quyen-loi-nguoi-tieu-dung-nam-2023.html), mới đọc qua kết quả tìm kiếm. Không tìm thấy điều khoản gọi tên "đánh giá giả" |
| Meta, tiêu chuẩn về hành vi không xác thực | Meta gỡ các mạng tài khoản giả và tài sản dùng để đánh lừa. Nhà quảng cáo không được dùng tài sản không xác thực | [G44](https://transparency.meta.com/policies/community-standards/inauthentic-behavior), mới đọc qua kết quả tìm kiếm |
| TikTok, nguyên tắc về tính toàn vẹn và xác thực | Được có nhiều tài khoản cho mục đích sáng tạo thật. Cấm dùng tài khoản để thao túng: vận hành hàng loạt bằng tự động hoá, tăng tương tác giả, mua bán lượt theo dõi và lượt thích | [G45](https://www.tiktok.com/community-guidelines/en/integrity-authenticity/), mới đọc qua kết quả tìm kiếm |

Vì sao gói chỉ làm seeding minh bạch:
1. Hai nền tảng chính đều cấm tài khoản giả và tương tác giả. Kế hoạch ghi hậu quả là mất tài khoản hàng loạt. Đó là suy luận từ việc nền tảng gỡ cả mạng tài khoản, không phải câu chữ của chính sách.
2. Luật yêu cầu công khai quan hệ quảng cáo và cấm lừa dối người tiêu dùng.
3. Gói bán cho nhiều thương hiệu. Một điểm phạm luật nằm trong gói thì rủi ro nhân lên theo số khách.
4. Bộ skill Việt dùng làm nguồn cũng chỉ làm seeding minh bạch và có sẵn mục lằn ranh đỏ [G33](https://github.com/minhnv0807/ai-business-skills).

| Gói làm | Gói không làm |
|---|---|
| KOC và UGC có nhãn quảng cáo | Tài khoản giả đóng vai khách |
| Tài khoản thương hiệu hoặc nhân viên công khai danh tính | Đánh giá, bình luận, lời chứng thực giả |
| Khách thật giới thiệu | Mua lượt thích, lượt theo dõi |
| Trả lời trên kênh của thương hiệu | Né cơ chế chống spam của nền tảng |

Với quảng cáo trả tiền, cổng kiểm duyệt của Leader soát theo dạng câu hỏi, không khẳng định điều luật. Hai chính sách nên đọc trước khi bật module quảng cáo, mới đọc qua kết quả tìm kiếm: TikTok cấm so sánh trước và sau, cấm nói quá [G46](https://ads.tiktok.com/help/article/tiktok-ads-policy-misleading-and-false-content); Google cấm tuyên bố không đáng tin cậy [G47](https://support.google.com/adspolicy/answer/15936857).

## 7. Nền chạy: Claude Code so với Hermes Agent và OpenMausBot

**Kết luận:** bản đầu chạy trên Claude Code. Bản chạy thường trực làm sau, ưu tiên Hermes Agent.

"AI agent" là khái niệm chung. Claude Code, Hermes Agent và OpenMausBot là ba nền chạy agent cùng loại. Số sao và phiên bản trong bảng ghi tại thời điểm khảo sát, tháng 11 năm 2026.

| Tiêu chí | Claude Code (bản này) | Hermes Agent | OpenMausBot |
|---|---|---|---|
| Giấy phép, độ chín | Sản phẩm của Anthropic. Bản dòng lệnh được kiểm là 2.1.332 | MIT, 266.935 sao [G49](https://github.com/NousResearch/hermes-agent). Bản được xem trên máy khảo sát là v0.21.3 | Apache-2.0, 28.956 sao, bản v0.1.187, ra bản mới gần như hằng ngày [G55](https://github.com/milind-soni/OpenMausBot) |
| Nhân sự | Agent con sinh theo từng việc. Danh tính nằm ở hồ sơ và bộ não | Mỗi nhân sự là một bot sống lâu, có vai, model, trí nhớ, skill riêng [G51](https://hermes-agent.nousresearch.com/docs/user-guide/bot-mode) | Mỗi bot là một bản ghi có chỉ dẫn, model, thư mục, mức duyệt. Bot giao việc cho bot khác được [G55](https://github.com/milind-soni/OpenMausBot) |
| Bảng việc | File trong `brain/tasks/` do gói dựng | Bảng Kanban có sẵn: giao, xin duyệt, yêu cầu sửa, báo kẹt, báo còn sống [G50](https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban) | Phòng chat nhóm và một người điều phối cho mỗi phòng ban [G56](https://docs.openmausbot.com/llms-full.txt) |
| Chạy thường trực | Cần mở app, hoặc đặt tác vụ hẹn giờ [G25](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) | Chạy nền, có lịch, nhắn qua Telegram, WhatsApp, Slack và nhiều kênh khác [G49](https://github.com/NousResearch/hermes-agent) | Máy ngủ hoặc tắt app thì không chạy. Có bản tự dựng trên máy chủ và bản đám mây [G55](https://github.com/milind-soni/OpenMausBot) |
| Tự học | Skill chỉ đổi khi CEO đề xuất và chủ duyệt | Tự tạo skill sau việc phức tạp, tự sửa skill khi dùng [G49](https://github.com/NousResearch/hermes-agent) | Bot học skill bằng lệnh riêng. Có tuỳ chọn chia sẻ skill đã học cho cả phòng ban [G56](https://docs.openmausbot.com/llms-full.txt) |
| Chi phí khi dùng model Claude | Nằm trong gói thuê bao Claude [G31](https://code.claude.com/docs/en/costs.md) | Phải có gói Max và mua thêm tín dụng dùng vượt, hoặc trả theo token qua khoá API. Gói Pro không dùng được đường đăng nhập thuê bao [G53](https://hermes-agent.nousresearch.com/docs/integrations/providers) | Phần mềm miễn phí. Bản đám mây 15, 49 hoặc 99 đô la mỗi tháng, chưa gồm tiền model [G59](https://www.mausbot.com/pricing). Cách tính tiền model Claude khi chạy trên máy: chưa xác minh |
| Cài cho người mới | Cài app, đăng nhập, cài gói | Một lệnh cài, sau đó chọn nhà cung cấp model và khoá [G49](https://github.com/NousResearch/hermes-agent) | Bộ cài Windows chưa ký số. Bot mới mặc định ở mức toàn quyền, phải tự hạ [G55](https://github.com/milind-soni/OpenMausBot) |
| Đóng gói | Plugin [G16](https://code.claude.com/docs/en/plugins/overview.md) | Cài cả một agent bằng một lệnh, cập nhật tại chỗ [G52](https://hermes-agent.nousresearch.com/docs/user-guide/profile-distributions) | Thư mục mẫu đội [G58](https://github.com/milind-soni/openmausbot-teams) hoặc file cài đội [G57](https://raw.githubusercontent.com/milind-soni/OpenMausBot/main/docs/headless-cli.md). Không file nào chứa đủ mọi thứ |
| Văn phòng trực quan | Pixel Agents, 2D (mục 9) | Đã có bản 3D (mục 9) | Không tìm thấy |

Vì sao bản đầu chọn Claude Code:
1. **Chi phí cố định.** Dùng trong gói thuê bao Claude. Trên Hermes, mọi lượt chạy Claude đều tính thêm tiền [G53](https://hermes-agent.nousresearch.com/docs/integrations/providers).
2. **Kiểm soát.** Skill không tự đổi khi đội chưa đáng tin. Hermes tự sửa skill, đi ngược nguyên tắc "chủ duyệt rồi mới đổi".
3. **Cài dễ.** Người dùng không quen dòng lệnh làm được mọi bước trong app Desktop.

Ba lý do trên là đánh giá của phiên nghiên cứu. Chưa ai chạy thử Hermes với một đội nhiều bot.

Đường lui sang bản chạy thường trực:
- Hồ sơ, skill, luật chung và bộ não viết theo chuẩn chung. Hermes ghi là tương thích chuẩn mở Agent Skills và có lệnh nhập thiết lập từ Claude Code [G49](https://github.com/NousResearch/hermes-agent). OpenMausBot lưu skill theo cùng chuẩn [G56](https://docs.openmausbot.com/llms-full.txt). Trang của chuẩn: [G60](https://agentskills.io/home).
- Kế hoạch giữ bốn ràng buộc: mỗi skill một file tự đủ; mô tả một dòng, tối đa 1.024 ký tự; mỗi hồ sơ tối đa 24.000 byte; mỗi vai tối đa 30 skill. Hai mốc sau lấy theo giới hạn của OpenMausBot [G56](https://docs.openmausbot.com/llms-full.txt). Mốc 1.024 ký tự do nhánh phản biện đọc mã nguồn mà có, chưa đối chiếu lại.

### Những gì của Claude Code đã kiểm trực tiếp từ tài liệu

| Hạng mục | Tài liệu nói gì | Gói dùng thế nào |
|---|---|---|
| Plugin | Plugin là một thư mục thành phần, có file khai báo `.claude-plugin/plugin.json`. Skill của plugin mang tên dạng `tên-plugin:tên-skill` [G16](https://code.claude.com/docs/en/plugins/overview.md). Cài từ marketplace, hoặc trong app Desktop qua nút **+** [G20](https://code.claude.com/docs/en/plugins/install.md) [G19](https://code.claude.com/docs/en/plugins/create-marketplace.md). Thư mục plugin đặt trong thư mục skill cá nhân thì được nạp ở mọi phiên, không cần bước cài [G17](https://code.claude.com/docs/en/plugins/create.md) | Plugin chỉ chứa 3 skill dựng và bộ khuôn |
| Agent trong plugin | Bị bỏ qua 4 trường: `permissionMode`, `hooks`, `mcpServers`, `initialPrompt` [G18](https://code.claude.com/docs/en/plugins/components.md) | Công ty được dựng thành thư mục dự án, không chạy thẳng từ plugin |
| Agent con | Hồ sơ là file Markdown có phần đầu khai báo, chỉ bắt buộc `name` và `description`. Agent chính đặt bằng cấu hình `agent`. Agent con được lồng tới 3 tầng theo mặc định; không có `Agent` trong `tools` thì không giao việc tiếp được. Mặc định tối đa 20 agent con chạy cùng lúc [G14](https://code.claude.com/docs/en/sub-agents.md) | CEO là agent chính. Nhân sự không có `Agent` |
| Skill nạp sẵn | Trường `skills` nạp toàn văn tối đa 32 skill khi agent con khởi động. Nó không giới hạn quyền gọi skill: muốn chặn phải bỏ `Skill` khỏi `tools`. Skill thiếu bị bỏ qua lặng lẽ [G14](https://code.claude.com/docs/en/sub-agents.md). Danh sách skill cắt mô tả ở 1.536 ký tự, ngân sách bằng 1% cửa sổ ngữ cảnh [G15](https://code.claude.com/docs/en/skills.md) | 3 đến 6 skill mỗi vai. Kiểm tĩnh phải soát tên skill trong hồ sơ |
| Trí nhớ riêng của agent | `memory: project` cho agent con một thư mục trí nhớ trong thư mục dự án. 200 dòng hoặc 25KB đầu của file trí nhớ được nạp mỗi lần [G14](https://code.claude.com/docs/en/sub-agents.md). Trí nhớ tự động của phiên chính bật sẵn [G23](https://code.claude.com/docs/en/memory.md) | Mỗi vai bật trí nhớ riêng, lưu trong thư mục thương hiệu |
| Lịch trong app Desktop | Tạo bằng lời nói thường. Tác vụ trên máy chỉ chạy khi app mở và máy thức. Lỡ lịch trong 7 ngày thì chạy bù đúng một lần. Có tuỳ chọn giữ máy thức. Cần app bản 1.1.5368 trở lên [G25](https://code.claude.com/docs/en/desktop-scheduled-tasks.md). Tác vụ trên đám mây chạy cả khi tắt máy nhưng làm trên bản sao của repo, không thấy file trên máy [G26](https://code.claude.com/docs/en/routines.md) | Danh sách lịch mẫu. CEO tạo và soát lịch |
| Remote Control | Gõ `/remote-control` hoặc `/rc` trong tab Code. Điều khiển phiên đang chạy trên máy từ điện thoại hoặc trình duyệt, gửi được ảnh và file. Cần gói Pro trở lên, không dùng được với khoá API. Khi đang kết nối, bản ghi phiên được lưu trên máy chủ Anthropic [G27](https://code.claude.com/docs/en/remote-control.md) | Hướng dẫn bật |
| Các đường dẫn được bảo vệ | `.claude` là thư mục được bảo vệ. Ở chế độ thường, ghi vào đó luôn bị hỏi. Luật cho phép trong file cấu hình không duyệt trước được. File Markdown trong thư mục trí nhớ của agent con là ngoại lệ [G28](https://code.claude.com/docs/en/permission-modes.md) | Agent không sửa `.claude/`. Skill nháp nằm trong `brain/de-xuat/` |
| App Desktop | App và dòng lệnh đọc chung file cấu hình. Ngăn Browser mở được máy chủ xem trước khai trong `.claude/launch.json`. Agent teams không có trong app [G24](https://code.claude.com/docs/en/desktop.md). Hook bắn cùng sự kiện ở mọi nơi Claude Code chạy. Sự kiện phát ra trong agent con mang tên của agent đó [G29](https://code.claude.com/docs/en/hooks.md) | Mọi bước làm trong app. Văn phòng mở ngay cạnh khung chat |

Hai điểm tài liệu không nói rõ:
- App Desktop có nhận cấu hình `agent` hay không. Bảng các khoá chạy khác đi trong tab Code không nhắc tới khoá này [G24](https://code.claude.com/docs/en/desktop.md). Vì vậy gói đặt CEO bằng hai lớp: cấu hình, và một câu dự phòng trong luật chung.
- Marketplace chính thức có sẵn trên máy chỉ dùng app Desktop hay không (mục 5.3).

Ghi chú về cách cài: kế hoạch dự kiến cài gói qua marketplace. Bản `HUONG-DAN-MAY-SACH.md` viết sau đó dùng cách chép thư mục plugin vào thư mục skill cá nhân làm cách chính, và để cách marketplace cho người quen dòng lệnh. Cả hai cách đều có trong tài liệu [G17](https://code.claude.com/docs/en/plugins/create.md) [G20](https://code.claude.com/docs/en/plugins/install.md).

## 8. Bổ trợ để agent trên Claude Code mạnh ngang Hermes

**Kết luận:** phần lớn năng lực của Hermes đã có sẵn trong app Claude Desktop, hoặc dựng được bằng skill. Bản nền không cần cài thêm gì. Còn năm chỗ thua.

| Năng lực của Hermes | Có sẵn trong app Claude Desktop | Gói thêm | Cài thêm, tuỳ chọn |
|---|---|---|---|
| Tự học: tự tạo, tự sửa skill | Trí nhớ tự động ghi lại điều chủ đã sửa [G23](https://code.claude.com/docs/en/memory.md) | `vong-doi-skill`: việc lặp lần thứ ba thì agent soạn skill nháp và tạo việc `CHỜ DUYỆT`. Mỗi tuần soát: 14 ngày không dùng thì đánh dấu cũ, 30 ngày thì đề xuất cất kho, không xoá. Hai mốc lấy theo bộ dọn skill của Hermes [G54](https://hermes-agent.nousresearch.com/docs/user-guide/features/curator). Cách "duyệt rồi mới lưu" lấy ý từ claude-reflect [G61](https://github.com/BayramAnnakov/claude-reflect) | `skill-creator` [G37](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) |
| Trí nhớ lâu dài, tìm lại việc cũ | Trí nhớ tự động. Trí nhớ riêng cho từng agent con [G14](https://code.claude.com/docs/en/sub-agents.md) | Bộ não `brain/`. Mỗi phiên ghi tóm tắt vào nhật ký để tìm lại bằng chữ | `claude-mem` [G62](https://github.com/thedotmack/claude-mem): cân nhắc. Số liệu dùng ẩn danh bật mặc định. Theo nhánh nghiên cứu, nó kéo theo Bun |
| Lịch tự chạy | Tác vụ hẹn giờ trong app [G25](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) | Danh sách lịch mẫu. Skill `quan-tri-doi` tạo và soát lịch | |
| Nhắn với agent từ điện thoại | Remote Control và app Claude trên điện thoại [G27](https://code.claude.com/docs/en/remote-control.md) | Hướng dẫn bật | Kênh Telegram chính thức [G64](https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/telegram): bản xem trước, cần Bun và khởi động bằng dòng lệnh [G30](https://code.claude.com/docs/en/channels.md) |
| Bảng việc nhiều agent | Ngăn việc nền và ngăn agent con [G24](https://code.claude.com/docs/en/desktop.md) | `brain/tasks/`. Bộ trạng thái lấy ý từ Kanban của Hermes [G50](https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban) và cách mỗi việc một file của Backlog.md [G63](https://github.com/MrLesk/Backlog.md) | |
| Nhân sự có danh tính, trí nhớ, skill riêng | Agent con có tên, skill và trí nhớ riêng [G14](https://code.claude.com/docs/en/sub-agents.md) | 14 hồ sơ nhân sự | |
| Giao việc song song | Agent con chạy song song, mặc định tối đa 20 [G14](https://code.claude.com/docs/en/sub-agents.md) | `lap-ke-hoach-muc-tieu` tách các việc không phụ thuộc nhau | |
| Màn hình theo dõi, chi phí | Ngăn việc nền. Lệnh `/usage` [G31](https://code.claude.com/docs/en/costs.md) | Pixel Agents mở ngay trong app. Báo cáo tuần của CEO | |

Khác Hermes ở một điểm có chủ ý: agent không tự đổi skill hay luật khi chủ chưa duyệt, và không tự sửa thư mục `.claude/`.

Năm chỗ còn thua:
1. **Việc cần file trên máy chỉ chạy khi máy bật và app mở** [G25](https://code.claude.com/docs/en/desktop-scheduled-tasks.md).
2. **Chưa có đường chính thức để nhắn với CEO qua Zalo.** Plugin Zalo duy nhất tìm được điều khiển tài khoản cá nhân qua một thư viện không chính thức. Nó không nằm trong danh sách kênh được Anthropic duyệt, nên phải bật cờ nạp kênh thử nghiệm [G65](https://cdn.jsdelivr.net/npm/claude-plugin-zalo@0.0.4/README.md). Gói không đưa vào.
3. **Không tìm được toàn văn hội thoại cũ.** Hermes có tìm kiếm toàn văn các phiên cũ [G49](https://github.com/NousResearch/hermes-agent). Nhật ký mỗi phiên của gói chỉ bù một phần.
4. **Không có chi phí theo từng agent.** Chỉ có tổng mức dùng [G31](https://code.claude.com/docs/en/costs.md).
5. **Chỉ dùng model Claude.** Hermes dùng được nhiều nhà cung cấp [G53](https://hermes-agent.nousresearch.com/docs/integrations/providers). Gói cho việc lặp chạy model rẻ nhất.

## 9. Văn phòng trực quan

Chi tiết nằm ở `docs/04-van-phong-truc-quan.md`.

**Kết luận:** dùng Pixel Agents, bản pixel 2D. Có văn phòng 3D mã nguồn mở, nhưng chưa bản 3D nào đọc thẳng phiên Claude Code. Số sao và phiên bản dưới đây ghi tại thời điểm khảo sát, tháng 11 năm 2026.

- **Pixel Agents** [G66](https://github.com/pixel-agents-hq/pixel-agents): MIT, 10.456 sao, bản v1.6.0, cần Node 20, chạy được trên Windows. Mỗi agent con là một nhân vật. Nhân vật báo hiệu khi cần chủ cho phép.
- **Cách đồng bộ với app Desktop:** Pixel Agents cài một hook dùng chung cho mọi phiên Claude Code trên máy. Phiên chạy trong app bắn cùng sự kiện [G29](https://code.claude.com/docs/en/hooks.md), nên hiện lên văn phòng khi bật Watch All Sessions. Văn phòng mở trong ngăn Browser của app [G24](https://code.claude.com/docs/en/desktop.md).
- **Giới hạn của bản hiện tại:** nhãn nhân sự chưa phải tên vai gọn, nhân vật chính chưa mang nhãn "CEO". Không ghim được một vai vào một bàn. Phải mở văn phòng trước khi bắt đầu phiên. Nhiều agent con chạy song song có thể chồng lên một ô.
- **Dự phòng:** `whatsmyagentdoing` [G70](https://github.com/Charonyuu/whatsmyagentdoing), MIT, 411 sao, cài như một skill, chỉ đọc file phiên.
- **Bản 3D:** Claw3D [G67](https://github.com/iamlukethedev/Claw3D), MIT, 2.497 sao, và bản Việt hoá [G68](https://github.com/andyluu98/vn-ai-agent-office) nối qua cổng của nền chạy khác, phải viết cầu nối. `hermes-virtual-office` [G69](https://github.com/JuniorXcoder/hermes-virtual-office), MIT, 176 sao, gắn chặt nền Hermes, chỉ dùng làm mẫu bố cục.
- **Chưa kiểm:** chưa chạy Pixel Agents với một phiên Desktop thật. Chưa kiểm phông chữ của nó có đủ dấu tiếng Việt. Các ước lượng công (8 đến 12 ngày cho cầu nối Claw3D, khoảng một tuần cho bản 3D tự viết, nửa ngày đến một ngày cho bản vá nhãn) đều là ước tính trên giấy.

Văn phòng là phần tuỳ chọn. Không có nó, gói nền vẫn chạy đủ.

## 10. Hệ sinh thái ALL1 và chuẩn kết nối

Chi tiết nằm ở `docs/03-hop-dong-tich-hop-all1.md`.

**Kết luận:** ALL1 chưa có cổng cho agent. Đợt này gói chỉ đề xuất chuẩn kết nối và bàn giao bằng tay.

Theo trang chính thức vào ngày khảo sát [G71](https://all1.vn):
- ALL1 Chat đang hoạt động: gom tin nhắn Fanpage, Zalo, Zalo OA, website về một hộp thư, có AI trả lời và chuyển cho người bán.
- ALL1 Brain, ALL1 WorkFlow và ALL1 Browser ghi là sắp ra mắt. Brain giữ tri thức thương hiệu. WorkFlow làm ảnh và video dọc. Browser quản lý nhiều Fanpage, tài khoản quảng cáo và nhân viên.

Gói gắn từng phần mềm với vai:

| Phần mềm | Vai dùng | Trước mắt |
|---|---|---|
| ALL1 Browser | Chăm sóc mạng xã hội, Cộng đồng | Gói bàn giao trong `brain/ban-giao/`: nội dung, hình, danh sách việc cho người thao tác |
| ALL1 WorkFlow | Media, Content | Bản brief dựng và tài nguyên |
| ALL1 Chat | Sale, Sản phẩm và Đào tạo, Nghiên cứu | File câu hỏi thường gặp đã duyệt. Người vận hành xuất hội thoại hằng tuần |
| ALL1 Brain | Cả đội | Thư mục `brain/` là định dạng trao đổi |

Ba nguyên tắc của chuẩn đề xuất:
1. Agent không bao giờ thấy mật khẩu hay cookie.
2. Mọi lệnh ghi đều có bước chạy thử và cờ cần duyệt.
3. Dữ liệu khách từ Chat được che thông tin cá nhân trước khi tới agent.

Hệ quả cho đợt này: nhân sự AI chỉ soạn sẵn. Người thật đăng bài, dựng video, nhắn khách trên phần mềm ALL1. Vai Media vì vậy ra bộ nhận diện, bản brief và lời nhắc dựng, chưa tự sinh ảnh hay video. Các tính năng vận hành nhiều tài khoản của phần mềm thực thi nằm ngoài phạm vi gói (mục 6).

## 11. Những điều chưa kiểm và rủi ro còn lại

Chưa kiểm:

| Điều chưa kiểm | Vì sao quan trọng | Cách xử lý |
|---|---|---|
| Chưa chạy gói trên máy thật | Mọi nhận định về hành vi đều từ tài liệu | Chủ dự án thử trên máy mới theo `HUONG-DAN-MAY-SACH.md` |
| App Desktop có nhận cấu hình `agent` không | Quyết định phiên mới có tự là CEO không | Lớp dự phòng trong luật chung. Có bước kiểm riêng |
| Pixel Agents với phiên Desktop thật, phông tiếng Việt | Văn phòng có thể không hiện đúng | Thử một phiên có giao việc và có hỏi quyền |
| Toàn văn Luật số 75/2025/QH15 và Luật số 19/2023/QH15 | Số điều, câu chữ có thể khác bài tóm tắt | Người có chuyên môn pháp lý đọc văn bản gốc trước khi bán gói |
| Chính sách Meta và TikTok | Mới đọc qua kết quả tìm kiếm, bản tìm được có thể cũ | Đọc trang gốc khi viết skill của module Seeding và quảng cáo |
| Con số trong hai bài arXiv | Một số chưa xác minh (mục 3.4 và 3.5) | Không dùng làm ngưỡng cứng |
| Chất lượng từng skill của bộ Việt | Kho có 147 file, mới đọc kỹ một phần | Soát từng skill khi phỏng theo |
| MCP của TikTok ở Việt Nam, cách tính tiền model trên OpenMausBot | Ảnh hưởng module quảng cáo và bản chạy thường trực | Kiểm khi làm đợt đó |
| Giới hạn 1.024 ký tự cho mô tả skill | Một trong bốn ràng buộc giữ đường lui | Đối chiếu lại với chuẩn Agent Skills [G60](https://agentskills.io/home) |
| Marketplace chính thức trên máy chỉ có app Desktop | Quyết định cài thêm `skill-creator` có cần thêm một bước hay không | Thử khi chạy trên máy mới |

Rủi ro còn lại:
- **Nền tảng đổi nhanh.** Tài liệu Claude Code đổi thường xuyên; tác vụ trên đám mây và kênh nhắn tin còn là bản xem trước [G26](https://code.claude.com/docs/en/routines.md) [G30](https://code.claude.com/docs/en/channels.md). OpenMausBot ra bản mới gần như hằng ngày. Cần kiểm lại tên trường và tên lệnh trước mỗi lần phát hành gói.
- **CEO chọn nhầm skill.** Xem "Điểm còn căng" ở mục 3.7.
- **Chi phí.** Hệ đa agent tốn token gấp nhiều lần chat. Claude Code không cho trần chi phí theo từng agent. Gói chỉ có số vai ít, model rẻ cho việc lặp và mục chi phí trong báo cáo tuần.
- **Dữ liệu cá nhân của khách.** Nhánh nghiên cứu ghi nhận Luật Bảo vệ dữ liệu cá nhân 2025 và nghị định hướng dẫn có hiệu lực từ 1/1/2026, theo nguồn thứ cấp [T48](https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html). Kế hoạch mới có nguyên tắc che thông tin cá nhân. Module Sale và chăm sóc khách cần kiểm kỹ trước khi viết thân skill.
- **Trí nhớ lẫn giữa các thương hiệu.** Giảm bằng cách mỗi thương hiệu một thư mục, trí nhớ của vai lưu trong thư mục đó, không có thông tin bí mật trong gói.
- **Hook trên Windows.** Hook dạng lệnh có thể chặn công cụ khi máy thiếu Git Bash, theo nhánh nghiên cứu. Gói nền không đóng kèm hook nào. Hook chỉ xuất hiện khi chủ bật văn phòng.
- **Máy tắt thì đội nghỉ.** Đây là giới hạn của bản đầu, không phải lỗi.

## 12. Danh mục nguồn

| Số | Tên nguồn | Link | Loại nguồn và cách đọc ở phiên trước | Dùng cho mục |
|---|---|---|---|---|
| G1 | Anthropic, bài "Building effective agents" | https://www.anthropic.com/engineering/building-effective-agents | Gốc: bài kỹ thuật chính thức. Đọc qua công cụ tóm tắt trang | 1, 3, 4 |
| G2 | Anthropic, bài "How we built our multi-agent research system" | https://www.anthropic.com/engineering/multi-agent-research-system | Gốc: bài kỹ thuật chính thức. Đọc qua công cụ tóm tắt trang | 1, 3 |
| G3 | OpenAI, hướng dẫn Agents, trang "Orchestration" | https://developers.openai.com/api/docs/guides/agents/orchestration | Gốc: tài liệu chính thức. Đọc qua công cụ tóm tắt trang | 1, 3, 4 |
| G4 | "Why Do Multi-Agent LLM Systems Fail?" (MAST), arXiv 2503.13657, bản v3 | https://arxiv.org/html/2503.13657v3 | Gốc: bài báo khoa học. Đọc 100.000 ký tự đầu qua công cụ tóm tắt trang | 1, 3, 4 |
| G5 | "When Single-Agent with Skills Replace Multi-Agent Systems and When They Fail", arXiv 2601.04748 | https://arxiv.org/abs/2601.04748 | Gốc: bài báo khoa học. Mới đọc phần tóm tắt của bài | 1, 3 |
| G6 | Paperclip, repo `paperclipai/paperclip` | https://github.com/paperclipai/paperclip | Gốc: repo. Đọc README, số liệu qua API GitHub | 3 |
| G7 | Paperclip, tài liệu "Approvals" | https://docs.paperclip.ing/guides/day-to-day/approvals/ | Gốc: tài liệu sản phẩm. Đọc qua công cụ tóm tắt trang | 3, 4 |
| G8 | Paperclip, tài liệu "Costs and budgets" | https://docs.paperclip.ing/guides/board-operator/costs-and-budgets | Gốc: tài liệu sản phẩm. Đọc qua công cụ tóm tắt trang | 3, 4 |
| G9 | Paperclip, tài liệu "Export and import" | https://docs.paperclip.ing/guides/power/export-import.md | Gốc: tài liệu sản phẩm. Đọc qua công cụ tóm tắt trang | 3 |
| G10 | Cognition, bài "Don't Build Multi-Agents" | https://cognition.ai/blog/dont-build-multi-agents | Gốc: bài của công ty. Chỉ đọc qua kết quả tìm kiếm | 3 |
| G11 | LangChain, bài "Benchmarking Multi-Agent Architectures" | https://blog.langchain.com/benchmarking-multi-agent-architectures | Gốc: bài của công ty. Chỉ đọc qua kết quả tìm kiếm | 3 |
| G12 | Anthropic, tài liệu Managed Agents, trang "Multi-agent orchestration" | https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration | Gốc: tài liệu chính thức. Chỉ đọc qua kết quả tìm kiếm | 3 |
| G13 | Tài liệu Claude Code, "Orchestrate teams of Claude Code sessions" | https://code.claude.com/docs/en/agent-teams.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 3, 4 |
| G14 | Tài liệu Claude Code, "Create custom subagents" | https://code.claude.com/docs/en/sub-agents.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 1, 3, 4, 7, 8 |
| G15 | Tài liệu Claude Code, "Extend Claude with skills" | https://code.claude.com/docs/en/skills.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 3, 7 |
| G16 | Tài liệu Claude Code, "Plugins overview" | https://code.claude.com/docs/en/plugins/overview.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7 |
| G17 | Tài liệu Claude Code, "Create a Claude Code plugin" | https://code.claude.com/docs/en/plugins/create.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7 |
| G18 | Tài liệu Claude Code, "Add components to a plugin" | https://code.claude.com/docs/en/plugins/components.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7 |
| G19 | Tài liệu Claude Code, "Create a marketplace" | https://code.claude.com/docs/en/plugins/create-marketplace.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7 |
| G20 | Tài liệu Claude Code, "Install and manage plugins" | https://code.claude.com/docs/en/plugins/install.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 5, 7 |
| G21 | Tài liệu Claude Code, "Plugin dependencies" | https://code.claude.com/docs/en/plugins/dependencies.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 5 |
| G22 | Tài liệu Claude Code, "Troubleshoot plugins" | https://code.claude.com/docs/en/plugins/troubleshooting.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 5 |
| G23 | Tài liệu Claude Code, "How Claude remembers your project" | https://code.claude.com/docs/en/memory.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7, 8 |
| G24 | Tài liệu Claude Code, "Desktop application" | https://code.claude.com/docs/en/desktop.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7, 8, 9 |
| G25 | Tài liệu Claude Code, "Schedule recurring tasks in Claude Code Desktop" | https://code.claude.com/docs/en/desktop-scheduled-tasks.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7, 8 |
| G26 | Tài liệu Claude Code, "Automate work with scheduled tasks" (tác vụ trên đám mây) | https://code.claude.com/docs/en/routines.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 7, 11 |
| G27 | Tài liệu Claude Code, "Continue local sessions from any device with Remote Control" | https://code.claude.com/docs/en/remote-control.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 7, 8 |
| G28 | Tài liệu Claude Code, "Choose a permission mode" (mục Protected paths) | https://code.claude.com/docs/en/permission-modes.md | Gốc: tài liệu chính thức. Tải về, đọc trực tiếp | 4, 7 |
| G29 | Tài liệu Claude Code, "Hooks reference" | https://code.claude.com/docs/en/hooks.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 7, 9 |
| G30 | Tài liệu Claude Code, "Push events into a running session with channels" | https://code.claude.com/docs/en/channels.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 8, 11 |
| G31 | Tài liệu Claude Code, "Manage costs effectively" | https://code.claude.com/docs/en/costs.md | Gốc: tài liệu chính thức. Đọc trực tiếp | 7, 8 |
| G32 | Mục lục tài liệu Claude Code | https://code.claude.com/docs/llms.txt | Gốc: tài liệu chính thức. Tải về, dùng để lấy đúng link | 2 |
| G33 | Bộ skill Việt, repo `minhnv0807/ai-business-skills` | https://github.com/minhnv0807/ai-business-skills | Gốc: repo. Đọc README, cây file, tải các skill liên quan | 5, 6 |
| G34 | Repo `coreyhaines31/marketingskills` | https://github.com/coreyhaines31/marketingskills | Gốc: repo. Đọc README, cây file, tải các skill liên quan | 5 |
| G35 | Repo `anthropics/knowledge-work-plugins` | https://github.com/anthropics/knowledge-work-plugins | Gốc: repo chính thức. Đọc README, cây file, tải các skill liên quan | 5 |
| G36 | Repo `anthropics/skills` | https://github.com/anthropics/skills | Gốc: repo chính thức. Đọc README, cây file, file giấy phép từng skill | 5 |
| G37 | Plugin `skill-creator` trong marketplace chính thức của Anthropic | https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator | Gốc: repo chính thức. Đọc file skill | 4, 5, 8 |
| G38 | Meta, bài công bố máy chủ MCP cho quảng cáo | https://developers.facebook.com/blog/post/2026/07/16/meta-ads-mcp-server/ | Gốc: trang chính thức. Đọc qua công cụ tóm tắt trang | 5 |
| G39 | TikTok for Business, bài về Agentic Hub và MCP | https://ads.tiktok.com/business/en-US/blog/tiktok-agentic-hub-ai-agents-skills-mcp | Gốc: trang chính thức. Đọc qua công cụ tóm tắt trang | 5 |
| G40 | Repo `googleads/google-ads-mcp` | https://github.com/googleads/google-ads-mcp | Gốc: repo chính thức. Đọc qua công cụ tóm tắt trang | 5 |
| G41 | Luật số 75/2025/QH15 sửa đổi Luật Quảng cáo, bản đăng trên LuatVietnam | https://luatvietnam.vn/thuong-mai/luat-quang-cao-sua-doi-2025-so-75-2025-qh15-404208-d1.html | Gốc: văn bản luật, bản đăng lại trên trang tra cứu. Chưa đọc toàn văn | 6 |
| T42 | LuatVietnam, bài tóm tắt quy định mới với người quảng cáo sản phẩm từ 1/1/2026 | https://luatvietnam.vn/linh-vuc-khac/kols-quang-cao-san-pham-can-luu-y-04-quy-dinh-moi-tu-01-01-2026-883-106335-article.html | Thứ cấp: bài tóm tắt. Đọc qua công cụ tóm tắt trang | 1, 6 |
| T43 | Bộ Công Thương, bài về quy định mới của Luật Bảo vệ quyền lợi người tiêu dùng 2023 | https://moit.gov.vn/tin-tuc/bao-chi-voi-nguoi-dan/mot-so-quy-dinh-moi-tai-luat-bao-ve-quyen-loi-nguoi-tieu-dung-nam-2023.html | Thứ cấp: bài giới thiệu luật trên trang của Bộ. Chỉ đọc qua kết quả tìm kiếm | 6 |
| G44 | Meta, tiêu chuẩn cộng đồng "Inauthentic Behavior" | https://transparency.meta.com/policies/community-standards/inauthentic-behavior | Gốc: chính sách nền tảng. Chỉ đọc qua kết quả tìm kiếm | 1, 6 |
| G45 | TikTok, nguyên tắc cộng đồng "Integrity and Authenticity" | https://www.tiktok.com/community-guidelines/en/integrity-authenticity/ | Gốc: chính sách nền tảng. Chỉ đọc qua kết quả tìm kiếm | 1, 6 |
| G46 | TikTok, chính sách quảng cáo về nội dung gây hiểu lầm và sai sự thật | https://ads.tiktok.com/help/article/tiktok-ads-policy-misleading-and-false-content | Gốc: chính sách nền tảng. Chỉ đọc qua kết quả tìm kiếm | 6 |
| G47 | Google, chính sách quảng cáo về tuyên bố không đáng tin cậy | https://support.google.com/adspolicy/answer/15936857 | Gốc: chính sách nền tảng. Chỉ đọc qua kết quả tìm kiếm | 6 |
| T48 | PwC Việt Nam, bản tin về quy định mới bảo vệ dữ liệu cá nhân | https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html | Thứ cấp: bản tin pháp lý. Chỉ đọc qua kết quả tìm kiếm. Hôm viết báo cáo, công cụ tự động bị trang từ chối | 11 |
| G49 | Hermes Agent, repo `NousResearch/hermes-agent` | https://github.com/NousResearch/hermes-agent | Gốc: repo. Đọc README trực tiếp | 7, 8 |
| G50 | Hermes Agent, tài liệu "Kanban Multi-Agent" | https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7, 8 |
| G51 | Hermes Agent, tài liệu "Bot Mode" | https://hermes-agent.nousresearch.com/docs/user-guide/bot-mode | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7 |
| G52 | Hermes Agent, tài liệu "Profile Distributions" | https://hermes-agent.nousresearch.com/docs/user-guide/profile-distributions | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7 |
| G53 | Hermes Agent, tài liệu về nhà cung cấp model và cách tính tiền | https://hermes-agent.nousresearch.com/docs/integrations/providers | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7, 8 |
| G54 | Hermes Agent, tài liệu "Curator" | https://hermes-agent.nousresearch.com/docs/user-guide/features/curator | Gốc: tài liệu sản phẩm. Đọc bản Markdown trong repo | 8 |
| G55 | OpenMausBot, repo `milind-soni/OpenMausBot` | https://github.com/milind-soni/OpenMausBot | Gốc: repo. Đọc README, file tài liệu, một phần mã nguồn | 7 |
| G56 | OpenMausBot, bản toàn văn tài liệu | https://docs.openmausbot.com/llms-full.txt | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7 |
| G57 | OpenMausBot, tài liệu chạy không màn hình và file cài đội | https://raw.githubusercontent.com/milind-soni/OpenMausBot/main/docs/headless-cli.md | Gốc: tài liệu sản phẩm. Đọc trực tiếp | 7 |
| G58 | OpenMausBot, kho mẫu đội `milind-soni/openmausbot-teams` | https://github.com/milind-soni/openmausbot-teams | Gốc: repo. Đọc file định dạng và vài mẫu | 7 |
| G59 | MausBot, bảng giá bản đám mây | https://www.mausbot.com/pricing | Gốc: trang chính thức. Đọc qua nhánh nghiên cứu | 7 |
| G60 | Chuẩn mở Agent Skills | https://agentskills.io/home | Gốc: trang của chuẩn. Chỉ đọc qua kết quả tìm kiếm | 7, 11 |
| G61 | Repo `BayramAnnakov/claude-reflect` | https://github.com/BayramAnnakov/claude-reflect | Gốc: repo. Đọc README, số liệu qua API GitHub | 8 |
| G62 | Repo `thedotmack/claude-mem` | https://github.com/thedotmack/claude-mem | Gốc: repo. Đọc README, số liệu qua API GitHub | 8 |
| G63 | Repo `MrLesk/Backlog.md` | https://github.com/MrLesk/Backlog.md | Gốc: repo. Đọc README, số liệu qua API GitHub | 8 |
| G64 | Plugin kênh Telegram trong marketplace chính thức của Anthropic | https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/telegram | Gốc: repo chính thức. Đọc qua tài liệu Channels | 8 |
| G65 | README của gói `claude-plugin-zalo` bản 0.0.4 | https://cdn.jsdelivr.net/npm/claude-plugin-zalo@0.0.4/README.md | Gốc: tài liệu của gói. Đọc trực tiếp | 8 |
| G66 | Repo `pixel-agents-hq/pixel-agents` | https://github.com/pixel-agents-hq/pixel-agents | Gốc: repo. Đọc README, nhật ký thay đổi, một phần mã nguồn, danh sách lỗi mở | 9 |
| G67 | Repo `iamlukethedev/Claw3D` | https://github.com/iamlukethedev/Claw3D | Gốc: repo. Đọc README | 9 |
| G68 | Repo `andyluu98/vn-ai-agent-office` | https://github.com/andyluu98/vn-ai-agent-office | Gốc: repo. Đọc tài liệu bộ nối Claude Code | 9 |
| G69 | Repo `JuniorXcoder/hermes-virtual-office` | https://github.com/JuniorXcoder/hermes-virtual-office | Gốc: repo. Đọc README | 9 |
| G70 | Repo `Charonyuu/whatsmyagentdoing` | https://github.com/Charonyuu/whatsmyagentdoing | Gốc: repo. Đọc README | 9 |
| G71 | Trang chính thức của hệ sinh thái ALL1 | https://all1.vn | Gốc: trang chính thức. Mở bằng trình duyệt ngày khảo sát | 10 |
| G72 | Ebook "Đội quân AI kiếm tiền", 78 trang, tác giả ghi trên bìa: Nguyên On The Go | Không có link: file PDF do chủ dự án cung cấp | Gốc: tài liệu do chủ dự án cung cấp, không có giấy phép dùng lại. Đọc toàn văn, chỉ lấy nguyên tắc | 2, 3, 4 |

Ghi chú về danh mục:
- Mọi link trong bảng đều có trong các file của phiên nghiên cứu. Không có link nào do người viết báo cáo tự tìm thêm.
- Ngày 29 tháng 11 năm 2026, tất cả link được mở thử lại bằng công cụ tự động. Các link đều phản hồi, trừ link của PwC bị trang từ chối công cụ tự động.
- "Đọc qua công cụ tóm tắt trang" nghĩa là trang gốc được mở, nhưng nội dung đi qua một lớp tóm tắt trước khi tới người nghiên cứu.
- "Chỉ đọc qua kết quả tìm kiếm" nghĩa là trang gốc chưa được mở ở phiên trước.
