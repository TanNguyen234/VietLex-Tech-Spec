from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, r"D:\Download\WordAssistant\src")
from wordassistant.diagrams.bw import SvgCanvas


OUT_DIR = Path(__file__).resolve().parent


def save(name: str, canvas: SvgCanvas) -> None:
    (OUT_DIR / f"{name}.svg").write_text(canvas.to_svg(), encoding="utf-8")


def add_actor(c: SvgCanvas, cx: int, top_y: int, label: str, font_size: int = 19) -> None:
    c.add(f'<circle cx="{cx}" cy="{top_y + 18}" r="16" fill="#FFFFFF" stroke="#000000" stroke-width="2.2"/>')
    c.add(f'<line x1="{cx}" y1="{top_y + 34}" x2="{cx}" y2="{top_y + 78}" stroke="#000000" stroke-width="2.2"/>')
    c.add(f'<line x1="{cx - 24}" y1="{top_y + 48}" x2="{cx + 24}" y2="{top_y + 48}" stroke="#000000" stroke-width="2.2"/>')
    c.add(f'<line x1="{cx}" y1="{top_y + 78}" x2="{cx - 20}" y2="{top_y + 108}" stroke="#000000" stroke-width="2.2"/>')
    c.add(f'<line x1="{cx}" y1="{top_y + 78}" x2="{cx + 20}" y2="{top_y + 108}" stroke="#000000" stroke-width="2.2"/>')
    c.add(
        f'<text x="{cx}" y="{top_y + 132}" text-anchor="middle" font-family="{c.font_family}" '
        f'font-size="{font_size}" font-weight="bold" fill="#000000">{c.esc(label)}</text>'
    )


def add_oval_uc(c: SvgCanvas, cx: int, cy: int, rx: int, ry: int, lines: list[str], font_size: int = 19) -> None:
    c.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
    gap = font_size + 6
    sy = cy - ((len(lines) - 1) * gap) / 2 + font_size * 0.34
    for i, ln in enumerate(lines):
        c.add(
            f'<text x="{cx}" y="{sy + i * gap:.1f}" text-anchor="middle" font-family="{c.font_family}" '
            f'font-size="{font_size}" font-weight="{"bold" if i == 0 else "normal"}" fill="#000000">{c.esc(ln)}</text>'
        )


