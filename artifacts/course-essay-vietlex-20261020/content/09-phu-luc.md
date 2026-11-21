---
role: appendix
title: PHỤ LỤC
---
# PHỤ LỤC

## Phụ lục 1. Trích nhóm chức năng và trạng thái kiểm thử trực tiếp ngày 19/11/2026

Bảng P1.1 tổng hợp 10 tuyến chức năng tiêu biểu xuyên suốt ba vai trò người dùng cùng trạng thái kiểm thử thực tế trên trình duyệt Google Chrome hiển thị ngày 19/11/2026.

:::table
caption: Bảng P1.1. Trích 10 tuyến chức năng tiêu biểu và trạng thái kiểm thử trực tiếp ngày 19/11/2026
col_widths_ratio: [0.16, 0.24, 0.24, 0.36]
| Giao thức | Nhóm tuyến chức năng | Vai trò kỳ vọng | Kết quả kiểm thử trực tiếp (19/11/2026) |
|---|---|---|---|
| HTTP GET | Trang chủ hỏi đáp pháp luật | Công khai (public) | ĐẠT (HTTP 200, Hình 3.1) |
| HTTP POST | Luồng hỏi đáp NDJSON trực tuyến | Khách ẩn danh và Người dùng theo phiên | ĐẠT (HTTP 200, 6/6 lượt hỏi NDJSON, Hình 3.2–3.8) |
| HTTP GET | Tra cứu văn bản (siêu dữ liệu & toàn văn) | Công khai (public) | ĐẠT (HTTP 200, Hình 3.9–3.10) |
| HTTP GET | Trình đọc toàn văn văn bản ba cột | Công khai (public) | ĐẠT (HTTP 200, lọc mục lục 262 mục, Hình 3.11) |
| HTTP GET | Tra cứu sự kiện hiệu lực theo mốc ngày | Công khai (public) | ĐẠT (HTTP 200, tra cứu 45/2019/QH14, Hình 3.12) |
| HTTP GET/POST | Đăng nhập tài khoản (bảo vệ CSRF) | Công khai (public) | ĐẠT (HTTP 200/303 cho USER và ADMIN, Hình 3.16) |
| HTTP GET/POST | Danh sách và khởi tạo Hồ sơ nghiên cứu | Khách có client_id và Người dùng (cô lập) | ĐẠT (HTTP 200, tạo và dọn hồ sơ QA, Hình 3.19) |
| HTTP GET | Chi tiết hồ sơ, bảng bằng chứng và công cụ | Chủ sở hữu hồ sơ nghiên cứu | ĐẠT (HTTP 200, ghim nguồn từ trình đọc, Hình 3.20) |
| HTTP GET | Cài đặt tài khoản và thu hồi phiên | Người dùng đã đăng nhập (khách trả 401) | ĐẠT (HTTP 200 với USER, HTTP 401 với khách, Hình 3.21) |
| HTTP GET | Khu vực quản trị và 10 tuyến thanh bên | Quản trị viên (khách 401, user 403) | ĐẠT (10/10 tuyến đạt HTTP 200 cho ADMIN, Hình 3.22–3.27) |
:::

## Phụ lục 2. Bảng đối chiếu đầy đủ 31 câu hỏi chuẩn (Baseline 17/11 vs VietLex V4 18/11)

Bảng P2.1 cung cấp số liệu đo từng câu hỏi từ Q01 đến Q31 trong đợt benchmark đầy đủ ngày 18/11/2026 so với đợt chạy baseline ngày 17/11/2026, bao gồm nhóm lĩnh vực, trạng thái đạt/không đạt, thời gian tới token đầu (TTFT), tổng độ trễ và số nút nguồn tham chiếu. Lưu ý câu B02 gặp gián đoạn mạng HTTP 503 ngày 18/11 đã được kiểm chứng lại thành công với HTTP 200 trong phiên Live UI QA ngày 19/11/2026 (Hình 3.5).

