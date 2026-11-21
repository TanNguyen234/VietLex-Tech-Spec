---
role: abstract
title: TÓM TẮT ĐỒ ÁN
---
# TÓM TẮT ĐỒ ÁN

Hệ thống pháp luật Việt Nam gồm nhiều tầng văn bản quy phạm pháp luật liên tục được ban hành mới, sửa đổi hoặc thay thế, khiến người tra cứu khó xác định đúng điều khoản còn hiệu lực tại thời điểm áp dụng. Các mô hình ngôn ngữ lớn dễ viện dẫn sai số hiệu hoặc nhầm số Khoản nếu thiếu cơ chế truy hồi cấu trúc và kiểm chứng bằng chứng xác định.

Đề tài xây dựng và kiểm chứng hệ thống VietLex V4 phục vụ hỏi đáp, tra cứu và nghiên cứu pháp luật Việt Nam trên kho trọng tâm gồm 6.541 văn bản tuyển chọn bốn tầng từ 518.255 hồ sơ gốc. Dữ liệu đồng bộ 1:1:1 giữa 4 bảng toàn văn Supabase PostgreSQL, 224.999 điểm vector lai Qdrant Cloud (kèm chỉ mục cụm từ 6.541 văn bản) và 9 collection nghiệp vụ MongoDB Atlas. Hệ thống cung cấp hỏi đáp trích dẫn Điều/Khoản kèm ngăn đối chiếu văn bản gốc, tra cứu siêu dữ liệu và toàn văn, theo dõi hiệu lực, không gian hồ sơ nghiên cứu luật sư và bảng điều khiển quản trị.

Về mặt kỹ thuật tái lập, tuyến nạp dữ liệu giữ nguyên cấu trúc Điều ở ngưỡng 320 token (gối 32 token) và mã hóa song song vector dày Vertex 1.024 chiều với vector thưa BM25 tiếng Việt hàm băm 31-bit (`k1 = 1,2`; `b = 0,75`; `avgdl = 979,12`). Tuyến truy hồi V4 thực hiện kiểm duyệt hai đầu NeMo, tra cache kiểm duyệt (256 mục), trộn lai `0,5 * RRF(k=60) + 0,5 * DBSF`, phạt văn bản hết hiệu lực (hệ số `0,25` trừ `0,01`), cộng trọng số sáu bậc quy phạm, mở rộng toàn Điều có xác thực SHA-256 trước khi cứu văn bản gốc, bổ trợ web `.gov.vn`, sửa số Điều/Khoản xác định và phát luồng NDJSON tới 27 màn hình web.

Về thực nghiệm, bộ kiểm thử ngoại tuyến ngày 19/11/2026 đạt `2.556/2.556` test (0 lỗi, 6 ca `live` giữ `NOT RUN`, chạy `357,54` giây). Tập chuẩn 31 câu hỏi ngày 18/11 đạt `30/31` câu (tăng từ `13/31` baseline 17/11; trung vị TTFT `13,66s`, tổng `36,00s`) và câu B02 lỗi 503 đạt lại HTTP 200 trong kiểm thử trực tiếp ngày 19/11 (`5/5` kịch bản đạt đủ `6/6` tiêu chí C1–C6, `27/27` màn hình và `9/9` phép thử RBAC đều đạt, `mongo_delta = 0`). Trên Golden-50, độ trễ P50 giảm `6,35` lần xuống `8,96s` nhưng Ragas faithfulness giảm từ `0,8333` xuống `0,7115`; đồ án báo cáo minh bạch sự đánh đổi này cùng các tồn tại bảo mật cần khắc phục.