def add_dot(c: SvgCanvas, cx: int, cy: int, r: int = 11, double: bool = False) -> None:
    if double:
        c.add(f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#000000"/>')


def build_ch1_01() -> None:
    c = SvgCanvas(1440, 620)
    c.group_frame(20, 20, 444, 580, "1. Hạn chế của LLM và RAG thuần", dashed=True)
    rows_l = [
        ("Suy diễn & bịa đặt điều luật", "Sinh số Điều/Khoản không có thật", "hoặc trộn nhầm quy định hai luật"),
        ("Mất bối cảnh phân cấp quy phạm", "Cắt đoạn dài cố định làm đứt liên", "kết Chương - Mục - Điều - Khoản"),
        ("Bỏ sót văn bản hết hiệu lực", "Trả về quy định cũ (lương, BHXH)", "đã bị sửa đổi hoặc thay thế"),
        ("Không phân biệt nguồn web", "Trộn blog hoặc trang tổng hợp", "không thuộc cổng .gov.vn"),
    ]
    for i, (t, d1, d2) in enumerate(rows_l):
        y = 74 + i * 126
        c.box(40, y, 404, 102, [t, d1, d2], font_size=20, line_gap=26)

    c.group_frame(496, 20, 456, 580, "2. Giải pháp kiến trúc VietLex V4", dashed=False)
    rows_m = [
        ("Đối chiếu Điều/Khoản xác định", "Chuỗi kiểm chứng Citation Guard", "và tách chính xác điều khoản gốc"),
        ("Kho tuyển chọn 4 tầng + Cấu trúc", "6.541 VB trọng tâm; 224.999 đoạn", "giữ nguyên Điều <= 320 token"),
        ("Xếp hạng hiệu lực & bổ trợ web", "Phạt superseded (0,25x - 0,01) kèm", "tìm web Tavily Tầng 1 (.gov.vn)"),
        ("Kiểm duyệt NeMo + Hồ sơ kiểm chứng", "Rào kiểm duyệt đầu vào/đầu ra và", "bảng bằng chứng ghim theo phiên"),
    ]
    for i, (t, d1, d2) in enumerate(rows_m):
        y = 74 + i * 126
        c.box(518, y, 412, 102, [t, d1, d2], font_size=20, line_gap=26)

    c.group_frame(984, 20, 436, 580, "3. Chỉ tiêu kiểm chứng thực nghiệm", dashed=True)
    rows_r = [
        ("Chống bịa đặt điều khoản (O02)", "Từ chối trung thực 100%,", "tuyệt đối không bịa Điều 999"),
        ("Độ phủ ngữ cảnh & cấu trúc V3", "Ragas Context Recall 0,9333;", "Doc Recall@24 duy trì 1,0000"),
        ("Đạt 30/31 benchmark -> 5/5 QA", "Hồi phục ca B02 HTTP 200;", "6/6 tiêu chí C1-C6 đều ĐẠT"),
        ("Độ trễ trung vị & bảo toàn DB", "Golden-50 P50 giảm 6,35x (8,96s);", "mongo_delta = 0 trên 10 bảng"),
    ]
    for i, (t, d1, d2) in enumerate(rows_r):
        y = 74 + i * 126
        c.box(1004, y, 396, 102, [t, d1, d2], font_size=20, line_gap=26)

    for i in range(4):
        yc = 125 + i * 126
        c.arrow([(444, yc), (518, yc)])
        c.arrow([(930, yc), (1004, yc)])
    save("ch1-01-khoang-trong-rag-phap-ly", c)


def build_ch1_02() -> None:
    c = SvgCanvas(1440, 560)
    pillars = [
        ("Trụ cột 1: Tuyển chọn & Nạp kho", ["518.255 hồ sơ -> 6.541 VB", "Phân đoạn Điều/Khoản 320 token", "Dense Vertex 1024d + Sparse BM25", "Đồng bộ 1:1:1 Qdrant & Supabase"]),
        ("Trụ cột 2: Truy hồi & Kiểm chứng", ["NeMo Guardrails vào/ra (75s)", "Hybrid RRF + DBSF (k=60)", "Xếp hạng hiệu lực & cứu VB gốc", "Tavily 2 tầng + 6-Provider LLM"]),
        ("Trụ cột 3: Hồ sơ & Đối chiếu", ["Hồ sơ theo (user_id, client_id)", "Tách DOCX/PDF (256 MiB / 15s)", "Ghim bằng chứng & kiểm chứng", "Redline & xuất DOCX NĐ 30"]),
        ("Trụ cột 4: Quản trị & Đánh giá", ["Ma trận 135 route & RBAC 3 role", "Evaluation Lab & Golden-50", "Cấu hình AI, log & corpus queue", "Sổ đăng ký hiệu lực dùng chung"]),
    ]
    for i, (title, lines) in enumerate(pillars):
        x = 24 + i * 354
        c.group_frame(x, 36, 334, 364, title, dashed=(i % 2 == 1))
        for j, ln in enumerate(lines):
            c.box(x + 14, 90 + j * 72, 306, 56, [ln], font_size=19)
        if i < 3:
            c.arrow([(x + 334, 218), (x + 354, 218)])
    c.box(120, 442, 1200, 88, ["Vòng phản hồi khép kín: Nhật ký Evaluation & Feedback (321 bản ghi) -> 2.556 kiểm thử TDD -> Tinh chỉnh V4"], font_size=20)
    c.arrow([(1250, 400), (1250, 442)])
    c.arrow([(190, 442), (190, 400)])
    save("ch1-02-vong-doi-he-thong-vietlex", c)


def build_ch2_01() -> None:
    c = SvgCanvas(1440, 760)
    layers = [
        ("Lớp 1: Giao diện Trình duyệt (27 Màn hình HTML/JS/CSS)", [
            "Công khai & Tra cứu (8 MH)", "Tài khoản & Hồ sơ (8 MH)", "Quản trị Vận hành (11 MH)", "Luồng NDJSON & Ngăn chứng cứ"
        ]),
        ("Lớp 2: Cổng Web FastAPI & Kiểm soát Truy cập", [
            "Jinja2 SSR Router", "Session Cookie & CSRF", "RBAC (Khách / User / Admin)", "Admission & Quota Demo Guard"
        ]),
        ("Lớp 3: Đường ống RAG V4 & Kiểm duyệt Đa tầng", [
            "NeMo Guardrails Vào/Ra", "Guarded Answer Cache (256)", "Vertex + Qdrant Hybrid V3", "Citation Clause Guard"
        ]),
        ("Lớp 4: Dịch vụ Nghiệp vụ, Hồ sơ & Nhà cung cấp AI", [
            "Workspace & Evidence Service", "Worker Tài liệu (256 MiB / 15s)", "Free Web Research (.gov.vn)", "6-Provider Direct LLM Router"
        ]),
        ("Lớp 5: Tầng Lưu trữ Đám mây & Ngoại tuyến", [
            "Supabase PostgreSQL (4 bảng)", "Qdrant Cloud (4 collection)", "MongoDB Atlas (9+1 col.)", "SQLite 3,31 GB & Corpus"
        ]),
    ]
    for i, (title, boxes) in enumerate(layers):
        y = 24 + i * 144
        c.group_frame(28, y, 1384, 118, title, dashed=(i in (1, 4)))
        bw = 316
        gap = 24
        for j, bx in enumerate(boxes):
            c.box(48 + j * (bw + gap), y + 48, bw, 54, [bx], font_size=19)
        if i < 4:
            for cx in (220, 560, 900, 1220):
                c.arrow([(cx, y + 118), (cx, y + 144)])
    save("ch2-01-kien-truc-phan-tang-tong-the", c)


def build_ch2_02() -> None:
    c = SvgCanvas(1480, 780)
    c.group_frame(24, 24, 1432, 232, "Giai đoạn 1: Tuyển chọn 4 tầng theo thẩm quyền quy phạm (518.255 -> 6.541 văn bản)", dashed=True)
    c.box(42, 78, 306, 156, ["Nguồn thô SQLite Zstd", "518.255 VB (3,31 GB)", "Loại 5 cờ lỗi & 77 Anh ngữ", "Gắn 44 VB superseded"], font_size=20, line_gap=28)
    tiers = [
        ("Tầng A (627 VB)", "Hiến pháp, Bộ luật, Luật", "52.390 điểm (không trần)"),
        ("Tầng B (1.712 VB)", "Nghị định 2015-2026", "114.911 điểm (PL <= 16)"),
        ("Tầng D (2.288 VB)", "Nghị quyết TW (6 CQ)", "28.496 điểm (PL <= 16)"),
        ("Tầng E (1.914 VB)", "Thông tư 2020-2026", "29.202 điểm (trần 20)"),
    ]
    for i, (t1, t2, t3) in enumerate(tiers):
        c.box(382 + i * 266, 78, 250, 156, [t1, t2, t3], font_size=20, line_gap=30)
    c.arrow([(348, 156), (382, 156)])

    c.group_frame(24, 286, 1432, 232, "Giai đoạn 2: Tách cấu trúc phân cấp & Mã hóa song song Dense + Sparse", dashed=False)
    c.box(42, 340, 424, 156, ["Bóc cấu trúc & chuẩn hóa NFC", "Chương -> Mục -> Điều -> Khoản", "Giữ trọn Điều <= 320 token (gối 32)", "Gắn SHA-256 từng văn bản"], font_size=20, line_gap=28)
    c.box(522, 340, 434, 156, ["Nhánh Dense (Ngữ nghĩa)", "Google Vertex gemini-embedding-2", "1.024 chiều · Khoảng cách Cosine", "Chỉ mục vector trên đĩa Qdrant"], font_size=20, line_gap=28)
    c.box(1010, 340, 426, 156, ["Nhánh Sparse (BM25 Tiếng Việt)", "pyvi.ViTokenizer + blake2b 31-bit", "k1=1,2; b=0,75; avgdl=979,12", "Giữ 192 từ, bảo toàn 64 từ đầu"], font_size=20, line_gap=28)
    c.arrow([(466, 418), (522, 418)])
    c.arrow([(956, 418), (1010, 418)])
    c.arrow([(740, 256), (740, 286)])

    c.group_frame(24, 548, 1432, 208, "Giai đoạn 3: Nạp đồng bộ đa kho theo nguyên tắc 1:1:1 Parity (6.541 VB / 224.999 điểm)", dashed=True)
    c.box(42, 604, 424, 130, ["Supabase PostgreSQL (public)", "4 bảng: legal_documents (6.541),", "runs, passages, active"], font_size=20, line_gap=28)
    c.box(522, 604, 434, 130, ["Qdrant V3 Hybrid Collection", "224.999 điểm · 449.998 vector", "4 chỉ mục: year, id, type, validity"], font_size=20, line_gap=28)
    c.box(1010, 604, 426, 130, ["Qdrant Body Search Collection", "6.541 VB đầy đủ (text index)", "Khớp cụm từ số hiệu & Điều"], font_size=20, line_gap=28)
    c.arrow([(254, 518), (254, 604)])
    c.arrow([(739, 518), (739, 604)])
    c.arrow([(1223, 518), (1223, 604)])
    save("ch2-02-pipeline-tuyen-chon-nap-du-lieu", c)


def build_ch2_03() -> None:
    c = SvgCanvas(1480, 740)
    steps = [
        ("1. Tiền xử lý & Guardrails Đầu vào", "Chuẩn hóa NFC, chặn lời chào / ngoài", "phạm vi bằng NeMo Rails (75s)"),
        ("2. Kiểm tra Cache Kiểm duyệt", "Tra GuardedAnswerCache (256 mục,", "bỏ qua câu hỏi hiệu lực hiện tại)"),
        ("3. Truy hồi lai Qdrant V3", "Prefetch = max(20, 4*limit); trộn", "0,5 RRF(k=60) + 0,5 DBSF"),
        ("4. Xếp hạng Hiệu lực & Thứ bậc", "Phạt superseded (0,25x - 0,01);", "cộng trọng số 6 cấp quy phạm & năm"),
        ("5. Mở rộng Điều qua Supabase", "Tối đa 3 VB (5,0s), đối chiếu", "SHA-256 trước khi đọc Khoản lân cận"),
        ("6. Lọc Chất lượng & Cứu VB Gốc", "Ghi quality/situation_filtered;", "bổ sung Bộ luật vàng bị thiếu"),
        ("7. Bổ trợ Web Tavily 2 Tầng", "Tầng 1 chỉ tin .gov.vn; tầng 2", "dùng làm gợi ý tìm nguồn gốc"),
        ("8. Định tuyến 6-Provider LLM", "Vertex, Gemini, Groq, OpenRouter,", "NIM, OmniGate + phát NDJSON"),
        ("9. Kiểm chứng Điều/Khoản & Đầu ra", "Citation Clause Guard sửa số Khoản", "xác định + NeMo Output Rail"),
    ]
    for i, (t, d1, d2) in enumerate(steps):
        col = i % 3
        row = i // 3
        x = 34 + col * 484
        y = 44 + row * 238
        c.box(x, y, 444, 146, [t, d1, d2], font_size=20, line_gap=28, dashed=(i in (1, 6)))
        if col < 2:
            c.arrow([(x + 444, y + 73), (x + 484, y + 73)])
        if col == 2 and row < 2:
            y_mid = y + 192
            c.arrow([(x + 222, y + 146), (x + 222, y_mid), (256, y_mid), (256, y + 238)])
    save("ch2-03-pipeline-rag-v4-truy-xuat-kiem-chung", c)


def build_ch2_04() -> None:
    c = SvgCanvas(1440, 680)
    c.box(380, 28, 680, 64, ["HỆ THỐNG GIAO DIỆN WEB VIETLEX (27 MÀN HÌNH)"], font_size=21)
    groups = [
        ("1. Khu vực Công khai & Tra cứu (8 MH)", [
            "MH 1: Trang chủ Hỏi đáp Pháp luật",
            "MH 2: Kết quả & Ngăn Bằng chứng",
            "MH 3: Tra cứu Văn bản (Siêu dữ liệu)",
            "MH 4: Tra cứu Toàn văn Điều khoản",
            "MH 5: Trình đọc Văn bản Ba cột",
            "MH 6: Tra cứu Sự kiện Hiệu lực",
            "MH 7: Phòng Đánh giá (Evaluation Lab)",
            "MH 8: Quyền riêng tư & Điều khoản",
        ]),
        ("2. Tài khoản & Hồ sơ Nghiên cứu (8 MH)", [
            "MH 9: Đăng nhập & Quota Demo",
            "MH 10: Đăng ký & Khôi phục Mật khẩu",
            "MH 11: Danh sách Hồ sơ Nghiên cứu",
            "MH 12: Chi tiết Hồ sơ & Quy trình 4 bước",
            "MH 13: Tài liệu Cá nhân & Bảng Bằng chứng",
            "MH 14: Công cụ Nghiên cứu Web & Nguồn",
            "MH 15: Trình soạn Báo cáo & Phát hiện",
            "MH 16: Cài đặt Tài khoản & Phiên",
        ]),
        ("3. Khu vực Quản trị Vận hành (11 MH)", [
            "MH 17: Tổng quan Vận hành Quản trị",
            "MH 18: Quản trị Nhà cung cấp AI (6 LLM)",
            "MH 19: Nhật ký & Chi tiết Yêu cầu",
            "MH 20: Nhật ký Kiểm toán Quản trị",
            "MH 21: Quản trị Tài khoản & Phân quyền",
            "MH 22: Sổ Đăng ký Hiệu lực Dùng chung",
            "MH 23: Hàng đợi Chất lượng Corpus",
            "MH 24: Xử lý Phản hồi Người dùng",
            "MH 25: Chất lượng Đo lường & Lỗi Bước",
            "MH 26: Thống kê Lưu lượng & Token",
            "MH 27: Hệ thống, Giới hạn & Admission",
        ]),
    ]
    for g_idx, (gt, items) in enumerate(groups):
        gx = 28 + g_idx * 470
        c.group_frame(gx, 136, 444, 520, gt, dashed=(g_idx == 1))
        c.arrow([(720, 92), (720, 114), (gx + 222, 114), (gx + 222, 136)])
        gap_y = 42 if len(items) > 8 else 52
        for k, it in enumerate(items):
            c.box(gx + 16, 188 + k * gap_y, 412, 36 if len(items) > 8 else 42, [it], font_size=18)
    save("ch2-04-so-do-phan-ra-he-thong-giao-dien", c)


def build_uml_01_02_03() -> None:
    c1 = SvgCanvas(1440, 560)
    c1.box(380, 26, 680, 62, ["PHÂN HỆ CÔNG KHAI & TRA CỨU PHÁP LUẬT"], font_size=20)
    cols = [
        ("Hỏi đáp Pháp luật", ["Trang chủ Hỏi đáp", "Thanh điều hướng & Phiên mẫu", "Tiến trình Luồng NDJSON", "Ngăn Bằng chứng Pháp lý"]),
        ("Tra cứu & Đọc văn bản", ["Tra cứu Siêu dữ liệu", "Tra cứu Toàn văn Điều khoản", "Trình đọc Ba cột & Lọc Điều", "Ghim dẫn chiếu sang Hồ sơ"]),
        ("Hiệu lực, Đánh giá & Pháp lý", ["Tra cứu Sự kiện Hiệu lực", "Phòng Công bố Evaluation Lab", "Chính sách Quyền riêng tư", "Điều khoản Sử dụng Dịch vụ"]),
    ]
    for i, (t, sub) in enumerate(cols):
        gx = 36 + i * 466
        c1.group_frame(gx, 134, 436, 396, t, dashed=(i == 1))
        c1.arrow([(720, 88), (720, 110), (gx + 218, 110), (gx + 218, 134)])
        for j, s in enumerate(sub):
            c1.box(gx + 24, 192 + j * 80, 388, 60, [s], font_size=19)
    save("uml-01-phan-ra-man-hinh-khach", c1)

    c2 = SvgCanvas(1440, 580)
    c2.box(380, 26, 680, 62, ["PHÂN HỆ TÀI KHOẢN & HỒ SƠ NGHIÊN CỨU"], font_size=20)
    cols2 = [
        ("Xác thực & Thiết lập Tài khoản", ["Đăng nhập & Hạn mức Demo", "Đăng ký & Xác minh Email", "Khôi phục & Đặt lại Mật khẩu", "Cài đặt Phiên & Quản lý Dữ liệu"]),
        ("Quản lý Hồ sơ & Tài liệu", ["Danh sách Hồ sơ Nghiên cứu", "Tổng quan 4 Bước Điều tra", "Tài liệu Cá nhân & Tách Điều", "Bảng Bằng chứng Đã ghim"]),
        ("Phân tích & Bàn giao Luật sư", ["Tìm & Đọc Nguồn .gov.vn", "Kiểm chứng Khẳng định & Timeline", "So sánh Redline Hai Phiên bản", "Trình Soạn Thảo & Xuất Báo cáo"]),
    ]
    for i, (t, sub) in enumerate(cols2):
        gx = 36 + i * 466
        c2.group_frame(gx, 134, 436, 416, t, dashed=(i == 1))
        c2.arrow([(720, 88), (720, 110), (gx + 218, 110), (gx + 218, 134)])
        for j, s in enumerate(sub):
            c2.box(gx + 24, 192 + j * 84, 388, 62, [s], font_size=19)
    save("uml-02-phan-ra-man-hinh-tai-khoan-ho-so", c2)

    c3 = SvgCanvas(1440, 620)
    c3.box(380, 26, 680, 62, ["PHÂN HỆ QUẢN TRỊ VẬN HÀNH (ADMIN CONSOLE)"], font_size=20)
    cols3 = [
        ("Giám sát & Nhật ký", ["Tổng quan Vận hành", "Nhật ký & Chi tiết Yêu cầu", "Nhật ký Kiểm toán Quản trị", "Chặn Admission & Sức khỏe HT"]),
        ("Mô hình, Tài khoản & Hiệu lực", ["Cấu hình 6 Nhà cung cấp AI", "Quản lý Tài khoản & Vai trò", "Thu hồi Phiên Người dùng", "Sổ Đăng ký Hiệu lực Dùng chung"]),
        ("Dữ liệu & Chất lượng", ["Hàng đợi Metadata Corpus", "Xử lý Phản hồi theo Trace", "Chất lượng Judge & Lỗi Bước", "Thống kê Lưu lượng & Token"]),
    ]
    for i, (t, sub) in enumerate(cols3):
        gx = 36 + i * 466
        c3.group_frame(gx, 134, 436, 452, t, dashed=(i == 1))
        c3.arrow([(720, 88), (720, 110), (gx + 218, 110), (gx + 218, 134)])
        for j, s in enumerate(sub):
            c3.box(gx + 24, 192 + j * 92, 388, 66, [s], font_size=19)
    save("uml-03-phan-ra-man-hinh-quan-tri", c3)


def build_uml_04_05_06() -> None:
    c4 = SvgCanvas(1440, 520)
    nodes = [
        ("1. Nhập câu hỏi", "Lịch sử hội thoại", "Kiểm duyệt đầu vào"),
        ("2. Cache & Rewrite", "Kiểm tra Cache kiểm duyệt", "Chuẩn hóa truy vấn NFC"),
        ("3. Truy hồi lai V3", "Dense + Sparse trên Qdrant", "Hợp nhất RRF + DBSF"),
        ("4. Mở rộng & Cứu VB", "Đọc trọn Điều (Supabase)", "Đối chiếu SHA-256 & Rescue"),
        ("5. Nguồn Web & Sinh", "Tavily Tầng 1 (.gov.vn)", "Định tuyến 6-Provider LLM"),
        ("6. Kiểm chứng & Xuất", "Sửa Điều/Khoản xác định", "NeMo Output & NDJSON Stream"),
    ]
    for i, (t, d1, d2) in enumerate(nodes):
        col = i % 3
        row = i // 3
        x = 42 + col * 468
        y = 56 + row * 238
        c4.box(x, y, 412, 134, [t, d1, d2], font_size=20, line_gap=30, dashed=(i == 1))
        if col < 2:
            c4.arrow([(x + 412, y + 67), (x + 468, y + 67)])
        if i == 2:
            c4.arrow([(x + 206, y + 134), (x + 206, 240), (248, 240), (248, 294)])
    save("uml-04-luong-chinh-hoi-dap", c4)

    c5 = SvgCanvas(1440, 480)
    steps5 = [
        ("Nhập truy vấn tra cứu", "Số hiệu, từ khóa hoặc", "mốc ngày hiệu lực"),
        ("Chọn chế độ lọc", "Theo Siêu dữ liệu hoặc", "Toàn văn nội dung điều"),
        ("Truy vấn chỉ mục kép", "Supabase FTS GIN và", "Qdrant Payload Text"),
        ("Mở Trình đọc 3 cột", "Mục lục Điều, Toàn văn", "và Cột Công cụ"),
        ("Kiểm tra & Ghim nguồn", "Xem chuỗi hiệu lực hoặc", "ghim sang Hồ sơ nghiên cứu"),
    ]
    for i, (t, d1, d2) in enumerate(steps5):
        col = i % 3 if i < 3 else (i - 3)
        row = 0 if i < 3 else 1
        x = 46 + col * 468 if row == 0 else 280 + col * 468
        y = 48 + row * 230
        c5.box(x, y, 410, 128, [t, d1, d2], font_size=20, line_gap=28)
        if row == 0 and col < 2:
            c5.arrow([(x + 410, y + 64), (x + 468, y + 64)])
        if i == 2:
            c5.arrow([(x + 205, y + 128), (x + 205, 224), (485, 224), (485, 278)])
        if row == 1 and col == 0:
            c5.arrow([(x + 410, y + 64), (x + 468, y + 64)])
    save("uml-05-luong-chinh-tra-cuu-doc", c5)

    c6 = SvgCanvas(1440, 500)
    steps6 = [
        ("1. Khởi tạo Hồ sơ", "Đặt tiêu đề, mục tiêu", "và giả định cần kiểm tra"),
        ("2. Thu thập Căn cứ", "Ghim từ Hỏi đáp, Đọc VB", "hoặc nguồn web .gov.vn"),
        ("3. Tải & Tách Tài liệu", "Đọc DOCX/PDF giới hạn", "256 MiB RAM / 15 giây"),
        ("4. Phân tích & Kiểm chứng", "Kiểm chứng khẳng định,", "dựng Timeline & Redline"),
        ("5. Rà soát & Theo dõi", "Chốt quyết định xử lý", "từng phát hiện rà soát"),
        ("6. Hoàn thiện & Xuất Bản", "Biên tập và xuất tệp", "DOCX chuẩn NĐ 30/2020"),
    ]
    for i, (t, d1, d2) in enumerate(steps6):
        col = i % 3
        row = i // 3
        x = 42 + col * 468
        y = 50 + row * 234
        c6.box(x, y, 412, 130, [t, d1, d2], font_size=20, line_gap=28)
        if col < 2:
            c6.arrow([(x + 412, y + 65), (x + 468, y + 65)])
        if i == 2:
            c6.arrow([(x + 206, y + 130), (x + 206, 232), (248, 232), (248, 284)])
    save("uml-06-luong-chinh-ho-so-nghiencuu", c6)


def build_uml_07_08() -> None:
    # SPLIT CLASS DIAGRAM 1: width=1500, NO stereotype (avoids hardcoded 16px), font_size=20 -> 19px -> 4.85pt!
    c7 = SvgCanvas(1500, 820)
    c7.class_box(
        490, 30, 520, "RagPipelineOrchestrator",
        ["- retrieval_limit: int = 12", "- deep_reading_budget_s: int = 60", "- max_context_tokens: int = 8000"],
        ["+ stream_answer(query, session): AsyncIter", "+ apply_stage_filters(hits): list"],
        font_size=20,
    )
    c7.class_box(
        26, 290, 456, "VertexQdrantRetriever",
        ["- dense_dim: int = 1024", "- sparse_k1: float = 1.2", "- rrf_weight: float = 0.5"],
        ["+ hybrid_search(query, filters): list", "+ apply_validity_rank(docs): list"],
        font_size=20,
    )
    c7.class_box(
        522, 290, 456, "V3ArticleExpander",
        ["- max_documents: int = 3", "- timeout_s: float = 5.0", "- sha_verified_only: bool = True"],
        ["+ expand_article(hits): list[Clause]", "+ verify_sha256(doc_id, h): bool"],
        font_size=20,
    )
    c7.class_box(
        1018, 290, 456, "CitationClauseGuard",
        ["- strict_article_match: bool = True", "- strip_ungrounded: bool = True"],
        ["+ correct_clauses(text, ev): str", "+ drop_ungrounded(text, ids): str"],
        font_size=20,
    )
    c7.class_box(
        26, 565, 456, "NemoGuardrailsService",
        ["- mode: str = 'enforce'", "- timeout_s: float = 75.0"],
        ["+ check_input_rail(q): Decision", "+ check_output_rail(ans, ev): Decision"],
        font_size=20,
    )
    c7.class_box(
        522, 565, 456, "GuardedAnswerCache",
        ["- capacity: int = 256", "- pipeline_fingerprint: str"],
        ["+ lookup(query, scope): Cached?", "+ store_if_ok(query, ans): void"],
        font_size=20,
    )
    c7.class_box(
        1018, 565, 456, "DirectLlmProviderRouter",
        ["- providers: list[6]", "- fallback_order: list[str]"],
        ["+ route_stream(prompt, cfg): Iter", "+ record_usage(trace): void"],
        font_size=20,
    )
    for cx in (254, 750, 1246):
        c7.arrow([(750, 198), (750, 244), (cx, 244), (cx, 290)], dashed=False)
    c7.arrow([(254, 460), (254, 565)], dashed=True)
    c7.arrow([(750, 460), (750, 565)], dashed=True)
    c7.arrow([(1246, 460), (1246, 565)], dashed=True)
    save("uml-07-lop-truy-hoi-va-kiem-chung", c7)

    # SPLIT CLASS DIAGRAM 2
    c8 = SvgCanvas(1500, 820)
    c8.class_box(
        490, 30, 520, "ResearchWorkspaceService",
        ["- owner_scope: (client_id, user_id)", "- max_pinned_evidence: int", "- retention_ttl_enabled: bool"],
        ["+ create_ws(title, goal): Workspace", "+ pin_evidence(ws_id, item): Item"],
        font_size=20,
    )
    c8.class_box(
        26, 290, 456, "DocumentIngestionWorker",
        ["- max_upload_mb: int = 20", "- max_ram_mib: int = 256", "- timeout_s: int = 15"],
        ["+ parse_structure(file): list", "+ run_subprocess(path): JSON"],
        font_size=20,
    )
    c8.class_box(
        522, 290, 456, "DocumentRedlineEngine",
        ["- max_clauses: int = 100", "- max_chars: int = 250000"],
        ["+ align_sections(a, b): list[Diff]", "+ export_decree30_docx(ws): bytes"],
        font_size=20,
    )
    c8.class_box(
        1018, 290, 456, "FreeWebResearchService",
        ["- total_budget_s: int = 180", "- max_queries: int = 5", "- tier1_domain: str = '.gov.vn'"],
        ["+ plan_search(topic): SearchPlan", "+ cancel_or_fetch(run_id): State"],
        font_size=20,
    )
    c8.class_box(
        26, 565, 456, "LegalSearchAndReader",
        ["- body_index: str = 'body-v1'", "- max_article_toc: int"],
        ["+ search(q, filters): Hits", "+ resolve_status(doc, date): State"],
        font_size=20,
    )
    c8.class_box(
        522, 565, 456, "LegalRegistryService",
        ["- shared_registry: bool = True", "- audit_required: bool = True"],
        ["+ queue_review(ws_id): Review", "+ publish_withdraw(id, adm): void"],
        font_size=20,
    )
    c8.class_box(
        1018, 565, 456, "AuthAndSessionManager",
        ["- csrf_enforced: bool = True", "- roles: ('guest','user','admin')"],
        ["+ authenticate(email, pwd): Sess", "+ revoke_sessions(uid): int"],
        font_size=20,
    )
    for cx in (254, 750, 1246):
        c8.arrow([(750, 198), (750, 244), (cx, 244), (cx, 290)], dashed=False)
    c8.arrow([(254, 460), (254, 565)], dashed=True)
    c8.arrow([(750, 460), (750, 565)], dashed=True)
    c8.arrow([(1246, 460), (1246, 565)], dashed=True)
    save("uml-08-lop-ho-so-van-ban-va-phien", c8)


def build_uml_09_10_11() -> None:
    c9 = SvgCanvas(1380, 740)
    c9.group_frame(250, 24, 1106, 692, "Phạm vi hệ thống VietLex - Tác nhân Khách truy cập", dashed=False)
    add_actor(c9, 116, 290, "Khách truy cập")
    ucs = [
        ("UC-01: Gửi câu hỏi pháp luật theo luồng", 560, 96),
        ("UC-02: Mở ngăn đối chiếu bằng chứng", 560, 186),
        ("UC-03: Tra cứu theo số hiệu & siêu dữ liệu", 560, 276),
        ("UC-04: Tra cứu toàn văn điều khoản", 560, 366),
        ("UC-05: Đọc văn bản 3 cột & lọc Điều", 560, 456),
        ("UC-06: Tra cứu sự kiện hiệu lực theo ngày", 560, 546),
        ("UC-07: Xem Evaluation Lab & Trang pháp lý", 560, 636),
    ]
    for txt, cx, cy in ucs:
        add_oval_uc(c9, cx, cy, 276, 34, [txt], font_size=19)
        c9.arrow([(160, 340), (284, cy)], end_marker="")
    add_oval_uc(c9, 1150, 140, 175, 36, ["Kiểm tra hạn mức Demo"], font_size=18)
    add_oval_uc(c9, 1150, 456, 175, 36, ["Ghim dẫn chiếu tạm"], font_size=18)
    c9.arrow([(836, 96), (975, 140)], dashed=True, label="<<include>>", label_pos=(905, 102), font_size=17)
    c9.arrow([(836, 456), (975, 456)], dashed=True, label="<<extend>>", label_pos=(905, 434), font_size=17)
    save("uml-09-use-case-khach", c9)

    c10 = SvgCanvas(1400, 780)
    c10.group_frame(260, 24, 1116, 732, "Phạm vi hệ thống VietLex - Tác nhân Người dùng đã đăng nhập", dashed=False)
    add_actor(c10, 126, 230, "Người dùng")
    add_actor(c10, 126, 510, "Khách (Kế thừa)")
    c10.arrow([(126, 480), (126, 376)], end_marker="hollow_tri")
    ucs10 = [
        ("UC-08: Đăng nhập, xác minh & quản lý phiên", 576, 98),
        ("UC-09: Tạo và lưu trữ Hồ sơ Nghiên cứu", 576, 190),
        ("UC-10: Tải lên DOCX/PDF & tách điều khoản", 576, 282),
        ("UC-11: Nghiên cứu web chính thức (.gov.vn)", 576, 374),
        ("UC-12: Kiểm chứng khẳng định & dựng Timeline", 576, 466),
        ("UC-13: So sánh Redline hai phiên bản tài liệu", 576, 558),
        ("UC-14: Quản lý Bảng Bằng chứng & Xuất DOCX NĐ 30", 576, 650),
    ]
    for txt, cx, cy in ucs10:
        add_oval_uc(c10, cx, cy, 290, 34, [txt], font_size=19)
        c10.arrow([(170, 290), (286, cy)], end_marker="")
    add_oval_uc(c10, 1170, 374, 178, 38, ["Giới hạn 180s / 3 URL"], font_size=18)
    add_oval_uc(c10, 1170, 282, 178, 38, ["Giới hạn 256 MiB RAM"], font_size=18)
    c10.arrow([(866, 282), (992, 282)], dashed=True, label="<<include>>", label_pos=(929, 260), font_size=17)
    c10.arrow([(866, 374), (992, 374)], dashed=True, label="<<include>>", label_pos=(929, 352), font_size=17)
    save("uml-10-use-case-nguoi-dung", c10)

    c11 = SvgCanvas(1400, 780)
    c11.group_frame(260, 24, 1116, 732, "Phạm vi hệ thống VietLex - Tác nhân Quản trị viên (RBAC admin)", dashed=False)
    add_actor(c11, 126, 330, "Quản trị viên")
    ucs11 = [
        ("UC-15: Theo dõi Tổng quan, Usage & Admission", 576, 98),
        ("UC-16: Cấu hình & kiểm thử 6 Nhà cung cấp LLM", 576, 190),
        ("UC-17: Tra cứu Nhật ký Yêu cầu & Chi tiết Trace", 576, 282),
        ("UC-18: Giám sát Nhật ký Kiểm toán Quản trị", 576, 374),
        ("UC-19: Cấp/Hạ quyền, Bật/Tắt & Thu hồi phiên User", 576, 466),
        ("UC-20: Công bố & Thu hồi Sổ Hiệu lực Dùng chung", 576, 558),
        ("UC-21: Xử lý Hàng đợi Corpus, Feedback & Ragas", 576, 650),
    ]
    for txt, cx, cy in ucs11:
        add_oval_uc(c11, cx, cy, 294, 34, [txt], font_size=19)
        c11.arrow([(170, 390), (282, cy)], end_marker="")
    add_oval_uc(c11, 1170, 512, 175, 38, ["Ghi nhật ký Audit"], font_size=18)
    c11.arrow([(870, 558), (995, 520)], dashed=True, label="<<include>>", label_pos=(935, 560), font_size=17)
    c11.arrow([(870, 466), (995, 504)], dashed=True, label="<<include>>", label_pos=(935, 452), font_size=17)
    save("uml-11-use-case-quan-tri-vien", c11)


def build_uml_12_13_14() -> None:
    c12 = SvgCanvas(1440, 840)
    c12.group_frame(34, 72, 318, 744, "Trình duyệt Client", dashed=True)
    c12.group_frame(368, 72, 700, 744, "Bộ điều phối & Kiểm chứng V4", dashed=False)
    c12.group_frame(1084, 72, 330, 744, "Qdrant / Supabase / LLM", dashed=True)
    add_dot(c12, 193, 134, 12)
    c12.box(50, 168, 286, 68, ["Nhập & gửi câu hỏi", "Mở luồng nhận NDJSON"], font_size=20, line_gap=26)
    c12.box(406, 168, 308, 68, ["NeMo Guardrails Đầu vào", "Phân loại ý định & Scope"], font_size=20, line_gap=26)
    c12.diamond(876, 202, 124, 48, ["Hợp lệ?"], font_size=19)
    c12.box(406, 292, 308, 72, ["Tra GuardedAnswerCache", "Bỏ qua nếu hỏi hiệu lực"], font_size=20, line_gap=26)
    c12.box(1106, 292, 286, 74, ["Truy hồi lai Qdrant V3", "0,5 RRF + 0,5 DBSF"], font_size=20, line_gap=26)
    c12.box(1106, 414, 286, 76, ["Mở rộng Điều Supabase", "Kiểm chứng SHA-256"], font_size=20, line_gap=26)
    c12.box(406, 418, 600, 76, ["Xếp hạng Hiệu lực, Lọc Tình huống & Cứu VB", "Bổ trợ Tavily Tầng 1 (.gov.vn) khi thiếu quy định mới"], font_size=20, line_gap=26)
    c12.box(1106, 540, 286, 74, ["Định tuyến 6-Provider LLM", "Sinh từng đoạn token"], font_size=20, line_gap=26)
    c12.box(406, 540, 600, 76, ["Citation Clause Guard & NeMo Đầu ra", "Khớp số Khoản xác định, loại trích dẫn thừa"], font_size=20, line_gap=26)
    c12.box(50, 666, 286, 76, ["Hiển thị câu trả lời", "Mở Ngăn Bằng chứng"], font_size=20, line_gap=26)
    add_dot(c12, 193, 780, 10, double=True)

    c12.arrow([(193, 146), (193, 168)])
    c12.arrow([(336, 202), (406, 202)])
    c12.arrow([(714, 202), (752, 202)])
    c12.arrow([(876, 154), (876, 34), (16, 34), (16, 704), (50, 704)], label="Không (Từ chối ngoài phạm vi)", label_pos=(600, 34), font_size=18)
    c12.arrow([(876, 250), (876, 270), (560, 270), (560, 292)], label="Có", label_pos=(795, 260), font_size=18)
    c12.arrow([(714, 328), (1106, 328)])
    c12.arrow([(1249, 366), (1249, 414)])
    c12.arrow([(1106, 452), (1006, 452)])
    c12.arrow([(700, 494), (700, 518), (1249, 518), (1249, 540)])
    c12.arrow([(1106, 578), (1006, 578)])
    c12.arrow([(700, 616), (700, 642), (336, 642), (336, 704)])
    c12.arrow([(193, 742), (193, 765)])
    save("uml-12-hoat-dong-hoi-dap", c12)

    c13 = SvgCanvas(1400, 620)
    add_dot(c13, 96, 130, 12)
    c13.box(156, 92, 276, 78, ["Chọn Phạm vi Tìm kiếm", "Siêu dữ liệu hay Toàn văn"], font_size=20, line_gap=26)
    c13.diamond(570, 130, 126, 46, ["Toàn văn?"], font_size=18)
    c13.box(744, 52, 310, 70, ["Tìm Qdrant Body Index", "Khớp từ khóa & cụm điều"], font_size=20, line_gap=26)
    c13.box(744, 152, 310, 70, ["Lọc Siêu dữ liệu Supabase", "Số hiệu, Loại VB, Cơ quan"], font_size=20, line_gap=26)
    c13.box(1100, 96, 260, 76, ["Hiển thị Kết quả & Trích"], font_size=20)
    c13.box(920, 310, 440, 80, ["Mở Trình đọc 3 cột & Nạp Mục lục Điều", "Lọc Chương/Điều & Tra cứu Hiệu lực"], font_size=20, line_gap=26)
    c13.box(400, 310, 450, 80, ["Đọc Chuỗi Sửa đổi / Thay thế theo ngày", "Hoặc Ghim Điều sang Hồ sơ Nghiên cứu"], font_size=20, line_gap=26)
    add_dot(c13, 180, 350, 10, double=True)
    c13.arrow([(108, 130), (156, 130)])
    c13.arrow([(432, 130), (444, 130)])
    c13.arrow([(570, 84), (744, 84)], label="Có", font_size=18)
    c13.arrow([(570, 176), (744, 176)], label="Không", font_size=18)
    c13.arrow([(1054, 88), (1100, 120)])
    c13.arrow([(1054, 186), (1100, 145)])
    c13.arrow([(1230, 172), (1230, 310)])
    c13.arrow([(920, 350), (850, 350)])
    c13.arrow([(400, 350), (195, 350)])
    save("uml-13-hoat-dong-tra-cuu-hieu-luc", c13)

    c14 = SvgCanvas(1440, 640)
    add_dot(c14, 86, 140, 12)
    c14.box(144, 98, 290, 84, ["Lập Kế hoạch Nguồn", "Đặt mục tiêu & 5 truy vấn"], font_size=20, line_gap=26)
    c14.box(490, 98, 306, 84, ["Kiểm tra Ngân sách 180s", "Khởi tạo Run & Tách 3 pha"], font_size=20, line_gap=26)
    c14.box(852, 98, 340, 84, ["Tìm & Lọc Tên miền .gov.vn", "Đọc tối đa 3 URL, 2 luồng"], font_size=20, line_gap=26)
    c14.box(852, 290, 340, 84, ["Bóc PDF/HTML Subprocess", "5 trang; 256 MiB / 15 giây"], font_size=20, line_gap=26)
    c14.box(450, 290, 340, 84, ["Phân tích Khẳng định", "Gắn trạng thái đủ/thiếu căn cứ"], font_size=20, line_gap=26)
    c14.box(74, 290, 316, 84, ["Lưu vào Hồ sơ Nghiên cứu", "Hoặc Hủy tác vụ an toàn"], font_size=20, line_gap=26)
    add_dot(c14, 232, 460, 10, double=True)
    c14.arrow([(98, 140), (144, 140)])
    c14.arrow([(434, 140), (490, 140)])
    c14.arrow([(796, 140), (852, 140)])
    c14.arrow([(1022, 182), (1022, 290)])
    c14.arrow([(852, 332), (790, 332)])
    c14.arrow([(450, 332), (390, 332)])
    c14.arrow([(232, 374), (232, 445)])
    save("uml-14-hoat-dong-nghien-cuu-web", c14)


def draw_sequence(
    c: SvgCanvas,
    participants: list[str],
    messages: list[tuple[int, int, str, bool]],
    *,
    top_y: int = 34,
    bottom_y: int = 720,
    font_size: int = 21,
) -> None:
    n = len(participants)
    margin = 130
    span = (c.width - 2 * margin) / max(1, n - 1)
    xs = [int(margin + i * span) for i in range(n)]
    bw = min(260, int(span * 0.86))
    for x, name in zip(xs, participants):
        c.box(x - bw // 2, top_y, bw, 58, [name], font_size=font_size - 1)
        c.add(f'<line x1="{x}" y1="{top_y + 58}" x2="{x}" y2="{bottom_y - 30}" stroke="#000000" stroke-width="1.8" stroke-dasharray="7 5"/>')
    step_y = (bottom_y - top_y - 120) // max(1, len(messages))
    for k, (src_i, dst_i, label, is_ret) in enumerate(messages):
        y = top_y + 102 + k * step_y
        sx, dx = xs[src_i], xs[dst_i]
        c.arrow([(sx, y), (dx, y)], dashed=is_ret)
        c.edge_label((sx + dx) / 2, y - 16, label, font_size=font_size - 1)


def build_uml_15_16_17() -> None:
    c15 = SvgCanvas(1560, 760)
    draw_sequence(
        c15,
        ["Trình duyệt", "Cổng FastAPI", "NeMo & Cache", "Truy hồi V3", "Supabase", "Định tuyến LLM"],
        [
            (0, 1, "1. Gửi câu hỏi pháp luật & ID phiên", False),
            (1, 2, "2. Kiểm duyệt đầu vào & tra Cache kiểm duyệt", False),
            (2, 1, "3. Cho phép tiếp tục / Trả lời từ Cache", True),
            (1, 3, "4. Tìm lai Dense + Sparse (RRF + DBSF)", False),
            (3, 4, "5. Đọc toàn Điều & đối chiếu SHA-256", False),
            (4, 3, "6. Trả đoạn Điều đã xác thực", True),
            (3, 1, "7. Ứng viên xếp hạng hiệu lực + Cứu VB", True),
            (1, 5, "8. Sinh câu trả lời từ 6 nhà cung cấp LLM", False),
            (5, 1, "9. Phát token từng phần & citation", True),
            (1, 0, "10. Kiểm tra Điều/Khoản, NeMo Output & NDJSON", True),
        ],
        font_size=21,
    )
    save("uml-15-tuan-tu-hoi-dap-ndjson", c15)

    c16 = SvgCanvas(1500, 680)
    draw_sequence(
        c16,
        ["Trình duyệt", "Cổng Tra cứu", "Chỉ mục Body Qdrant", "Supabase PG"],
        [
            (0, 1, "1. Yêu cầu tìm kiếm (số hiệu hoặc toàn văn)", False),
            (1, 2, "2. Khớp cụm từ trong toàn văn điều luật", False),
            (2, 1, "3. Danh sách document_id & đoạn nổi bật", True),
            (1, 3, "4. Truy vấn siêu dữ liệu & phân trang", False),
            (3, 1, "5. Danh mục văn bản khớp điều kiện lọc", True),
            (1, 0, "6. Hiển thị kết quả & nút Sao chép trích dẫn", True),
            (0, 1, "7. Chọn mở văn bản vào Trình đọc 3 cột", False),
            (1, 3, "8. Nạp mục lục Điều & lịch sử hiệu lực", False),
            (3, 0, "9. Hiển thị toàn văn + nút Ghim vào Hồ sơ", True),
        ],
        font_size=21,
    )
    save("uml-16-tuan-tu-tra-cuu-doc", c16)

    c17 = SvgCanvas(1640, 780)
    draw_sequence(
        c17,
        ["Trình duyệt", "Cổng Hồ sơ", "Quản lý Tác vụ", "Tavily .gov.vn", "Worker Tài liệu"],
        [
            (0, 1, "1. Yêu cầu lập kế hoạch và chạy nghiên cứu web", False),
            (1, 2, "2. Cấp mã tác vụ, khóa ngân sách 180s (5 truy vấn)", False),
            (2, 0, "3. Trả mã run_id để trình duyệt theo dõi định kỳ", True),
            (2, 3, "4. Tìm nguồn chính thức .gov.vn (loại trang tin/dự thảo)", False),
            (3, 2, "5. Danh sách tối đa 3 URL văn bản quy phạm chính thức", True),
            (2, 4, "6. Tải & tách PDF/HTML (tối đa 5 trang; 256 MiB / 15s)", False),
            (0, 1, "7. Người dùng bấm Hủy yêu cầu hoặc hỏi trạng thái", False),
            (1, 2, "8. Đặt cờ hủy an toàn hoặc đọc tiến độ hiện tại", False),
            (4, 2, "9. Trả đoạn trích có vị trí trang & URL gốc", True),
            (2, 0, "10. Lưu bằng chứng vào Hồ sơ & chốt Hoàn tất/Hủy", True),
        ],
        font_size=21,
    )
    save("uml-17-tuan-tu-nghien-cuu-web", c17)


def build_uml_18_19_20() -> None:
    c18 = SvgCanvas(1420, 560)
    add_dot(c18, 86, 170, 12)
    c18.box(150, 126, 256, 88, ["Khởi tạo / Sẵn sàng", "Chờ câu hỏi hợp lệ"], font_size=20, line_gap=28, rx=16)
    c18.box(482, 126, 294, 88, ["Đang phát luồng NDJSON", "Cập nhật thanh tiến trình"], font_size=20, line_gap=28, rx=16)
    c18.box(856, 126, 290, 88, ["Hoàn tất & Dẫn nguồn", "Cho mở Ngăn Bằng chứng"], font_size=20, line_gap=28, rx=16)
    c18.box(482, 350, 294, 88, ["Đã dừng bởi Người dùng", "Giữ nội dung đã nhận"], font_size=20, line_gap=28, rx=16)
    c18.box(856, 350, 290, 88, ["Giới hạn Quota / Lỗi mạng", "Cho phép Thử lại an toàn"], font_size=20, line_gap=28, rx=16)
    add_dot(c18, 1278, 170, 10, double=True)
    c18.arrow([(98, 170), (150, 170)])
    c18.arrow([(406, 170), (482, 170)], label="Gửi", font_size=18)
    c18.arrow([(776, 170), (856, 170)], label="Xong", font_size=18)
    c18.arrow([(1146, 170), (1263, 170)])
    c18.arrow([(629, 214), (629, 350)], label="Bấm Dừng", font_size=18)
    c18.arrow([(730, 214), (995, 350)], label="429 / 503", label_pos=(910, 270), font_size=18)
    c18.arrow([(482, 394), (278, 394), (278, 214)], label="Gửi tiếp", font_size=18)
    save("uml-18-trang-thai-phien-hoi-dap", c18)

    c19 = SvgCanvas(1420, 560)
    add_dot(c19, 82, 165, 12)
    c19.box(144, 122, 246, 86, ["Chờ thực thi (Queued)", "Kiểm tra quyền & hồ sơ"], font_size=20, line_gap=28, rx=16)
    c19.box(456, 122, 270, 86, ["Tìm nguồn .gov.vn", "Ngân sách pha 1 (60s)"], font_size=20, line_gap=28, rx=16)
    c19.box(792, 122, 282, 86, ["Đọc & Tách Subprocess", "Ngân sách pha 2 (105s)"], font_size=20, line_gap=28, rx=16)
    c19.box(1136, 122, 250, 86, ["Hoàn tất & Đã lưu", "Ghi vào Nguồn hồ sơ"], font_size=20, line_gap=28, rx=16)
    c19.box(456, 354, 286, 86, ["Đã hủy (Cancelled)", "Dọn tác vụ, giữ nhật ký"], font_size=20, line_gap=28, rx=16)
    c19.box(850, 354, 300, 86, ["Hết ngân sách / Lỗi nguồn", "Ghi trạng thái an toàn"], font_size=20, line_gap=28, rx=16)
    add_dot(c19, 1261, 397, 10, double=True)
    c19.arrow([(94, 165), (144, 165)])
    c19.arrow([(390, 165), (456, 165)], label="Bắt đầu", font_size=18)
    c19.arrow([(726, 165), (792, 165)], label="Có URL", font_size=18)
    c19.arrow([(1074, 165), (1136, 165)], label="Hợp lệ", font_size=18)
    c19.arrow([(1261, 208), (1261, 382)])
    c19.arrow([(590, 208), (590, 354)], label="Hủy", font_size=18)
    c19.arrow([(930, 208), (1000, 354)], label="Timeout", font_size=18)
    c19.arrow([(742, 397), (1246, 397)], end_marker="")
    save("uml-19-trang-thai-nghien-cuu-web", c19)

    c20 = SvgCanvas(1420, 560)
    add_dot(c20, 86, 160, 12)
    c20.box(150, 118, 258, 84, ["Chờ xác minh Email", "Khởi tạo token TTL"], font_size=20, line_gap=28, rx=16)
    c20.box(494, 118, 274, 84, ["Hoạt động (Active)", "Cấp auth_session & CSRF"], font_size=20, line_gap=28, rx=16)
    c20.box(854, 118, 276, 84, ["Thu hồi / Đăng xuất", "Xóa phiên còn hiệu lực"], font_size=20, line_gap=28, rx=16)
    c20.box(494, 350, 274, 84, ["Vô hiệu hóa (Disabled)", "Chặn đăng nhập ngay"], font_size=20, line_gap=28, rx=16)
    c20.box(854, 350, 286, 84, ["Đặt lại Mật khẩu", "Thu hồi phiên cũ, cấp mới"], font_size=20, line_gap=28, rx=16)
    add_dot(c20, 1278, 160, 10, double=True)
    c20.arrow([(98, 160), (150, 160)])
    c20.arrow([(408, 160), (494, 160)], label="Xác minh", font_size=18)
    c20.arrow([(768, 160), (854, 160)], label="Thu hồi", font_size=18)
    c20.arrow([(1130, 160), (1263, 160)])
    c20.arrow([(574, 202), (574, 350)], label="Admin tắt", font_size=18)
    c20.arrow([(684, 350), (684, 202)], label="Bật lại", font_size=18)
    c20.arrow([(768, 190), (894, 350)], label="Quên MK", font_size=18)
    c20.arrow([(996, 350), (996, 202)], label="Hoàn tất", font_size=18)
    save("uml-20-trang-thai-tai-khoan-phien", c20)


def build_uml_21_erd() -> None:
    # CLEAN 18-ENTITY MULTI-STORE ERD WITH NON-CROSSING CORRIDORS
    c = SvgCanvas(1640, 1080)

    c.group_frame(24, 56, 1044, 368, "Kho 1: Supabase PostgreSQL - Toàn văn & xuất bản nguyên tử (4 bảng public)", dashed=False)
    c.entity_box(42, 106, 294, "legal_documents", [
        ("PK", "document_id", "bigint"),
        ("", "document_number", "text"),
        ("", "title / legal_type", "text"),
        ("", "issuing_authority", "text"),
        ("", "content_sha256", "text"),
        ("", "dataset_revision", "text"),
    ], font_size=21)
    c.entity_box(370, 106, 336, "legal_body_passages", [
        ("PK", "batch, doc, off", "comp"),
        ("FK", "batch_id", "uuid"),
        ("FK", "document_id", "bigint"),
        ("", "section_id / title", "text"),
        ("", "content_sha256", "char64"),
        ("", "body", "1..2400"),
    ], font_size=21)
    c.entity_box(740, 106, 308, "legal_body_runs", [
        ("PK", "batch_id", "uuid"),
        ("", "expected_docs", "int>0"),
        ("", "expected_passages", "int>0"),
        ("", "source_sha256", "char64"),
        ("", "state", "ready"),
    ], font_size=21)
    c.entity_box(740, 286, 308, "legal_body_active", [
        ("PK", "singleton", "bool"),
        ("FK", "batch_id", "uuid"),
        ("", "published_at", "tz"),
    ], font_size=21)
    c.arrow([(336, 166), (370, 166)], start_marker="cf_one", end_marker="cf_many")
    c.arrow([(740, 166), (706, 166)], start_marker="cf_one", end_marker="cf_many")
    c.arrow([(894, 248), (894, 286)], start_marker="cf_one", end_marker="cf_zero_one")

    c.group_frame(1090, 56, 526, 368, "Kho 2: Qdrant Cloud (4 collection)", dashed=True)
    c.entity_box(1110, 106, 486, "vietlex-legal-rag-v3-vertex-1024", [
        ("IDX", "dense 1024d + sparse idf", "224.999"),
        ("", "year, doc_id, type, validity", "indexed"),
    ], font_size=21)
    c.entity_box(1110, 208, 486, "vietlex-legal-body-search-v1", [
        ("IDX", "payload body phrase text", "6.541"),
    ], font_size=21)
    c.entity_box(1110, 288, 236, "embedding-stage", [("IDX", "384d Cos", "2.049")], font_size=21)
    c.entity_box(1360, 288, 236, "rerank-stage", [("IDX", "ColBERT", "0")], font_size=21)
    # Route Parity arrow ABOVE Kho 1 & Kho 2 frames via top edge without crossing group title!
    c.arrow([(680, 56), (680, 26), (1353, 26), (1353, 56)], dashed=True, label="1:1:1 Parity (6.541 VB)", label_pos=(1016, 26), font_size=20)

    c.group_frame(24, 448, 1592, 608, "Kho 3: MongoDB Atlas Legal-RAG - Vận hành, tài khoản, hồ sơ & nhật ký (9 col. nghiệp vụ)", dashed=False)
    c.entity_box(76, 514, 330, "users", [
        ("PK", "_id", "Oid"),
        ("UK", "email", "uniq"),
        ("", "role / status", "text"),
    ], font_size=21)
    c.entity_box(444, 514, 360, "auth_sessions", [
        ("PK", "_id", "Oid"),
        ("UK", "token_hash", "uniq"),
        ("TTL", "expires_at", "ttl=0"),
    ], font_size=21)
    c.entity_box(842, 514, 366, "account_tokens", [
        ("PK", "_id", "Oid"),
        ("UK", "token_hash", "uniq"),
        ("TTL", "expires_at", "ttl=0"),
    ], font_size=21)
    c.entity_box(1246, 514, 344, "demo_usage", [
        ("PK", "_id", "Oid"),
        ("TTL", "expires_at", "ttl=0"),
    ], font_size=21)
    c.entity_box(76, 686, 468, "research_workspaces", [
        ("PK", "_id", "Oid"),
        ("IDX", "user_id / client_id, updated", "comp"),
        ("TTL", "expires_at (retention)", "ttl=0"),
    ], font_size=21)
    c.entity_box(580, 686, 480, "chat_sessions", [
        ("PK", "_id", "Oid"),
        ("IDX", "client_id, ts / ts -1", "comp"),
        ("TTL", "expires_at (retention)", "ttl=0"),
    ], font_size=21)
    c.entity_box(1096, 686, 494, "evaluation_logs", [
        ("PK", "_id", "Oid"),
        ("IDX", "session, eval_at, rating", "multi"),
        ("TTL", "expires_at (retention)", "ttl=0"),
    ], font_size=21)
    c.entity_box(76, 876, 720, "admin_audit_logs", [
        ("PK", "_id", "Oid"),
        ("IDX", "administrator_user_id, timestamp / timestamp -1", "audit"),
    ], font_size=21)
    c.entity_box(830, 876, 760, "raw_legal_documents", [
        ("PK", "_id", "Oid"),
        ("UK", "source_id (uniq sparse) / url (sparse)", "cache"),
    ], font_size=21)
    # Non-crossing orthogonal corridors inside Kho 3!
    c.arrow([(406, 560), (444, 560)], start_marker="cf_one", end_marker="cf_zero_many")
    c.arrow([(350, 618), (350, 650), (1025, 650), (1025, 618)], start_marker="cf_one", end_marker="cf_zero_many")
    c.arrow([(220, 618), (220, 686)], start_marker="cf_one", end_marker="cf_zero_many")
    c.arrow([(76, 560), (44, 560), (44, 920), (76, 920)], start_marker="cf_one", end_marker="cf_zero_many")
    c.arrow([(1060, 742), (1096, 742)], dashed=True)
    save("uml-21-erd-da-kho-vietlex", c)


if __name__ == "__main__":
    build_ch1_01()
    build_ch1_02()
    build_ch2_01()
    build_ch2_02()
    build_ch2_03()
    build_ch2_04()
    build_uml_01_02_03()
    build_uml_04_05_06()
    build_uml_07_08()
    build_uml_09_10_11()
    build_uml_12_13_14()
    build_uml_15_16_17()
    build_uml_18_19_20()
    build_uml_21_erd()
    print("Generated 27 Arch & UML SVGs in", OUT_DIR)
