---
role: chapter
chapter_number: 1
numbered: true
title: "CHƯƠNG 1: TỔNG QUAN TÀI LIỆU"
---
# CHƯƠNG 1: TỔNG QUAN TÀI LIỆU

## Hệ thống hỏi đáp pháp luật và yêu cầu truy nguồn

Hỏi đáp pháp luật tự động khác biệt căn bản với hỏi đáp kiến thức phổ thông ở ba yêu cầu bắt buộc: mọi nhận định pháp lý phải gắn đúng nguồn văn bản quy phạm pháp luật (VBQPPL), số hiệu điều và khoản phải chính xác tuyệt đối, và câu trả lời không được lấy quy định đã hết hiệu lực làm căn cứ hiện hành [@doi-10-18653-v1-2025-nllp-1-3]. Tập dữ liệu chuẩn **LexGLUE** [@doi-10-18653-v1-2022-acl-long-297] cho thấy văn bản pháp lý có câu dài, cấu trúc phân cấp chặt theo chương, mục, điều, khoản và chứa nhiều thuật ngữ định danh chuyên ngành, khiến các mô hình xử lý ngôn ngữ thông thường giảm độ chính xác khi chuyển miền. Đối với pháp luật Việt Nam [@vn_bhvbqppl2015], nhiều VBQPPL thường xuyên được sửa đổi hoặc thay thế một phần theo thời gian, nên hệ thống tra cứu đáng tin cậy bắt buộc phải phân biệt rõ nguồn gốc văn bản và giữ cảnh báo về tình trạng hiệu lực cho người đọc tự đối chiếu [@vn-blds-2015; @vn-dn-2020].

## Các nghiên cứu liên quan và điểm khác biệt của hệ thống

Kiến trúc tạo sinh tăng cường truy hồi (**RAG**) được nhóm nghiên cứu Lewis đề xuất nhằm kết hợp bộ nhớ tham số của mô hình ngôn ngữ lớn (LLM) với bộ nhớ phi tham số có thể cập nhật bên ngoài [@lewis-2020-rag]. Tuy nhiên, áp dụng nguyên bản mô hình RAG vào kho luật tiếng Việt thường gặp bốn vấn đề phổ biến: truy hồi đơn thuần dễ bỏ sót số hiệu văn bản hoặc tên điều luật cụ thể [@doi-10-18653-v1-2021-naacl-main-200]; cắt đoạn theo độ dài ký tự cố định làm đứt gãy ngoại lệ nằm ở các khoản cuối điều; sử dụng câu trả lời dài không kiểm chứng làm tăng nguy cơ sai lệch so với nguyên văn [@doi-10-18653-v1-2026-eacl-long-8; @doi-10-18653-v1-2024-nllp-1-14]; và thiếu công cụ cho phép người dùng phổ thông đặt câu hỏi bằng cách diễn đạt đời thường.

So với các công trình tham khảo đó, hệ thống **VietLex** tạo ra năm điểm khác biệt kỹ thuật đo được:
- **Kho tuyển chọn bốn tầng kết hợp cắt đoạn bảo toàn cấu trúc điều luật**: Thay vì giữ nguyên toàn bộ hơn nửa triệu văn bản lẫn tạp chất hoặc cắt đoạn đều tăm tắp, hệ thống sàng lọc năm cờ chất lượng, loại tài liệu ngoại ngữ chưa dịch, ưu tiên tầng quy phạm cao và đóng gói từng khoản không cắt rời các điều ngắn.
- **Truy hồi lai và ánh xạ khẩu ngữ tiếng Việt**: Hợp nhất tìm kiếm ngữ nghĩa đa chiều với trọng số từ khóa thưa có hàm bảo toàn phần đầu đoạn, đồng thời chuẩn hóa các cách nói đời thường (*"nghỉ ngang"*, *"thuê trọ"*, *"tiền cọc"*, *"thực tập"*) thành thuật ngữ quy phạm chuẩn trước khi truy xuất và bổ trợ cứu điều khoản gốc.
- **Đối chiếu điều, khoản xác định qua mã băm SHA-256**: Mọi trích dẫn sinh ra đều được kiểm dò lại với tập bằng chứng mở rộng từ kho toàn văn; các trích dẫn không xác thực hoặc điều luật giả định bị từ chối thay vì ép mô hình suy đoán.
- **Không gian hồ sơ nghiên cứu ba bước cô lập**: Mở rộng từ khung hỏi đáp đơn lẻ sang quy trình làm việc khép kín gồm nạp nguồn chính thức từ tên miền nhà nước, tách tài liệu cá nhân trong tiến trình con riêng, kiểm chứng khẳng định và xuất báo cáo đúng chuẩn văn thư.
- **Tích hợp đánh giá chất lượng trực tiếp đa mô hình**: Cho phép quản trị viên vừa theo dõi sức khỏe kho văn bản, vừa chạy thử câu hỏi thực tế để chấm năm chỉ số trên hệ đo **Ragas** ngay trên web qua cơ chế dự phòng ba nhà cung cấp trí tuệ nhân tạo.

