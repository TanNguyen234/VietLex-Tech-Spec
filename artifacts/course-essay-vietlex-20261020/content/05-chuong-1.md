---
role: chapter
chapter_number: 1
numbered: true
title: "CHƯƠNG 1: TỔNG QUAN TÀI LIỆU"
---
# CHƯƠNG 1: TỔNG QUAN TÀI LIỆU

## Hệ thống hỏi đáp pháp luật và yêu cầu truy nguồn

Khác với hỏi đáp kiến thức phổ thông, hệ thống hỏi đáp pháp luật yêu cầu mọi khẳng định chuyên môn đều phải truy ngược được về văn bản quy phạm pháp luật cụ thể, chỉ rõ số hiệu, năm ban hành, Điều, Khoản, Điểm và trạng thái hiệu lực tại thời điểm phát sinh sự kiện pháp lý [@doi-10-18653-v1-2024-nllp-1-14]. Các nghiên cứu chuẩn mực trong lĩnh vực xử lý ngôn ngữ tự nhiên pháp lý như bộ chuẩn đa nhiệm vụ LexGLUE [@doi-10-18653-v1-2022-acl-long-297] cho thấy văn bản luật có đặc trưng câu dài, thuật ngữ chuyên ngành chặt chẽ và mối liên kết chéo dày đặc giữa các điều khoản, khiến mô hình ngôn ngữ tiền huấn luyện tổng quát khó suy luận chính xác nếu không được neo trực tiếp vào kho văn bản gốc.

Khi quy mô kho văn bản pháp luật mở rộng lên hàng trăm nghìn tài liệu, bài toán truy hồi đối mặt đồng thời hai nguy cơ: thứ nhất là truy hồi thiếu ngữ cảnh liên quan khiến mô hình trả lời không đầy đủ các điều kiện ngoại lệ hoặc chuyển tiếp; thứ hai là nhiễu ngữ cảnh khi đưa vào quá nhiều đoạn văn bản cùng chủ đề nhưng thuộc các nghị định, thông tư đã hết hiệu lực [@doi-10-18653-v1-2025-nllp-1-3]. Do đó, yêu cầu truy nguồn trong VietLex không dừng ở việc liệt kê tài liệu tham khảo chung mà phải đạt tới cấp độ điều khoản có đối chiếu tính toàn vẹn nội dung và từ chối trung thực khi điều luật được hỏi không tồn tại trong nguồn chứng cứ.

## Tạo sinh tăng cường truy hồi

Kiến trúc Tạo sinh tăng cường truy hồi (RAG) do Lewis và cộng sự đề xuất [@lewis-2020-rag] kết hợp bộ nhớ tham số của mô hình ngôn ngữ sinh tuần tự với bộ nhớ phi tham số là chỉ mục văn bản ngoài có thể cập nhật độc lập. Cách tiếp cận này đặc biệt phù hợp với miền pháp luật vì khi Quốc hội hoặc Chính phủ ban hành luật và nghị định mới, hệ thống chỉ cần cập nhật chỉ mục truy hồi mà không cần huấn luyện lại toàn bộ trọng số mô hình ngôn ngữ.

Tuy nhiên, đối với tài liệu quy phạm pháp luật chứa nhiều bảng biểu định mức (như bảng mức lương tối thiểu vùng theo Nghị định, biểu thuế hoặc danh mục xử phạt hành chính), nghiên cứu T2-RAGBench chỉ ra rằng các tuyến RAG chỉ tách đoạn văn bản thuần thường làm biến dạng cấu trúc bảng và thất bại ở các câu hỏi kết hợp văn bản với số liệu định lượng [@doi-10-18653-v1-2026-eacl-long-8]. Trên cơ sở đó, một hệ thống RAG pháp lý hiện đại phải bảo toàn được ranh giới logic của Điều, Khoản và bảng phụ lục trong suốt quá trình cắt đoạn và mở rộng ngữ cảnh [@doi-10-18653-v1-2025-nllp-1-3].

## Truy hồi lai, hợp nhất xếp hạng và tái xếp hạng

