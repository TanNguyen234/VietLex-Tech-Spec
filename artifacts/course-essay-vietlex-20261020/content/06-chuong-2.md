---
role: chapter
chapter_number: 2
numbered: true
title: "CHƯƠNG 2: PHƯƠNG PHÁP THỰC HIỆN"
---
# CHƯƠNG 2: PHƯƠNG PHÁP THỰC HIỆN

## Phương pháp tiếp cận và nguyên tắc thiết kế tái lập

Để bảo đảm hệ thống vừa đáp ứng độ tin cậy cao của miền pháp luật Việt Nam vừa cho phép kỹ sư hoặc nhà nghiên cứu khác tái lập hoàn toàn kiến trúc từ đặc tả kỹ thuật, quá trình phân tích và cài đặt **VietLex V4** tuân thủ bốn nguyên tắc thiết kế cốt lõi:

1. **Nguyên tắc bằng chứng xác định và không suy diễn**: Mọi khẳng định pháp lý đều phải gắn với đoạn văn bản gốc có mã băm kiểm chứng SHA-256; số Khoản trong trích dẫn được đối chiếu lại bằng bộ kiểm tra tất định sau khi mô hình ngôn ngữ lớn sinh xong; khi thiếu căn cứ hoặc người dùng hỏi điều luật không tồn tại, hệ thống từ chối trung thực thay vì ghép đoạn gần đúng.

2. **Nguyên tắc nhất quán 1:1:1 giữa kho toàn văn và kho vector**: Mọi văn bản hợp lệ được nạp đồng bộ giữa bảng toàn văn quan hệ trên Supabase PostgreSQL, collection chỉ mục toàn văn cụm từ trên Qdrant và collection vector lai đa chiến lược V3 trên Qdrant. Bất kỳ lượt cập nhật nào đều sử dụng quy trình xuất bản nguyên tử kèm điểm kiểm tra phục hồi.

3. **Nguyên tắc minh bạch tham số và khả năng tái lập**: Toàn bộ ngưỡng lọc chất lượng, kích thước phân đoạn, hệ số hàm băm thưa BM25, trọng số hợp nhất thứ hạng, hệ số phạt văn bản hết hiệu lực, giới hạn ngân sách tác vụ web và trần tài nguyên tiến trình con đều được cố định hóa bằng cấu hình xác định và trình bày đầy đủ kèm công thức, giả mã trong chương này.

4. **Nguyên tắc phân tách kiểm thử ngoại tuyến và dịch vụ trả phí**: Toàn bộ logic xử lý được bao phủ bằng bộ kiểm thử đơn vị ngoại tuyến có lớp khóa kết nối mạng ngoài (socket guard), trong khi các lượt đánh giá trực tuyến gọi API mô hình lớn hoặc trình duyệt hiển thị được ghi nhãn riêng và quản lý theo giới hạn ngân sách cụ thể.

## Kiến trúc tổng thể năm tầng và phân quyền theo vai trò

Hệ thống VietLex V4 được tổ chức theo kiến trúc phân tầng năm lớp lỏng lẻo về phụ thuộc nhưng chặt chẽ về hợp đồng dữ liệu, thể hiện qua Sơ đồ 2.1.

:::figure
kind: diagram
file: ch2-01-kien-truc-phan-tang-tong-the.png
caption: "Sơ đồ 2.1. Kiến trúc phân tầng năm lớp của hệ thống VietLex"
:::

Năm tầng kiến trúc trong Sơ đồ 2.1 đảm nhận các trách nhiệm tách biệt:

- **Lớp 1 — Giao diện trình duyệt (27 màn hình)**: Kết xuất phía máy chủ bằng mẫu Jinja2 kết hợp JavaScript xử lý luồng sự kiện NDJSON, cập nhật thanh tiến trình từng bước và điều khiển ngăn kéo đối chiếu bằng chứng mà không tải lại trang. Toàn bộ giao diện chia thành 3 khu vực gồm 8 màn hình công khai và tra cứu, 8 màn hình tài khoản và hồ sơ nghiên cứu, và 11 màn hình quản trị vận hành.
- **Lớp 2 — Cổng web FastAPI và kiểm soát truy cập**: Tiếp nhận yêu cầu HTTP/HTTPS bất đồng bộ, quản lý phiên cookie người dùng, kiểm tra mã chống giả mạo CSRF cho các biểu mẫu ghi, thực thi kiểm soát truy cập theo ba vai trò (`Khách ẩn danh`, `Người dùng`, `Quản trị viên`) và áp dụng bộ chặn Admission/Quota demo khi chạm ngưỡng lưu lượng.
- **Lớp 3 — Đường ống RAG V4 và kiểm duyệt đa tầng**: Đóng vai trò hạt nhân xử lý truy vấn hỏi đáp, bao gồm kiểm duyệt đầu vào NeMo Guardrails, tra cứu bộ nhớ đệm đã kiểm duyệt, truy hồi lai Dense + Sparse trên Qdrant, mở rộng Điều trên Supabase, lọc và cứu văn bản gốc, xếp hạng hiệu lực và kiểm chứng Điều/Khoản đầu ra.
- **Lớp 4 — Dịch vụ nghiệp vụ, hồ sơ và nhà cung cấp AI**: Bao gồm dịch vụ quản lý Hồ sơ nghiên cứu theo phạm vi chủ sở hữu `(client_id, user_id)`, worker bóc tách DOCX/PDF chạy tiến trình con độc lập, dịch vụ tìm kiếm web chính thức hai tầng và bộ định tuyến đa nhà cung cấp AI hỗ trợ chuyển mạch dự phòng qua 6 dịch vụ mô hình lớn.
- **Lớp 5 — Tầng lưu trữ đám mây và ngoại tuyến**: Gồm Supabase PostgreSQL (toàn văn 6.541 văn bản và xuất bản nguyên tử), Qdrant Cloud (collection vector lai V3, collection tìm toàn văn cụm từ và 2 collection thử nghiệm), MongoDB Atlas (9 collection nghiệp vụ vận hành theo phiên/người dùng) và kho văn bản chuẩn hóa SQLite 3,31 GB tại máy chủ xử lý.

Bảng 2.1 tổng hợp phân rã tám nhóm chức năng chính cùng cơ chế định tuyến và phạm vi phân quyền tương ứng.

:::table
caption: Bảng 2.1. Nhóm chức năng, phương thức định tuyến tiêu biểu và phạm vi phân quyền hệ thống
col_widths_ratio: [0.24, 0.36, 0.40]
| Nhóm chức năng | Giao thức và nhóm tuyến xử lý | Vai trò được phép và phạm vi cô lập |
|---|---|---|
| Hỏi đáp pháp luật có truy nguồn | Giao tiếp POST phát luồng NDJSON kèm truy vấn phiên | Khách ẩn danh có định danh phiên hoặc Người dùng đã đăng nhập, cô lập lịch sử theo chủ sở hữu |
| Tra cứu và đọc văn bản | Giao tiếp GET tra cứu siêu dữ liệu, toàn văn cụm từ và trình đọc 3 cột | Công khai cho mọi người dùng; hành động ghim điều khoản sang hồ sơ yêu cầu có phiên hợp lệ |
| Hiệu lực pháp luật và dòng thời gian | Giao tiếp GET tra cứu sự kiện hiệu lực và POST phân tích dòng thời gian | Đọc công khai qua Sổ đăng ký dùng chung; thao tác công bố/thu hồi chỉ dành cho Quản trị viên |
| Tài khoản và xác minh | Giao tiếp GET/POST đăng ký, đăng nhập, xác minh email, đặt lại mật khẩu và cài đặt | Công khai cho luồng đăng nhập/đăng ký; trang cài đặt yêu cầu Người dùng đã đăng nhập (khách nhận HTTP 401) |
| Hồ sơ nghiên cứu luật sư | Giao tiếp GET/POST danh sách, chi tiết hồ sơ, tài liệu cá nhân và kiểm chứng khẳng định | Cô lập dữ liệu theo chủ sở hữu `(user_id, client_id)` ở mức truy vấn |
| Tìm kiếm web chính thức trong hồ sơ | Giao tiếp POST khởi chạy nghiên cứu web, theo dõi tiến trình và hủy tác vụ | Người dùng sở hữu hồ sơ; bị giới hạn ngân sách thời gian 180 giây và trần 3 URL |
| Quản trị vận hành hệ thống | Giao tiếp GET/POST bảng điều khiển quản trị, nhà cung cấp AI, nhật ký, tài khoản, corpus | Bắt buộc vai trò `admin`; khách ẩn danh nhận HTTP 401, người dùng thường nhận HTTP 403 |
| Công bố kết quả đánh giá | Giao tiếp GET phòng đánh giá công khai và trang phân tích chi tiết quản trị | Phòng Evaluation Lab công khai chỉ đọc; phân tích lỗi bước và judge chi tiết chỉ dành cho `admin` |
:::

## Cơ sở dữ liệu nguồn, tuyển chọn bốn tầng và pipeline nạp dữ liệu tái lập

Chất lượng đầu vào quyết định giới hạn trần của mọi hệ thống RAG pháp luật [@doi-10-18653-v1-2025-nllp-1-3]. Sơ đồ 2.2 trình bày toàn bộ chuỗi xử lý dữ liệu từ kho gốc 518.255 hồ sơ tới khi đồng bộ hoàn chỉnh lên đám mây theo tỷ lệ 1:1:1.

:::figure
kind: diagram
file: ch2-02-pipeline-tuyen-chon-nap-du-lieu.png
caption: "Sơ đồ 2.2. Quy trình tuyển chọn bốn tầng, phân đoạn cấu trúc và nạp đồng bộ dữ liệu đa kho"
:::

### Nguồn dữ liệu gốc và quy tắc sàng lọc chất lượng

Hệ thống xuất phát từ bộ dữ liệu văn bản quy phạm pháp luật tiếng Việt `vohuutridung/vietnamese-legal-documents` (mã phiên bản HuggingFace `4d4e10b201544e8a4c49a1d3fa496595a7d486d0`), được chuyển đổi và lưu trữ cục bộ thành tệp cơ sở dữ liệu SQLite chuẩn hóa nén Zstd dung lượng `3,31 GB` chứa **518.255 văn bản**. Để bảo đảm kết quả chọn lọc hoàn toàn tái lập, mọi đợt đóng gói kho trọng tâm đều tạo tập định danh bất biến với mã kiểm tra lựa chọn `SHA-256 = 219a5f1a69ad25d4820da6f2321a0ae35767727b507ba3cf083aae992b1fd7f8`.

Trước khi đưa vào bất kỳ tầng tuyển chọn nào, bộ tiền xử lý loại bỏ dứt điểm các bản ghi không đạt tiêu chuẩn toàn vẹn sau:

