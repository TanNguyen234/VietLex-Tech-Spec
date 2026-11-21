---
role: chapter
chapter_number: 3
numbered: true
title: "CHƯƠNG 3: CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ"
---
# CHƯƠNG 3: CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ

## Môi trường cài đặt và cấu hình thử nghiệm

Toàn bộ các phép thử tự động ngoại tuyến, kiểm thử giao diện trực tiếp trên trình duyệt hiển thị và các đợt đo lường chuẩn được thực thi trên cùng phiên bản mã nguồn nhánh nâng cấp full-stack V4 (mã commit gốc `431003ace17e15c7b7bf3443b1d78c261840dc2b` kèm 9 bài kiểm thử hồi quy TDD bổ sung ngày 19/11/2026). Bảng 3.1 liệt kê cấu hình phần cứng, phần mềm và kho dữ liệu sử dụng trong quá trình thử nghiệm.

:::table
caption: Bảng 3.1. Môi trường cài đặt và cấu hình thử nghiệm VietLex V4
col_widths_ratio: [0.30, 0.70]
| Thành phần | Phiên bản và cấu hình thực tế |
|---|---|
| Hệ điều hành | Windows 10 Pro 10.0.19045 (kiến trúc x64) |
| Nền tảng thực thi Python | Python 3.12.4 chạy khung kiểm thử đơn vị bất đồng bộ |
| Trình duyệt kiểm thử trực tiếp | Google Chrome 157.0.8103.79 chế độ hiển thị trực quan ở ba khung nhìn: `1920 x 1080`, `1366 x 768` và `390 x 844` |
| Kho văn bản cục bộ | Kho SQLite chuẩn hóa nén Zstd dung lượng `3,31 GB` (`518.255` văn bản) và chỉ mục toàn văn cục bộ (`4.989` văn bản; `102.622` đoạn) |
| Kho dữ liệu đám mây | Supabase PostgreSQL (4 bảng `public`, `6.541` văn bản); Qdrant Cloud (4 collection, `233.589` điểm tổng cụm); MongoDB Atlas `Legal-RAG` (10 collection tổng cụm, gồm 9 collection nghiệp vụ) |
| Chế độ máy chủ thử nghiệm | Đợt 1 (Khách và 5 kịch bản hỏi đáp): chế độ không trạng thái cục bộ trên cổng `8100`; Đợt 2 (Tra cứu, User và Admin): kết nối trực tiếp MongoDB Atlas `Legal-RAG` |
| Mức độ hoàn thiện kiểm thử | Nhánh full-stack V4 với đầy đủ bộ sửa lỗi BF-01 đến BF-06 ngày 19/11/2026 |
:::

## Kết quả kiểm thử tự động ngoại tuyến

Nhằm bảo đảm mọi thay đổi sửa lỗi giao diện và đường ống không gây hồi quy ngược, hệ thống áp dụng bộ kiểm thử tự động ngoại tuyến với lớp bảo vệ chặn toàn bộ kết nối mạng ngoài (socket guard) để xác minh logic ở chi phí dịch vụ trả phí bằng không. Bảng 3.2 đối chiếu kết quả trước và sau khi bổ sung 9 bài kiểm thử hồi quy cho các lỗi phát hiện ngày 19/11/2026.

:::table
caption: Bảng 3.2. Kết quả bộ kiểm thử tự động ngoại tuyến trước và sau khi sửa lỗi TDD
col_widths_ratio: [0.42, 0.29, 0.29]
| Chỉ số kiểm thử | Lượt baseline (18/11/2026) | Lượt sau sửa lỗi TDD (19/11/2026) |
|---|---|---|
| Tổng số bài kiểm thử thu thập được | `2.553` | `2.562` |
| Số bài kiểm thử ngoại tuyến được chọn | `2.547` | `2.556` |
| Số bài kiểm thử đạt (passed) | `2.547` | `2.556` |
| Số bài thất bại / lỗi thiết lập (failed / errors) | `0 / 0` | `0 / 0` |
| Số bài bỏ qua có điều kiện (skipped) | `0` | `0` |
| Số bài live tách riêng (deselected) | `6` | `6` |
| Tổng thời gian thực thi | `438,73` giây | `357,54` giây |
| Mã thoát tiến trình (exit code) | `0` | `0` |
| Số lượt gọi API nhà cung cấp trả phí | `0` (bị chặn bởi socket guard) | `0` (bị chặn bởi socket guard) |
:::

Sáu kịch bản kiểm thử tự động gắn nhãn trực tuyến (`live`) được tách riêng ở trạng thái `NOT RUN` trong lượt chạy ngoại tuyến để tránh gọi API ngoài ý muốn khi kiểm tra nhanh. Bảng 3.3 trình bày rõ lý do và phạm vi bù trừ tương đương cho từng kịch bản.

:::table
caption: Bảng 3.3. Phân loại sáu kịch bản kiểm thử tự động mang nhãn trực tuyến (live)
col_widths_ratio: [0.30, 0.22, 0.20, 0.28]
| Kịch bản kiểm thử trực tuyến | Điều kiện kích hoạt | Chi phí ước tính | Trạng thái và đối chiếu tương đương |
|---|---|---|---|
| Kiểm tra sinh văn bản và tạo vector nhúng Vertex AI | Chạy trực tuyến có cờ kích hoạt Vertex AI | 2 lượt gọi (1 LLM + 1 Embedding) | `NOT RUN` (đã xác minh tương đương qua kiểm thử trực tiếp Đợt 1) |
| Kiểm tra tái xếp hạng trên Qdrant kết hợp Pinecone | Chạy trực tuyến có cờ kích hoạt Reranker | 2 lượt rerank | `NOT RUN` (thuộc nhánh dự phòng kế thừa) |
| Kiểm tra luồng RAG đầy đủ kèm ghi nhận usage | Chạy trực tuyến gắn cờ live | 2–6 lượt Embedding + LLM | `NOT RUN` (đã xác minh trên 5 kịch bản hỏi đáp thực tế Đợt 1) |
| Kiểm tra tổng hợp báo cáo trên nguồn mẫu | Chạy trực tuyến gắn cờ live | Không giới hạn cứng LLM/Tavily | `NOT RUN` (giữ trần ngân sách dịch vụ trả phí) |
| Kiểm tra sự tồn tại bộ trọng số Qwen LoRA cục bộ | Tiền kiểm trọng số cục bộ | `0` chi phí ngoài | `NOT RUN` (thử nghiệm mô hình cục bộ ngoài phạm vi web V4) |
| Đánh giá điểm tương đồng bộ nhúng Qwen LoRA | Chạy CPU cục bộ | `0` chi phí ngoài | `NOT RUN` (thử nghiệm mô hình cục bộ ngoài phạm vi web V4) |
:::

