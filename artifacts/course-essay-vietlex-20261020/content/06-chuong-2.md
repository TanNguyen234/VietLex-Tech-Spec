---
role: chapter
chapter_number: 2
numbered: true
title: "CHƯƠNG 2: PHƯƠNG PHÁP THỰC HIỆN"
---
# CHƯƠNG 2: PHƯƠNG PHÁP THỰC HIỆN

## Phương pháp tiếp cận và nguyên tắc thiết kế tái lập

Để bảo đảm hệ thống vừa đáp ứng độ tin cậy cao của miền pháp luật Việt Nam vừa cho phép kỹ sư hoặc nhà nghiên cứu khác tái lập hoàn toàn kiến trúc từ đặc tả kỹ thuật, quá trình phân tích và cài đặt hệ thống **VietLex** tuân thủ bốn nguyên tắc thiết kế cốt lõi:

1. **Nguyên tắc bằng chứng xác định và không suy diễn**: Mọi khẳng định pháp lý đều phải gắn với đoạn văn bản gốc có mã băm kiểm chứng SHA-256; số khoản trong trích dẫn được đối chiếu lại bằng bộ kiểm tra tất định sau khi mô hình ngôn ngữ lớn sinh xong; khi thiếu căn cứ hoặc người dùng hỏi điều luật không tồn tại, hệ thống từ chối trung thực thay vì ghép đoạn gần đúng.

2. **Nguyên tắc nhất quán 1:1:1 giữa kho toàn văn và kho vector**: Mọi văn bản hợp lệ được nạp đồng bộ giữa bảng toàn văn quan hệ trên Supabase PostgreSQL, collection chỉ mục toàn văn cụm từ trên Qdrant và collection vector lai đa chiến lược trên Qdrant. Bất kỳ lượt cập nhật nào đều sử dụng quy trình xuất bản nguyên tử kèm điểm kiểm tra phục hồi.

3. **Nguyên tắc minh bạch tham số và khả năng tái lập**: Toàn bộ ngưỡng lọc chất lượng, kích thước phân đoạn, hệ số hàm băm thưa BM25, trọng số hợp nhất thứ hạng, hệ số phạt văn bản hết hiệu lực, giới hạn ngân sách tác vụ web và trần tài nguyên tiến trình con đều được cố định hóa bằng cấu hình xác định và trình bày đầy đủ kèm công thức, giả mã trong chương này.

4. **Nguyên tắc phân tách kiểm thử ngoại tuyến và dịch vụ trả phí**: Toàn bộ logic xử lý được bao phủ bằng bộ kiểm thử đơn vị ngoại tuyến có lớp khóa kết nối mạng ngoài, trong khi các lượt đánh giá trực tuyến gọi giao diện lập trình ứng dụng (**API**) của mô hình lớn hoặc trình duyệt hiển thị được ghi nhãn riêng và quản lý theo giới hạn ngân sách cụ thể.

## Kiến trúc tổng thể năm tầng và phân quyền theo vai trò

Hệ thống VietLex được tổ chức theo kiến trúc phân tầng năm lớp lỏng lẻo về phụ thuộc nhưng chặt chẽ về hợp đồng dữ liệu, thể hiện qua Sơ đồ 2.1.

:::figure
kind: diagram
file: ch2-01-kien-truc-phan-tang-tong-the.png
caption: "Sơ đồ 2.1. Kiến trúc phân tầng năm lớp của hệ thống VietLex"
:::

Năm tầng kiến trúc trong Sơ đồ 2.1 đảm nhận các trách nhiệm tách biệt:

- **Lớp 1: Giao diện trình duyệt (27 màn hình)**: Kết xuất phía máy chủ bằng mẫu Jinja2 kết hợp JavaScript xử lý luồng sự kiện dữ liệu phân tách theo dòng (**NDJSON**), cập nhật thanh tiến trình từng bước, điều khiển ngăn kéo đối chiếu bằng chứng, cửa sổ đọc tập trung phóng to chữ và thanh điều hướng quản trị thu gọn hoàn toàn bằng tiếng Việt mà không tải lại trang. Toàn bộ giao diện chia thành 3 khu vực gồm 8 màn hình công khai và tra cứu, 8 màn hình tài khoản và hồ sơ nghiên cứu, và 11 màn hình quản trị vận hành.
- **Lớp 2: Cổng web FastAPI và kiểm soát truy cập**: Tiếp nhận yêu cầu HTTP/HTTPS bất đồng bộ, quản lý phiên cookie người dùng, kiểm tra mã chống giả mạo CSRF cho các biểu mẫu ghi, thực thi kiểm soát truy cập theo ba vai trò (khách ẩn danh, người dùng đã đăng nhập, quản trị viên) và áp dụng bộ chặn giới hạn lưu lượng truy cập khi chạm ngưỡng quy định.
- **Lớp 3: Đường ống hỏi đáp và kiểm duyệt đa tầng**: Đóng vai trò hạt nhân xử lý truy vấn hỏi đáp, bao gồm kiểm duyệt đầu vào NeMo Guardrails, nhận diện lời chào và câu hỏi năng lực trợ lý ở tiền xử lý, ánh xạ cụm từ đời thường sang thuật ngữ pháp lý, tra cứu bộ nhớ đệm đã kiểm duyệt, truy hồi lai kết hợp ngữ nghĩa và từ khóa trên Qdrant, mở rộng điều luật trên Supabase, lọc và cứu văn bản gốc, xếp hạng hiệu lực và kiểm chứng điều, khoản đầu ra.
- **Lớp 4: Dịch vụ nghiệp vụ, hồ sơ và nhà cung cấp AI**: Bao gồm dịch vụ quản lý hồ sơ nghiên cứu ba bước rút gọn theo phạm vi chủ sở hữu (`client_id`, `user_id`), worker bóc tách DOCX/PDF chạy tiến trình con độc lập, dịch vụ tìm kiếm web chính thức hai tầng, dịch vụ đánh giá Ragas trực tiếp theo năm tiêu chí và bộ định tuyến đa nhà cung cấp AI hỗ trợ chuyển mạch dự phòng qua 6 dịch vụ mô hình lớn.
- **Lớp 5: Tầng lưu trữ đám mây và ngoại tuyến**: Gồm Supabase PostgreSQL (toàn văn 6.541 văn bản và xuất bản nguyên tử), Qdrant Cloud (collection vector lai chính thức, collection tìm toàn văn cụm từ và 2 collection thử nghiệm), MongoDB Atlas (9 collection nghiệp vụ vận hành theo phiên và người dùng cùng 1 collection kế thừa) và kho văn bản chuẩn hóa SQLite 3,31 GB tại máy chủ xử lý.

Bảng 2.1 tổng hợp phân rã tám nhóm chức năng chính cùng cơ chế định tuyến và phạm vi phân quyền tương ứng.

:::table
caption: Bảng 2.1. Nhóm chức năng, phương thức định tuyến tiêu biểu và phạm vi phân quyền hệ thống
col_widths_ratio: [0.24, 0.36, 0.40]
| Nhóm chức năng | Giao thức và nhóm tuyến xử lý | Vai trò được phép và phạm vi cô lập |
|---|---|---|
| Hỏi đáp pháp luật có truy nguồn | Giao tiếp POST phát luồng NDJSON kèm truy vấn phiên | Khách ẩn danh có định danh phiên hoặc người dùng đã đăng nhập, cô lập lịch sử theo chủ sở hữu |
| Tra cứu và đọc văn bản | Giao tiếp GET tra cứu siêu dữ liệu, toàn văn cụm từ và trình đọc 3 cột | Công khai cho mọi người dùng; hành động ghim điều khoản sang hồ sơ yêu cầu có phiên hợp lệ |
| Hiệu lực pháp luật và dòng thời gian | Giao tiếp GET tra cứu sự kiện hiệu lực và POST phân tích dòng thời gian | Đọc công khai qua sổ đăng ký hiệu lực dùng chung; thao tác công bố hoặc thu hồi chỉ dành cho quản trị viên |
| Tài khoản và xác minh | Giao tiếp GET/POST đăng ký, đăng nhập, xác minh email, đặt lại mật khẩu và cài đặt | Công khai cho luồng đăng nhập và đăng ký; trang cài đặt yêu cầu người dùng đã đăng nhập (khách nhận HTTP 401) |
| Hồ sơ nghiên cứu luật sư | Giao tiếp GET/POST danh sách, chi tiết hồ sơ, tài liệu cá nhân và kiểm chứng khẳng định | Cô lập dữ liệu theo chủ sở hữu ở mức truy vấn |
| Tìm kiếm web chính thức trong hồ sơ | Giao tiếp POST khởi chạy nghiên cứu web, theo dõi tiến trình và hủy tác vụ | Người dùng sở hữu hồ sơ; bị giới hạn ngân sách thời gian 180 giây và trần 3 URL |
| Quản trị vận hành hệ thống | Giao tiếp GET/POST bảng điều khiển quản trị, nhà cung cấp AI, nhật ký, tài khoản, kho văn bản | Bắt buộc vai trò quản trị viên; khách ẩn danh nhận HTTP 401, người dùng thường nhận HTTP 403 |
| Công bố kết quả đánh giá | Giao tiếp GET phòng đánh giá công khai và trang phân tích chi tiết quản trị | Trang phòng đánh giá công khai chỉ đọc; phân tích lỗi bước và kết quả chấm chi tiết chỉ dành cho quản trị viên |
:::

## Cơ sở dữ liệu nguồn, tuyển chọn bốn tầng và pipeline nạp dữ liệu tái lập

Chất lượng đầu vào quyết định giới hạn trần của mọi hệ thống RAG pháp luật [@doi-10-18653-v1-2025-nllp-1-3]. Sơ đồ 2.2 trình bày toàn bộ chuỗi xử lý dữ liệu từ kho gốc 518.255 hồ sơ tới khi đồng bộ hoàn chỉnh lên đám mây theo tỷ lệ 1:1:1.

