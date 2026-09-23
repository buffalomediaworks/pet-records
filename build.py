#!/usr/bin/env python3
"""Build static medical-record pages from the YAML in pets/<slug>/.

    python build.py            # build every pet into docs/
    python build.py izzy       # build one pet
    python build.py --check    # validate data only, write nothing

Output: docs/<slug>/index.html (single self-contained file, images embedded)
and docs/index.html (the list of pets). See README.txt for the workflow.
"""
import base64
import datetime as dt
import io
import re
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, ChainableUndefined
from PIL import Image

ROOT = Path(__file__).resolve().parent
PETS = ROOT / "pets"
DOCS = ROOT / "docs"
TEMPLATES = ROOT / "templates"

THUMB_MAX = 1000      # px, longest side, for radiograph thumbnails
THUMB_Q = 55          # JPEG quality for radiographs
PORTRAIT_MAX = 520
PORTRAIT_Q = 80


# ----------------------------------------------------------------- helpers
def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def as_date(v):
    """Accept date objects or ISO strings; ranges ('2025-09-04 – 2025-09-06') return the first date."""
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
    return dt.date(y, mo, d)


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_date(v, style="long"):
    """'Jun 23, 2026' / short "Jun 23 '26" / range strings passed through."""
    if isinstance(v, str) and ("–" in v or " - " in v):
        parts = re.split(r"\s*[–-]\s*", v)
        a, b = as_date(parts[0]), as_date(parts[-1])
        if a and b:
            if a.year == b.year and a.month == b.month:
                return f"{MONTHS[a.month-1]} {a.day}–{b.day}, {a.year}"
            if a.year == b.year:
                return f"{MONTHS[a.month-1]} {a.day} – {MONTHS[b.month-1]} {b.day}, {a.year}"
            return f"{fmt_date(a)} – {fmt_date(b)}"
        return v
    d = as_date(v)
    if d is None:
        return str(v)
    if isinstance(v, str) and len(v.strip()) == 7:       # YYYY-MM
        return f"{MONTHS[d.month-1]} {d.year}"
    if style == "short":
        return f"{MONTHS[d.month-1]} {d.day} '{d.year % 100:02d}"
    if style == "monthyear":
        return f"{MONTHS[d.month-1]} {d.year}"
    return f"{MONTHS[d.month-1]} {d.day}, {d.year}"


def age_years(whelped, on=None):
    on = on or dt.date.today()
    y = on.year - whelped.year - ((on.month, on.day) < (whelped.month, whelped.day))
    return y


def b64_image(path, max_px, quality, grayscale=False):
    im = Image.open(path)
    im = im.convert("L") if grayscale else im.convert("RGB")
    im.thumbnail((max_px, max_px))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


# ------------------------------------------------------------------- labs
def split_value(raw):
    """'16 H' -> ('16', 'H'); 14 -> ('14', ''); '<0.1' -> ('<0.1', '')."""
    if raw is None:
        return None, ""
    s = str(raw).strip()
    m = re.match(r"^(.*?)\s+([HL])$", s)
    if m:
        return m.group(1), m.group(2)
    return s, ""


def numeric(s):
    try:
        return float(str(s).replace("<", "").replace(">", "").replace(" ", ""))
    except ValueError:
        return None


def rangebar(value, ref):
    """Inline range-bar HTML, same geometry as the original page (track = ref ± 45%)."""
    if not ref:
        return ""
    v = numeric(value)
    if v is None:
        return ""
    lo, hi = float(ref[0]), float(ref[1])
    span = hi - lo if hi > lo else 1
    tmin, tmax = lo - span * 0.45, hi + span * 0.45
    pos = max(2, min(98, (v - tmin) / (tmax - tmin) * 100))
    b0 = (lo - tmin) / (tmax - tmin) * 100
    b1 = (hi - tmin) / (tmax - tmin) * 100
    out = "out" if (v < lo or v > hi) else ""
    return (f'<span class="rb" aria-hidden="true"><span class="rb-band" '
            f'style="left:{b0:.1f}%;width:{b1-b0:.1f}%"></span>'
            f'<span class="rb-dot {out}" style="left:{pos:.1f}%"></span></span>')


