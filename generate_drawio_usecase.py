# -*- coding: utf-8 -*-
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reports" / "usecase_system_design_diagrams.drawio"
OUT.parent.mkdir(exist_ok=True)


def cell(root, cid, value="", style="", parent="1", vertex=False, edge=False, source=None, target=None, geo=None):
    attrs = {"id": str(cid)}
    if value:
        attrs["value"] = value
    if style:
        attrs["style"] = style
    if parent:
        attrs["parent"] = parent
    if vertex:
        attrs["vertex"] = "1"
    if edge:
        attrs["edge"] = "1"
    if source:
        attrs["source"] = str(source)
    if target:
        attrs["target"] = str(target)
    c = SubElement(root, "mxCell", attrs)
    if geo:
        g_attrs = {k: str(v) for k, v in geo.items() if k in {"x", "y", "width", "height", "relative"}}
        g_attrs["as"] = "geometry"
        SubElement(c, "mxGeometry", g_attrs)
    return c


def text(root, cid, value, x, y, w, h, size=18, bold=False, color="#12304F"):
    style = (
        "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;"
        f"fontSize={size};fontColor={color};"
    )
    if bold:
        style += "fontStyle=1;"
    return cell(root, cid, value, style, vertex=True, geo={"x": x, "y": y, "width": w, "height": h})


def usecase(root, cid, label, x, y, w=230, h=80):
    return cell(
        root,
        cid,
        label,
        "ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#EAF3FF;strokeColor=#1F4E79;"
        "fontSize=15;fontStyle=1;fontColor=#1F2933;",
        vertex=True,
        geo={"x": x, "y": y, "width": w, "height": h},
    )


def note(root, cid, title, body, x, y, w=260, h=120, color="#1D4ED8", fill="#EEF6FF"):
    value = f"<b>{title}</b><br>{body}"
    return cell(
        root,
        cid,
        value,
        f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={color};fontSize=12;"
        f"fontColor=#1F2933;align=left;spacing=10;",
        vertex=True,
        geo={"x": x, "y": y, "width": w, "height": h},
    )


def actor(root, cid, label, x, y):
    cell(
        root,
        cid,
        label,
        "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;"
        "outlineConnect=0;fontSize=16;fontStyle=1;fontColor=#12304F;strokeColor=#0F172A;",
        vertex=True,
        geo={"x": x, "y": y, "width": 70, "height": 130},
    )


def boundary(root, cid, label, x, y, w, h):
    cell(
        root,
        cid,
        label,
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#1F4E79;"
        "fontSize=18;fontStyle=1;fontColor=#1F4E79;align=left;verticalAlign=top;spacing=18;",
        vertex=True,
        geo={"x": x, "y": y, "width": w, "height": h},
    )


def connector(root, cid, source, target, label="", dashed=False, color="#334155", end_arrow="open"):
    style = (
        f"endArrow={end_arrow};html=1;rounded=0;strokeWidth=2;strokeColor={color};"
        "edgeStyle=orthogonalEdgeStyle;"
    )
    if dashed:
        style += "dashed=1;"
    c = cell(root, cid, label, style, edge=True, source=source, target=target, geo={"relative": 1})
    return c


def make_page(name):
    diagram = Element("diagram", {"name": name})
    model = SubElement(
        diagram,
        "mxGraphModel",
        {
            "dx": "1400",
            "dy": "900",
            "grid": "1",
            "gridSize": "10",
            "guides": "1",
            "tooltips": "1",
            "connect": "1",
            "arrows": "1",
            "fold": "1",
            "page": "1",
            "pageScale": "1",
            "pageWidth": "1600",
            "pageHeight": "1000",
            "math": "0",
            "shadow": "0",
        },
    )
    root = SubElement(model, "root")
    SubElement(root, "mxCell", {"id": "0"})
    SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    return diagram, root


