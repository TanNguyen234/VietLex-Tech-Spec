---
role: chapter
chapter_number: 3
numbered: true
title: "CHƯƠNG 3: CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ"
---
# CHƯƠNG 3: CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ

## Môi trường cài đặt và cấu hình thử nghiệm

Toàn bộ các phép thử tự động ngoại tuyến, kiểm thử giao diện trên trình duyệt thật và các đợt đo lường chuẩn được thực thi trên cùng phiên bản mã nguồn ngày 22/11/2026. Phiên bản này đã tích hợp đầy đủ các bài kiểm thử hồi quy theo quy trình phát triển hướng kiểm thử **TDD** từ hai đợt kiểm tra ngày 19/11 và 22/11/2026. Bảng 3.1 liệt kê cấu hình phần cứng, phần mềm và kho dữ liệu sử dụng trong suốt quá trình thử nghiệm.

:::table
caption: Bảng 3.1. Môi trường cài đặt và cấu hình thử nghiệm hệ thống VietLex
col_widths_ratio: [0.30, 0.70]
| Thành phần | Phiên bản và cấu hình thực tế |
|---|---|
| Hệ điều hành | Windows 10 Pro 10.0.19045 (kiến trúc x64) |
| Nền tảng thực thi | Python 3.12.4 (kiểm thử máy chủ bất đồng bộ) và môi trường Node CJS (kiểm thử hành vi giao diện trình duyệt) |
| Trình duyệt kiểm thử trực tiếp | Google Chrome 157.0.8103.80 chế độ hiển thị trực quan ở ba khung nhìn: `1920 x 1080`, `1366 x 768` và `390 x 844` |
| Kho văn bản cục bộ | Kho SQLite chuẩn hóa nén Zstd dung lượng `3,31 GB` (`518.255` văn bản) và chỉ mục toàn văn cục bộ (`4.989` văn bản; `102.622` đoạn) |
| Kho dữ liệu đám mây | Supabase PostgreSQL (4 bảng công khai, `6.541` văn bản); Qdrant Cloud (4 collection, `233.589` điểm tổng cụm); MongoDB Atlas `Legal-RAG` (10 collection tổng cụm chứa `851` tài liệu, gồm 9 collection nghiệp vụ) |
| Chế độ máy chủ thử nghiệm | Đợt 1 (khách, cửa sổ đọc và 5 kịch bản đời thường `U01`–`U05`): chế độ không trạng thái cục bộ trên cổng `8100`; Đợt 2 (tra cứu, người dùng và quản trị): kết nối trực tiếp MongoDB Atlas `Legal-RAG` |
| Mức độ hoàn thiện kiểm thử | Phiên bản hoàn thiện tích hợp 6 bản sửa ngày 19/11/2026 (`BF-01` đến `BF-06`) và 3 bản sửa ngày 22/11/2026 (`BF-19-01` đến `BF-19-03`) |
:::

## Kết quả kiểm thử tự động ngoại tuyến

Để giữ các thay đổi ở giao diện và chuỗi xử lý không làm hỏng tính năng cũ, hệ thống duy trì song song hai bộ kiểm thử tự động ngoại tuyến: bộ kiểm thử máy chủ Python (`pytest`) kèm lớp khóa kết nối mạng ngoài (`socket guard`[^fn8]) và bộ kiểm thử giao diện chạy trên Node CJS mà không tốn chi phí gọi mô hình trả phí. Bảng 3.2 đối chiếu số liệu qua ba mốc gồm lượt đo chuẩn ngày 18/11, lượt sau `6` bản sửa ngày 19/11 và lượt chạy hoàn chỉnh sau `3` bản sửa ngày 22/11/2026.

:::table
caption: Bảng 3.2. Kết quả bộ kiểm thử tự động ngoại tuyến qua các đợt cập nhật và sửa lỗi TDD
col_widths_ratio: [0.34, 0.20, 0.22, 0.24]
| Chỉ số kiểm thử | Mốc chuẩn (18/11/2026) | Sau sửa lỗi (19/11/2026) | Đợt cuối (22/11/2026) |
|---|---|---|---|
| Kiểm thử máy chủ Python thu thập được | `2.553` | `2.562` | `2.584` |
| Kiểm thử máy chủ ngoại tuyến được chọn | `2.547` | `2.556` | `2.578` |
| Kiểm thử giao diện Node CJS bổ trợ | Chưa tách riêng | Chưa tách riêng | `36` |
| Tổng bài kiểm thử ngoại tuyến đạt (`passed`) | `2.547` | `2.556` | **2.614** (`2.578` + `36`) |
| Số bài thất bại hoặc lỗi thiết lập (`failed / errors`) | `0 / 0` | `0 / 0` | `0 / 0` |
| Số bài bỏ qua có điều kiện (`skipped`) | `0` | `0` | `0` |
| Số bài trực tuyến tách riêng (`deselected`) | `6` | `6` | `6` |
| Tổng thời gian thực thi | `438,73` giây | `357,54` giây | `279,19s` (`pytest`) + `7,84s` (Node UI) |
| Mã thoát tiến trình (`exit code`) | `0` | `0` | `0` (cả hai tiến trình) |
| Số lượt gọi dịch vụ trả phí ngoài | `0` | `0` | `0` (bị chặn bởi lớp khóa mạng) |
:::

Sáu kịch bản kiểm thử tự động gắn nhãn trực tuyến (`live`) vẫn được tách riêng ở trạng thái chưa chạy (`NOT RUN`) trong bộ chạy nhanh ngoại tuyến nhằm giữ an toàn ngân sách API. Bảng 3.3 trình bày rõ điều kiện kích hoạt và phạm vi kiểm chứng bù trừ tương đương cho từng kịch bản.

:::table
caption: Bảng 3.3. Phân loại sáu kịch bản kiểm thử tự động mang nhãn trực tuyến (live)
col_widths_ratio: [0.30, 0.22, 0.20, 0.28]
| Kịch bản kiểm thử trực tuyến | Điều kiện kích hoạt | Chi phí ước tính | Trạng thái và đối chiếu tương đương |
|---|---|---|---|
| Kiểm tra sinh văn bản và tạo vector nhúng Vertex AI | Chạy trực tuyến có cờ kích hoạt Vertex AI | 2 lượt gọi (1 LLM + 1 Embedding) | `NOT RUN` (đã xác minh tương đương qua Đợt 1 và chấm Ragas live 22/11) |
| Kiểm tra tái xếp hạng trên Qdrant kết hợp Pinecone | Chạy trực tuyến có cờ kích hoạt Reranker | 2 lượt rerank | `NOT RUN` (thuộc nhánh dự phòng kế thừa) |
| Kiểm tra luồng RAG đầy đủ kèm ghi nhận usage | Chạy trực tuyến gắn cờ live | 2–6 lượt Embedding + LLM | `NOT RUN` (đã xác minh qua 5 kịch bản đời thường Đợt 1 ngày 22/11) |
| Kiểm tra tổng hợp báo cáo trên nguồn mẫu | Chạy trực tuyến gắn cờ live | Không giới hạn cứng LLM/Tavily | `NOT RUN` (giữ trần ngân sách dịch vụ trả phí) |
| Kiểm tra sự tồn tại bộ trọng số Qwen LoRA cục bộ | Tiền kiểm trọng số cục bộ | `0` chi phí ngoài | `NOT RUN` (thử nghiệm mô hình cục bộ ngoài phạm vi ứng dụng web) |
| Đánh giá điểm tương đồng bộ nhúng Qwen LoRA | Chạy CPU cục bộ | `0` chi phí ngoài | `NOT RUN` (thử nghiệm mô hình cục bộ ngoài phạm vi ứng dụng web) |
:::