def build_labs(labs):
    keys = {a["key"] for a in labs["analytes"]}
    for d in labs["draws"]:
        for k, v in d["values"].items():
            if k not in keys:
                sys.exit(f"labs.yaml draw {d['date']}: unknown analyte key {k!r} (add it to `analytes` or fix the typo)")
            if isinstance(v, bool):
                sys.exit(f"labs.yaml draw {d['date']}: {k} read as a boolean — quote the value (e.g. \"N\")")
    draws = {as_date(d["date"]): d for d in labs["draws"]}
    cur_d = as_date(labs["display"]["current"])
    prior_ds = [as_date(p) for p in labs["display"]["priors"]]
    for d in [cur_d, *prior_ds]:
        if d not in draws:
            sys.exit(f"labs.yaml: display references a draw that does not exist: {d}")
    cur = draws[cur_d]
    priors = [draws[p] for p in prior_ds]

    sections = {}
    for a in labs["analytes"]:
        key = a["key"]
        ref = a.get("ref")
        val, flag = split_value(cur["values"].get(key))
        if val is None and not any(key in p["values"] for p in priors):
            continue  # analyte not measured in any displayed draw
        unit = a.get("unit", "")
        if ref:
            reftxt = f"{ref[0]}–{ref[1]} {unit}".strip()
        else:
            reftxt = unit or "—"
        row = {
            "name": a["name"], "value": val if val is not None else "—", "flag": flag,
            "abn": flag != "", "bar": rangebar(val, ref) if val is not None else "",
            "ref": reftxt, "priors": [],
        }
        for p in priors:
            pv, pf = split_value(p["values"].get(key))
            row["priors"].append({"value": pv if pv is not None else "—", "flag": pf})
        sections.setdefault(a["section"], []).append(row)

    # trends across every draw
    all_draws = sorted(labs["draws"], key=lambda d: as_date(d["date"]))
    by_key = {a["key"]: a for a in labs["analytes"]}
    trend_rows = []
    for key in labs.get("trend", []):
        a = by_key[key]
        cells = []
        for d in all_draws:
            v, f = split_value(d["values"].get(key))
            cells.append({"value": v if v is not None else "—", "flag": f})
        ref = a.get("ref")
        trend_rows.append({"name": a["name"], "unit": a.get("unit", ""),
                           "ref": f"{ref[0]}–{ref[1]}" if ref else "", "cells": cells})
    trend_cols = [{"date": fmt_date(d["date"], "short"), "panel": d.get("panel", "")} for d in all_draws]

    return {
        "current": cur, "current_date": fmt_date(cur_d), "priors": priors,
        "prior_heads": [fmt_date(p, "short") for p in prior_ds],
        "sections": sections, "notes": labs.get("notes", []),
        "title": labs["display"].get("current_title", ""),
        "trend_rows": trend_rows, "trend_cols": trend_cols,
    }


