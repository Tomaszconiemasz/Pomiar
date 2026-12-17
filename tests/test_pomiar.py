import json
from pypdf import PdfReader
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from jsonschema import ValidationError
from model import build
from exporters import viewer, pro100, pdf


class Tests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(Path("examples/demo.json").read_text(encoding="utf8"))
        self.wall = self.p["rooms"][0]["walls"][0]

    def test_pdf_a4(self):
        with TemporaryDirectory() as tmp:
            pdf(Path(tmp), self.p)
            pages = PdfReader(Path(tmp) / "Pomiar.pdf").pages
            self.assertEqual(len(pages), 4)
            for page in pages:
                self.assertAlmostEqual(
                    float(page.mediabox.width) * 25.4 / 72, 297, places=2
                )
                self.assertAlmostEqual(
                    float(page.mediabox.height) * 25.4 / 72, 210, places=2
                )

    def test_directions(self):
        for direction, expected in [
            ("+x", (450, 0, 150, 16)),
            ("-x", (-600, -16, 150, 16)),
            ("+z", (-16, 450, 16, 150)),
            ("-z", (0, -600, 16, 150)),
        ]:
            self.wall["direction"] = direction
            rows, meta = build(self.p)
            g = rows[meta["walls"][0][5][0]]
            self.assertEqual((g[2], g[4], g[5], g[7]), expected)
            self.assertEqual(g[3], 1060)

    def test_bounds(self):
        self.wall["items"][0]["left"] = 3550
        with self.assertRaises(ValueError):
            build(self.p)

    def test_opening(self):
        self.wall["openings"] = [dict(left=0, bottom=0, width=700, height=2000)]
        with self.assertRaises(ValueError):
            build(self.p)
        self.wall["items"] = []
        rows, _ = build(self.p)
        area = sum(r[5] * r[6] for r in rows if r[0] == "Zlew")
        self.assertEqual(area, 3600 * 2600 - 700 * 2000)

    def test_schema(self):
        self.wall["width"] = -1
        with self.assertRaises(ValidationError):
            build(self.p)

    def test_export(self):
        self.wall["items"][0]["note"] = "</script><script>unexpected()"
        self.wall["items"][0]["source"] = "private-source"
        rows, meta = build(self.p)
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            viewer(out, rows, meta)
            pro100(out, rows)
            page = (out / "Pomiar.html").read_text(encoding="utf8")
            self.assertNotIn("private-source", page)
            self.assertNotIn("<script>unexpected()", page)
            obj = (out / "Pomiar.obj").read_text().splitlines()
            mats = (out / "Pomiar.mtl").read_text().splitlines()
            self.assertEqual(
                [s[7:] for s in obj if s.startswith("usemtl ")],
                [s[7:] for s in mats if s.startswith("newmtl ")],
            )
            self.assertEqual(sum(s.startswith("f ") for s in obj), 13 * 12)
            self.assertEqual(
                min(float(s.split()[2]) for s in obj if s.startswith("v ")), 0
            )