## Cơ sở lý thuyết về truy hồi, hợp nhất xếp hạng và kiểm chứng

### Truy hồi từ khóa thưa với hàm BM25

Hàm xếp hạng xác suất kinh điển **BM25** (Best Matching 25) [@robertson-2009-bm25] tính điểm tương đồng giữa truy vấn *q* và văn bản *d* dựa trên tần suất từ tố có bão hòa phi tuyến và chuẩn hóa theo độ dài trung bình tài liệu[^fn3]. Trong tiếng Việt, từ ghép đa âm tiết (như *"thử việc"*, *"đặt cọc"*, *"tập nghề"*) mang nghĩa khác hoàn toàn khi tách rời từng tiếng. Kết quả khảo sát gần đây [@doi-10-18653-v1-2026-findings-eacl-110] xác nhận việc tách từ tiếng Việt trước khi băm từ khóa thưa giúp tăng rõ rệt độ chính xác tìm kiếm đối với các văn bản chứa số hiệu quy phạm hoặc cụm thuật ngữ chuyên môn.

### Truy hồi ngữ nghĩa dày và tái xếp hạng

Trong nhánh ngữ nghĩa, phương pháp **Dense Passage Retrieval** [@doi-10-18653-v1-2020-emnlp-main-550] và kiến trúc mạng song sinh **Sentence-BERT** [@doi-10-18653-v1-d19-1410] ánh xạ câu hỏi và đoạn văn bản vào cùng không gian vector liên tục, giải quyết tốt trường hợp đồng nghĩa hoặc câu hỏi đời thường không trùng mặt chữ. Tập chuẩn đánh giá diện rộng **MTEB** [@doi-10-18653-v1-2023-eacl-main-148] chỉ ra hiệu suất cân bằng của các mô hình nhúng kích thước `1.024` chiều khi dùng với thước đo góc Cosine. Với bước xếp hạng lại phía sau, các thiết kế dùng mã hóa tương tác trễ như **ColBERT** [@khattab-2020-colbert] hoặc bộ phân loại chéo **BERT Re-ranker** [@nogueira2019rerank] thường tăng độ chính xác thứ hạng đầu nhưng đội mạnh độ trễ và chi phí bộ nhớ đệm, do đó **VietLex** lựa chọn hợp nhất hai nhánh lai kết hợp mở rộng điều luật nguyên bản từ kho quan hệ.

### Hợp nhất thứ hạng nghịch đảo (RRF) và hợp nhất theo phân phối (DBSF)

Để dung hòa danh sách kết quả từ nhánh vector dày (dùng khoảng cách Cosine) và nhánh từ khóa thưa (dùng điểm BM25 không bị chặn trên), hệ thống kết hợp hai kỹ thuật hợp nhất không phụ thuộc thang đo ban đầu[^fn4]. Hai công thức hợp nhất được xác định như sau:

:::equation
number: (1.1)
latex: '\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_{r}(d)}, \quad k = 60'
:::

Trong đó, *R* là tập các tuyến truy hồi tham gia hợp nhất, *d* là đoạn văn bản được chấm điểm, thứ hạng ở mẫu số là vị trí của *d* trong danh sách kết quả trên từng tuyến *r*, và hằng số làm trơn *k = 60* giúp giảm dao động điểm giữa các kết quả đứng cuối bảng.

:::equation
number: (1.2)
latex: 'z_{r}(d) = \min\left(1,\; \max\left(0,\; \frac{s_{r}(d) - \mu_{r}}{3\sigma_{r}} + 0{,}5\right)\right)'
:::

Trong đó, điểm thô của đoạn *d* trên tuyến *r* được chuẩn hóa theo giá trị trung bình *μ* và độ lệch chuẩn *σ* của tập ứng viên trong tuyến đó, rồi giới hạn về đoạn `[0; 1]` trước khi cộng trọng số cân bằng hai nhánh.

Bảng 1.1 đối chiếu các cách tiếp cận truy hồi phổ biến trong bài toán tìm kiếm VBQPPL tiếng Việt.

:::table
caption: Bảng 1.1. So sánh các hướng tiếp cận truy hồi cho văn bản pháp luật
col_widths_ratio: [0.22, 0.28, 0.28, 0.22]
| Hướng tiếp cận | Điểm mạnh chính | Giới hạn với luật Việt Nam | Vai trò trong hệ thống |
|---|---|---|---|
| Từ khóa thưa BM25 | Khớp chính xác số hiệu văn bản, tên điều và thuật ngữ cứng | Dễ bỏ sót câu hỏi diễn đạt khẩu ngữ đời thường | Nhánh thưa `31 bit` bảo vệ `64` từ đầu đoạn |
| Ngữ nghĩa dày (Dense Vector) | Hiểu ý định câu hỏi đồng nghĩa khi thiếu từ khóa | Đôi khi nhầm các số điều có cấu trúc câu tương đồng | Nhánh dày `1.024` chiều nhúng ngữ nghĩa văn bản |
| Tái xếp hạng chéo / ColBERT | Chấm điểm tương tác chi tiết cặp câu hỏi và đoạn | Độ trễ cao, đòi hỏi dung lượng bộ nhớ lớn | Thử nghiệm đối chứng nhưng loại khỏi tuyến chính để giữ độ trễ thấp |
| Hợp nhất lai RRF + DBSF | Cân bằng cả khớp số hiệu lẫn hiểu ngữ nghĩa đời thường | Cần hiệu chỉnh trọng số khi độ lệch phân bố điểm thay đổi | Cốt lõi tìm kiếm lai trộn cân bằng `0,5 RRF + 0,5 DBSF` |
:::

