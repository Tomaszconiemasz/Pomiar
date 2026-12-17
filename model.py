"""Convert local wall elevations into axis-aligned boxes, in millimetres."""

import json
from pathlib import Path
import jsonschema

COLORS = dict(
    electric="f7af24",
    water="218bd3",
    hot="d84a36",
    drain="526674",
    vent="12ac97",
    fixture="ae80c6",
    other="aaaaa2",
)


def rect(part):
    x, y = part["left"], part["bottom"]
    return x, y, x + part["width"], y + part["height"]


def overlaps(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def panels(wall):
    pieces = [(0, 0, wall["width"], wall["height"])]
    holes = []
    for part in wall.get("openings", []) + wall.get("items", []):
        a, b, c, d = rect(part)
        if (
            c > wall["width"]
            or d > wall["height"]
            or any(overlaps((a, b, c, d), h) for h in holes)
        ):
            raise ValueError(
                f"{wall['name']}: poza ścianą lub kolizja z otworem: {part}"
            )
        if "kind" in part:
            continue
        holes.append((a, b, c, d))
        remaining = []
        for x, y, u, v in pieces:
            if not overlaps((x, y, u, v), (a, b, c, d)):
                remaining.append((x, y, u, v))
                continue
            l, r = max(a, x), min(c, u)
            for box in [(x, y, l, v), (r, y, u, v), (l, y, r, b), (l, d, r, v)]:
                if box[0] < box[2] and box[1] < box[3]:
                    remaining.append(box)
        pieces = remaining
    if not pieces:
        raise ValueError("Otwór zajmuje całą ścianę")
    return pieces


def build(project):
    schema = json.loads(
        Path(__file__).with_name("schema.json").read_text(encoding="utf8")
    )
    jsonschema.validate(project, schema)
    data, views, locations, names = [], [], [], ["Całość"]
    for k, room in enumerate(project["rooms"], 1):
        name = room["name"]
        if name in names:
            raise ValueError("Powtórzona nazwa: " + name)
        names.append(name)
        start = len(data)
        for x, z, w, d in room.get("floors", []):
            data.append([name, "dec29e", x, -30, z, w, 30, d, "", k, False])
        for wall in room["walls"]:
            axis = {"+x": 2, "-x": -2, "+z": 4, "-z": -4}[wall["direction"]]
            dx, dz = {2: (1, 0), -2: (-1, 0), 4: (0, 1), -4: (0, -1)}[axis]
            X, Z = wall["x"], wall["z"]

            def box(label, color, bounds, depth, note="", estimated=False):
                a, b, c, d = bounds
                x, z = X + a * dx, Z + a * dz
                u, v = X + c * dx - depth * dz, Z + c * dz + depth * dx
                data.append(
                    [
                        label,
                        color,
                        min(x, u),
                        b,
                        min(z, v),
                        abs(u - x),
                        d - b,
                        abs(v - z),
                        note,
                        k,
                        estimated,
                    ]
                )

            for piece in panels(wall):
                box(wall["name"], "dfded7", piece, -wall["depth"])
            ids = []
            for item in wall.get("items", []):
                ids.append(len(data))
                approx = item["estimated"] or wall["estimated"]
                note = ("Pomiar częściowo szacowany. " if approx else "") + item.get(
                    "note", ""
                )
                box(
                    item["name"],
                    COLORS[item["kind"]],
                    rect(item),
                    item["depth"],
                    note,
                    approx,
                )
            if ids:
                views.append(
                    [
                        name + " · " + wall["name"],
                        axis,
                        X if dx else Z,
                        wall["width"],
                        wall["height"],
                        ids,
                    ]
                )
        boxes = data[start:]
        locations.append(
            [
                (min(r[j] for r in boxes) + max(r[j] + r[j + 3] for r in boxes)) / 2
                for j in (2, 4)
            ]
        )
    return data, dict(names=names, walls=views, locations=locations)