- **Năm nhóm cờ chất lượng bắt buộc loại**: `empty_content` (nội dung rỗng), `encoding_damage` (hư hỏng bảng mã ký tự tiếng Việt), `missing_document_number` (thiếu số hiệu văn bản), `missing_title` (thiếu tiêu đề) và `missing_source_url` (thiếu đường dẫn nguồn gốc).
- **Văn bản tiếng Anh chưa dịch và dị bản metadata**: Hệ thống phát hiện và loại 77 văn bản tiếng Anh chưa biên dịch tiếng Việt (tiêu biểu như văn bản mã `387595`), 1 văn bản sai lệch siêu dữ liệu cấu trúc và 2 bản ghi chứa cờ chất lượng ngoại lệ khác.
- **Chuẩn hóa mã và gắn nhãn hết hiệu lực**: Toàn bộ tiêu đề, số hiệu và thân văn bản được chuyển sang chuẩn Unicode tổng hợp **NFC** để khắc phục lỗi lệch dấu thanh khi đối khớp chuỗi; đồng thời 44 văn bản đã có quy định thay thế rõ ràng được gắn thẻ siêu dữ liệu `validity_hint = "superseded"`.

### Chiến lược tuyển chọn bốn tầng theo thẩm quyền quy phạm

Do trần lưu trữ miễn phí và chi phí lập chỉ mục vector cần giữ tổng số điểm toàn hệ thống dưới ngưỡng `max_total_points = 225.000`, VietLex áp dụng thuật toán tuyển chọn phân tầng dựa trên thứ bậc thẩm quyền của Luật Ban hành văn bản quy phạm pháp luật [@vn_bhvbqppl2015] thay vì lấy mẫu ngẫu nhiên. Sau khi cắt ngưỡng `1.690` văn bản ở tầng thấp nhất (Tầng E), tập dữ liệu tinh chọn cuối cùng đạt **6.541 văn bản** với **224.999 điểm vector** (tổng khối lượng văn bản UTF-8 là `377,81 MB`). Bảng 2.2 mô tả cấu trúc chi tiết từng tầng và các tham số khống chế.

:::table
caption: Bảng 2.2. Kết cấu bốn tầng tuyển chọn văn bản quy phạm pháp luật trong kho VietLex V4
col_widths_ratio: [0.11, 0.27, 0.14, 0.14, 0.34]
| Tầng | Phạm vi loại và giai đoạn văn bản | Số văn bản | Số điểm V3 | Quy tắc ghim và ngưỡng cắt phân đoạn |
|---|---|---|---|---|
| Tầng A | Hiến pháp, Bộ luật, Luật và Pháp lệnh giai đoạn 1995–2026 | 627 | 52.390 | Không giới hạn số đoạn; ghim bắt buộc các văn bản hợp nhất và sửa đổi trọng điểm như `52/VBHN-VPQH`, `203/2025/QH15` |
| Tầng B | Nghị định Chính phủ giai đoạn 2015–2026 và các văn bản nền | 1.712 | 114.911 | Toàn bộ Điều chính không giới hạn; ghim thêm `126/2014/NĐ-CP`, `123/2015/NĐ-CP`; phụ lục trần `16` đoạn, biểu thuế trần `24` đoạn |
| Tầng D | Nghị quyết trung ương của 6 cơ quan giai đoạn 2015–2026 | 2.288 | 28.496 | Giữ toàn bộ phần Điều chính; phần phụ lục đi kèm cắt ngưỡng tối đa `16` đoạn mỗi văn bản |
| Tầng E | Thông tư các Bộ, cơ quan ngang Bộ giai đoạn 2020–2026 | 1.914 | 29.202 | Cắt ngưỡng `<= 20` đoạn trích phân bố đều theo chiều dài văn bản; cắt bớt 1.690 thông tư ít trọng tâm để bảo đảm tổng <= 225.000 điểm |
| Tổng cộng | Toàn bộ 4 tầng (đã trừ 77 VB Anh ngữ và 8 bản ghi lỗi) | 6.541 | 224.999 | Đạt 100% các văn bản trụ cột; 44 văn bản được gắn thẻ `superseded` phục vụ giảm hạng |
:::

Bên cạnh các quy tắc lọc tự động theo tầng, danh sách ghim bắt buộc luôn bảo toàn tối thiểu 11 bộ luật và nghị định xương sống phục vụ các lĩnh vực hỏi đáp phổ biến nhất, gồm: Bộ luật Dân sự 2015 (mã `296215`, 689 Điều [@vn-blds-2015]), Bộ luật Hình sự (mã `296661`, 425 Điều), Bộ luật Lao động 2019 (mã `333670`, 220 Điều [@vn-blld-2019]), Luật Đất đai 2024 (mã `523642`, 260 Điều), Luật Bảo hiểm xã hội 2024 (mã `557190`, 141 Điều), Nghị định 168/2024/NĐ-CP về xử phạt vi phạm giao thông (mã `619502`, 55 Điều), Hiến pháp hợp nhất (mã `665872`, 120 Điều), Luật Quản lý thuế 2025 (mã `675268`, 53 Điều), cùng Luật Doanh nghiệp 2020 [@vn-dn-2020] và các văn bản hướng dẫn thi hành.

### Thuật toán bóc tách cấu trúc phân cấp và phân đoạn bảo toàn Điều

Khác với cách chia đoạn theo độ dài ký tự cố định vốn hay cắt ngang giữa một Khoản quy định ngoại lệ, VietLex sử dụng bộ phân tích biểu thức chính quy phân cấp nhận diện ranh giới `Chương -> Mục / Tiểu mục -> Điều -> Khoản`. Các tham số cắt đoạn được chuẩn hóa như sau:

- **Ngưỡng phân đoạn nạp kho**: `CURATED_MAX_TOKENS = 320` (đếm theo từ phân tách khoảng trắng), độ gối đầu giữa các cửa sổ trượt `CURATED_OVERLAP_TOKENS = 32`, và ngưỡng bảo toàn nguyên vẹn Điều `CURATED_PRESERVE_ARTICLE_MAX_TOKENS = 320`. Mọi Điều có độ dài không vượt quá 320 token được giữ thành đúng một điểm vector duy nhất không bị cắt rời.
- **Đóng gói gom Khoản (`pack_article_clause_chunks`)**: Đối với các Điều dài hơn 320 token phải tách xuống cấp Khoản, thuật toán tự động gom các Khoản ngắn liên tiếp thuộc cùng một Điều vào chung một gói đoạn cho tới khi tiệm cận trần 320 token, giúp giữ mạch logic giữa các Khoản liền kề mà không làm tăng số lượng điểm vector một cách lãng phí.
- **Ngưỡng cắt đoạn khi mở rộng ngữ cảnh truy vấn**: Hệ thống áp dụng cấu hình gọn `QUERY_CHUNK_MAX_TOKENS = 220` với độ gối đầu `QUERY_CHUNK_OVERLAP_TOKENS = 24` token khi bóc tách lại tài liệu hồ sơ cá nhân hoặc nội dung trang web dài.

Giả mã tái lập đầy đủ quy trình phân đoạn cấu trúc và đóng gói đoạn được trình bày trong Thuật toán 2.1.

:::algorithm
title: "Thuật toán 2.1. Phân đoạn bảo toàn cấu trúc Điều và đóng gói Khoản (pack_article_clause_chunks)"
Đầu vào: Văn bản đã chuẩn hóa Unicode NFC (text), tầng tuyển chọn tier, trần max_tokens = 320, gối overlap = 32
1. Trích xuất cấu trúc phân cấp bằng regex: danh sách Chương, Mục, Điều và các Khoản bên trong từng Điều.
2. Áp dụng trần riêng theo tầng nếu đoạn thuộc Phụ lục (tối đa 16), Biểu thuế (tối đa 24), hoặc Tầng E (lấy mẫu đều <= 20 đoạn).
3. Với mỗi Điều A trong danh sách hợp lệ:
4.   Tính độ dài L(A) = count_whitespace_tokens(A.full_text).
5.   Nếu L(A) <= max_tokens:
6.     Giữ nguyên toàn bộ Điều A làm 1 chunk duy nhất (kèm metadata chương, điều, năm ban hành, hiệu lực).
7.   Ngược lại (Điều A vượt quá 320 token):
8.     Tách Điều A thành dãy Khoản [K_1, K_2, ..., K_m]; Khoản vượt trần được trượt cửa sổ 320 token gối 32.
9.     Khởi tạo buffer rỗng cho Điều A; duyệt từng phần tử K_i:
10.      Nếu tokens(buffer + K_i) <= max_tokens: nối K_i vào buffer;
11.      Ngược lại: xuất chunk hoàn chỉnh từ buffer (giữ nguyên tiêu đề Điều A ở đầu), khởi tạo buffer mới = K_i.
12. Đóng gói các chunk cuối, tính content_sha256 toàn văn bản để lưu song song vào Supabase và Qdrant.
Đầu ra: Tập đoạn cấu trúc đã gắn nhãn định danh và mã băm SHA-256.
:::

### Mã hóa song song Dense + Sparse BM25 và đồng bộ đa kho 1:1:1

Mỗi đoạn cấu trúc sau Thuật toán 2.1 được mã hóa đồng thời thành hai biểu diễn vector độc lập để nạp vào cùng một điểm trong collection V3 trên Qdrant Cloud:

1. **Nhánh ngữ nghĩa dày (Dense Embedding)**: Gọi API Google Vertex AI với mô hình `gemini-embedding-2` (phiên bản dự phòng `gemini-embedding-001`) tạo vector thực **1.024 chiều**, sử dụng thước đo khoảng cách **Cosine** và bật cấu hình lưu vector trên đĩa (`on_disk = true`) để tối ưu bộ nhớ RAM.

2. **Nhánh từ khóa thưa tiếng Việt (Sparse BM25)**: Để tránh bùng nổ chiều không gian từ vựng đồng thời xử lý đúng từ ghép tiếng Việt [@doi-10-18653-v1-2026-findings-eacl-110], văn bản được chuyển chữ thường, tách từ bằng `pyvi.ViTokenizer.tokenize`, sau đó ánh xạ mỗi từ tố t sang chỉ số nguyên dương 31-bit xác định bằng hàm băm mật mã Blake2b:

:::equation
number: (2.1)
text: "index(t) = uint64_from_le(BLAKE2b_8bytes(UTF8(t))) & 0x7FFF_FFFF"
:::

Trong trường hợp hai từ tố trùng nhau sau tách, chúng dồn vào tối đa `max_terms = 2048` mục phân biệt trên mỗi đoạn. Trọng số thưa của đoạn tài liệu d được tính theo chuẩn BM25 [@robertson-2009-bm25] với các hằng số đã cố định trên toàn kho:

:::equation
number: (2.2)
text: "w_doc(t, d) = [ tf(t, d) * (k1 + 1) ] / [ tf(t, d) + k1 * (1 - b + b * |d| / avgdl) ]"
:::