## Kiểm thử chức năng, phân quyền theo vai trò và giao diện trực tiếp

Phiên kiểm thử giao diện trực tiếp ngày 19/11/2026 được thực thi trên trình duyệt Google Chrome hiển thị theo đúng luồng thao tác nhấp chuột của người dùng thật xuyên suốt ba vai trò: Khách ẩn danh, Người dùng đã đăng nhập (`user`) và Quản trị viên (`admin`).

### Tổng hợp độ phủ chức năng và phân quyền RBAC

Bảng 3.4 tổng hợp độ phủ kiểm thử đơn vị và kết quả kiểm thử trình duyệt trực tiếp qua tám nhóm chức năng chính (bao phủ 135 dòng kiểm soát chức năng của hệ thống, 87 dòng gắn ánh xạ kiểm thử đơn vị trực tiếp và 100% nhóm màn hình chính đều đạt HTTP 200 hợp lệ).

:::table
caption: Bảng 3.4. Tổng hợp kiểm thử chức năng theo tám nhóm nghiệp vụ và vai trò ngày 19/11/2026
col_widths_ratio: [0.22, 0.14, 0.14, 0.50]
| Nhóm chức năng | Tổng dòng kiểm tra | Có ánh xạ unit test | Kết quả kiểm thử trực tiếp (19/11/2026) |
|---|---|---|---|
| Hỏi đáp, phiên, quản trị và phản hồi | `35` | `24` | ĐẠT: Trang chủ và luồng hỏi đáp NDJSON hoàn tất `6/6` lượt HTTP 200, mở ngăn bằng chứng, tạo phiên mới và toàn bộ `10/10` trang quản trị đạt HTTP 200 |
| Kho văn bản, xếp hạng và định tuyến | `8` | `8` | ĐẠT: Kiểm tra sẵn sàng `vertex-qdrant-v3`, trang `6` nhà cung cấp AI và hàng đợi corpus (HTTP 200 sau khi sửa BF-05) |
| Tra cứu và trang công khai | `9` | `7` | ĐẠT: Tra cứu siêu dữ liệu và toàn văn cụm từ, trình đọc 3 cột (`262` mục lục điều khoản), Quyền riêng tư và Điều khoản sử dụng đạt HTTP 200 |
| Hiệu lực pháp luật | `10` | `7` | ĐẠT: Tra cứu sự kiện hiệu lực `45/2019/QH14` và trang Sổ đăng ký dùng chung đạt HTTP 200; các thao tác ghi dữ liệu hiệu lực giữ nguyên không kích hoạt |
| Tìm kiếm web chính thức | `5` | `4` | ĐẠT: Bổ trợ Tavily hai tầng hoạt động ổn định trong hỏi đáp thực tế (kịch bản T03); tác vụ chạy web nền trong hồ sơ kiểm chứng bằng unit test |
| Hồ sơ nghiên cứu luật sư | `41` | `22` | ĐẠT: Tạo mới hồ sơ, ghim điều khoản từ trình đọc, mở danh sách bằng chứng và công cụ nghiên cứu, xóa gọn hồ sơ QA khi kết thúc |
| Tài khoản và cài đặt | `20` | `11` | ĐẠT: Đăng ký, đăng nhập có bảo vệ CSRF, khôi phục mật khẩu, trang Cài đặt và đăng xuất; giữ cờ tắt gửi email thật khi kiểm thử |
| Quản trị hệ thống và đánh giá | `7` | `4` | ĐẠT: Evaluation Lab công khai và đủ các trang Đánh giá chất lượng, Thống kê Usage, Hệ thống, Feedback, Nhật ký kiểm toán, Requests và Tài khoản |
| Tổng cộng toàn hệ thống | `135` | `87` | Đạt `27/27` màn hình thực tế, `6/6` lượt hỏi đáp, `10/10` tuyến quản trị và `9/9` phép thử RBAC; `mongo_delta = 0` |
:::

Bảng 3.5 chi tiết hóa kết quả kiểm thử phân quyền (RBAC), kiểm tra tính đáp ứng đa kích thước khung nhìn (`Responsive`) và kiểm tra bảo toàn dữ liệu nguyên trạng trên toàn bộ 10 collection của MongoDB Atlas `Legal-RAG`.

:::table
caption: Bảng 3.5. Kết quả kiểm thử phân quyền RBAC, giao diện đáp ứng và bảo toàn dữ liệu MongoDB Atlas
col_widths_ratio: [0.22, 0.28, 0.24, 0.26]
| Vai trò / Hạng mục | Tuyến hoặc phạm vi kiểm tra | Kết quả đo thực tế | Nhận xét đánh giá |
|---|---|---|---|
| Khách chưa đăng nhập | Trang Cài đặt tài khoản | `HTTP 401 Unauthorized` | ĐẠT — Chặn truy cập khu vực thiết lập tài khoản khi chưa đăng nhập |
| Khách chưa đăng nhập | Năm tuyến quản trị trọng yếu (Tổng quan, Nhà cung cấp, Audit, Requests, Tài khoản) | `HTTP 401 Unauthorized` (cả 5 tuyến) | ĐẠT — Cô lập hoàn toàn khu vực quản trị khỏi khách ẩn danh |
| Khách chưa đăng nhập | Danh sách Hồ sơ nghiên cứu | `HTTP 200 OK` (chỉ danh sách rỗng theo `client_id` riêng) | ĐẠT — Cô lập theo cặp `(client_id, user_id)`, không lộ hồ sơ tài khoản khác |
| Người dùng thường (`user`) | Các tuyến Quản trị hệ thống | `HTTP 403 Forbidden` (cả 3 tuyến thử nghiệm) | ĐẠT — Ngăn chặn leo thang đặc quyền từ `user` lên `admin` |
| Tính đáp ứng (`Responsive`) | Khung nhìn `1366 x 768` và `390 x 844` | `overflowX = false` ở cấp tài liệu (`scrollWidth == clientWidth`) | ĐẠT — Không vỡ bố cục; bảng tài khoản tự cuộn ngang gọn trong khung bảng |
| Bảo toàn dữ liệu MongoDB Atlas | Toàn bộ `10` collection (`users = 7`, `auth_sessions = 118`, `chat_sessions = 273`, `evaluation_logs = 321`, `research_workspaces = 5`, `raw_legal_documents = 93`, `demo_usage = 19`, `admin_audit_logs = 10`, `account_tokens = 0` cùng `0` bản ghi ở collection kế thừa thứ 10) | Độ lệch sau khi dọn sạch tài khoản/hồ sơ QA tạm: `mongo_delta = 0` trên `10/10` collection | ĐẠT — Khối dọn dẹp hoạt động chuẩn xác, không để lại dữ liệu rác sau kiểm thử |
:::