:::figure
kind: diagram
file: ch2-02-pipeline-tuyen-chon-nap-du-lieu.png
caption: "Sơ đồ 2.2. Quy trình tuyển chọn bốn tầng, phân đoạn cấu trúc và nạp đồng bộ dữ liệu đa kho"
:::

### Nguồn dữ liệu gốc và quy tắc sàng lọc chất lượng

Hệ thống xuất phát từ bộ dữ liệu văn bản quy phạm pháp luật tiếng Việt `vohuutridung/vietnamese-legal-documents` (mã phiên bản HuggingFace `4d4e10b201544e8a4c49a1d3fa496595a7d486d0`), được chuyển đổi và lưu trữ cục bộ thành tệp cơ sở dữ liệu SQLite chuẩn hóa nén Zstd dung lượng `3,31 GB` chứa **518.255 văn bản**. Để bảo đảm kết quả chọn lọc hoàn toàn tái lập, mọi đợt đóng gói kho trọng tâm đều tạo tập định danh bất biến với mã kiểm tra lựa chọn `SHA-256 = 219a5f1a69ad25d4820da6f2321a0ae35767727b507ba3cf083aae992b1fd7f8`[^fn5].

Trước khi đưa vào bất kỳ tầng tuyển chọn nào, bộ tiền xử lý loại bỏ dứt điểm các bản ghi không đạt tiêu chuẩn toàn vẹn sau:

- **Năm nhóm cờ chất lượng bắt buộc loại**: nội dung rỗng (`empty_content`), hư hỏng bảng mã ký tự tiếng Việt (`encoding_damage`), thiếu số hiệu văn bản (`missing_document_number`), thiếu tiêu đề (`missing_title`) và thiếu đường dẫn nguồn gốc (`missing_source_url`).
- **Văn bản tiếng Anh chưa dịch và dị bản siêu dữ liệu**: Hệ thống phát hiện và loại 77 văn bản tiếng Anh chưa biên dịch tiếng Việt (tiêu biểu như văn bản mã `387595`), 1 văn bản sai lệch siêu dữ liệu cấu trúc và 2 bản ghi chứa cờ chất lượng ngoại lệ khác.
- **Chuẩn hóa mã và gắn nhãn hết hiệu lực**: Toàn bộ tiêu đề, số hiệu và thân văn bản được chuyển sang chuẩn Unicode tổng hợp **NFC**[^fn6] để khắc phục lỗi lệch dấu thanh khi đối khớp chuỗi; đồng thời 44 văn bản đã có quy định thay thế rõ ràng được gắn thẻ siêu dữ liệu hết hiệu lực (`superseded`).

### Chiến lược tuyển chọn bốn tầng theo thẩm quyền quy phạm

Do trần lưu trữ miễn phí và chi phí lập chỉ mục vector cần giữ tổng số điểm toàn hệ thống dưới ngưỡng tối đa 225.000 điểm, VietLex áp dụng thuật toán tuyển chọn phân tầng dựa trên thứ bậc thẩm quyền của Luật Ban hành văn bản quy phạm pháp luật [@vn_bhvbqppl2015] thay vì lấy mẫu ngẫu nhiên. Sau khi cắt ngưỡng `1.690` văn bản ở tầng thấp nhất (Tầng E), tập dữ liệu tinh chọn cuối cùng đạt **6.541 văn bản** với **224.999 điểm vector** (tổng khối lượng văn bản UTF-8 là `377,81 MB`). Bảng 2.2 mô tả cấu trúc chi tiết từng tầng và các tham số khống chế.

:::table
caption: Bảng 2.2. Kết cấu bốn tầng tuyển chọn văn bản quy phạm pháp luật trong kho VietLex
col_widths_ratio: [0.11, 0.27, 0.14, 0.14, 0.34]
| Tầng | Phạm vi loại và giai đoạn văn bản | Số văn bản | Số điểm vector | Quy tắc ghim và ngưỡng cắt phân đoạn |
|---|---|---|---|---|
| Tầng A | Hiến pháp, Bộ luật, Luật và Pháp lệnh giai đoạn 1995–2026 | 627 | 52.390 | Không giới hạn số đoạn; ghim bắt buộc các văn bản hợp nhất và sửa đổi trọng điểm như `52/VBHN-VPQH`, `203/2025/QH15` |
| Tầng B | Nghị định Chính phủ giai đoạn 2015–2026 và các văn bản nền | 1.712 | 114.911 | Toàn bộ điều chính không giới hạn; ghim thêm `126/2014/NĐ-CP`, `123/2015/NĐ-CP`; phụ lục trần `16` đoạn, biểu thuế trần `24` đoạn |
| Tầng D | Nghị quyết trung ương của 6 cơ quan giai đoạn 2015–2026 | 2.288 | 28.496 | Giữ toàn bộ phần điều chính; phần phụ lục đi kèm cắt ngưỡng tối đa `16` đoạn mỗi văn bản |
| Tầng E | Thông tư các Bộ, cơ quan ngang Bộ giai đoạn 2020–2026 | 1.914 | 29.202 | Cắt ngưỡng `<= 20` đoạn trích phân bố đều theo chiều dài văn bản; cắt bớt 1.690 thông tư ít trọng tâm để bảo đảm tổng <= 225.000 điểm |
| Tổng cộng | Toàn bộ 4 tầng (đã trừ 77 VB Anh ngữ và 8 bản ghi lỗi) | 6.541 | 224.999 | Đạt 100% các văn bản trụ cột; 44 văn bản được gắn thẻ hết hiệu lực phục vụ giảm hạng |
:::

Bên cạnh các quy tắc lọc tự động theo tầng, danh sách ghim bắt buộc luôn bảo toàn tối thiểu 11 bộ luật và nghị định xương sống phục vụ các lĩnh vực hỏi đáp phổ biến nhất, gồm: Bộ luật Dân sự 2015 (mã `296215`, 689 điều [@vn-blds-2015]), Bộ luật Hình sự (mã `296661`, 425 điều), Bộ luật Lao động 2019 (mã `333670`, 220 điều [@vn-blld-2019]), Luật Đất đai 2024 (mã `523642`, 260 điều), Luật Bảo hiểm xã hội 2024 (mã `557190`, 141 điều), Nghị định 168/2024/NĐ-CP về xử phạt vi phạm giao thông (mã `619502`, 55 điều), Hiến pháp hợp nhất (mã `665872`, 120 điều), Luật Quản lý thuế 2025 (mã `675268`, 53 điều), cùng Luật Doanh nghiệp 2020 [@vn-dn-2020] và các văn bản hướng dẫn thi hành.

### Thuật toán bóc tách cấu trúc phân cấp và phân đoạn bảo toàn điều luật

Khác với cách chia đoạn theo độ dài ký tự cố định vốn hay cắt ngang giữa một khoản quy định ngoại lệ, VietLex sử dụng bộ phân tích biểu thức chính quy phân cấp nhận diện ranh giới chương, mục hoặc tiểu mục, điều và khoản. Các tham số cắt đoạn được chuẩn hóa như sau:

- **Ngưỡng phân đoạn nạp kho**: giới hạn tối đa 320 từ tố (đếm theo khoảng trắng) mỗi đoạn, độ gối đầu giữa các cửa sổ trượt 32 từ tố và ngưỡng bảo toàn nguyên vẹn điều luật bằng 320 từ tố. Mọi điều luật có độ dài không vượt quá 320 từ tố được giữ thành đúng một điểm vector duy nhất không bị cắt rời.
- **Đóng gói gom khoản liền kề**: Đối với các điều dài hơn 320 từ tố phải tách xuống cấp khoản, thuật toán tự động gom các khoản ngắn liên tiếp thuộc cùng một điều vào chung một gói đoạn cho tới khi tiệm cận trần 320 từ tố, giúp giữ mạch logic giữa các khoản liền kề mà không làm tăng số lượng điểm vector một cách lãng phí.
- **Ngưỡng cắt đoạn khi mở rộng ngữ cảnh truy vấn**: Hệ thống áp dụng cấu hình gọn tối đa 220 từ tố với độ gối đầu 24 từ tố khi bóc tách lại tài liệu hồ sơ cá nhân hoặc nội dung trang web dài.

Giả mã tái lập đầy đủ quy trình phân đoạn cấu trúc và đóng gói đoạn được trình bày trong Thuật toán 2.1.

:::algorithm
title: "Thuật toán 2.1. Phân đoạn bảo toàn cấu trúc điều và đóng gói khoản"
Đầu vào: Văn bản đã chuẩn hóa Unicode NFC, tầng tuyển chọn, ngưỡng 320 từ tố mỗi đoạn, độ gối đầu 32 từ tố
1. Trích xuất cấu trúc phân cấp: danh sách các chương, mục, điều và các khoản bên trong từng điều.
2. Áp dụng trần riêng theo tầng nếu đoạn thuộc phụ lục (tối đa 16), biểu thuế (tối đa 24), hoặc tầng E (lấy mẫu đều <= 20 đoạn).
3. Với mỗi điều A trong danh sách hợp lệ:
4.   Tính độ dài L(A) theo số từ tách bằng khoảng trắng của toàn điều.
5.   Nếu L(A) <= 320 từ tố:
6.     Giữ nguyên toàn bộ điều A làm 1 đoạn duy nhất (kèm siêu dữ liệu chương, điều, năm ban hành, hiệu lực).
7.   Ngược lại (điều A vượt quá 320 từ tố):
8.     Tách điều A thành dãy khoản [K_1, K_2, ..., K_m]; khoản vượt trần được trượt cửa sổ 320 từ tố gối 32.
9.     Khởi tạo bộ đệm rỗng cho điều A; duyệt từng phần tử K_i:
10.      Nếu tổng số từ của bộ đệm và K_i <= 320: nối K_i vào bộ đệm;
11.      Ngược lại: xuất đoạn hoàn chỉnh từ bộ đệm (giữ nguyên tiêu đề điều A ở đầu), khởi tạo bộ đệm mới bằng K_i.
12. Đóng gói các đoạn cuối, tính mã băm SHA-256 toàn văn bản để lưu song song vào Supabase và Qdrant.
Đầu ra: Tập đoạn cấu trúc đã gắn nhãn định danh và mã băm SHA-256.
:::

