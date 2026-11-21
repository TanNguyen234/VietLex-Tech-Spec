---
role: intro
title: MỞ ĐẦU
---
# MỞ ĐẦU

## Đặt vấn đề

Việc tra cứu và áp dụng văn bản quy phạm pháp luật tại Việt Nam đòi hỏi độ chính xác đồng thời ở cả ba phương diện: đúng văn bản, đúng Điều, Khoản cụ thể và đúng trạng thái hiệu lực tại thời điểm áp dụng [@vn_bhvbqppl2015]. Trong thực tiễn, hệ thống văn bản pháp luật gồm nhiều cấp ban hành liên thông từ Hiến pháp, Bộ luật, Luật đến Nghị định, Nghị quyết và Thông tư, thường xuyên phát sinh các quan hệ sửa đổi, bổ sung, bãi bỏ từng phần hoặc thay thế toàn bộ. Nếu chỉ tìm kiếm bằng từ khóa rời rạc, người tra cứu dễ bỏ sót các quy định diễn đạt theo ngôn ngữ pháp lý khác với câu hỏi đời thường; ngược lại, nếu dùng mô hình ngôn ngữ lớn sinh câu trả lời trực tiếp không gắn cơ chế truy nguồn chặt chẽ, hệ thống có nguy cơ bịa đặt số hiệu văn bản, nhầm số Khoản trong cùng một Điều hoặc trích dẫn quy định đã hết hiệu lực [@doi-10-18653-v1-2024-nllp-1-14; @doi-10-18653-v1-2025-nllp-1-3].

Do đó, một hệ thống hỗ trợ tra cứu và nghiên cứu pháp luật đáng tin cậy cần kết hợp chặt chẽ giữa kho dữ liệu chuẩn hóa theo cấu trúc phân cấp quy phạm, tuyến truy hồi lai kết hợp ngữ nghĩa và từ khóa, cơ chế xếp hạng theo hiệu lực pháp lý và thời điểm ban hành, quy trình kiểm chứng Điều, Khoản mang tính xác định, cùng không gian làm việc hồ sơ cho phép đối chiếu nguyên văn văn bản gốc. Đồ án tập trung thiết kế, chuẩn hóa tài liệu kỹ thuật có thể tái lập và đánh giá toàn diện hệ thống **VietLex V4** nhằm giải quyết trọn vẹn bài toán này.

## Tên đề tài và tính thực tiễn

Tên đề tài: **Xây dựng hệ thống tra cứu và nghiên cứu pháp luật Việt Nam ứng dụng RAG đa chiến lược và kiểm chứng bằng chứng**.

Đề tài có tính thực tiễn trực tiếp vì được xây dựng và kiểm định trên dữ liệu và dịch vụ vận hành thực tế: tập dữ liệu quy phạm pháp luật tiếng Việt lớn được sàng lọc chất lượng xuống kho trọng tâm 6.541 văn bản và 224.999 đoạn cấu trúc, kết nối đồng bộ giữa Supabase PostgreSQL, Qdrant Cloud và MongoDB Atlas, kèm hệ thống 27 màn hình web phục vụ ba nhóm tác nhân rõ ràng gồm Khách truy cập, Người dùng đã đăng nhập (Hồ sơ nghiên cứu luật sư) và Quản trị viên vận hành. Việc ghi nhận đầy đủ các bài học đánh đổi về độ trễ, độ trung thực, cơ chế bảo vệ chống bịa đặt điều khoản (như từ chối Điều 999 không tồn tại) và kiểm soát ngân sách dịch vụ giúp hệ thống phản ánh trung thực năng lực triển khai thực tế thay vì chỉ dừng ở mô hình thử nghiệm đơn giản.

## Mục tiêu

Đề tài hướng tới bốn mục tiêu cụ thể như sau:

1. Chuẩn hóa quy trình tuyển chọn dữ liệu pháp luật 4 tầng, phân đoạn bảo toàn cấu trúc Điều và mã hóa song song vector dày/thưa để đồng bộ dữ liệu theo tỷ lệ 1:1:1 giữa kho toàn văn quan hệ và kho vector lai, đảm bảo tính tái lập đầy đủ về thông số và thuật toán.