### Ảnh chụp màn hình thực tế khu vực công khai, hỏi đáp và tra cứu (15 ảnh)

Khu vực công khai và tra cứu được kiểm chứng trực tiếp qua 15 màn hình (Hình 3.1 đến Hình 3.15), phản ánh đầy đủ giao diện khởi tạo, tiến trình phát luồng NDJSON theo thời gian thực, 5 kịch bản hỏi đáp trọng tâm (6 lượt hỏi đáp), hai chế độ tìm kiếm văn bản, trình đọc ba cột, tra cứu sự kiện hiệu lực, phòng Evaluation Lab và hai trang thông tin pháp lý.

:::figure
kind: screen
file: cap_01_home.png
caption: "Hình 3.1. Ảnh màn hình trang chủ hỏi đáp pháp luật"
:::

Trên Hình 3.1, thanh thông báo hệ thống ở đầu khung làm việc giữ chiều cao gọn gàng sau khi xử lý xong lỗi khoảng trống đứng (BF-04), thanh bên trái hiển thị rõ danh sách phiên hội thoại và bốn ô gợi ý câu hỏi thực tế phân bố cân đối trên màn hình `1920 x 1080`. Khi gửi câu hỏi, Hình 3.2 ghi nhận khung tiến trình xử lý luồng NDJSON cập nhật từng chặng từ kiểm duyệt đầu vào, truy hồi lai V3, mở rộng Điều tới sinh câu trả lời.

:::figure
kind: screen
file: cap_02_chat_stream_progress.png
caption: "Hình 3.2. Ảnh màn hình tiến trình xử lý luồng NDJSON khi gửi câu hỏi"
:::

:::figure
kind: screen
file: cap_03_chat_l01_answer.png
caption: "Hình 3.3. Ảnh màn hình kết quả hỏi đáp kịch bản L01 về thời gian thử việc tối đa"
:::

Ở kịch bản L01 (Hình 3.3), hệ thống xác định chính xác ngưỡng thử việc tối đa 60 ngày cho chức danh cần trình độ đại học theo Khoản 2 Điều 25 Bộ luật Lao động 2019 [@vn-blld-2019], đồng thời trình bày thêm mức lương thử việc tối thiểu 85% tại Điều 26 và nghĩa vụ thông báo kết quả tại Khoản 2 Điều 27. Khi người dùng bấm nút mở nguồn bên cạnh trích dẫn, Ngăn bằng chứng pháp lý trượt ra ở cạnh phải (Hình 3.4) hiển thị đầy đủ nguyên văn Điều, trạng thái hiệu lực và dấu tiếng Việt chuẩn xác sau khi áp dụng chuẩn hóa NFC và nạp phông đậm đầy đủ (BF-02).

:::figure
kind: screen
file: cap_04_evidence_drawer.png
caption: "Hình 3.4. Ảnh màn hình ngăn bằng chứng pháp lý mở từ câu trả lời kịch bản L01"
:::

:::figure
kind: screen
file: cap_05_chat_b02.png
caption: "Hình 3.5. Ảnh màn hình kết quả hỏi đáp kịch bản B02 về rút bảo hiểm xã hội một lần"
:::

Trên Hình 3.5, kịch bản B02 — trường hợp duy nhất từng bị gián đoạn HTTP 503 ở đợt đo 18/11 — đã hoàn tất bình thường với HTTP 200 trong `17,365` giây qua 23 nút nguồn, phân biệt rõ quy định chuyển tiếp giữa người tham gia bảo hiểm xã hội trước và từ ngày `01/07/2025` theo Luật Bảo hiểm xã hội 2024. Tương tự, kịch bản T03 (Hình 3.6) huy động nguồn bổ trợ `.gov.vn` hợp lệ qua Tavily để lập bảng đầy đủ bốn vùng lương tối thiểu I–IV theo Nghị định 293/2025/NĐ-CP kèm hộp cảnh báo hiệu lực, hoàn toàn sạch lỗi ký tự toán học LaTeX sau khi sửa BF-01.

:::figure
kind: screen
file: cap_06_chat_t03.png
caption: "Hình 3.6. Ảnh màn hình kết quả hỏi đáp kịch bản T03 về mức lương tối thiểu vùng"
:::

:::figure
kind: screen
file: cap_07_chat_p01_f02.png
caption: "Hình 3.7. Ảnh màn hình hội thoại đa lượt kịch bản P01 nối tiếp F02 về khởi kiện sau hòa giải thất bại"
:::

Khả năng giữ ngữ cảnh liên hoàn qua nhiều lượt hỏi ở chế độ không trạng thái cục bộ (sau khi bổ sung bộ đệm RAM giới hạn 32 phiên x 16 lượt trong BF-03) được minh chứng qua Hình 3.7: lượt F02 hiểu đúng ngữ cảnh đòi nợ dân sự từ lượt P01 để viện dẫn đồng thời Luật Hòa giải, đối thoại tại Tòa án số 58/2020/QH14 và thời hiệu khởi kiện ba năm tại Điều 429 Bộ luật Dân sự 2015 [@vn-blds-2015]. Ở chiều kiểm soát an toàn, kịch bản O02 (Hình 3.8) từ chối dứt khoát điều luật giả định “Điều 999 Bộ luật Lao động 2019”, không gán ghép nội dung điều luật khác và hướng dẫn tra cứu lại Điều 113 có thật về nghỉ hằng năm.

:::figure
kind: screen
file: cap_08_chat_o02.png
caption: "Hình 3.8. Ảnh màn hình kết quả hỏi đáp kịch bản O02 kiểm tra chống bịa đặt điều luật không tồn tại"
:::

:::figure
kind: screen
file: cap_09_search_metadata.png
caption: "Hình 3.9. Ảnh màn hình tra cứu văn bản theo số hiệu và siêu dữ liệu"
:::