### Mã hóa song song Dense + Sparse BM25 và đồng bộ đa kho 1:1:1

Mỗi đoạn cấu trúc sau Thuật toán 2.1 được mã hóa đồng thời thành hai biểu diễn vector độc lập để nạp vào cùng một điểm trong collection chính thức trên Qdrant Cloud:

1. **Nhánh ngữ nghĩa dày (Dense Embedding)**: Gọi API Google Vertex AI với mô hình `gemini-embedding-2` (phiên bản dự phòng `gemini-embedding-001`) tạo vector thực **1.024 chiều**, sử dụng thước đo khoảng cách **Cosine** và bật cấu hình lưu vector trên đĩa (`on_disk = true`) để tối ưu bộ nhớ RAM.

2. **Nhánh từ khóa thưa tiếng Việt (Sparse BM25)**: Để tránh bùng nổ chiều không gian từ vựng đồng thời xử lý đúng từ ghép tiếng Việt [@doi-10-18653-v1-2026-findings-eacl-110], văn bản được chuyển chữ thường, tách từ bằng `pyvi.ViTokenizer.tokenize`, sau đó ánh xạ mỗi từ tố t sang chỉ số nguyên dương 31-bit xác định bằng hàm băm mật mã Blake2b:

:::equation
number: (2.1)
latex: '\text{id}(t) = H_{\text{BLAKE2b}}(t) \bmod 2^{31}'
:::

Trong đó H_BLAKE2b(t) là giá trị số nguyên lấy từ 8 byte đầu kết quả băm BLAKE2b trên chuỗi UTF-8 của từ tố t, chia lấy dư cho 2^31 để ánh xạ gọn vào không gian chỉ số 31 bit không dấu. Khi có hai từ tố tách ra trùng nhau, hệ thống cộng dồn vào tối đa 2.048 mục phân biệt trên mỗi đoạn. Trọng số từ khóa của đoạn tài liệu d được tính theo công thức chuẩn BM25 [@robertson-2009-bm25]:

:::equation
number: (2.2)
latex: 'w_{\text{doc}}(t, d) = \frac{f(t, d) \cdot (k_{1} + 1)}{f(t, d) + k_{1} \cdot \left(1 - b + b \cdot \frac{|d|}{\bar{L}}\right)}'
:::

Trong đó f(t, d) là số lần từ tố t xuất hiện trong đoạn d, ký hiệu |d| là tổng số từ tố của đoạn đang xét, L trung bình (L̄) đo thực trên toàn bộ kho văn bản tuyển chọn bằng 979,1241640033913 từ tố, hệ số bão hòa tần suất k1 = 1,2 và hệ số hiệu chỉnh theo độ dài b = 0,75. Để giữ cho chỉ mục Qdrant gọn nhẹ mà không đánh rơi số hiệu văn bản hay tên điều luật thường nằm ở phần mở đầu đoạn, bộ mã hóa chỉ giữ tối đa 192 từ tố đạt trọng số cao nhất, đồng thời luôn giữ nguyên 64 từ tố đầu tiên của mỗi đoạn. Ở phía câu hỏi q, trọng số của mỗi từ tố t tuân theo hàm logarit tự nhiên [@robertson-2009-bm25]:

:::equation
number: (2.3)
latex: 'w_{\text{query}}(t, q) = 1 + \ln\left(f(t, q)\right)'
:::

Trong đó thành phần tần suất nghịch đảo tài liệu (IDF) toàn cục được Qdrant tự động tính ở phía máy chủ. Cuối bước nạp, hệ thống chạy đối soát 1:1:1 xác nhận bảng `legal_documents` trên Supabase đạt 6.541 văn bản (xuất bản nguyên tử qua hàm chuyên trách), collection `vietlex-legal-body-search-v1` trên Qdrant đạt 6.541 điểm tìm cụm từ, và collection `vietlex-legal-rag-v3-vertex-1024` trên Qdrant đạt 224.999 điểm với 449.998 vector đã lập chỉ mục (chiếm 2,366 GiB trên giới hạn 4,00 GiB đĩa và 274,22 MiB trên 1.024 MiB RAM, toàn bộ 4 collection ở trạng thái hoạt động tốt).

## Đường ống hỏi đáp, tìm kiếm web chính thức và xử lý tài liệu hồ sơ

Toàn bộ luồng xử lý một câu hỏi từ lúc trình duyệt gửi lên cho tới khi phát luồng phản hồi theo dòng (NDJSON) và mở ngăn bằng chứng được tổ chức thành chín chặng khép kín trên Sơ đồ 2.3.

:::figure
kind: diagram
file: ch2-03-pipeline-rag-truy-xuat-kiem-chung.png
caption: "Sơ đồ 2.3. Đường ống xử lý từ tiền kiểm duyệt đến phát luồng NDJSON và kiểm chứng bằng chứng"
:::

### Mười ba giai đoạn xử lý, kiểm duyệt, bộ nhớ đệm và truy hồi lai

Ở cấp độ thực thi chi tiết bên trong bộ điều phối, mỗi lượt hỏi đáp đi qua 13 giai đoạn kiểm soát chặt chẽ mô tả tại Bảng 2.3.

:::table
caption: Bảng 2.3. Mười ba giai đoạn xử lý một lượt hỏi đáp trong hệ thống VietLex
col_widths_ratio: [0.22, 0.34, 0.44]
| Giai đoạn | Thành phần xử lý chính | Kết quả đầu ra và cơ chế bảo vệ |
|---|---|---|
| 1. Kiểm duyệt đầu vào | NeMo Guardrails chế độ bắt buộc (ngưỡng chờ 75,0 giây) kèm tự kiểm dự phòng | Từ chối sớm lời chào phi pháp lý hoặc câu hỏi độc hại trước khi gọi truy hồi tốn phí |
| 2. Bộ nhớ đệm kiểm duyệt | Bộ nhớ đệm lưu tối đa 256 câu trả lời gắn dấu vân tay pipeline SHA-256 | Chỉ dùng lại câu trả lời đã kiểm duyệt cho câu hỏi tĩnh ổn định; bỏ qua câu hỏi thời hiệu hoặc yêu cầu tra cứu mới |
| 3. Tiền xử lý truy vấn | Bộ chuẩn hóa Unicode NFC, nhận diện chào hỏi, ánh xạ khẩu ngữ đời thường và nhận diện năm lịch sử | Tự động đáp gọn các lời chào phi pháp lý trước khi truy hồi, chuyển đổi cụm từ dân gian sang thuật ngữ luật và tắt viết lại suy đoán tự do |
| 4. Truy hồi lai Qdrant | Tìm song song vector ngữ nghĩa 1024 chiều và từ khóa thưa BM25 | Lấy tập ứng viên ban đầu với bội số gấp 4 lần giới hạn trả về (tối thiểu 20) rồi hợp nhất RRF và DBSF |
| 5. Xếp hạng hiệu lực | Hàm tái xếp hạng hậu hợp nhất theo trạng thái hiệu lực, cấp văn bản và năm ban hành | Đẩy lùi văn bản hết hiệu lực nếu người dùng không hỏi rõ năm lịch sử của văn bản đó |
| 6. Mở rộng điều luật Supabase | Đọc toàn điều luật trên Supabase tối đa 3 văn bản trong trần 5,0 giây | Bắt buộc kiểm khớp SHA-256 trước khi đọc khoản lân cận hoặc nhóm định lượng thời hạn |
| 7. Lọc chất lượng và tình huống | Đánh giá độ liên quan thực tế theo bối cảnh câu hỏi pháp lý | Ghi nhận số đoạn bị loại ở hai vòng lọc chất lượng và mức độ khớp tình huống |
| 8. Cứu văn bản gốc | Cơ chế bổ sung văn bản gốc theo chủ đề và văn bản nền | Tự động kéo thêm bộ luật hoặc nghị định gốc nếu truy hồi đầu tiên bị nhiễu thông tư |
| 9. Bổ trợ nguồn web chính thức | Tìm kiếm web hai tầng qua dịch vụ Tavily | Tầng 1 chỉ chấp nhận cổng .gov.vn (loại trang tin và dự thảo); tầng 2 chỉ dùng làm gợi ý tìm nguồn gốc |
| 10. Đánh giá công cụ kỳ vọng | Kiểm tra nhóm văn bản pháp lý cần có và chuỗi sự kiện hiệu lực | Đảm bảo đủ luật mẹ và nghị định hướng dẫn trước khi chuyển sang sinh văn bản |
| 11. Định tuyến 6 nhà cung cấp AI | Bộ định tuyến luân chuyển qua 6 dịch vụ mô hình lớn | Bảo đảm độ sẵn sàng cao khi một nhà cung cấp chạm giới hạn tốc độ gọi |
| 12. Kiểm chứng điều, khoản | Bộ đối chiếu tất định sau khi mô hình sinh câu trả lời | Tự động đối khớp và sửa lại số khoản sai hoặc gỡ bỏ trích dẫn văn bản không có căn cứ |
| 13. Kiểm duyệt đầu ra và NDJSON | Lớp kiểm duyệt đầu ra và trình phát luồng sự kiện NDJSON | Chặn câu trả lời mâu thuẫn hoặc chưa đủ căn cứ trước khi ghi phiên và đẩy ra trình duyệt |
:::

Ở giai đoạn tiền xử lý (Bước 3), hệ thống giải quyết đồng thời hai tình huống giao tiếp phổ biến của người dùng không chuyên: nhận diện các câu chào hỏi hay câu hỏi về phạm vi hỗ trợ (kể cả khi người dùng thêm tiểu từ cuối câu như *"vậy"*, *"thế"*, *"nhỉ"*, *"ạ"*) để trả lời hướng dẫn cố định an toàn trước khi gọi truy hồi; đồng thời ánh xạ có kiểm soát các cụm từ đời thường (như *"thực tập"* sang *"thực tập học nghề tập nghề"*, *"phòng trọ"* sang *"thuê nhà"*, *"nghỉ việc ngang"* sang *"đơn phương chấm dứt hợp đồng lao động"*, *"tiền cọc"* sang *"đặt cọc"*) nhằm kéo đúng văn bản quy phạm trụ cột thay vì bị lệch nghĩa.

