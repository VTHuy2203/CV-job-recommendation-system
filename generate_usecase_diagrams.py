# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "reports"
OUT_DIR.mkdir(exist_ok=True)


def load_font(name, size):
    for candidate in [
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
    ]:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


TITLE = load_font("arialbd.ttf", 34)
SUBTITLE = load_font("ariali.ttf", 18)
LABEL_BOLD = load_font("arialbd.ttf", 20)
LABEL = load_font("arial.ttf", 18)
SMALL = load_font("arial.ttf", 15)
SMALL_BOLD = load_font("arialbd.ttf", 15)


def wrap(draw, text, font, max_w):
    words = str(text).split()
    lines, cur = [], ""
    for word in words:
        cand = word if not cur else cur + " " + word
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def center_text(draw, box, text, font, fill="#1f2933", line_gap=5):
    x1, y1, x2, y2 = box
    lines = []
    for para in str(text).split("\n"):
        lines.extend(wrap(draw, para, font, x2 - x1 - 24))
    total_h = len(lines) * font.size + max(0, len(lines) - 1) * line_gap
    y = y1 + ((y2 - y1) - total_h) / 2
    for line in lines:
        tw = draw.textbbox((0, 0), line, font=font)[2]
        draw.text((x1 + ((x2 - x1) - tw) / 2, y), line, font=font, fill=fill)
        y += font.size + line_gap