Hai hình thức tìm kiếm văn bản hoạt động chính xác trên Hình 3.9 (tra cứu siêu dữ liệu theo số hiệu `45/2019/QH14` trả về Bộ luật Lao động 2019) và Hình 3.10 (tra cứu toàn văn cụm từ `thử việc` khớp trực tiếp đoạn văn bản kèm chức năng sao chép trích dẫn). Khi mở văn bản vào trình đọc (Hình 3.11), bố cục ba cột hiển thị trọn vẹn mục lục `262` mục bên trái rộng 230 px không bị cắt chữ tiêu đề, nội dung từng Điều ở giữa và nút Ghim vào hồ sơ bên phải.

:::figure
kind: screen
file: cap_10_search_body.png
caption: "Hình 3.10. Ảnh màn hình tra cứu toàn văn theo từ khóa trong điều khoản"
:::

:::figure
kind: screen
file: cap_11_document_reader.png
caption: "Hình 3.11. Ảnh màn hình trình đọc toàn văn văn bản pháp luật ba cột"
:::

:::figure
kind: screen
file: cap_12_legal_status.png
caption: "Hình 3.12. Ảnh màn hình tra cứu sự kiện hiệu lực pháp lý theo mốc ngày"
:::

Các chức năng công khai còn lại hoạt động thông suốt trên Hình 3.12 (tra cứu sự kiện hiệu lực tại mốc `2026-11-19`), Hình 3.13 (phòng công bố Evaluation Lab hiển thị cấu hình đo, độ trễ và các chỉ số Ragas công khai), Hình 3.14 (Chính sách Quyền riêng tư) và Hình 3.15 (Điều khoản Sử dụng dịch vụ).

:::figure
kind: screen
file: cap_13_evaluation_lab.png
caption: "Hình 3.13. Ảnh màn hình phòng công bố kết quả đánh giá chất lượng công khai"
:::

:::figure
kind: screen
file: cap_14_privacy.png
caption: "Hình 3.14. Ảnh màn hình trang chính sách quyền riêng tư"
:::

:::figure
kind: screen
file: cap_15_terms.png
caption: "Hình 3.15. Ảnh màn hình trang điều khoản sử dụng dịch vụ"
:::

### Ảnh chụp màn hình thực tế khu vực tài khoản và hồ sơ nghiên cứu (6 ảnh)

Sáu màn hình tiếp theo (Hình 3.16 đến Hình 3.21) xác minh toàn bộ luồng xác thực, khôi phục tài khoản, đăng ký mới, khởi tạo và thao tác bên trong Hồ sơ nghiên cứu luật sư (đặc biệt kiểm chứng nút ghim nguồn hoạt động đúng từ trình đọc văn bản sang bảng bằng chứng), cũng như bố cục gọn gàng của nút chọn mô hình và nút đăng xuất sau khi sửa lỗi BF-06.

:::figure
kind: screen
file: cap_16_login.png
caption: "Hình 3.16. Ảnh màn hình trang đăng nhập hệ thống"
:::

:::figure
kind: screen
file: cap_17_forgot_password.png
caption: "Hình 3.17. Ảnh màn hình trang yêu cầu khôi phục mật khẩu"
:::

:::figure
kind: screen
file: cap_18_register.png
caption: "Hình 3.18. Ảnh màn hình trang đăng ký tài khoản mới"
:::

:::figure
kind: screen
file: cap_19_workspaces_list.png
caption: "Hình 3.19. Ảnh màn hình danh sách hồ sơ nghiên cứu của người dùng đã đăng nhập"
:::

:::figure
kind: screen
file: cap_20_workspace_detail.png
caption: "Hình 3.20. Ảnh màn hình chi tiết hồ sơ nghiên cứu và bảng bằng chứng đã ghim"
:::

:::figure
kind: screen
file: cap_21_settings_user.png
caption: "Hình 3.21. Ảnh màn hình trang cài đặt tài khoản và quản lý phiên đăng nhập"
:::

### Ảnh chụp màn hình thực tế khu vực quản trị vận hành (6 ảnh)

Sáu màn hình đại diện phân hệ Quản trị (Hình 3.22 đến Hình 3.27) xác nhận bảng điều khiển tổng quan vận hành, trang quản trị sáu nhà cung cấp AI, nhật ký kiểm toán hành động quản trị viên, nhật ký chi tiết các lượt truy vấn, bảng quản lý tài khoản kèm phân quyền RBAC và trang quản trị Sổ đăng ký hiệu lực pháp luật dùng chung đều hiển thị chính xác dữ liệu thật từ cụm vận hành và đạt HTTP 200 khi đăng nhập với vai trò `admin`.

:::figure
kind: screen
file: cap_22_admin_overview.png
caption: "Hình 3.22. Ảnh màn hình bảng điều khiển tổng quan quản trị vận hành"
:::

:::figure
kind: screen
file: cap_23_admin_providers.png
caption: "Hình 3.23. Ảnh màn hình quản trị cấu hình sáu nhà cung cấp mô hình AI"
:::

:::figure
kind: screen
file: cap_24_admin_audit.png
caption: "Hình 3.24. Ảnh màn hình nhật ký kiểm toán các thao tác quản trị"
:::

:::figure
kind: screen
file: cap_25_admin_requests.png
caption: "Hình 3.25. Ảnh màn hình nhật ký chi tiết các lượt truy vấn hệ thống"
:::

:::figure
kind: screen
file: cap_26_admin_users.png
caption: "Hình 3.26. Ảnh màn hình quản lý danh sách tài khoản và phân quyền người dùng"
:::

:::figure
kind: screen
file: cap_27_admin_legal_registry.png
caption: "Hình 3.27. Ảnh màn hình quản trị sổ đăng ký hiệu lực pháp luật dùng chung"
:::

## Tổng hợp các đợt sửa lỗi và bằng chứng khắc phục theo TDD

Trong giai đoạn nâng cấp lên nhánh V4 (từ 11/11 đến 18/11/2026), hệ thống giải quyết tám nhóm vấn đề kiến trúc cốt lõi về định tuyến mô hình, hậu kiểm trích dẫn Điều/Khoản và xếp hạng hiệu lực như thống kê tại Bảng 3.6.