Khi thực hiện bước 4 (truy hồi lai trên Qdrant), hệ thống xác định giới hạn ứng viên nội bộ bằng phần kẹp của số lượng tìm nạp trước (tối thiểu 20 và gấp 4 lần giới hạn hiển thị) trong trần 12 phần tử mỗi nhánh, rồi thu thứ hạng riêng từ hai danh sách RRF (hằng số làm trơn k = 60) [@cormack-2009-rrf] và DBSF. Nếu một đoạn tài liệu d vắng mặt ở một trong hai danh sách, thứ hạng thiếu được gán bằng giới hạn ứng viên nội bộ cộng thêm 1. Điểm hợp nhất lai cơ sở được tính theo công thức:

:::equation
number: (2.4)
latex: 'S_{\text{hybrid}}(d) = \frac{0{,}5}{60 + r_{\text{RRF}}(d)} + \frac{0{,}5}{60 + r_{\text{DBSF}}(d)}'
:::

Trong đó r_RRF(d) và r_DBSF(d) lần lượt là thứ hạng của đoạn d trong nhánh tìm kiếm dung hợp thứ hạng tương hỗ (RRF) và nhánh chuẩn hóa điểm dựa trên phân phối (DBSF).

### Xếp hạng hiệu lực pháp lý, mở rộng điều luật xác thực SHA-256 và cứu văn bản gốc

Để ưu tiên đúng văn bản hiện hành có thẩm quyền cao hơn mà vẫn cho phép tra cứu lịch sử khi người dùng nêu rõ năm ban hành, hệ thống áp dụng hàm điều chỉnh điểm xếp hạng cuối cùng trên mỗi đoạn tài liệu d dựa vào năm ban hành y(d), bậc thẩm quyền h(d) thuộc tập {1..6} (với Hiến pháp = 6, Bộ luật = 5, Luật = 4, Pháp lệnh và Nghị quyết Ủy ban Thường vụ Quốc hội = 3, Nghị định và Nghị quyết Chính phủ = 2, Thông tư = 1) và trạng thái hết hiệu lực:

:::equation
number: (2.5)
latex: 'S_{\text{final}}(d) = P(d) + 10^{-5} \cdot h(d) + 2 \times 10^{-6} \cdot \frac{\min\left(30,\; \max\left(0,\; y(d) - 2000\right)\right)}{30}'
:::

Trong đó thành phần điểm nền P(d) nhận giá trị bằng 0,25 lần điểm hợp nhất S_hybrid(d) trừ đi 0,01 nếu văn bản đang ở trạng thái hết hiệu lực và năm ban hành y(d) không thuộc nhóm năm lịch sử mà câu hỏi yêu cầu trực tiếp; trong mọi trường hợp còn lại P(d) giữ nguyên bằng S_hybrid(d). Số hạng cuối kẹp hiệu số y(d) - 2000 vào đoạn từ 0 đến 30 rồi chia cho 30 để chuẩn hóa độ mới của văn bản trong biên độ ba thập kỷ gần nhất. Công thức này bảo đảm văn bản còn hiệu lực luôn vượt lên trước văn bản cũ ngay cả khi điểm tương đồng từ vựng gần nhau, đồng thời các hệ số 10^-5 và 2 × 10^-6 phân tách hợp lý các văn bản cùng trạng thái theo thứ bậc pháp lý và năm ban hành [@vn_bhvbqppl2015].

Sau bước xếp hạng, quy trình xử lý chuyển sang mở rộng ngữ cảnh và kiểm chứng toàn vẹn theo Thuật toán 2.2.

:::algorithm
title: "Thuật toán 2.2. Mở rộng toàn điều luật có xác thực SHA-256 và cứu văn bản gốc"
Đầu vào: Danh sách ứng viên top đầu theo S_final, tối đa 3 văn bản, thời gian tối đa 5,0 giây
1. Duyệt các văn bản ứng viên đầu bảng (tối đa 3 văn bản, ngắt an toàn nếu vượt quá 5,0 giây).
2. Với mỗi cặp (mã văn bản, mã băm SHA-256) nhận từ dữ liệu đi kèm của điểm Qdrant:
3.   Truy vấn bản ghi toàn văn từ Supabase (hoặc kho SQLite dự phòng nếu chạy cục bộ).
4.   Tính mã băm SHA-256 trên toàn văn; nếu khác với mã băm lưu kèm thì bỏ qua mở rộng để giữ an toàn.
5.   Nếu khớp: trích thêm các khoản lân cận cùng điều, tiêu đề điều đầy đủ hoặc các đoạn chứa ngưỡng định lượng (thời hạn, mức phạt).
6. Chạy bộ lọc chất lượng và kiểm tra khớp tình huống để loại đoạn lạc bối cảnh (ví dụ hợp đồng thương mại và dân sự).
7. Nếu chủ đề trọng yếu (Lao động, Bảo hiểm xã hội, Dân sự, Đất đai, Giao thông) thiếu văn bản quy phạm cấp luật hoặc nghị định gốc:
8.   Kích hoạt cơ chế cứu văn bản gốc để bổ sung điều khoản trụ cột tương ứng vào tập ngữ cảnh.
Đầu ra: Ngữ cảnh hợp lệ tối đa 16 khối nội dung, 8 nguồn văn bản và 8.000 từ tố ở chế độ đọc sâu.
:::

### Bổ trợ web chính thức hai tầng, định tuyến 6 nhà cung cấp AI và kiểm chứng điều, khoản

Khi câu hỏi liên quan tới quy định mới ban hành (ví dụ Nghị định số 293/2025/NĐ-CP về lương tối thiểu vùng hiệu lực từ 01/01/2026) hoặc văn bản ngoài kho nội bộ 6.541 tài liệu, luồng `DEEP_READING` dành ngân sách tổng `60 giây` (`15s` khám phá truy vấn với tối đa `5` câu tìm kiếm và `40s` tải/đọc trang) gọi dịch vụ Tavily qua lớp lọc tên miền hai tầng chặt chẽ:

- **Tầng 1 (nguồn chính thức)**: Chỉ chấp nhận các cổng thông tin điện tử chính thức thuộc tên miền `.gov.vn`, nhưng chủ động loại trừ các trang tin tức hoặc cổng thông cáo không mang văn bản quy phạm gốc (như `baochinhphu.vn`) và các trang lấy ý kiến dự thảo (`duthao.*`).
- **Tầng 2 (nguồn gợi ý đối chiếu)**: Các trang tổng hợp pháp luật như `thuvienphapluat.vn` hoặc `luatvietnam.vn` chỉ được phép dùng làm nguồn gợi ý số hiệu văn bản mới để tìm ngược lại văn bản gốc trên tầng 1, tuyệt đối không trích dẫn trực tiếp như nguồn quy phạm độc lập.

Phần sinh câu trả lời sử dụng bộ định tuyến 6 nhà cung cấp (`Vertex gemini-3.5-flash`, `Gemini gemini-2.5-flash` / `gemini-2.5-flash-lite`, `Groq qwen/qwen3.8-27b` / `openai/gpt-oss-20b`, `OpenRouter meta-llama/llama-3.3-70b-instruct`, `NVIDIA NIM` và `OmniGate`), theo dõi số từ tố thực đo (`input`, `output`, `thinking`) theo từng lượt tương tác. Bên cạnh luồng hỏi đáp, phân hệ chấm điểm Ragas trực tiếp dành cho quản trị viên tách riêng một chuỗi dự phòng ba nhà cung cấp theo thứ tự ưu tiên độ ổn định khi xuất JSON có cấu trúc (`Vertex AI` với giới hạn `120 giây` và `4.096` từ tố đầu ra, tiếp đến `Gemini API` và `OmniGate` không lặp thử thừa), giúp trả đủ năm chỉ số Ragas chỉ trong một lượt chạy mà không làm treo yêu cầu HTTP. Đặc biệt, ngay sau khi luồng sinh hoàn tất và trước khi kết luận gửi xuống trình duyệt, chuỗi văn bản trả lời đi qua bước hậu kiểm tất định theo Thuật toán 2.3 để loại trừ ảo giác trích dẫn điều, khoản [@doi-10-18653-v1-2024-nllp-1-14].

:::algorithm
title: "Thuật toán 2.3. Kiểm tra và hiệu đính trích dẫn điều, khoản xác định"
Đầu vào: Văn bản trả lời thô, tập đoạn chứng cứ đã kiểm chứng
1. Trích xuất toàn bộ cặp trích dẫn dạng (khoản c, điều a, văn bản D) xuất hiện trong văn bản trả lời.
2. Thực thi bước loại bỏ trích dẫn thiếu căn cứ:
3.   Nếu số hiệu văn bản D không tồn tại trong tập chứng cứ: đánh dấu thiếu căn cứ và gỡ bỏ hoặc thay bằng từ chối trung thực.
4. Thực thi bước hiệu chỉnh số khoản:
5.   Với mỗi trích dẫn nêu con số định lượng X (ví dụ 60 ngày, 03 năm, 85%) gắn với khoản c thuộc điều a của D:
6.     Tìm tất cả các khoản thuộc cùng điều a trong D có chứa chính xác định lượng X.
7.     Nếu tồn tại duy nhất đúng 1 khoản c* chứa định lượng X và c* khác c:
8.       Thay thế tự động số khoản c thành c* kèm ghi nhận vào nhật ký kỹ thuật của phiên.
9. Đẩy câu trả lời đã hiệu đính qua lớp kiểm duyệt đầu ra (giới hạn chờ 75 giây) trước khi kết thúc luồng NDJSON.
Đầu ra: Câu trả lời sạch ký hiệu định dạng dư, chuẩn Unicode NFC và nhất quán 100% điều, khoản với chứng cứ.
:::