Trong đó hệ số bão hòa tần suất `k1 = 1,2`, hệ số chuẩn hóa độ dài `b = 0,75`, và độ dài trung bình tài liệu đo thực trên toàn kho tuyển chọn là `avgdl = 979,1241640033913` từ tố. Để giảm kích thước chỉ mục trên Qdrant mà không mất số hiệu văn bản hay tên điều khoản thường nằm ở phần mở đầu đoạn, bộ mã hóa chỉ giữ tối đa `max_nonzero_terms = 192` từ khóa có trọng số cao nhất nhưng luôn áp dụng cơ chế bảo toàn tuyệt đối **protected_leading_terms = 64** từ tố đầu tiên của đoạn. Phía truy vấn, trọng số cho mỗi từ tố t trong câu hỏi q tuân theo công thức logarit tự nhiên:

:::equation
number: (2.3)
text: "w_query(t, q) = 1,0 + ln(tf(t, q))"
:::

Trong đó thành phần IDF toàn cục được Qdrant tự động áp dụng ở máy chủ qua cờ `modifier = idf`. Cuối bước nạp, hệ thống chạy đối soát 1:1:1 xác nhận Supabase `legal_documents` đạt `6.541` văn bản (xuất bản nguyên tử qua hàm `publish_legal_body`), Qdrant `vietlex-legal-body-search-v1` đạt `6.541` điểm tìm cụm từ, và Qdrant `vietlex-legal-rag-v3-vertex-1024` đạt `224.999` điểm với `449.998` vector đã lập chỉ mục (chiếm `2,366 GiB` trên giới hạn `4,00 GiB` đĩa và `274,22 MiB` trên `1.024 MiB` RAM, tất cả 4 collection ở trạng thái `green`).

## Đường ống RAG V4, tìm kiếm web chính thức và xử lý tài liệu hồ sơ

Toàn bộ luồng xử lý một câu hỏi từ lúc trình duyệt gửi lên cho tới khi phát luồng NDJSON và mở ngăn bằng chứng được thiết kế thành chín chặng khép kín trên Sơ đồ 2.3.

:::figure
kind: diagram
file: ch2-03-pipeline-rag-v4-truy-xuat-kiem-chung.png
caption: "Sơ đồ 2.3. Đường ống RAG V4 từ tiền kiểm duyệt đến phát luồng NDJSON và kiểm chứng bằng chứng"
:::

### Mười ba giai đoạn xử lý, kiểm duyệt, cache và truy hồi lai V3

Ở cấp độ thực thi chi tiết bên trong bộ điều phối, mỗi lượt hỏi đáp đi qua 13 giai đoạn kiểm soát chặt chẽ mô tả tại Bảng 2.3.

:::table
caption: Bảng 2.3. Mười ba giai đoạn xử lý một lượt hỏi đáp trong tuyến VietLex V4
col_widths_ratio: [0.22, 0.34, 0.44]
| Giai đoạn | Thành phần xử lý chính | Kết quả đầu ra và cơ chế bảo vệ |
|---|---|---|
| 1. Kiểm duyệt đầu vào | NeMo Guardrails chế độ bắt buộc (`enforce`, timeout `75,0s`) kèm tự kiểm fallback | Từ chối sớm lời chào phi pháp lý hoặc câu hỏi độc hại trước khi gọi truy hồi tốn phí |
| 2. Cache kiểm duyệt | Bộ nhớ đệm `GuardedAnswerCache` (dung lượng `256` mục) gắn dấu vân tay pipeline SHA-256 | Chỉ trả câu trả lời đã kiểm duyệt cho câu hỏi tĩnh ổn định; tự động bỏ qua câu hỏi thời hiệu hoặc yêu cầu tra cứu mới |
| 3. Tiền xử lý truy vấn | Bộ chuẩn hóa Unicode NFC, nhận diện năm lịch sử và phân loại ý định | Mặc định tắt viết lại truy vấn suy đoán tự do để tránh làm lệch số hiệu văn bản gốc |
| 4. Truy hồi lai Qdrant V3 | Tìm song song Dense 1024d và Sparse BM25 trên Qdrant V3 | Lấy ứng viên với `prefetch_limit = max(20, 4*limit)` rồi hợp nhất RRF + DBSF |
| 5. Xếp hạng hiệu lực | Hàm tái xếp hạng hậu hợp nhất theo trạng thái hiệu lực, cấp văn bản và năm ban hành | Đẩy lùi văn bản `superseded` nếu người dùng không hỏi rõ năm lịch sử của văn bản đó |
| 6. Mở rộng Điều Supabase | Đọc toàn Điều trên Supabase tối đa `3` văn bản trong trần `5,0s` | Bắt buộc kiểm khớp SHA-256 trước khi đọc Khoản lân cận hoặc nhóm định lượng thời hạn |
| 7. Lọc chất lượng & tình huống | Đánh giá độ liên quan thực tế theo bối cảnh câu hỏi pháp lý | Ghi nhận thống kê số đoạn bị loại tại hai pha `quality_filtered` và `situation_filtered` |
| 8. Cứu văn bản gốc | Cơ chế `rescue_primary_law_evidence` theo chủ đề và văn bản nền | Tự động kéo bổ sung Bộ luật/Nghị định gốc nếu truy hồi lai đầu tiên bị nhiễu thông tư |
| 9. Bổ trợ nguồn web chính thức | Tìm kiếm web hai tầng qua dịch vụ Tavily | Tầng 1 chỉ chấp nhận `.gov.vn` (loại trang tin/dự thảo); tầng 2 chỉ dùng làm gợi ý tìm nguồn gốc |
| 10. Đánh giá công cụ kỳ vọng | Kiểm tra `assess_expected_instruments` và chuỗi sự kiện hiệu lực | Đảm bảo đủ luật mẹ và nghị định hướng dẫn trước khi chuyển sang sinh văn bản |
| 11. Định tuyến 6 nhà cung cấp AI | Bộ định tuyến `direct_llm` luân chuyển qua 6 dịch vụ mô hình lớn | Bảo đảm độ sẵn sàng cao khi một nhà cung cấp gặp giới hạn tốc độ RPM/TPM |
| 12. Kiểm chứng Điều/Khoản | Bộ sửa tất định `CitationClauseGuard` sau khi sinh | Tự động đối khớp và sửa lại số Khoản sai hoặc gỡ bỏ trích dẫn văn bản không có căn cứ |
| 13. Kiểm duyệt đầu ra & NDJSON | NeMo Output Rail và trình phát luồng sự kiện NDJSON | Chặn câu trả lời mâu thuẫn hoặc chưa đủ căn cứ trước khi ghi phiên và đẩy ra trình duyệt |
:::

Khi thực hiện bước 4 (Truy hồi lai Qdrant V3), hệ thống xác định giới hạn ứng viên nội bộ `internal_limit = max(limit, min(prefetch_limit, 12))` (trong đó `prefetch_limit = max(20, 4 * limit)`), thu xếp hạng thứ tự riêng từ hai nhánh RRF (hằng số làm trơn k = 60) [@cormack-2009-rrf] và DBSF. Nếu một ứng viên vắng mặt ở một trong hai danh sách, thứ hạng thiếu được gán bằng `missing_rank = internal_limit + 1`. Điểm hợp nhất lai cơ sở được tính theo công thức:

:::equation
number: (2.4)
text: "Score_hybrid(d) = 0,5 / (60 + rank_RRF(d)) + 0,5 / (60 + rank_DBSF(d))"
:::

### Xếp hạng hiệu lực pháp lý, mở rộng Điều xác thực SHA-256 và cứu văn bản gốc

Để ưu tiên đúng văn bản hiện hành có thẩm quyền cao hơn mà vẫn cho phép tra cứu lịch sử khi người dùng nêu rõ năm ban hành, VietLex áp dụng hàm điều chỉnh điểm `_apply_validity_and_recency_ranking` trên mỗi ứng viên d có `doc_year`, bậc thẩm quyền r_norm(d) ∈ {1..6} (với Hiến pháp = 6, Bộ luật = 5, Luật = 4, Pháp lệnh/Nghị quyết Ủy ban Thường vụ Quốc hội = 3, Nghị định/Nghị quyết Chính phủ = 2, Thông tư = 1) và cờ hiệu lực `superseded`:

:::equation
number: (2.5)
text: "Score_final(d) = penalty(d) + 10^-5·r_norm(d) + 2×10^-6·clamp(year(d) - 2000, 0, 30)/30"
:::

Trong đó thành phần `penalty(d)` nhận giá trị `0,25 * Score_hybrid(d) - 0,01` nếu văn bản đang ở trạng thái `superseded` **và** năm `doc_year(d)` không nằm trong tập năm lịch sử mà câu hỏi yêu cầu trực tiếp; ngược lại `penalty(d) = Score_hybrid(d)`. Công thức này bảo đảm văn bản còn hiệu lực luôn thắng áp đảo văn bản cũ ngay cả khi điểm tương đồng từ vựng gần nhau, trong khi trọng số bậc thang 10^-5 và 2 × 10^-6 phân tách tinh tế các văn bản cùng trạng thái theo thứ bậc Hiến pháp/Bộ luật/Luật và độ mới của năm ban hành [@vn_bhvbqppl2015].

Sau bước xếp hạng, pipeline chuyển sang mở rộng ngữ cảnh và kiểm chứng toàn vẹn theo Thuật toán 2.2.

:::algorithm
title: "Thuật toán 2.2. Mở rộng toàn Điều có xác thực SHA-256 và cứu văn bản gốc (V3 Expansion & Rescue)"
Đầu vào: Danh sách ứng viên top-k sau Score_final, ngân sách max_documents = 3, timeout = 5,0s
1. Duyệt các văn bản ứng viên đầu bảng (tối đa 3 văn bản, ngắt an toàn nếu vượt quá 5,0 giây).
2. Với mỗi cặp (document_id, content_sha256) nhận từ Qdrant payload:
3.   Truy vấn bản ghi toàn văn từ Supabase (hoặc kho SQLite dự phòng nếu cục bộ).
4.   Tính sha256(full_text); nếu KHÁC với content_sha256 trên payload: BỎ QUA mở rộng (fail-closed).
5.   Nếu khớp: trích thêm các Khoản anh em cùng Điều, tiêu đề Điều đầy đủ hoặc các đoạn chứa ngưỡng định lượng (thời hạn/mức phạt).
6. Chạy bộ lọc quality_filtered và matches_legal_situation để loại đoạn lạc bối cảnh (VD: câu hỏi hợp đồng thương mại vs dân sự).
7. Nếu chủ đề trọng yếu (Lao động, BHXH, Dân sự, Đất đai, Giao thông) thiếu văn bản quy phạm cấp Luật/Nghị định gốc:
8.   Kích hoạt rescue_primary_law_evidence để bổ sung điều khoản trụ cột tương ứng vào tập ngữ cảnh.
Đầu ra: Ngữ cảnh hợp lệ tối đa 16 khối / 8 nguồn / 8.000 token (chế độ đọc sâu DEEP_READING).
:::

### Bổ trợ web chính thức hai tầng, định tuyến 6 LLM và kiểm chứng Điều/Khoản