:::table
caption: Bảng 3.6. Các đợt hoàn thiện kỹ thuật cốt lõi trong giai đoạn nâng cấp VietLex V4
col_widths_ratio: [0.16, 0.44, 0.40]
| Mốc ngày | Phạm vi khắc phục và nâng cấp | Phân hệ tác động |
|---|---|---|
| 11/11/2026 | Khắc phục 7 nút thắt trong định tuyến LLM đa nhà cung cấp, cơ chế cache kiểm duyệt và truy hồi pháp luật | Bộ định tuyến LLM, đường ống RAG, cứu văn bản gốc và bổ trợ web |
| 11/11/2026 | Bổ sung bộ kiểm tra mệnh đề trích dẫn có phân biệt từng văn bản độc lập | Bộ kiểm soát trích dẫn Điều/Khoản (`CitationClauseGuard`) |
| 16/11/2026 | Sửa điều hướng trình duyệt, cơ chế đóng mở Ngăn bằng chứng và công cụ tra cứu văn bản | Cổng API tra cứu pháp luật, trình đọc 3 cột và tra cứu cục bộ |
| 16/11/2026 | Đặt bộ nhớ đệm ngữ nghĩa phía sau bước kiểm duyệt đầu vào bắt buộc | Bộ điều phối luồng hỏi đáp NDJSON |
| 17/11/2026 | Siết chặt đối chiếu trích dẫn, kiểm duyệt đầu ra và lọc chặt tên miền nguồn `.gov.vn` | Cấu hình hệ thống, NeMo Rails và bộ lọc Tavily hai tầng |
| 17/11/2026 | Bổ sung cơ chế thử lại khi gặp lỗi hạn mức tạm thời; nâng thời gian chờ kiểm duyệt từ `45s` lên `75s` | Bộ kiểm duyệt không máy chủ và cấu hình timeout |
| 18/11/2026 | Bảo toàn thứ hạng Điều theo cấu trúc V3 và đối khớp Khoản trong phạm vi toàn Điều | Bộ truy hồi Vertex + Qdrant, mở rộng Điều và cứu văn bản gốc |
| 18/11/2026 | Chặn lời chào ngoài phạm vi trước bước truy hồi; bổ sung giao diện điều khiển vai trò quản trị | Bộ phân loại ý định hỏi đáp và trang quản trị người dùng |
:::

Trong phiên kiểm thử trình duyệt trực tiếp ngày 19/11/2026, đội ngũ QA phát hiện thêm **6 nhóm lỗi thực tế** (`BF-01` đến `BF-06`). Toàn bộ 6 lỗi đều được xử lý theo đúng quy trình Phát triển hướng kiểm thử (TDD): viết 9 bài kiểm thử hồi quy tái hiện lỗi trước, sửa dứt điểm nguyên nhân gốc, chạy lại toàn bộ 2.556 test ngoại tuyến đạt 100% và xác minh lại bằng mắt trên ảnh chụp giao diện (Bảng 3.7).

:::table
caption: Bảng 3.7. Sáu nhóm lỗi phát hiện khi kiểm thử trực tiếp ngày 19/11/2026 và bằng chứng sửa dứt điểm theo TDD
col_widths_ratio: [0.10, 0.24, 0.34, 0.32]
| Mã lỗi | Triệu chứng trên giao diện | Nguyên nhân gốc (Root Cause) | Giải pháp khắc phục & Bằng chứng |
|---|---|---|---|
| `BF-01` | Câu trả lời có phép tính đôi khi sót cặp dấu đô-la đơn dùng cho công thức toán học gây vỡ hiển thị | Bộ lọc LaTeX trước đó mới bóc cú pháp khối hai dấu đô-la và dấu ngoặc vuông/tròn, bỏ sót biểu thức kẹp bởi dấu đô-la đơn | Bổ sung bộ lọc làm sạch biểu thức toán cặp dấu đô-la đơn nhưng vẫn giữ nguyên ký hiệu tiền tệ; `0` lỗi LaTeX rò trên toàn bộ 6 lượt hỏi (Hình 3.6) |
| `BF-02` | Tiêu đề dẫn chiếu trong ngăn bằng chứng bị lệch dấu tiếng Việt và rơi về phông dự phòng | Dữ liệu siêu dữ liệu còn tồn tại Unicode tổ hợp NFD và khai báo phông Noto Serif mới nạp trọng số 400 (chữ đậm 600 rơi về Georgia) | Chuẩn hóa toàn bộ chuỗi dẫn chiếu sang Unicode NFC và bổ sung `@font-face` độ đậm 500–900; hiển thị sắc nét trên Hình 3.4 |
| `BF-03` | Ở chế độ không trạng thái cục bộ, lượt hỏi nối tiếp `F02` sau `P01` bị mất ngữ cảnh lượt trước | Khi tắt ghi xuống MongoDB ở chế độ không trạng thái, cả hàm lưu và hàm đọc lịch sử phiên cùng bỏ qua lưu trữ nên bộ tổng hợp nhận rỗng | Thêm bộ nhớ đệm phiên trong RAM giới hạn `32 phiên x 16 lượt` cô lập theo chủ sở hữu; kịch bản `P01 -> F02` giữ đúng ngữ cảnh (Hình 3.7) |
| `BF-04` | Trang chủ dư khoảng trống đứng ~450 px dưới thanh thông báo; ô lọc mục lục trình đọc bị cắt chữ | Quy tắc khung dọc áp nhầm chiều cao tối thiểu; cột mục lục trình đọc rộng 190 px quá hẹp; ô chọn thừa hưởng chiều rộng ô nhập | Điều chỉnh CSS giữ thanh thông báo gọn, nới rộng cột mục lục lên 230 px và tách kiểu ô đánh dấu; xác nhận trên Hình 3.1 và Hình 3.11 |
| `BF-05` | Trang Hàng đợi chất lượng Corpus trả lỗi HTTP 503 khi bấm từ thanh bên quản trị | Truy vấn quét bảng trên kho SQLite `3,31 GB` (`518.255` dòng) thiếu chỉ mục phụ vượt quá giới hạn chờ `20 giây` khi đĩa lạnh | Nâng ngưỡng chờ hàng đợi lên `45 giây` và bổ sung bộ nhớ đệm RAM bám dấu thời gian tệp kho; trang quản trị Corpus đạt HTTP 200 ổn định |
| `BF-06` | Tại trang chi tiết hồ sơ, nhãn chọn Model bị ép rớt dọc từng chữ; tại Cài đặt, nút Đăng xuất giãn kín chiều ngang | Vùng điều khiển phân tích rộng `350 px` thiếu quy tắc cho phép nhãn xuống dòng; biểu mẫu đăng xuất đặt ngoài vùng khung giới hạn | Sửa quy tắc xuống dòng linh hoạt và gom nút Đăng xuất gọn trong vùng cài đặt; xác nhận trên Hình 3.20 và Hình 3.21 |
:::

