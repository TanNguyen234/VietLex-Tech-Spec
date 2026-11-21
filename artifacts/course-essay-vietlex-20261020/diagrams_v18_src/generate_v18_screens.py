from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, r"D:\Download\WordAssistant\src")
from wordassistant.diagrams.bw import SvgCanvas


OUT_DIR = Path(__file__).resolve().parent


def save(name: str, canvas: SvgCanvas) -> None:
    (OUT_DIR / f"{name}.svg").write_text(canvas.to_svg(), encoding="utf-8")


def draw_text(
    c: SvgCanvas,
    x: float,
    y: float,
    text: str,
    *,
    size: int = 18,
    bold: bool = False,
    italic: bool = False,
    anchor: str = "start",
) -> None:
    sz = max(18, size)
    w = "bold" if bold else "normal"
    st = ' font-style="italic"' if italic else ""
    c.add(
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family="{c.font_family}" font-size="{sz}" font-weight="{w}"{st} '
        f'fill="#000000">{c.esc(text)}</text>'
    )


def draw_rect(c: SvgCanvas, x: int, y: int, w: int, h: int, *, sw: int = 2, dashed: bool = False, rx: int = 0) -> None:
    d = ' stroke-dasharray="6 4"' if dashed else ""
    r = f' rx="{rx}"' if rx else ""
    c.add(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
        f'stroke="#000000" stroke-width="{sw}"{d}{r} shape-rendering="crispEdges"/>'
    )


def draw_btn(c: SvgCanvas, x: int, y: int, w: int, h: int, label: str, *, primary: bool = False, size: int = 18) -> None:
    sz = max(18, size)
    draw_rect(c, x, y, w, h, sw=(3 if primary else 1.5), rx=6)
    draw_text(c, x + w / 2, y + h / 2 + sz * 0.34, label, size=sz, bold=primary, anchor="middle")


def draw_table(
    c: SvgCanvas,
    x: int,
    y: int,
    w: int,
    headers: list[str],
    rows: list[list[str]],
    *,
    row_h: int = 50,
    size: int = 18,
    col_weights: list[float] | None = None,
) -> int:
    sz = max(18, size)
    total_h = (len(rows) + 1) * row_h
    draw_rect(c, x, y, w, total_h, sw=2)
    weights = col_weights or [1.0] * len(headers)
    tot_w = sum(weights)
    col_xs = []
    cur = float(x)
    for wt in weights:
        col_xs.append(cur)
        cur += w * (wt / tot_w)
    for i, hd in enumerate(headers):
        cx = col_xs[i]
        if i > 0:
            c.add(f'<line x1="{cx:.1f}" y1="{y}" x2="{cx:.1f}" y2="{y + total_h}" stroke="#000000" stroke-width="1"/>')
        draw_text(c, cx + 10, y + row_h * 0.65, hd, size=sz, bold=True)
    c.add(f'<line x1="{x}" y1="{y + row_h}" x2="{x + w}" y2="{y + row_h}" stroke="#000000" stroke-width="2"/>')
    for r_idx, row in enumerate(rows):
        ry = y + (r_idx + 1) * row_h
        if r_idx > 0:
            c.add(f'<line x1="{x}" y1="{ry}" x2="{x + w}" y2="{ry}" stroke="#000000" stroke-width="1"/>')
        for i, val in enumerate(row):
            draw_text(c, col_xs[i] + 10, ry + row_h * 0.65, val, size=sz)
    return total_h


def shell(
    title: str,
    nav_items: list[str],
    active_nav: str,
    *,
    sidebar_title: str = "",
    sidebar_items: list[str] | None = None,
    width: int = 1440,
    height: int = 820,
) -> tuple[SvgCanvas, int, int, int, int]:
    c = SvgCanvas(width, height)
    draw_rect(c, 16, 16, width - 32, height - 32, sw=2)
    draw_rect(c, 16, 16, width - 32, 68, sw=2)
    draw_text(c, 36, 58, f"VietLex | {title}", size=19, bold=True)
    nx = 540
    for item in nav_items:
        bw = max(116, len(item) * 11 + 28)
        draw_btn(c, nx, 29, bw, 42, item, primary=(item == active_nav), size=18)
        nx += bw + 12

    bx = 32
    by = 104
    bw = width - 64
    bh = height - 136
    if sidebar_items:
        sw = 286
        draw_rect(c, 16, 84, sw, height - 100, sw=2)
        draw_text(c, 32, 122, sidebar_title, size=19, bold=True)
        for idx, it in enumerate(sidebar_items):
            iy = 142 + idx * 52
            if iy + 42 > height - 24:
                break
            is_act = it == active_nav or it.startswith("*")
            lbl = it.lstrip("* ")
            draw_rect(c, 32, iy, sw - 32, 42, sw=(3 if is_act else 1), dashed=(not is_act and idx > 0))
            draw_text(c, 44, iy + 27, lbl, size=18, bold=is_act)
        bx = 16 + sw + 22
        bw = width - bx - 32
    return c, bx, by, bw, bh