Khi câu hỏi liên quan tới quy định mới ban hành (ví dụ Nghị định số 293/2025/NĐ-CP về lương tối thiểu vùng hiệu lực từ 01/01/2026) hoặc văn bản ngoài kho nội bộ 6.541 tài liệu, luồng `DEEP_READING` dành ngân sách tổng `60 giây` (`15s` khám phá truy vấn với tối đa `5` câu tìm kiếm và `40s` tải/đọc trang) gọi dịch vụ Tavily qua lớp lọc tên miền hai tầng chặt chẽ:

- **Tầng 1 (`official_primary`)**: Chỉ chấp nhận các cổng thông tin điện tử chính thức thuộc tên miền `.gov.vn`, nhưng chủ động loại trừ các trang tin tức/cổng thông cáo không mang văn bản quy phạm gốc (như `baochinhphu.vn`) và các trang lấy ý kiến dự thảo (`duthao.*`).
- **Tầng 2 (`legal_discovery_pivot`)**: Các trang tổng hợp pháp luật uy tín như `thuvienphapluat.vn` hoặc `luatvietnam.vn` chỉ được phép dùng làm nguồn gợi ý số hiệu văn bản mới để tìm ngược lại văn bản gốc trên Tầng 1, tuyệt đối không trích dẫn trực tiếp như nguồn quy phạm độc lập.

Phần sinh câu trả lời sử dụng bộ định tuyến 6 nhà cung cấp (`Vertex gemini-3.5-flash`, `Gemini gemini-2.5-flash` / `gemini-2.5-flash-lite`, `Groq qwen/qwen3.8-27b` / `openai/gpt-oss-20b`, `OpenRouter meta-llama/llama-3.3-70b-instruct`, `NVIDIA NIM` và `OmniGate`), theo dõi token thực đo (`input`, `output`, `thinking`) theo từng trace tương tác. Đặc biệt, ngay sau khi luồng sinh hoàn tất và trước khi kết luận gửi xuống trình duyệt, chuỗi văn bản trả lời đi qua bước hậu kiểm tất định theo Thuật toán 2.3 để loại trừ ảo giác trích dẫn Khoản/Điều [@doi-10-18653-v1-2024-nllp-1-14].

:::algorithm
title: "Thuật toán 2.3. Kiểm tra và hiệu đính trích dẫn Điều, Khoản xác định (Citation Clause Guard)"
Đầu vào: Văn bản trả lời thô (answer_text), Tập đoạn chứng cứ đã kiểm chứng (evidences)
1. Trích xuất toàn bộ cặp trích dẫn dạng (Khoản c, Điều a, Văn bản D) xuất hiện trong answer_text.
2. Thực thi drop_ungrounded_document_citations:
3.   Nếu số hiệu văn bản D không tồn tại trong evidences: đánh dấu trích dẫn không có căn cứ và gỡ bỏ/thay bằng từ chối trung thực.
4. Thực thi correct_clause_citations:
5.   Với mỗi trích dẫn nêu con số định lượng X (VD: 60 ngày, 03 năm, 85%) gắn với Khoản c thuộc Điều a của D:
6.     Tìm tất cả các Khoản thuộc cùng Điều a trong D có chứa chính xác định lượng X.
7.     Nếu duy nhất đúng 1 Khoản c* chứa định lượng X và c* != c:
8.       Thay thế tự động số Khoản c thành c* kèm ghi nhận vào nhật ký kỹ thuật của phiên.
9. Đẩy câu trả lời đã hiệu đính qua NeMo Output Rail (timeout 75s) trước khi kết thúc luồng NDJSON.
Đầu ra: Câu trả lời sạch ký hiệu LaTeX dư, chuẩn Unicode NFC và nhất quán 100% Điều/Khoản với chứng cứ.
:::

### Không gian hồ sơ nghiên cứu, worker cô lập và so sánh Redline

Trong khu vực Người dùng đã đăng nhập (Hồ sơ nghiên cứu luật sư), VietLex bổ sung hai công cụ xử lý chuyên sâu có kiểm soát tài nguyên nghiêm ngặt:

- **Tìm kiếm web nghiên cứu sâu theo hồ sơ (`FreeWebResearchService`)**: Áp dụng tổng ngân sách `180 giây` chia ba pha (`60s` khám phá truy vấn, `105s` đọc và tách đoạn, `15s` lưu bằng chứng), tối đa `5` truy vấn, độ đồng thời `2`, đọc tối đa `3` URL và giới hạn `5` trang đầu mỗi tệp PDF.
- **Worker bóc tách tài liệu cá nhân (`DocumentWorker`)**: Tệp hợp đồng hoặc dự thảo do người dùng tải lên được giới hạn kích thước `<= 20 MB` và `<= 200 trang`. Quá trình đọc cấu trúc danh sách đánh số tự động và bảng biểu trong DOCX/PDF (chế độ không OCR đối với PDF scan) được đẩy sang tiến trình con cô lập giới hạn trần **256 MiB RAM** và thời gian chạy tối đa **15 giây** để không bao giờ gây treo máy chủ web chính khi gặp tệp lớn bất thường.
- **So sánh phiên bản Redline và xuất bàn giao**: Thuật toán `SequenceMatcher` đối chiếu nội dung từng từ giữa hai phiên bản điều khoản (trần `100 điều` và `250.000 ký tự`) đánh dấu đoạn xóa và đoạn thêm mới; đồng thời kết xuất bản ghi nhớ pháp lý ra tệp `.docx` khổ A4 chuẩn Nghị định số 30/2020/NĐ-CP [@vn_nd30_2020] kèm phụ lục nguồn trích dẫn đã lưu.

## Phân tích và thiết kế hướng đối tượng UML

Kế thừa kiến trúc phân tầng và các đường ống xử lý ở trên, phần này trình bày trọn vẹn bộ mô hình phân tích và thiết kế hướng đối tượng theo chuẩn UML: sơ đồ phân rã kiến trúc giao diện (4 sơ đồ), sơ đồ luồng chính (3 sơ đồ), sơ đồ lớp tách đôi tăng độ nét (2 sơ đồ), sơ đồ ca sử dụng kèm bảng đặc tả (3 sơ đồ), sơ đồ hoạt động (3 sơ đồ), sơ đồ tuần tự mở rộng khổ ngang đầy đủ (3 sơ đồ) và sơ đồ trạng thái (3 sơ đồ).

### Sơ đồ phân rã màn hình và nhóm chức năng

Sơ đồ 2.4 tổng hợp cấu trúc 27 màn hình của toàn hệ thống thành ba phân hệ rõ rệt, làm nền tảng ánh xạ 1:1 sang 27 sơ đồ thiết kế màn hình ở mục 2.6 và 27 ảnh chụp kiểm thử trực tiếp ở Chương 3.

:::figure
kind: diagram
file: ch2-04-so-do-phan-ra-he-thong-giao-dien.png
caption: "Sơ đồ 2.4. Sơ đồ phân rã tổng thể 27 màn hình theo ba phân hệ chức năng của VietLex"
:::

Đi sâu vào từng khu vực người dùng, Sơ đồ 2.5 mô tả phân rã khu vực Công khai và Tra cứu gồm ba cụm hỏi đáp, tra cứu văn bản 3 cột và hiệu lực – đánh giá (bảo đảm toàn bộ route công khai trả trạng thái hoạt động bình thường); Sơ đồ 2.6 mô tả phân rã khu vực Tài khoản và Hồ sơ nghiên cứu; và Sơ đồ 2.7 mô tả phân rã 11 chức năng quản trị vận hành.

:::figure
kind: diagram
file: uml-01-phan-ra-man-hinh-khach.png
caption: "Sơ đồ 2.5. Sơ đồ phân rã màn hình khu vực công khai, hỏi đáp và tra cứu pháp luật"
:::

:::figure
kind: diagram
file: uml-02-phan-ra-man-hinh-tai-khoan-ho-so.png
caption: "Sơ đồ 2.6. Sơ đồ phân rã màn hình tài khoản và không gian hồ sơ nghiên cứu"
:::

:::figure
kind: diagram
file: uml-03-phan-ra-man-hinh-quan-tri.png
caption: "Sơ đồ 2.7. Sơ đồ phân rã màn hình khu vực quản trị vận hành hệ thống"
:::

### Sơ đồ luồng chính các phân hệ nghiệp vụ

Ba luồng tương tác xương sống của người dùng được khái quát qua Sơ đồ 2.8 (hỏi đáp đa lượt và đối chiếu bằng chứng trên trang chủ), Sơ đồ 2.9 (tra cứu siêu dữ liệu/toàn văn, đọc văn bản 3 cột và đối chiếu hiệu lực) và Sơ đồ 2.10 (chu trình làm việc 4 bước trong Hồ sơ nghiên cứu luật sư).

:::figure
kind: diagram
file: uml-04-luong-chinh-hoi-dap.png
caption: "Sơ đồ 2.8. Sơ đồ luồng chính hỏi đáp pháp luật có kiểm chứng trên trang chủ"
:::

:::figure
kind: diagram
file: uml-05-luong-chinh-tra-cuu-doc.png
caption: "Sơ đồ 2.9. Sơ đồ luồng chính tra cứu, đọc văn bản ba cột và tra cứu hiệu lực"
:::

:::figure
kind: diagram
file: uml-06-luong-chinh-ho-so-nghiencuu.png
caption: "Sơ đồ 2.10. Sơ đồ luồng chính quy trình bốn bước trong hồ sơ nghiên cứu"
:::

### Mô hình lớp hệ thống

Để khắc phục hiện tượng nhồi nhét quá nhiều lớp vào một hình khiến chữ bị nhỏ khi in khổ A4, mô hình lớp của VietLex được tách rõ thành hai sơ đồ chuyên biệt: Sơ đồ 2.11 đặc tả bảy lớp thuộc cụm truy hồi RAG, mở rộng Điều và kiểm chứng câu trả lời; Sơ đồ 2.12 đặc tả bảy lớp thuộc cụm quản lý hồ sơ nghiên cứu, worker bóc tách tài liệu, so sánh Redline và quản trị phiên/hiệu lực.

:::figure
kind: diagram
file: uml-07-lop-truy-hoi-va-kiem-chung.png
caption: "Sơ đồ 2.11. Sơ đồ lớp nhóm dịch vụ truy hồi RAG, mở rộng Điều và kiểm chứng bằng chứng"
:::

:::figure
kind: diagram
file: uml-08-lop-ho-so-van-ban-va-phien.png
caption: "Sơ đồ 2.12. Sơ đồ lớp nhóm dịch vụ hồ sơ nghiên cứu, xử lý tài liệu và quản lý phiên"
:::

Trên hai sơ đồ lớp, tầng điều phối (`RagPipelineOrchestrator` và `ResearchWorkspaceService`) chỉ nắm giữ giao diện trừu tượng và các tham số ngân sách cố định (`retrieval_limit = 12`, `deep_reading_budget_s = 60`, `max_ram_mib = 256`, `total_budget_s = 180`), tách biệt hoàn toàn trách nhiệm giữa truy xuất vector, xác thực mã băm SHA-256, bóc tách tệp tiến trình con và ghi nhật ký kiểm toán quản trị.

### Các sơ đồ ca sử dụng và đặc tả chi tiết