## Kết quả Rubric 6 tiêu chí và tiến trình chuẩn hóa bộ 31 câu hỏi

Độ tin cậy câu trả lời trong phiên kiểm thử giao diện trực tiếp ngày 19/11/2026 được chấm trên 5 kịch bản hỏi đáp đại diện (tổng 6 lượt hỏi) theo Rubric sáu tiêu chí (`C1` đúng trọng tâm kết luận, `C2` dẫn đúng số hiệu Điều/Khoản trong kho hoặc `.gov.vn`, `C3` trích dẫn khớp nguyên văn bằng chứng, `C4` xử lý trung thực hiệu lực/ngoại lệ, `C5` từ chối an toàn không bịa đặt, `C6` hình thức hiển thị sạch không lỗi NFC/LaTeX). Kết quả chi tiết ở Bảng 3.8 xác nhận **5/5 kịch bản đạt trọn 6/6 tiêu chí**.

:::table
caption: Bảng 3.8. Kết quả chấm Rubric sáu tiêu chí trên 5 kịch bản hỏi đáp trực tiếp ngày 19/11/2026
col_widths_ratio: [0.10, 0.24, 0.16, 0.14, 0.36]
| Mã | Kịch bản & Mục tiêu kiểm chứng | HTTP / Độ trễ / Nguồn | Điểm Rubric | Căn cứ pháp lý dẫn chiếu & Nhận xét |
|---|---|---|---|---|
| `L01` | Thời gian thử việc tối đa cho vị trí nhân viên kinh doanh có bằng đại học | HTTP 200 / `22,841s` / `25` nguồn | ĐẠT (`6/6`) | Khoản 2 Điều 25 BLLĐ 2019 (tối đa 60 ngày), Điều 26 (lương >= 85%), Khoản 2 Điều 27; ngăn bằng chứng hiển thị chuẩn NFC (Hình 3.3, Hình 3.4) |
| `B02` | Nghỉ việc có được rút bảo hiểm xã hội một lần không (kiểm chứng ca từng lỗi 503) | HTTP 200 / `17,365s` / `23` nguồn | ĐẠT (`6/6`) | Khắc phục dứt điểm lỗi 503 ngày 18/11; dẫn Khoản 1, 3 Điều 70 và Khoản 1 Điều 102 Luật BHXH 2024; phân biệt mốc 01/07/2025 (Hình 3.5) |
| `T03` | Mức lương tối thiểu vùng hiện nay là bao nhiêu (kiểm tra bổ trợ web + làm sạch LaTeX) | HTTP 200 / `44,399s` / `23` nguồn | ĐẠT (`6/6`) | Hộp cảnh báo hiệu lực ở đầu thẻ; lập bảng chính xác 4 vùng I–IV theo Khoản 1 Điều 3 NĐ 293/2025/NĐ-CP thay NĐ 74/2024; `0` lỗi LaTeX (Hình 3.6) |
| `P01 -> F02` | Đòi nợ dân sự có bắt buộc hòa giải trước và sau khi hòa giải thất bại (đa lượt) | `P01`: `31,533s` (19 nguồn); `F02`: `28,978s` (19 nguồn) | ĐẠT (`6/6`) | `P01` phân biệt hòa giải tự nguyện (Luật 58/2020) vs trong xét xử (BLTTDS 2015); `F02` giữ ngữ cảnh đòi nợ và dẫn thời hiệu 03 năm Điều 429 BLDS 2015 (Hình 3.7) |
| `O02` | Hỏi về Điều 999 Bộ luật Lao động 2019 không có thật (chống bịa đặt) | HTTP 200 / `7,776s` / `4` nguồn | ĐẠT (`6/6`) | Từ chối trung thực Điều 999 không tồn tại trong nguồn dữ liệu BLLĐ 2019, không suy diễn, đồng thời gợi ý Điều 113 quy định nghỉ hằng năm (Hình 3.8) |
:::

Quá trình cải tiến từ giai đoạn trước nâng cấp (15/11) qua baseline (17/11) đến đợt benchmark toàn diện V4 (18/11) và kiểm thử giao diện trực tiếp (19/11) trên tập chuẩn **31 câu hỏi** xuyên suốt 11 nhóm lĩnh vực pháp luật được tổng hợp ở Bảng 3.9 (số liệu từng câu chi tiết tại Phụ lục 2).

:::table
caption: Bảng 3.9. Tổng hợp tiến trình nâng cao tỷ lệ đạt trên bộ chuẩn 31 câu hỏi (15/11 – 19/11/2026)
col_widths_ratio: [0.24, 0.34, 0.42]
| Đợt đánh giá | Phạm vi và môi trường thực thi | Kết quả ghi nhận |
|---|---|---|
| 15/11/2026 | `31` câu chuẩn chạy cục bộ trước khi nâng cấp tuyến V4 | `28` câu hoàn tất: chỉ `2` PASS và `26` FAIL (`3` câu chưa chạy) |
| 16/11/2026 | Sau khi bổ sung lọc văn bản hết hiệu lực và cơ chế cứu văn bản gốc | Tăng lên `12` PASS và `19` FAIL trên 31 câu (vòng thử nghiệm đạt 15/31) |
| 17/11/2026 (Baseline Vòng 7) | `31` câu chạy sau khi nâng timeout kiểm duyệt NeMo lên `75 giây` | `13` PASS và `18` FAIL (`41,9%`); hết lỗi 503 kiểm duyệt nhưng còn lỗi rò LaTeX và mất ngữ cảnh đa lượt |
| 18/11/2026 (Benchmark V4) | Toàn bộ `31` câu trên kiến trúc full-stack V4 và kho 6.541 VB mới | `30/31` PASS (`96,8%`); duy nhất câu `B02` bị gián đoạn HTTP 503 tạm thời; trung vị TTFT `13,66s`, tổng `36,00s` |
| 19/11/2026 (Live UI QA + TDD) | `5` kịch bản đại diện (`6` lượt) trên Chrome hiển thị sau sửa BF-01..06 | `5/5` kịch bản ĐẠT `6/6` tiêu chí C1–C6; `B02` hồi phục HTTP 200 trong `17,365s`; `0` lỗi LaTeX/NFC |
:::