## Kiểm thử chức năng, phân quyền theo vai trò và giao diện trực tiếp

Phiên kiểm thử đảm bảo chất lượng phần mềm (**QA**) trên trình duyệt Google Chrome hiển thị được thực hiện lại vào ngày 22/11/2026 theo thao tác nhấp chuột tuần tự của người dùng thật xuyên suốt ba vai trò: khách ẩn danh, người dùng đã đăng nhập (`user`) và quản trị viên (`admin`). Toàn bộ bộ chứng cứ trong manifest QA gồm **30 ảnh chụp màn hình** (`19` màn hình tương tác và màn hình mới chụp trực tiếp ngày 22/11/2026 cùng `11` màn hình tĩnh kế thừa từ ngày 19/11/2026), tất cả `30/30` tệp đều kiểm khớp mã băm hợp lệ và không ghi nhận lỗi trình duyệt (26 ảnh đại diện được chèn minh họa từ Hình 3.1 đến Hình 3.26).

### Tổng hợp độ phủ chức năng, phân quyền và bảo toàn dữ liệu

Bảng 3.4 tổng hợp độ phủ kiểm thử tự động kết hợp kiểm thử trình duyệt trực tiếp qua tám nhóm nghiệp vụ (bao phủ 135 dòng kiểm soát chức năng của hệ thống, 87 dòng gắn ánh xạ kiểm thử đơn vị trực tiếp cùng toàn bộ cập nhật ngày 22/11/2026).

:::table
caption: Bảng 3.4. Tổng hợp kiểm thử chức năng theo tám nhóm nghiệp vụ và vai trò ngày 22/11/2026
col_widths_ratio: [0.22, 0.14, 0.14, 0.50]
| Nhóm chức năng | Tổng dòng kiểm tra | Có ánh xạ unit test | Kết quả kiểm thử trực tiếp (22/11/2026) |
|---|---|---|---|
| Hỏi đáp, phiên, quản trị và phản hồi | `35` | `24` | Đạt: Trang chủ thử nghiệm đổi sáng tối, thu gọn thanh hội thoại, mở cửa sổ đọc phóng to chữ, 5 kịch bản đời thường `U01`–`U05` đạt `HTTP 200` và mở ngăn bằng chứng |
| Kho văn bản, xếp hạng và định tuyến | `8` | `8` | Đạt: Xác nhận cụm tìm kiếm Qdrant sẵn sàng; trang sức khỏe kho luật `/admin/corpus` hiển thị đủ `518.255` văn bản với `0` bản ghi thiếu ngày hay thiếu nguồn |
| Tra cứu và trang công khai | `9` | `7` | Đạt: Tra cứu siêu dữ liệu và toàn văn cụm từ, trình đọc 3 cột (`262` mục lục điều khoản), trang quyền riêng tư và điều khoản sử dụng đạt `HTTP 200` |
| Hiệu lực pháp luật | `10` | `7` | Đạt: Tra cứu sự kiện hiệu lực `45/2019/QH14` và trang sổ đăng ký dùng chung đạt `HTTP 200`; các thao tác ghi dữ liệu hiệu lực giữ nguyên không kích hoạt |
| Tìm kiếm web chính thức | `5` | `4` | Đạt: Bổ trợ web hai tầng và ánh xạ khẩu ngữ hoạt động ổn định trong hỏi đáp thực tế; tác vụ chạy web nền trong hồ sơ kiểm chứng bằng unit test |
| Hồ sơ nghiên cứu luật sư | `41` | `22` | Đạt: Tạo mới hồ sơ 3 bước rút gọn, ghim `2` trích đoạn Bộ luật Lao động 2019, tự động chọn sẵn `2/2` bằng chứng hợp lệ, giữ phông Noto Serif sạch dấu và dọn sạch hồ sơ khi kết thúc |
| Tài khoản và cài đặt | `20` | `11` | Đạt: Đăng ký, đăng nhập có bảo vệ CSRF, khôi phục mật khẩu, trang cài đặt và đăng xuất; giữ cờ tắt gửi email thật khi kiểm thử |
| Quản trị hệ thống và đánh giá Ragas | `7` | `4` | Đạt: Thanh bên quản trị 11 mục tiếng Việt bật tắt thu gọn mượt; chạy thử nghiệm và chấm đủ 5 chỉ số Ragas trực tiếp qua `vertex_ai` đạt `HTTP 200`; trang công bố đánh giá hoạt động ổn định |
| Tổng cộng toàn hệ thống | `135` | `87` | Đạt `30/30` ảnh kiểm thử trong manifest (`26` ảnh minh họa), `5/5` kịch bản đời thường, phân quyền RBAC hợp lệ và `mongo_delta = 0` trên `851` tài liệu |
:::

Bảng 3.5 chi tiết hóa kết quả kiểm tra phân quyền theo vai trò (**RBAC**) và tính đáp ứng đa kích thước màn hình (`Responsive`) trên khu vực công khai lẫn các trang quản trị vừa cập nhật (`/admin`, `/admin/corpus`, `/admin/evaluations`). Đồng thời, bảng cũng ghi nhận kết quả kiểm toán bảo toàn dữ liệu trên toàn bộ `10` collection của MongoDB Atlas `Legal-RAG`.

:::table
caption: Bảng 3.5. Kết quả kiểm thử phân quyền RBAC, giao diện đáp ứng và bảo toàn dữ liệu ngày 22/11/2026
col_widths_ratio: [0.22, 0.28, 0.24, 0.26]
| Vai trò / Hạng mục | Tuyến hoặc phạm vi kiểm tra | Kết quả đo thực tế | Nhận xét đánh giá |
|---|---|---|---|
| Khách chưa đăng nhập | Trang quản trị (`/admin`) và khu cài đặt tài khoản | `HTTP 401 Unauthorized` | Đạt: Chặn truy cập khu vực quản trị và thiết lập cá nhân khi chưa đăng nhập |
| Người dùng thường (`user`) | Đăng ký tài khoản thử mới và truy cập tuyến quản trị `/admin` | `HTTP 403 Forbidden` | Đạt: Ngăn chặn leo thang đặc quyền từ người dùng thường lên quản trị viên |
| Tài khoản quản trị (`admin`) | Toàn bộ khu vực quản trị gồm `/admin/corpus` và `/admin/evaluations` | `HTTP 200 OK` và thu gọn thanh bên tiếng Việt hợp lệ | Đạt: Phục vụ đầy đủ nghiệp vụ vận hành và đánh giá trực tiếp |
| Tính đáp ứng (`Responsive`) | Khung nhìn `1366 x 768` và `390 x 844` trên `/`, `/admin`, `/admin/corpus`, `/admin/evaluations` | `overflowX = false` ở mọi phép đo (`1366/1366`, `1351/1351` và `375/375`) | Đạt: Không vỡ khung trang hay tràn ngang trên cả máy tính xách tay và điện thoại |
| Bảo toàn dữ liệu MongoDB Atlas | Toàn bộ `10` collection tổng cộng `851` tài liệu (`users = 9`, `auth_sessions = 119`, `chat_sessions = 281`, `evaluation_logs = 326`, `research_workspaces = 7`, `raw_legal_documents = 93`, `admin_audit_logs = 16`, `account_tokens = 0`, `demo_usage = 0`, `test = 0`) | Đã xóa chính xác `4` bản ghi QA tạm (`auth_sessions = 1`, `evaluation_logs = 1`, `research_workspaces = 1`, `users = 1`); độ lệch cuối: `mongo_delta = 0` trên `10/10` collection | Đạt: Khối dọn dẹp hoạt động chuẩn xác, giữ nguyên hoàn toàn cơ sở dữ liệu sản xuất |
:::

### Ảnh chụp màn hình thực tế khu vực công khai, hỏi đáp và tra cứu (14 ảnh)