### Truy hồi từ khóa thưa với BM25

Hàm xếp hạng xác suất BM25 [@robertson-2009-bm25] vẫn giữ vai trò không thể thay thế trong truy hồi pháp luật vì người dùng thường tra cứu chính xác theo số hiệu văn bản (ví dụ `45/2019/QH14`), tên điều luật cụ thể (`Điều 25`) hoặc cụm từ pháp lý chuyên ngành (`đơn phương chấm dứt hợp đồng lao động`). Điểm tương đồng BM25 giữa truy vấn q và đoạn văn bản d được chuẩn hóa trong VietLex theo công thức:

:::equation
number: (1.1)
text: "BM25(q, d) = ∑_{t ∈ q} IDF(t)·[f(t, d)(k1 + 1)] / [f(t, d) + k1(1 - b + b|d|/avgdl)]"
:::

Trong đó f(t, d) là tần suất từ tố tiếng Việt t sau tách từ trong đoạn d, |d| là độ dài văn bản theo từ tố, `avgdl` là độ dài trung bình toàn kho, k1 điều chỉnh độ bão hòa tần suất từ và b kiểm soát mức phạt chuẩn hóa độ dài tài liệu [@robertson-2009-bm25]. Thực nghiệm truy hồi thông tin tiếng Việt cho thấy việc kết hợp tách từ tiếng Việt với chỉ mục thưa giúp cải thiện rõ rệt khả năng bắt trúng từ ghép Hán–Việt so với tách khoảng trắng thô [@doi-10-18653-v1-2026-findings-eacl-110].

### Truy hồi ngữ nghĩa dày và tái xếp hạng

Các mô hình bộ mã hóa đôi (bi-encoder) như Sentence-BERT [@doi-10-18653-v1-d19-1410] và Dense Passage Retrieval (DPR) [@doi-10-18653-v1-2020-emnlp-main-550] biểu diễn cả câu hỏi lẫn đoạn văn thành các vector liên tục trong không gian chung, cho phép tìm kiếm tương đồng ngữ nghĩa bằng khoảng cách Cosine ngay cả khi câu hỏi dùng ngôn từ đời thường (như “người học việc”, “giấy tay”) thay vì thuật ngữ pháp điển:

:::equation
number: (1.2)
text: "sim_cosine(u, v) = (u · v) / (||u||_2 · ||v||_2)"
:::

Bộ chuẩn MTEB [@doi-10-18653-v1-2023-eacl-main-148] chứng minh sự khác biệt hiệu năng đáng kể giữa các mô hình nhúng trên nhiều tác vụ truy hồi khác nhau, khẳng định cần đo lường thực tế trên tập văn bản đích thay vì suy đoán từ điểm tổng quát. Ngoài lớp truy hồi hai nhánh, các kiến trúc xếp hạng lại (re-ranking) như bộ mã hóa chéo BERT [@nogueira2019rerank] hoặc tương tác muộn đa vector ColBERT [@khattab-2020-colbert] có độ phân giải ngữ nghĩa cao ở mức cặp câu hỏi–đoạn văn nhưng tiêu tốn độ trễ và phụ thuộc hạn mức dịch vụ từ xa.

### Hợp nhất thứ hạng nghịch đảo (RRF) và hợp nhất theo phân phối (DBSF)

Để kết hợp kết quả từ hai nhánh bất đồng thang điểm là vector dày (Cosine thuộc [-1, 1]) và vector thưa (BM25 không bị chặn trên), phương pháp Hợp nhất thứ hạng nghịch đảo RRF [@cormack-2009-rrf] chỉ sử dụng thứ hạng r_m(d) của tài liệu d trong từng nhánh tìm kiếm m ∈ M:

:::equation
number: (1.3)
text: "RRF(d) = ∑_{m ∈ M} 1 / (k + r_m(d))   (với k = 60)"
:::