2. Thiết kế và hiện thực hóa kiến trúc truy hồi lai đa chiến lược V4 kết hợp RRF và DBSF, xếp hạng ưu tiên hiệu lực và bậc quy phạm, mở rộng ngữ cảnh theo Điều có kiểm tra mã băm SHA-256, cứu văn bản gốc theo chủ đề, bổ trợ tìm kiếm web hai tầng ưu tiên `.gov.vn`, kiểm duyệt hai đầu NeMo và kiểm tra số Điều, Khoản trước khi phát luồng NDJSON.

3. Xây dựng đầy đủ hệ thống giao diện web 27 màn hình bao phủ khu vực hỏi đáp và tra cứu công khai, không gian hồ sơ nghiên cứu luật sư (kèm bóc tách tài liệu cá nhân giới hạn 256 MiB / 15 giây, đối chiếu nguồn, so sánh phiên bản và xuất báo cáo chuẩn Nghị định 30/2020/NĐ-CP) và phân hệ quản trị vận hành có kiểm soát truy cập theo vai trò RBAC.

4. Thực nghiệm, đo lường và đối chiếu khách quan qua kiểm thử tự động ngoại tuyến, kiểm thử giao diện trực tiếp trên trình duyệt hiển thị theo Rubric 6 tiêu chí, tập benchmark 31 câu hỏi và bộ chuẩn Golden-50/Ragas, làm rõ ưu nhược điểm và các tồn tại bảo mật cần tiếp tục khắc phục.

## Đối tượng và phạm vi

- **Đối tượng nghiên cứu**: Kiến trúc hệ thống hỏi đáp, tra cứu và nghiên cứu pháp luật Việt Nam ứng dụng Tạo sinh tăng cường truy hồi (RAG) đa chiến lược, kiểm chứng bằng chứng, phân rã giao diện web 27 màn hình và cơ sở dữ liệu đa kho của VietLex V4.
- **Phạm vi dữ liệu**: Kho nguồn lịch sử gồm 518.255 văn bản quy phạm pháp luật tiếng Việt được sàng lọc theo 4 tầng thẩm quyền xuống 6.541 văn bản trọng tâm (cấu thành 224.999 điểm vector lai và 6.541 bản ghi toàn văn trên đám mây). Ngoài kho nội bộ, luồng bổ trợ web chỉ tin cậy tài liệu quy phạm chính thức từ tên miền `.gov.vn` (loại trừ trang tin tức và dự thảo).
- **Phạm vi thử nghiệm**: Bao gồm kết quả chạy bộ kiểm thử tự động ngoại tuyến (2.556/2.556 test đạt), kiểm thử benchmark 31 câu hỏi chuẩn và Golden-50/Ragas ngày 18/11/2026, phiên kiểm thử giao diện trực tiếp trên Chrome hiển thị ngày 19/11/2026 (27 màn hình, 5 kịch bản hỏi đáp 6 lượt, 9 phép thử RBAC, bảo toàn `mongo_delta = 0`), cùng các đợt rà soát phân quyền trên Supabase PostgreSQL. Hệ thống không thực hiện đánh giá pháp lý độc lập bởi luật sư hành nghề và giữ 6 kịch bản `live` tốn phí ở trạng thái tách riêng (`NOT RUN`) khi chạy ngoại tuyến.

## Phương pháp nghiên cứu