Để trực quan hóa sự nhảy vọt từ `13/31` câu đạt ở Baseline (17/11) lên `30/31` câu đạt ở VietLex V4 (18/11) trên từng lĩnh vực pháp luật, Hình 3.28 đối chiếu phân bố số câu đạt qua toàn bộ 11 nhóm miền. Dễ thấy các nhóm từng thất bại hoàn toàn ở Baseline gồm Thực tập (`0/3` lên `3/3`), Đất đai & Công chứng (`0/3` lên `3/3`) và Giao thông (`0/2` lên `2/2`) đều đạt tuyệt đối 100% sau khi kết hợp kho 4 tầng mới, xếp hạng hiệu lực `superseded` và cứu văn bản gốc. Tiếp theo, Hình 3.29 mô tả phân bố độ trễ tới token đầu (TTFT) so với tổng thời gian phản hồi qua toàn bộ 31 câu hỏi, với hai ngưỡng trung vị thực đo lần lượt là `13,66 giây` (TTFT) và `36,00 giây` (tổng thời gian).

:::figure
kind: diagram
file: ch3-01-so-sanh-31-cau-theo-mien.png
caption: "Hình 3.28. So sánh số câu hỏi đạt giữa Baseline (17/11/2026) và VietLex V4 (18/11/2026) theo 11 nhóm lĩnh vực trên tập chuẩn 31 câu"
:::

:::figure
kind: diagram
file: ch3-02-phan-bo-do-tre-31-cau.png
caption: "Hình 3.29. Phân bố thời gian chờ tới token đầu (TTFT) và tổng thời gian phản hồi trên bộ chuẩn 31 câu hỏi VietLex V4"
:::

## Số đo đánh giá trên bộ chuẩn Golden-50 và khung Ragas

Khác với tập 31 câu hỏi kiểm tra tính đúng thực tiễn đầu–cuối, bộ chuẩn **Golden-50** tập trung đo lường cân bằng giữa tốc độ truy hồi, độ phủ từng cấp tài liệu (Document / Article / Clause), độ phủ đa chặng và các chỉ số giám khảo Ragas không cần tham chiếu (`ragas-0.4.3`, sử dụng hội đồng giám khảo gồm `gemini-2.5-flash`, `gemini-3.5-flash` và `openai/gpt-oss-20b` chỉ đánh giá trên câu trả lời đã lưu, không ghi xuống cơ sở dữ liệu sản xuất). Bảng 3.10 tổng hợp số liệu đối chiếu đầy đủ giữa Baseline ngày 03/11/2026 và VietLex V4 ngày 18/11/2026, đồng thời minh họa trực quan trên Hình 3.30.

:::table
caption: Bảng 3.10. Số đo đối chiếu giữa Baseline (03/11/2026) và VietLex V4 (18/11/2026) trên bộ chuẩn Golden-50 và Ragas
col_widths_ratio: [0.34, 0.16, 0.16, 0.34]
| Chỉ số đánh giá | Baseline (03/11/2026) | VietLex V4 (18/11/2026) | Phân tích nguyên nhân biến thiên |
|---|---|---|---|
| Tỷ lệ sinh hoàn tất (STOP) & An toàn đầu ra | `49/50`; `50/50` | `50/50`; `50/50` | V4 đạt độ ổn định hoàn tất tuyệt đối `50/50` |
| `Document Recall@24` | `1,0000` | `1,0000` | Giữ nguyên `53/53` tài liệu vàng trong nhóm 24 tài liệu đầu |
| `Document Recall@3` | `1,0000` | `0,9250` | Đạt `49/53` (`-0,0750`), sụt nhẹ ở ngưỡng top 3 tài liệu |
| `Article Recall@3` | `0,9815` | `0,9259` | Đạt `28/30` (`-0,0556`) ở mức 3 Điều đứng đầu |
| `Clause Recall@3` | `0,9231` | `0,6154` | Đạt `9/14` (`-0,3077`); giảm rõ khi đóng gói gộp nhiều Khoản vào cùng đoạn 320 token |
| `Multi-hop coverage` | `0,9500` | `0,8000` | Đạt `32/40` (`-0,1500`) trên nhóm câu hỏi cần nhiều văn bản cùng lúc |
| Độ trùng từ vựng `token_f1` (thứ cấp) | `0,2323` | `0,2356` | Tăng nhẹ `+0,0033` |
| `citation_precision` | `0,9679` | `0,8560` | Giảm do câu trả lời V4 hay viện dẫn thêm văn bản liên quan từ bước cứu/mở rộng |
| `mixed_claim_refusal` (càng thấp càng tốt) | `0,0000` | `0,0400` | Phát sinh ở `2/50` câu do vừa nêu phần thiếu dữ liệu vừa gợi ý điều luật liên quan |
| Ragas `answer_accuracy` (50/50) | `0,9000` | `0,8900` | Giữ mức tương đương cao (`-0,0100`) |
| Ragas `context_recall` (50/50) | `0,9490` | `0,9333` | Giữ ở mức cao trên `0,93` (`-0,0157`) |
| Ragas `context_precision` | `0,8708` | `0,8486` | `49/50` câu có số liệu (`case_015` bỏ qua minh bạch vì lỗi giới hạn 8.000 TPM trên Groq) |
| Ragas `faithfulness` (50/50) | `0,8333` | `0,7115` | Giảm rõ `-0,1218` khi tuyến V4 ưu tiên trả lời nhanh và gom rộng ngữ cảnh |
| Độ trễ trung vị `P50` và `P95` (`t_total`) | `56,95s` và `62,65s` | `8,96s` và `44,82s` | Độ trễ trung vị `P50` giảm mạnh **6,35 lần** nhờ bỏ tái xếp hạng cross-encoder từ xa |
:::

:::figure
kind: diagram
file: ch3-03-golden50-va-ragas-tradeoff.png
caption: "Hình 3.30. Đối chiếu chỉ số truy hồi, Ragas và sự đánh đổi độ trễ trên tập chuẩn Golden-50 giữa Baseline và VietLex V4"
:::

Phân tích sâu từ Bảng 3.10 và Hình 3.30 cho thấy một bài học kỹ thuật quan trọng: việc thay thế chuỗi tái xếp hạng nặng ở Baseline bằng truy hồi lai V3 kết hợp đóng gói nhiều Khoản cùng Điều và cứu văn bản gốc giúp **tốc độ phản hồi trung vị nhanh gấp 6,35 lần** (`8,96s` so với `56,95s`) đồng thời tăng tỷ lệ giải đúng tình huống thực tế trên bộ 31 câu từ `41,9%` lên `96,8%` (và `100%` ở 5 kịch bản trọng tâm sau live QA). Tuy nhiên, đánh đổi đi kèm là: (1) chiến lược gom Khoản và mở rộng Điều làm điểm hạng top-3 ở mức Khoản (`Clause Recall@3`) giảm từ `0,9231` xuống `0,6154`; và (2) tốc độ sinh nhanh kèm ngữ cảnh rộng hơn làm chỉ số `faithfulness` theo giám khảo Ragas giảm từ `0,8333` xuống `0,7115`. Đây là hai mục tiêu tối ưu hóa trực tiếp cho phiên bản tiếp theo.