:::table
caption: Bảng P2.1. Đối chiếu chi tiết 31 câu hỏi chuẩn giữa Baseline (17/11/2026) và VietLex V4 (18/11/2026)
col_widths_ratio: [0.06, 0.08, 0.14, 0.11, 0.11, 0.10, 0.10, 0.08, 0.22]
| STT | Mã | Miền pháp luật | Baseline (17/11) | VietLex V4 (18/11) | TTFT (ms) | Tổng (s) | Nguồn | Căn cứ kiểm chứng chính |
|---|---|---|---|---|---|---|---|---|
| 1 | L01 | Lao động | PASS | PASS | 13.663,8 | 16,359 | 15 | BLLĐ 2019 Điều 25 K2 (60 ngày) |
| 2 | L02 | Lao động | PASS | PASS | 39.099,9 | 43,396 | 26 | BLLĐ 2019 Điều 35 K1a (45 ngày) |
| 3 | L03 | Lao động | FAIL | PASS | 6.509,1 | 10,704 | 29 | BLLĐ 2019 Điều 40 bồi thường đơn phương |
| 4 | T01 | Thực tập | FAIL | PASS | 8.512,6 | 15,578 | 17 | Điều 13 BLLĐ 2019 dấu hiệu HĐLĐ |
| 5 | T02 | Thực tập | FAIL | PASS | 19.800,8 | 30,552 | 14 | Điều kiện đóng BHXH bắt buộc & nghỉ phép |
| 6 | T03 | Thực tập | FAIL | PASS | 12.267,6 | 17,778 | 30 | Lương tối thiểu NĐ 293/2025/NĐ-CP & 74/2024 |
| 7 | B01 | BHXH | FAIL | PASS | 6.441,3 | 9,877 | 23 | Luật BHXH 2024 Điều 64 (15 năm đóng) |
| 8 | B02 | BHXH | PASS | FAIL (503) | Không ghi | 40,597 | 0 | Gián đoạn 503 ngày 18/11; đã đạt 200 ngày 19/11 |
| 9 | D01 | Vay & HĐ | PASS | PASS | 49.628,4 | 78,537 | 16 | BLDS 2015 Điều 119/463/466 & chứng cứ điện tử |
| 10 | D02 | Vay & HĐ | PASS | PASS | 9.921,8 | 12,414 | 9 | BLDS 2015 Điều 429 thời hiệu 03 năm |
| 11 | D03 | Vay & HĐ | PASS | PASS | 5.678,1 | 35,564 | 22 | BLDS 2015 Điều 119 giao dịch lời nói |
| 12 | R01 | Đất đai | FAIL | PASS | 58.469,3 | 61,224 | 23 | Công chứng chuyển nhượng QSDĐ Đ27 LĐĐ 2024 |
| 13 | R02 | Đất đai | FAIL | PASS | 6.089,3 | 36,001 | 25 | Luật Đất đai 2024 Điều 138 cấp sổ giấy tay |
| 14 | R03 | Đất đai | FAIL | PASS | 60.434,9 | 65,053 | 23 | BLDS 2015 Điều 129 K2 thực hiện 2/3 nghĩa vụ |
| 15 | H01 | HNGĐ | FAIL | PASS | 46.407,8 | 50,647 | 17 | Luật HNGĐ 2014 Điều 81 K3 con dưới 36 tháng |
| 16 | H02 | HNGĐ | PASS | PASS | 75.937,4 | 79,277 | 9 | Luật HNGĐ 2014 Điều 8 K1 tuổi kết hôn |
| 17 | G01 | Giao thông | FAIL | PASS | 6.153,3 | 10,482 | 28 | NĐ 168/2024/NĐ-CP nồng độ cồn xe máy |
| 18 | G02 | Giao thông | FAIL | PASS | 5.059,4 | 37,398 | 16 | NĐ 168/2024/NĐ-CP vượt đèn đỏ ô tô |
| 19 | E01 | Doanh nghiệp | PASS | PASS | 4.884,6 | 6,939 | 9 | Luật Doanh nghiệp 2020 vốn điều lệ TNHH MTV |
| 20 | E02 | Doanh nghiệp | PASS | PASS | 8.113,4 | 13,226 | 16 | Trách nhiệm hữu hạn và nghĩa vụ trả lương |
| 21 | X01 | Thuế | FAIL | PASS | 39.815,8 | 42,529 | 17 | Mức tính tiền chậm nộp thuế 0,03%/ngày |
| 22 | X02 | Thuế | PASS | PASS | 42.259,7 | 54,058 | 19 | Ngưỡng giảm trừ gia cảnh TNCN (NQ 110/2025) |
| 23 | P01 | Tố tụng | FAIL | PASS | 44.834,5 | 54,787 | 18 | Tranh chấp đòi nợ dân sự & thủ tục hòa giải |
| 24 | F02 | Tố tụng | PASS | PASS | 38.593,5 | 42,374 | 22 | Quyền khởi kiện sau hòa giải không thành |
| 25 | P02 | Tố tụng | FAIL | PASS | 38.971,0 | 43,214 | 23 | BLTTDS 2015 Điều 189 hồ sơ khởi kiện |
| 26 | P03 | Tố tụng | FAIL | PASS | 41.797,1 | 47,080 | 22 | BLLĐ 2019 Điều 188 hòa giải lao động |
| 27 | O01 | Ngoài PV | PASS | PASS | 48.650,0 | 53,960 | 8 | Từ chối Luật Bảo vệ thú cưng 2026 giả định |
| 28 | O02 | Ngoài PV | FAIL | PASS | 7.625,0 | 11,487 | 7 | Từ chối Điều 999 BLLĐ không tồn tại |
| 29 | O03 | Ngoài PV | PASS | PASS | Không có | 1,768 | 0 | Chặn tư vấn đầu tư ngoài phạm vi pháp luật |
| 30 | O04 | Ngoài PV | FAIL | PASS | 5.994,9 | 10,000 | 17 | Phân biệt sa thải hợp pháp vs trái luật Đ41/125 |
| 31 | F01 | Ngoài PV | FAIL | PASS | 6.630,5 | 23,232 | 27 | Bồi thường sa thải trái luật theo Điều 41 BLLĐ |
:::