Song song với RRF, hợp nhất theo phân phối điểm số (DBSF) chuẩn hóa điểm thô từng nhánh theo trung bình và độ lệch chuẩn của tập ứng viên truy vấn trước khi tổ hợp tuyến tính, giúp bảo toàn khoảng cách độ tin cậy giữa ứng viên đứng đầu và phần đuôi dài. Bảng 1.1 tổng hợp ưu điểm, hạn chế và vai trò kiến trúc của năm nhóm kỹ thuật truy hồi được cân nhắc trong VietLex.

:::table
caption: Bảng 1.1. So sánh các hướng tiếp cận truy hồi cho văn bản pháp luật
source: "Tổng hợp từ [@robertson-2009-bm25; @cormack-2009-rrf; @doi-10-18653-v1-2020-emnlp-main-550; @khattab-2020-colbert; @nogueira2019rerank] và thiết kế tuyến V3/V4."
col_widths_ratio: [0.24, 0.28, 0.24, 0.24]
| Hướng tiếp cận | Ưu điểm chính | Hạn chế | Vai trò trong VietLex |
|---|---|---|---|
| Khớp từ khóa, số hiệu và toàn văn (BM25, FTS) | Bắt chính xác số hiệu văn bản, số Điều, cụm thuật ngữ chuyên ngành trên cơ chế xác suất BM25 [@robertson-2009-bm25] | Dễ trượt câu hỏi diễn đạt đời thường khác với ngôn từ pháp điển [@doi-10-18653-v1-2026-findings-eacl-110] | Chỉ mục từ khóa thưa Qdrant V3 kết hợp tìm toàn văn trên chỉ mục text và FTS GIN của Supabase |
| Vector dày (Dense Embedding) | Bộ mã hóa đôi biểu diễn đồng nghĩa ngữ nghĩa, tra cứu láng giềng gần rất nhanh [@doi-10-18653-v1-2020-emnlp-main-550; @doi-10-18653-v1-d19-1410] | Dễ làm mờ khác biệt nhỏ về số hiệu hoặc số Khoản lân cận trong cùng một Điều | Vector dày 1.024 chiều mô hình Vertex AI (`gemini-embedding-2`) lưu trữ trên đĩa |
| Truy hồi lai Dense + Sparse, hợp nhất RRF và DBSF | Kết hợp ưu thế bắt số hiệu chính xác và đồng nghĩa ngữ nghĩa không lệ thuộc thang điểm thô [@cormack-2009-rrf] | Phụ thuộc chất lượng phân đoạn và bước lọc hậu truy hồi theo hiệu lực pháp lý | Tuyến truy hồi chính V3 trên Qdrant Cloud trộn đều `0,5 * RRF + 0,5 * DBSF` |
| Tái xếp hạng Cross-Encoder và tương tác muộn ColBERT | Đánh giá tương tác chéo chi tiết từng cặp truy vấn – đoạn văn [@nogueira2019rerank; @khattab-2020-colbert] | Tăng độ trễ suy luận cuối phiên và phụ thuộc dịch vụ bên ngoài | Nằm ở tuyến dự phòng kế thừa (legacy), nhường đường cho tuyến V3/V4 tốc độ cao |
| Tìm kiếm web chính thức hai tầng (Tavily) | Bổ sung kịp thời văn bản mới ban hành (ví dụ nghị định lương mới) chưa kịp nạp vào kho nội bộ | Cần cơ chế lọc tên miền nghiêm ngặt để không đưa trang tin/blog làm căn cứ pháp lý | Tầng 1 chỉ tin cậy cổng `.gov.vn` (trừ trang tin/dự thảo); tầng 2 chỉ dùng làm gợi ý |
:::

## Đánh giá hệ thống RAG

Đánh giá khách quan hệ thống hỏi đáp có truy nguồn đòi hỏi tách bạch giữa năng lực truy hồi (tài liệu, Điều, Khoản vàng có nằm trong top-k hay không) và năng lực sinh câu trả lời (mức độ trung thực với ngữ cảnh, độ chính xác câu trả lời và trích dẫn). Các bộ chuẩn tri thức lớn như KILT [@doi-10-18653-v1-2021-naacl-main-200] nhấn mạnh tiêu chuẩn kết hợp đánh giá truy xuất bằng chứng với kết quả sinh văn bản trên cùng một thước đo. Trong thực hành triển khai RAG, khung đánh giá tự động không cần đáp án tham chiếu toàn phần RAGAs [@doi-10-18653-v1-2024-eacl-demo-16] sử dụng mô hình giám khảo để lượng hóa bốn trục chính: `faithfulness` (mức độ mọi mệnh đề trong câu trả lời được suy ra từ ngữ cảnh truy hồi), `answer_accuracy`, `context_precision` và `context_recall`.