### Không gian hồ sơ nghiên cứu, tiến trình bóc tách cô lập và so sánh đối chiếu

Trong khu vực người dùng đã đăng nhập (hồ sơ nghiên cứu), hệ thống bổ sung hai công cụ xử lý chuyên sâu có kiểm soát tài nguyên nghiêm ngặt:

- **Tìm kiếm web nghiên cứu sâu theo hồ sơ**: Áp dụng tổng ngân sách `180 giây` chia ba pha (`60s` khám phá truy vấn, `105s` đọc và tách đoạn, `15s` lưu bằng chứng), tối đa `5` truy vấn, độ đồng thời `2`, đọc tối đa `3` liên kết và giới hạn `5` trang đầu mỗi tệp PDF.
- **Tiến trình bóc tách tài liệu cá nhân**: Tệp hợp đồng hoặc dự thảo do người dùng tải lên được giới hạn kích thước `<= 20 MB` và `<= 200 trang`. Quá trình đọc cấu trúc danh sách đánh số tự động và bảng biểu trong DOCX/PDF (không chạy nhận dạng chữ trên PDF ảnh quét) được đẩy sang tiến trình con cô lập giới hạn trần **256 MiB RAM** và thời gian chạy tối đa **15 giây**[^fn7] để không bao giờ gây treo máy chủ web chính khi gặp tệp lớn bất thường.
- **So sánh phiên bản đối chiếu và xuất bàn giao**: Thuật toán so khớp chuỗi đối chiếu nội dung từng từ giữa hai phiên bản điều khoản (trần `100 điều` và `250.000 ký tự`) đánh dấu đoạn xóa và đoạn thêm mới; đồng thời kết xuất bản ghi nhớ pháp lý ra tệp `.docx` khổ A4 chuẩn Nghị định số 30/2020/NĐ-CP [@vn_nd30_2020] kèm phụ lục nguồn trích dẫn đã lưu.

## Phân tích và thiết kế hướng đối tượng UML

Kế thừa kiến trúc phân tầng và các đường ống xử lý ở trên, phần này trình bày trọn vẹn bộ mô hình phân tích và thiết kế hướng đối tượng theo chuẩn UML: sơ đồ phân rã kiến trúc giao diện (4 sơ đồ), sơ đồ luồng chính (3 sơ đồ), sơ đồ lớp tách đôi tăng độ nét (2 sơ đồ), sơ đồ ca sử dụng kèm bảng đặc tả (3 sơ đồ), sơ đồ hoạt động (3 sơ đồ), sơ đồ tuần tự mở rộng khổ ngang đầy đủ (3 sơ đồ) và sơ đồ trạng thái (3 sơ đồ).

### Sơ đồ phân rã màn hình và nhóm chức năng

Sơ đồ 2.4 tổng hợp cấu trúc 27 màn hình của toàn hệ thống thành ba phân hệ rõ rệt, làm nền tảng ánh xạ 1:1 sang 27 sơ đồ thiết kế màn hình ở mục 2.6 và 27 ảnh chụp kiểm thử trực tiếp ở Chương 3.

:::figure
kind: diagram
file: ch2-04-so-do-phan-ra-he-thong-giao-dien.png
caption: "Sơ đồ 2.4. Sơ đồ phân rã tổng thể 27 màn hình theo ba phân hệ chức năng của VietLex"
:::

Tách theo từng nhóm người dùng, Sơ đồ 2.5 mô tả phân rã khu vực công khai và tra cứu gồm ba cụm hỏi đáp, tra cứu văn bản 3 cột và hiệu lực – đánh giá (bảo đảm toàn bộ tuyến công khai phản hồi bình thường); Sơ đồ 2.6 mô tả phân rã khu vực tài khoản và hồ sơ nghiên cứu; còn Sơ đồ 2.7 khái quát phân rã 11 chức năng quản trị vận hành bằng giao diện tiếng Việt.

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

Ba luồng tương tác xương sống của người dùng được khái quát qua Sơ đồ 2.8 (hỏi đáp đa lượt và đối chiếu bằng chứng trên trang chủ), Sơ đồ 2.9 (tra cứu siêu dữ liệu và toàn văn, đọc văn bản 3 cột và đối chiếu hiệu lực) và Sơ đồ 2.10 (chu trình làm việc ba bước rút gọn trong hồ sơ nghiên cứu).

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
caption: "Sơ đồ 2.10. Sơ đồ luồng chính quy trình ba bước rút gọn trong hồ sơ nghiên cứu"
:::

### Mô hình lớp hệ thống

Để khắc phục hiện tượng nhồi nhét quá nhiều lớp vào một hình khiến chữ bị nhỏ khi in khổ A4, mô hình lớp của hệ thống được tách rõ thành hai sơ đồ chuyên biệt: Sơ đồ 2.11 đặc tả cụm lớp truy hồi, chuẩn hóa khẩu ngữ và cứu văn bản gốc, mở rộng điều luật, kiểm chứng câu trả lời và bộ chấm Ragas trực tiếp; Sơ đồ 2.12 đặc tả cụm lớp quản lý hồ sơ nghiên cứu ba bước, tiến trình bóc tách tài liệu, so sánh phiên bản đối chiếu và quản trị phiên/hiệu lực.

:::figure
kind: diagram
file: uml-07-lop-truy-hoi-va-kiem-chung.png
caption: "Sơ đồ 2.11. Sơ đồ lớp nhóm dịch vụ truy hồi RAG, mở rộng điều luật và kiểm chứng bằng chứng"
:::

:::figure
kind: diagram
file: uml-08-lop-ho-so-van-ban-va-phien.png
caption: "Sơ đồ 2.12. Sơ đồ lớp nhóm dịch vụ hồ sơ nghiên cứu, xử lý tài liệu và quản lý phiên"
:::

Trên hai sơ đồ lớp, tầng điều phối (`RagPipelineOrchestrator`, `LegalTopicAndRescue`, `RagasLiveEvaluator` và `ResearchWorkspaceService`) chỉ nắm giữ giao diện trừu tượng và các tham số ngân sách cố định (tối đa `12` ứng viên truy hồi nội bộ mỗi nhánh, ngân sách đọc sâu `60 giây`, giới hạn `256 MiB` RAM cho tiến trình tách tài liệu và `180 giây` tìm kiếm web), tách biệt hoàn toàn trách nhiệm giữa truy xuất vector, xác thực mã băm SHA-256, bóc tách tệp tiến trình con, đánh giá chất lượng trực tiếp và ghi nhật ký kiểm toán quản trị.

### Các sơ đồ ca sử dụng và đặc tả chi tiết

Hệ thống phục vụ ba tác nhân với ranh giới quyền hạn rõ ràng: khách truy cập (Sơ đồ 2.13, gồm 7 ca sử dụng UC-01 đến UC-07), người dùng đã đăng nhập kế thừa toàn bộ quyền khách và mở rộng thêm quản lý phiên, hồ sơ, nghiên cứu web và tài liệu cá nhân (Sơ đồ 2.14, UC-08 đến UC-14), và quản trị viên toàn quyền vận hành hệ thống, kiểm tra sức khỏe kho dữ liệu, chạy thử nghiệm chấm Ragas trực tiếp và duyệt sổ đăng ký hiệu lực dùng chung (Sơ đồ 2.15, UC-15 đến UC-22).

:::figure
kind: diagram
file: uml-09-use-case-khach.png
caption: "Sơ đồ 2.13. Sơ đồ ca sử dụng của tác nhân khách truy cập"
:::

:::figure
kind: diagram
file: uml-10-use-case-nguoi-dung.png
caption: "Sơ đồ 2.14. Sơ đồ ca sử dụng của tác nhân người dùng đã đăng nhập"
:::

:::figure
kind: diagram
file: uml-11-use-case-quan-tri-vien.png
caption: "Sơ đồ 2.15. Sơ đồ ca sử dụng của tác nhân quản trị viên hệ thống"
:::

Bảng 2.4 trình bày đặc tả kịch bản chi tiết gồm điều kiện tiên quyết, luồng chính và hậu điều kiện cho sáu ca sử dụng đại diện quan trọng nhất của ba tác nhân.

:::table
caption: Bảng 2.4. Đặc tả kịch bản sáu ca sử dụng đại diện qua ba nhóm tác nhân
col_widths_ratio: [0.14, 0.22, 0.36, 0.28]
| Mã UC | Tác nhân và điều kiện | Luồng sự kiện chính | Ngoại lệ và hậu điều kiện |
|---|---|---|---|
| UC-01 / UC-02 | Khách hoặc người dùng đã đăng nhập; có định danh phiên hợp lệ | Nhập câu hỏi -> NeMo kiểm duyệt đầu vào -> Truy hồi lai và đối chiếu SHA-256 Supabase -> Sinh câu trả lời phát NDJSON -> Bấm mở ngăn bằng chứng xem nguyên văn điều, khoản | Nếu vượt hạn mức trả HTTP 429; nếu hỏi điều luật giả định hệ thống từ chối trung thực và gợi ý điều khoản liên quan thật |
| UC-05 / UC-06 | Khách hoặc người dùng; tra cứu trên kho 6.541 văn bản | Chọn tìm siêu dữ liệu hoặc toàn văn -> Mở trình đọc 3 cột lọc nhanh chương, điều -> Kiểm tra chuỗi sự kiện hiệu lực theo ngày hoặc ghim điều khoản sang hồ sơ | Văn bản chưa đồng bộ sổ hiệu lực hiển thị rõ nhãn chưa xác minh; mọi trích dẫn giữ chuẩn Unicode NFC |
| UC-10 | Người dùng đã đăng nhập, chủ sở hữu hồ sơ | Chọn tệp DOCX/PDF (`<= 20 MB`, `<= 200` trang) -> Đẩy vào tiến trình con (`256 MiB / 15s`) -> Tách mục lục điều khoản và bảng biểu -> Lưu vào danh sách tài liệu hồ sơ | Tệp vượt trần hoặc PDF ảnh quét không chứa lớp chữ bị từ chối an toàn có thông báo lý do; không gây rò bộ nhớ máy chủ |
| UC-11 | Người dùng đã đăng nhập; còn ngân sách web | Nhập câu hỏi hoặc tối đa 3 đường dẫn HTTPS -> Kiểm soát tổng ngân sách `180s` -> Lọc cổng `.gov.vn` -> Bóc trích đoạn có số trang -> Lưu bằng chứng hoặc bấm hủy giữa chừng | Người dùng bấm hủy sẽ dừng gọn các luồng đọc tiếp theo và giữ nguyên trạng thái lịch sử không làm hỏng hồ sơ |
| UC-16 | Quản trị viên có phiên đăng nhập hợp lệ | Mở danh sách 6 nhà cung cấp AI -> Kiểm tra kết nối trực tiếp từng mô hình hoặc đổi ưu tiên định tuyến -> Hệ thống cập nhật cấu hình vận hành và ghi nhật ký | Khách nhận HTTP 401; người dùng thường nhận HTTP 403 trước khi vào được hàm xử lý quản trị |
| UC-20 | Quản trị viên có hồ sơ hiệu lực đã đối chiếu | Kiểm tra bản duyệt chuỗi sự kiện hiệu lực chờ công bố -> Bấm công bố bản duyệt hoặc thu hồi khỏi tra cứu công khai -> Ghi bắt buộc vào bảng nhật ký kiểm toán quản trị | Mọi thay đổi đều lưu vết thời gian UTC, mã quản trị viên và đối tượng tác động phục vụ kiểm toán |
:::

