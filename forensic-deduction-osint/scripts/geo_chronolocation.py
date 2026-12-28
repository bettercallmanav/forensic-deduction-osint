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
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from typing import Any
from urllib.parse import quote, quote_plus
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

    argv = sys.argv[1:]
    # Let "--at -33.9,18.4" work: argparse would read a leading minus as an option.
    fixed: list[str] = []
    for item in argv:
        if fixed and fixed[-1] in {"--at", "--a", "--b", "--around", "--p1", "--p2"} and item.startswith("-"):
            fixed[-1] = f"{fixed[-1]}={item}"
        else:
            fixed.append(item)
    a = p.parse_args(fixed)
    a.func(a)


if __name__ == "__main__":
    main()
