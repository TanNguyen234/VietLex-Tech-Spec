---
role: conclusion
title: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
---
# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết luận

Đồ án chuyên ngành đã thiết kế, chuẩn hóa đặc tả tái lập và đánh giá toàn diện hệ thống tra cứu và nghiên cứu pháp luật Việt Nam **VietLex V4** trên dữ liệu thực tế cùng môi trường kiểm chứng đa tầng. Các kết quả chính đạt được gồm:

1. **Chuẩn hóa tuyến dữ liệu pháp luật 4 tầng có tính tái lập cao**: Từ kho gốc 518.255 văn bản quy phạm pháp luật tiếng Việt, hệ thống sàng lọc sạch 5 nhóm cờ lỗi và 77 văn bản tiếng Anh, tuyển chọn xuống kho trọng tâm 6.541 văn bản (gồm Hiến pháp, Bộ luật, Luật, Pháp lệnh, Nghị định, Nghị quyết trung ương và Thông tư gần đây), phân đoạn bảo toàn ranh giới Điều ở ngưỡng 320 token (gối 32 token) và mã hóa song song vector dày Vertex 1.024 chiều với vector thưa BM25 tiếng Việt tách từ theo hàm băm 31-bit (`k1 = 1,2`; `b = 0,75`; `avgdl = 979,12`). Dữ liệu đạt đồng bộ 1:1:1 trên Supabase PostgreSQL (6.541 văn bản, 4 bảng `public`) và Qdrant Cloud (224.999 điểm vector V3 và 6.541 văn bản Body Search ở trạng thái `green`).

2. **Hoàn thiện đường ống RAG V4 và kiểm chứng bằng chứng đa lớp**: Đường ống kết hợp NeMo Guardrails đầu vào/đầu ra, bộ nhớ đệm kiểm duyệt 256 mục, hợp nhất lai `0,5 * RRF(k=60) + 0,5 * DBSF`, hàm xếp hạng hiệu lực (phạt `superseded` bằng hệ số `0,25` và trừ `0,01`, cộng trọng số 6 cấp quy phạm và năm ban hành), mở rộng toàn Điều có xác thực SHA-256 từ Supabase, cứu văn bản gốc theo chủ đề, tìm kiếm web hai tầng ưu tiên `.gov.vn` qua Tavily, định tuyến 6 nhà cung cấp LLM và sửa số Khoản xác định bằng Citation Clause Guard trước khi phát luồng NDJSON.

3. **Đáp ứng đầy đủ ba phân hệ giao diện với 27 màn hình thực tế**: Bao phủ 8 màn hình công khai và tra cứu (hỏi đáp, ngăn bằng chứng, tìm siêu dữ liệu, tìm toàn văn, trình đọc 3 cột, tra cứu hiệu lực, Evaluation Lab, trang pháp lý), 8 màn hình tài khoản và hồ sơ nghiên cứu luật sư (tải tài liệu giới hạn 256 MiB / 15 giây, bảng bằng chứng, nghiên cứu web ngân sách 180 giây, so sánh Redline tối đa 100 điều, xuất báo cáo chuẩn Nghị định 30/2020/NĐ-CP) và 11 màn hình quản trị vận hành có kiểm soát RBAC chặt chẽ.

4. **Kết quả kiểm chứng trung thực cả thành công lẫn đánh đổi**: Bộ kiểm thử ngoại tuyến ngày 19/11/2026 đạt 2.556/2.556 bài kiểm thử (0 lỗi, 6 ca `live` giữ `NOT RUN`, tổng thời gian 357,54 giây). Tập benchmark 31 câu hỏi chuẩn ngày 18/11/2026 đạt 30/31 câu (tăng mạnh so với 13/31 câu ở baseline ngày 17/11) và câu B02 duy nhất bị 503 đã đạt lại HTTP 200 trong kiểm thử giao diện trực tiếp ngày 19/11/2026 (5/5 kịch bản trọng tâm đạt đủ 6/6 tiêu chí Rubric C1–C6, 27/27 màn hình thực tế và 9/9 phép thử RBAC đều đạt với `mongo_delta = 0`). Trên tập Golden-50, độ trễ trung vị P50 giảm 6,35 lần từ 56,95 giây xuống 8,96 giây, nhưng cần nhìn nhận thẳng thắn việc chỉ số trung thực Ragas giảm từ 0,8333 xuống 0,7115 cùng tồn tại quyền hàm `vietlex_normalize_phrase` và quyền mặc định bảng mới trên Supabase.

## Hướng phát triển

Từ các phân tích kỹ thuật và hạn chế đo được trong Chương 3, đề tài đề xuất năm hướng nâng cấp trực tiếp cho phiên bản kế tiếp:

1. **Khắc phục dứt điểm cảnh báo bảo mật Supabase và hoàn tất cấu hình quyền mặc định**: Thu hồi quyền thực thi công khai trên hàm chuẩn hóa cụm từ hoặc chuyển đổi từ `SECURITY DEFINER` sang `SECURITY INVOKER`, đồng thời bổ sung quy tắc `ALTER DEFAULT PRIVILEGES` cho bảng mới trong schema `public`.

2. **Nâng cao `faithfulness` và `Clause Recall@3` bằng lọc ngữ nghĩa trước mở rộng**: Thử nghiệm giới hạn ngưỡng câu văn bản ngoài điều khoản chính hoặc áp dụng bước kiểm tra đối chiếu câu trả lời (claim verification) nhẹ trên từng mệnh đề sinh ra để giữ độ trễ thấp (~10 giây) mà vẫn nâng độ trung thực Ragas lên mức trên 0,83.

3. **Mở rộng độ phủ văn bản trên đám mây và đồng bộ Sổ hiệu lực tự động**: Gia tăng dần dung lượng vector cho nhóm Thông tư chuyên ngành thuế, lao động, xây dựng, đất đai ngoài 1.914 thông tư hiện nay, đồng thời tự động hóa đường ống gợi ý sự kiện hiệu lực để quản trị viên duyệt đưa vào Registry dùng chung.

4. **Bổ sung OCR ngoại tuyến có kiểm soát cho hồ sơ PDF bản quét**: Tích hợp mô-đun nhận dạng ký tự tiếng Việt trong worker độc lập kèm giới hạn CPU/RAM để mở rộng năng lực phân tích hồ sơ scan của người dùng mà vẫn giữ an toàn tiến trình.

5. **Đánh giá độc lập với chuyên gia pháp lý (Legal Expert Audit)**: Sau khi được cấp ngân sách cho các lượt chạy live đầy đủ, phối hợp cùng luật sư hoặc chuyên viên pháp chế chấm chéo tập câu hỏi đa chặng phức tạp nhằm xác thực giá trị tư vấn tham khảo thực tế trước khi triển khai rộng rãi.