## Khung đánh giá hệ thống RAG và công nghệ sử dụng

Về mặt đánh giá, bộ khung **Ragas** [@doi-10-18653-v1-2024-eacl-demo-16] đề xuất đo chất lượng độc lập theo năm chỉ tiêu gồm độ bám sát nguồn luật, độ đúng trọng tâm câu hỏi, độ tập trung của ngữ cảnh tìm được, độ bao phủ ngữ cảnh tham chiếu và độ chính xác đối chiếu đáp án mẫu. Bộ khung này giúp tách bạch rạch ròi lỗi tìm thiếu điều luật (lỗi ở bước truy hồi) với lỗi mô hình tự suy diễn ngoài bằng chứng (lỗi ở bước sinh văn bản).

Về kỹ thuật và công nghệ nền tảng, hệ thống được hiện thực hoàn chỉnh bằng ngôn ngữ **Python** với khung ứng dụng web bất đồng bộ **FastAPI** và mẫu giao diện **Jinja2**; tầng lưu trữ sử dụng song song **SQLite** chuẩn hóa nén dữ liệu tại chỗ, **Supabase PostgreSQL** cho kho toàn văn và tìm kiếm toàn văn (**FTS**) thông qua chỉ mục đảo tổng quát (**GIN**), **Qdrant Cloud** cho tìm kiếm vector lai và tìm cụm từ, cùng **MongoDB Atlas** để quản lý phiên hội thoại, hồ sơ nghiên cứu, nhật ký kiểm toán và phản hồi người dùng. Các dịch vụ mô hình ngôn ngữ lớn được định tuyến linh hoạt qua **Google Vertex AI**, **Google Gemini**, **Groq**, **OpenRouter**, **NVIDIA NIM** và cổng trung chuyển **OmniGate**; tính năng đọc nguồn web chính thức dùng dịch vụ tìm kiếm giới hạn tên miền nhà nước, hỗ trợ đọc tài liệu cá nhân định dạng DOCX, PDF kèm khả năng nhận dạng ký tự quang học (OCR) từ bản quét và kiểm tra liên kết qua địa chỉ tài nguyên thống nhất (URL).

## Khoảng trống kỹ thuật và vòng đời cải tiến hệ thống

Từ kết quả rà soát tài liệu và đo đạc thực nghiệm, **Sơ đồ 1.1** tóm tắt mối liên hệ giữa bốn khoảng trống của hệ thống hỏi đáp thuần, giải pháp kiến trúc mà đề tài chọn cài đặt và các chỉ tiêu kiểm chứng đạt được. **Sơ đồ 1.2** minh họa vòng đời bốn trụ cột liên kết khép kín từ tuyển chọn dữ liệu sạch, truy hồi kiểm chứng nguồn, làm việc theo hồ sơ nghiên cứu cho tới theo dõi nhật ký thực tế nhằm bổ sung liên tục vào `2.614` bài kiểm thử TDD (`2.578` kiểm thử máy chủ và `36` kiểm thử giao diện trình duyệt).

:::figure
kind: diagram
file: ch1-01-khoang-trong-rag-phap-ly.png
caption: "Sơ đồ 1.1. Đối chiếu các khoảng trống của RAG thuần, giải pháp kiến trúc hệ thống đề xuất và chỉ tiêu kiểm chứng"
:::

:::figure
kind: diagram
file: ch1-02-vong-doi-he-thong-vietlex.png
caption: "Sơ đồ 1.2. Vòng đời bốn trụ cột vận hành và cải tiến liên tục của hệ thống VietLex"
:::

[^fn3]: Hệ số k1 = 1,2 điều tiết mức bão hòa khi một từ khóa lặp lại nhiều lần, còn b = 0,75 phạt độ dài đoạn văn bản vượt mức trung bình toàn kho avgdl = 979,12 từ tố.
[^fn4]: Phương pháp RRF dùng k = 60 để giảm biến động của các vị trí xếp hạng chót, còn DBSF chuẩn hóa tuyến tính điểm số về đoạn [0, 1] quanh giá trị trung bình và độ lệch chuẩn của từng tập ứng viên trước khi cộng trọng số bằng nhau (0,5 và 0,5).
