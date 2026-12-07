---
role: intro
section_id: introduction
title: "MỞ ĐẦU"
---
# MỞ ĐẦU

## Tên đề tài và cơ sở khoa học

Đề tài thực hiện là **"Xây dựng hệ thống tra cứu và nghiên cứu pháp luật Việt Nam ứng dụng RAG đa chiến lược và kiểm chứng bằng chứng"** với tên hệ thống là **VietLex**. Cơ sở khoa học của đề tài đặt trên ba nền tảng kỹ thuật. Thứ nhất là truy hồi thông tin lai kết hợp biểu diễn dày và thưa để vừa nắm bắt ý định ngữ nghĩa vừa giữ chính xác số hiệu quy phạm [@doi-10-18653-v1-2020-emnlp-main-550; @robertson-2009-bm25]. Thứ hai là kiểm chứng câu trả lời gắn chặt vào đoạn văn bản gốc nhằm giảm hiện tượng bịa đặt của mô hình ngôn ngữ lớn [@lewis-2020-rag; @doi-10-18653-v1-2024-nllp-1-14][^fn1]. Thứ ba là nguyên tắc trích dẫn văn bản quy phạm pháp luật Việt Nam phân tầng theo thẩm quyền ban hành từ Hiến pháp, Bộ luật, Luật đến Nghị định, Thông tư [@vn_bhvbqppl2015].

## Tính thực tiễn của đề tài

Người lao động, sinh viên, doanh nghiệp nhỏ và người hành nghề pháp lý tại Việt Nam hằng ngày đối mặt với các tình huống thực tế như đi thực tập không hợp đồng, tranh chấp đặt cọc thuê phòng trọ, nghỉ việc không báo trước hoặc cho mượn tiền chỉ có sao kê ngân hàng và tin nhắn điện tử. Các công cụ tìm kiếm thông thường dễ trộn lẫn bài viết tổng hợp thiếu kiểm chứng, trong khi các chatbot trí tuệ nhân tạo (AI) thông dụng hay ghép nhầm số điều hoặc trích quy định đã hết hiệu lực [@doi-10-18653-v1-2025-nllp-1-3]. Hệ thống **VietLex** giải quyết trực tiếp nhu cầu này bằng cách thu hẹp nguồn trả lời vào các văn bản quy phạm pháp luật (VBQPPL) đã sàng lọc, tách đoạn theo cấu trúc điều và khoản, ánh xạ cách nói đời thường sang thuật ngữ luật, rồi kiểm tra lại mọi trích dẫn trước khi hiển thị cho người dùng kèm nút mở nguyên văn để tự đối chiếu.

## Mục tiêu cần đạt được

Đồ án hướng tới năm mục tiêu kỹ thuật đo lường được:

1. Tuyển chọn kho dữ liệu VBQPPL có thể tái lập hoàn toàn với bộ mã kiểm tra bất biến, bảo đảm đồng bộ theo tỷ lệ `1:1:1` giữa bảng toàn văn, chỉ mục tìm cụm từ và chỉ mục tìm kiếm vector.
2. Triển khai tuyến hỏi đáp đa chiến lược có bộ lọc câu chào an toàn, kiểm duyệt hai đầu, ánh xạ ngữ nghĩa đời thường và cơ chế đối chiếu ngược từng điều, khoản về văn bản gốc có mã băm **SHA-256**.
3. Xây dựng không gian hồ sơ nghiên cứu ba bước cho phép người dùng tải tài liệu cá nhân định dạng Microsoft Word (DOCX) hoặc PDF, tìm nguồn chính thức từ cổng cơ quan nhà nước, ghi chú đối chiếu và xuất báo cáo chuẩn thể thức Nghị định của Chính phủ (**NĐ-CP**) số 30/2020/NĐ-CP [@vn_nd30_2020][^fn2].
4. Thiết lập phân hệ quản trị phân quyền ba vai trò riêng biệt, theo dõi sức khỏe kho luật, nhật ký kiểm toán thao tác quản trị và tích hợp đánh giá chất lượng tự động năm tiêu chí trực tiếp trên giao diện.
5. Kiểm chứng toàn diện bằng bộ kiểm thử tự động ngoại tuyến không phụ thuộc mạng ngoài và bộ kiểm thử trình duyệt thật có đối soát bảo toàn cơ sở dữ liệu.

## Phương pháp nghiên cứu áp dụng