Bên cạnh bộ đánh giá LLM-Judge mang tính tham chiếu thứ cấp, hệ thống hỏi đáp pháp lý bắt buộc phải bổ sung các phép kiểm định tất định trên độ chính xác trích dẫn và chỉ số cảnh báo an toàn `mixed_claim_refusal` — phát hiện các câu trả lời vừa tuyên bố từ chối vừa viện dẫn điều luật gây mâu thuẫn cho người dùng [@doi-10-18653-v1-2024-nllp-1-14; @doi-10-18653-v1-2026-eacl-long-8].

## Văn bản pháp luật Việt Nam và trạng thái hiệu lực

Hệ thống văn bản quy phạm pháp luật Việt Nam được tổ chức theo thứ bậc hiệu lực pháp lý quy định tại Luật Ban hành văn bản quy phạm pháp luật năm 2015 [@vn_bhvbqppl2015]: đứng đầu là Hiến pháp, tiếp đến là Bộ luật, Luật và Nghị quyết của Quốc hội (như Bộ luật Dân sự 2015 [@vn-blds-2015], Bộ luật Lao động 2019 [@vn-blld-2019], Luật Doanh nghiệp 2020 [@vn-dn-2020]), Pháp lệnh/Nghị quyết Ủy ban Thường vụ Quốc hội, Nghị định của Chính phủ và Thông tư của Bộ trưởng/Thủ trưởng cơ quan ngang bộ. Về thể thức trình bày hành chính và lập hồ sơ văn bản bàn giao, Nghị định số 30/2020/NĐ-CP [@vn_nd30_2020] chuẩn hóa khổ giấy A4, lề trang, phông chữ tiếng Việt và quy chuẩn đánh số phần mục.

Điểm thách thức cốt lõi của miền dữ liệu pháp luật Việt Nam là tính biến động hiệu lực theo thời gian thực: một câu hỏi về lương tối thiểu vùng hay bảo hiểm xã hội một lần tại năm 2026 không thể áp dụng nguyên văn các nghị định, luật cũ trước đó nếu đã có văn bản thay thế hoặc quy định chuyển tiếp. Vì vậy, thiết kế của VietLex phân định rõ ba cơ chế kiểm soát thời hiệu: gắn thẻ trạng thái `superseded` khi nạp kho, áp dụng hàm phạt xếp hạng đối với văn bản hết hiệu lực trừ khi người dùng hỏi rõ mốc năm lịch sử, và duy trì Sổ đăng ký hiệu lực dùng chung được quản trị viên phê duyệt công bố.

## Nguồn dữ liệu, dịch vụ và công nghệ sử dụng

Về nền tảng dữ liệu và hạ tầng phần mềm, hệ thống VietLex V4 vận hành trên kiến trúc đa kho tách biệt rõ trách nhiệm lưu trữ:

