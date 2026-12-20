"""Convert local wall elevations into axis-aligned boxes, in millimetres."""

import json
import math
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


PROFILE = {
    "width": "Szerokość wnęki",
    "plumb": "Odchylenie od pionu",
    "bow": "Wybrzuszenie",
    "floor": "Poziom posadzki",
    "ceiling": "Wysokość sufitu",
    "angle": "Kąt narożnika",
    "diagonal": "Przekątna",
}
LABELS = {
    "x": "X",
    "z": "Z",
    "left": "Od lewej",
    "bottom": "Od posadzki",
    "width": "Szerokość",
    "height": "Wysokość",
    "depth": "Głębokość",
}


def statuses(part):
    fields = ("left", "bottom") if "kind" in part else ("x", "z")
    keys = (*fields, "width", "height", "depth")
    given = part.get("status", {})
    if given.keys() - set(keys):
        raise ValueError(f"{part['name']}: niewłaściwe pole statusu")
    default = "unknown" if part["estimated"] else "read"
    result = {key: given.get(key, default) for key in keys}
    if not part["estimated"] and "estimated" in result.values():
        raise ValueError(f"{part['name']}: ustaw estimated na true")
    return result


def profile_text(profile):
    kind, samples = profile["kind"], profile["samples"]
    if len({x for x, _ in samples}) != len(samples):
        raise ValueError("Powtórzona pozycja w profilu")
    values = [v for _, v in samples]
    if kind in ("width", "ceiling", "diagonal", "angle") and min(values) <= 0:
        raise ValueError("Wymiar musi być dodatni")
    if kind == "angle" and max(values) >= 360:
        raise ValueError("Kąt poza zakresem")
    unit = "°" if kind == "angle" else " mm"
    label = (PROFILE[kind] + " " + profile.get("name", "")).strip()
    pos = "wys." if kind in ("width", "plumb", "angle") else "od lewej"
    if kind == "diagonal":
        pos = "nr"

    def point(sample):
        x, v = sample
        return f"{v:g}{unit} ({pos} {x:g}{'' if pos == 'nr' else ' mm'})"

    low = min(samples, key=lambda pair: pair[1])
    summary = f"{label} · min. {point(low)}, maks. {max(values):g}{unit}, różnica {round(max(values) - min(values), 6):g}{unit}"
    if kind == "angle":
        summary += f", maks. odchylenie od 90° {max(abs(v - 90) for v in values):g}°"
    issue = min(values) != max(values)
    if kind in ("plumb", "bow", "angle"):
        issue = any(v != (90 if kind == "angle" else 0) for v in values)
    return summary + " · " + " / ".join(map(point, sorted(samples))), issue


def build(project):
    details, report = {}, []

    def log(text, issue=False, item=None):
        report.append({"text": text, "issue": issue, "item": item})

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
        corners = []
        for wall in room["walls"]:
            axis = {"+x": 2, "-x": -2, "+z": 4, "-z": -4}[wall["direction"]]
            dx, dz = {2: (1, 0), -2: (-1, 0), 4: (0, 1), -4: (0, -1)}[axis]
            X, Z = wall["x"], wall["z"]

            title = name + " · " + wall["name"]
            corners.append(((X, Z), (X + dx * wall["width"], Z + dz * wall["width"])))
            wall_status = statuses(wall)
            if "segments" in wall:
                total = sum(wall["segments"])
                delta = round(total - wall["width"], 6)
                diff = f"{delta:+g}".replace("-", "−")
                log(
                    f"{title} · suma {total:g} mm, ściana {wall['width']:g} mm, różnica {diff} mm",
                    bool(delta),
                )
            for profile in wall.get("profiles", []):
                text, issue = profile_text(profile)
                log(title + " · " + text, issue)
            for n, opening in enumerate(wall.get("openings", []), 1):
                if opening.get("estimated") or wall["estimated"]:
                    log(f"{title} · otwór {n} · sprawdź pozycję i rozmiar", True)
            pieces, ids = panels(wall), []
            for part in [wall, *wall.get("items", [])]:
                status = wall_status if part is wall else statuses(part)
                idx = None
                label = title
                if part is not wall:
                    idx = len(data) + len(pieces) + len(ids)
                    ids.append(idx)
                    label += " · " + part["name"]
                    details[idx] = {"status": status, "wall": wall_status}
                for key, state in status.items():
                    if state in ("estimated", "check", "unknown"):
                        log(
                            f"{label} · {LABELS[key]} {part[key]:g} mm · "
                            + {
                                "estimated": "szacunek",
                                "check": "do sprawdzenia",
                                "unknown": "brak pewności",
                            }[state],
                            True,
                            idx,
                        )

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

            for piece in pieces:
                box(wall["name"], "dfded7", piece, -wall["depth"])
            for item in wall.get("items", []):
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
        if room.get("closed"):
            for wall, (_, end), (start_next, _) in zip(
                room["walls"], corners, corners[1:] + corners[:1]
            ):
                gap = round(math.dist(end, start_next), 6)
                log(
                    f"{name} · Obrys po ścianie {wall['name']} · przerwa {gap:g} mm",
                    bool(gap),
                )
        boxes = data[start:]
        locations.append(
            [
                (min(r[j] for r in boxes) + max(r[j] + r[j + 3] for r in boxes)) / 2
                for j in (2, 4)
            ]
        )
    return data, dict(
        names=names, walls=views, locations=locations, details=details, report=report
    )