def arrow(draw, start, end, fill="#334155", width=3, dashed=False):
    x1, y1 = start
    x2, y2 = end
    if dashed:
        import math
        dx, dy = x2 - x1, y2 - y1
        dist = max(1, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        step, dash = 18, 10
        t = 0
        while t < dist - 14:
            a = t
            b = min(t + dash, dist - 14)
            draw.line((x1 + ux * a, y1 + uy * a, x1 + ux * b, y1 + uy * b), fill=fill, width=width)
            t += step
    else:
        draw.line((x1, y1, x2, y2), fill=fill, width=width)
    # arrow head
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    head = 14
    p1 = (x2 - head * math.cos(angle - 0.45), y2 - head * math.sin(angle - 0.45))
    p2 = (x2 - head * math.cos(angle + 0.45), y2 - head * math.sin(angle + 0.45))
    draw.polygon([end, p1, p2], fill=fill)


def actor(draw, x, y, label):
    stroke = "#0f172a"
    draw.ellipse((x - 24, y, x + 24, y + 48), outline=stroke, width=3)
    draw.line((x, y + 48, x, y + 128), fill=stroke, width=3)
    draw.line((x - 48, y + 78, x + 48, y + 78), fill=stroke, width=3)
    draw.line((x, y + 128, x - 42, y + 185), fill=stroke, width=3)
    draw.line((x, y + 128, x + 42, y + 185), fill=stroke, width=3)
    tw = draw.textbbox((0, 0), label, font=LABEL_BOLD)[2]
    draw.text((x - tw / 2, y + 198), label, font=LABEL_BOLD, fill="#12304f")


def ellipse(draw, cx, cy, w, h, text, fill="#eaf3ff", outline="#1f4e79"):
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    draw.ellipse(box, fill=fill, outline=outline, width=3)
    center_text(draw, box, text, LABEL_BOLD)
    return box


def module_box(draw, box, title, text, fill="#fff7ed", outline="#c2410c"):
    draw.rounded_rectangle(box, radius=12, fill=fill, outline=outline, width=2)
    x1, y1, x2, y2 = box
    draw.text((x1 + 18, y1 + 12), title, font=SMALL_BOLD, fill=outline)
    y = y1 + 38
    for line in wrap(draw, text, SMALL, x2 - x1 - 36):
        draw.text((x1 + 18, y), line, font=SMALL, fill="#374151")
        y += 20


def draw_upload_diagram():
    W, H = 1700, 1050
    img = Image.new("RGB", (W, H), "#f7f9fc")
    d = ImageDraw.Draw(img)

    d.text((70, 50), "Hình 2.1: Sơ đồ Use-Case - Tải lên CV", font=TITLE, fill="#12304f")
    d.text((70, 96), "Góc nhìn phân tích và thiết kế hệ thống cho chức năng upload CV", font=SUBTITLE, fill="#526173")

    actor(d, 170, 400, "Ứng viên")

    boundary = (360, 160, 1240, 910)
    d.rounded_rectangle(boundary, radius=20, fill="#ffffff", outline="#1f4e79", width=3)
    d.text((390, 185), "Hệ thống Job Match AI", font=LABEL_BOLD, fill="#1f4e79")

    uc1 = ellipse(d, 620, 300, 300, 92, "Chọn tệp CV")
    uc2 = ellipse(d, 620, 450, 300, 92, "Tải CV lên\nUpload CV")
    uc3 = ellipse(d, 950, 300, 330, 92, "Kiểm tra định dạng\nPDF")
    uc4 = ellipse(d, 950, 450, 330, 92, "Lưu tệp tạm\nuploads/")
    uc5 = ellipse(d, 950, 610, 330, 100, "Bóc tách văn bản\nPDF Parser")
    uc6 = ellipse(d, 620, 700, 330, 100, "Gửi text sang\nmodule NLP")
    uc7 = ellipse(d, 620, 835, 330, 92, "Thông báo kết quả\nupload")

    arrow(d, (220, 500), (470, 450))
    arrow(d, (620, 346), (620, 404), dashed=True)
    arrow(d, (770, 450), (790, 450), dashed=True)
    arrow(d, (770, 430), (790, 330), dashed=True)
    arrow(d, (950, 346), (950, 404), dashed=True)
    arrow(d, (950, 496), (950, 560), dashed=True)
    arrow(d, (810, 640), (760, 685), dashed=True)
    arrow(d, (620, 750), (620, 790), dashed=True)

    d.text((705, 380), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((780, 405), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((785, 275), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((980, 520), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((760, 650), "<<include>>", font=SMALL_BOLD, fill="#475569")

    module_box(
        d,
        (1290, 245, 1605, 385),
        "Backend route",
        "web/app.py\n- nhận pdf_file\n- kiểm tra .pdf\n- gọi extract_all_text_from_pdf",
        "#eef6ff",
        "#1d4ed8",
    )
    module_box(
        d,
        (1290, 425, 1605, 585),
        "PDF Parser",
        "utils/data_loader.py\nPyMuPDF + pdfplumber\nFallback OCR nếu text quá ít",
        "#fff7ed",
        "#c2410c",
    )
    module_box(
        d,
        (1290, 630, 1605, 790),
        "NLP/User Builder",
        "kg/user_builder.py\nskill_variants.py\ntext_processing.py",
        "#ecfdf5",
        "#047857",
    )
    arrow(d, (1240, 455), (1290, 315), fill="#64748b", width=2, dashed=True)
    arrow(d, (1115, 610), (1290, 505), fill="#64748b", width=2, dashed=True)
    arrow(d, (785, 700), (1290, 710), fill="#64748b", width=2, dashed=True)

    d.text((70, 965), "Ghi chú thiết kế: dự án cấu hình Flask MAX_CONTENT_LENGTH = 100MB; file PDF được lưu tạm và xóa sau xử lý.", font=SMALL, fill="#475569")
    img.save(OUT_DIR / "hinh_2_1_usecase_tai_len_cv_system_design.png")


def draw_recommend_diagram():
    W, H = 1800, 1120
    img = Image.new("RGB", (W, H), "#f7f9fc")
    d = ImageDraw.Draw(img)

    d.text((70, 50), "Hình 2.2: Sơ đồ Use-Case - Gợi ý việc làm & Xem giải thích", font=TITLE, fill="#12304f")
    d.text((70, 96), "Góc nhìn phân tích và thiết kế hệ thống cho recommendation và explainable matching", font=SUBTITLE, fill="#526173")

    actor(d, 160, 435, "Ứng viên")

    boundary = (340, 160, 1320, 970)
    d.rounded_rectangle(boundary, radius=20, fill="#ffffff", outline="#1f4e79", width=3)
    d.text((370, 185), "Hệ thống Job Match AI", font=LABEL_BOLD, fill="#1f4e79")

    uc1 = ellipse(d, 610, 300, 330, 92, "Xem việc làm\nphù hợp")
    uc2 = ellipse(d, 610, 465, 330, 100, "Lấy Top-K\nrecommendations")
    uc3 = ellipse(d, 975, 300, 360, 100, "Tính điểm\nHybrid Scoring")
    uc4 = ellipse(d, 975, 465, 360, 100, "Sắp xếp giảm dần\ntheo match score")
    uc5 = ellipse(d, 610, 650, 350, 100, "Chọn một job\nđể xem phân tích")
    uc6 = ellipse(d, 975, 650, 360, 110, "Xem giải thích\nmatched/missing skills")
    uc7 = ellipse(d, 975, 825, 360, 110, "Xem roadmap\nkỹ năng còn thiếu")

    arrow(d, (215, 510), (445, 300))
    arrow(d, (215, 535), (440, 650))
    arrow(d, (610, 346), (610, 415), dashed=True)
    arrow(d, (775, 465), (795, 465), dashed=True)
    arrow(d, (780, 430), (795, 330), dashed=True)
    arrow(d, (975, 350), (975, 415), dashed=True)
    arrow(d, (785, 650), (795, 650), dashed=True)
    arrow(d, (975, 705), (975, 770), dashed=True)

    d.text((650, 382), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((785, 405), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((800, 295), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((1005, 385), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((785, 620), "<<include>>", font=SMALL_BOLD, fill="#475569")
    d.text((1005, 742), "<<extend>>", font=SMALL_BOLD, fill="#475569")

    module_box(
        d,
        (1375, 220, 1710, 375),
        "API kết quả",
        "web/app.py\n/results?top_k=10\ntrả JSON top jobs, score, components",
        "#eef6ff",
        "#1d4ed8",
    )
    module_box(
        d,
        (1375, 420, 1710, 610),
        "Recommendation Engine",
        "scoring/user_job_score.py\nscore = skill + text + location + role + exp + salary\ncó domain filtering",
        "#fff7ed",
        "#c2410c",
    )
    module_box(
        d,
        (1375, 655, 1710, 830),
        "Explainability",
        "scoring/xai.py\nmatched_skills\nmissing_skills\npaths giải thích",
        "#ecfdf5",
        "#047857",
    )
    module_box(
        d,
        (1375, 875, 1710, 1015),
        "Dữ liệu/Graph",
        "Excel job data + SQLite app.db\nNetworkX graph trong RAM\nKhông dùng Neo4j",
        "#f8fafc",
        "#475569",
    )

    arrow(d, (1320, 465), (1375, 295), fill="#64748b", width=2, dashed=True)
    arrow(d, (1155, 465), (1375, 515), fill="#64748b", width=2, dashed=True)
    arrow(d, (1155, 650), (1375, 740), fill="#64748b", width=2, dashed=True)
    arrow(d, (1155, 825), (1375, 945), fill="#64748b", width=2, dashed=True)

    formula = "MatchScore = 0.45*Skill + 0.22*Text + 0.06*Location + 0.17*Role + 0.07*Experience + 0.03*Salary"
    d.rounded_rectangle((360, 1000, 1320, 1065), radius=12, fill="#eef2ff", outline="#4f46e5", width=2)
    center_text(d, (360, 1000, 1320, 1065), formula, SMALL_BOLD, fill="#3730a3")

    img.save(OUT_DIR / "hinh_2_2_usecase_goi_y_viec_lam_system_design.png")


if __name__ == "__main__":
    draw_upload_diagram()
    draw_recommend_diagram()
    print(OUT_DIR / "hinh_2_1_usecase_tai_len_cv_system_design.png")
    print(OUT_DIR / "hinh_2_2_usecase_goi_y_viec_lam_system_design.png")
