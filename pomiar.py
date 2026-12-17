# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.21,<5", "reportlab>=4.2,<5"]
# ///
import argparse, json, math, sys
from pathlib import Path
from jsonschema import ValidationError
from model import build
from exporters import viewer, pro100, pdf


def number(s):
    v = float(s)
    if not math.isfinite(v):
        raise ValueError("Nieprawidłowa liczba")
    return v


def main():
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Pomiar — HTML, OBJ + MTL i opcjonalnie PDF A3"
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("output"))
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        project = json.loads(
            args.input.read_text(encoding="utf-8-sig"),
            parse_constant=number,
            parse_float=number,
        )
        rows, meta = build(project)
        print(
            f"{len(project['rooms'])} pomieszczeń, {sum(r[3] >= 0 for r in rows)} brył PRO100"
        )
        for room in project["rooms"]:
            for wall in room["walls"]:
                for part in [wall, *wall.get("items", [])]:
                    if part["estimated"]:
                        print("Szacunek:", room["name"], wall["name"], part["name"])
        if args.check:
            return
        out = args.output
        out.mkdir(parents=True, exist_ok=True)
        viewer(out, rows, meta)
        pro100(out, rows)
        if args.pdf:
            pdf(out, project)
        print(out.resolve())
    except ValidationError as e:
        parser.error(f"{e.json_path}: {e.message}")
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