Hệ thống phục vụ ba tác nhân với ranh giới quyền hạn rõ ràng: Khách truy cập (Sơ đồ 2.13, gồm 7 ca sử dụng UC-01 đến UC-07), Người dùng đã đăng nhập kế thừa toàn bộ quyền Khách và mở rộng thêm quản lý phiên/hồ sơ/nghiên cứu web/tài liệu cá nhân (Sơ đồ 2.14, UC-08 đến UC-14), và Quản trị viên toàn quyền vận hành hệ thống và Sổ hiệu lực dùng chung (Sơ đồ 2.15, UC-15 đến UC-21).

:::figure
kind: diagram
file: uml-09-use-case-khach.png
caption: "Sơ đồ 2.13. Sơ đồ ca sử dụng (Use Case) của tác nhân Khách truy cập"
:::

:::figure
kind: diagram
file: uml-10-use-case-nguoi-dung.png
caption: "Sơ đồ 2.14. Sơ đồ ca sử dụng (Use Case) của tác nhân Người dùng đã đăng nhập"
:::

:::figure
kind: diagram
file: uml-11-use-case-quan-tri-vien.png
caption: "Sơ đồ 2.15. Sơ đồ ca sử dụng (Use Case) của tác nhân Quản trị viên hệ thống"
:::

Bảng 2.4 trình bày đặc tả kịch bản chi tiết gồm điều kiện tiên quyết, luồng chính và hậu điều kiện cho sáu ca sử dụng đại diện quan trọng nhất của ba tác nhân.

:::table
caption: Bảng 2.4. Đặc tả kịch bản sáu ca sử dụng đại diện qua ba nhóm tác nhân
col_widths_ratio: [0.14, 0.22, 0.36, 0.28]
| Mã UC | Tác nhân & Điều kiện | Luồng sự kiện chính | Ngoại lệ & Hậu điều kiện |
|---|---|---|---|
| UC-01 / UC-02 | Khách hoặc Người dùng; có định danh phiên hợp lệ | Nhập câu hỏi -> NeMo kiểm duyệt đầu vào -> Truy hồi lai V3 + Supabase SHA-256 -> Sinh câu trả lời phát NDJSON -> Bấm mở Ngăn bằng chứng xem nguyên văn Điều/Khoản | Nếu vượt quota trả HTTP 429; nếu hỏi điều luật giả định (O02) hệ thống từ chối trung thực và gợi ý điều khoản liên quan thật |
| UC-05 / UC-06 | Khách hoặc Người dùng; tra cứu trên kho 6.541 VB | Chọn tìm siêu dữ liệu hoặc toàn văn -> Mở trình đọc 3 cột lọc nhanh Chương/Điều -> Kiểm tra chuỗi sự kiện hiệu lực theo ngày hoặc ghim điều khoản sang hồ sơ | Văn bản chưa đồng bộ registry hiển thị rõ nhãn chưa xác minh; mọi trích dẫn giữ chuẩn Unicode NFC |
| UC-10 | Người dùng đã đăng nhập, chủ sở hữu hồ sơ | Chọn tệp DOCX/PDF (`<= 20 MB`, `<= 200` trang) -> Đẩy vào Worker tiến trình con (`256 MiB / 15s`) -> Tách mục lục điều khoản và bảng biểu -> Lưu vào danh sách tài liệu hồ sơ | Tệp vượt trần hoặc PDF scan không chứa lớp chữ bị từ chối an toàn có thông báo lý do; không gây rò bộ nhớ máy chủ |
| UC-11 | Người dùng đã đăng nhập; còn ngân sách web | Nhập câu hỏi hoặc tối đa 3 URL HTTPS -> Kiểm soát tổng ngân sách `180s` -> Lọc cổng `.gov.vn` -> Bóc trích đoạn có số trang -> Lưu bằng chứng hoặc bấm Hủy giữa chừng | Người dùng bấm Hủy sẽ dừng gọn các luồng đọc tiếp theo và giữ nguyên trạng thái lịch sử không làm hỏng hồ sơ |
| UC-16 | Quản trị viên (`role = admin`), phiên đăng nhập hợp lệ | Mở danh sách 6 nhà cung cấp AI -> Kiểm tra kết nối trực tiếp từng mô hình hoặc đổi ưu tiên định tuyến -> Hệ thống cập nhật cấu hình vận hành và ghi log | Khách nhận HTTP 401; User thường nhận HTTP 403 trước khi vào được hàm xử lý quản trị |
| UC-20 | Quản trị viên (`role = admin`), có hồ sơ đã đối chiếu | Kiểm tra bản duyệt chuỗi sự kiện hiệu lực chờ công bố -> Bấm Công bố bản duyệt hoặc Thu hồi khỏi tra cứu công khai -> Ghi bắt buộc vào `admin_audit_logs` | Mọi thay đổi đều lưu vết thời gian UTC, mã quản trị viên và đối tượng tác động phục vụ kiểm toán |
:::

### Các sơ đồ hoạt động (Activity Diagrams)

Để làm rõ từng nhánh rẽ điều kiện và phân định trách nhiệm giữa trình duyệt, bộ điều phối V4 và cụm lưu trữ/mô hình AI, Sơ đồ 2.16 sử dụng ba làn bơi (swimlane) cho quy trình hỏi đáp và đối chiếu nguồn chính thức; Sơ đồ 2.17 mô tả nhánh rẽ tra cứu toàn văn trên Qdrant Body Search so với lọc siêu dữ liệu trên Supabase; và Sơ đồ 2.18 mô tả quy trình nghiên cứu web chính thức có bóc tách tài liệu trong hồ sơ.

:::figure
kind: diagram
file: uml-12-hoat-dong-hoi-dap.png
caption: "Sơ đồ 2.16. Sơ đồ hoạt động ba làn bơi của luồng hỏi đáp và đối chiếu nguồn"
:::

:::figure
kind: diagram
file: uml-13-hoat-dong-tra-cuu-hieu-luc.png
caption: "Sơ đồ 2.17. Sơ đồ hoạt động tra cứu toàn văn, siêu dữ liệu và hiệu lực pháp lý"
:::

:::figure
kind: diagram
file: uml-14-hoat-dong-nghien-cuu-web.png
caption: "Sơ đồ 2.18. Sơ đồ hoạt động nghiên cứu web chính thức và bóc tách tài liệu trong hồ sơ"
:::

### Các sơ đồ tuần tự (Sequence Diagrams)

Ba kịch bản trao đổi thông điệp theo trục thời gian được đặc tả ở Sơ đồ 2.19 (tương tác 6 đối tượng phát luồng hỏi đáp NDJSON kèm kiểm duyệt NeMo và sửa Khoản), Sơ đồ 2.20 (tương tác tra cứu 4 đối tượng kết nối Qdrant Body Index với trình đọc Supabase) và Sơ đồ 2.21 (khổ ngang rộng 1.640 px thể hiện trọn vẹn quy trình khởi chạy, kiểm soát ngân sách `180s`, tách tài liệu và hủy bất đồng bộ của tác vụ nghiên cứu web).

:::figure
kind: diagram
file: uml-15-tuan-tu-hoi-dap-ndjson.png
caption: "Sơ đồ 2.19. Sơ đồ tuần tự xử lý yêu cầu hỏi đáp và phát luồng NDJSON"
:::

:::figure
kind: diagram
file: uml-16-tuan-tu-tra-cuu-doc.png
caption: "Sơ đồ 2.20. Sơ đồ tuần tự tra cứu toàn văn, mở trình đọc ba cột và kiểm tra hiệu lực"
:::

:::figure
kind: diagram
file: uml-17-tuan-tu-nghien-cuu-web.png
caption: "Sơ đồ 2.21. Sơ đồ tuần tự khởi chạy, kiểm soát ngân sách và hủy tác vụ nghiên cứu web"
:::

### Các sơ đồ trạng thái (State Machine Diagrams)

Các máy trạng thái giúp kiểm soát vòng đời phía trình duyệt và tiến trình nền gồm: Sơ đồ 2.22 (trạng thái phiên hỏi đáp trên trình duyệt: sẵn sàng, đang phát luồng NDJSON, hoàn tất dẫn nguồn, người dùng bấm dừng hoặc rơi vào giới hạn 429/lỗi mạng cho phép thử lại), Sơ đồ 2.23 (trạng thái lượt nghiên cứu web bất đồng bộ: chờ thực thi, tìm nguồn `.gov.vn`, đọc/bóc tách subprocess, hoàn tất, đã hủy hoặc hết ngân sách), và Sơ đồ 2.24 (trạng thái tài khoản và phiên đăng nhập kèm chuyển tiếp xác minh email, vô hiệu hóa và thu hồi toàn bộ phiên cũ khi đặt lại mật khẩu).

:::figure
kind: diagram
file: uml-18-trang-thai-phien-hoi-dap.png
caption: "Sơ đồ 2.22. Sơ đồ trạng thái yêu cầu hỏi đáp phía trình duyệt"
:::

:::figure
kind: diagram
file: uml-19-trang-thai-nghien-cuu-web.png
caption: "Sơ đồ 2.23. Sơ đồ trạng thái lượt nghiên cứu web chính thức bất đồng bộ"
:::

:::figure
kind: diagram
file: uml-20-trang-thai-tai-khoan-phien.png
caption: "Sơ đồ 2.24. Sơ đồ trạng thái tài khoản, xác minh email và phiên đăng nhập"
:::

## Thiết kế giao diện hệ thống (27 sơ đồ màn hình)

Để bảo đảm thiết kế kiến trúc giao diện bám sát đầy đủ mọi màn hình thực tế của ứng dụng và tách biệt rạch ròi giữa bản vẽ thiết kế trắng đen (Chương 2) với ảnh chụp vận hành trực tiếp trên trình duyệt thật (Chương 3), phần này đặc tả toàn bộ **27 màn hình** của VietLex chia đúng theo ba phân hệ chức năng.

### Nhóm giao diện công khai, hỏi đáp và tra cứu (8 màn hình)

Nhóm công khai gồm 8 màn hình phục vụ hỏi đáp trực tuyến, đối chiếu bằng chứng, tìm kiếm văn bản theo hai cơ chế và đọc toàn văn bản pháp luật:

- **Trang chủ hỏi đáp và kết quả đối chiếu bằng chứng (Sơ đồ 2.25 – Sơ đồ 2.26)**: Bố cục gồm thanh điều hướng trên cùng (nút chuyển nhanh sang tìm văn bản, hiệu lực, Evaluation Lab, hồ sơ, đăng nhập), thanh bên trái liệt kê các phiên hội thoại gần đây kèm ô tìm kiếm tiêu đề và nút tạo phiên mới, ở giữa là vùng câu hỏi gợi ý theo bốn chủ đề thực tiễn hoặc chuỗi bong bóng hỏi đáp đa lượt kèm thanh tiến trình NDJSON trực quan, nút mở Ngăn bằng chứng pháp lý, nút Lưu vào hồ sơ và nút Đánh giá Hữu ích/Chưa tốt. Khi bấm mở bằng chứng, ngăn trượt bên phải hiển thị tiêu đề nguồn, trạng thái hiệu lực, năm ban hành và nguyên văn điều khoản đã chuẩn hóa Unicode NFC.

