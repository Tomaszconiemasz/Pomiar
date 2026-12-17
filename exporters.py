import json, re, unicodedata
from pathlib import Path


def viewer(out, rows, meta):
    base = Path(__file__).parent / "viewer"

    def read(name):
        return (base / name).read_text(encoding="utf8")

    page = (
        read("main.html")
        .replace("MEASURE_PANEL", read("measure.html"))
        .replace("OVERLAY_JS", read("overlay.js"))
    )
    page = page.replace("LICENSE_TEXT", read("three.LICENSE")).replace(
        "THREE_CODE", read("three.min.js")
    )
    values = {"DATA_JSON": rows, "PROJECT_JSON": meta}
    page = re.sub(
        "DATA_JSON|PROJECT_JSON",
        lambda m: json.dumps(values[m[0]]).replace("<", r"\u003c"),
        page,
    )
    (out / "Pomiar.html").write_text(page, encoding="utf8")


def pro100(out, rows):
    objects = [r for r in rows if r[3] >= 0]
    x0, z0 = (min(r[j] for r in objects) for j in (2, 4))
    obj = ["# mm, Y up", "mtllib Pomiar.mtl"]
    mat = []
    for i, (name, col, x, y, z, w, h, d, *_) in enumerate(objects):
        slug = (
            unicodedata.normalize("NFKD", name.replace("ł", "l").replace("Ł", "L"))
            .encode("ascii", "ignore")
            .decode()
        )
        n = f"B{i + 1:04}_" + re.sub("[^a-zA-Z0-9]+", "_", slug)
        mat.extend(
            [
                "newmtl " + n,
                "Kd " + " ".join(f"{v / 255:.6f}" for v in bytes.fromhex(col)),
                "illum 1",
                "",
            ]
        )
        obj.extend(["o " + n, "g " + n, "usemtl " + n, "s off"])
        for a, b, c in [
            (0, 0, 0),
            (w, 0, 0),
            (w, h, 0),
            (0, h, 0),
            (0, 0, d),
            (w, 0, d),
            (w, h, d),
            (0, h, d),
        ]:
            obj.append(f"v {x - x0 + a:.6f} {y + b:.6f} {z - z0 + c:.6f}")
        for a, j, k, l in [
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (3, 7, 6, 2),
            (0, 4, 7, 3),
            (1, 2, 6, 5),
        ]:
            for t in [(a, j, k), (a, k, l)]:
                obj.append("f " + " ".join(str(v + 1 + i * 8) for v in t))
    (out / "Pomiar.obj").write_text("\n".join(obj) + "\n", encoding="ascii")
    (out / "Pomiar.mtl").write_text("\n".join(mat) + "\n", encoding="ascii")


def pdf(out, project):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from model import COLORS

    faces = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    font = next((f for f in faces if Path(f).exists()), None)
    if not font:
        raise ValueError(
            "PDF wymaga Arial lub DejaVu Sans. Sprawdź listę faces w exporters.py."
        )
    pdfmetrics.registerFont(TTFont("Body", font))
    c = Canvas(str(out / "Pomiar.pdf"), pagesize=landscape(A3))

    def text(x, y, value, size=12):
        c.setFillColor("#173b38")
        c.setFont("Body", size)
        c.drawString(x, y, str(value))

    for room in project["rooms"]:
        for wall in room["walls"]:
            W, H = wall["width"], wall["height"]
            scale = min(610 / W, 575 / H)
            parts = wall.get("openings", []) + wall.get("items", [])
            for start in range(0, max(1, len(parts)), 17):
                text(45, 780, room["name"] + "  /  " + wall["name"], 16)
                text(
                    45,
                    742,
                    f"{W} × {H} mm   |   grubość {wall['depth']} mm"
                    + ("   *" if wall["estimated"] else ""),
                    20,
                )
                c.setStrokeColor("#305450")
                c.rect(45, 110, W * scale, H * scale)
                text(690, 704, "Element / wymiar w mm")
                keys = ["left", "bottom", "width", "height", "depth"]
                for j, label in enumerate(["Lewo", "Dół", "Szer.", "Wys.", "Gł."]):
                    text(890 + j * 54, 704, label, 10)
                for idx, p in enumerate(parts[start : start + 17], start + 1):
                    x, y = 45 + p["left"] * scale, 110 + p["bottom"] * scale
                    c.setFillColor("#" + COLORS.get(p.get("kind"), "e2e8eb"))
                    c.rect(x, y, p["width"] * scale, p["height"] * scale, fill=1)
                    text(x + 2, y + 2, idx, 9)
                    row = 680 - 32 * (idx - start - 1)
                    label = (
                        f"{idx}. "
                        + p.get("name", "Otwór")
                        + (" *" if p.get("estimated") else "")
                    )
                    text(
                        690,
                        row,
                        label,
                        min(11, 190 / pdfmetrics.stringWidth(label, "Body", 1)),
                    )
                    for j, key in enumerate(keys):
                        text(890 + j * 54, row, p.get(key, "—"), 10)
                text(
                    45,
                    55,
                    "Lewo i dół mierzone do krawędzi elementu.   * Wartość szacowana.   Przed wykonaniem sprawdź na miejscu.",
                )
                text(1100, 55, c.getPageNumber())
                c.showPage()
    c.save()