Đề tài kết hợp ba phương pháp nghiên cứu xuyên suốt. Thứ nhất là thiết kế thực nghiệm có kiểm soát, thay đổi từng biến số truy hồi độc lập trên cùng một bộ câu hỏi và phiên bản dữ liệu để đo hiệu quả thực sự. Thứ hai là phát triển phần mềm hướng kiểm thử (TDD), dùng lớp khóa kết nối mạng ngoài cho khối logic và luôn tái lập lỗi trước khi viết mã sửa. Thứ ba là kiểm định trực tiếp trên trình duyệt thật theo bộ tiêu chí sáu mặt cho từng kịch bản người dùng lẫn quản trị viên.

## Nội dung công việc tương ứng với các phương pháp nghiên cứu

Tương ứng với các phương pháp trên, quy trình thực hiện gồm năm nhóm công việc. Đầu tiên, đồ án chuẩn hóa nguồn gốc `518.255` bản ghi tiếng Việt, xây dựng thuật toán lọc bốn tầng và phân đoạn bảo toàn điều luật. Tiếp theo là cài đặt chuỗi xử lý truy hồi lai, bộ cứu điều khoản nền, hệ kiểm chứng điều, khoản đầu ra cùng giao diện web `27` màn hình và trình đọc tài liệu cá nhân cô lập. Sau cùng, hệ thống được đánh giá trên bộ 31 câu hỏi chuẩn, tập Golden-50 và hệ đo Ragas trực tiếp, rồi hoàn thiện qua đợt kiểm thử trình duyệt thật ngày 22/11/2026 trên các tình huống đời thường kèm chỉnh sửa lỗi thực địa.

## Đối tượng, phạm vi nghiên cứu và bối cảnh thực hiện

Đối tượng nghiên cứu là chuỗi xử lý văn bản pháp luật tiếng Việt và các kỹ thuật truy hồi, kiểm chứng nguồn dẫn trên nền tảng mô hình ngôn ngữ lớn (LLM). Phạm vi dữ liệu tập trung vào tập `6.541` văn bản trọng tâm thuộc hệ thống pháp luật Việt Nam do tác giả tự nghiên cứu, thiết kế và triển khai thành hệ thống web hoàn chỉnh tại Khoa Công nghệ thông tin, Trường Đại học Tài nguyên và Môi trường TP.HCM. Về giới hạn học thuật, kết quả hỏi đáp chỉ phục vụ tra cứu và đối chiếu chứng cứ, chưa thay thế tư vấn pháp lý chính thức của luật sư hay cơ sở dữ liệu văn bản hợp nhất có hiệu lực pháp lý của cơ quan nhà nước.

## Bố cục tổng thể quyển báo cáo

Báo cáo được trình bày thành phần Mở đầu, ba chương nội dung chính, Kết luận và hướng phát triển, Phụ lục và Danh mục tài liệu tham khảo:

- **Chương 1: Tổng quan tài liệu**: Hệ thống hóa các công trình liên quan về truy hồi tăng cường tri thức pháp luật, điểm khác biệt của hệ thống VietLex, cùng cơ sở lý thuyết và công nghệ nền tảng.
- **Chương 2: Phương pháp thực hiện**: Trình bày kiến trúc năm tầng, quy trình tuyển chọn kho bốn tầng, thuật toán phân đoạn, đường ống xử lý truy hồi đa chiến lược, khung đánh giá Ragas trực tiếp, mô hình hóa hướng đối tượng (UML), thiết kế 27 màn hình và thiết kế đa cơ sở dữ liệu.
- **Chương 3: Cài đặt thử nghiệm, kết quả và đánh giá**: Công bố kết quả `2.614` bài kiểm thử tự động ngoại tuyến, số đo hiệu năng trên tập chuẩn 31 câu hỏi và Golden-50 ngày 18/11/2026, kết quả kiểm thử trình duyệt thật ngày 22/11/2026 trên `30` màn hình trong manifest (`26` ảnh chụp minh họa chọn lọc) cùng ba bản sửa lỗi thực địa theo quy trình TDD.
- **Kết luận và hướng phát triển**: Tổng hợp mức độ hoàn thành mục tiêu, kiến thức lý thuyết, kỹ năng thực hành, kinh nghiệm thực tiễn rút ra, những hạn chế còn tồn tại và hướng phát triển kế tiếp.

[^fn1]: Kỹ thuật RAG viết tắt từ Retrieval-Augmented Generation, ghép kết quả truy xuất tài liệu vào ngữ cảnh nhắc lệnh giúp mô hình ngôn ngữ bám sát nguồn chứng cứ thay vì chỉ dựa vào trọng số ghi nhớ lúc huấn luyện.
[^fn2]: Nghị định số 30/2020/NĐ-CP của Chính phủ ngày 05/03/2020 quy định khổ giấy A4, phông chữ Times New Roman và thể thức căn lề cho văn bản hành chính Việt Nam.