:::figure
kind: diagram
file: scr-01-trang-chu-hoi-dap.png
caption: "Sơ đồ 2.25. Sơ đồ màn hình trang chủ hỏi đáp pháp luật và thanh điều hướng hội thoại"
:::

:::figure
kind: diagram
file: scr-02-ket-qua-va-ngan-bang-chung.png
caption: "Sơ đồ 2.26. Sơ đồ màn hình kết quả trả lời pháp lý, tiến trình luồng và ngăn kéo bằng chứng"
:::

- **Trang tra cứu siêu dữ liệu và tra cứu toàn văn điều khoản (Sơ đồ 2.27 – Sơ đồ 2.28)**: Giao diện dùng thanh chuyển chế độ hai nút để chọn tìm theo Siêu dữ liệu trên Supabase (hỗ trợ lọc kết hợp số hiệu văn bản, loại văn bản, cơ quan ban hành, ngày hiệu lực và lĩnh vực) hoặc tìm Toàn văn trong thân điều khoản trên Qdrant Body Search (hỗ trợ khớp cụm từ chính xác, nổi bật đoạn trích chứa từ khóa và nút Sao chép trích dẫn trực tiếp).

:::figure
kind: diagram
file: scr-03-tra-cuu-sieu-du-lieu.png
caption: "Sơ đồ 2.27. Sơ đồ màn hình tra cứu văn bản pháp luật theo siêu dữ liệu và bộ lọc đa tiêu chí"
:::

:::figure
kind: diagram
file: scr-04-tra-cuu-toan-van.png
caption: "Sơ đồ 2.28. Sơ đồ màn hình tra cứu toàn văn nội dung điều khoản và sao chép trích dẫn"
:::

- **Trình đọc toàn văn ba cột, tra cứu hiệu lực, Evaluation Lab và trang pháp lý (Sơ đồ 2.29 – Sơ đồ 2.32)**: Trình đọc toàn văn văn bản chia màn hình thành ba cột cân đối: cột trái cố định rộng 230 px chứa mục lục toàn bộ Chương/Điều kèm ô lọc nhanh theo từ khóa; cột giữa hiển thị nội dung đầy đủ từng Điều, Khoản dễ đọc; cột phải chứa bộ nút thao tác đối chiếu hiệu lực, sao chép dẫn chiếu/liên kết, ghim thẳng điều đang đọc vào Hồ sơ nghiên cứu và khung tóm tắt sự kiện hiệu lực đã công bố. Trang tra cứu hiệu lực cho phép nhập số hiệu cùng mốc ngày cần xét để truy lịch sử ban hành, sửa đổi và thay thế từ Registry chung. Phòng Evaluation Lab công bố minh bạch thông số đánh giá tự động và nút mở xem từng lượt câu hỏi thực nghiệm, bên cạnh hai trang Quyền riêng tư và Điều khoản sử dụng dịch vụ.

:::figure
kind: diagram
file: scr-05-trinh-doc-van-ban-ba-cot.png
caption: "Sơ đồ 2.29. Sơ đồ màn hình trình đọc toàn văn văn bản pháp luật ba cột"
:::

:::figure
kind: diagram
file: scr-06-tra-cuu-hieu-luc.png
caption: "Sơ đồ 2.30. Sơ đồ màn hình tra cứu sự kiện và chuỗi lịch sử hiệu lực văn bản"
:::

:::figure
kind: diagram
file: scr-07-phong-danh-gia-chat-luong.png
caption: "Sơ đồ 2.31. Sơ đồ màn hình phòng công bố kết quả đánh giá chất lượng công khai"
:::

:::figure
kind: diagram
file: scr-08-thong-tin-phap-ly-dich-vu.png
caption: "Sơ đồ 2.32. Sơ đồ màn hình thông tin pháp lý dịch vụ gồm quyền riêng tư và điều khoản sử dụng"
:::

### Nhóm giao diện tài khoản và hồ sơ nghiên cứu (8 màn hình)

Nhóm Tài khoản và Hồ sơ nghiên cứu gồm 8 màn hình phục vụ xác thực người dùng, quản lý không gian làm việc luật sư bốn bước, bóc tách tài liệu cá nhân và biên tập báo cáo bàn giao:

- **Đăng nhập, quota demo, đăng ký và khôi phục mật khẩu (Sơ đồ 2.33 – Sơ đồ 2.34)**: Các biểu mẫu tài khoản đều tích hợp thẻ ẩn chống giả mạo CSRF, hiển thị thông tin hạn mức demo hàng ngày ở khung bên cạnh và tách rõ các luồng đăng ký (kiểm tra trùng email qua unique index), xác minh email (được điều khiển tắt an toàn khi chạy kiểm thử tự động), gửi hướng dẫn khôi phục và đặt lại mật khẩu kèm thu hồi tự động các phiên cũ.

:::figure
kind: diagram
file: scr-09-dang-nhap-tai-khoan.png
caption: "Sơ đồ 2.33. Sơ đồ màn hình đăng nhập hệ thống và thẻ theo dõi quota demo"
:::

:::figure
kind: diagram
file: scr-10-dang-ky-va-khoi-phuc.png
caption: "Sơ đồ 2.34. Sơ đồ màn hình đăng ký tài khoản mới, xác minh email và khôi phục mật khẩu"
:::

- **Danh sách hồ sơ, chi tiết tiến độ 4 bước, tài liệu cá nhân và bảng bằng chứng (Sơ đồ 2.35 – Sơ đồ 2.37)**: Màn hình danh sách cô lập dữ liệu hoàn toàn theo `(user_id, client_id)`. Khi mở một hồ sơ, thanh bên điều hướng chia theo 4 giai đoạn công việc (Thu thập căn cứ -> Đối chiếu nguồn -> Rà soát tài liệu -> Hoàn tất báo cáo), vùng trung tâm bố trí bảng quản lý tài liệu cá nhân (hiển thị danh sách điều khoản và bảng biểu bóc từ DOCX/PDF qua worker 256 MiB / 15 giây) cạnh Bảng Bằng chứng đã ghim cho phép ghi chú kiểm tra OCR hoặc điểm xung đột pháp lý.

:::figure
kind: diagram
file: scr-11-danh-sach-ho-so.png
caption: "Sơ đồ 2.35. Sơ đồ màn hình danh sách hồ sơ nghiên cứu cá nhân và biểu mẫu khởi tạo"
:::

:::figure
kind: diagram
file: scr-12-chi-tiet-ho-so-va-tien-do.png
caption: "Sơ đồ 2.36. Sơ đồ màn hình chi tiết hồ sơ nghiên cứu và quy trình điều tra bốn bước"
:::

:::figure
kind: diagram
file: scr-13-tai-lieu-ca-nhan-va-bang-chung.png
caption: "Sơ đồ 2.37. Sơ đồ màn hình quản lý tài liệu cá nhân, tách điều khoản và bảng bằng chứng"
:::

- **Công cụ nghiên cứu web, trình soạn báo cáo bàn giao và cài đặt tài khoản (Sơ đồ 2.38 – Sơ đồ 2.40)**: Màn hình công cụ nghiên cứu gom khối tra cứu web `.gov.vn` (hiển thị ngân sách 180 giây, nút Tạo kế hoạch, Chạy đọc nguồn và Hủy yêu cầu) cùng bốn thẻ phân tích (Kiểm chứng khẳng định tối đa 10 dòng, Dựng Timeline hiệu lực, Phân tích bản đọc có guard thiếu căn cứ và So sánh hai model). Màn hình hoàn thiện bàn giao kết hợp Bảng Phát hiện rà soát (Finding Board) và khối so sánh Redline hai phiên bản (trần 100 điều) với trình soạn thảo xuất bản chuẩn Nghị định 30/2020/NĐ-CP [@vn_nd30_2020]. Trang Cài đặt gom nút Đăng xuất, bảng thu hồi từng phiên `auth_sessions` và chức năng xóa toàn bộ dữ liệu hoặc xóa tài khoản.

:::figure
kind: diagram
file: scr-14-cong-cu-nghien-cuu-va-doi-chieu.png
caption: "Sơ đồ 2.38. Sơ đồ màn hình công cụ nghiên cứu web chính thức và kiểm chứng khẳng định"
:::

:::figure
kind: diagram
file: scr-15-trinh-soan-bao-cao-va-phat-hien.png
caption: "Sơ đồ 2.39. Sơ đồ màn hình trình soạn thảo báo cáo bàn giao, so sánh Redline và phát hiện rà soát"
:::

:::figure
kind: diagram
file: scr-16-cai-dat-tai-khoan-va-phien.png
caption: "Sơ đồ 2.40. Sơ đồ màn hình cài đặt tài khoản, quản lý phiên đăng nhập và xóa dữ liệu"
:::

### Nhóm giao diện quản trị vận hành (11 màn hình)

Phân hệ Quản trị vận hành dành riêng cho tài khoản mang vai trò `admin`, sử dụng thanh bên thống nhất 11 mục theo dõi toàn diện lưu lượng, chi phí token, cấu hình AI, nhật ký và kho dữ liệu:

- **Tổng quan vận hành, quản trị nhà cung cấp AI, nhật ký yêu cầu và kiểm toán (Sơ đồ 2.41 – Sơ đồ 2.44)**: Màn hình Tổng quan trình bày các thẻ KPI requests, lưu lượng 6 nhà cung cấp, cảnh báo admission và trạng thái kho 6.541 văn bản; màn hình Nhà cung cấp AI liệt kê trạng thái và cho phép kiểm thử kết nối/đổi ưu tiên qua 6 dịch vụ AI; màn hình Nhật ký requests hỗ trợ lọc theo trạng thái và mở trang chi tiết (`Admin Details Drilldown`) hiển thị từng lần gọi LLM (`input`, `output`, `thinking`, độ trễ) lẫn các lần gọi HTTP dịch vụ ngoài; màn hình Kiểm toán ghi vết mọi thao tác nhạy cảm của quản trị viên kèm mã request và dấu thời gian UTC.

:::figure
kind: diagram
file: scr-17-quan-tri-tong-quan.png
caption: "Sơ đồ 2.41. Sơ đồ màn hình tổng quan vận hành quản trị hệ thống VietLex Admin"
:::

:::figure
kind: diagram
file: scr-18-quan-tri-nha-cung-cap-ai.png
caption: "Sơ đồ 2.42. Sơ đồ màn hình quản trị cấu hình và kiểm thử sáu nhà cung cấp mô hình AI"
:::

:::figure
kind: diagram
file: scr-19-quan-tri-nhat-ky-yeu-cau.png
caption: "Sơ đồ 2.43. Sơ đồ màn hình nhật ký yêu cầu hệ thống và chi tiết lượt tương tác"
:::