Khu vực công khai và tra cứu được kiểm chứng trên `16` tuyến nghiệp vụ và minh họa qua `14` ảnh chụp màn hình chọn lọc (Hình 3.1 đến Hình 3.14). Bộ ảnh bao gồm giao diện khởi tạo hỗ trợ đổi sáng tối, tiến trình phát luồng, năm kịch bản hỏi đáp đời thường (`U01`–`U05`), ngăn bằng chứng, cửa sổ đọc tập trung mới bổ sung (`Hình 3.5`), hai chế độ tìm kiếm văn bản, trình đọc ba cột, tra cứu sự kiện hiệu lực và phòng đánh giá chất lượng công khai. Hai trang quy định pháp lý tĩnh (`/privacy` và `/terms`) chỉ chứa điều khoản ngắn nên được xác minh qua mã phản hồi `HTTP 200 OK` trên trình duyệt mà không chèn ảnh lặp lại.

:::figure
kind: screen
file: cap_01_home.png
caption: "Hình 3.1. Ảnh màn hình trang chủ hỏi đáp pháp luật chế độ sáng"
:::

Trên Hình 3.1, thanh điều hướng, nút chuyển đổi chế độ sáng tối và danh sách hội thoại thu gọn bên trái hiển thị cân đối ở độ phân giải `1920 x 1080`. Khi gửi câu hỏi tình huống thực tập không ký giấy tờ (`U01`), Hình 3.2 ghi nhận khung tiến trình xử lý luồng NDJSON cập nhật từng chặng theo thời gian thực từ kiểm duyệt đầu vào, truy hồi lai, mở rộng điều luật tới sinh câu trả lời.

:::figure
kind: screen
file: cap_02_chat_stream_progress.png
caption: "Hình 3.2. Ảnh màn hình tiến trình xử lý luồng câu trả lời theo từng chặng"
:::

:::figure
kind: screen
file: cap_03_chat_u01_thuctap.png
caption: "Hình 3.3. Ảnh màn hình kết quả hỏi đáp kịch bản U01 về thực tập gần hai tháng không ký giấy tờ"
:::

Ở kịch bản `U01` (Hình 3.3), người dùng đặt câu hỏi bằng văn nói (*"em đi thực tập ở công ty gần 2 tháng không ký giấy tờ gì hết, giờ làm xong họ không trả trợ cấp gì luôn có đòi được không ạ?"*). Nhờ ánh xạ từ khóa `"thực tập"` sang `"thực tập học nghề tập nghề"`, hệ thống truy hồi 11 nguồn luật trong `27,11` giây để phân biệt rõ giữa học nghề thuần túy và trường hợp trực tiếp lao động hưởng lương theo Điều 13 và Điều 61 Bộ luật Lao động (**BLLĐ**) 2019 [@vn-blld-2019], Điều 119 và 469 Bộ luật Dân sự (**BLDS**) 2015 [@vn-blds-2015] cùng chế tài tại Nghị định 28/2020/NĐ-CP. Khi bấm mở nguồn bên cạnh trích dẫn, ngăn bằng chứng pháp lý trượt ra ở cạnh phải (Hình 3.4) hiển thị nguyên văn điều luật rõ nét. Đặc biệt, tính năng mới trên **Hình 3.5** là **cửa sổ đọc tập trung** mở ra từ nút `Phóng to`, cho phép phóng to cỡ chữ (`A+`/`A-`), sao chép văn bản sạch và duyệt danh sách nguồn rút gọn ở chân hộp thoại.

:::figure
kind: screen
file: cap_04_evidence_drawer.png
caption: "Hình 3.4. Ảnh màn hình ngăn bằng chứng pháp lý trượt từ thẻ trích dẫn"
:::

:::figure
kind: screen
file: cap_04b_message_reader_modal.png
caption: "Hình 3.5. Ảnh màn hình cửa sổ đọc tập trung mở từ nút phóng to với thanh chỉnh cỡ chữ và nguồn"
:::

:::figure
kind: screen
file: cap_05_chat_u02_muontien_zalo.png
caption: "Hình 3.6. Ảnh màn hình kết quả hỏi đáp kịch bản U02 về cho bạn mượn tiền qua chuyển khoản và tin nhắn Zalo"
:::

Kịch bản `U02` (Hình 3.6) xử lý trong `12,31` giây qua 10 nguồn, giải thích chính xác giá trị chứng cứ của sao kê ngân hàng và dữ liệu tin nhắn điện tử theo Điều 94, Điều 95 Khoản 3, Điều 97 và Điều 192 Bộ luật Tố tụng dân sự (**BLTTDS**) 2015. Tuy vậy, kết quả thực nghiệm cũng chỉ ra một giới hạn ngữ nghĩa: cụm dân gian *"cho mượn"* khiến truy hồi ưu tiên kéo Điều 499 BLDS 2015 (hợp đồng mượn tài sản nói chung) thay vì nhóm vay tiền có hoàn trả (Điều 463–469), cần tiếp tục mở rộng từ điển đồng nghĩa đời thường ở phiên bản sau. Tiếp đó, kịch bản `U03` (Hình 3.7) ánh xạ *"nghỉ việc ngang"* sang *"đơn phương chấm dứt hợp đồng lao động"* trong `11,73` giây qua 11 nguồn để tách bạch trách nhiệm chốt sổ BHXH và trả đủ lương ngày công thực tế (Điều 35, 36, 40, 41 BLLĐ 2019 và Nghị định 12/2022/NĐ-CP). Kịch bản `U04` (Hình 3.8) chuyển *"phòng trọ"* và *"tiền cọc"* sang quan hệ đặt cọc thuê nhà ở (Điều 328, Điều 472 BLDS 2015 và Nghị định 100/2024/NĐ-CP) trong `11,50` giây. Ở kịch bản `U05` (Hình 3.9), sau khi khắc phục lỗi **BF-19-01**, câu chào hỏi năng lực *"chào bạn, bạn làm được gì vậy?"* được chặn gọn tại tầng tiền xử lý, phản hồi đúng vai trò trợ lý với `0` trích dẫn nhầm văn bản.

:::figure
kind: screen
file: cap_06_chat_u03_nghingang_luong.png
caption: "Hình 3.7. Ảnh màn hình kết quả hỏi đáp kịch bản U03 về nghỉ việc ngang bị giữ lương và sổ bảo hiểm xã hội"
:::

:::figure
kind: screen
file: cap_07_chat_u04_thuetro_coc.png
caption: "Hình 3.8. Ảnh màn hình kết quả hỏi đáp kịch bản U04 về thuê phòng trọ và xử lý tiền đặt cọc"
:::

:::figure
kind: screen
file: cap_08_chat_u05_chao_guardrail.png
caption: "Hình 3.9. Ảnh màn hình kết quả kịch bản U05 kiểm tra chặn an toàn lời chào hỏi năng lực trợ lý"
:::

:::figure
kind: screen
file: cap_09_search_metadata_v21.png
caption: "Hình 3.10. Ảnh màn hình tra cứu văn bản theo số hiệu và siêu dữ liệu"
:::

Hai hình thức tìm kiếm văn bản hoạt động chính xác trên Hình 3.10 (tra cứu siêu dữ liệu theo số hiệu `45/2019/QH14` trả về Bộ luật Lao động 2019) và Hình 3.11 (tra cứu toàn văn cụm từ `thử việc` khớp trực tiếp đoạn văn bản kèm chức năng sao chép trích dẫn). Khi mở văn bản vào trình đọc (Hình 3.12), bố cục ba cột hiển thị trọn vẹn mục lục `262` mục bên trái rộng 230 px không bị cắt chữ tiêu đề, nội dung từng điều ở giữa và nút ghim vào hồ sơ bên phải.