- **Nghiên cứu lý thuyết và chuẩn pháp quy**: Phân tích cơ sở lý thuyết về mô hình xác suất BM25 [@robertson-2009-bm25], nhúng ngữ nghĩa dày và mô hình câu [@doi-10-18653-v1-2020-emnlp-main-550; @doi-10-18653-v1-d19-1410], truy hồi lai kết hợp RRF/DBSF [@cormack-2009-rrf], tái xếp hạng [@nogueira2019rerank; @khattab-2020-colbert], đánh giá RAG/RAGAs và đặc thù văn bản pháp luật Việt Nam [@vn_bhvbqppl2015; @vn_nd30_2020; @doi-10-18653-v1-2024-eacl-demo-16; @doi-10-18653-v1-2024-nllp-1-14].
- **Phân tích hệ thống và thiết kế tái lập**: Trực quan hóa toàn bộ kiến trúc 5 tầng, pipeline dữ liệu, thuật toán truy hồi – kiểm chứng, đặc tả hướng đối tượng UML (từ rã màn hình, luồng chính, lớp tách nhóm, use case, hoạt động, tuần tự, trạng thái đến ERD đa kho và 27 sơ đồ màn hình chi tiết).
- **Thực nghiệm hướng kiểm thử (TDD) và đánh giá đa trục**: Áp dụng quy trình cô lập lỗi bằng unit test hồi quy trước khi sửa (6 nhóm lỗi BF-01 đến BF-06), kiểm thử tương tác trình duyệt hiển thị theo thao tác người dùng thật và đối chiếu định lượng nhiều đợt để đánh giá khách quan sự đánh đổi giữa tốc độ và độ bám sát ngữ cảnh.

## Nội dung công việc

Công việc chính của đồ án được triển khai qua bốn nhóm nhiệm vụ liên thông: (1) chuẩn hóa cơ sở lý thuyết, khoảng trống bài toán và bộ tiêu chí đánh giá có kiểm soát provenance; (2) phân tích chuyên sâu quy trình tuyển chọn 4 tầng, phân đoạn Điều/Khoản, mã hóa song song, đường ống RAG V4, không gian hồ sơ luật sư và cơ sở dữ liệu đa kho kèm 55 sơ đồ kỹ thuật chuẩn hóa; (3) hoàn thiện cài đặt và sửa lỗi theo quy trình TDD trên cả phần lõi truy hồi lẫn giao diện web; (4) tổng hợp bằng chứng kiểm thử ngoại tuyến, kiểm thử trình duyệt trực tiếp 27 màn hình, benchmark 31 câu, Golden-50/Ragas và kiểm toán quyền cơ sở dữ liệu.

## Đơn vị thực hiện

Đồ án được thực hiện tại **Khoa Công nghệ thông tin, Trường Đại học Tài nguyên và Môi trường Thành phố Hồ Chí Minh**, trong khuôn khổ Đồ án chuyên ngành Công nghệ phần mềm, ngành Công nghệ thông tin.

## Bố cục báo cáo

Ngoài phần Mở đầu, Kết luận và hướng phát triển, Phụ lục và Danh mục tài liệu tham khảo, nội dung chính của báo cáo được trình bày thành ba chương:

- **Chương 1: Tổng quan tài liệu**. Trình bày đặc thù hệ thống hỏi đáp pháp luật, cơ sở lý thuyết RAG, truy hồi lai RRF/DBSF, các khung đánh giá chuẩn (Golden-50, Ragas, KILT, LexGLUE, T2-RAGBench), cấu trúc văn bản quy phạm pháp luật Việt Nam, chồng công nghệ VietLex và khoảng trống cần giải quyết.
- **Chương 2: Phương pháp thực hiện**. Trình bày phương pháp thiết kế và đặc tả chi tiết ở mức tái lập: kiến trúc tổng thể 5 tầng, cơ sở dữ liệu nguồn và pipeline tuyển chọn – nạp dữ liệu 4 tầng, đường ống RAG V4 cùng kiểm duyệt và xử lý tài liệu hồ sơ, toàn bộ bộ sơ đồ phân tích thiết kế UML, 27 sơ đồ thiết kế giao diện màn hình trắng đen, lược đồ cơ sở dữ liệu đa kho 18 thực thể và giao thức chỉ số đánh giá.
- **Chương 3: Cài đặt thử nghiệm, kết quả và đánh giá**. Trình bày môi trường cài đặt, kết quả 2.556 kiểm thử ngoại tuyến, kết quả kiểm thử chức năng và phân quyền RBAC trên trình duyệt hiển thị kèm 27 ảnh chụp màn hình thực tế, bằng chứng sửa 6 lỗi TDD, đánh giá Rubric 6 tiêu chí, phân tích định lượng benchmark 31 câu hỏi và Golden-50/Ragas cùng 3 biểu đồ thống kê, trạng thái bảo mật Supabase và đánh giá hạn chế tổng hợp.
