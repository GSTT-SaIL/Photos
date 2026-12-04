"""Build the SaIL photo library.

Run from the repo root:  python tools/build.py

What it does, for every image under photos/<category>/:
  * New photo (not yet in photos.json): resizes it to at most 2048 px on the
    longest edge, recompresses it as a web JPEG (quality 80, progressive),
    and gives it a permanent id.
  * Every photo: makes a thumbnail in thumbs/<category>/ if one is missing.
  * Rewrites photos.json, keeping anything typed into it by hand
    (alt, credit, usage, focus, retired).

It never deletes or renames a photo. To take a photo out of the pickers,
set "retired": true for it in photos.json and leave the file in place.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "photos"
THUMBS = ROOT / "thumbs"
MANIFEST = ROOT / "photos.json"

FULL_MAX, FULL_Q = 2048, 80
THUMB_MAX, THUMB_Q = 600, 75
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic"}

# Defaults for a new category's photos; edit per photo in photos.json.
CATEGORY_DEFAULTS = {
    "diverse-images": {
        "credit": "James Blake, Visual Flow Studio (NHS England South West)",
        "usage": "internal",
    },
}
KEEP = ("id", "alt", "credit", "usage", "focus", "retired")


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def save_jpeg(im, path, max_edge, quality, icc):
    im = im.copy()
    im.thumbnail((max_edge, max_edge), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "JPEG", quality=quality, optimize=True, progressive=True,
            subsampling="4:2:0", icc_profile=icc)
    return im.size


def main():
    old = {}
    if MANIFEST.exists():
        old = {p["src"]: p for p in json.loads(MANIFEST.read_text("utf-8"))["photos"]}

    used_ids = {p["id"] for p in old.values()}
    out, changed = [], []

    files = sorted((f for f in PHOTOS.rglob("*") if f.suffix.lower() in EXTS),
                   key=lambda f: (f.parent.name, natural(f.name)))

    for f in files:
        category = f.parent.name
        if f.parent.parent != PHOTOS or not re.fullmatch(r"[a-z0-9-]+", category):
            sys.exit(f"ERROR: {f.relative_to(ROOT)} must sit in photos/<category>/, "
                     "with a lower-case category folder name (letters, digits, hyphens).")

        src = f.relative_to(ROOT).as_posix()
        entry = old.get(src) or old.get(f.with_suffix(".jpg").relative_to(ROOT).as_posix())

        with Image.open(f) as raw:
            icc = raw.info.get("icc_profile")
            im = ImageOps.exif_transpose(raw).convert("RGB")

        if entry is None:
            # New photo: compress in place (as .jpg) and give it an id.
            dest = f.with_suffix(".jpg")
            if dest != f and dest.exists():
                sys.exit(f"ERROR: {f.relative_to(ROOT)} would overwrite {dest.name}.")
            # Skip recompressing a JPEG that is already web-sized, so it
            # doesn't lose quality twice.
            web_ready = (f.suffix.lower() in (".jpg", ".jpeg")
                         and max(im.size) <= FULL_MAX
                         and f.stat().st_size <= im.size[0] * im.size[1] * 0.3)
            if web_ready and dest == f:
                w, h = im.size
            else:
                w, h = save_jpeg(im, dest, FULL_MAX, FULL_Q, icc)
            if dest != f:
                f.unlink()
            f, src = dest, dest.relative_to(ROOT).as_posix()
            n = 1
            while f"{category}-{n:02d}" in used_ids:
                n += 1
            entry = {"id": f"{category}-{n:02d}", "alt": "", "credit": "", "usage": "public",
                     **CATEGORY_DEFAULTS.get(category, {})}
            used_ids.add(entry["id"])
            changed.append(f"added {entry['id']} ({src})")
        else:
            w, h = im.size

        thumb = THUMBS / category / f.name
        if not thumb.exists():
            with Image.open(f) as full:
                save_jpeg(ImageOps.exif_transpose(full).convert("RGB"), thumb,
                          THUMB_MAX, THUMB_Q, full.info.get("icc_profile"))
            changed.append(f"thumbnail {thumb.relative_to(ROOT).as_posix()}")
        with Image.open(thumb) as t:
            tw, th = t.size

        item = {"id": entry["id"], "category": category, "src": src,
                "thumb": thumb.relative_to(ROOT).as_posix(),
                "width": w, "height": h, "thumbWidth": tw, "thumbHeight": th}
        for k in KEEP[1:]:
            if k in entry:
                item[k] = entry[k]
        item.setdefault("alt", "")
        item.setdefault("credit", "")
        item.setdefault("usage", "public")
        out.append(item)

    missing = sorted(set(old) - {p["src"] for p in out})
    if missing:
        sys.exit("ERROR: these photos are in photos.json but their files are gone. "
                 "Put them back, or set \"retired\": true instead of deleting:\n  "
                 + "\n  ".join(missing))

    ids = [p["id"] for p in out]
    if len(ids) != len(set(ids)):
        sys.exit("ERROR: two photos share an id in photos.json.")

    for p in out:
        if not p["alt"] and not p.get("retired"):
            print(f"note: {p['id']} has no alt text yet")

    doc = {
        "about": "SaIL stock photo library. Paths are relative to this file. "
                 "usage is 'public' (fine for anything) or 'internal' (staff and "
                 "learner material only, not external marketing). Never rename "
                 "or delete a photo: set retired to true instead.",
        "categories": sorted({p["category"] for p in out}),
        "photos": out,
    }
    MANIFEST.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print("\n".join(changed) or "no new photos")
    print(f"{len(out)} photos in photos.json")


if __name__ == "__main__":
    main()