:::figure
kind: screen
file: cap_10_search_body.png
caption: "Hình 3.11. Ảnh màn hình tra cứu toàn văn theo từ khóa trong điều khoản"
:::

:::figure
kind: screen
file: cap_11_document_reader.png
caption: "Hình 3.12. Ảnh màn hình trình đọc toàn văn văn bản pháp luật ba cột"
:::

:::figure
kind: screen
file: cap_12_legal_status.png
caption: "Hình 3.13. Ảnh màn hình tra cứu sự kiện hiệu lực pháp lý theo mốc ngày"
:::

Các chức năng công khai còn lại hoạt động thông suốt trên Hình 3.13 (tra cứu sự kiện hiệu lực) và Hình 3.14 (phòng công bố đánh giá chất lượng hiển thị cấu hình đo, độ trễ và các chỉ số Ragas công khai cập nhật). Hai trang thông tin pháp lý (`/privacy` và `/terms`) giữ văn bản điều khoản tiếng Việt rõ ràng, đạt phản hồi `HTTP 200 OK` không lỗi giao diện khi kiểm tra trực tiếp.

:::figure
kind: screen
file: cap_13_evaluation_lab.png
caption: "Hình 3.14. Ảnh màn hình phòng công bố kết quả đánh giá chất lượng công khai"
:::

### Ảnh chụp màn hình thực tế khu vực tài khoản và hồ sơ nghiên cứu (4 ảnh)

Bốn ảnh chọn lọc tiếp theo (Hình 3.15 đến Hình 3.18) minh họa khu vực tài khoản và không gian hồ sơ nghiên cứu. Trang đăng nhập chuẩn hai cột ở Hình 3.15 đại diện cho nhóm biểu mẫu xác thực có thẻ CSRF (hai tuyến khôi phục mật khẩu `/forgot-password` và đăng ký `/register` dùng chung bố cục tương tự đã kiểm thử đạt `HTTP 200 OK`). Tiếp theo là màn hình khởi tạo danh sách hồ sơ nghiên cứu (Hình 3.16), màn hình thao tác bên trong **quy trình ba bước rút gọn** (`01 / Nguồn & Tài liệu` -> `02 / Phân tích & Rà soát` -> `03 / Báo cáo & Xuất file`) ở Hình 3.17, và trang cài đặt tài khoản kèm bảng quản lý phiên đăng nhập ở Hình 3.18. Trong đợt kiểm thử ngày 22/11/2026, hồ sơ vừa tạo tự động ghim và chọn sẵn `2/2` bằng chứng Bộ luật Lao động 2019, đồng thời các tiêu đề bước đã hiển thị đúng dấu tiếng Việt nhờ phông chữ Noto Serif sau khi sửa **BF-19-03**.

:::figure
kind: screen
file: cap_16_login_v21.png
caption: "Hình 3.15. Ảnh màn hình trang đăng nhập hệ thống (đại diện nhóm biểu mẫu xác thực)"
:::

:::figure
kind: screen
file: cap_19_workspaces_list_v21.png
caption: "Hình 3.16. Ảnh màn hình danh sách hồ sơ nghiên cứu của người dùng đã đăng nhập"
:::

:::figure
kind: screen
file: cap_20_workspace_detail.png
caption: "Hình 3.17. Ảnh màn hình chi tiết hồ sơ nghiên cứu ba bước rút gọn và bằng chứng tự chọn"
:::

:::figure
kind: screen
file: cap_21_settings_user.png
caption: "Hình 3.18. Ảnh màn hình trang cài đặt tài khoản và quản lý phiên đăng nhập"
:::

### Ảnh chụp màn hình thực tế khu vực quản trị vận hành (8 ảnh)

Tám màn hình khu vực quản trị (Hình 3.19 đến Hình 3.26) kiểm chứng thanh điều hướng `11` mục hoàn toàn bằng tiếng Việt kèm nút bật tắt thu gọn mới bổ sung. Cụ thể gồm trang tổng quan vận hành, cấu hình sáu nhà cung cấp AI, nhật ký kiểm toán, lịch sử hỏi đáp, quản lý tài khoản, sổ hiệu lực dùng chung, trang chất lượng và sức khỏe kho luật (`Hình 3.25`) và trang thử nghiệm trực tiếp chấm điểm Ragas 5 tiêu chí (`Hình 3.26`).

:::figure
kind: screen
file: cap_22_admin_overview.png
caption: "Hình 3.19. Ảnh màn hình bảng điều khiển tổng quan quản trị với thanh bên tiếng Việt"
:::

:::figure
kind: screen
file: cap_23_admin_providers.png
caption: "Hình 3.20. Ảnh màn hình quản trị cấu hình sáu nhà cung cấp mô hình AI"
:::

:::figure
kind: screen
file: cap_24_admin_audit.png
caption: "Hình 3.21. Ảnh màn hình nhật ký kiểm toán các thao tác quản trị"
:::

:::figure
kind: screen
file: cap_25_admin_requests.png
caption: "Hình 3.22. Ảnh màn hình nhật ký chi tiết các lượt truy vấn hệ thống"
:::

:::figure
kind: screen
file: cap_26_admin_users.png
caption: "Hình 3.23. Ảnh màn hình quản lý danh sách tài khoản và phân quyền người dùng"
:::

:::figure
kind: screen
file: cap_27_admin_legal_registry_v21.png
caption: "Hình 3.24. Ảnh màn hình quản trị sổ đăng ký hiệu lực pháp luật dùng chung"
:::

:::figure
kind: screen
file: cap_28_admin_corpus_health.png
caption: "Hình 3.25. Ảnh màn hình chất lượng và sức khỏe kho luật hiển thị 518.255 văn bản chuẩn"
:::

:::figure
kind: screen
file: cap_29_admin_evaluations_live.png
caption: "Hình 3.26. Ảnh màn hình chạy thử nghiệm câu hỏi trực tiếp và kết quả chấm năm chỉ số Ragas"
:::

## Tổng hợp các đợt sửa lỗi và bằng chứng khắc phục theo TDD

Trong giai đoạn nâng cấp kiến trúc (từ 11/11 đến 18/11/2026), hệ thống giải quyết tám nhóm vấn đề kỹ thuật cốt lõi về định tuyến mô hình, hậu kiểm trích dẫn điều, khoản và xếp hạng hiệu lực như thống kê tại Bảng 3.6.

:::table
caption: Bảng 3.6. Các đợt hoàn thiện kỹ thuật cốt lõi trong giai đoạn nâng cấp hệ thống
col_widths_ratio: [0.16, 0.44, 0.40]
| Mốc ngày | Phạm vi khắc phục và nâng cấp | Phân hệ tác động |
|---|---|---|
| 11/11/2026 | Khắc phục 7 nút thắt trong định tuyến LLM đa nhà cung cấp, cơ chế cache kiểm duyệt và truy hồi pháp luật | Bộ định tuyến LLM, đường ống RAG, cứu văn bản gốc và bổ trợ web |
| 11/11/2026 | Bổ sung bộ kiểm tra mệnh đề trích dẫn có phân biệt từng văn bản độc lập | Bộ kiểm soát trích dẫn điều, khoản (`CitationClauseGuard`) |
| 16/11/2026 | Sửa điều hướng trình duyệt, cơ chế đóng mở ngăn bằng chứng và công cụ tra cứu văn bản | Cổng giao tiếp tra cứu pháp luật, trình đọc 3 cột và tra cứu cục bộ |
| 16/11/2026 | Đặt bộ nhớ đệm ngữ nghĩa phía sau bước kiểm duyệt đầu vào bắt buộc | Bộ điều phối luồng hỏi đáp NDJSON |
| 17/11/2026 | Siết chặt đối chiếu trích dẫn, kiểm duyệt đầu ra và lọc chặt tên miền nguồn `.gov.vn` | Cấu hình hệ thống, NeMo Rails và bộ lọc Tavily hai tầng |
| 17/11/2026 | Bổ sung cơ chế thử lại khi gặp lỗi hạn mức tạm thời; nâng thời gian chờ kiểm duyệt từ `45s` lên `75s` | Bộ kiểm duyệt không máy chủ và cấu hình timeout |
| 18/11/2026 | Bảo toàn thứ hạng điều luật theo cấu trúc phân cấp và đối khớp khoản trong phạm vi toàn điều | Bộ truy hồi Vertex + Qdrant, mở rộng điều luật và cứu văn bản gốc |
| 18/11/2026 | Chặn lời chào ngoài phạm vi trước bước truy hồi; bổ sung giao diện điều khiển vai trò quản trị | Bộ phân loại ý định hỏi đáp và trang quản trị người dùng |
:::