def build_public_screens() -> None:
    nav = ["Hỏi đáp", "Tìm văn bản", "Hiệu lực", "Eval Lab", "Hồ sơ", "Đăng nhập"]
    hist = ["* + Phiên mới", "Ô tìm theo tiêu đề", "Phiên 1: Thử việc", "Phiên 2: NĐ 168", "Phiên 3: Đặt cọc"]

    c, bx, by, bw, bh = shell("Trang chủ Hỏi đáp", nav, "Hỏi đáp", sidebar_title="Hội thoại", sidebar_items=hist)
    draw_rect(c, bx, by, bw, 56, sw=1, dashed=True)
    draw_text(c, bx + 20, by + 35, "Thanh trạng thái: Kho đám mây sẵn sàng (6.541 VB / Qdrant V3)", size=18)
    draw_text(c, bx + bw / 2, by + 135, "Từ câu hỏi đến hồ sơ có căn cứ.", size=26, bold=True, anchor="middle")
    draw_text(c, bx + bw / 2, by + 174, "Hỏi đáp pháp luật Việt Nam có trích dẫn Điều, Khoản và đối chiếu nguồn gốc", size=19, italic=True, anchor="middle")
    prompts = [
        "Thử việc & lương thử việc (BLLĐ 2019)",
        "Mức phạt nồng độ cồn (NĐ 168/2024)",
        "Đặt cọc thuê nhà (BLDS 2015)",
        "Phạt vi phạm hợp đồng thương mại",
    ]
    cw = (bw - 24) // 2
    for i, p in enumerate(prompts):
        px = bx + (i % 2) * (cw + 24)
        py = by + 216 + (i // 2) * 86
        draw_rect(c, px, py, cw, 68, sw=1.5, rx=6)
        draw_text(c, px + 18, py + 41, p, size=18)
    draw_rect(c, bx, by + 440, bw, 150, sw=2, rx=8)
    draw_text(c, bx + 20, by + 480, "Ô nhập câu hỏi pháp luật (VD: Thời gian thử việc tối đa là bao lâu?)", size=18, italic=True)
    draw_btn(c, bx + bw - 220, by + 530, 196, 44, "Gửi câu hỏi ->", primary=True, size=18)
    draw_btn(c, bx + 20, by + 530, 175, 44, "Chế độ sáng/tối", size=18)
    save("scr-01-trang-chu-hoi-dap", c)

    c, bx, by, bw, bh = shell("Kết quả & Ngăn Bằng chứng", nav, "Hỏi đáp", sidebar_title="Hội thoại", sidebar_items=hist)
    main_w = int(bw * 0.57)
    drw_x = bx + main_w + 20
    drw_w = bw - main_w - 20
    draw_rect(c, bx, by, main_w, 64, sw=1.5)
    draw_text(c, bx + 16, by + 39, "Câu hỏi người dùng (L01 / B02 / T03 / P01->F02 / O02)", size=18, bold=True)
    draw_rect(c, bx, by + 80, main_w, 78, sw=1, dashed=True)
    draw_text(c, bx + 16, by + 110, "Tiến trình luồng NDJSON:", size=18, bold=True)
    draw_text(c, bx + 16, by + 140, "NeMo -> Truy hồi V3 -> Mở rộng Điều -> Kiểm chứng", size=18)
    draw_rect(c, bx, by + 174, main_w, 332, sw=2)
    draw_text(c, bx + 16, by + 210, "Thẻ Câu trả lời Pháp lý & Cảnh báo Hiệu lực", size=19, bold=True)
    draw_text(c, bx + 16, by + 248, "- Kết luận theo quy định đang có hiệu lực", size=18)
    draw_text(c, bx + 16, by + 284, "- Căn cứ từng Điều, Khoản đã đối chiếu SHA-256", size=18)
    draw_text(c, bx + 16, by + 320, "- Từ chối trung thực khi điều luật không tồn tại", size=18)
    draw_btn(c, bx + 16, by + 365, 196, 44, "Mở bằng chứng [1]", primary=True, size=18)
    draw_btn(c, bx + 224, by + 365, 165, 44, "Lưu vào hồ sơ", size=18)
    draw_btn(c, bx + 402, by + 365, 150, 44, "Hữu ích / Tệ", size=18)
    draw_rect(c, bx, by + 522, main_w, 86, sw=1.5)
    draw_text(c, bx + 16, by + 560, "Ô nhập câu hỏi nối tiếp đa lượt...", size=18, italic=True)
    draw_btn(c, bx + main_w - 145, by + 540, 130, 44, "Dừng / Gửi", primary=True, size=18)

    draw_rect(c, drw_x, by, drw_w, 608, sw=2)
    draw_text(c, drw_x + 18, by + 38, "Ngăn Bằng chứng Pháp lý", size=19, bold=True)
    draw_btn(c, drw_x + drw_w - 58, by + 16, 40, 36, "x", size=18)
    draw_rect(c, drw_x + 18, by + 66, drw_w - 36, 152, sw=1.5)
    draw_text(c, drw_x + 30, by + 100, "Nguồn [1]: Số hiệu & Điều luật", size=18, bold=True)
    draw_text(c, drw_x + 30, by + 136, "Trạng thái hiệu lực & Năm", size=18)
    draw_text(c, drw_x + 30, by + 172, "Trích đoạn nguyên văn điều khoản", size=18)
    draw_rect(c, drw_x + 18, by + 238, drw_w - 36, 160, sw=1, dashed=True)
    draw_text(c, drw_x + 30, by + 276, "Nguồn [2..k] & Web .gov.vn", size=18, bold=True)
    draw_btn(c, drw_x + 18, by + 530, drw_w - 36, 46, "Mở toàn văn / Lưu hồ sơ", primary=True, size=18)
    save("scr-02-ket-qua-va-ngan-bang-chung", c)

    c, bx, by, bw, bh = shell("Tra cứu Siêu dữ liệu", nav, "Tìm văn bản")
    draw_text(c, bx, by + 26, "Tìm văn bản pháp luật (Chế độ Siêu dữ liệu)", size=22, bold=True)
    draw_rect(c, bx, by + 48, bw, 150, sw=2)
    draw_btn(c, bx + 20, by + 64, 210, 42, "Theo Siêu dữ liệu", primary=True)
    draw_btn(c, bx + 244, by + 64, 240, 42, "Theo Toàn văn Điều khoản")
    draw_rect(c, bx + 20, by + 122, 460, 48, sw=1.5)
    draw_text(c, bx + 32, by + 152, "Từ khóa / Số hiệu: 45/2019/QH14", size=18)
    draw_rect(c, bx + 496, by + 122, 230, 48, sw=1.5)
    draw_text(c, bx + 508, by + 152, "Loại VB: Bộ luật, Luật", size=18)
    draw_rect(c, bx + 742, by + 122, 220, 48, sw=1.5)
    draw_text(c, bx + 754, by + 152, "Cơ quan: Quốc hội", size=18)
    draw_rect(c, bx + 978, by + 122, 180, 48, sw=1.5)
    draw_text(c, bx + 990, by + 152, "Ngày hiệu lực", size=18)
    draw_btn(c, bx + bw - 170, by + 122, 150, 48, "Tìm / Áp dụng", primary=True)

    draw_table(
        c, bx, by + 224, bw,
        ["Số hiệu", "Tiêu đề văn bản quy phạm", "Cơ quan", "Thao tác trên kết quả"],
        [
            ["45/2019/QH14", "Bộ luật Lao động 2019 (220 Điều)", "Quốc hội", "Đọc toàn văn | Chép trích dẫn"],
            ["91/2015/QH13", "Bộ luật Dân sự 2015 (689 Điều)", "Quốc hội", "Đọc toàn văn | Xem hiệu lực"],
            ["41/2024/QH15", "Luật Bảo hiểm xã hội 2024", "Quốc hội", "Đọc toàn văn | Chép trích dẫn"],
        ],
        row_h=64,
        col_weights=[1.0, 2.2, 0.9, 1.7],
    )
    save("scr-03-tra-cuu-sieu-du-lieu", c)

    c, bx, by, bw, bh = shell("Tra cứu Toàn văn Điều khoản", nav, "Tìm văn bản")
    draw_text(c, bx, by + 26, "Tìm văn bản pháp luật (Chế độ Toàn văn Qdrant Body Search)", size=22, bold=True)
    draw_rect(c, bx, by + 48, bw, 126, sw=2)
    draw_btn(c, bx + 20, by + 64, 210, 42, "Theo Siêu dữ liệu")
    draw_btn(c, bx + 244, by + 64, 240, 42, "Theo Toàn văn Điều khoản", primary=True)
    draw_rect(c, bx + 20, by + 116, 980, 44, sw=1.5)
    draw_text(c, bx + 32, by + 144, "Cụm từ trong điều khoản (VD: thử việc / đơn phương chấm dứt)", size=18)
    draw_btn(c, bx + 1020, by + 116, 175, 44, "Tìm toàn văn", primary=True)
    for k in range(3):
        ry = by + 196 + k * 142
        draw_rect(c, bx, ry, bw, 124, sw=1.5)
        draw_text(c, bx + 20, ry + 34, f"Kết quả {k + 1}: Tiêu đề văn bản & Số hiệu | Mục Điều khớp cụm từ", size=19, bold=True)
        draw_text(c, bx + 20, ry + 70, "Đoạn trích nguyên văn khớp cụm từ từ chỉ mục Body Search V1...", size=18)
        draw_btn(c, bx + bw - 390, ry + 70, 180, 40, "Sao chép trích dẫn")
        draw_btn(c, bx + bw - 195, ry + 70, 175, 40, "Mở đúng Điều", primary=True)
    save("scr-04-tra-cuu-toan-van", c)

    c, bx, by, bw, bh = shell("Trình đọc Toàn văn 3 cột", nav, "Tìm văn bản")
    draw_rect(c, bx, by, bw, 58, sw=2)
    draw_text(c, bx + 20, by + 37, "Văn bản: Bộ luật Lao động 2019 (45/2019/QH14) | Nền tảng đọc 3 cột", size=19, bold=True)
    c1w, c2w, c3w = 280, 700, bw - 280 - 700 - 36
    draw_rect(c, bx, by + 78, c1w, 550, sw=1.5)
    draw_text(c, bx + 16, by + 112, "Trong văn bản (262 mục)", size=18, bold=True)
    draw_rect(c, bx + 16, by + 128, c1w - 32, 42, sw=1)
    draw_text(c, bx + 26, by + 155, "Lọc Điều, Chương, Mục...", size=18, italic=True)
    for idx, toc in enumerate(["Chương I: Quy định chung", "Điều 1-24: HĐ lao động", "* Điều 25: Thử việc", "Điều 26: Lương thử việc", "Điều 27: Kết thúc thử việc"]):
        draw_rect(c, bx + 16, by + 188 + idx * 54, c1w - 32, 44, sw=(2 if toc.startswith("*") else 1))
        draw_text(c, bx + 24, by + 216 + idx * 54, toc.lstrip("* "), size=18, bold=toc.startswith("*"))
    c2x = bx + c1w + 18
    draw_rect(c, c2x, by + 78, c2w, 550, sw=2)
    draw_text(c, c2x + 22, by + 116, "Điều 25. Thời gian thử việc", size=20, bold=True)
    draw_text(c, c2x + 22, by + 158, "1. Không quá 180 ngày với người quản lý doanh nghiệp...", size=18)
    draw_text(c, c2x + 22, by + 198, "2. Không quá 60 ngày với công việc cần trình độ", size=18)
    draw_text(c, c2x + 22, by + 234, "   chuyên môn, kỹ thuật từ cao đẳng trở lên...", size=18)
    draw_text(c, c2x + 22, by + 274, "3. Không quá 30 ngày với trình độ trung cấp...", size=18)
    draw_text(c, c2x + 22, by + 314, "4. Không quá 06 ngày làm việc với công việc khác.", size=18)
    c3x = c2x + c2w + 18
    draw_rect(c, c3x, by + 78, c3w, 550, sw=1.5)
    draw_text(c, c3x + 16, by + 112, "Làm việc với văn bản", size=18, bold=True)
    for k, b_lbl in enumerate(["Đối chiếu hiệu lực", "Sao chép dẫn chiếu", "Sao chép liên kết", "Ghim vào hồ sơ"]):
        draw_btn(c, c3x + 16, by + 138 + k * 64, c3w - 32, 48, b_lbl, primary=(k in (0, 3)))
    draw_rect(c, c3x + 16, by + 408, c3w - 32, 196, sw=1, dashed=True)
    draw_text(c, c3x + 26, by + 442, "Sự kiện hiệu lực công bố", size=18, bold=True)
    draw_text(c, c3x + 26, by + 482, "Hiệu lực: 01/01/2021", size=18)
    save("scr-05-trinh-doc-van-ban-ba-cot", c)

    c, bx, by, bw, bh = shell("Tra cứu Sự kiện Hiệu lực", nav, "Hiệu lực")
    draw_text(c, bx, by + 26, "Tra cứu sự kiện hiệu lực theo Số hiệu và Ngày", size=22, bold=True)
    draw_rect(c, bx, by + 48, bw, 96, sw=2)
    draw_rect(c, bx + 20, by + 70, 500, 48, sw=1.5)
    draw_text(c, bx + 32, by + 100, "Số hiệu văn bản: 45/2019/QH14", size=18)
    draw_rect(c, bx + 540, by + 70, 320, 48, sw=1.5)
    draw_text(c, bx + 552, by + 100, "Mốc ngày: 2026-11-19", size=18)
    draw_btn(c, bx + 884, by + 70, 180, 48, "Đối chiếu", primary=True)
    draw_rect(c, bx, by + 170, bw, 136, sw=2)
    draw_text(c, bx + 24, by + 208, "Nhãn Trạng thái Hiệu lực: Đang có hiệu lực (hoặc Chưa xác định trên Registry)", size=19, bold=True)
    draw_text(c, bx + 24, by + 248, "Nguồn Sổ đăng ký hiệu lực dùng chung đã được Quản trị viên phê duyệt công bố.", size=18)
    draw_table(
        c, bx, by + 332, bw,
        ["Ngày hiệu lực", "Loại sự kiện", "Văn bản tác động", "Trạng thái ghi nhận"],
        [
            ["01/01/2021", "Bắt đầu hiệu lực", "Bộ luật Lao động 45/2019/QH14", "Đã công bố trên Registry"],
            ["Mốc sửa đổi", "Sửa đổi / Thay thế", "Văn bản liên quan theo chuỗi", "Gắn nhãn khi đủ căn cứ"],
        ],
        row_h=64,
        col_weights=[0.9, 1.0, 1.7, 1.4],
    )
    save("scr-06-tra-cuu-hieu-luc", c)

    c, bx, by, bw, bh = shell("Phòng Công bố Evaluation Lab", nav, "Eval Lab")
    draw_text(c, bx, by + 26, "Chất lượng được kiểm chứng như thế nào?", size=22, bold=True)
    draw_rect(c, bx, by + 50, bw, 108, sw=2)
    draw_text(c, bx + 20, by + 84, "Tóm tắt đợt chạy: Điều kiện gate | Trạng thái từng lượt | Chỉ số tự động", size=18, bold=True)
    draw_text(c, bx + 20, by + 124, "Golden-50 P50: 8,96s | Ragas Accuracy: 0,8900 | Context Recall: 0,9333 | Faithfulness: 0,7115", size=18)
    draw_table(
        c, bx, by + 180, bw,
        ["Chỉ số đánh giá", "Trung bình", "Số câu", "Cách tổng hợp & Ghi chú"],
        [
            ["Document Recall@24 / @3", "1,0000 / 0,9250", "50 / 50", "Tính trên 53 tài liệu vàng"],
            ["Ragas faithfulness / accuracy", "0,7115 / 0,8900", "50 / 50", "LLM-Judge không ghi vào DB"],
            ["Ragas ctx_precision / recall", "0,8486 / 0,9333", "49 & 50", "Bỏ qua 1 ca lỗi 429 minh bạch"],
            ["Độ trễ trung vị P50 / P95", "8,96s / 44,82s", "50 / 50", "Nút 'Mở câu hỏi' xem chi tiết"],
        ],
        row_h=64,
        col_weights=[1.7, 1.0, 0.6, 1.7],
    )
    save("scr-07-phong-danh-gia-chat-luong", c)

    c, bx, by, bw, bh = shell("Thông tin Pháp lý Dịch vụ", nav, "Tìm văn bản")
    hw = (bw - 24) // 2
    draw_rect(c, bx, by, hw, 590, sw=2)
    draw_text(c, bx + 24, by + 42, "1. Trang Quyền riêng tư", size=20, bold=True)
    for i, ln in enumerate([
        "- Phạm vi lưu dữ liệu: phiên hỏi đáp, hồ sơ,",
        "  tài liệu cá nhân và nhật ký kỹ thuật.",
        "- Cô lập truy cập theo (client_id, user_id).",
        "- Quyền tự quản lý: thu hồi phiên đăng nhập,",
        "  xóa hội thoại, hồ sơ hoặc xóa tài khoản.",
        "- Điều hướng trở về Trang chủ & Cài đặt.",
    ]):
        draw_text(c, bx + 24, by + 98 + i * 46, ln, size=18)
    draw_rect(c, bx + hw + 24, by, hw, 590, sw=2)
    draw_text(c, bx + hw + 48, by + 42, "2. Trang Điều khoản sử dụng", size=20, bold=True)
    for i, ln in enumerate([
        "- VietLex hỗ trợ tra cứu pháp luật có dẫn nguồn,",
        "  không thay thế tư vấn của luật sư.",
        "- Người dùng tự chịu trách nhiệm đối chiếu bản",
        "  gốc trên ngăn bằng chứng hoặc cổng .gov.vn.",
        "- Giới hạn sử dụng công bằng: kiểm soát quota",
        "  theo phiên khách/user và ngân sách tác vụ web.",
    ]):
        draw_text(c, bx + hw + 48, by + 98 + i * 46, ln, size=18)
    save("scr-08-thong-tin-phap-ly-dich-vu", c)


def build_workspace_screens() -> None:
    nav = ["Hỏi đáp", "Tìm văn bản", "Hiệu lực", "Eval Lab", "Hồ sơ", "Cài đặt"]

    c, bx, by, bw, bh = shell("Đăng nhập & Quota Demo", nav, "Cài đặt")
    lw = int(bw * 0.54)
    draw_rect(c, bx, by, lw, 560, sw=2)
    draw_text(c, bx + 28, by + 44, "Đăng nhập hệ thống VietLex", size=22, bold=True)
    draw_text(c, bx + 28, by + 82, "Nghiên cứu có chiều sâu. Nguồn dẫn rõ ràng.", size=18, italic=True)
    draw_rect(c, bx + 28, by + 116, lw - 56, 54, sw=1.5)
    draw_text(c, bx + 42, by + 150, "Email tài khoản:", size=18)
    draw_rect(c, bx + 28, by + 190, lw - 56, 54, sw=1.5)
    draw_text(c, bx + 42, by + 224, "Mật khẩu:", size=18)
    draw_rect(c, bx + 28, by + 264, lw - 56, 44, sw=1, dashed=True)
    draw_text(c, bx + 42, by + 292, "Mã bảo vệ CSRF & Trạng thái xác minh Email", size=18)
    draw_btn(c, bx + 28, by + 336, lw - 56, 52, "Đăng nhập", primary=True, size=19)
    draw_btn(c, bx + 28, by + 412, (lw - 72) // 2, 46, "Đăng ký tài khoản mới")
    draw_btn(c, bx + 44 + (lw - 72) // 2, by + 412, (lw - 72) // 2, 46, "Quên mật khẩu?")

    rx = bx + lw + 24
    rw = bw - lw - 24
    draw_rect(c, rx, by, rw, 560, sw=1.5, dashed=True)
    draw_text(c, rx + 24, by + 44, "Thẻ Quota demo hôm nay", size=20, bold=True)
    for i, ln in enumerate([
        "- Số lượt hỏi đáp còn lại theo phiên",
        "- Trạng thái giới hạn 429 & bảo vệ API",
        "- Quyền lợi khi đăng nhập User:",
        "  + Lưu lâu dài Hồ sơ nghiên cứu",
        "  + Tải DOCX/PDF cá nhân để rà soát",
        "  + Chạy công cụ nghiên cứu web .gov.vn",
    ]):
        draw_text(c, rx + 24, by + 98 + i * 48, ln, size=18)
    save("scr-09-dang-nhap-tai-khoan", c)

    c, bx, by, bw, bh = shell("Đăng ký & Khôi phục Mật khẩu", nav, "Hồ sơ")
    hw = (bw - 24) // 2
    draw_rect(c, bx, by, hw, 580, sw=2)
    draw_text(c, bx + 24, by + 42, "1. Biểu mẫu Đăng ký & Xác minh Email", size=20, bold=True)
    draw_rect(c, bx + 24, by + 76, hw - 48, 52, sw=1.5); draw_text(c, bx + 36, by + 108, "Email đăng ký (unique index)", size=18)
    draw_rect(c, bx + 24, by + 144, hw - 48, 52, sw=1.5); draw_text(c, bx + 36, by + 176, "Mật khẩu & Xác nhận mật khẩu", size=18)
    draw_btn(c, bx + 24, by + 220, hw - 48, 48, "Tạo tài khoản", primary=True)
    draw_rect(c, bx + 24, by + 296, hw - 48, 128, sw=1, dashed=True)
    draw_text(c, bx + 36, by + 330, "Luồng Xác minh Email (Token):", size=18, bold=True)
    draw_text(c, bx + 36, by + 364, "Nhập mã / nhấn Xác nhận email", size=18)
    draw_text(c, bx + 36, by + 398, "(QA tắt gửi thư thật qua cờ môi trường)", size=18)
    draw_btn(c, bx + 24, by + 448, hw - 48, 46, "Xác nhận email")

    draw_rect(c, bx + hw + 24, by, hw, 580, sw=2)
    draw_text(c, bx + hw + 48, by + 42, "2. Khôi phục & Đặt lại Mật khẩu", size=20, bold=True)
    draw_rect(c, bx + hw + 48, by + 76, hw - 48, 52, sw=1.5); draw_text(c, bx + hw + 60, by + 108, "Email cần khôi phục mật khẩu", size=18)
    draw_btn(c, bx + hw + 48, by + 150, hw - 48, 48, "Gửi hướng dẫn khôi phục", primary=True)
    draw_rect(c, bx + hw + 48, by + 228, hw - 48, 140, sw=1, dashed=True)
    draw_text(c, bx + hw + 60, by + 264, "Đặt lại Mật khẩu (token TTL):", size=18, bold=True)
    draw_text(c, bx + hw + 60, by + 298, "- Nhập mật khẩu mới & xác nhận", size=18)
    draw_text(c, bx + hw + 60, by + 334, "- Tự động thu hồi toàn bộ phiên cũ", size=18)
    draw_btn(c, bx + hw + 48, by + 392, hw - 48, 46, "Cập nhật mật khẩu", primary=True)
    save("scr-10-dang-ky-va-khoi-phuc", c)

    c, bx, by, bw, bh = shell("Danh sách Hồ sơ Nghiên cứu", nav, "Hồ sơ")
    draw_text(c, bx, by + 28, "Hồ sơ nghiên cứu pháp lý (cô lập theo user_id / client_id)", size=22, bold=True)
    lw = 460
    draw_rect(c, bx, by + 56, lw, 520, sw=2)
    draw_text(c, bx + 20, by + 94, "Tạo hồ sơ nghiên cứu mới", size=19, bold=True)
    draw_rect(c, bx + 20, by + 116, lw - 40, 52, sw=1.5); draw_text(c, bx + 32, by + 148, "Tên hồ sơ (VD: Thử việc & HĐLĐ)", size=18)
    draw_rect(c, bx + 20, by + 188, lw - 40, 120, sw=1.5); draw_text(c, bx + 32, by + 224, "Mục tiêu, phạm vi hoặc giả định", size=18)
    draw_btn(c, bx + 20, by + 332, lw - 40, 50, "Tạo hồ sơ", primary=True)

    rx = bx + lw + 24
    rw = bw - lw - 24
    draw_rect(c, rx, by + 56, rw, 520, sw=1.5)
    draw_text(c, rx + 20, by + 94, "Danh sách hồ sơ đang nghiên cứu", size=19, bold=True)
    for k in range(3):
        cy = by + 118 + k * 140
        draw_rect(c, rx + 20, cy, rw - 40, 120, sw=1.5)
        draw_text(c, rx + 36, cy + 36, f"Hồ sơ #{k + 1}: Tiêu đề & Thời điểm cập nhật", size=18, bold=True)
        draw_text(c, rx + 36, cy + 72, "Số bằng chứng | Tài liệu | Báo cáo", size=18)
        draw_btn(c, rx + rw - 210, cy + 68, 150, 38, "Mở chi tiết ->", primary=True)
    save("scr-11-danh-sach-ho-so", c)

    ws_side = ["* Tổng quan 4 bước", "Nguồn đã mở & Web", "Tài liệu của tôi", "Bảng bằng chứng", "Kiểm chứng & Timeline", "So sánh Redline", "Báo cáo bàn giao"]
    c, bx, by, bw, bh = shell("Chi tiết Hồ sơ & 4 bước", nav, "Hồ sơ", sidebar_title="Trong hồ sơ", sidebar_items=ws_side)
    draw_rect(c, bx, by, bw, 76, sw=2)
    draw_text(c, bx + 20, by + 44, "Hồ sơ: QA Thử việc & chấm dứt HĐLĐ", size=19, bold=True)
    draw_btn(c, bx + bw - 260, by + 18, 110, 40, "Lưu", primary=True)
    draw_btn(c, bx + bw - 135, by + 18, 115, 40, "Xóa hồ sơ")
    draw_text(c, bx, by + 114, "Quy trình nghiên cứu 4 bước: Từ câu hỏi đến bản ghi nhớ có căn cứ", size=18, bold=True)
    steps = [
        ("1. Thu thập căn cứ", "Ghim kết quả hỏi,", "VB hoặc web .gov"),
        ("2. Đối chiếu nguồn", "Kiểm khẳng định,", "lập timeline luật"),
        ("3. Rà soát tài liệu", "Tách Điều DOCX,", "Finding Board"),
        ("4. Hoàn tất báo cáo", "So sánh Redline,", "xuất DOCX NĐ 30"),
    ]
    sw = (bw - 54) // 4
    for i, (t, l1, l2) in enumerate(steps):
        sx = bx + i * (sw + 18)
        draw_rect(c, sx, by + 136, sw, 146, sw=1.5)
        draw_text(c, sx + 14, by + 170, t, size=18, bold=True)
        draw_text(c, sx + 14, by + 208, l1, size=18)
        draw_text(c, sx + 14, by + 240, l2, size=18)
    draw_rect(c, bx, by + 310, bw, 270, sw=2)
    draw_text(c, bx + 20, by + 346, "Khối điều khiển Phân tích Nguồn đã lưu & Phát hiện Rà soát", size=19, bold=True)
    draw_text(c, bx + 20, by + 388, "- Bộ lọc Model AI & Nút lập kế hoạch rà soát (đã sửa rớt dòng BF-06)", size=18)
    draw_text(c, bx + 20, by + 428, "- Tóm tắt các khẳng định chưa đủ căn cứ / cần kiểm chứng lại", size=18)
    draw_btn(c, bx + 20, by + 498, 280, 48, "Rà soát điều khoản đã chọn", primary=True)
    save("scr-12-chi-tiet-ho-so-va-tien-do", c)

    c, bx, by, bw, bh = shell("Tài liệu & Bằng chứng", nav, "Hồ sơ", sidebar_title="Trong hồ sơ", sidebar_items=["Tổng quan 4 bước", "* Tài liệu của tôi", "* Bảng bằng chứng"])
    hw = (bw - 24) // 2
    draw_rect(c, bx, by, hw, 590, sw=2)
    draw_text(c, bx + 20, by + 38, "1. Tài liệu cá nhân (Tách điều khoản)", size=18, bold=True)
    draw_rect(c, bx + 20, by + 64, hw - 40, 120, sw=1, dashed=True)
    draw_text(c, bx + 32, by + 102, "Tải DOCX/PDF (Tối đa 20 MB / 200 trang)", size=18, bold=True)
    draw_text(c, bx + 32, by + 138, "Worker cô lập: 256 MiB RAM, tối đa 15 giây", size=18)
    draw_btn(c, bx + 20, by + 200, hw - 40, 44, "Tải lên và tách điều khoản", primary=True)
    draw_rect(c, bx + 20, by + 268, hw - 40, 290, sw=1.5)
    draw_text(c, bx + 32, by + 302, "Danh sách điều khoản & bảng đã bóc tách", size=18, bold=True)
    draw_text(c, bx + 32, by + 344, "[ ] Điều 1: Phạm vi và đối tượng hợp đồng...", size=18)
    draw_text(c, bx + 32, by + 384, "[x] Điều 5: Thử việc & mức lương 85%...", size=18)
    draw_btn(c, bx + 32, by + 488, 220, 42, "Lập kế hoạch rà soát", primary=True)
    draw_btn(c, bx + 266, by + 488, 160, 42, "Xóa tài liệu")

    rx = bx + hw + 24
    draw_rect(c, rx, by, hw, 590, sw=2)
    draw_text(c, rx + 20, by + 38, "2. Bảng Bằng chứng Đã ghim", size=18, bold=True)
    draw_rect(c, rx + 20, by + 64, hw - 40, 48, sw=1.5)
    draw_text(c, rx + 32, by + 94, "Tìm trong hồ sơ (tiêu đề, điều khoản...)", size=18, italic=True)
    for k in range(3):
        ey = by + 130 + k * 116
        draw_rect(c, rx + 20, ey, hw - 40, 102, sw=1.5)
        draw_text(c, rx + 32, ey + 34, f"Bằng chứng #{k + 1}: Số hiệu & Điều/Khoản", size=18, bold=True)
        draw_text(c, rx + 32, ey + 72, "Ghi chú đối chiếu OCR / điểm cần kiểm", size=18)
    draw_btn(c, rx + 20, by + 500, 175, 44, "Lưu đối chiếu", primary=True)
    draw_btn(c, rx + 206, by + 500, 125, 44, "Bỏ ghim")
    draw_btn(c, rx + 342, by + 500, 145, 44, "Bỏ chọn hết")
    save("scr-13-tai-lieu-ca-nhan-va-bang-chung", c)

    c, bx, by, bw, bh = shell("Công cụ Nghiên cứu & Nguồn", nav, "Hồ sơ", sidebar_title="Trong hồ sơ", sidebar_items=["Tổng quan 4 bước", "* Nguồn đã mở & Web", "* Kiểm chứng & Timeline"])
    draw_rect(c, bx, by, bw, 226, sw=2)
    draw_text(c, bx + 20, by + 36, "Tra cứu nguồn chính thức (.gov.vn - 180s / 5 truy vấn / 3 URL)", size=19, bold=True)
    draw_rect(c, bx + 20, by + 58, bw - 40, 80, sw=1.5)
    draw_text(c, bx + 32, by + 94, "Câu hỏi nghiên cứu hoặc danh sách tối đa 3 URL HTTPS chính thức...", size=18, italic=True)
    draw_btn(c, bx + 20, by + 158, 250, 44, "Tạo kế hoạch tìm nguồn")
    draw_btn(c, bx + 290, by + 158, 260, 44, "Tra cứu và đọc nguồn", primary=True)
    draw_btn(c, bx + 570, by + 158, 170, 44, "Hủy yêu cầu")

    draw_rect(c, bx, by + 248, bw, 342, sw=2)
    draw_text(c, bx + 20, by + 286, "Các công cụ Đối chiếu và Kiểm chứng (trên nguồn đã lưu)", size=19, bold=True)
    tools = [
        ("Kiểm chứng Khẳng định", "Tối đa 10 khẳng định,", "gắn trích dẫn Trang/Điều"),
        ("Dựng Timeline Hiệu lực", "Chuỗi ban hành, sửa đổi,", "thay thế theo mốc ngày"),
        ("Phân tích Bản đọc này", "Trả lời trên nguồn đã lưu", "(guard thiếu bằng chứng)"),
        ("Ghi nhận & So sánh Model", "Ghi sự kiện đối chiếu và", "so sánh hai model AI"),
    ]
    tw = (bw - 64) // 2
    for i, (tt, l1, l2) in enumerate(tools):
        tx = bx + 20 + (i % 2) * (tw + 24)
        ty = by + 314 + (i // 2) * 130
        draw_rect(c, tx, ty, tw, 112, sw=1.5)
        draw_text(c, tx + 16, ty + 34, tt, size=18, bold=True)
        draw_text(c, tx + 16, ty + 68, l1, size=18)
        draw_text(c, tx + 16, ty + 96, l2, size=18)
    save("scr-14-cong-cu-nghien-cuu-va-doi-chieu", c)

    c, bx, by, bw, bh = shell("Soạn Báo cáo & Redline", nav, "Hồ sơ", sidebar_title="Trong hồ sơ", sidebar_items=["Tổng quan 4 bước", "* So sánh Redline", "* Báo cáo bàn giao"])
    hw = (bw - 24) // 2
    draw_rect(c, bx, by, hw, 590, sw=2)
    draw_text(c, bx + 20, by + 38, "1. Phát hiện rà soát & So sánh Redline", size=18, bold=True)
    draw_rect(c, bx + 20, by + 62, hw - 40, 210, sw=1.5)
    draw_text(c, bx + 32, by + 98, "Bảng Phát hiện Rà soát (Finding Board):", size=18, bold=True)
    draw_text(c, bx + 32, by + 136, "- Mức độ | Điều khoản xung đột", size=18)
    draw_text(c, bx + 32, by + 172, "- Dẫn chiếu nguồn & Đề xuất sửa", size=18)
    draw_btn(c, bx + 32, by + 208, 175, 40, "Lưu quyết định", primary=True)
    draw_rect(c, bx + 20, by + 292, hw - 40, 270, sw=1, dashed=True)
    draw_text(c, bx + 32, by + 328, "So sánh Redline Hai Phiên bản:", size=18, bold=True)
    draw_text(c, bx + 32, by + 368, "- Trần 100 điều / 250.000 ký tự", size=18)
    draw_text(c, bx + 32, by + 406, "- Đánh dấu đoạn xóa & đoạn chèn mới", size=18)
    draw_btn(c, bx + 32, by + 494, 240, 42, "So sánh hai phiên bản")

    rx = bx + hw + 24
    draw_rect(c, rx, by, hw, 590, sw=2)
    draw_text(c, rx + 20, by + 38, "2. Hoàn thiện bàn giao (Nghị định 30)", size=18, bold=True)
    draw_rect(c, rx + 20, by + 62, hw - 40, 290, sw=1.5)
    draw_text(c, rx + 32, by + 98, "Trình biên tập bản ghi nhớ pháp lý:", size=18, bold=True)
    draw_text(c, rx + 32, by + 138, "- Tự động nhúng danh mục nguồn lưu", size=18)
    draw_text(c, rx + 32, by + 176, "- Định dạng chuẩn A4 NĐ 30/2020", size=18)
    draw_rect(c, rx + 20, by + 372, hw - 40, 110, sw=1.5)
    draw_text(c, rx + 32, by + 412, "Nguồn đã lưu (1..n) & mã SHA-256", size=18, bold=True)
    draw_btn(c, rx + 20, by + 506, 205, 48, "Lưu phiên bản mới", primary=True)
    draw_btn(c, rx + 236, by + 506, 230, 48, "In / Xuất DOCX & PDF")
    save("scr-15-trinh-soan-bao-cao-va-phat-hien", c)

    c, bx, by, bw, bh = shell("Cài đặt Tài khoản & Phiên", nav, "Cài đặt")
    draw_rect(c, bx, by, bw, 130, sw=2)
    draw_text(c, bx + 24, by + 42, "1. Cài đặt tài khoản (Email, Vai trò, Xác minh)", size=19, bold=True)
    draw_text(c, bx + 24, by + 84, "Nút 'Đăng xuất' gom gọn trong khu vực cài đặt (khắc phục BF-06)", size=18)
    draw_btn(c, bx + bw - 210, by + 42, 180, 48, "Đăng xuất", primary=True)

    draw_rect(c, bx, by + 154, bw, 224, sw=2)
    draw_text(c, bx + 24, by + 194, "2. Phiên đăng nhập (auth_sessions)", size=19, bold=True)
    draw_table(
        c, bx + 24, by + 214, bw - 48,
        ["Thiết bị / Tác nhân", "Thời điểm", "Hạn TTL", "Thao tác"],
        [["Chrome Windows", "2026-11-19 UTC", "Hợp lệ", "Thu hồi phiên"]],
        row_h=48,
        col_weights=[1.5, 1.1, 0.8, 1.0],
    )
    draw_btn(c, bx + 24, by + 324, 260, 40, "Thu hồi các phiên khác")

    draw_rect(c, bx, by + 398, bw, 180, sw=2)
    draw_text(c, bx + 24, by + 438, "3. Quản lý dữ liệu cá nhân (Xóa có xác nhận)", size=19, bold=True)
    draw_btn(c, bx + 24, by + 478, 370, 50, "Xóa hội thoại và hồ sơ nghiên cứu")
    draw_btn(c, bx + 414, by + 478, 350, 50, "Xóa tài khoản và toàn bộ dữ liệu", primary=True)
    save("scr-16-cai-dat-tai-khoan-va-phien", c)


def build_admin_screens() -> None:
    admin_nav = ["Trang chủ", "Eval Lab", "Quản trị"]
    side = [
        "* Tổng quan",
        "Nhà cung cấp AI",
        "Nhật ký requests",
        "Kiểm toán",
        "Tài khoản",
        "Sổ hiệu lực",
        "Corpus Queue",
        "Feedback",
        "Chất lượng",
        "Usage",
        "Hệ thống",
    ]

    c, bx, by, bw, bh = shell("Tổng quan Vận hành", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side)
    draw_text(c, bx, by + 28, "Tổng quan vận hành & Theo dõi sức khỏe hệ thống", size=22, bold=True)
    kpis = [("Tổng Requests", "321 bản ghi"), ("Lưu lượng LLM", "6 nhà cung cấp"), ("Admission", "Theo dõi 429/401"), ("Kho Văn bản", "6.541 VB / Green")]
    kw = (bw - 54) // 4
    for i, (kt, kv) in enumerate(kpis):
        kx = bx + i * (kw + 18)
        draw_rect(c, kx, by + 56, kw, 112, sw=2)
        draw_text(c, kx + 16, by + 94, kt, size=18, bold=True)
        draw_text(c, kx + 16, by + 136, kv, size=18)
    draw_rect(c, bx, by + 190, bw, 108, sw=1, dashed=True)
    draw_text(c, bx + 20, by + 234, "Biểu đồ Lưu lượng requests theo thời gian & Mục Cần theo dõi", size=19, bold=True)
    draw_table(
        c, bx, by + 322, bw,
        ["Yêu cầu gần đây", "Trạng thái", "Model", "Token", "UTC"],
        [
            ["Thời gian thử việc...", "ok (200)", "gemini-2.5-flash", "2.480", "2026-11-19"],
            ["Mức lương tối thiểu...", "ok (200)", "gemini-3.5-flash", "3.120", "2026-11-19"],
        ],
        row_h=62,
        col_weights=[1.6, 0.8, 1.3, 0.7, 0.9],
    )
    save("scr-17-quan-tri-tong-quan", c)

    side18 = [s.lstrip("* ") for s in side]; side18[1] = "* Nhà cung cấp AI"
    c, bx, by, bw, bh = shell("6 Nhà cung cấp LLM", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side18)
    draw_text(c, bx, by + 28, "Cấu hình và Kiểm tra sức khỏe 6 Nhà cung cấp AI", size=22, bold=True)
    provs = [
        ("Google Vertex AI", "gemini-3.5-flash | embedding-2", "Bật (Primary)"),
        ("Google Gemini API", "gemini-2.5-flash / flash-lite", "Bật (Fallback)"),
        ("Groq Cloud", "qwen/qwen3.8-27b | gpt-oss-20b", "Bật (Fast LLM)"),
        ("OpenRouter", "meta-llama/llama-3.3-70b", "Bật (Fallback)"),
        ("NVIDIA NIM", "meta/llama-3.3-70b-instruct", "Dự phòng"),
        ("OmniGate", "Cổng định tuyến hợp nhất", "Tùy cấu hình"),
    ]
    pw = (bw - 24) // 2
    for i, (pn, pm, ps) in enumerate(provs):
        px = bx + (i % 2) * (pw + 24)
        py = by + 64 + (i // 2) * 168
        draw_rect(c, px, py, pw, 146, sw=2)
        draw_text(c, px + 18, py + 38, f"{pn} [{ps}]", size=18, bold=True)
        draw_text(c, px + 18, py + 74, f"Model: {pm}", size=18)
        draw_btn(c, px + 18, py + 94, 175, 38, "Kiểm tra kết nối", primary=(i < 2))
        draw_btn(c, px + 210, py + 94, 165, 38, "Đổi ưu tiên")
    save("scr-18-quan-tri-nha-cung-cap-ai", c)

    side19 = [s.lstrip("* ") for s in side]; side19[2] = "* Nhật ký requests"
    c, bx, by, bw, bh = shell("Nhật ký & Chi tiết Yêu cầu", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side19)
    draw_rect(c, bx, by, bw, 84, sw=2)
    draw_text(c, bx + 20, by + 34, "Tìm và lọc requests: Trạng thái (ok, technical_error...) | Model | Trace", size=18, bold=True)
    draw_btn(c, bx + bw - 140, by + 22, 120, 42, "Áp dụng", primary=True)
    draw_table(
        c, bx, by + 102, bw,
        ["UTC / Trace", "Yêu cầu cụ thể", "Status", "Provider", "Token / Trễ"],
        [["11-19 #tr01", "Lương tối thiểu vùng?", "ok", "Vertex / Gemini", "3.120 / 44s"]],
        row_h=54,
        col_weights=[1.0, 1.7, 0.6, 1.2, 1.0],
    )
    draw_rect(c, bx, by + 236, bw, 354, sw=2)
    draw_text(c, bx + 20, by + 272, "Chi tiết lượt tương tác (Admin Details Drilldown)", size=19, bold=True)
    draw_text(c, bx + 20, by + 308, "- Query gốc, Query sau rewrite, Danh sách Điều/Khoản Qdrant + Supabase", size=18)
    draw_table(
        c, bx + 20, by + 332, bw - 40,
        ["Tác vụ", "Provider / Model", "Input", "Out", "Think", "Tổng", "Độ trễ"],
        [
            ["Guard Input", "NeMo / Self-check", "120", "18", "0", "138", "0,9s"],
            ["Main LLM", "gemini-2.5-flash", "2100", "480", "240", "2820", "14,2s"],
        ],
        row_h=52,
        col_weights=[1.2, 1.6, 0.7, 0.6, 0.7, 0.7, 0.8],
    )
    draw_text(c, bx + 20, by + 522, "- Bảng gọi dịch vụ ngoài không dùng token (Tavily HTTP request & độ trễ)", size=18)
    save("scr-19-quan-tri-nhat-ky-yeu-cau", c)

    side20 = [s.lstrip("* ") for s in side]; side20[3] = "* Kiểm toán"
    c, bx, by, bw, bh = shell("Nhật ký Kiểm toán Quản trị", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side20)
    draw_text(c, bx, by + 28, "Nhật ký kiểm toán (admin_audit_logs - chỉ mục thời gian & admin_id)", size=20, bold=True)
    draw_rect(c, bx, by + 54, bw, 76, sw=1.5)
    draw_text(c, bx + 20, by + 98, "Lọc theo Quản trị viên | Loại hành động | Khoảng thời gian UTC", size=18)
    draw_btn(c, bx + bw - 140, by + 70, 120, 42, "Áp dụng", primary=True)
    draw_table(
        c, bx, by + 154, bw,
        ["Thời gian UTC", "Quản trị viên", "Hành động", "Đối tượng", "Request"],
        [
            ["2026-11-19 14:12", "admin@vietlex", "create_qa", "user: qa_tmp", "req_901"],
            ["2026-11-19 14:14", "admin@vietlex", "publish_reg", "45/2019/QH14", "req_904"],
            ["2026-11-19 14:19", "admin@vietlex", "cleanup_qa", "mongo_delta=0", "req_912"],
        ],
        row_h=68,
        col_weights=[1.2, 1.1, 1.0, 1.1, 0.8],
    )
    save("scr-20-quan-tri-nhat-ky-kiem-toan", c)

    side21 = [s.lstrip("* ") for s in side]; side21[4] = "* Tài khoản"
    c, bx, by, bw, bh = shell("Quản trị Tài khoản & RBAC", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side21)
    draw_text(c, bx, by + 28, "Quản lý Tài khoản và Phân quyền Người dùng (RBAC)", size=22, bold=True)
    draw_rect(c, bx, by + 56, bw, 72, sw=1.5)
    draw_text(c, bx + 20, by + 98, "Tìm tài khoản theo Email (.table-wrap hỗ trợ cuộn ngang trên 390px)", size=18)
    draw_btn(c, bx + bw - 170, by + 70, 150, 42, "Tìm tài khoản", primary=True)
    draw_table(
        c, bx, by + 150, bw,
        ["Email", "Status", "Role", "Email OK", "Phiên", "Thao tác điều khiển"],
        [
            ["user@ex.vn", "active", "user", "verified", "1", "Vô hiệu hóa | Admin | Thu hồi"],
            ["admin@vl", "active", "admin", "verified", "2", "Hạ quyền User | Thu hồi phiên"],
            ["guest_qa", "disabled", "user", "pending", "0", "Bật tài khoản | Xóa phiên"],
        ],
        row_h=72,
        col_weights=[1.1, 0.7, 0.6, 0.8, 0.5, 2.3],
    )
    save("scr-21-quan-tri-tai-khoan-nguoi-dung", c)

    side22 = [s.lstrip("* ") for s in side]; side22[5] = "* Sổ hiệu lực"
    c, bx, by, bw, bh = shell("Sổ Đăng ký Hiệu lực Chung", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side22)
    draw_text(c, bx, by + 28, "Registry hiệu lực dùng chung: Phê duyệt công bố & Thu hồi", size=22, bold=True)
    draw_rect(c, bx, by + 54, bw, 236, sw=2)
    draw_text(c, bx + 20, by + 92, "1. Hàng đợi Bản duyệt chờ công bố từ Hồ sơ nghiên cứu", size=19, bold=True)
    draw_text(c, bx + 20, by + 130, "- Hồ sơ nguồn & Văn bản được đối chiếu (VD: 45/2019/QH14)", size=18)
    draw_text(c, bx + 20, by + 168, "- Chuỗi sự kiện: ban hành, hiệu lực, sửa đổi, hết hiệu lực", size=18)
    draw_btn(c, bx + 20, by + 216, 220, 44, "Công bố bản duyệt", primary=True)

    draw_rect(c, bx, by + 314, bw, 276, sw=2)
    draw_text(c, bx + 20, by + 352, "2. Các bản đang công bố trên hệ thống (25 bản/trang)", size=19, bold=True)
    draw_table(
        c, bx + 20, by + 378, bw - 40,
        ["Số hiệu văn bản", "Trạng thái", "Ngày công bố", "Thao tác Quản trị"],
        [
            ["45/2019/QH14", "Đang công bố", "2026-11-18", "Thu hồi khỏi tra cứu"],
            ["293/2025/NĐ-CP", "Đang công bố", "2026-11-19", "Thu hồi khỏi tra cứu"],
        ],
        row_h=60,
        col_weights=[1.3, 1.0, 0.9, 1.4],
    )
    save("scr-22-quan-tri-so-hieu-luc", c)

    side23 = [s.lstrip("* ") for s in side]; side23[6] = "* Corpus Queue"
    c, bx, by, bw, bh = shell("Chất lượng Metadata Corpus", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side23)
    draw_text(c, bx, by + 28, "Hàng đợi Metadata Corpus (518.255 hồ sơ & Bộ đệm RAM - BF-05)", size=20, bold=True)
    draw_rect(c, bx, by + 56, bw, 112, sw=2)
    draw_text(c, bx + 20, by + 94, "Cờ lỗi: empty_content | encoding_damage | missing_number | missing_url", size=18, bold=True)
    draw_text(c, bx + 20, by + 132, "Timeout nâng 20s -> 45s cùng bộ nhớ đệm RAM (khắc phục lỗi HTTP 503)", size=18)
    draw_btn(c, bx + bw - 190, by + 84, 170, 44, "Xem hàng đợi", primary=True)
    draw_table(
        c, bx, by + 190, bw,
        ["Số hiệu & Tiêu đề văn bản", "Cờ chất lượng", "Phạm vi V4", "Trạng thái xử lý"],
        [
            ["VB mẫu #1 - Thiếu URL gốc", "missing_source_url", "Loại khỏi V4", "Đã đánh dấu loại"],
            ["VB mẫu #2 - Lỗi mã hóa chữ", "encoding_damage", "Loại khỏi V4", "Chờ rà soát lại"],
            ["VB mẫu #3 - VB Anh ngữ", "untranslated_english", "Loại (77 VB)", "Giữ lưu trữ thô"],
        ],
        row_h=68,
        col_weights=[1.8, 1.3, 0.9, 1.2],
    )
    save("scr-23-quan-tri-hang-doi-corpus", c)

    side24 = [s.lstrip("* ") for s in side]; side24[7] = "* Feedback"
    c, bx, by, bw, bh = shell("Xử lý Phản hồi Người dùng", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side24)
    draw_text(c, bx, by + 28, "Xử lý feedback từ nút Đánh giá ('Hữu ích' / 'Chưa tốt') gắn Trace ID", size=21, bold=True)
    draw_rect(c, bx, by + 60, bw, 520, sw=2)
    draw_text(c, bx + 22, by + 98, "Danh sách Phản hồi cần xử lý (evaluation_logs -> feedback.rating)", size=19, bold=True)
    for k in range(2):
        fy = by + 124 + k * 212
        draw_rect(c, bx + 22, fy, bw - 44, 192, sw=1.5)
        draw_text(c, bx + 38, fy + 36, f"Trace ID #{k + 1} | Mức đánh giá: Chưa tốt | Thời điểm gửi", size=18, bold=True)
        draw_text(c, bx + 38, fy + 72, "Câu hỏi & Nội dung trả lời gắn kèm phản hồi của người dùng", size=18)
        draw_rect(c, bx + 38, fy + 94, 580, 40, sw=1)
        draw_text(c, bx + 48, fy + 120, "Trạng thái xử lý & Ghi chú phân tích Quản trị viên...", size=18, italic=True)
        draw_btn(c, bx + 38, fy + 144, 150, 38, "Lưu xử lý", primary=True)
        draw_btn(c, bx + 206, fy + 144, 210, 38, "Mở Chi tiết Trace ->")
    save("scr-24-quan-tri-xu-ly-phan-hoi", c)

    side25 = [s.lstrip("* ") for s in side]; side25[8] = "* Chất lượng"
    c, bx, by, bw, bh = shell("Phân tích Chất lượng & Lỗi", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side25)
    draw_text(c, bx, by + 28, "Độ đầy đủ của đánh giá, Chất lượng đo được & Phân bố lỗi", size=22, bold=True)
    draw_table(
        c, bx, by + 56, bw,
        ["Chỉ số chất lượng / Ragas", "Trung bình", "Coverage", "Trạng thái Judge / Ghi chú"],
        [
            ["Faithfulness / Context Recall", "Đo trên log", "Đo % đủ", "Ghi rõ lý do nếu chưa chấm"],
            ["Trích dẫn & Tỷ lệ từ chối an toàn", "Điều/Khoản", "Theo lượt", "Ghi nhận citation_precision"],
        ],
        row_h=56,
        col_weights=[1.7, 0.8, 0.8, 1.7],
    )
    hw = (bw - 24) // 2
    draw_rect(c, bx, by + 250, hw, 340, sw=2)
    draw_text(c, bx + 20, by + 288, "Lỗi theo bước & loại (tối đa 30)", size=18, bold=True)
    draw_table(
        c, bx + 20, by + 310, hw - 40,
        ["Bước xử lý", "Loại lỗi", "Số lượt"],
        [["NeMo Out", "Timeout", "Theo dõi"], ["Web Search", "Tầng 2 only", "Theo dõi"]],
        row_h=54,
        col_weights=[1.1, 1.1, 0.9],
    )
    draw_rect(c, bx + hw + 24, by + 250, hw, 340, sw=2)
    draw_text(c, bx + hw + 44, by + 288, "Phân bố độ trễ theo Tác vụ", size=18, bold=True)
    draw_table(
        c, bx + hw + 44, by + 310, hw - 40,
        ["Tác vụ / AI", "P50 (ms)", "P95 (ms)"],
        [["Chat Stream", "Đo thực", "Đo thực"], ["Expansion", "< 5.000", "Giới hạn"]],
        row_h=54,
        col_weights=[1.1, 0.9, 0.9],
    )
    save("scr-25-quan-tri-chat-luong-va-loi", c)

    side26 = [s.lstrip("* ") for s in side]; side26[9] = "* Usage"
    c, bx, by, bw, bh = shell("Thống kê Usage & Token", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side26)
    draw_text(c, bx, by + 28, "Usage & Chất lượng: Token và lưu lượng thực đo theo dịch vụ", size=22, bold=True)
    draw_rect(c, bx, by + 54, bw, 114, sw=2)
    draw_text(c, bx + 20, by + 90, "Tổng quan Sử dụng: Số Request | Lần gọi có token thực đo | Trạng thái", size=18, bold=True)
    draw_text(c, bx + 20, by + 130, "Chỉ thống kê các lượt gọi có usage nguyên bản từ nhà cung cấp, không ước lượng.", size=18)
    draw_table(
        c, bx, by + 190, bw,
        ["Dịch vụ / Model", "Requests", "TB (s)", "Token đã đo (In + Out + Think)"],
        [
            ["Vertex / gemini-3.5-flash", "Theo ngày", "Thực đo", "Chỉ tính usage xác thực"],
            ["Gemini / gemini-2.5-flash", "Theo ngày", "Thực đo", "Chỉ tính usage xác thực"],
            ["Groq / qwen3.8 & gpt-oss", "Theo ngày", "Thực đo", "Chỉ tính usage xác thực"],
        ],
        row_h=64,
        col_weights=[1.5, 0.8, 0.7, 1.8],
    )
    draw_rect(c, bx, by + 470, bw, 116, sw=1, dashed=True)
    draw_text(c, bx + 20, by + 514, "Thống kê theo Ngày & Tài khoản đang lưu (Users, Workspaces, Sessions)", size=18, bold=True)
    save("scr-26-quan-tri-thong-ke-usage", c)

    side27 = [s.lstrip("* ") for s in side]; side27[10] = "* Hệ thống"
    c, bx, by, bw, bh = shell("Hệ thống & Giới hạn", admin_nav, "Quản trị", sidebar_title="VietLex Admin", sidebar_items=side27)
    draw_text(c, bx, by + 28, "Hệ thống & Giới hạn (Dịch vụ, Môi trường & Admission Control)", size=21, bold=True)
    hw = (bw - 24) // 2
    draw_rect(c, bx, by + 58, hw, 310, sw=2)
    draw_text(c, bx + 20, by + 96, "1. Kiểm tra dịch vụ (Service Health)", size=19, bold=True)
    for idx, sv in enumerate([
        "- Supabase PostgreSQL (public): Ready",
        "- Qdrant Cloud V3 & Body Search: Green",
        "- MongoDB Atlas Legal-RAG: Connected",
        "- Vertex Embedding & Rails: Configured",
    ]):
        draw_text(c, bx + 20, by + 144 + idx * 46, sv, size=18)
    draw_rect(c, bx + hw + 24, by + 58, hw, 310, sw=2)
    draw_text(c, bx + hw + 44, by + 96, "2. Khả năng của môi trường", size=19, bold=True)
    for idx, env in enumerate([
        "- Bật/tắt gửi Email xác minh (ENV)",
        "- Bộ đệm phiên RAM Stateless Fallback",
        "- Giới hạn tệp 20 MB / 200 trang (256 MiB)",
        "- Lưu nhật ký theo chính sách TTL",
    ]):
        draw_text(c, bx + hw + 44, by + 144 + idx * 46, env, size=18)
    draw_rect(c, bx, by + 392, bw, 198, sw=2)
    draw_text(c, bx + 20, by + 430, "3. Yêu cầu bị chặn tại Admission & Bảo vệ Hệ thống", size=19, bold=True)
    draw_text(c, bx + 20, by + 474, "- Thống kê yêu cầu vượt quota (HTTP 429) hoặc thiếu xác thực (401/403).", size=18)
    draw_text(c, bx + 20, by + 518, "- Phát hiện sớm đột biến lưu lượng mà không làm gián đoạn dịch vụ.", size=18)
    save("scr-27-quan-tri-he-thong-va-gioi-han", c)


if __name__ == "__main__":
    build_public_screens()
    build_workspace_screens()
    build_admin_screens()
    print("Generated 27 Screen B&W Diagrams in", OUT_DIR)