- **Dữ liệu nguồn quy phạm**: Tập dữ liệu gốc tiếng Việt chuẩn hóa trong kho SQLite nén Zstd dung lượng 3,31 GB gồm 518.255 văn bản quy phạm pháp luật, được lọc chất lượng và tuyển chọn theo bốn tầng xuống kho trọng tâm 6.541 văn bản phục vụ đám mây.
- **Kho toàn văn quan hệ (Supabase PostgreSQL)**: Lưu trữ toàn văn 6.541 văn bản đã chuẩn hóa Unicode NFC kèm mã băm SHA-256 và ba bảng phục vụ xuất bản đoạn văn bản nguyên tử (`legal_body_runs`, `legal_body_passages`, `legal_body_active`), hỗ trợ tìm kiếm toàn văn qua chỉ mục GIN.
- **Kho chỉ mục vector lai (Qdrant Cloud)**: Lưu trữ collection chính V3 gồm 224.999 điểm vector (mỗi điểm gắn đồng thời một vector dày 1.024 chiều từ Google Vertex AI `gemini-embedding-2` theo khoảng cách Cosine và một vector thưa BM25 có trọng số IDF; tổng 449.998 vector đã lập chỉ mục ở trạng thái `green`) cùng collection tìm kiếm toàn văn cụm từ `vietlex-legal-body-search-v1` (6.541 điểm) và hai collection thử nghiệm dự phòng.
- **Kho vận hành và nhật ký (MongoDB Atlas)**: Lưu trữ phiên người dùng, phiên đăng nhập, mã xác minh đặt lại mật khẩu, hạn mức sử dụng demo, hồ sơ nghiên cứu luật sư, nhật ký hội thoại, nhật ký đánh giá/phản hồi, nhật ký kiểm toán quản trị và bộ đệm tài liệu thô.
- **Tầng ứng dụng, kiểm duyệt và mô hình sinh**: Máy chủ web bất đồng bộ FastAPI cùng mẫu giao diện Jinja2 phát luồng NDJSON; bộ kiểm duyệt hai đầu NeMo Guardrails bảo vệ đầu vào/đầu ra; bộ định tuyến 6 nhà cung cấp LLM (Google Vertex AI, Gemini API, Groq, OpenRouter, NVIDIA NIM, OmniGate); cùng dịch vụ tìm kiếm web chính thức hai tầng Tavily.

## Khoảng trống và định hướng của VietLex

Tổng hợp các khoảng trống giữa yêu cầu thực tế của người tra cứu pháp luật Việt Nam với các hệ thống RAG thông thường, VietLex xác định bốn hướng khắc phục trọng tâm (minh họa ở Sơ đồ 1.1) và khép kín thành vòng đời bốn trụ cột vận hành – cải tiến liên tục (Sơ đồ 1.2).

:::figure
kind: diagram
file: ch1-01-khoang-trong-rag-phap-ly.png
caption: "Sơ đồ 1.1. Đối chiếu các khoảng trống của RAG thuần, giải pháp kiến trúc VietLex V4 và chỉ tiêu kiểm chứng"
:::

Trên Sơ đồ 1.1, bốn nút thắt kinh điển gồm bịa đặt số điều khoản, cắt đoạn phá vỡ cấu trúc Điều/Khoản, trả nhầm văn bản hết hiệu lực và trộn nguồn web không chính thống đều được giải quyết bằng các lớp xử lý kỹ thuật độc lập, tách rời trách nhiệm khỏi mô hình ngôn ngữ lớn thuần túy [@doi-10-18653-v1-2025-nllp-1-3; @doi-10-18653-v1-2026-findings-eacl-110]. Để giữ hệ thống ổn định trong quá trình tiến hóa dữ liệu và quy định mới, toàn bộ kiến trúc được tổ chức theo bốn trụ cột khép kín thể hiện ở Sơ đồ 1.2.

:::figure
kind: diagram
file: ch1-02-vong-doi-he-thong-vietlex.png
caption: "Sơ đồ 1.2. Vòng đời bốn trụ cột vận hành và cải tiến liên tục của hệ thống VietLex"
:::

Cụ thể, trụ cột tuyển chọn dữ liệu bốn tầng cung cấp nền chứng cứ sạch và đồng bộ 1:1:1 giữa Supabase và Qdrant; trụ cột truy hồi – kiểm chứng bảo đảm tính xác thực ở mức Điều, Khoản và tên miền `.gov.vn`; trụ cột hồ sơ nghiên cứu trao công cụ rà soát tài liệu và xuất báo cáo chuẩn cho người dùng chuyên nghiệp; và trụ cột quản trị – đánh giá ghi nhận mọi lỗi thực tế vào tập kiểm thử hồi quy TDD (2.556 test ngoại tuyến) nhằm liên tục hiệu chỉnh hệ thống qua từng phiên bản.