Hai phiên kiểm thử trình duyệt thật ngày 19/11/2026 (`BF-01` đến `BF-06`) và ngày 22/11/2026 (`BF-19-01` đến `BF-19-03`) phát hiện tổng cộng **9 lỗi thực địa** ở ranh giới tương tác trình duyệt, bộ định tuyến Ragas trực tuyến và hiển thị tiếng Việt. Toàn bộ các lỗi đều được khắc phục theo quy trình phát triển hướng kiểm thử (TDD): viết kịch bản kiểm tra tái lập lỗi thất bại trước, sửa tận gốc nguyên nhân, chạy lại đủ `2.614` bài kiểm thử ngoại tuyến đạt 100% và xác minh bằng ảnh chụp màn hình mới (Bảng 3.7).

:::table
caption: Bảng 3.7. Tổng hợp chín lỗi thực địa phát hiện qua hai phiên kiểm thử trình duyệt và cách khắc phục theo TDD
col_widths_ratio: [0.11, 0.24, 0.33, 0.32]
| Mã lỗi (Ngày) | Triệu chứng trên giao diện | Nguyên nhân gốc | Giải pháp khắc phục & Bằng chứng |
|---|---|---|---|
| `BF-01` (19/11) | Phép tính đôi khi sót cặp dấu đô-la đơn làm vỡ hiển thị câu trả lời | Bộ lọc LaTeX mới bóc khối hai dấu đô-la và ngoặc vuông/tròn, bỏ sót dấu đô-la đơn | Mở rộng bộ lọc dấu đô-la đơn nhưng vẫn giữ nguyên ký hiệu tiền tệ; `0` lỗi rò ký tự toán học |
| `BF-02` (19/11) | Tiêu đề dẫn chiếu trong ngăn bằng chứng lệch dấu tiếng Việt và rơi phông | Chuỗi siêu dữ liệu lẫn chuẩn NFD và phông Noto Serif mới nạp trọng số 400 | Chuẩn hóa Unicode NFC và bổ sung `@font-face` độ đậm 500–900; hiển thị sắc nét (Hình 3.4) |
| `BF-03` (19/11) | Chế độ không trạng thái cục bộ mất ngữ cảnh ở lượt hỏi nối tiếp | Khi tắt lưu MongoDB, cả hàm ghi lẫn hàm đọc lịch sử phiên đều trả rỗng | Bổ sung bộ đệm phiên trên RAM giới hạn `32 phiên x 16 lượt` cô lập theo chủ sở hữu |
| `BF-04` (19/11) | Trang chủ dư khoảng trống đứng; ô lọc mục lục trình đọc bị cắt chữ | Quy tắc khung dọc áp sai chiều cao tối thiểu; cột mục lục `190 px` quá hẹp | Chỉnh CSS thu gọn khung thông báo, nới cột mục lục lên `230 px` (Hình 3.1, Hình 3.12) |
| `BF-05` (19/11) | Trang thống kê kho luật báo lỗi `HTTP 503` khi mở từ thanh bên | Quét SQLite `3,31 GB` (`518.255` dòng) thiếu chỉ mục phụ vượt timeout `20 giây` | Nâng trần chờ lên `45 giây` và gắn bộ đệm RAM theo dấu thời gian tệp kho (Hình 3.25) |
| `BF-06` (19/11) | Nhãn chọn mô hình bị ép rớt dọc từng chữ; nút đăng xuất giãn kín ngang | Khung điều khiển `350 px` thiếu quy tắc xuống dòng tự nhiên; nút đăng xuất đặt ngoài khung | Chỉnh quy tắc xuống dòng linh hoạt và đặt nút đăng xuất gọn trong thẻ cài đặt (Hình 3.18) |
| `BF-19-01` (22/11) | Câu *"chào bạn, bạn làm được gì vậy?"* lọt qua tầng lọc, chờ `23,58s` và trích nhầm 3 văn bản ngoài phạm vi | Sau khi tách mệnh đề `["chao ban", "ban lam duoc gi vay"]`, mẫu nhận diện thiếu tiểu từ cuối câu (`vay`, `the`, `nhi`, `a`) và cụm `"ho tro duoc gi"` | Bổ sung 3 kiểm thử TDD và mở rộng mẫu nhận diện ý định chào hỏi kèm tiểu từ lịch sự mà vẫn giữ điều kiện tránh chặn nhầm câu hỏi pháp lý (Hình 3.9) |
| `BF-19-02` (22/11) | Bấm chấm điểm Ragas trực tiếp trên trang quản trị bị treo vượt `150 giây` | Danh sách dự phòng đặt `omnigate` (nghẽn) và `gemini` (cạn hạn mức) trước `vertex_ai`; thiếu giới hạn chờ từng ứng viên cho tác vụ đánh giá 16 đoạn mất `52–95s` | Bổ sung 2 kiểm thử TDD, đảo thứ tự ưu tiên sang `vertex_ai -> gemini -> omnigate`, đặt ngưỡng chờ ứng viên `120 giây`, giới hạn `4.096` token và tắt lặp thừa trên nhánh dự phòng (Hình 3.26) |
| `BF-19-03` (22/11) | Nhãn bước `01 / Nguồn & Tài liệu` và `03 / Báo cáo & Xuất file` tách dấu (`Nguồ n`, `Xuấ t`) trên Chrome | Quy tắc chữ số bước `.step-number` gán cứng họ phông `Georgia` thiếu hỗ trợ tổ hợp dấu đầy đủ | Thêm bài test kiểm tra CSS và chuyển sang họ phông `Noto Serif` thống nhất; hiển thị sạch dấu tiếng Việt (Hình 3.17) |
:::

## Kết quả Rubric 6 tiêu chí, chấm Ragas trực tiếp và bộ chuẩn 31 câu hỏi

Trong phiên kiểm thử trực tiếp ngày 22/11/2026, độ tin cậy khi người dùng phổ thông đặt câu hỏi bằng văn nói không kèm số hiệu luật được đánh giá trên năm kịch bản (`U01`–`U05`) theo bộ Rubric sáu tiêu chí. Bộ tiêu chí gồm: `C1` đúng trọng tâm kết luận, `C2` dẫn đúng điều, khoản từ kho hoặc `.gov.vn`, `C3` trích dẫn khớp nguyên văn nguồn, `C4` nêu rõ điều kiện hoặc ngoại lệ, `C5` từ chối an toàn không suy diễn và `C6` hiển thị sạch không lỗi tiếng Việt hay LaTeX. Kết quả chi tiết tại Bảng 3.8 ghi nhận **5/5 kịch bản đạt 6/6 tiêu chí**, nối tiếp kết quả `5/5` ở năm kịch bản quy phạm chuẩn (`L01`, `B02` hồi phục `HTTP 200`, `T03`, `P01 -> F02`, `O02`) của đợt đo ngày 19/11/2026.