:::figure
kind: diagram
file: scr-20-quan-tri-nhat-ky-kiem-toan.png
caption: "Sơ đồ 2.44. Sơ đồ màn hình nhật ký kiểm toán các hành động quản trị viên"
:::

- **Quản trị tài khoản, sổ hiệu lực chung, hàng đợi Corpus và phản hồi (Sơ đồ 2.45 – Sơ đồ 2.48)**: Trang Tài khoản cho phép tìm theo email và thực hiện thao tác bật/vô hiệu hóa, cấp/hạ quyền Admin và thu hồi phiên (bảng bọc trong khung cuộn ngang an toàn trên màn hình di động 390 px); trang Sổ đăng ký hiệu lực duyệt các bản đánh giá hiệu lực từ hồ sơ nghiên cứu để công bố hoặc thu hồi công khai; trang Hàng đợi Corpus giám sát chất lượng metadata của 518.255 hồ sơ với bộ nhớ đệm RAM theo dấu thời gian kho và ngưỡng timeout nâng lên 45 giây; trang Xử lý phản hồi kết nối trực tiếp đánh giá “Chưa tốt” của người dùng về mã Trace ID tương ứng.

:::figure
kind: diagram
file: scr-21-quan-tri-tai-khoan-nguoi-dung.png
caption: "Sơ đồ 2.45. Sơ đồ màn hình quản lý danh sách tài khoản, phân quyền RBAC và thu hồi phiên"
:::

:::figure
kind: diagram
file: scr-22-quan-tri-so-hieu-luc.png
caption: "Sơ đồ 2.46. Sơ đồ màn hình quản trị sổ đăng ký hiệu lực pháp luật dùng chung"
:::

:::figure
kind: diagram
file: scr-23-quan-tri-hang-doi-corpus.png
caption: "Sơ đồ 2.47. Sơ đồ màn hình giám sát chất lượng metadata và hàng đợi xử lý corpus"
:::

:::figure
kind: diagram
file: scr-24-quan-tri-xu-ly-phan-hoi.png
caption: "Sơ đồ 2.48. Sơ đồ màn hình xử lý phản hồi người dùng theo dấu truy vết Trace ID"
:::

- **Phân tích chất lượng/lỗi, thống kê usage thực đo và kiểm tra hệ thống/admission (Sơ đồ 2.49 – Sơ đồ 2.51)**: Ba màn hình phân tích chuyên sâu giúp quản trị viên theo dõi độ đầy đủ dữ liệu đánh giá Ragas, nhóm tối đa 30 loại lỗi theo từng bước xử lý, phân vị độ trễ end-to-end theo tác vụ, lượng token thực đo theo từng model/ngày (tuyệt đối không ước lượng giả định khi thiếu usage gốc từ nhà cung cấp), trạng thái sẵn sàng của bốn kho dịch vụ và danh sách các yêu cầu bị chặn tại lớp Admission/Quota.

:::figure
kind: diagram
file: scr-25-quan-tri-chat-luong-va-loi.png
caption: "Sơ đồ 2.49. Sơ đồ màn hình phân tích chất lượng đo lường, phân bố lỗi bước và độ trễ"
:::

:::figure
kind: diagram
file: scr-26-quan-tri-thong-ke-usage.png
caption: "Sơ đồ 2.50. Sơ đồ màn hình thống kê lưu lượng yêu cầu và lượng token thực đo theo dịch vụ"
:::

:::figure
kind: diagram
file: scr-27-quan-tri-he-thong-va-gioi-han.png
caption: "Sơ đồ 2.51. Sơ đồ màn hình giám sát tình trạng dịch vụ, môi trường và chặn tại Admission"
:::

## Thiết kế cơ sở dữ liệu đa kho

Kiến trúc lưu trữ đa kho của VietLex được mô hình hóa trực quan trên Sơ đồ thực thể kết hợp (ERD) ở Sơ đồ 2.52, thể hiện đầy đủ 4 bảng toàn văn trên Supabase PostgreSQL, 4 collection vector trên Qdrant Cloud và 9 collection nghiệp vụ vận hành trên MongoDB Atlas cùng các mối liên kết khóa ngoại (`FK`), chỉ mục duy nhất (`UK`), chỉ mục tự động hết hạn (`TTL`) và đối xứng đồng bộ `1:1:1 Parity`.

:::figure
kind: diagram
file: uml-21-erd-da-kho-vietlex.png
caption: "Sơ đồ 2.52. Sơ đồ thực thể kết hợp (ERD) cơ sở dữ liệu đa kho của hệ thống VietLex"
:::

Bảng 2.5 tổng hợp phân bố đối tượng theo ba kho dữ liệu đám mây. Cần ghi nhận minh bạch rằng trên cụm MongoDB Atlas vận hành hiện có tổng cộng 10 collection được tạo lập lịch sử, gồm **9 collection nghiệp vụ cốt lõi** trình bày chi tiết trong đồ án và 1 collection kế thừa trống (`0` bản ghi) không phục vụ bất kỳ luồng chức năng nào của V4 nên không đưa vào mô hình thiết kế dữ liệu nghiệp vụ (nhưng vẫn được giữ nguyên trạng khi kiểm tra bảo toàn `mongo_delta = 0` trong Chương 3). Tương tự, toàn bộ các chỉ mục BSON của MongoDB Atlas đều thu thập đầy đủ tên trường, khóa và TTL, trong khi kiểu BSON chi tiết từng tài liệu mẫu trên production được giữ trung thực ở trạng thái `NOT CAPTURED` vì chính sách quyền truy cập production từ chối đọc trực tiếp dữ liệu người dùng.

:::table
caption: Bảng 2.5. Tổng hợp số lượng bảng và collection trình bày theo kho dữ liệu
col_widths_ratio: [0.38, 0.32, 0.30]
| Kho dữ liệu đám mây | Loại đối tượng | Số lượng |
|---|---|---|
| Supabase PostgreSQL (schema `public`) | Bảng toàn văn và xuất bản nguyên tử | 4 |
| Supabase PostgreSQL (schema `public`) | Hàm thủ tục đã rà soát quyền (không lập bảng) | 6 |
| MongoDB Atlas (`Legal-RAG`) | Collection nghiệp vụ vận hành (cộng 1 collection kế thừa rỗng giữ nguyên) | 9 (10 tổng cụm) |
| Qdrant Cloud | Collection chỉ mục vector và văn bản đầy đủ | 4 |
| Tổng thực thể CSDL thiết kế trong báo cáo |  | 17 bảng / collection nghiệp vụ |
:::

### Lược đồ các bảng trên Supabase PostgreSQL (4 bảng)

Bốn bảng trên schema `public` của Supabase quản lý toàn văn văn bản pháp luật và cơ chế xuất bản đoạn theo lô nguyên tử, được mô tả chi tiết qua Bảng 2.6 đến Bảng 2.9.

:::table
caption: Bảng 2.6. Cấu trúc bảng legal_documents (Supabase PostgreSQL)
col_widths_ratio: [0.30, 0.25, 0.45]
| Tên trường | Kiểu dữ liệu | Ràng buộc và chỉ mục |
|---|---|---|
| `document_id` | `bigint` | PK (`legal_documents_pkey`); NOT NULL |
| `document_number` | `text` | NOT NULL |
| `title` | `text` | NOT NULL |
| `source_url` | `text` | NOT NULL |
| `legal_type` | `text` | NOT NULL |
| `legal_sectors` | `text` | NOT NULL |
| `issuing_authority` | `text` | NOT NULL |
| `issuance_date` | `text` | NULL |
| `content` | `text` | NOT NULL |
| `content_sha256` | `text` | NOT NULL |
| `content_store_key` | `text` | NOT NULL |
| `quality_flags` | `jsonb` | NOT NULL; DEFAULT `'[]'::jsonb` |
| `dataset_revision` | `text` | NOT NULL |
| `uploaded_at` | `timestamp with time zone` | NOT NULL; DEFAULT `now()` |
:::

:::table
caption: Bảng 2.7. Cấu trúc bảng legal_body_runs (Supabase PostgreSQL)
col_widths_ratio: [0.30, 0.25, 0.45]
| Tên trường | Kiểu dữ liệu | Ràng buộc và chỉ mục |
|---|---|---|
| `batch_id` | `uuid` | PK (`legal_body_runs_pkey`); NOT NULL |
| `expected_documents` | `integer` | NOT NULL; CHECK (`expected_documents > 0`) |
| `expected_passages` | `integer` | NOT NULL; CHECK (`expected_passages > 0`) |
| `source_sha256` | `text` | NOT NULL; CHECK (`source_sha256 ~ '^[0-9a-f]{64}$'`) |
| `state` | `text` | NOT NULL; DEFAULT `'building'`; CHECK (`state IN ('building','ready')`) |
| `built_at` | `timestamp with time zone` | NOT NULL; DEFAULT `now()` |
:::

:::table
caption: Bảng 2.8. Cấu trúc bảng legal_body_passages (Supabase PostgreSQL)
col_widths_ratio: [0.30, 0.25, 0.45]
| Tên trường | Kiểu dữ liệu | Ràng buộc và chỉ mục |
|---|---|---|
| `batch_id` | `uuid` | PK (`legal_body_passages_pkey`, 1/3); FK -> `legal_body_runs.batch_id`; NOT NULL |
| `document_id` | `bigint` | PK (2/3); FK -> `legal_documents.document_id`; NOT NULL |
| `section_id` | `text` | NOT NULL; CHECK biểu thức chính quy khớp `section-[0-9]+`, `preamble` hoặc `full-text` |
| `section_title` | `text` | NOT NULL |
| `document_offset` | `integer` | PK (3/3); NOT NULL; CHECK (`document_offset >= 0`) |
| `content_sha256` | `text` | NOT NULL; CHECK (`content_sha256 ~ '^[0-9a-f]{64}$'`) |
| `body` | `text` | NOT NULL; CHECK (`char_length(body) BETWEEN 1 AND 2400`) |
:::

:::table
caption: Bảng 2.9. Cấu trúc bảng legal_body_active (Supabase PostgreSQL)
col_widths_ratio: [0.30, 0.25, 0.45]
| Tên trường | Kiểu dữ liệu | Ràng buộc và chỉ mục |
|---|---|---|
| `singleton` | `boolean` | PK (`legal_body_active_pkey`); NOT NULL; DEFAULT `true`; CHECK (`singleton`) |
| `batch_id` | `uuid` | FK -> `legal_body_runs.batch_id`; NOT NULL |
| `published_at` | `timestamp with time zone` | NOT NULL; DEFAULT `now()` |
:::

### Lược đồ các collection nghiệp vụ trên MongoDB Atlas (9 collection)

Chín collection nghiệp vụ trên cơ sở dữ liệu `Legal-RAG` được mô tả cấu trúc khóa và chỉ mục qua Bảng 2.10 đến Bảng 2.18.

