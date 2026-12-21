import json, re, unicodedata
from pathlib import Path


def viewer(out, rows, meta):
    base = Path(__file__).parent / "viewer"

    def read(name):
        return (base / name).read_text(encoding="utf8")

    page = (
        read("main.html")
        .replace("AUDIT_PANEL", read("audit.html"))
        .replace("MEASURE_PANEL", read("measure.html"))
        .replace("OVERLAY_JS", read("overlay.js"))
        .replace("SCENE_JS", read("scene.js"))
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
    from reportlab.lib.pagesizes import A4, landscape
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
    c = Canvas(str(out / "Pomiar.pdf"), pagesize=landscape(A4))

    def text(x, y, value, size=10):
        c.setFillColor("#173b38")
        c.setFont("Body", size)
        c.drawString(x, y, str(value))

    for room in project["rooms"]:
        for wall in room["walls"]:
            W, H = wall["width"], wall["height"]
            scale = min(370 / W, 400 / H)
            parts = wall.get("openings", []) + wall.get("items", [])
            for start in range(0, max(1, len(parts)), 17):
                title = room["name"] + "  /  " + wall["name"]
                text(
                    30,
                    550,
                    title,
                    min(17, 780 / pdfmetrics.stringWidth(title, "Body", 1)),
                )
                text(
                    30,
                    521,
                    f"{W} × {H} mm   |   grubość {wall['depth']} mm"
                    + ("   *" if wall["estimated"] else ""),
                    14,
                )
                c.setStrokeColor("#305450")
                base = 485 - H * scale
                c.rect(30, base, W * scale, H * scale)
                text(420, 491, "Element / wymiar w mm")
                c.setLineWidth(0.5)
                c.line(420, 485, 812, 485)
                keys = ["left", "bottom", "width", "height", "depth"]
                for j, label in enumerate(["Lewo", "Dół", "Szer.", "Wys.", "Gł."]):
                    text(580 + j * 47, 491, label, 9)
                for idx, p in enumerate(parts[start : start + 17], start + 1):
                    x, y = 30 + p["left"] * scale, base + p["bottom"] * scale
                    c.setFillColor("#" + COLORS.get(p.get("kind"), "e2e8eb"))
                    c.rect(x, y, p["width"] * scale, p["height"] * scale, fill=1)
                    text(min(x + 1, 396), min(y + 1, 483), idx, 8)
                    row = 466 - 24 * (idx - start - 1)
                    label = (
                        f"{idx}. "
                        + p.get("name", "Otwór")
                        + (" *" if p.get("estimated") else "")
                    )
                    text(
                        420,
                        row,
                        label,
                        min(10, 151 / pdfmetrics.stringWidth(label, "Body", 1)),
                    )
                    for j, key in enumerate(keys):
                        text(580 + j * 47, row, p.get(key, "—"), 9)
                text(
                    30,
                    32,
                    "Lewo i dół mierzone do krawędzi elementu.   * Wartość szacowana.   Przed wykonaniem sprawdź na miejscu.",
                )
                text(790, 32, c.getPageNumber())
                c.showPage()
    c.save()


def avif_photo(path):
    from io import BytesIO
    from PIL import Image, ImageOps

    with Image.open(path, formats=("JPEG", "PNG", "WEBP", "AVIF", "HEIF")) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.info.clear()
        buf = BytesIO()
        image.save(buf, "AVIF", quality=65, speed=7, max_threads=2)
        return buf.getvalue()


def attach_photos(meta, project, folder):
    """Embed explicitly listed copies only. Never serialize paths or EXIF."""
    import base64
    from pillow_heif import register_heif_opener

    register_heif_opener()

    images = meta["images"] = []
    cache = {}

    def media(filename):
        if filename not in cache:
            path = (folder / filename).resolve()
            if path.parent != folder.resolve():
                raise ValueError("Zdjęcie poza katalogiem")
            if filename.endswith(".mp4"):
                raw = path.read_bytes()
                if raw[4:8] != b"ftyp":
                    raise ValueError("Nieprawidłowy plik MP4")
                uri = "data:video/mp4;base64," + base64.b64encode(raw).decode()
            else:
                uri = "data:image/avif;base64," + base64.b64encode(avif_photo(path)).decode()
            cache[filename] = len(images)
            images.append(uri)
        return cache[filename]

    library = meta["library"] = {}

    def photo(f):
        if isinstance(f, str):
            f = {"file": f}
        idx = media(f["file"])
        caption = f.get("caption", "")
        if caption and library.get(idx) and library[idx] != caption:
            raise ValueError("Sprzeczne podpisy tego samego zdjęcia")
        library[idx] = caption or library.get(idx, "")
        return [idx, f["x"], f["y"]] if "x" in f else [idx]

    for entry in project.get("gallery", []):
        photo(entry)

    views = iter(meta["walls"])
    for room in project["rooms"]:
        for wall in room["walls"]:
            if not wall.get("items"):
                continue
            for idx, item in zip(next(views)[5], wall["items"], strict=True):
                detail = meta["details"][idx]
                if "clip" in item:
                    detail["clip"] = media(item["clip"])
                detail["photos"] = [photo(f) for f in item.get("photos", [])]


def attach_scene(meta, folder):
    """Embed the textured model with baked light and renders prepared in Blender."""
    import base64

    root = folder.resolve()
    scene = json.loads((root / "scena.json").read_text(encoding="utf8"))
    if scene.get("version") != 1:
        raise ValueError("Nieobsługiwana wersja sceny")

    def jpeg(filename):
        path = (root / filename).resolve()
        if path.parent != root:
            raise ValueError("Plik sceny poza katalogiem")
        raw = path.read_bytes()
        if raw[:3] != b"\xff\xd8\xff":
            raise ValueError(f"Plik sceny musi być w formacie JPEG: {filename}")
        return "data:image/jpeg;base64," + base64.b64encode(raw).decode()

    unknown = {p["tex"] for p in scene["parts"] if p["tex"]} - scene["textures"].keys()
    if unknown:
        raise ValueError("Brak tekstur sceny: " + ", ".join(sorted(unknown)))
    images = meta.setdefault("images", [])
    meta["renders"] = []
    for entry in scene.get("renders", []):
        meta["renders"].append([len(images), entry["caption"]])
        images.append(jpeg(entry["file"]))
    meta["scene"] = dict(
        light=jpeg(scene["light"]),
        lightMax=scene["lightMax"],
        textures={k: jpeg(f) for k, f in scene["textures"].items()},
        parts=scene["parts"],
    )