def upload_page(mxfile):
    diagram, r = make_page("Hình 2.1 - Use-Case Tải lên CV")
    text(r, "u-title", "Hình 2.1: Sơ đồ Use-Case - Tải lên CV", 60, 35, 650, 40, 26, True)
    text(r, "u-sub", "Góc nhìn phân tích và thiết kế hệ thống cho chức năng upload CV", 60, 75, 780, 30, 14, False, "#526173")

    actor(r, "u-actor", "Ứng viên", 90, 390)
    boundary(r, "u-boundary", "Hệ thống Job Match AI", 320, 130, 830, 720)

    usecase(r, "u-choose", "Chọn tệp CV", 430, 230, 260, 85)
    usecase(r, "u-upload", "Tải CV lên<br>Upload CV", 430, 390, 260, 85)
    usecase(r, "u-check", "Kiểm tra định dạng<br>PDF", 760, 230, 270, 85)
    usecase(r, "u-save", "Lưu tệp tạm<br>uploads/", 760, 390, 270, 85)
    usecase(r, "u-parser", "Bóc tách văn bản<br>PDF Parser", 760, 560, 270, 90)
    usecase(r, "u-nlp", "Gửi text sang<br>module NLP", 430, 650, 270, 90)
    usecase(r, "u-result", "Thông báo kết quả<br>upload", 430, 780, 270, 85)

    connector(r, "u-e1", "u-actor", "u-upload", "")
    connector(r, "u-e2", "u-choose", "u-upload", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e3", "u-upload", "u-check", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e4", "u-upload", "u-save", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e5", "u-check", "u-save", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e6", "u-save", "u-parser", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e7", "u-parser", "u-nlp", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "u-e8", "u-nlp", "u-result", "&lt;&lt;include&gt;&gt;", True)

    note(r, "u-note1", "Backend route", "web/app.py<br>- nhận pdf_file<br>- kiểm tra .pdf<br>- gọi extract_all_text_from_pdf", 1210, 220, 300, 130)
    note(r, "u-note2", "PDF Parser", "utils/data_loader.py<br>PyMuPDF + pdfplumber<br>Fallback OCR nếu text quá ít", 1210, 410, 300, 130, "#C2410C", "#FFF7ED")
    note(r, "u-note3", "NLP/User Builder", "kg/user_builder.py<br>skill_variants.py<br>text_processing.py", 1210, 610, 300, 130, "#047857", "#ECFDF5")
    connector(r, "u-n1", "u-upload", "u-note1", "", True, "#64748B")
    connector(r, "u-n2", "u-parser", "u-note2", "", True, "#64748B")
    connector(r, "u-n3", "u-nlp", "u-note3", "", True, "#64748B")

    text(r, "u-foot", "Ghi chú thiết kế: dự án cấu hình Flask MAX_CONTENT_LENGTH = 100MB; file PDF được lưu tạm và xóa sau xử lý.", 60, 920, 1200, 28, 13, False, "#475569")
    mxfile.append(diagram)


def recommend_page(mxfile):
    diagram, r = make_page("Hình 2.2 - Use-Case Gợi ý việc làm")
    text(r, "r-title", "Hình 2.2: Sơ đồ Use-Case - Gợi ý việc làm & Xem giải thích", 60, 35, 950, 40, 26, True)
    text(r, "r-sub", "Góc nhìn phân tích và thiết kế hệ thống cho recommendation và explainable matching", 60, 75, 880, 30, 14, False, "#526173")

    actor(r, "r-actor", "Ứng viên", 90, 410)
    boundary(r, "r-boundary", "Hệ thống Job Match AI", 310, 130, 900, 760)

    usecase(r, "r-view", "Xem việc làm<br>phù hợp", 420, 230, 280, 85)
    usecase(r, "r-topk", "Lấy Top-K<br>recommendations", 420, 410, 280, 90)
    usecase(r, "r-score", "Tính điểm<br>Hybrid Scoring", 770, 230, 300, 90)
    usecase(r, "r-sort", "Sắp xếp giảm dần<br>theo match score", 770, 410, 300, 90)
    usecase(r, "r-select", "Chọn một job<br>để xem phân tích", 420, 620, 290, 90)
    usecase(r, "r-explain", "Xem giải thích<br>matched/missing skills", 770, 620, 300, 95)
    usecase(r, "r-roadmap", "Xem roadmap<br>kỹ năng còn thiếu", 770, 790, 300, 95)

    connector(r, "r-a1", "r-actor", "r-view", "")
    connector(r, "r-a2", "r-actor", "r-select", "")
    connector(r, "r-e1", "r-view", "r-topk", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "r-e2", "r-topk", "r-score", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "r-e3", "r-score", "r-sort", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "r-e4", "r-topk", "r-sort", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "r-e5", "r-select", "r-explain", "&lt;&lt;include&gt;&gt;", True)
    connector(r, "r-e6", "r-explain", "r-roadmap", "&lt;&lt;extend&gt;&gt;", True)

    note(r, "r-note1", "API kết quả", "web/app.py<br>/results?top_k=10<br>trả JSON top jobs, score, components", 1270, 190, 300, 135)
    note(r, "r-note2", "Recommendation Engine", "scoring/user_job_score.py<br>score = skill + text + location + role + exp + salary<br>có domain filtering", 1270, 390, 300, 160, "#C2410C", "#FFF7ED")
    note(r, "r-note3", "Explainability", "scoring/xai.py<br>matched_skills<br>missing_skills<br>paths giải thích", 1270, 610, 300, 145, "#047857", "#ECFDF5")
    note(r, "r-note4", "Dữ liệu/Graph", "Excel job data + SQLite app.db<br>NetworkX graph trong RAM<br>Không dùng Neo4j", 1270, 805, 300, 130, "#475569", "#F8FAFC")

    connector(r, "r-n1", "r-topk", "r-note1", "", True, "#64748B")
    connector(r, "r-n2", "r-sort", "r-note2", "", True, "#64748B")
    connector(r, "r-n3", "r-explain", "r-note3", "", True, "#64748B")
    connector(r, "r-n4", "r-roadmap", "r-note4", "", True, "#64748B")

    text(
        r,
        "r-formula",
        "MatchScore = 0.45*Skill + 0.22*Text + 0.06*Location + 0.17*Role + 0.07*Experience + 0.03*Salary",
        330,
        920,
        850,
        35,
        14,
        True,
        "#3730A3",
    )
    mxfile.append(diagram)


def main():
    mxfile = Element(
        "mxfile",
        {
            "host": "app.diagrams.net",
            "modified": "2026-05-21T00:00:00.000Z",
            "agent": "Codex",
            "version": "24.7.17",
            "type": "device",
        },
    )
    upload_page(mxfile)
    recommend_page(mxfile)
    ElementTree(mxfile).write(OUT, encoding="utf-8", xml_declaration=True)
    print(OUT)


if __name__ == "__main__":
    main()
