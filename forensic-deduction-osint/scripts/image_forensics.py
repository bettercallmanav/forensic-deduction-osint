#!/usr/bin/env python3
"""Local image helper for photo geolocation. Reads the photo, never changes it.

Needs Pillow. No network, no shell calls. HEIC/HEIF (iPhone) photos work if
pillow-heif is installed; otherwise the script says how to get it.

Commands
  inspect    size, format, camera, capture date, GPS
  tiles      labelled overview split into a grid, to plan where to zoom
  crop       one region, enlarged
  signs      many regions on one labelled sheet (saves many separate looks)
  straighten flatten a sign seen at an angle, from its 4 corners
  compare    put the photo and a candidate view side by side
  recover    brighten dark areas
  ela        error level analysis, JPEG only, weak evidence
  clean      copy that is safe to post: no metadata, chosen areas covered

Boxes are x1,y1,x2,y2. Values all between 0 and 1 are fractions of the image;
anything larger is read as pixels.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import ExifTags, Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
except ImportError:
    sys.exit("Error: Pillow is missing. Install it with: pip install pillow")

try:
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
    HEIF_OK = True
except ImportError:
    HEIF_OK = False

EXIF_IFD, GPS_IFD = 0x8769, 0x8825
MAX_SIDE = 6000
KEEP_MAIN = ("Make", "Model", "Software", "DateTime", "Orientation", "ImageDescription", "Artist")
KEEP_EXIF = (
    "DateTimeOriginal", "DateTimeDigitized", "OffsetTimeOriginal", "OffsetTime",
    "FocalLength", "FocalLengthIn35mmFilm", "LensModel",
)


def fail(msg: str) -> None:
    sys.exit(f"Error: {msg}")


def load(path_str: str) -> Image.Image:
    path = Path(path_str)
    if not path.is_file():
        fail(f"no such file: {path}")
    try:
        img = Image.open(path)
        img.load()
        return img
    except Exception as exc:  # Pillow raises many types here
        if path.suffix.lower() in {".heic", ".heif"} and not HEIF_OK:
            fail("this is a HEIC photo. Run: pip install pillow-heif")
        fail(f"cannot read {path.name} as an image ({exc.__class__.__name__})")
    raise AssertionError


def upright_rgb(path_str: str) -> Image.Image:
    return ImageOps.exif_transpose(load(path_str)).convert("RGB")


def parse_box(raw: str, w: int, h: int) -> tuple[int, int, int, int]:
    try:
        x1, y1, x2, y2 = (float(p) for p in raw.split(","))
    except ValueError:
        fail(f"box must be four numbers x1,y1,x2,y2, got: {raw}")
    if max(x1, y1, x2, y2) <= 1.0:
        x1, x2, y1, y2 = x1 * w, x2 * w, y1 * h, y2 * h
    box = (max(0, round(x1)), max(0, round(y1)), min(w, round(x2)), min(h, round(y2)))
    if box[2] - box[0] < 2 or box[3] - box[1] < 2:
        fail(f"box {raw} is empty or outside the {w}x{h} image")
    return box


def enlarge(img: Image.Image, scale: float) -> Image.Image:
    scale = max(1.0, min(scale, 16.0, MAX_SIDE / max(img.size)))
    return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.Resampling.BICUBIC)


def clarify(img: Image.Image, strong: bool = False) -> Image.Image:
    """Raise contrast and sharpen. Colours stay true unless strong is set, which stretches red, green and blue apart."""
    img = ImageOps.autocontrast(img, cutoff=1, preserve_tone=not strong)
    return img.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2))


def save_pair(plain: Image.Image, clear: Image.Image, out: str, photo: str) -> dict[str, str]:
    """Save the clarified image as asked, and the untouched one beside it as NAME_plain.png."""
    path = Path(out)
    beside = path.with_name(f"{path.stem}_plain.png")
    if beside.exists() and beside.samefile(photo):  # never write over the user's photo
        beside = path.with_name(f"{path.stem}_plain_copy.png")
    return {"output": save(clear, out), "plain": save(plain, str(beside))}


def font(size: int) -> Any:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # older Pillow
        return ImageFont.load_default()


def save(img: Image.Image, out: str) -> str:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="PNG")
    return str(path)


def show(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def num(val: Any) -> float:
    if isinstance(val, tuple) and len(val) == 2:
        return float(val[0]) / float(val[1])
    return float(val)


def read_gps(raw: dict[int, Any]) -> dict[str, Any]:
    tags = {ExifTags.GPSTAGS.get(k, str(k)): v for k, v in raw.items()}
    out: dict[str, Any] = {}

    def degrees(key: str) -> float | None:
        dms = tags.get(key)
        if not isinstance(dms, (tuple, list)) or len(dms) != 3:
            return None
        try:
            val = num(dms[0]) + num(dms[1]) / 60 + num(dms[2]) / 3600
        except (TypeError, ValueError, ZeroDivisionError):
            return None
        return round(-val if str(tags.get(key + "Ref", "")).strip("\x00 ").upper() in {"S", "W"} else val, 6)

    lat, lon = degrees("GPSLatitude"), degrees("GPSLongitude")
    if lat is not None and lon is not None and (lat, lon) != (0.0, 0.0):
        out["latitude"], out["longitude"] = lat, lon
    for key, name in (("GPSImgDirection", "camera_heading_deg"), ("GPSAltitude", "altitude_m")):
        if key in tags:
            try:
                out[name] = round(num(tags[key]), 1)
            except (TypeError, ValueError, ZeroDivisionError):
                pass
    if "GPSDateStamp" in tags:
        out["gps_date_utc"] = str(tags["GPSDateStamp"])
    return out


def cmd_inspect(a: argparse.Namespace) -> None:
    img = load(a.image)
    exif = img.getexif()
    meta: dict[str, str] = {}
    main = {ExifTags.TAGS.get(k, str(k)): v for k, v in exif.items()}
    # Capture date, lens and time zone live in a nested block that getexif().items() does not list.
    nested = {ExifTags.TAGS.get(k, str(k)): v for k, v in exif.get_ifd(EXIF_IFD).items()}
    for source, keys in ((main, KEEP_MAIN), (nested, KEEP_EXIF)):
        for key in keys:
            if key in source and str(source[key]).strip("\x00 "):
                meta[key] = str(source[key]).strip("\x00 ")
    gps = read_gps(dict(exif.get_ifd(GPS_IFD)))
    captured = meta.get("DateTimeOriginal")
    notes = []
    if not gps:
        notes.append("No GPS. Normal for anything sent by WhatsApp or downloaded from social media.")
    if meta.get("DateTime") and not captured:
        notes.append("DateTime alone can be the last edit or save, not the moment of capture.")
    if captured or gps:
        notes.append("Metadata can be edited. Treat it as a lead and check it against what the picture shows.")
    # Phones store many upright photos sideways plus a "turn me" tag. The other commands turn them, so report that size.
    width, height = ImageOps.exif_transpose(img).size
    if (width, height) != img.size:
        notes.append(f"Stored sideways as {img.width}x{img.height}. Width, height and all boxes here use the upright photo.")
    show({
        "file": Path(a.image).name, "format": img.format, "width": width, "height": height,
        "captured": captured, "capture_utc_offset": meta.get("OffsetTimeOriginal"),
        "gps": gps or None, "metadata": meta, "notes": notes,
    })


def cmd_tiles(a: argparse.Namespace) -> None:
    img = upright_rgb(a.image)
    cols, rows = max(1, min(a.cols, 6)), max(1, min(a.rows, 6))
    files = []
    for r in range(rows):
        for c in range(cols):
            pad_x, pad_y = img.width / cols * 0.08, img.height / rows * 0.08
            box = (
                max(0, round(c * img.width / cols - pad_x)), max(0, round(r * img.height / rows - pad_y)),
                min(img.width, round((c + 1) * img.width / cols + pad_x)),
                min(img.height, round((r + 1) * img.height / rows + pad_y)),
            )
            part = img.crop(box)
            files.append({
                "tile": f"r{r + 1}c{c + 1}", "pixel_box": list(box),
                "file": save(enlarge(part, 1400 / max(part.size)), f"{a.out_dir}/{Path(a.image).stem}_r{r + 1}c{c + 1}.png"),
            })
    show({"image_size": list(img.size), "tiles": files})


def cmd_crop(a: argparse.Namespace) -> None:
    img = upright_rgb(a.image)
    box = parse_box(a.box, *img.size)
    part = img.crop(box)
    if a.flip:
        part = ImageOps.mirror(part)
    part = enlarge(part, a.scale)
    files = save_pair(part, clarify(part, a.strong), a.out, a.image) if a.enhance else {"output": save(part, a.out)}
    show({**files, "pixel_box": list(box), "size": list(part.size)})


def cmd_signs(a: argparse.Namespace) -> None:
    img = upright_rgb(a.image)
    width, gap, bar = 1100, 14, 34
    strips = []
    for i, raw in enumerate(a.box, start=1):
        box = parse_box(raw, *img.size)
        part = img.crop(box)
        part = enlarge(part, min(width / part.width, 700 / part.height))
        # Plain on the left of the pair, clarified on the right: sharpening can invent strokes.
        pair = Image.new("RGB", (part.width * 2 + gap, part.height), "white")
        pair.paste(part, (0, 0))
        pair.paste(clarify(part, a.strong), (part.width + gap, 0))
        strips.append((f"{i}  box {box[0]},{box[1]},{box[2]},{box[3]}   left: plain   right: sharpened", pair))
    sheet = Image.new("RGB", (max(p.width for _, p in strips), sum(p.height + bar + gap for _, p in strips)), "white")
    draw, y = ImageDraw.Draw(sheet), 0
    for label, pair in strips:
        draw.text((6, y + 5), label, fill="black", font=font(20))
        sheet.paste(pair, (0, y + bar))
        y += pair.height + bar + gap
    if max(sheet.size) > MAX_SIDE:
        sheet.thumbnail((MAX_SIDE, MAX_SIDE))
    show({"output": save(sheet, a.out), "regions": len(strips), "size": list(sheet.size)})


def cmd_straighten(a: argparse.Namespace) -> None:
    img = upright_rgb(a.image)
    try:
        pts = [tuple(float(v) for v in p.split(",")) for p in a.corners.split()]
        assert len(pts) == 4 and all(len(p) == 2 for p in pts)
    except (ValueError, AssertionError):
        fail('corners must be four "x,y" pairs in order: top-left top-right bottom-right bottom-left')
    if max(max(p) for p in pts) <= 1.0:
        pts = [(x * img.width, y * img.height) for x, y in pts]
    tl, tr, br, bl = pts
    dist = lambda p, q: ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5  # noqa: E731
    w, h = max(dist(tl, tr), dist(bl, br)), max(dist(tl, bl), dist(tr, br))
    if w < 2 or h < 2:
        fail("those corners do not enclose an area")
    w *= a.widen
    k = max(1.0, min(a.scale, MAX_SIDE / max(w, h)))
    w, h = round(w * k), round(h * k)
    # Solve the 8 perspective coefficients that map output corners to photo corners.
    rows: list[list[float]] = []
    for (x, y), (u, v) in zip([(0, 0), (w, 0), (w, h), (0, h)], [tl, tr, br, bl]):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    for i in range(8):
        p = max(range(i, 8), key=lambda r: abs(rows[r][i]))
        if abs(rows[p][i]) < 1e-12:
            fail("three of those corners are in a line")
        rows[i], rows[p] = rows[p], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(8):
            if r != i:
                rows[r] = [vr - rows[r][i] * vi for vr, vi in zip(rows[r], rows[i])]
    flat = img.transform((w, h), Image.Transform.PERSPECTIVE, [r[8] for r in rows], Image.Resampling.BICUBIC)
    files = save_pair(flat, clarify(flat, a.strong), a.out, a.image) if a.enhance else {"output": save(flat, a.out)}
    show({**files, "size": [w, h]})


def cmd_compare(a: argparse.Namespace) -> None:
    left, right = upright_rgb(a.photo), upright_rgb(a.candidate)
    if a.photo_box:
        left = left.crop(parse_box(a.photo_box, *left.size))
    if a.candidate_box:
        right = right.crop(parse_box(a.candidate_box, *right.size))
    h, bar, gap = 800, 40, 16
    left, right = (i.resize((max(1, round(i.width * h / i.height)), h), Image.Resampling.BICUBIC) for i in (left, right))
    sheet = Image.new("RGB", (left.width + gap + right.width, h + bar), "white")
    draw = ImageDraw.Draw(sheet)
    for img, x, label in ((left, 0, "PHOTO"), (right, left.width + gap, "CANDIDATE")):
        draw.text((x + 6, 6), label, fill="black", font=font(24))
        sheet.paste(img, (x, bar))
    show({"output": save(sheet, a.out), "size": list(sheet.size)})


def cmd_recover(a: argparse.Namespace) -> None:
    img = upright_rgb(a.image)
    if a.box:
        img = img.crop(parse_box(a.box, *img.size))
    gamma = max(0.3, min(a.gamma, 4.0))
    lut = [round(((i / 255) ** (1 / gamma)) * 255) for i in range(256)]
    show({**save_pair(img, clarify(img.point(lut * 3), a.strong), a.out, a.image), "gamma": gamma})


def cmd_ela(a: argparse.Namespace) -> None:
    raw = load(a.image)
    if raw.format != "JPEG" and not a.force:
        fail(f"this is a {raw.format} file. ELA compares JPEG compression, so the result would mean nothing here.")
    img = raw.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=max(50, min(a.quality, 98)))
    diff = ImageChops.difference(img, Image.open(buf).convert("RGB"))
    peak = max(hi for _, hi in diff.getextrema())
    show({
        "output": save(ImageEnhance.Brightness(diff).enhance(255 / peak if peak else 1), a.out),
        "peak_difference": peak,
        "how_much_to_trust": "Little. Works only on an original JPEG. Photos re-saved by WhatsApp, Instagram and "
                             "similar apps lose the traces. Edges, text and flat areas differ naturally. "
                             "Never call a photo edited, or genuine, from this alone.",
    })


def cmd_clean(a: argparse.Namespace) -> None:
    src, out = load(a.image), Path(a.out)
    if out.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        fail("--out must end in .jpg or .png")
    if out.exists() and out.samefile(a.image):
        fail("--out is the original photo. Choose another name, so the original stays as it is.")
    img = ImageOps.exif_transpose(src).convert("RGB")
    draw = ImageDraw.Draw(img)
    boxes = [parse_box(raw, *img.size) for raw in a.cover or []]
    for x1, y1, x2, y2 in boxes:
        draw.rectangle((x1, y1, x2 - 1, y2 - 1), fill="black")
    # Only pixels go into a new image, so no date, GPS, camera or hidden preview can follow. The colour profile stays.
    fresh = Image.new("RGB", img.size)
    fresh.paste(img)
    extra = {"icc_profile": src.info["icc_profile"]} if src.mode in {"RGB", "RGBA"} and src.info.get("icc_profile") else {}
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == ".png":
        fresh.save(out, format="PNG", **extra)
    else:
        fresh.save(out, format="JPEG", quality=95, subsampling=0, **extra)
    left = Image.open(out).getexif()
    show({
        "output": str(out), "size": list(fresh.size), "areas_covered": [list(b) for b in boxes],
        "metadata_left": len(left) + len(left.get_ifd(GPS_IFD)),
        "note": "Solid boxes are used because blurred text can sometimes be recovered. Signs, plates, reflections and views "
                "that are not covered can still give the place away.",
    })


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name: str, func: Any, *pos: str) -> argparse.ArgumentParser:
        s = sub.add_parser(name)
        for item in pos:
            s.add_argument(item)
        s.set_defaults(func=func)
        return s

    add("inspect", cmd_inspect, "image")
    s = add("tiles", cmd_tiles, "image")
    s.add_argument("--cols", type=int, default=3)
    s.add_argument("--rows", type=int, default=2)
    s.add_argument("--out-dir", default="osint_out")
    s = add("crop", cmd_crop, "image")
    s.add_argument("--box", required=True)
    s.add_argument("--scale", type=float, default=6.0, help="1 to 16")
    s.add_argument("--enhance", action="store_true")
    s.add_argument("--flip", action="store_true", help="undo a mirrored selfie")
    s.add_argument("--out", required=True)
    s = add("signs", cmd_signs, "image")
    s.add_argument("--box", action="append", required=True, help="repeat once per sign")
    s.add_argument("--out", required=True)
    s = add("straighten", cmd_straighten, "image")
    s.add_argument("--corners", required=True, help='"x,y x,y x,y x,y": top-left top-right bottom-right bottom-left')
    s.add_argument("--scale", type=float, default=8.0)
    s.add_argument("--widen", type=float, default=1.0, help="stretch a sign squeezed by a steep angle, e.g. 2")
    s.add_argument("--enhance", action="store_true")
    s.add_argument("--out", required=True)
    s = add("compare", cmd_compare, "photo", "candidate")
    s.add_argument("--photo-box")
    s.add_argument("--candidate-box")
    s.add_argument("--out", required=True)
    s = add("recover", cmd_recover, "image")
    s.add_argument("--box")
    s.add_argument("--gamma", type=float, default=1.8)
    s.add_argument("--out", required=True)
    s = add("ela", cmd_ela, "image")
    s.add_argument("--quality", type=int, default=90)
    s.add_argument("--force", action="store_true")
    s.add_argument("--out", required=True)

    s = add("clean", cmd_clean, "image")
    s.add_argument("--cover", action="append", help="area to black out, repeatable")
    s.add_argument("--out", required=True)

    for name in ("crop", "signs", "straighten", "recover"):
        sub.choices[name].add_argument("--strong", action="store_true",
                                       help="more contrast for faint letters, but colours are no longer true")

    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