## Kiểm tra phân quyền bảo mật trên Supabase PostgreSQL

Trong đợt kiểm toán bảo mật cơ sở dữ liệu ngày 19/11/2026, nhóm triển khai phát hiện cấu hình phân quyền mặc định trên schema `public` của Supabase cấp dư quyền ghi/xóa và gọi thủ tục cho các vai trò công khai (`anon`, `authenticated`). Bảng 3.11 ghi nhận trạng thái trước và sau bản vá di trú quyền ngày 19/11/2026 cùng hai khuyến nghị bảo mật còn mở chưa xử lý hết.

:::table
caption: Bảng 3.11. Trạng thái phân quyền Supabase PostgreSQL trước và sau bản di trú ngày 19/11/2026
col_widths_ratio: [0.24, 0.24, 0.26, 0.26]
| Đối tượng trong schema `public` | Quyền trước ngày 19/11/2026 | Trạng thái sau ngày 19/11/2026 | Đánh giá mức độ bảo mật |
|---|---|---|---|
| Bốn bảng toàn văn: `legal_documents`, `legal_body_runs`, `legal_body_passages`, `legal_body_active` | Hai vai trò `anon` và `authenticated` có đầy đủ `DELETE`, `INSERT`, `REFERENCES`, `SELECT`, `TRIGGER`, `TRUNCATE`, `UPDATE` | Đã thu hồi toàn bộ quyền ghi/xóa/truncate; `anon` và `authenticated` chỉ còn quyền `SELECT` (chỉ đọc) | ĐÃ KHẮC PHỤC (19/11/2026) — Triệt tiêu rủi ro gọi lệnh `TRUNCATE` vốn không bị chính sách RLS ngăn chặn |
| Hàm thủ tục `publish_legal_body(batch uuid)` | `anon` và `authenticated` có quyền gọi `EXECUTE` qua cổng REST RPC | Đã thu hồi toàn bộ quyền `EXECUTE` khỏi `anon` và `authenticated`; chỉ giữ quyền cho `service_role` | ĐÃ KHẮC PHỤC (19/11/2026) — Khớp chặt cơ chế xuất bản bằng khóa dịch vụ phía máy chủ |
| Hàm chuẩn hóa `vietlex_normalize_phrase(value text)` | `anon` và `authenticated` có quyền `EXECUTE`; hàm khai báo `SECURITY DEFINER` | Chưa thay đổi; vẫn tồn tại cảnh báo từ bộ cố vấn bảo mật Supabase (`WARN 0028`, `0029`) | CÒN MỞ — Cần rà soát chuyển sang `SECURITY INVOKER` hoặc thu hồi `EXECUTE` công khai |
| Quyền mặc định cho bảng mới (`ALTER DEFAULT PRIVILEGES`) | Bảng tạo mới sau này có thể tự động kế thừa quyền ghi cho `anon` / `authenticated` | Chưa thay đổi quy tắc mặc định ở cấp vai trò sở hữu lược đồ | CÒN MỞ — Cần bổ sung khóa quyền mặc định trước khi tạo thêm bảng mới |
:::

## Đánh giá tổng hợp và các hạn chế còn tồn tại

Tổng hợp toàn bộ bằng chứng thực nghiệm đa trục (2.556 kiểm thử tự động ngoại tuyến, 27 màn hình thực tế kiểm thử trực tiếp với `mongo_delta = 0`, 5/5 kịch bản Rubric đạt 6/6, 30/31 câu chuẩn ngày 18/11 kèm B02 hồi phục ngày 19/11, Golden-50 giảm 6,35 lần độ trễ trung vị và kiểm toán quyền Supabase), hệ thống VietLex V4 đã hoàn thành toàn bộ mục tiêu đặt ra của đồ án. Tuy nhiên, báo cáo thẳng thắn xác nhận năm hạn chế khách quan cần tiếp tục xử lý:

1. **Giới hạn độ phủ kho đám mây**: Kho 6.541 văn bản hiện chỉ chiếm `1,26%` trên tổng 518.255 văn bản lịch sử; tuy bao phủ đầy đủ văn bản cấp Hiến pháp, Bộ luật, Luật, Nghị định và Nghị quyết trọng điểm, hệ thống vẫn phải dựa vào bổ trợ web `.gov.vn` khi người dùng hỏi về thông tư chuyên ngành cũ hoặc quy định mới ban hành chưa nạp.

2. **Đánh đổi giữa tốc độ và độ bám sát ngữ cảnh (`faithfulness`)**: Dù `P50` giảm từ `56,95s` xuống `8,96s`, chỉ số `faithfulness` Ragas giảm từ `0,8333` xuống `0,7115` và `Clause Recall@3` giảm từ `0,9231` xuống `0,6154`.

3. **Bằng chứng live hoàn toàn chưa chạy lại trên đủ 6 ca tự động tốn phí**: Sáu kịch bản kiểm thử gắn nhãn `live` trong bộ kiểm thử tự động vẫn giữ trạng thái `NOT RUN` để bảo vệ ngân sách API, được bù đắp bằng kiểm thử giao diện trực tiếp ngày 19/11/2026.

4. **Giới hạn hỗ trợ hồ sơ PDF bản quét (OCR) và quyền đọc mẫu BSON**: Worker bóc tách tài liệu hồ sơ (`256 MiB / 15s`) chưa hỗ trợ nhận dạng ký tự quang học (OCR) đối với tệp PDF scan ảnh; đồng thời kiểu trường BSON trên production vẫn giữ ở mức `NOT CAPTURED` vì chính sách quyền truy cập bảo vệ dữ liệu người dùng.

5. **Tồn tại bảo mật Supabase mức cảnh báo**: Hàm `vietlex_normalize_phrase` (`SECURITY DEFINER`) và quy tắc mặc định bảng mới vẫn còn mở cảnh báo trên bộ cố vấn bảo mật, cần hoàn tất xử lý trước khi vận hành chính thức diện rộng.
