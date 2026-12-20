import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from model import build


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.project = json.loads(Path("examples/demo.json").read_text(encoding="utf8"))
        self.room = self.project["rooms"][0]
        self.wall = self.room["walls"][0]

    def test_control(self):
        self.wall["segments"] = [1000, 2599]
        self.room["closed"] = True
        report = build(self.project)[1]["report"]
        self.assertTrue(any("−1 mm" in r["text"] and r["issue"] for r in report))
        self.assertTrue(any("Obrys" in r["text"] and r["issue"] for r in report))

    def test_profile(self):
        self.wall["profiles"] = [
            {"kind": "width", "samples": [[0, 2004], [900, 1998], [2500, 1989]]}
        ]
        report = build(self.project)[1]["report"]
        self.assertTrue(
            any(
                "1989 mm" in r["text"]
                and "15 mm" in r["text"]
                and "2500 mm" in r["text"]
                for r in report
            )
        )

    def test_status(self):
        item = self.wall["items"][0]
        item["status"] = {"left": "verified", "depth": "estimated"}
        meta = build(self.project)[1]
        entry = meta["details"][meta["walls"][0][5][0]]
        self.assertEqual(entry["status"]["left"], "verified")
        self.assertEqual(entry["status"]["bottom"], "unknown")

    def test_photo(self):
        from PIL import Image

        from exporters import attach_photos

        self.wall["photos"] = ["wall.jpg"]
        self.wall["items"][0]["photos"] = ["D2.jpg", "D3.jpg"]
        meta = build(self.project)[1]
        self.assertNotIn("D2.jpg", json.dumps(meta))
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            Image.new("RGB", (20, 20)).save(folder / "D2.jpg")
            Image.new("RGB", (30, 30)).save(folder / "D3.jpg")
            attach_photos(meta, self.project, folder)
            ids = meta["walls"][0][5]
            self.assertEqual(len(meta["images"]), 2)
            self.assertEqual(meta["details"][ids[0]]["photos"], [[0], [1]])
            self.assertEqual(meta["details"][ids[1]]["photos"], [])
            self.assertNotIn("context", meta["details"][ids[0]])
            self.assertTrue(meta["images"][0].startswith("data:image/avif;base64,"))
            self.assertNotIn("D2.jpg", json.dumps(meta))

    def test_library_and_point_captions(self):
        from PIL import Image
        from exporters import attach_photos

        self.project["gallery"] = [{"file": "plan.png", "caption": "Szkic"}, "point.png"]
        self.wall["items"][0]["photos"] = [
            {"file": "point.png", "caption": "Wysokość", "x": 10, "y": 20}
        ]
        meta = build(self.project)[1]
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ["plan.png", "point.png", "excluded.png"]:
                Image.new("RGB", (32, 32)).save(folder / name)
            attach_photos(meta, self.project, folder)
            self.assertEqual(len(meta["images"]), 2)
            self.assertEqual(meta["library"], {0: "Szkic", 1: "Wysokość"})
            idx = meta["walls"][0][5][0]
            self.assertEqual(meta["details"][idx]["photos"], [[1, 10, 20]])
            self.assertNotIn("plan.png", json.dumps(meta))
            self.project["gallery"][1] = {"file": "point.png", "caption": "Poziom"}
            with self.assertRaises(ValueError):
                attach_photos(meta, self.project, folder)

    def test_incomplete_marker(self):
        from jsonschema import ValidationError

        self.project["gallery"] = [{"file": "a.png", "x": 42}]
        with self.assertRaises(ValidationError):
            build(self.project)

    def test_avif_gallery_inputs(self):
        import base64
        from io import BytesIO

        from PIL import Image
        from pillow_heif import register_heif_opener

        from exporters import attach_photos

        register_heif_opener()
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = ["a.JPEG", "b.png", "c.WebP", "d.AVIF", "e.HEIC", "f.heif"]
            for name in files:
                Image.new("RGB", (64, 48), "orange").save(folder / name)
            originals = [(folder / f).read_bytes() for f in files]
            self.wall["items"][0]["photos"] = files
            self.wall["items"][1]["photos"] = [{"file": files[0], "x": 10, "y": 20}]
            meta = build(self.project)[1]
            attach_photos(meta, self.project, folder)
            self.assertEqual(len(meta["images"]), len(files))
            self.assertEqual(meta["details"][meta["walls"][0][5][1]]["photos"], [[0, 10, 20]])
            for uri in meta["images"]:
                header, data = uri.split(",", 1)
                self.assertEqual(header, "data:image/avif;base64")
                with Image.open(BytesIO(base64.b64decode(data))) as image:
                    image.load()
                    self.assertEqual(image.format, "AVIF")
                    self.assertEqual(image.size, (64, 48))
            self.assertEqual(originals, [(folder / f).read_bytes() for f in files])

    def test_legacy_and_matching_sum(self):
        item = self.wall["items"][0]
        item.pop("status", None)
        self.wall["segments"] = [900, 2700]
        meta = build(self.project)[1]
        self.assertFalse(meta["report"][0]["issue"])
        self.assertEqual(
            set(meta["details"][meta["walls"][0][5][0]]["status"].values()), {"unknown"}
        )

    def test_unsafe_path(self):
        from jsonschema import ValidationError

        self.wall["items"][0]["photos"] = ["../private.jpg"]
        with self.assertRaises(ValidationError):
            build(self.project)

    def test_bad_profile(self):
        self.wall["profiles"] = [{"kind": "floor", "samples": [[0, 0], [0, 2]]}]
        with self.assertRaises(ValueError):
            build(self.project)

    def test_invalid_status(self):
        self.wall["items"][0]["status"] = {"depth": "estimated"}
        self.wall["items"][0]["estimated"] = False
        with self.assertRaises(ValueError):
            build(self.project)
