---
role: conclusion
section_id: conclusion
title: "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN"
---
# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Đánh giá kết quả đạt được so với mục tiêu đề ra

Đối chiếu với năm mục tiêu đặt ra ở phần Mở đầu, đề tài xây dựng hệ thống tra cứu và nghiên cứu pháp luật **VietLex** đã hoàn thành toàn bộ các hạng mục cốt lõi với bằng chứng kiểm chứng xác thực:

1. **Kho dữ liệu chuẩn hóa có kiểm soát**: Chắt lọc từ `518.255` hồ sơ gốc về `6.541` văn bản quy phạm pháp luật cột trụ (`224.999` phân đoạn bảo toàn điều luật ngắn) đồng bộ 1:1:1 giữa Supabase PostgreSQL và Qdrant Cloud kèm mã băm SHA-256 kiểm chứng toàn vẹn.
2. **Đường ống truy hồi, ánh xạ khẩu ngữ và kiểm chứng trích dẫn**: Kết hợp thành công tìm kiếm vector dày và từ khóa thưa với trọng số trộn RRF/DBSF, bộ chuẩn hóa câu hỏi đời thường, bộ cứu điều khoản nền cho chủ đề thực tập/lao động/đặt cọc, và lớp kiểm tra điều, khoản đầu ra loại bỏ trích dẫn giả định.
3. **Không gian hồ sơ nghiên cứu ba bước**: Hỗ trợ lưu giữ bằng chứng có ngữ cảnh, đọc nguồn chính thức từ tên miền nhà nước, tách tài liệu DOCX/PDF trong tiến trình cô lập giới hạn tài nguyên, so sánh hai phiên bản điều khoản và xuất báo cáo chuẩn khổ giấy A4.
4. **Phân hệ quản trị và chấm điểm chất lượng trực tiếp**: Thực thi chặt chẽ kiểm soát truy cập ba vai trò (trả `HTTP 401/403` cho yêu cầu vượt quyền), cung cấp bảng theo dõi sức khỏe kho văn bản và bộ kiểm thử trực tiếp tích hợp năm tiêu chí Ragas qua ba lớp nhà cung cấp AI.
5. **Độ phủ kiểm thử và vận hành thực tế**: Đạt `2.614` bài kiểm thử tự động ngoại tuyến (`2.578` kiểm thử máy chủ và `36` kiểm thử giao diện Node) không lỗi, đạt `30/31` câu hỏi nghiệp vụ và giảm `6,35` lần độ trễ trung vị tập Golden-50 (đo ngày 18/11/2026), đồng thời đạt `5/5` kịch bản hỏi đáp đời thường trên trình duyệt Chrome thật ngày 22/11/2026 sau khi khắc phục ba lỗi thực địa và giữ nguyên vẹn cơ sở dữ liệu (`mongo_delta = 0`).

## Kiến thức lý thuyết đã được củng cố

Quá trình thực hiện giúp củng cố vững chắc nhiều mảng kiến thức nền tảng của ngành Công nghệ phần mềm và Xử lý ngôn ngữ tự nhiên: nguyên lý tìm kiếm xác suất BM25 có chuẩn hóa độ dài tài liệu, nhúng vector ngữ nghĩa dày theo thước đo góc Cosine và thuật toán trộn điểm không phụ thuộc thang đo RRF/DBSF; nguyên lý kiểm soát mô hình sinh bằng ngữ cảnh xác thực để giảm thiểu suy diễn sai; kiến trúc phân tầng lỏng lẻo phụ thuộc, thiết kế cơ sở dữ liệu đa kho có chỉ mục đảo toàn văn và tự hết hạn bản ghi (TTL); cùng cơ chế bảo mật ứng dụng web gồm phiên cookie gắn cờ bảo vệ, mã chống giả mạo yêu cầu liên trang (CSRF) và phân quyền theo vai trò (RBAC).

## Kỹ năng thực hành đã học hỏi được

Đồ án rèn luyện trọn vẹn các kỹ năng kỹ sư thực hành từ khâu thiết kế đến kiểm định: viết và duy trì bộ kiểm thử hướng TDD với giả lập an toàn ở ranh giới mạng; đo lường thực nghiệm từng biến tham số trên tập chuẩn để chọn lọc cải tiến dựa trên số liệu thay vì cảm tính; lập trình bất đồng bộ xử lý luồng sự kiện từng phần kết hợp điều khiển hủy gọn trên trình duyệt; cô lập tiến trình con để bảo vệ máy chủ trước tệp tài liệu dung lượng lớn; và vận hành quy trình kiểm thử giao diện trình duyệt thật trên nhiều độ phân giải màn hình (`1920x1080`, `1366x768`, `390x844`).

## Những kinh nghiệm thực tiễn đã tích lũy được

