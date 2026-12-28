#!/usr/bin/env python3
"""Sun, distance and map-link helper. Standard library only, no network, writes nothing.

Commands
  sun         where the sun is for a place, date and time (local or UTC)
  when        the reverse: which dates and times fit the sun seen in a photo
  bearing     compass direction of something in the frame, from the camera heading
  between     distance and direction between two points
  links       ready map links: name search, Street View, satellite, OpenStreetMap
  osm-query   OpenStreetMap query for a shop name and/or things near each other
  triangulate rough position from a road sign that lists distances to two towns
  find-camera where the photo was taken from, using landmarks whose map position is known
  state-check India: does a map hit agree with the plates, PIN, GSTIN, phone code and script in the photo
  read-link   coordinates and heading from a pasted map link
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from typing import Any
from urllib.parse import quote, quote_plus, unquote_plus
from zoneinfo import ZoneInfo

EARTH_KM = 6371.0088
DIRS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
OSM_TAGS = {
    "pharmacy": '["amenity"="pharmacy"]', "school": '["amenity"="school"]', "hospital": '["amenity"="hospital"]',
    "fuel": '["amenity"="fuel"]', "bank": '["amenity"="bank"]', "atm": '["amenity"="atm"]',
    "cafe": '["amenity"="cafe"]', "restaurant": '["amenity"="restaurant"]',
    "church": '["amenity"="place_of_worship"]["religion"="christian"]',
    "mosque": '["amenity"="place_of_worship"]["religion"="muslim"]',
    "hindu_temple": '["amenity"="place_of_worship"]["religion"="hindu"]',
    "gurudwara": '["amenity"="place_of_worship"]["religion"="sikh"]',
    "railway": '["railway"~"^(rail|light_rail|tram)$"]', "station": '["railway"="station"]',
    "level_crossing": '["railway"="level_crossing"]', "roundabout": '["junction"="roundabout"]',
    "bridge": '["bridge"]["highway"]', "river": '["waterway"="river"]', "canal": '["waterway"="canal"]',
    "park": '["leisure"="park"]', "supermarket": '["shop"="supermarket"]',
    "water_tower": '["man_made"="water_tower"]', "chimney": '["man_made"="chimney"]',
    "mast": '["man_made"~"^(mast|tower)$"]', "bus_station": '["amenity"="bus_station"]',
}


# India: number plate code, GST code and main sign scripts for each state.
STATES = {
    "Andaman and Nicobar": ("AN", "35", "devanagari bengali"), "Andhra Pradesh": ("AP", "37 28", "telugu"),
    "Arunachal Pradesh": ("AR", "12", "latin"), "Assam": ("AS", "18", "assamese bengali"),
    "Bihar": ("BR", "10", "devanagari"), "Chandigarh": ("CH", "04", "devanagari gurmukhi"),
    "Chhattisgarh": ("CG", "22", "devanagari"), "Dadra, Daman and Diu": ("DD DN", "26 25", "gujarati devanagari"),
    "Delhi": ("DL", "07", "devanagari gurmukhi urdu"), "Goa": ("GA", "30", "devanagari"),
    "Gujarat": ("GJ", "24", "gujarati"), "Haryana": ("HR", "06", "devanagari"),
    "Himachal Pradesh": ("HP", "02", "devanagari"), "Jammu and Kashmir": ("JK", "01", "urdu devanagari"),
    "Jharkhand": ("JH", "20", "devanagari"), "Karnataka": ("KA", "29", "kannada"), "Kerala": ("KL", "32", "malayalam"),
    "Ladakh": ("LA", "38", "tibetan urdu"), "Lakshadweep": ("LD", "31", "malayalam"),
    "Madhya Pradesh": ("MP", "23", "devanagari"), "Maharashtra": ("MH", "27", "devanagari"),
    "Manipur": ("MN", "14", "bengali meitei"), "Meghalaya": ("ML", "17", "latin"), "Mizoram": ("MZ", "15", "latin"),
    "Nagaland": ("NL", "13", "latin"), "Odisha": ("OD OR", "21", "odia"), "Puducherry": ("PY", "34", "tamil"),
    "Punjab": ("PB", "03", "gurmukhi"), "Rajasthan": ("RJ", "08", "devanagari"), "Sikkim": ("SK", "11", "devanagari"),
    "Tamil Nadu": ("TN", "33", "tamil"), "Telangana": ("TG TS", "36", "telugu urdu"),
    "Tripura": ("TR", "16", "bengali"), "Uttar Pradesh": ("UP", "09", "devanagari urdu"),
    "Uttarakhand": ("UK UA", "05", "devanagari"), "West Bengal": ("WB", "19", "bengali"),
}
# First digits of a PIN code. The longest match wins. Two codes mean the area is shared.
PIN_AREAS = {
    "DL": "11", "HR": "12 13", "PB": "14 15", "PB CH": "16", "HP": "17", "JK": "18 19", "LA": "194",
    "UP": "20 21 22 23 24 25 26 27 28", "UP UK": "244 246 247 262", "UK": "248 249 263",
    "RJ": "30 31 32 33 34", "GJ": "36 37 38 39", "GJ DD": "362 396", "MH": "40 41 42 43 44", "GA": "403",
    "MP": "45 46 47 48", "CG": "49", "TG": "50", "AP": "51 52 53", "AP PY": "533", "KA": "56 57 58 59",
    "TN": "60 61 62 63 64", "TN PY": "605 607 609", "KL": "67 68 69", "KL PY": "673", "KL LD": "682",
    "WB": "70 71 72 73 74", "SK": "737", "AN": "744", "OD": "75 76 77", "AS": "78", "AR": "790 791 792",
    "ML": "793 794", "MN": "795", "MZ": "796", "NL": "797 798", "TR": "799", "BR": "80 81 82 84 85", "BR JH": "813",
    "JH": "814 815 816 822 825 826 827 828 829 83",
}
PHONE_AREAS = {
    "DL": "011", "HR": "0124 0129 0130 0180 0184 01262", "UP": "0120 0121 0522 0512 0562", "PB CH HR": "0172",
    "PB": "0161 0181 0183", "HP": "0177", "UK": "0135", "RJ": "0141 0291 0294", "MH": "022 020 0712", "GJ": "079 0261 0265",
    "GA": "0832", "MP": "0731 0755 0751 0761", "CG": "0771", "KA": "080", "TN": "044 0422", "TG": "040", "AP": "0866 0891",
    "KL": "0471 0484", "WB": "033", "OD": "0674", "BR": "0612", "JH": "0651 0657", "AS": "0361",
}


def fail(msg: str) -> None:
    sys.exit(f"Error: {msg}")


def show(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def compass(deg: float) -> str:
    return DIRS[int(((deg % 360) + 22.5) // 45) % 8]


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception:
        fail(f"unknown time zone {name!r}. Use a name like Asia/Kolkata.")
    raise AssertionError


def point(raw: str) -> tuple[float, float]:
    try:
        lat, lon = (float(v) for v in raw.split(","))
    except ValueError:
        fail(f"point must be lat,lon, got: {raw}")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        fail(f"not a valid lat,lon: {raw}")
    return lat, lon


def sun_position(lat: float, lon: float, when: dt.datetime) -> tuple[float, float]:
    """(elevation, azimuth) in degrees. NOAA equations, geometric, no refraction."""
    t = when.astimezone(dt.timezone.utc)
    hour = t.hour + t.minute / 60 + t.second / 3600
    days = 366 if t.year % 4 == 0 and (t.year % 100 or t.year % 400 == 0) else 365
    g = 2 * math.pi / days * (t.timetuple().tm_yday - 1 + (hour - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    ha = math.radians(((hour * 60 + eqt + 4 * lon) % 1440) / 4 - 180)
    la = math.radians(lat)
    elev = math.asin(max(-1, min(1, math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha))))
    az = math.atan2(-math.cos(dec) * math.sin(ha),
                    math.sin(dec) * math.cos(la) - math.cos(dec) * math.sin(la) * math.cos(ha))
    return math.degrees(elev), math.degrees(az) % 360


def cmd_sun(a: argparse.Namespace) -> None:
    lat, lon = point(a.at)
    if bool(a.time) == bool(a.time_utc):
        fail("give either --time with --tz, or --time-utc")
    if a.time and not a.tz:
        fail("--time is local time, so --tz is needed, e.g. --tz Asia/Kolkata")
    try:
        naive = dt.datetime.strptime(f"{a.date} {a.time or a.time_utc}", "%Y-%m-%d %H:%M")
    except ValueError:
        fail("use --date YYYY-MM-DD and a time as HH:MM")
    when = naive.replace(tzinfo=zone(a.tz) if a.time else dt.timezone.utc)
    elev, az = sun_position(lat, lon, when)
    show({
        "when": when.isoformat(), "sun_height_deg": round(elev, 1), "sun_direction_deg": round(az, 1),
        "sun_is_in": compass(az), "shadows_point": f"{round((az + 180) % 360, 1)} ({compass(az + 180)})",
        "shadow_length_per_1m": round(1 / math.tan(math.radians(elev)), 2) if elev > 0.5 else None,
        "daylight": elev > 0,
    })


def cmd_when(a: argparse.Namespace) -> None:
    lat, lon = point(a.at)
    tz = zone(a.tz)
    if a.azimuth is None and a.height is None and a.shadow_ratio is None:
        fail("give at least one of --azimuth, --height or --shadow-ratio (shadow length divided by object height)")
    height = a.height
    if a.shadow_ratio is not None:
        if a.shadow_ratio <= 0:
            fail("--shadow-ratio must be above 0")
        height = math.degrees(math.atan(1 / a.shadow_ratio))
    if a.date:
        try:
            dates = [dt.date.fromisoformat(a.date)]
        except ValueError:
            fail("use --date YYYY-MM-DD")
    else:
        if not 1 <= a.year <= 9999:
            fail("--year must be between 1 and 9999")
        dates = [dt.date(a.year, m, d) for m in range(1, 13) for d in (1, 15)]
    found = []
    for day in dates:
        hits = []
        for minute in range(0, 1440, 5):
            t = dt.datetime(day.year, day.month, day.day, minute // 60, minute % 60, tzinfo=tz)
            elev, az = sun_position(lat, lon, t)
            if elev <= 0:
                continue
            if a.azimuth is not None and abs((az - a.azimuth + 180) % 360 - 180) > a.tolerance:
                continue
            if height is not None and abs(elev - height) > a.height_tolerance:
                continue
            hits.append((minute, elev))
        runs: list[list[tuple[int, float]]] = []
        for hit in hits:
            if runs and hit[0] - runs[-1][-1][0] == 5:
                runs[-1].append(hit)
            else:
                runs.append([hit])
        for run in runs:
            hhmm = [f"{m // 60:02d}:{m % 60:02d}" for m in (run[0][0], run[-1][0])]
            heights = [e for _, e in run]
            found.append({"date": day.isoformat(), "local_time": f"{hhmm[0]} to {hhmm[1]}",
                          "sun_height_deg": f"{min(heights):.0f} to {max(heights):.0f}"})
    show({
        "matches": found,
        "note": "Sun alone never gives one date: every position repeats about the same number of days before and "
                "after a solstice. Combine with clothing, crops, leaves, posters and dated map imagery."
                if found else "Nothing fits. The place, the camera heading or the shadow measurement is probably wrong.",
    })


def cmd_bearing(a: argparse.Namespace) -> None:
    half = a.width / 2
    if not (10 <= a.fov <= 140) or not (0 <= a.x <= a.width):
        fail("--fov must be 10 to 140 degrees and --x must lie inside --width")
    off = math.degrees(math.atan((a.x - half) / (half / math.tan(math.radians(a.fov / 2)))))
    deg = (a.heading + off) % 360
    show({"bearing_deg": round(deg, 1), "direction": compass(deg), "offset_from_centre_deg": round(off, 1),
          "note": "Phone main cameras are about 65 to 75 degrees wide held sideways, 50 to 55 held upright. Cropped photos are narrower."})


def gap(p: tuple[float, float], q: tuple[float, float]) -> tuple[float, float]:
    la1, lo1, la2, lo2 = map(math.radians, (*p, *q))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return 2 * EARTH_KM * math.asin(math.sqrt(h)), math.degrees(math.atan2(y, x)) % 360


def cmd_between(a: argparse.Namespace) -> None:
    km, deg = gap(point(a.a), point(a.b))
    show({"distance_m": round(km * 1000, 1), "bearing_deg": round(deg, 1), "direction": compass(deg)})


def cmd_links(a: argparse.Namespace) -> None:
    lat, lon = point(a.at)
    out = {}
    for name in a.query or []:
        out[f"search: {name}"] = f"https://www.google.com/maps/search/{quote_plus(name)}/@{lat},{lon},{a.zoom}z?hl=en"
    out["street_view"] = ("https://www.google.com/maps/@?api=1&map_action=pano"
                          f"&viewpoint={lat},{lon}&heading={a.heading % 360:g}&pitch=5&fov=80")
    out["satellite"] = f"https://www.google.com/maps/@{lat},{lon},150m/data=!3m1!1e3"
    out["mapillary"] = f"https://www.mapillary.com/app/?lat={lat}&lng={lon}&z=17"
    out["openstreetmap"] = f"https://www.openstreetmap.org/#map=18/{lat}/{lon}"
    show(out)


def ql(text: str) -> str:
    """Escape user text for a quoted Overpass regex."""
    for ch in "\\.^$*+?()[]{}|":
        text = text.replace(ch, "\\" + ch)
    return text.replace("\\", "\\\\").replace('"', '\\"')


def cmd_osm(a: argparse.Namespace) -> None:
    if not a.name and not a.near:
        fail("give --name for a shop or place name, --near for feature types, or both")
    unknown = [n for n in a.near or [] if n not in OSM_TAGS]
    if unknown:
        fail(f"unknown feature {', '.join(unknown)}. Known: {', '.join(sorted(OSM_TAGS))}")
    head = "[out:json][timeout:60];"
    if a.around:
        lat, lon = point(a.around)
        scope = f"(around:{a.km * 1000:.0f},{lat},{lon})"
    elif a.area:
        # Exact names use the index. A regex here would scan every area on Earth and time out.
        town = a.area.strip().replace("\\", "").replace('"', "")
        options = "".join(f'area["{key}"="{val}"]["boundary"="administrative"];'
                          for key in ("name:en", "name") for val in (town, f"{town} District"))
        head += f"\n({options})->.zone;"
        scope = "(area.zone)"
    else:
        fail("give --area NAME or --around lat,lon with --km")
    # Every part must be within reach of the first one, so the result is one cluster, not a chain.
    parts = [f'[~"^(name|name:.*|alt_name|brand|operator)$"~"{ql(n)}",i]' for n in a.name or []]
    parts += [OSM_TAGS[n] for n in a.near or []]
    lines = [head, f"nwr{parts[0]}{scope}->.p0;"]
    for i, tag in enumerate(parts[1:], start=1):
        lines.append(f"nwr{tag}(around.p0:{a.radius})->.p{i};")
        lines.append(f"nwr.p0(around.p{i}:{a.radius})->.p0;")
    lines.append(".p0 out tags center 60;")
    query = "\n".join(lines)
    show({"query": query, "open": f"https://overpass-turbo.eu/?Q={quote(query)}&R",
          "note": "Small shops are often missing from OpenStreetMap in India and much of Asia and Africa. "
                  "No result here is not evidence against a place."})


def cmd_triangulate(a: argparse.Namespace) -> None:
    def parse(raw: str) -> tuple[tuple[float, float], float]:
        try:
            lat, lon, km = raw.split(",")
            return point(f"{lat},{lon}"), float(km)
        except ValueError:
            fail(f"use lat,lon,km, got: {raw}")
        raise AssertionError

    (p1, d1), (p2, d2) = parse(a.p1), parse(a.p2)
    base, course = gap(p1, p2)
    if base < 0.1:
        fail("the two towns are the same place")
    out = []
    for detour in (1.0, 1.1, 1.2, 1.3, 1.4):
        r1, r2 = d1 / detour, d2 / detour
        if r1 + r2 < base or abs(r1 - r2) > base:
            continue
        along = (r1 * r1 - r2 * r2 + base * base) / (2 * base)
        off = math.degrees(math.atan2(math.sqrt(max(0.0, r1 * r1 - along * along)), along))
        row = {"road_is_longer_by": f"{(detour - 1) * 100:.0f}%"}
        for side, sign in (("left", -1), ("right", 1)):
            la, lo, brg, d = math.radians(p1[0]), math.radians(p1[1]), math.radians(course + sign * off), r1 / EARTH_KM
            la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(brg))
            lo2 = lo + math.atan2(math.sin(brg) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
            row[side] = f"{math.degrees(la2):.4f},{math.degrees(lo2):.4f}"
        out.append(row)
    show({
        "straight_line_between_towns_km": round(base, 1), "candidates": out,
        "note": "Road signs give driving distance, so the true spot is usually in the 10 to 30% rows. "
                "Follow a road that joins both towns near these points." if out else
                "These distances cannot meet. If both towns are on one road, the photo is on that road: "
                "measure along it instead. Otherwise recheck the town names, since many repeat.",
    })


def cmd_find_camera(a: argparse.Namespace) -> None:
    marks = []
    for raw in a.landmark:
        try:
            lat, lon, x = raw.split(",")
            marks.append((*point(f"{lat},{lon}"), float(x)))
        except ValueError:
            fail(f"a landmark is lat,lon,x where x is its pixel column, got: {raw}")
    if not 10 <= a.fov <= 140 or any(not 0 <= m[2] <= a.width for m in marks):
        fail("--fov must be 10 to 140 degrees and every x must lie inside --width")
    if len(marks) < (3 if a.heading is None else 2):
        fail("give at least 3 landmarks, or 2 landmarks and --heading")
    if len({m[:2] for m in marks}) < len(marks):
        fail("two landmarks have the same position")
    lat0, lon0 = (sum(m[i] for m in marks) / len(marks) for i in (0, 1))
    north, east = math.radians(1) * EARTH_KM * 1000, math.radians(1) * EARTH_KM * 1000 * math.cos(math.radians(lat0))
    spots = [((m[1] - lon0) * east, (m[0] - lat0) * north) for m in marks]  # metres on a flat plane

    def solve(heading: float, fov: float) -> tuple[float, float, float] | None:
        """(x, y, error) where the sight lines meet, if every landmark is then in front of the camera."""
        focal = a.width / 2 / math.tan(math.radians(fov / 2))
        angles = [math.radians(heading) + math.atan((m[2] - a.width / 2) / focal) for m in marks]
        aa = ab = bb = ac = bc = 0.0
        for (px, py), t in zip(spots, angles):
            nx, ny = math.cos(t), -math.sin(t)
            c = nx * px + ny * py
            aa, ab, bb, ac, bc = aa + nx * nx, ab + nx * ny, bb + ny * ny, ac + nx * c, bc + ny * c
        det = aa * bb - ab * ab
        if det < 1e-7:
            return None
        x, y = (ac * bb - bc * ab) / det, (aa * bc - ab * ac) / det
        errors = []
        for (px, py), t in zip(spots, angles):
            if (px - x) * math.sin(t) + (py - y) * math.cos(t) <= 1 or math.hypot(px - x, py - y) > a.max_km * 1000:
                return None
            errors.append((math.degrees(math.atan2(px - x, py - y) - t) + 180) % 360 - 180)
        return x, y, math.sqrt(sum(e * e for e in errors) / len(errors))

    def best(fov: float) -> list[tuple[float, float, float, float]]:
        if a.heading is not None:
            hit = solve(a.heading, fov)
            return [(*hit, a.heading % 360)] if hit else []
        step, count = 0.25, 1440
        scan = [solve(i * step, fov) for i in range(count)]
        found = []
        for i, here in enumerate(scan):
            around = [scan[i - 1], scan[(i + 1) % count]]
            if not here or any(n and n[2] < here[2] for n in around):
                continue
            mid, size = i * step, step
            while size > 1e-5:
                tries = [(s, h) for h in (mid - size, mid, mid + size) if (s := solve(h, fov))]
                nearest = min(tries, key=lambda t: t[0][2])
                mid, size = nearest[1], size / 2
            hit = solve(mid, fov)
            if hit and hit[2] <= a.max_error:
                found.append((*hit, mid % 360))
        return sorted(found, key=lambda f: f[2])[:3]

    out = []
    # The lens angle is the shakiest input, so redo it a little narrower and wider to see how far the answer moves.
    others = [best(fov) for fov in (a.fov * 0.94, a.fov * 1.06)]
    for x, y, err, heading in best(a.fov):
        lat, lon = lat0 + y / north, lon0 + x / east
        moved = [min((math.hypot(o[0] - x, o[1] - y) for o in other), default=None) for other in others]
        known = [m for m in moved if m is not None]
        out.append({
            "at": f"{lat:.6f},{lon:.6f}", "heading_deg": round(heading, 1), "misfit_deg": round(err, 2),
            "moves_by_m_if_lens_angle_is_6pct_off": round(max(known)) if known else "no solution, treat as rough",
            "street_view": f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.6f},{lon:.6f}"
                           f"&heading={heading:.0f}&pitch=5&fov=80",
        })
    show({
        "candidates": out,
        "note": "Use the whole, uncropped photo and the centre of each landmark. This is a lead: match the spot at ground level. "
                "With 3 landmarks a misfit near 0 proves nothing, a 4th landmark tests it." if out else
                "No spot sees these landmarks in that order. Recheck which landmark is which, the lens angle and whether the "
                "photo is cropped or mirrored.",
    })


def codes(table: dict[str, str], digits: str) -> set[str]:
    """State codes for the longest prefix of digits found in the table."""
    for size in range(len(digits), 1, -1):
        for owners, prefixes in table.items():
            if digits[:size] in prefixes.split():
                return set(owners.split())
    return set()


def cmd_state_check(a: argparse.Namespace) -> None:
    by_code = {code: name for name, (plates, _, _) in STATES.items() for code in plates.split()}
    names = {re.sub(r"[^a-z]", "", n.lower()): n for n in STATES} | {c.lower(): n for c, n in by_code.items()}
    names |= {"orissa": "Odisha", "pondicherry": "Puducherry", "newdelhi": "Delhi", "jk": "Jammu and Kashmir",
              "jammukashmir": "Jammu and Kashmir", "uttaranchal": "Uttarakhand", "nctofdelhi": "Delhi"}

    def state(raw: str) -> str:
        name = names.get(re.sub(r"[^a-z]", "", raw.lower()))
        if not name:
            fail(f"unknown Indian state {raw!r}")
        return name

    clues: list[tuple[str, str, set[str]]] = []  # strength, label, states
    skipped = []

    def add(strength: str, label: str, states: set[str], why_not: str) -> None:
        if states:
            clues.append((strength, label, states))
        else:
            skipped.append(f"{label}: {why_not}")

    for raw in a.named or []:
        add("strong", f"name on a sign: {raw}", {state(raw)}, "")
    for raw in a.gstin or []:
        add("strong", f"GSTIN {raw.strip()[:2]}...", {n for n, (_, gst, _) in STATES.items() if raw.strip()[:2] in gst.split()},
            "no state has that code, so it is probably misread")
    for raw in a.pin or []:
        digits = re.sub(r"\D", "", raw)
        if not 3 <= len(digits) <= 6:
            fail(f"--pin needs at least the first three digits, got: {raw}")
        add("strong", f"PIN {digits}", {by_code[c] for c in codes(PIN_AREAS, digits)}, "no such postal area, so it is probably misread")
    for raw in a.phone or []:
        digits = re.sub(r"\D", "", raw)
        digits = digits[2:] if len(digits) == 12 and digits.startswith("91") else digits
        if re.fullmatch(r"[6-9]\d{9}", digits):
            skipped.append("ten-digit mobile number: it does not locate anything")
            continue
        digits = digits if digits.startswith("0") else "0" + digits
        add("strong", f"phone code {digits[:5]}", {by_code[c] for c in codes(PHONE_AREAS, digits)}, "not in the short list, look it up")
    for raw in a.plate or []:
        text = re.sub(r"[^A-Z0-9]", "", raw.upper())
        add("plate", f"plate {text[:4]}", {by_code[text[:2]]} if text[:2] in by_code else set(),
            "BH plates belong to no state" if re.match(r"\d\dBH", text) or text == "BH" else "no state has those letters")
    known = {s for _, _, scripts in STATES.values() for s in scripts.split()}
    for raw in a.script or []:
        if raw.lower() not in known:
            fail(f"unknown script {raw}. Known: {', '.join(sorted(known))}")
        add("script", f"{raw.lower()} script", {n for n, (_, _, scripts) in STATES.items() if raw.lower() in scripts.split()}, "")
    if not clues and not skipped:
        fail("give at least one clue: --plate, --pin, --gstin, --phone, --named or --script")

    common = set(STATES)
    for _, _, states in clues:
        common &= states
    out: dict[str, Any] = {
        "clues": [{"clue": label, "points_to": sorted(states)} for _, label, states in clues],
        "states_that_fit_every_clue": sorted(common) if clues else [],
    }
    if skipped:
        out["not_used"] = skipped
    if a.hit:
        hit = state(a.hit)
        fits = {kind: [hit in states for k, _, states in clues if k == kind] for kind in ("strong", "plate", "script")}
        if fits["strong"]:
            good, basis = all(fits["strong"]), "text on signs"
        elif fits["plate"]:
            good, basis = sum(fits["plate"]) * 2 > len(fits["plate"]), "number plates"
        else:
            good, basis = bool(fits["script"]) and all(fits["script"]), "script"
        against = [label for _, label, states in clues if hit not in states]
        weak = good and not fits["strong"] and len(fits["plate"]) < 2
        out = {
            "hit_state": hit, "hit_counts": good,
            "verdict": "no usable clue, so the hit is only a guess" if not clues else
                       f"agrees with the {basis}" + (", but that is weak on its own" if weak else "") if good else
                       f"does not agree with the {basis}",
            "clues_against": against, **out,
        }
    out["note"] = ("Vehicles travel and shops print head office addresses, so explain every clue that points elsewhere. "
                   "Agreeing on the state is the minimum for a hit to count, not proof of the spot.")
    show(out)


def cmd_read_link(a: argparse.Namespace) -> None:
    url = unquote_plus(a.url)
    n = r"(-?\d{1,3}(?:\.\d+)?)"
    kinds = (("the place itself", rf"!3d{n}!4d{n}"), ("the camera position", rf"viewpoint={n},{n}"),
             ("a marked point", rf"[?&](?:q|query|ll|destination)=(?:loc:)?{n},\s*{n}"), ("a marked point", rf"mlat={n}&mlon={n}"),
             ("the map view", rf"@{n},{n}"), ("the map view", rf"#map=\d+(?:\.\d+)?/{n}/{n}"),
             ("the map view", rf"[?&]lat={n}&lng={n}"), ("the map view", rf"[?&]center={n},{n}"))
    for kind, pattern in kinds:
        # A route or list holds several places. The last pair is the one the link was opened for.
        pairs = re.findall(pattern, url)
        if pairs:
            break
    else:
        fail("no coordinates in that link. Short links such as maps.app.goo.gl must be opened first; then copy the full address.")
    lat, lon = point(",".join(pairs[-1]))
    pano = re.search(r"@-?[\d.]+,-?[\d.]+,\d+a,", url)
    heading = re.search(r"[?&]heading=(-?[\d.]+)", url) or re.search(r",(-?[\d.]+)h[,/]", url)
    name = re.search(r"/maps/(?:place|search)/([^/@]+)", url)
    show({
        "at": f"{lat},{lon}", "this_is": "the camera position" if pano and kind == "the map view" else kind,
        "name": name.group(1).strip() if name else None, "heading_deg": float(heading.group(1)) % 360 if heading else None,
        "note": "The map view is only the middle of the screen, not a place." if kind == "the map view" and not pano else None,
    })


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sun")
    s.add_argument("--at", required=True, help="lat,lon")
    s.add_argument("--date", required=True)
    s.add_argument("--time", help="local HH:MM, needs --tz")
    s.add_argument("--tz", help="e.g. Asia/Kolkata")
    s.add_argument("--time-utc", help="HH:MM in UTC")
    s.set_defaults(func=cmd_sun)

    s = sub.add_parser("when")
    s.add_argument("--at", required=True, help="lat,lon")
    s.add_argument("--tz", required=True)
    s.add_argument("--azimuth", type=float, help="compass direction of the sun")
    s.add_argument("--tolerance", type=float, default=8.0)
    s.add_argument("--height", type=float, help="sun height in degrees")
    s.add_argument("--shadow-ratio", type=float, help="shadow length / object height, on flat ground")
    s.add_argument("--height-tolerance", type=float, default=5.0)
    s.add_argument("--date")
    s.add_argument("--year", type=int, default=dt.date.today().year)
    s.set_defaults(func=cmd_when)

    s = sub.add_parser("bearing")
    s.add_argument("--heading", type=float, required=True, help="where the photo's centre points")
    s.add_argument("--x", type=float, required=True, help="pixel column of the object")
    s.add_argument("--width", type=float, required=True, help="image width in pixels")
    s.add_argument("--fov", type=float, default=68.0)
    s.set_defaults(func=cmd_bearing)

    s = sub.add_parser("between")
    s.add_argument("--a", required=True)
    s.add_argument("--b", required=True)
    s.set_defaults(func=cmd_between)

    s = sub.add_parser("links")
    s.add_argument("--at", required=True, help="lat,lon to centre on")
    s.add_argument("--query", action="append", help="name to search, repeatable")
    s.add_argument("--zoom", type=int, default=8, help="8 state, 12 city, 18 street")
    s.add_argument("--heading", type=float, default=0.0)
    s.set_defaults(func=cmd_links)

    s = sub.add_parser("osm-query")
    s.add_argument("--name", action="append", help="part of a name, repeatable")
    s.add_argument("--near", action="append", help="feature type, repeatable")
    s.add_argument("--area", help="town, district or state exactly as mapped, e.g. Panipat")
    s.add_argument("--around", help="lat,lon")
    s.add_argument("--km", type=float, default=25.0)
    s.add_argument("--radius", type=int, default=150, help="metres between the parts")
    s.set_defaults(func=cmd_osm)

    s = sub.add_parser("triangulate")
    s.add_argument("--p1", required=True, help="lat,lon,km")
    s.add_argument("--p2", required=True, help="lat,lon,km")
    s.set_defaults(func=cmd_triangulate)

    s = sub.add_parser("find-camera")
    s.add_argument("--landmark", action="append", required=True, help="lat,lon,x with x the pixel column, repeat 3 or more times")
    s.add_argument("--width", type=float, required=True, help="image width in pixels, uncropped")
    s.add_argument("--fov", type=float, default=68.0, help="how wide the lens sees, in degrees")
    s.add_argument("--heading", type=float, help="where the photo's centre points, if known. Then 2 landmarks are enough")
    s.add_argument("--max-error", type=float, default=1.5, help="largest misfit in degrees")
    s.add_argument("--max-km", type=float, default=60.0, help="farthest a landmark can be")
    s.set_defaults(func=cmd_find_camera)

    s = sub.add_parser("state-check")
    s.add_argument("--hit", help="state of the map hit, e.g. Haryana. Leave out to list the states the clues point to")
    s.add_argument("--plate", action="append", help="number plate or its first letters, repeat per vehicle")
    s.add_argument("--pin", action="append", help="PIN code or its first three digits")
    s.add_argument("--gstin", action="append", help="GSTIN or its first two digits")
    s.add_argument("--phone", action="append", help="landline number with its area code")
    s.add_argument("--named", action="append", help="state written on a sign or bus stand")
    s.add_argument("--script", action="append", help="e.g. devanagari, gurmukhi, tamil")
    s.set_defaults(func=cmd_state_check)

    s = sub.add_parser("read-link")
    s.add_argument("url")
    s.set_defaults(func=cmd_read_link)

    argv = sys.argv[1:]
    # Let "--at -33.9,18.4" work: argparse would read a leading minus as an option.
    fixed: list[str] = []
    for item in argv:
        if fixed and fixed[-1] in {"--at", "--a", "--b", "--around", "--p1", "--p2", "--landmark"} and item.startswith("-"):
            fixed[-1] = f"{fixed[-1]}={item}"
        else:
            fixed.append(item)
    a = p.parse_args(fixed)
    a.func(a)


if __name__ == "__main__":
    main()