:::table
caption: Bảng 2.10. Cấu trúc collection raw_legal_documents (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `source_id_1` | `{source_id: 1}` | `unique: true; sparse: true` |
| Chỉ mục `url_1` | `{url: 1}` | `sparse: true` |
:::

:::table
caption: Bảng 2.11. Cấu trúc collection auth_sessions (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `auth_sessions_ttl` | `{expires_at: 1}` | TTL tự xóa phiên hết hạn (`expireAfterSeconds = 0`) |
| Chỉ mục `token_hash_1` | `{token_hash: 1}` | `unique: true` |
:::

:::table
caption: Bảng 2.12. Cấu trúc collection research_workspaces (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `user_id_1_updated_at_-1` | `{user_id: 1, updated_at: -1}` | Hỗ trợ truy vấn hồ sơ mới nhất theo tài khoản |
| Chỉ mục `client_id_1_updated_at_-1` | `{client_id: 1, updated_at: -1}` | Hỗ trợ cô lập phiên khách theo `client_id` |
| Chỉ mục `research_workspaces_retention_ttl` | `{expires_at: 1}` | TTL hết hạn hồ sơ tạm (`expireAfterSeconds = 0`) |
:::

:::table
caption: Bảng 2.13. Cấu trúc collection demo_usage (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `expires_at_1` | `{expires_at: 1}` | TTL tự động đặt lại hạn mức (`expireAfterSeconds = 0`) |
:::

:::table
caption: Bảng 2.14. Cấu trúc collection users (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `users_email_unique` | `{email: 1}` | `unique: true` bảo đảm mỗi email ứng với một tài khoản |
:::

:::table
caption: Bảng 2.15. Cấu trúc collection admin_audit_logs (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `timestamp_-1` | `{timestamp: -1}` | Sắp xếp nhật ký kiểm toán mới nhất lên đầu |
| Chỉ mục `administrator_user_id_1_timestamp_-1` | `{administrator_user_id: 1, timestamp: -1}` | Lọc nhanh thao tác theo từng quản trị viên |
:::

:::table
caption: Bảng 2.16. Cấu trúc collection evaluation_logs (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `timestamp_-1` | `{timestamp: -1}` | Sắp xếp theo thời gian phát sinh yêu cầu |
| Chỉ mục `metrics.evaluated_at_-1` | `{metrics.evaluated_at: -1}` | Lọc các lượt đã chấm điểm chất lượng |
| Chỉ mục `feedback.rating_1` | `{feedback.rating: 1}` | Truy xuất hàng đợi phản hồi Hữu ích / Chưa tốt |
| Chỉ mục `session_id_1` | `{session_id: 1}` | Gom nhóm lượt hỏi theo phiên hội thoại |
| Chỉ mục `evaluation_logs_retention_ttl` | `{expires_at: 1}` | TTL hết hạn lưu trữ (`expireAfterSeconds = 0`) |
:::

:::table
caption: Bảng 2.17. Cấu trúc collection chat_sessions (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `timestamp_-1` | `{timestamp: -1}` | Sắp xếp hội thoại mới nhất |
| Chỉ mục `client_id_1_timestamp_-1` | `{client_id: 1, timestamp: -1}` | Truy vấn nhanh danh sách phiên của người dùng |
| Chỉ mục `chat_sessions_retention_ttl` | `{expires_at: 1}` | TTL hết hạn phiên hội thoại (`expireAfterSeconds = 0`) |
:::

:::table
caption: Bảng 2.18. Cấu trúc collection account_tokens (MongoDB Atlas)
col_widths_ratio: [0.30, 0.22, 0.48]
| Thành phần / Chỉ mục | Cấu trúc | Ràng buộc và cấu hình |
|---|---|---|
| Trường và kiểu BSON | `NOT CAPTURED` | Quyền đọc mẫu dữ liệu trên production bị từ chối; không suy diễn |
| Bộ kiểm tra lược đồ | Không áp dụng | `validator: null; validationLevel: null; validationAction: null` |
| Chỉ mục `_id_` | `{_id: 1}` | Khóa chính mặc định |
| Chỉ mục `account_tokens_ttl` | `{expires_at: 1}` | TTL tự hủy token xác minh và khôi phục mật khẩu (`expireAfterSeconds = 0`) |
| Chỉ mục `token_hash_1` | `{token_hash: 1}` | `unique: true` ngăn tái sử dụng token |
:::

### Lược đồ các collection chỉ mục vector trên Qdrant Cloud (4 collection)

Bốn collection Qdrant Cloud phục vụ tuyến truy hồi lai V3, tìm kiếm toàn văn cụm từ và hai tập thử nghiệm lưu diễn qua Bảng 2.19 đến Bảng 2.22.

:::table
caption: Bảng 2.19. Cấu trúc collection vietlex-legal-rag-v3-vertex-1024 (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector dày (`dense`) | `size = 1024; distance = Cosine; on_disk = true` | Nhúng từ Vertex AI `gemini-embedding-2` |
| Vector thưa (`sparse`) | `modifier = idf; index_on_disk = true` | Từ tố BM25 tiếng Việt hàm băm 31-bit |
| Số điểm & vector | `224.999` điểm; `449.998` vector đã lập chỉ mục | Trạng thái cụm `green` (tăng từ 141.798 điểm cũ) |
| Chỉ mục payload | `issuance_year (integer)`, `document_id (integer)`, `legal_type (keyword)`, `validity_hint (keyword)` | Bốn payload index phục vụ lọc trước truy hồi và phạt hiệu lực |
:::

:::table
caption: Bảng 2.20. Cấu trúc collection vietlex-legal-body-search-v1 (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Kiến trúc vector | Không dùng vector (`payload-only`) | Lưu trọn siêu dữ liệu và thân văn bản trên đĩa (`on_disk_payload = true`) |
| Số điểm | `6.541` điểm (khớp 1:1 với Supabase) | `indexed_vectors = 0`; trạng thái `green` |
| Chỉ mục siêu dữ liệu | `issuance_date (datetime)`, `legal_type (keyword)`, `issuing_authority (keyword)` | Hỗ trợ lọc thuộc tính quy phạm trước khi trích đoạn |
| Chỉ mục thân văn bản | `body`: `tokenizer = word; min_token_len = 1; max_token_len = 128; lowercase; ascii_folding; phrase_matching` | Phục vụ khớp cụm từ chính xác ở chế độ Tra cứu toàn văn |
:::

:::table
caption: Bảng 2.21. Cấu trúc collection vietlex-embedding-staging (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector (`unnamed`) | `size = 384; distance = Cosine; on_disk = true` | Lưu nghiệm mô hình thử nghiệm trung gian |
| Số điểm & trạng thái | `2.049` điểm; không có chỉ mục payload riêng | Trạng thái `green` (dành cho staging kiểm tra cục bộ) |
:::

:::table
caption: Bảng 2.22. Cấu trúc collection vietlex-rerank-staging (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector `colbert` | `size = 96; distance = Cosine; multivector = max_sim; hnsw m = 0` | Lưu trữ phục vụ thử nghiệm tương tác muộn ColBERT [@khattab-2020-colbert] |
| Chỉ mục & số điểm | `created_at (integer)`, `request_id (keyword)`; `0` điểm | Trạng thái `green`; giữ rỗng khi vận hành chính trên tuyến V3/V4 |
:::

## Chỉ số và giao thức đánh giá thực nghiệm

Đánh giá chất lượng VietLex tuân theo hợp đồng đo lường thống nhất nhằm tách bạch năng lực từng tầng xử lý. Với tập N câu hỏi kiểm thử Q, các chỉ số truy hồi chuẩn mực gồm tỷ lệ phủ ở ngưỡng k (`Recall@k`) và thứ hạng nghịch đảo trung bình (`MRR`) [@doi-10-18653-v1-2021-naacl-main-200]:

:::equation
number: (2.6)
text: "Recall@k = (1 / |Q|) · ∑_{q ∈ Q} 1[ |Top_k(q) ∩ Gold(q)| > 0 ]"
:::

:::equation
number: (2.7)
text: "MRR = (1 / |Q|) · ∑_{q ∈ Q} 1 / rank_first_gold(q)"
:::

Đối với đánh giá chất lượng câu trả lời theo khung RAGAs [@doi-10-18653-v1-2024-eacl-demo-16], chỉ số độ trung thực (`Faithfulness`) đo tỷ lệ số mệnh đề s ∈ S(A_q) tách từ câu trả lời A_q có thể suy diễn hợp lệ trực tiếp từ tập đoạn bằng chứng C_q được nạp vào prompt:

:::equation
number: (2.8)
text: "Faithfulness(A_q, C_q) = |{ s ∈ S(A_q) : C_q ⊢ s }| / |S(A_q)|"
:::

Bảng 2.23 tổng hợp trọn vẹn bốn nhóm thước đo được theo dõi xuyên suốt Chương 3, đồng thời quy định nguyên tắc báo cáo trung thực mọi trường hợp chưa chạy (`NOT RUN`) do ràng buộc ngân sách trả phí hoặc bỏ qua một trường hợp giám khảo lỗi hạn mức TPM mà không làm tròn tử số hay mẫu số.

:::table
caption: Bảng 2.23. Hệ thống chỉ số đánh giá truy hồi, chất lượng câu trả lời, Ragas và độ trễ
col_widths_ratio: [0.24, 0.44, 0.32]
| Chỉ số | Định nghĩa và ý nghĩa kỹ thuật | Nhóm chỉ số / Vai trò |
|---|---|---|
| `Document Recall@k` | Tỷ lệ câu hỏi có ít nhất một văn bản vàng xuất hiện trong k tài liệu đầu tiên | Truy hồi cấp văn bản |
| `Article Recall@k`; `Clause Recall@k` | Tỷ lệ câu hỏi tìm trúng đúng số Điều hoặc Khoản vàng trong k đoạn đầu | Truy hồi cấp điều khoản |
| `Multi-hop coverage` | Tỷ lệ câu hỏi nhiều chặng truy đủ toàn bộ các văn bản bắt buộc kết hợp | Truy hồi đa chặng |
| `token_recall`; `token_f1` | Độ trùng lặp từ vựng với câu trả lời tham chiếu; dùng làm thước đo thứ cấp | Khớp từ vựng thứ cấp |
| `citation_precision` | Tỷ lệ trích dẫn số hiệu văn bản và điều khoản đúng trên tổng trích dẫn được nêu | Độ chính xác trích dẫn |
| `mixed_claim_refusal` | Câu trả lời vừa chứa cụm từ từ chối vừa viện dẫn Điều/Khoản hoặc dài trên 50 từ (càng thấp càng tốt) | An toàn từ chối |
| Bộ Ragas (`faithfulness`, `answer_accuracy`, `context_precision`, `context_recall`) | Khung đo không cần đáp án hoàn chỉnh bằng LLM-Judge trên các câu trả lời đã lưu (không thay thế chuyên gia luật) [@doi-10-18653-v1-2024-eacl-demo-16] | Đánh giá LLM-Judge thứ cấp |
| `P50`, `P95` (`TTFT` và `t_total`) | Độ trễ phân vị 50 (trung vị) và 95 tới token đầu tiên và tới khi hoàn tất luồng | Hiệu năng thời gian thực |
:::