Qua các đợt xử lý sự cố và kiểm thử trực tiếp ngày 19/11 và 22/11/2026, sinh viên đúc kết ba kinh nghiệm quan trọng trong phát triển phần mềm thực tế. Thứ nhất, chỉ số thử nghiệm ngoại tuyến hoặc dữ liệu giả lập không thể thay thế kiểm thử chạy thật trên trình duyệt: ba lỗi thực địa gồm lọt câu chào kèm hỏi khả năng (`BF-19-01`), treo cổng chấm Ragas do xếp kênh miễn phí cạn hạn mức trước nhà cung cấp chính (`BF-19-02`) và tách dấu phông chữ giao diện (`BF-19-03`) chỉ lộ rõ khi quan sát luồng chạy thật và ảnh chụp màn hình. Thứ hai, không bao giờ suy đoán nguyên nhân lỗi dựa trên phỏng đoán; chẩn đoán trực tiếp từng thành phần cho thấy bộ chấm Ragas năm tiêu chí cần khoảng `52–95 giây` khi nhận `16` đoạn văn bản dài, giúp đặt ngưỡng chờ hợp lý `120 giây` thay vì cắt ngang sớm ở `45 giây`. Thứ ba, cần tách bạch rạch ròi giữa phát triển ngoại tuyến an toàn với thao tác lên dữ liệu thật bằng quy trình đối soát trước sau mỗi phiên kiểm thử.

## Thảo luận kết quả và những vấn đề chưa được giải quyết

Bên cạnh các kết quả đạt được, hệ thống vẫn còn năm hạn chế được ghi nhận thẳng thắn để tiếp tục hoàn thiện:

1. **Độ trễ khi chấm đủ 5 chỉ số Ragas trực tiếp**: Do bước đánh giá độ tập trung nguồn phải kiểm duyệt lần lượt từng đoạn văn bản được truy xuất, với `16` đoạn ngữ cảnh một lượt kiểm tra trực tiếp mất từ một đến hơn một phút, chưa phù hợp để bật tự động cho mọi câu hỏi của người dùng đại trà.
2. **Khác biệt ngữ nghĩa khẩu ngữ giữa "cho mượn" và "vay tài sản"**: Trong kịch bản đời thường `U02` (*"cho bạn mượn mấy chục triệu..."*), từ khóa dân gian *"cho mượn"* khiến bộ truy hồi lấy về Điều 499 Bộ luật Dân sự về hợp đồng mượn tài sản (vật đặc định không tiêu hao) thay vì trọng tâm hợp đồng vay tiền (Điều 463–469), dù phần thu thập chứng cứ Zalo và sao kê theo Bộ luật Tố tụng dân sự vẫn chuẩn xác.
3. **Sổ đăng ký hiệu lực dùng chung mới ở bước duyệt thủ công**: Các văn bản trong kho hiện giữ nhãn chưa tự động xác minh hiệu lực cho tới khi có người duyệt thủ công qua hồ sơ nghiên cứu và công bố lên sổ hiệu lực dùng chung.
4. **Phụ thuộc hạn mức mô hình AI và hiển thị văn bản thuần ở vùng thử nghiệm**: Các dịch vụ AI dùng thử miễn phí thường trả lỗi vượt hạn mức hoặc ngừng hỗ trợ mô hình cũ; ngoài ra vùng xem nhanh đáp án trong khung thử nghiệm quản trị mới dừng ở văn bản thuần nên chưa chuyển định dạng in đậm như cửa sổ hỏi đáp chính.
5. **Tồn tại cảnh báo bảo mật hàm chuẩn hóa cơ sở dữ liệu**: Cấu hình bảo mật trên Supabase vẫn còn hai cảnh báo mức khuyến nghị cần xử lý dứt điểm về quyền thực thi hàm mặc định trước khi mở rộng triển khai sản phẩm thực tế.

## Kết luận chung

Toàn bộ công trình thiết kế, cài đặt, nâng cấp và kiểm chứng hệ thống **VietLex** đã chứng minh tính khả thi của kiến trúc hỏi đáp pháp luật tiếng Việt kết hợp truy hồi lai, ánh xạ câu hỏi đời thường và kiểm chứng điều, khoản xác định theo mã băm **SHA-256**. Cách tiếp cận không giấu lỗi mà đưa thẳng mọi bất thường phát hiện trong kiểm thử trình duyệt vào bài kiểm thử TDD giúp chất lượng sản phẩm cải thiện vững chắc qua từng phiên bản.

## Đề nghị và hướng phát triển tiếp theo

Từ kết quả đạt được, đồ án đề xuất ba hướng tiếp tục phát triển:

- **Tối ưu chọn lọc ngữ cảnh chấm điểm và mở rộng từ điển khẩu ngữ**: Giới hạn còn `5–8` đoạn chứng cứ có điểm liên quan cao nhất khi chạy chấm điểm Ragas trực tiếp để rút ngắn thời gian phản hồi xuống dưới `25 giây`; đồng thời bổ sung quy tắc phân biệt ngữ cảnh tài sản tiền tệ (*"mượn tiền"* hay *"chuyển khoản"* ánh xạ ưu tiên sang nhóm Điều 463–469 về hợp đồng vay tài sản).
- **Đồng bộ bán tự động tình trạng hiệu lực văn bản từ cổng công khai**: Xây dựng tác vụ đối chiếu định kỳ với Công báo Chính phủ và Cơ sở dữ liệu Quốc gia về văn bản pháp luật nhằm gợi ý sớm các sự kiện sửa đổi, thay thế vào hàng đợi kiểm duyệt của quản trị viên.
- **Mở rộng kho chuyên ngành và tinh chỉnh giao diện kiểm định**: Nạp bổ sung nhóm văn bản pháp luật địa phương, án lệ tham khảo của Tòa án nhân dân tối cao và nâng cấp trình hiển thị Markdown cho bảng kết quả đánh giá trực tiếp trên phân hệ quản trị.
