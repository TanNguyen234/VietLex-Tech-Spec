---
role: appendix
section_id: appendix
title: "PHỤ LỤC"
---
# PHỤ LỤC

## Phụ lục 1: Thông số cấu hình, bộ dữ liệu chuẩn và nhật ký kiểm chứng hệ thống (22/11/2026)

Phụ lục tổng hợp lại các tham số vận hành cốt lõi, bộ dữ liệu đánh giá và kết quả kiểm chứng toàn phần của hệ thống **VietLex** cập nhật tới ngày **22/11/2026**, giúp Hội đồng dễ dàng đối chiếu tính tái lập của toàn bộ số liệu đã trình bày trong Chương 2 và Chương 3.

:::table
caption: Bảng A.1. Tóm tắt thông số cấu hình và bằng chứng kiểm chứng cập nhật đến ngày 22/11/2026
col_widths_ratio: [0.32, 0.34, 0.34]
| Hạng mục / Thành phần | Giá trị cấu hình hoặc số đo thực nghiệm | Ghi chú đối chiếu và kiểm định |
|---|---|---|
| Phiên bản kho luật chuẩn hóa | `518.255` hồ sơ gốc -> `6.541` văn bản cột trụ (`377,81 MB`) | Lọc bỏ `77` văn bản ngoại ngữ và `8` bản ghi lỗi cờ chất lượng; đồng bộ `1:1:1` Supabase và Qdrant |
| Chỉ mục vector lai (Qdrant) | `224.999` điểm; `449.998` vector (`1024d` Dense + BM25 `31 bit`) | Ngưỡng điều `<= 320` từ, gối `32` từ; `k1 = 1,2`; `b = 0,75`; bảo toàn `64` từ đầu; trộn `0,5 RRF + 0,5 DBSF` |
| Chuỗi kiểm thử tự động ngoại tuyến | `2.578` kiểm thử máy chủ + `36` kiểm thử giao diện = **2.614 đạt** | Xác nhận độc lập sau bản sửa cuối ngày 22/11/2026 (`0` lỗi, `6` kiểm thử live tách riêng có chủ đích) |
| Kiểm thử trình duyệt thật Chrome (22/11/2026) | `30` ảnh trong manifest (`19` ảnh mới + `11` ảnh tĩnh; `26` ảnh minh họa Chương 3) | Kiểm định manifest hợp lệ `30/30`; `0` lỗi console; không tràn ngang tại `1366x768` và `390x844` |
| Năm kịch bản đời thường (22/11/2026) | `U01` (`27,11s`), `U02` (`12,31s`), `U03` (`11,73s`), `U04` (`11,50s`), `U05` (an toàn) | `5/5` kịch bản đạt `6/6` mặt Rubric C1–C6 sau bản sửa **BF-19-01** chặn câu chào kèm hỏi khả năng |
| Chấm Ragas trực tiếp 5 chỉ số (`vertex_ai`) | Bám sát `0,6250`; Trọng tâm `0,8826`; Chính xác `1,0000`; Tập trung `0,4769`; Đầy đủ `1,0000` | Thực đo ngày 22/11/2026 trên `16` đoạn luật (`45/2019/QH14` Điều 13, 61 và `12/2022/NĐ-CP` Điều 14) sau sửa **BF-19-02** |
| Đối chuẩn tập 31 câu và Golden-50 (18/11/2026) | `30/31` câu đạt (hồi phục ca web B02 `HTTP 200`); `Golden-50` P50 giảm `6,35x` (`8,96s`) | Chỉ số đánh giá Ragas trên tập 50 câu chuẩn: Độ phủ ngữ cảnh `0,9333`; Độ chính xác `0,8900`; Doc Recall@24 `1,0000` |
| Bảo toàn dữ liệu MongoDB Atlas (`Legal-RAG`) | Trước chạy `851` tài liệu / `10` collection; sau dọn dẹp còn nguyên `851` tài liệu | Tài khoản, phiên đăng nhập, hồ sơ nghiên cứu và bản ghi chấm thử nghiệm đều được dọn sạch (`mongo_delta = 0`) |
| Kiểm soát truy cập và cô lập tải tệp | Khách chưa đăng nhập `/admin`: `HTTP 401`; người dùng thường: `HTTP 403` | Tiến trình tách DOCX/PDF giới hạn `20 MB`, `200` trang, trần `256 MiB` RAM và `15 giây` |
:::

## Phụ lục 2: Hướng dẫn sử dụng nhanh cho ba nhóm người dùng

Phụ lục này tóm tắt quy trình thao tác chuẩn trên hệ thống **VietLex** cho từng nhóm đối tượng sử dụng theo phân quyền thiết kế trong Chương 2.

1. **Khách truy cập công khai**: Tại trang chủ, người dùng nhập tình huống đời thường hoặc câu hỏi có số hiệu cụ thể, chọn mô hình xử lý hoặc giữ chế độ tự động rồi theo dõi thanh tiến trình từng bước. Sau khi nhận câu trả lời, người dùng bấm vào thẻ nguồn pháp lý bên dưới để mở ngăn đối chiếu nguyên văn điều, khoản, hoặc bấm nút **Phóng to** để đọc trong cửa sổ tập trung và điều chỉnh cỡ chữ `A-`/`A+`. Ngoài ra, trang tìm văn bản hỗ trợ tra cứu theo số hiệu hoặc cụm từ chính xác trong toàn văn và mở trình đọc ba cột.
2. **Người dùng đã đăng nhập (hồ sơ nghiên cứu 3 bước)**: Sau khi đăng ký hoặc đăng nhập, người dùng mở mục hồ sơ nghiên cứu để tạo hồ sơ mới và đi qua quy trình ba bước rút gọn. Ở **Bước 1 (Nguồn và tài liệu)**, người dùng ghim điều khoản luật, tìm thêm trên cổng cơ quan nhà nước hoặc tải hợp đồng DOCX/PDF lên phân tích. Sang **Bước 2 (Phân tích và rà soát)**, người dùng chọn tối đa `10` căn cứ để kiểm chứng khẳng định, lập dòng thời gian hiệu lực, tạo bảng nghĩa vụ hoặc so sánh hai phiên bản tài liệu; cuối cùng ở **Bước 3 (Báo cáo và xuất tệp)**, người dùng biên tập bản ghi nhớ pháp lý kèm bảng nguồn dẫn chiếu rồi xuất ra tệp Word hoặc PDF.
3. **Quản trị viên hệ thống**: Truy cập khu vực quản trị với thanh điều hướng tiếng Việt hỗ trợ thu gọn để kiểm tra lưu lượng, lỗi kỹ thuật theo từng bước và trạng thái sáu nhà cung cấp trí tuệ nhân tạo. Quản trị viên cũng dùng khu vực này để rà soát bảng sức khỏe kho luật (thống kê văn bản thiếu ngày ban hành hoặc thiếu đường dẫn nguồn) và chạy thử nghiệm câu hỏi trực tiếp kèm chấm điểm năm tiêu chí Ragas. Ngoài ra, quản trị viên phụ trách quản lý tài khoản và phê duyệt công bố hoặc thu hồi sự kiện hiệu lực trên sổ hiệu lực dùng chung; mọi thao tác nhạy cảm đều ghi vào nhật ký kiểm toán.