### Các sơ đồ hoạt động

Để làm rõ từng nhánh rẽ điều kiện và phân định trách nhiệm giữa trình duyệt, bộ điều phối xử lý và cụm lưu trữ cùng mô hình AI, Sơ đồ 2.16 sử dụng ba làn bơi cho quy trình hỏi đáp và đối chiếu nguồn chính thức; Sơ đồ 2.17 mô tả nhánh rẽ tra cứu toàn văn trên chỉ mục thân văn bản Qdrant so với lọc siêu dữ liệu trên Supabase; và Sơ đồ 2.18 mô tả quy trình nghiên cứu web chính thức có bóc tách tài liệu trong hồ sơ.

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

### Các sơ đồ tuần tự

Ba kịch bản trao đổi thông điệp theo trục thời gian được đặc tả ở Sơ đồ 2.19 (tương tác 6 đối tượng phát luồng hỏi đáp NDJSON kèm kiểm duyệt NeMo và sửa số khoản), Sơ đồ 2.20 (tương tác tra cứu 4 đối tượng kết nối chỉ mục toàn văn Qdrant với trình đọc Supabase) và Sơ đồ 2.21 (thể hiện trọn vẹn quy trình khởi chạy, kiểm soát ngân sách `180s`, tách tài liệu và hủy bất đồng bộ của tác vụ nghiên cứu web).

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

### Các sơ đồ trạng thái

Các máy trạng thái giúp kiểm soát vòng đời phía trình duyệt và tiến trình nền gồm: Sơ đồ 2.22 (trạng thái phiên hỏi đáp trên trình duyệt: sẵn sàng, đang phát luồng NDJSON, hoàn tất dẫn nguồn, người dùng bấm dừng hoặc rơi vào giới hạn 429 hoặc lỗi mạng cho phép thử lại), Sơ đồ 2.23 (trạng thái lượt nghiên cứu web bất đồng bộ: chờ thực thi, tìm nguồn `.gov.vn`, đọc và bóc tách ở tiến trình con, hoàn tất, đã hủy hoặc hết ngân sách), và Sơ đồ 2.24 (trạng thái tài khoản và phiên đăng nhập kèm chuyển tiếp xác minh email, vô hiệu hóa và thu hồi toàn bộ phiên cũ khi đặt lại mật khẩu).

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

- **Trang chủ hỏi đáp và kết quả đối chiếu bằng chứng (Sơ đồ 2.25 – Sơ đồ 2.26)**: Bố cục gồm thanh điều hướng trên cùng (nút chuyển nhanh sang tìm văn bản, tra cứu hiệu lực, phòng đánh giá, hồ sơ, đăng nhập), thanh bên trái liệt kê các phiên hội thoại gần đây kèm nút thu gọn hoặc mở rộng, ô tìm kiếm tiêu đề và nút tạo phiên mới, ở giữa là vùng câu hỏi gợi ý theo bốn chủ đề thực tiễn hoặc chuỗi bong bóng hỏi đáp đa lượt kèm thanh tiến trình NDJSON trực quan, nút phóng to mở cửa sổ đọc tập trung (hỗ trợ tăng giảm cỡ chữ, sao chép sạch văn bản và xem nhanh danh sách nguồn trích xuất cuối hộp thoại), nút mở ngăn bằng chứng pháp lý, nút lưu vào hồ sơ và nút đánh giá hữu ích hoặc chưa tốt. Khi bấm mở bằng chứng, ngăn trượt bên phải hiển thị tiêu đề nguồn, trạng thái hiệu lực, năm ban hành và nguyên văn điều khoản đã chuẩn hóa Unicode NFC.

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

- **Trang tra cứu siêu dữ liệu và tra cứu toàn văn điều khoản (Sơ đồ 2.27 – Sơ đồ 2.28)**: Giao diện dùng thanh chuyển chế độ hai nút để chọn tìm theo siêu dữ liệu trên Supabase (hỗ trợ lọc kết hợp số hiệu văn bản, loại văn bản, cơ quan ban hành, ngày hiệu lực và lĩnh vực) hoặc tìm toàn văn trong thân điều khoản trên Qdrant (hỗ trợ khớp cụm từ chính xác, nổi bật đoạn trích chứa từ khóa và nút sao chép trích dẫn trực tiếp).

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

- **Trình đọc toàn văn ba cột, tra cứu hiệu lực, phòng đánh giá và trang thông tin dịch vụ (Sơ đồ 2.29 – Sơ đồ 2.32)**: Trình đọc toàn văn văn bản chia màn hình thành ba cột cân đối: cột trái cố định rộng 230 px chứa mục lục toàn bộ chương, điều kèm ô lọc nhanh theo từ khóa; cột giữa hiển thị nội dung đầy đủ từng điều, khoản dễ đọc; cột phải chứa bộ nút thao tác đối chiếu hiệu lực, sao chép dẫn chiếu hoặc liên kết, ghim thẳng điều đang đọc vào hồ sơ nghiên cứu và khung tóm tắt sự kiện hiệu lực đã công bố. Trang tra cứu hiệu lực cho phép nhập số hiệu cùng mốc ngày cần xét để truy lịch sử ban hành, sửa đổi và thay thế từ sổ đăng ký dùng chung. Phòng công bố đánh giá hiển thị minh bạch thông số đánh giá tự động và nút mở xem từng lượt câu hỏi thực nghiệm, bên cạnh hai trang thông tin về quyền riêng tư và điều khoản sử dụng dịch vụ.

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

Nhóm tài khoản và hồ sơ nghiên cứu gồm 8 màn hình phục vụ xác thực người dùng, quản lý không gian làm việc nghiên cứu theo ba bước rút gọn, bóc tách tài liệu cá nhân và biên tập báo cáo bàn giao:

- **Đăng nhập, hạn mức dùng thử, đăng ký và khôi phục mật khẩu (Sơ đồ 2.33 – Sơ đồ 2.34)**: Các biểu mẫu tài khoản đều tích hợp thẻ ẩn chống giả mạo CSRF, hiển thị thông tin hạn mức dùng thử hàng ngày ở khung bên cạnh và tách rõ các luồng đăng ký (kiểm tra trùng email qua chỉ mục duy nhất), xác minh email (được điều khiển tắt an toàn khi chạy kiểm thử tự động), gửi hướng dẫn khôi phục và đặt lại mật khẩu kèm thu hồi tự động các phiên cũ.

:::figure
kind: diagram
file: scr-09-dang-nhap-tai-khoan.png
caption: "Sơ đồ 2.33. Sơ đồ màn hình đăng nhập hệ thống và thẻ theo dõi hạn mức dùng thử"
:::

:::figure
kind: diagram
file: scr-10-dang-ky-va-khoi-phuc.png
caption: "Sơ đồ 2.34. Sơ đồ màn hình đăng ký tài khoản mới, xác minh email và khôi phục mật khẩu"
:::

- **Danh sách hồ sơ, chi tiết tiến độ 3 bước rút gọn, tài liệu cá nhân và bảng bằng chứng (Sơ đồ 2.35 – Sơ đồ 2.37)**: Màn hình danh sách cô lập dữ liệu hoàn toàn theo cặp định danh chủ sở hữu. Khi mở một hồ sơ, thanh bên điều hướng dẫn dắt theo quy trình ba bước rút gọn (`01 / Nguồn & Tài liệu` -> `02 / Phân tích & Rà soát` -> `03 / Báo cáo & Xuất file`) sử dụng thống nhất họ phông chữ Noto Serif để giữ nguyên vẹn dấu tiếng Việt, đồng thời tự động đánh dấu chọn tối đa 10 bằng chứng hợp lệ đầu tiên; vùng trung tâm bố trí bảng quản lý tài liệu cá nhân (hiển thị danh sách điều khoản và bảng biểu bóc từ DOCX/PDF qua tiến trình con 256 MiB / 15 giây) cạnh bảng bằng chứng đã ghim cho phép ghi chú kiểm tra chữ quét hoặc điểm xung đột pháp lý.

:::figure
kind: diagram
file: scr-11-danh-sach-ho-so.png
caption: "Sơ đồ 2.35. Sơ đồ màn hình danh sách hồ sơ nghiên cứu cá nhân và biểu mẫu khởi tạo"
:::

