#!/usr/bin/env python3
"""Generate the 12-month contribution activity card for the profile README.

Reads the live contribution calendar for LOGIN from the GitHub GraphQL API
(contributionsCollection). Uses only daily aggregate counts, so no repository
names appear. Writes assets/activity-dark.svg and assets/activity-light.svg.

Auth: GITHUB_TOKEN (or GH_TOKEN) env var, otherwise the local gh CLI.
Fonts: Inter and JetBrains Mono, found on the system or downloaded into a cache.
Text is converted to vector paths so the card renders the same everywhere.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

LOGIN = os.environ.get("ACTIVITY_LOGIN", "sushilk1991")
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(os.environ.get("ACTIVITY_OUT_DIR", ROOT / "assets"))

FONT_SOURCES = {
    "inter": (
        [Path("/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf")],
        "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
    ),
    "mono": (
        [Path("/usr/share/fonts/truetype/sand-box/google/JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf")],
        "https://github.com/google/fonts/raw/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
    ),
}

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", grid="#161b22", strong="#f0f6fc", muted="#8b949e",
                 prompt="#7d8590", accent="#3fb950", accent_soft="#238636", rule="#21262d", track="#161b22",
                 peak="#56d364"),
    "light": dict(bg="#ffffff", border="#d0d7de", grid="#f6f8fa", strong="#1f2328", muted="#59636e",
                  prompt="#6e7781", accent="#1a7f37", accent_soft="#2da44e", rule="#d8dee4", track="#f6f8fa",
                  peak="#116329"),
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FULL_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      startedAt
      endedAt
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch_calendar():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
            headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                     "User-Agent": "profile-activity-card"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    elif shutil.which("gh"):
        out = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={LOGIN}"],
                             check=True, capture_output=True, text=True).stdout
        data = json.loads(out)
    else:
        sys.exit("No GITHUB_TOKEN and no gh CLI available.")
    if data.get("errors"):
        sys.exit(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def summarize(coll):
    """Group daily counts into the 12 calendar months that end with the current month."""
    cal = coll["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    last = dt.date.fromisoformat(days[-1]["date"])
    # 12 month keys ending at last's month
    keys = []
    y, m = last.year, last.month
    for _ in range(12):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    keys.reverse()
    totals = {k: 0 for k in keys}
    active_days = 0
    weeks_active = 0
    first_key_start = dt.date(keys[0][0], keys[0][1], 1)
    for d in days:
        day = dt.date.fromisoformat(d["date"])
        k = (day.year, day.month)
        if k in totals:
            totals[k] += d["contributionCount"]
            if d["contributionCount"] > 0:
                active_days += 1
    for w in cal["weeks"]:
        wd = [d for d in w["contributionDays"] if dt.date.fromisoformat(d["date"]) >= first_key_start]
        if not wd:
            continue
        if sum(d["contributionCount"] for d in wd) > 0:
            weeks_active += 1
    months = [dict(year=k[0], month=k[1], total=totals[k]) for k in keys]
    total = sum(totals.values())
    peak = max(months, key=lambda x: x["total"])
    return dict(months=months, total=total, peak=peak, active_days=active_days,
                weeks_active=weeks_active, last=last,
                calendar_total=cal["totalContributions"], calendar_start=days[0]["date"])


# ---------- text as paths ----------
_fonts = {}


def font_path(kind):
    local, url = FONT_SOURCES[kind]
    env = os.environ.get(f"ACTIVITY_{kind.upper()}_FONT")
    if env:
        return env
    for p in local:
        if p.exists():
            return str(p)
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "profile-activity-fonts"
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / f"{kind}.ttf"
    if not dest.exists():
        urllib.request.urlretrieve(url, dest)
    return str(dest)


def load(kind, axes):
    key = (kind, tuple(sorted(axes.items())))
    if key not in _fonts:
        _fonts[key] = instancer.instantiateVariableFont(TTFont(font_path(kind)), axes)
    return _fonts[key]


def text_width(text, kind, axes, size, spacing=0.0):
    f = load(kind, axes)
    gs = f.getGlyphSet(); cmap = f.getBestCmap(); s = size / f["head"].unitsPerEm
    return sum(gs[cmap.get(ord(c), ".notdef")].width * s + spacing for c in text) - (spacing if text else 0)


def text_path(text, kind, axes, size, x, y, spacing=0.0, anchor="start"):
    f = load(kind, axes)
    gs = f.getGlyphSet(); cmap = f.getBestCmap(); s = size / f["head"].unitsPerEm
    w = text_width(text, kind, axes, size, spacing)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    parts = []; cx = x
    for ch in text:
        g = cmap.get(ord(ch), ".notdef")
        pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
        d = pen.getCommands()
        if d:
            parts.append(d)
        cx += gs[g].width * s + spacing
    return " ".join(parts)


def fmt(n):
    return f"{n:,}"


def nice_step(vmax):
    for step in (100, 200, 250, 500, 1000, 2000, 2500, 5000):
        if vmax / step <= 4:
            return step
    return 10000


def bar_path(x, y, w, h, r):
    """Rectangle with rounded top corners."""
    r = min(r, w / 2, h)
    return (f"M{x:.1f} {y + h:.1f} V{y + r:.1f} Q{x:.1f} {y:.1f} {x + r:.1f} {y:.1f} "
            f"H{x + w - r:.1f} Q{x + w:.1f} {y:.1f} {x + w:.1f} {y + r:.1f} V{y + h:.1f} Z")


def render(theme, s):
    t = THEMES[theme]
    W, H = 900, 380
    sans = lambda wgt, opsz=16: ("inter", {"wght": wgt, "opsz": opsz})
    mono = lambda wgt: ("mono", {"wght": wgt})
    o = []
    last = s["last"]
    months = s["months"]
    partial_last = True  # the current month is always in progress on the day it is generated
    span = f"{MONTHS[months[0]['month'] - 1]} {months[0]['year']} to {MONTHS[last.month - 1]} {last.year}"
    label = (f"GitHub contributions by month, {span}: {fmt(s['total'])} contributions, "
             f"peak in {FULL_MONTHS[s['peak']['month'] - 1]} {s['peak']['year']} with {fmt(s['peak']['total'])}")
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">')
    o.append(f'<title>{label}</title>')
    o.append(f'<defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{t["grid"]}" stroke-width="1"/></pattern>'
             f'<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.15"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.55"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
             f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
             f'<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="{t["accent"]}" fill-opacity="0.18"/><rect width="2.5" height="6" fill="{t["accent"]}" fill-opacity="0.85"/></pattern>'
             f'</defs>')
    o.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>')
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10" fill="url(#g)" mask="url(#m)"/>')

    # title bar, same as the header banner
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        o.append(f'<circle cx="{28 + i * 18}" cy="26" r="5" fill="{c}" fill-opacity="0.85"/>')
    k, ax = mono(400)
    o.append(f'<path d="{text_path("sushil@bangalore ~ % contributions, last 12 months", k, ax, 12.5, 92, 30.5)}" fill="{t["prompt"]}"/>')
    o.append(f'<line x1="1" y1="46.5" x2="{W - 1}" y2="46.5" stroke="{t["border"]}" stroke-opacity="0.7"/>')

    # stats row
    stats = [
        (fmt(s["total"]), "contributions, last 12 months"),
        (f"{FULL_MONTHS[s['peak']['month'] - 1]}", f"peak month, {fmt(s['peak']['total'])}"),
        (f"{s['active_days']}", "days with contributions"),
        (f"{s['weeks_active']}", "weeks with contributions"),
    ]
    xs = [28, 290, 520, 700]
    for (big, small), x in zip(stats, xs):
        k, ax = sans(700, 28)
        o.append(f'<path d="{text_path(big, k, ax, 26, x, 92)}" fill="{t["strong"]}"/>')
        k, ax = sans(450, 14)
        o.append(f'<path d="{text_path(small, k, ax, 13, x, 114)}" fill="{t["muted"]}"/>')

    # chart
    left, right = 76, 872
    top, base = 160, 322
    vmax = max(m["total"] for m in months) or 1
    step = nice_step(vmax)
    axis_max = step * (int(vmax / step) + (0 if vmax % step == 0 else 1))
    if axis_max == vmax:
        axis_max += step
    plot_h = base - top

    def yv(v):
        return base - plot_h * v / axis_max

    v = 0
    while v <= axis_max:
        y = yv(v)
        if v == 0:
            o.append(f'<line x1="{left - 12}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{t["border"]}"/>')
        else:
            o.append(f'<line x1="{left - 12}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{t["rule"]}" stroke-dasharray="2 5"/>')
        k, ax = mono(400)
        o.append(f'<path d="{text_path(fmt(v), k, ax, 11, left - 20, y + 4, anchor="end")}" fill="{t["muted"]}"/>')
        v += step

    slot = (right - left) / 12
    bw = 40
    peak_key = (s["peak"]["year"], s["peak"]["month"])
    for i, m in enumerate(months):
        cx = left + slot * i + slot / 2
        x = cx - bw / 2
        is_peak = (m["year"], m["month"]) == peak_key
        is_partial = partial_last and i == 11
        h = plot_h * m["total"] / axis_max
        y = base - h
        if m["total"] > 0:
            if is_partial:
                o.append(f'<path d="{bar_path(x, y, bw, h, 4)}" fill="url(#hatch)"/>')
            else:
                fill = t["peak"] if is_peak else t["accent"]
                op = "1" if is_peak else "0.82"
                o.append(f'<path d="{bar_path(x, y, bw, h, 4)}" fill="{fill}" fill-opacity="{op}"/>')
        else:
            o.append(f'<rect x="{x:.1f}" y="{base - 3}" width="{bw}" height="3" rx="1.5" fill="{t["track"]}" stroke="{t["border"]}" stroke-width="0.5"/>')
        k, ax = mono(600 if is_peak else 500)
        col = t["strong"] if is_peak else t["muted"]
        o.append(f'<path d="{text_path(fmt(m["total"]), k, ax, 12, cx, y - 9, anchor="middle")}" fill="{col}"/>')
        k, ax = mono(500)
        name = MONTHS[m["month"] - 1]
        o.append(f'<path d="{text_path(name, k, ax, 12.5, cx, base + 22, anchor="middle")}" fill="{t["strong"] if is_peak else t["muted"]}"/>')

    # footer note
    k, ax = sans(450, 14)
    note = f"Contributions per month, {span}. The hatched bar is {FULL_MONTHS[last.month - 1]} so far, through {last.day} {MONTHS[last.month - 1]}. Includes private contributions."
    o.append(f'<path d="{text_path(note, k, ax, 12, 28, H - 16)}" fill="{t["muted"]}"/>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    coll = fetch_calendar()
    s = summarize(coll)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (OUT_DIR / f"activity-{theme}.svg").write_text(render(theme, s))
    print(json.dumps({
        "total_12_months": s["total"],
        "calendar_total": s["calendar_total"],
        "peak_month": f"{FULL_MONTHS[s['peak']['month'] - 1]} {s['peak']['year']}",
        "peak_total": s["peak"]["total"],
        "active_days": s["active_days"],
        "weeks_active": s["weeks_active"],
        "last_day": s["last"].isoformat(),
        "months": {f"{m['year']}-{m['month']:02d}": m["total"] for m in s["months"]},
    }, indent=1))


if __name__ == "__main__":
    main()