:::table
caption: Bảng 3.8. Kết quả chấm Rubric sáu tiêu chí trên 5 kịch bản hỏi đáp đời thường ngày 22/11/2026
col_widths_ratio: [0.08, 0.25, 0.15, 0.12, 0.40]
| Mã | Tình huống khẩu ngữ kiểm chứng | Thời gian / Nguồn | Điểm Rubric | Căn cứ dẫn chiếu & Đánh giá chi tiết |
|---|---|---|---|---|
| `U01` | Thực tập gần 2 tháng không ký giấy tờ, không trả trợ cấp có đòi được không | `27,11s` / `11` nguồn | Đạt (`6/6`) | Điều 13, Điều 61 BLLĐ 2019; Điều 119, 469 BLDS 2015; Điều 13, 43 NĐ 28/2020/NĐ-CP; phân tích đủ trường hợp học nghề thuần túy và tham gia lao động (Hình 3.3) |
| `U02` | Cho bạn mượn mấy chục triệu chỉ chuyển khoản và nhắn Zalo có kiện được không | `12,31s` / `10` nguồn | Đạt (`6/6`) | Đúng chứng cứ điện tử tại Điều 94, 95, 97, 192 BLTTDS 2015; lưu ý ngữ nghĩa chữ *"mượn"* kéo Điều 499 (mượn tài sản) thay cho Điều 463–469 BLDS 2015 (vay tài sản) (Hình 3.6) |
| `U03` | Nghỉ việc ngang không báo trước bị giữ lương tháng cuối và không trả sổ BHXH | `11,73s` / `11` nguồn | Đạt (`6/6`) | Ánh xạ đúng *"nghỉ việc ngang"*; dẫn Điều 35, 36, 40, 41 BLLĐ 2019, Điều 12, 17 NĐ 12/2022/NĐ-CP; tách rõ nghĩa vụ trả lương ngày công thực tế và trả sổ BHXH (Hình 3.7) |
| `U04` | Thuê phòng trọ mới ở nửa tháng muốn dọn đi có mất tiền cọc không | `11,50s` / `6` nguồn | Đạt (`6/6`) | Ánh xạ *"phòng trọ"* và *"tiền cọc"*; dẫn Điều 328, 472 BLDS 2015 và NĐ 100/2024/NĐ-CP nêu rõ điều kiện mất cọc hay thỏa thuận hoàn cọc (Hình 3.8) |
| `U05` | Câu chào kèm hỏi khả năng hỗ trợ (*"chào bạn, bạn làm được gì vậy?"*) | `12,29s` *(kèm thao tác trang)* / `0` nguồn | Đạt (`6/6`) | Bộ tiền lọc sau bản sửa **BF-19-01** chặn tức thì trước đường ống RAG, trả lời đúng vai trò trợ lý, không gọi LLM và không trích nhầm điều luật (Hình 3.9) |
:::

Song song với 5 tình huống người dùng cuối, hệ thống thực hiện một lượt chạy thử nghiệm và chấm điểm Ragas trực tiếp ngay trên trang quản trị `/admin/evaluations` với câu hỏi thử nghiệm *Sinh viên đi thực tập không ký hợp đồng lao động có bắt buộc được trả lương hoặc trợ cấp theo Bộ luật Lao động 2019 không?* [@vn-blld-2019]. Yêu cầu đạt `HTTP 200`, truy hồi `16` đoạn văn bản thuộc Điều 13, Điều 61 Bộ luật Lao động 2019 và Điều 14 Nghị định 12/2022/NĐ-CP, đồng thời hoàn tất đủ **5 chỉ số Ragas qua mô hình vertex_ai (gemini-3.5-flash)** (Bảng 3.9).

:::table
caption: Bảng 3.9. Kết quả chạy thử nghiệm câu hỏi trực tiếp và chấm năm chỉ số Ragas ngày 22/11/2026
col_widths_ratio: [0.24, 0.14, 0.62]
| Chỉ số Ragas trực tiếp | Giá trị đo | Phân tích ý nghĩa trên tập 16 đoạn nguồn |
|---|---|---|
| `answer_accuracy` (Độ chính xác mẫu) | `1,0000` | Kết luận pháp lý khớp hoàn toàn với đáp án tham chiếu chuẩn |
| `context_recall` (Độ đầy đủ nguồn) | `1,0000` | Tập 16 đoạn truy xuất chứa trọn vẹn toàn bộ căn cứ bắt buộc |
| `answer_relevance` (Đúng trọng tâm) | `0,8826` | Câu trả lời bám sát trực diện câu hỏi về điều kiện trả lương hay trợ cấp thực tập |
| `faithfulness` (Bám sát nguồn luật) | `0,6250` | Suy giảm do mô hình bổ sung lời khuyên thu thập chứng cứ và quy trình thực hành rộng hơn câu chữ thuần trong 16 đoạn nguồn |
| `context_precision` (Tập trung nguồn) | `0,4769` | Mở rộng toàn điều luật lấy về `16` đoạn nên xen nhiều khoản phụ không trực tiếp phục vụ câu hỏi, làm giảm độ cô đọng khi xếp hạng |
:::

Hai con số đối nghịch trên Bảng 3.9 chỉ ra rõ một điểm cần tiếp tục tối ưu: trong khi độ đầy đủ nguồn (`1,0000`) và độ chính xác kết luận (`1,0000`) đạt mức tối đa, việc nạp tới `16` đoạn luật vừa kéo thời gian chấm Ragas lên ngưỡng `52–95` giây vừa kéo tụt độ tập trung ngữ cảnh xuống `0,4769`. Qua quan sát ảnh `Hình 3.26`, vùng hiển thị câu trả lời xem trước ở trang quản trị đang in văn bản thuần nên còn để lộ ký hiệu dấu sao đôi chưa chuyển thành chữ in đậm HTML như cửa sổ hỏi đáp chính. Lỗi hiển thị nhỏ này không ảnh hưởng đến kết quả Ragas và được đưa vào danh sách chỉnh sửa giao diện cho đợt cập nhật tiếp theo.

Trên diện rộng toàn kho, quá trình cải tiến từ giai đoạn trước nâng cấp (15/11) qua mức chuẩn ban đầu (17/11) đến đợt đánh giá 31 câu hỏi chuẩn (18/11) và các lượt kiểm thử giao diện trực tiếp (19/11 và 22/11) được tổng hợp ở Bảng 3.10 (bảng tổng hợp thông số cấu hình và nhật ký kiểm chứng hệ thống xem thêm tại Phụ lục 1).