:::figure
kind: diagram
file: scr-12-chi-tiet-ho-so-va-tien-do.png
caption: "Sơ đồ 2.36. Sơ đồ màn hình chi tiết hồ sơ nghiên cứu và quy trình ba bước rút gọn"
:::

:::figure
kind: diagram
file: scr-13-tai-lieu-ca-nhan-va-bang-chung.png
caption: "Sơ đồ 2.37. Sơ đồ màn hình quản lý tài liệu cá nhân, tách điều khoản và bảng bằng chứng"
:::

- **Công cụ nghiên cứu web, trình soạn báo cáo bàn giao và cài đặt tài khoản (Sơ đồ 2.38 – Sơ đồ 2.40)**: Màn hình công cụ nghiên cứu gom khối tra cứu web `.gov.vn` (hiển thị ngân sách 180 giây, các nút tạo kế hoạch, chạy đọc nguồn và hủy yêu cầu) cùng bốn thẻ phân tích (kiểm chứng khẳng định tối đa 10 dòng, dựng dòng thời gian hiệu lực, phân tích bản đọc có bộ kiểm tra thiếu căn cứ và so sánh hai mô hình). Màn hình hoàn thiện bàn giao kết hợp bảng phát hiện rà soát và khối so sánh đối chiếu hai phiên bản (trần 100 điều) với trình soạn thảo xuất bản chuẩn Nghị định 30/2020/NĐ-CP [@vn_nd30_2020]. Trang cài đặt gom nút đăng xuất, bảng thu hồi từng phiên đăng nhập và chức năng xóa toàn bộ dữ liệu hoặc xóa tài khoản.

:::figure
kind: diagram
file: scr-14-cong-cu-nghien-cuu-va-doi-chieu.png
caption: "Sơ đồ 2.38. Sơ đồ màn hình công cụ nghiên cứu web chính thức và kiểm chứng khẳng định"
:::

:::figure
kind: diagram
file: scr-15-trinh-soan-bao-cao-va-phat-hien.png
caption: "Sơ đồ 2.39. Sơ đồ màn hình trình soạn thảo báo cáo bàn giao, so sánh đối chiếu và phát hiện rà soát"
:::

:::figure
kind: diagram
file: scr-16-cai-dat-tai-khoan-va-phien.png
caption: "Sơ đồ 2.40. Sơ đồ màn hình cài đặt tài khoản, quản lý phiên đăng nhập và xóa dữ liệu"
:::

### Nhóm giao diện quản trị vận hành (11 màn hình)

Phân hệ quản trị vận hành dành riêng cho tài khoản quản trị viên, sử dụng thanh bên thu gọn thống nhất 11 mục hoàn toàn bằng tiếng Việt theo dõi toàn diện lưu lượng, số từ tố sử dụng, sức khỏe kho văn bản, đánh giá Ragas trực tiếp, cấu hình AI và nhật ký hệ thống:

- **Tổng quan vận hành, quản trị nhà cung cấp AI, nhật ký yêu cầu và kiểm toán (Sơ đồ 2.41 – Sơ đồ 2.44)**: Màn hình tổng quan trình bày các thẻ chỉ số lưu lượng yêu cầu, 6 nhà cung cấp AI, cảnh báo giới hạn lưu lượng và trạng thái kho 6.541 văn bản; màn hình nhà cung cấp AI liệt kê trạng thái và cho phép kiểm thử kết nối hoặc đổi ưu tiên qua 6 dịch vụ mô hình; màn hình nhật ký yêu cầu hỗ trợ lọc theo trạng thái và mở trang chi tiết hiển thị từng lần gọi mô hình (`input`, `output`, `thinking`, độ trễ) lẫn các lần gọi dịch vụ ngoài; màn hình kiểm toán ghi vết mọi thao tác nhạy cảm của quản trị viên kèm mã yêu cầu và dấu thời gian UTC.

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

- **Quản trị tài khoản, sổ hiệu lực chung, sức khỏe kho luật và phản hồi (Sơ đồ 2.45 – Sơ đồ 2.48)**: Trang tài khoản cho phép tìm theo email và thực hiện thao tác bật hoặc vô hiệu hóa, cấp hoặc hạ quyền quản trị viên và thu hồi phiên (bảng bọc trong khung cuộn ngang an toàn trên màn hình di động 390 px); trang sổ đăng ký hiệu lực duyệt các bản đánh giá hiệu lực từ hồ sơ nghiên cứu để công bố hoặc thu hồi công khai; trang sức khỏe kho luật giám sát toàn bộ 518.255 văn bản tra cứu gốc với bộ nhớ đệm RAM theo dấu thời gian kho, thống kê số bản ghi thiếu ngày ban hành và thiếu nguồn gốc kèm ngưỡng chờ nâng lên 45 giây; trang xử lý phản hồi kết nối trực tiếp đánh giá chưa tốt của người dùng về mã truy vết tương ứng.

:::figure
kind: diagram
file: scr-21-quan-tri-tai-khoan-nguoi-dung.png
caption: "Sơ đồ 2.45. Sơ đồ màn hình quản lý danh sách tài khoản, phân quyền và thu hồi phiên"
:::

:::figure
kind: diagram
file: scr-22-quan-tri-so-hieu-luc.png
caption: "Sơ đồ 2.46. Sơ đồ màn hình quản trị sổ đăng ký hiệu lực pháp luật dùng chung"
:::

:::figure
kind: diagram
file: scr-23-quan-tri-hang-doi-corpus.png
caption: "Sơ đồ 2.47. Sơ đồ màn hình giám sát chất lượng và sức khỏe kho văn bản pháp luật"
:::

:::figure
kind: diagram
file: scr-24-quan-tri-xu-ly-phan-hoi.png
caption: "Sơ đồ 2.48. Sơ đồ màn hình xử lý phản hồi người dùng theo dấu truy vết"
:::

- **Thử nghiệm đánh giá Ragas trực tiếp, thống kê sử dụng thực đo và kiểm tra hệ thống (Sơ đồ 2.49 – Sơ đồ 2.51)**: Ba màn hình phân tích chuyên sâu giúp quản trị viên nhập câu hỏi thử nghiệm cùng đáp án mẫu tùy chọn để chạy chấm điểm trực tiếp năm chỉ số Ragas (kèm thống kê phân bố tối đa 30 loại lỗi theo từng bước xử lý và phân vị độ trễ), theo dõi lượng từ tố thực đo theo từng mô hình và từng ngày (tuyệt đối không ước lượng giả định khi thiếu số liệu gốc từ nhà cung cấp), kiểm tra trạng thái sẵn sàng của bốn kho dịch vụ và danh sách các yêu cầu bị chạm ngưỡng giới hạn lưu lượng.

:::figure
kind: diagram
file: scr-25-quan-tri-chat-luong-va-loi.png
caption: "Sơ đồ 2.49. Sơ đồ màn hình thử nghiệm trực tiếp, chấm điểm Ragas và phân tích lỗi"
:::

:::figure
kind: diagram
file: scr-26-quan-tri-thong-ke-usage.png
caption: "Sơ đồ 2.50. Sơ đồ màn hình thống kê lưu lượng yêu cầu và lượng từ tố thực đo theo dịch vụ"
:::

:::figure
kind: diagram
file: scr-27-quan-tri-he-thong-va-gioi-han.png
caption: "Sơ đồ 2.51. Sơ đồ màn hình giám sát tình trạng dịch vụ, môi trường và giới hạn lưu lượng"
:::

## Thiết kế cơ sở dữ liệu đa kho