# ----------------------------------------------------------------- weights
def weight_chart(weights, whelped, w=760, h=250, pad=(28, 14, 30, 44), from_age_days=365):
    """Inline SVG line chart of adult weight over time (puppy growth would
    compress the adult range; the table still lists every reading)."""
    pts = [(as_date(x["date"]), float(x["lbs"])) for x in weights
           if (as_date(x["date"]) - whelped).days >= from_age_days]
    pts.sort()
    if len(pts) < 2:
        return ""
    top, right, bottom, left = pad
    x0, x1 = pts[0][0].toordinal(), pts[-1][0].toordinal()
    ys = [p[1] for p in pts]
    ylo = (min(ys) // 10) * 10 - 10
    yhi = ((max(ys) // 10) + 1) * 10
    def X(d): return left + (d.toordinal() - x0) / max(1, x1 - x0) * (w - left - right)
    def Y(v): return top + (yhi - v) / (yhi - ylo) * (h - top - bottom)
    grid = []
    step = 20 if yhi - ylo > 60 else 10
    v = ylo
    while v <= yhi:
        grid.append(f'<line x1="{left}" x2="{w-right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="wg"/>'
                    f'<text x="{left-8}" y="{Y(v)+4:.1f}" class="wt" text-anchor="end">{int(v)}</text>')
        v += step
    years = sorted({p[0].year for p in pts})
    xt = []
    for yr in years:
        d = dt.date(yr, 1, 1)
        if x0 <= d.toordinal() <= x1:
            xt.append(f'<line x1="{X(d):.1f}" x2="{X(d):.1f}" y1="{top}" y2="{h-bottom}" class="wg"/>'
                      f'<text x="{X(d):.1f}" y="{h-bottom+18}" class="wt" text-anchor="middle">{yr}</text>')
    path = "M" + " L".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in pts)
    dots = "".join(
        f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="4" class="wd" data-d="{fmt_date(d)}" data-v="{v:g}"><title>{fmt_date(d)}: {v:g} lbs</title></circle>'
        for d, v in pts)
    return (f'<svg class="wchart" viewBox="0 0 {w} {h}" role="img" aria-label="Weight over time, {ylo:.0f} to {yhi:.0f} lbs">'
            f'{"".join(grid)}{"".join(xt)}<path d="{path}" class="wl"/>{dots}</svg>')


# ----------------------------------------------------------------- imaging
def build_imaging(pet_dir, studies, counter):
    out = []
    for s in studies:
        films = []
        if s.get("images"):
            folder = pet_dir / s["images"]
            files = sorted(folder.glob("*.jpg")) + sorted(folder.glob("*.jpeg")) + sorted(folder.glob("*.png"))
            if s.get("image_sort") == "dicom_suffix":
                def k(f):
                    m = re.search(r"\.(\d+)\.(jpg|jpeg|png)$", f.name)
                    return int(m.group(1)) if m else 0
                files.sort(key=k)
            n = len(files)
            for i, f in enumerate(files):
                films.append({"i": counter[0], "n": i + 1, "of": n,
                              "b64": b64_image(f, THUMB_MAX, THUMB_Q, grayscale=True),
                              "alt": f"Radiograph {i+1} of {n}, {s.get('alt_prefix', s['title'])}"})
                counter[0] += 1
        out.append({**s, "films": films, "date_fmt": fmt_date(s["date"])})
    return out


# -------------------------------------------------------------------- pets
def build_pet(slug, env, check_only=False):
    pet_dir = PETS / slug
    need = ["profile", "watch_items", "timeline", "visits", "vaccines", "weights", "labs", "imaging", "sources"]
    data = {}
    for n in need:
        p = pet_dir / f"{n}.yaml"
        if not p.exists():
            sys.exit(f"missing {p}")
        data[n] = load(p)

    prof = data["profile"]
    whelped = as_date(prof["whelped"])
    weights = sorted(data["weights"], key=lambda x: as_date(x["date"]))
    latest_w = weights[-1]
    labs = build_labs(data["labs"])
    sources = {s["id"]: s for s in data["sources"]}
    for v in data["visits"] + data["labs"]["draws"] + data["imaging"]:
        if v.get("source") and v["source"] not in sources:
            sys.exit(f"{slug}: unknown source id {v['source']!r}")
    if check_only:
        print(f"{slug}: ok — {len(data['visits'])} visits, {len(data['labs']['draws'])} lab draws, "
              f"{len(weights)} weights, {len(data['imaging'])} imaging studies")
        return

    counter = [0]
    imaging = build_imaging(pet_dir, sorted(data["imaging"], key=lambda s: as_date(s["date"]), reverse=True), counter)
    visits = sorted(data["visits"], key=lambda v: as_date(v["date"]), reverse=True)
    for v in visits:
        v["date_fmt"] = fmt_date(v["date"])
        v["year"] = as_date(v["date"]).year
    timeline = [{"date_fmt": fmt_date(t["date"]), **t} for t in sorted(data["timeline"], key=lambda t: as_date(t["date"]))]
    cites = [s["cite"] for s in data["sources"] if s.get("cite")]

    ctx = {
        "pet": prof,
        "age": age_years(whelped),
        "whelped_fmt": fmt_date(whelped),
        "portrait_b64": b64_image(pet_dir / prof["portrait"]["file"], PORTRAIT_MAX, PORTRAIT_Q) if prof.get("portrait") else None,
        "watch": data["watch_items"]["active"],
        "timeline": timeline,
        "visits": visits,
        "vaccines": data["vaccines"],
        "weights": weights, "latest_weight": latest_w,
        "latest_weight_fmt": fmt_date(latest_w["date"], "monthyear"),
        "weight_chart": weight_chart(weights, whelped),
        "labs": labs,
        "imaging": imaging, "film_total": counter[0],
        "cites": cites,
        "built": dt.date.today().isoformat(),
        "fmt_date": fmt_date,
    }
    html = env.get_template("record.html.j2").render(**ctx)
    out = DOCS / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  {out.stat().st_size//1024} KB")
    return {"slug": slug, "name": prof["name"], "breed": prof["breed"], "updated": ctx["built"]}


def main(argv):
    check = "--check" in argv
    slugs = [a for a in argv if not a.startswith("--")] or sorted(p.name for p in PETS.iterdir() if p.is_dir())
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), undefined=ChainableUndefined, autoescape=False,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters["fmt_date"] = fmt_date
    site = load(ROOT / "site.yaml")
    env.globals["site"] = site
    built = []
    for s in slugs:
        r = build_pet(s, env, check_only=check)
        if r:
            built.append(r)
    if not check:
        idx = env.get_template("index.html.j2").render(pets=built)
        (DOCS / "index.html").write_text(idx, encoding="utf-8")
        (DOCS / ".nojekyll").touch()
        print("wrote docs/index.html")


if __name__ == "__main__":
    main(sys.argv[1:])