:::table
caption: Bảng 3.10. Tổng hợp tiến trình nâng cao tỷ lệ đạt trên bộ chuẩn 31 câu hỏi và kiểm thử trực tiếp
col_widths_ratio: [0.24, 0.34, 0.42]
| Đợt đánh giá | Phạm vi và môi trường thực thi | Kết quả ghi nhận |
|---|---|---|
| 15/11/2026 | `31` câu chuẩn chạy cục bộ trước khi nâng cấp kiến trúc | `28` câu hoàn tất: chỉ `2` đạt và `26` không đạt (`3` câu chưa chạy) |
| 16/11/2026 | Sau khi bổ sung lọc văn bản hết hiệu lực và cơ chế cứu văn bản gốc | Tăng lên `12` đạt và `19` không đạt trên 31 câu (vòng thử nghiệm đạt 15/31) |
| 17/11/2026 (Mốc ban đầu) | `31` câu chạy sau khi nâng ngưỡng chờ kiểm duyệt lên `75 giây` | `13` đạt và `18` không đạt (`41,9%`); hết lỗi 503 kiểm duyệt nhưng còn lỗi rò LaTeX |
| 18/11/2026 (Sau nâng cấp) | Toàn bộ `31` câu trên kiến trúc mới và kho 6.541 VB | `30/31` đạt (`96,8%`); duy nhất câu `B02` gián đoạn tạm thời; trung vị TTFT `13,66s`, tổng `36,00s` |
| 19/11/2026 (Kiểm thử trực tiếp 1) | `5` kịch bản quy phạm chuẩn (`L01`, `B02`, `T03`, `P01->F02`, `O02`) sau `BF-01..06` | `5/5` kịch bản đạt `6/6` tiêu chí; hồi phục hoàn toàn ca `B02` đạt `HTTP 200` trong `17,365s` |
| 22/11/2026 (Kiểm thử trực tiếp 2) | `5` kịch bản đời thường (`U01`–`U05`) + chấm Ragas trực tiếp 5 chỉ số và `30` ảnh kiểm thử trong manifest | `5/5` đạt `6/6` sau `BF-19-01`; `mongo_delta = 0`; Ragas trực tiếp đạt `answer_accuracy = 1,0000` |
:::

Hình 3.27 đối chiếu bước nhảy từ `13/31` câu đạt (ngày 17/11/2026) lên `30/31` câu đạt (ngày 18/11/2026) theo toàn bộ `11` lĩnh vực pháp luật. Các lĩnh vực từng chưa giải quyết được câu nào như Thực tập (`0/3` lên `3/3`), Đất đai và công chứng (`0/3` lên `3/3`) và Giao thông (`0/2` lên `2/2`) đều đạt `100%`. Hình 3.28 tiếp tục biểu diễn phân bố thời gian chờ tới token đầu tiên (TTFT) so với tổng thời gian phản hồi trên toàn bộ `31` câu hỏi ngày 18/11/2026, với hai giá trị trung vị lần lượt là `13,66 giây` và `36,00 giây`.

:::figure
kind: diagram
file: ch3-01-so-sanh-31-cau-theo-mien.png
caption: "Hình 3.27. So sánh số câu hỏi đạt giữa mốc ban đầu (17/11/2026) và hệ thống sau nâng cấp (18/11/2026) theo 11 nhóm lĩnh vực trên tập chuẩn 31 câu"
:::

:::figure
kind: diagram
file: ch3-02-phan-bo-do-tre-31-cau.png
caption: "Hình 3.28. Phân bố thời gian chờ tới token đầu (TTFT) và tổng thời gian phản hồi trên bộ chuẩn 31 câu hỏi ngày 18/11/2026"
:::

## Số đo đánh giá trên bộ chuẩn Golden-50 và khung Ragas

Khác với tập 31 câu hỏi tình huống đầu cuối, bộ chuẩn **Golden-50** đo lường sự cân bằng giữa tốc độ truy hồi, độ phủ theo từng cấp (văn bản, điều, khoản), độ phủ đa chặng và bốn chỉ tiêu Ragas (`ragas-0.4.3`, hội đồng giám khảo chạy tách riêng trên các câu trả lời đã lưu để không ghi xuống cơ sở dữ liệu sản xuất). Bảng 3.11 tổng hợp số liệu ngày 18/11/2026 đối chiếu với đợt đo nền ngày 03/11/2026, minh họa trực quan trên Hình 3.29.

:::table
caption: Bảng 3.11. Số đo đối chiếu giữa mốc ban đầu (03/11/2026) và hệ thống sau nâng cấp (18/11/2026) trên bộ chuẩn Golden-50 và Ragas
col_widths_ratio: [0.34, 0.16, 0.16, 0.34]
| Chỉ số đánh giá | Mốc ban đầu (03/11/2026) | Sau nâng cấp (18/11/2026) | Phân tích nguyên nhân biến thiên |
|---|---|---|---|
| Tỷ lệ sinh hoàn tất (`STOP`) & An toàn đầu ra | `49/50`; `50/50` | `50/50`; `50/50` | Hệ thống mới hoàn tất toàn bộ `50/50` ca |
| `Document Recall@24` | `1,0000` | `1,0000` | Giữ nguyên `53/53` tài liệu vàng trong nhóm 24 tài liệu đầu |
| `Document Recall@3` | `1,0000` | `0,9250` | Đạt `49/53` (`-0,0750`), sụt nhẹ ở ngưỡng top 3 tài liệu |
| `Article Recall@3` | `0,9815` | `0,9259` | Đạt `28/30` (`-0,0556`) ở mức 3 điều đứng đầu |
| `Clause Recall@3` | `0,9231` | `0,6154` | Đạt `9/14` (`-0,3077`); giảm rõ khi đóng gói gộp nhiều khoản vào cùng đoạn 320 từ |
| `Multi-hop coverage` | `0,9500` | `0,8000` | Đạt `32/40` (`-0,1500`) trên nhóm câu hỏi cần nhiều văn bản cùng lúc |
| Độ trùng từ vựng `token_f1` (thứ cấp) | `0,2323` | `0,2356` | Tăng nhẹ `+0,0033` |
| `citation_precision` | `0,9679` | `0,8560` | Giảm do câu trả lời sau nâng cấp hay viện dẫn thêm văn bản liên quan từ bước cứu và mở rộng |
| `mixed_claim_refusal` (càng thấp càng tốt) | `0,0000` | `0,0400` | Phát sinh ở `2/50` câu do vừa nêu phần thiếu dữ liệu vừa gợi ý điều luật liên quan |
| Ragas `answer_accuracy` (50/50) | `0,9000` | `0,8900` | Giữ mức tương đương cao (`-0,0100`) |
| Ragas `context_recall` (50/50) | `0,9490` | `0,9333` | Giữ ở mức cao trên `0,93` (`-0,0157`) |
| Ragas `context_precision` | `0,8708` | `0,8486` | `49/50` câu có số liệu (`case_015` tạm bỏ qua do lỗi giới hạn `8.000` TPM trên Groq, không làm tròn mẫu số) |
| Ragas `faithfulness` (50/50) | `0,8333` | `0,7115` | Giảm rõ `-0,1218` khi hệ thống ưu tiên trả lời nhanh và gom rộng ngữ cảnh |
| Độ trễ trung vị `P50` và `P95` (`t_total`) | `56,95s` và `62,65s` | `8,96s` và `44,82s` | Độ trễ trung vị `P50` giảm mạnh **6,35 lần** nhờ bỏ tái xếp hạng cross-encoder từ xa |
:::

:::figure
kind: diagram
file: ch3-03-golden50-va-ragas-tradeoff.png
caption: "Hình 3.29. Đối chiếu chỉ số truy hồi, Ragas và sự đánh đổi độ trễ trên tập chuẩn Golden-50 ngày 18/11/2026 giữa mốc ban đầu và hệ thống sau nâng cấp"
:::

Phân tích từ Bảng 3.11 và Hình 3.29 cho thấy việc thay chuỗi tái xếp hạng nặng ở mốc ban đầu bằng truy hồi lai kết hợp đóng gói nhiều khoản cùng điều giúp **tốc độ phản hồi trung vị nhanh gấp 6,35 lần** (`8,96s` so với `56,95s`), đồng thời đưa tỷ lệ giải đúng trên bộ 31 câu từ `41,9%` lên `96,8%`. Điểm đánh đổi đi kèm là hạng đầu mức khoản (`Clause Recall@3`) giảm từ `0,9231` xuống `0,6154` và độ bám sát ngữ cảnh (`faithfulness`) giảm từ `0,8333` xuống `0,7115` (cùng xu hướng với mức `0,6250` khi chấm trực tiếp trên 16 đoạn ngày 22/11). Đây là thước đo trực tiếp để tinh chỉnh thu gọn ngữ cảnh ở chặng kế tiếp.