Kiến trúc lưu trữ đa kho của hệ thống được mô hình hóa theo ký pháp thực thể liên kết quan hệ (Crow's Foot ERD) trên Sơ đồ 2.52, chia làm hai miền nghiệp vụ rõ ràng gồm 15 thực thể đang vận hành: 4 bảng toàn văn và xuất bản nguyên tử trên Supabase PostgreSQL, 2 chỉ mục Qdrant Cloud chính thức (chỉ mục vector lai và chỉ mục tìm toàn văn cụm từ) và 9 collection nghiệp vụ trên MongoDB Atlas. Mỗi thực thể đều phân tách rõ ngăn khóa chính (`[PK]`), khóa ngoại (`[FK]`), chỉ mục duy nhất (`[UK]`), nhãn động từ liên kết giữa các thực thể và mối đối xứng đồng bộ `1:1:1 Parity`. Hai collection thử nghiệm ngoại tuyến còn lại (`vietlex-embedding-staging` và `vietlex-rerank-staging`) được đặc tả riêng tại Bảng 2.21 và Bảng 2.22.

:::figure
kind: diagram
file: uml-21-erd-da-kho-vietlex.png
caption: "Sơ đồ 2.52. Sơ đồ thực thể kết hợp (ERD) cơ sở dữ liệu đa kho của hệ thống VietLex"
:::

Bảng 2.5 tổng hợp phân bố đối tượng theo ba kho dữ liệu đám mây. Cần ghi nhận minh bạch rằng trên cụm MongoDB Atlas vận hành hiện có tổng cộng 10 collection được tạo lập lịch sử, gồm **9 collection nghiệp vụ cốt lõi** trình bày chi tiết trong đồ án và 1 collection kế thừa trống (`0` bản ghi) không phục vụ bất kỳ luồng chức năng nào của hệ thống nên không đưa vào mô hình thiết kế dữ liệu nghiệp vụ (nhưng vẫn được giữ nguyên trạng khi kiểm tra bảo toàn `mongo_delta = 0` trong Chương 3). Tương tự, toàn bộ các chỉ mục định dạng dữ liệu nhị phân JSON (**BSON**) của MongoDB Atlas đều thu thập đầy đủ tên trường, khóa và TTL, trong khi kiểu BSON chi tiết từng tài liệu mẫu trên môi trường vận hành thực tế được giữ trung thực ở trạng thái `NOT CAPTURED` vì chính sách bảo vệ dữ liệu người dùng.

:::table
caption: Bảng 2.5. Tổng hợp số lượng bảng và collection trình bày theo kho dữ liệu
col_widths_ratio: [0.38, 0.32, 0.30]
| Kho dữ liệu đám mây | Loại đối tượng | Số lượng |
|---|---|---|
| Supabase PostgreSQL (schema `public`) | Bảng toàn văn và xuất bản nguyên tử | 4 |
| Supabase PostgreSQL (schema `public`) | Hàm thủ tục đã rà soát quyền (không lập bảng) | 6 |
| MongoDB Atlas (`Legal-RAG`) | Collection nghiệp vụ vận hành (cộng 1 collection kế thừa rỗng giữ nguyên) | 9 (10 tổng cụm) |
| Qdrant Cloud | Collection chỉ mục vector và văn bản đầy đủ | 4 |
| Tổng thực thể cơ sở dữ liệu (CSDL) thiết kế trong báo cáo |  | 17 bảng / collection nghiệp vụ |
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

Bốn collection Qdrant Cloud phục vụ tuyến truy hồi lai, tìm kiếm toàn văn cụm từ và hai tập thử nghiệm được mô tả chi tiết qua Bảng 2.19 đến Bảng 2.22.

:::table
caption: Bảng 2.19. Cấu trúc collection vietlex-legal-rag-v3-vertex-1024 (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector dày (`dense`) | `size = 1024; distance = Cosine; on_disk = true` | Nhúng từ Vertex AI `gemini-embedding-2` |
| Vector thưa (`sparse`) | `modifier = idf; index_on_disk = true` | Từ tố BM25 tiếng Việt hàm băm 31-bit |
| Số điểm và vector | `224.999` điểm; `449.998` vector đã lập chỉ mục | Trạng thái cụm hoạt động tốt (tăng từ 141.798 điểm cũ) |
| Chỉ mục metadata đi kèm | `issuance_year (integer)`, `document_id (integer)`, `legal_type (keyword)`, `validity_hint (keyword)` | Bốn chỉ mục phục vụ lọc trước truy hồi và điều chỉnh phạt hiệu lực |
:::

:::table
caption: Bảng 2.20. Cấu trúc collection vietlex-legal-body-search-v1 (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Kiến trúc vector | Không dùng vector (`payload-only`) | Lưu trọn siêu dữ liệu và thân văn bản trên đĩa (`on_disk_payload = true`) |
| Số điểm | `6.541` điểm (khớp 1:1 với Supabase) | `indexed_vectors = 0`; trạng thái cụm hoạt động tốt |
| Chỉ mục siêu dữ liệu | `issuance_date (datetime)`, `legal_type (keyword)`, `issuing_authority (keyword)` | Hỗ trợ lọc thuộc tính quy phạm trước khi trích đoạn |
| Chỉ mục thân văn bản | `body`: `tokenizer = word; min_token_len = 1; max_token_len = 128; lowercase; ascii_folding; phrase_matching` | Phục vụ khớp cụm từ chính xác ở chế độ tra cứu toàn văn |
:::

:::table
caption: Bảng 2.21. Cấu trúc collection vietlex-embedding-staging (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector (`unnamed`) | `size = 384; distance = Cosine; on_disk = true` | Lưu nghiệm mô hình thử nghiệm trung gian |
| Số điểm và trạng thái | `2.049` điểm; không có chỉ mục payload riêng | Trạng thái hoạt động tốt (dành cho kiểm thử tách biệt cục bộ) |
:::

:::table
caption: Bảng 2.22. Cấu trúc collection vietlex-rerank-staging (Qdrant Cloud)
col_widths_ratio: [0.30, 0.34, 0.36]
| Thành phần | Thông số cấu hình | Chi tiết chỉ mục và trạng thái |
|---|---|---|
| Vector `colbert` | `size = 96; distance = Cosine; multivector = max_sim; hnsw m = 0` | Lưu trữ phục vụ thử nghiệm tương tác muộn ColBERT [@khattab-2020-colbert] |
| Chỉ mục và số điểm | `created_at (integer)`, `request_id (keyword)`; `0` điểm | Trạng thái hoạt động tốt; giữ rỗng khi vận hành tuyến chính thức |
:::

## Chỉ số và giao thức đánh giá thực nghiệm

Đánh giá chất lượng hệ thống tuân theo hợp đồng đo lường thống nhất nhằm tách bạch năng lực từng tầng xử lý. Với tập N câu hỏi kiểm thử Q, các chỉ số truy hồi chuẩn mực gồm tỷ lệ phủ ở ngưỡng k (Recall@k) và thứ hạng nghịch đảo trung bình (**MRR**) [@doi-10-18653-v1-2021-naacl-main-200]:

:::equation
number: (2.6)
latex: '\text{Recall@}k = \frac{1}{|Q|} \sum_{q \in Q} \mathbf{1}\left(\left|\text{Top}_{k}(q) \cap G(q)\right| > 0\right)'
:::

Trong đó Top_k(q) là tập k ứng viên đầu tiên được hệ thống trả về cho câu hỏi q, G(q) là tập tài liệu hoặc điều khoản chuẩn cần tìm của câu hỏi đó, còn hàm chỉ thị 1(...) nhận giá trị 1 nếu hai tập hợp có ít nhất một phần tử giao nhau và nhận giá trị 0 khi không tìm thấy ứng viên đúng nào.

:::equation
number: (2.7)
latex: '\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_{1}(q)}'
:::

Trong đó rank_1(q) biểu thị vị trí xuất hiện sớm nhất của tài liệu chuẩn trong danh sách xếp hạng đối với câu hỏi q, giúp đo trực tiếp mức độ ưu tiên đưa căn cứ đúng lên nhóm kết quả đầu tiên.

Đối với đánh giá chất lượng câu trả lời theo khung RAGAs [@doi-10-18653-v1-2024-eacl-demo-16], chỉ số độ trung thực (Faithfulness) đo tỷ lệ số mệnh đề s thuộc S(A_q) tách từ câu trả lời A_q có thể suy diễn hợp lệ trực tiếp từ tập đoạn bằng chứng C_q được nạp vào ngữ cảnh đầu vào:

:::equation
number: (2.8)
latex: '\text{Faithfulness}(A_{q}, C_{q}) = \frac{\left|\left\{ s \in S(A_{q}) \mid C_{q} \vdash s \right\}\right|}{\left|S(A_{q})\right|}'
:::

Trong đó ký hiệu `C_q ⊢ s` biểu thị mệnh đề s có đầy đủ căn cứ suy diễn trực tiếp từ tập đoạn bằng chứng C_q, giúp phát hiện các chi tiết tự suy đoán nằm ngoài văn bản quy phạm đã truy xuất.

Bảng 2.23 tổng hợp trọn vẹn bốn nhóm thước đo được theo dõi xuyên suốt Chương 3, đồng thời quy định nguyên tắc báo cáo trung thực mọi trường hợp chưa chạy (`NOT RUN`) do ràng buộc ngân sách trả phí hoặc bỏ qua một trường hợp giám khảo lỗi hạn mức TPM mà không làm tròn tử số hay mẫu số.

:::table
caption: Bảng 2.23. Hệ thống chỉ số đánh giá truy hồi, chất lượng câu trả lời, Ragas và độ trễ
col_widths_ratio: [0.24, 0.44, 0.32]
| Chỉ số | Định nghĩa và ý nghĩa kỹ thuật | Nhóm chỉ số / Vai trò |
|---|---|---|
| `Document Recall@k` | Tỷ lệ câu hỏi có ít nhất một văn bản chuẩn xuất hiện trong k tài liệu đầu tiên | Truy hồi cấp văn bản |
| `Article Recall@k`; `Clause Recall@k` | Tỷ lệ câu hỏi tìm trúng đúng số điều hoặc khoản chuẩn trong k đoạn đầu | Truy hồi cấp điều khoản |
| `Multi-hop coverage` | Tỷ lệ câu hỏi nhiều chặng truy đủ toàn bộ các văn bản bắt buộc kết hợp | Truy hồi đa chặng |
| `token_recall`; `token_f1` | Độ trùng lặp từ vựng với câu trả lời tham chiếu; dùng làm thước đo thứ cấp | Khớp từ vựng thứ cấp |
| `citation_precision` | Tỷ lệ trích dẫn số hiệu văn bản và điều khoản đúng trên tổng trích dẫn được nêu | Độ chính xác trích dẫn |
| `mixed_claim_refusal` | Câu trả lời vừa chứa cụm từ từ chối vừa viện dẫn điều, khoản hoặc dài trên 50 từ (càng thấp càng tốt) | An toàn từ chối |
| Bộ Ragas (`faithfulness`, `answer_accuracy`, `context_precision`, `context_recall`) | Khung đo không cần đáp án hoàn chỉnh bằng mô hình giám khảo trên các câu trả lời đã lưu (không thay thế chuyên gia luật) [@doi-10-18653-v1-2024-eacl-demo-16] | Đánh giá tự động thứ cấp |
| `P50`, `P95` (`TTFT` và `t_total`) | Độ trễ phân vị 50 (trung vị) và 95 tới từ tố đầu tiên và tới khi hoàn tất luồng | Hiệu năng thời gian thực |
:::

[^fn5]: SHA-256 (Secure Hash Algorithm 256-bit) là hàm băm mật mã một chiều tạo dấu vân tay duy nhất độ dài 64 ký tự thập lục phân giúp phát hiện bất kỳ sai khác nào dù chỉ một ký tự trên văn bản gốc.
[^fn6]: Chuẩn Unicode NFC (Normalization Form Canonical Composition) gộp ký tự nền và dấu thanh thành một điểm mã thống nhất, khắc phục lỗi lệch tìm kiếm chuỗi tiếng Việt so với dạng tách dấu NFD thường gặp khi sao chép tệp từ hệ điều hành khác.
[^fn7]: Tách tác vụ đọc tệp người dùng tải lên sang tiến trình con cô lập ngăn rò rỉ bộ nhớ hoặc lỗi giải mã cấu trúc PDF/DOCX làm gián đoạn luồng phục vụ hỏi đáp chung trên máy chủ web.
