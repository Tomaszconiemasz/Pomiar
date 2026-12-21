import json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from exporters import attach_scene, viewer
from model import build


class SceneTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name in ("light.jpg", "wall.jpg", "render.jpg"):
            (self.folder / name).write_bytes(b"\xff\xd8\xff" + name.encode())
        part = dict(name="Ściana", tex="wall", color=None, pos="", uv="", light="", index="")
        self.scene = dict(
            version=1,
            light="light.jpg",
            lightMax=2,
            textures={"wall": "wall.jpg"},
            parts=[part],
            renders=[{"file": "render.jpg", "caption": "Widok"}],
        )
        self.rows, self.meta = build(
            json.loads((ROOT / "examples/demo.json").read_text(encoding="utf8"))
        )

    def attach(self):
        (self.folder / "scena.json").write_text(json.dumps(self.scene), encoding="utf8")
        attach_scene(self.meta, self.folder)

    def test_embedded(self):
        self.meta["images"] = ["photo"]
        self.attach()
        self.assertEqual(self.meta["renders"], [[1, "Widok"]])
        self.assertTrue(self.meta["scene"]["textures"]["wall"].startswith("data:image/jpeg"))
        viewer(self.folder, self.rows, self.meta)
        page = (self.folder / "Pomiar.html").read_text(encoding="utf8")
        self.assertNotIn("SCENE_JS", page)
        self.assertNotIn(str(self.folder), page)
        self.assertNotIn("light.jpg", page)

    def test_rejected(self):
        for change in (
            {"version": 2},
            {"light": "../light.jpg"},
            {"light": "scena.json"},
            {"textures": {}},
        ):
            original = dict(self.scene)
            self.scene.update(change)
            with self.subTest(change), self.assertRaises((ValueError, OSError)):
                self.attach()
            self.scene = original


if __name__ == "__main__":
    unittest.main()