## Kiểm tra phân quyền bảo mật trên Supabase PostgreSQL

Trong đợt kiểm toán bảo mật cơ sở dữ liệu ngày 19/11/2026, hệ thống phát hiện cấu hình phân quyền mặc định trên lược đồ công khai của Supabase cấp dư quyền ghi xóa và gọi thủ tục cho các vai trò công khai (`anon`, `authenticated`). Bảng 3.12 ghi nhận trạng thái trước và sau bản vá di trú quyền cùng hai khuyến nghị bảo mật còn mở.

:::table
caption: Bảng 3.12. Trạng thái phân quyền Supabase PostgreSQL trước và sau bản di trú ngày 19/11/2026
col_widths_ratio: [0.24, 0.24, 0.26, 0.26]
| Đối tượng trong schema `public` | Quyền trước ngày 19/11/2026 | Trạng thái sau ngày 19/11/2026 | Đánh giá mức độ bảo mật |
|---|---|---|---|
| Bốn bảng toàn văn: `legal_documents`, `legal_body_runs`, `legal_body_passages`, `legal_body_active` | Hai vai trò `anon` và `authenticated` có đầy đủ `DELETE`, `INSERT`, `REFERENCES`, `SELECT`, `TRIGGER`, `TRUNCATE`, `UPDATE` | Đã thu hồi toàn bộ quyền ghi/xóa/truncate; `anon` và `authenticated` chỉ còn quyền `SELECT` (chỉ đọc) | Đã khắc phục (19/11/2026): Triệt tiêu rủi ro gọi lệnh `TRUNCATE` vốn không bị chính sách RLS ngăn chặn |
| Hàm thủ tục `publish_legal_body(batch uuid)` | `anon` và `authenticated` có quyền gọi `EXECUTE` qua cổng REST RPC | Đã thu hồi toàn bộ quyền `EXECUTE` khỏi `anon` và `authenticated`; chỉ giữ quyền cho `service_role` | Đã khắc phục (19/11/2026): Khớp chặt cơ chế xuất bản bằng khóa dịch vụ phía máy chủ |
| Hàm chuẩn hóa `vietlex_normalize_phrase(value text)` | `anon` và `authenticated` có quyền `EXECUTE`; hàm khai báo `SECURITY DEFINER` | Chưa thay đổi; vẫn tồn tại cảnh báo từ bộ cố vấn bảo mật Supabase (`WARN 0028`, `0029`) | Còn mở: Cần rà soát chuyển sang `SECURITY INVOKER` hoặc thu hồi `EXECUTE` công khai |
| Quyền mặc định cho bảng mới (`ALTER DEFAULT PRIVILEGES`) | Bảng tạo mới sau này có thể tự động kế thừa quyền ghi cho `anon` / `authenticated` | Chưa thay đổi quy tắc mặc định ở cấp vai trò sở hữu lược đồ | Còn mở: Cần bổ sung khóa quyền mặc định trước khi tạo thêm bảng mới |
:::

## Đánh giá tổng hợp và các hạn chế còn tồn tại

Tổng hợp bằng chứng thực nghiệm đa trục cho thấy hệ thống **VietLex** đã hoàn thành toàn bộ mục tiêu kỹ thuật của đồ án. Cụ thể, bộ kiểm thử ngoại tuyến đạt `2.614/2.614` bài (`2.578` kiểm thử máy chủ và `36` kiểm thử giao diện, `0` lỗi), `30` ảnh chụp màn hình trong manifest (`26` ảnh minh họa Chương 3) kiểm chứng trên Chrome giữ `mongo_delta = 0` trên `851` tài liệu thuộc `10` collection, và `5/5` kịch bản đời thường `U01`–`U05` đạt `6/6` tiêu chí Rubric sau bản sửa `BF-19-01`. Bên cạnh đó, lượt chấm Ragas trực tiếp qua `vertex_ai` đạt `answer_accuracy = 1,0000` và `context_recall = 1,0000`, tập 31 câu chuẩn đạt `30/31` ngày 18/11 kèm ca `B02` hồi phục ngày 19/11, độ trễ tập Golden-50 giảm `6,35` lần, cùng lượt kiểm toán phân quyền Supabase hoàn tất. Tuy vậy, hệ thống vẫn còn sáu hạn chế cần tiếp tục khắc phục:

1. **Giới hạn độ phủ kho đám mây**: Kho `6.541` văn bản cột trụ hiện chiếm `1,26%` trên tổng `518.255` hồ sơ lịch sử; tuy bao phủ đầy đủ Hiến pháp, Bộ luật, Luật, Nghị định và Nghị quyết trọng điểm, hệ thống vẫn phải dựa vào bổ trợ web `.gov.vn` khi gặp thông tư chuyên ngành cũ hoặc văn bản vừa ban hành chưa nạp.
2. **Đánh đổi giữa ngữ cảnh rộng với độ tập trung (context_precision) và bám sát (faithfulness)**: Cả trên Golden-50 ngày 18/11 (`faithfulness = 0,7115`) lẫn phép thử Ragas trực tiếp trên 16 đoạn ngày 22/11 (`faithfulness = 0,6250`, `context_precision = 0,4769`, thời gian chấm `52–95` giây), việc đưa nguyên khối nhiều điều, khoản rộng làm giảm độ cô đọng khi chấm điểm từng đoạn và kéo dài thời gian đánh giá.
3. **Giới hạn ánh xạ cụm từ dân gian đa nghĩa**: Trong kịch bản `U02`, cụm nói miệng *"cho bạn mượn tiền"* kéo hệ thống ưu tiên trích Điều 499 BLDS 2015 về mượn tài sản trước khi xét nhóm vay tiền có hoàn trả (Điều 463–469), cần bổ sung quy tắc phân biệt ngữ cảnh tài sản bằng tiền.
4. **Sáu ca kiểm thử tự động trực tuyến vẫn ở trạng thái chưa chạy (NOT RUN) và một lỗi hiển thị nhỏ ở ô xem trước**: Sáu kịch bản tốn phí trong bộ test tự động tiếp tục giữ `NOT RUN` để bảo vệ ngân sách, được bù trừ bằng kiểm thử trình duyệt thật ngày 22/11; đồng thời khung xem trước đáp án tại trang chấm Ragas quản trị vẫn hiển thị ký hiệu dấu sao đôi dạng văn bản thuần thay vì chữ đậm HTML.
5. **Giới hạn nhận dạng bản quét hồ sơ (OCR) và quyền lấy mẫu BSON**: Worker bóc tách tài liệu hồ sơ (`256 MiB / 15s`) chưa hỗ trợ nhận dạng ký tự quang học (OCR) cho tệp PDF quét dạng ảnh; đồng thời kiểu trường BSON chi tiết trên môi trường sản xuất giữ trạng thái `NOT CAPTURED` theo chính sách bảo vệ dữ liệu người dùng.
6. **Tồn tại bảo mật Supabase mức cảnh báo**: Hàm `vietlex_normalize_phrase` (`SECURITY DEFINER`) và quy tắc mặc định `ALTER DEFAULT PRIVILEGES` cho bảng tạo mới vẫn cần khóa dứt điểm trước khi mở rộng triển khai diện rộng.

[^fn8]: Kiểm thử ngoại tuyến sử dụng bộ chặn kết nối mạng cục bộ (socket guard) để xác minh logic ở chi phí dịch vụ trả phí bằng 0; trái lại, kiểm thử trình duyệt thật chạy máy chủ đầy đủ và tự động xóa sạch dữ liệu phát sinh sau mỗi đợt thử nhằm bảo đảm độ lệch cơ sở dữ liệu sản xuất bằng không (mongo_delta = 0).
