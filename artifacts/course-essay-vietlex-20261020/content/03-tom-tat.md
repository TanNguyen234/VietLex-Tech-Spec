---
role: abstract
section_id: abstract
title: "TÓM TẮT ĐỒ ÁN"
---
# TÓM TẮT ĐỒ ÁN

Đồ án xây dựng hệ thống hỏi đáp và nghiên cứu pháp luật Việt Nam có đối chiếu bằng chứng mang tên **VietLex**, nhằm khắc phục tình trạng mô hình ngôn ngữ lớn tự suy diễn số điều, khoản không có thật, cắt đứt mạch quy định, lẫn văn bản hết hiệu lực hoặc dẫn nguồn web kém tin cậy. Đề tài hoàn thành bộ kho chuẩn từ `518.255` hồ sơ gốc qua bốn tầng lọc xuống `6.541` văn bản cột trụ; triển khai tuyến hỏi đáp phát luồng xác thực điều, khoản bằng mã băm **SHA-256**; xây dựng hồ sơ nghiên cứu ba bước; và tích hợp quản trị phân quyền ba vai trò.

Hệ thống thiết kế năm tầng tách biệt giữa giao diện kết xuất máy chủ, cổng web bất đồng bộ, chuỗi tạo sinh tăng cường truy hồi (**RAG**) kiểm duyệt hai đầu, dịch vụ tách tài liệu cô lập và kho dữ liệu đồng bộ `1:1:1`. Văn bản được phân đoạn bảo toàn từng điều tối đa `320` từ, mã hóa song song bằng vector ngữ nghĩa `1.024` chiều và từ khóa thưa băm `31 bit`, rồi hợp nhất hai nhánh trước khi xếp hạng hiệu lực và khôi phục văn bản gốc. Đợt cập nhật ngày 22/11/2026 bổ sung ánh xạ khẩu ngữ đời thường, chấm Ragas năm tiêu chí trực tiếp qua ba nhà cung cấp mô hình, cửa sổ đọc tập trung, quy trình hồ sơ ba bước rút gọn và bảng sức khỏe kho luật.

Thực nghiệm ghi nhận `2.614` bài kiểm thử ngoại tuyến (`2.578` kiểm thử máy chủ và `36` kiểm thử giao diện) đều đạt (`0` lỗi). Trên bộ chuẩn ngày 18/11/2026, hệ thống đạt `30/31` câu hỏi, hồi phục ca trích xuất web `HTTP 200` và giảm `6,35` lần độ trễ trung vị tập 50 câu chuẩn (`8,96 giây`) với độ phủ tài liệu đạt `1,0000`. Kiểm thử trình duyệt thật ngày 22/11/2026 qua `30` màn hình trong manifest (`26` ảnh chụp chọn lọc trong Chương 3) cùng ba bản sửa lỗi thực địa đạt `5/5` kịch bản đời thường; lượt chấm Ragas trực tiếp đạt độ chính xác đáp án `1,0000`, độ đầy đủ nguồn `1,0000` và bảo toàn nguyên vẹn cơ sở dữ liệu.

Kết quả cho thấy kiến trúc tìm kiếm lai gắn đối chiếu văn bản gốc mang lại độ tin cậy cao trong tra cứu pháp lý. Ba hướng cần tiếp tục khắc phục gồm thu gọn số đoạn chấm Ragas để giảm thời gian chờ, mở rộng ánh xạ ngữ nghĩa giữa *"cho mượn"* và *"vay tài sản"*, và tích hợp dữ liệu hợp nhất chính thức.
