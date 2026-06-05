# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "reports"
OUT_DIR.mkdir(exist_ok=True)


def font(name, size):
    candidates = [
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_TITLE = font("arialbd.ttf", 34)
FONT_HEADER = font("arialbd.ttf", 24)
FONT_LABEL = font("arialbd.ttf", 22)
FONT_BODY = font("arial.ttf", 22)
FONT_NOTE = font("ariali.ttf", 18)


def text_width(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def wrap_text(draw, text, fnt, max_width):
    lines = []
    for para in str(text).split("\n"):
        words = para.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if text_width(draw, candidate, fnt) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        if not para.strip():
            lines.append("")
    return lines


def draw_table(title, subtitle, rows, output_name):
    width = 1700
    margin = 70
    label_w = 350
    content_w = width - margin * 2 - label_w
    top = 60
    row_pad_x = 24
    row_pad_y = 18
    line_h = 32

    temp = Image.new("RGB", (width, 2000), "white")
    draw = ImageDraw.Draw(temp)

    computed = []
    for label, content in rows:
        content_lines = wrap_text(draw, content, FONT_BODY, content_w - row_pad_x * 2)
        label_lines = wrap_text(draw, label, FONT_LABEL, label_w - row_pad_x * 2)
        h = max(len(content_lines), len(label_lines)) * line_h + row_pad_y * 2
        computed.append((label, label_lines, content, content_lines, max(h, 72)))

    title_h = 52
    subtitle_h = 34 if subtitle else 0
    table_header_h = 58
    table_h = table_header_h + sum(item[4] for item in computed)
    height = top + title_h + subtitle_h + 34 + table_h + 70

    img = Image.new("RGB", (width, height), "#f7f9fc")
    draw = ImageDraw.Draw(img)

    # Title block
    draw.text((margin, top), title, font=FONT_TITLE, fill="#12304f")
    if subtitle:
        draw.text((margin, top + 48), subtitle, font=FONT_NOTE, fill="#5a6b7b")

    table_x = margin
    table_y = top + title_h + subtitle_h + 34
    table_w = width - margin * 2
    x_split = table_x + label_w

    # Outer background
    draw.rounded_rectangle(
        [table_x, table_y, table_x + table_w, table_y + table_h],
        radius=10,
        fill="white",
        outline="#c7d2e0",
        width=2,
    )

    # Header
    draw.rectangle(
        [table_x, table_y, table_x + table_w, table_y + table_header_h],
        fill="#1f4e79",
    )
    draw.text((table_x + row_pad_x, table_y + 15), "Mục", font=FONT_HEADER, fill="white")
    draw.text((x_split + row_pad_x, table_y + 15), "Nội dung đặc tả", font=FONT_HEADER, fill="white")

    y = table_y + table_header_h
    for idx, (_, label_lines, _, content_lines, row_h) in enumerate(computed):
        fill = "#ffffff" if idx % 2 == 0 else "#f2f6fb"
        draw.rectangle([table_x, y, table_x + table_w, y + row_h], fill=fill)
        draw.line([table_x, y, table_x + table_w, y], fill="#c7d2e0", width=1)
        draw.line([x_split, y, x_split, y + row_h], fill="#c7d2e0", width=1)

        ly = y + row_pad_y
        for line in label_lines:
            draw.text((table_x + row_pad_x, ly), line, font=FONT_LABEL, fill="#16324f")
            ly += line_h

        cy = y + row_pad_y
        for line in content_lines:
            draw.text((x_split + row_pad_x, cy), line, font=FONT_BODY, fill="#1f2933")
            cy += line_h

        y += row_h

    draw.line([table_x, y, table_x + table_w, y], fill="#c7d2e0", width=2)
    img.save(OUT_DIR / output_name, "PNG")


upload_rows = [
    ("Tên Use-Case", "Tải lên CV (Upload CV)."),
    ("Tác nhân chính", "Ứng viên."),
    (
        "Mô tả",
        "Cho phép ứng viên tải tệp CV định dạng PDF lên hệ thống để bắt đầu quá trình phân tích hồ sơ.",
    ),
    (
        "Tiền điều kiện",
        "Ứng viên đã truy cập website và đang ở trang chủ, trang Upload CV hoặc trang quản lý hồ sơ.",
    ),
    (
        "Luồng sự kiện chính",
        "1. Ứng viên nhấn nút Upload/Tải CV lên.\n"
        "2. Hệ thống hiển thị cửa sổ chọn tệp từ thiết bị.\n"
        "3. Ứng viên chọn 01 tệp PDF hợp lệ và xác nhận.\n"
        "4. Backend lưu tệp tạm thời vào thư mục uploads.\n"
        "5. Hệ thống gọi extract_all_text_from_pdf để bóc tách văn bản bằng PyMuPDF/pdfplumber, có thể fallback OCR.\n"
        "6. Văn bản CV được gửi sang các module NLP để trích xuất kỹ năng, địa điểm, vai trò và kinh nghiệm.\n"
        "7. Hệ thống lưu trạng thái phiên người dùng và chuyển sang giao diện kết quả phân tích/gợi ý.",
    ),
    (
        "Luồng ngoại lệ",
        "Nếu không có tệp, tệp không phải PDF hoặc hệ thống chưa khởi tạo xong, backend trả lỗi và giao diện yêu cầu người dùng chọn lại. "
        "Dự án hiện cấu hình MAX_CONTENT_LENGTH = 100MB trong Flask.",
    ),
    (
        "Mã nguồn liên quan",
        "web/app.py: route upload, dòng xử lý pdf_file và gọi extract_all_text_from_pdf.\n"
        "utils/data_loader.py: extract_text_pymupdf, extract_text_pdfplumber, ocr_pdf_all_pages, extract_all_text_from_pdf.\n"
        "kg/user_builder.py: build_user_node để tạo node User và skill/location từ CV.",
    ),
]


recommend_rows = [
    ("Tên Use-Case", "Gợi ý việc làm và Xem giải thích."),
    ("Tác nhân chính", "Ứng viên."),
    (
        "Mô tả",
        "Hệ thống tính toán và hiển thị danh sách công việc phù hợp nhất với CV của ứng viên, kèm bằng chứng giải thích cho từng công việc.",
    ),
    (
        "Tiền điều kiện",
        "CV đã được bóc tách thành công; hệ thống đã có user_prob, user_city, user_role_can, user_exp_bucket, cv_vec và danh sách job đã load.",
    ),
    (
        "Luồng sự kiện chính",
        "1. Ứng viên truy cập phân hệ Việc làm phù hợp.\n"
        "2. Frontend gọi API /results?top_k=10.\n"
        "3. Backend lấy danh sách scores đã được tính sau khi upload CV.\n"
        "4. Thuật toán Hybrid Scoring tính điểm theo skill coverage, TF-IDF text similarity, location, role, experience và salary.\n"
        "5. Hệ thống áp dụng domain filtering để giảm điểm job lệch ngành.\n"
        "6. Danh sách job được sắp xếp giảm dần theo điểm match.\n"
        "7. Ứng viên nhấn View Analysis/Xem giải thích ở một job cụ thể.\n"
        "8. Hệ thống hiển thị matched skills, missing skills, score breakdown và roadmap kỹ năng còn thiếu.",
    ),
    (
        "Luồng ngoại lệ",
        "Nếu chưa upload CV hoặc chưa có scores trong session, API /results trả danh sách rỗng. "
        "Nếu job không tồn tại khi xem chi tiết, backend trả lỗi Job not found.",
    ),
    (
        "Cơ sở dữ liệu/Graph",
        "Dự án hiện không dùng Neo4j. Job gốc được đọc từ Excel; user/session/dashboard lưu trong SQLite web/data/app.db; "
        "Knowledge Graph được dựng bằng NetworkX trong RAM và có các cạnh như HAS_SKILL, REQUIRES_SKILL, MATCHES_JOB.",
    ),
    (
        "Mã nguồn liên quan",
        "web/app.py: /results lấy top_k và trả JSON recommendation.\n"
        "scoring/user_job_score.py: user_job_score, compute_user_job_scores và công thức Hybrid Scoring.\n"
        "scoring/xai.py: explain_user_job tạo matched_skills, missing_skills và paths giải thích.\n"
        "web/static/js/main.js: fetch('/results?top_k=10') và render Top AI Recommendations.",
    ),
]


draw_table(
    "Bảng 2.1: Đặc tả Use-Case \"Tải lên CV\"",
    "Use-Case cốt lõi của phân hệ upload và phân tích CV",
    upload_rows,
    "bang_2_1_usecase_tai_len_cv.png",
)

draw_table(
    "Bảng 2.2: Đặc tả Use-Case \"Gợi ý việc làm & Xem giải thích\"",
    "Use-Case cốt lõi của phân hệ recommendation và explainable matching",
    recommend_rows,
    "bang_2_2_usecase_goi_y_viec_lam_xem_giai_thich.png",
)

print(OUT_DIR / "bang_2_1_usecase_tai_len_cv.png")
print(OUT_DIR / "bang_2_2_usecase_goi_y_viec_lam_xem_giai_thich.png")
