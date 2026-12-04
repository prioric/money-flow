#!/usr/bin/env python3
"""Draw a money flow page from money_flow.json.

    python build_money_flow.py {company}

Reads {company}/money_flow.json and writes {company}/money_flow.html: one HTML file that opens in any
browser, offline, and loads nothing from the web. Every band is as wide as its figure, on one scale.

Python 3 and its standard library only.
"""
import hashlib
import html
import json
import re
import sys
from pathlib import Path

# Fixed words of the page. page_words in money_flow.json replaces any of them.
WORDS = {
    "came_from": "Where it came from",
    "total": "Total",
    "went": "Where it went",
    "units": "Business units",
    "sales": "Sales",
    "result": "Operating result",
    "loss": "Loss",
    "other_sums": "Other sums of the period",
    "other_sums_note": "Each sum stands on its own and is not part of the band.",
    "sources": "Every amount and its source",
    "figure": "Figure",
    "line": "Chapter line",
    "source": "Source",
    "same_line": "Same line as above.",
    "chapter": "Chapter",
    "status": "Status",
    "key": "A band is as wide as its amount. A share is drawn as that part of the total. "
           "Where the parts of one side add up to less than the total, the rest of the total has no band.",
    "units_note": "Each unit stands on its own. The page does not add the units up.",
}

SYMBOL = {"EUR": "€", "USD": "$", "GBP": "£", "JPY": "¥", "CHF": "CHF ", "INR": "₹"}

# The band
LBX, BOXW = 24, 300          # left boxes
TX, TW = 500, 150            # the total
RBX = 826                    # right boxes
WIDTH = RBX + BOXW + 24
BAND = 420                   # the total is this many pixels tall
GAP = 12                     # between two boxes in one column
TOP = 64                     # room for the side headings
CHAR = 7.6                   # rough width of one character at 14px
INK, MUTED = "#1f2328", "#59636e"
IN_FILL, IN_BOX = "#5aa9a0", "#e3f2f0"
OUT_FILL, OUT_BOX = "#e0925a", "#fbeadd"
TOTAL_FILL = "#d9dcdf"
LOSS = "#b8382a"

# The unit bars
NAMEW, BARMAX, ROWH = 300, 520, 56


def esc(s):
    return html.escape(str(s), quote=True)


def file_hash(p):
    """A hash of the file's text with line endings made equal, so a git checkout on Windows matches."""
    data = Path(p).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()[:16]


def build_hashes(company):
    h = {"money_flow.json": file_hash(company / "money_flow.json")}
    for p in sorted((company / "chapters").glob("*.md")):
        h["chapters/" + p.name] = file_hash(p)
    return h


def value(fig, total):
    """The figure's size in the page unit: its amount, or its share of the total."""
    if "share" in fig:
        return total * float(fig["share"]) / 100.0
    return float(fig["amount"])


def decimals(x):
    s = repr(float(x))
    if "e" in s or s.endswith(".0"):
        return 0
    return len(s.split(".")[1])


def money(amount, data):
    sym = SYMBOL.get(data["currency"].upper(), data["currency"].upper() + " ")
    neg = amount < 0
    a = abs(float(amount))
    d = decimals(a)
    body = f"{a:,.{d}f}"
    return ("−" if neg else "") + f"{sym}{body}{data.get('unit', '')}"


def printed(fig, data):
    """The figure as the page prints it: a share as its percentage, an amount with its currency."""
    if "share" in fig:
        s = float(fig["share"])
        return f"{s:.{decimals(s)}f}%"
    return money(fig["amount"], data)


def wrap(text, width_px, size=14):
    per = max(8, int(width_px / (CHAR * size / 14)))
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > per:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def column(parts, total, scale):
    """Place the boxes of one side. Each box is at least as tall as its band and its text."""
    placed, y = [], 0.0
    for i, p in enumerate(parts):
        v = value(p["figure"], total)
        h = max(v * scale, 1.0)
        lines = wrap(p["label"], BOXW - 28)
        text_h = 18 * len(lines) + 30
        slot = max(h, text_h)
        placed.append({"i": i, "part": p, "v": v, "h": h, "slot": slot, "y": y, "lines": lines})
        y += slot + GAP
    return placed, max(0.0, y - GAP)


def ribbon(x0, y0, x1, y1, h):
    """A band from (x0, y0) to (x1, y1), h tall at both ends. The check reads h back from this path."""
    xm = (x0 + x1) / 2
    return (f"M{x0:.2f} {y0:.2f} C{xm:.2f} {y0:.2f} {xm:.2f} {y1:.2f} {x1:.2f} {y1:.2f} "
            f"L{x1:.2f} {y1 + h:.2f} C{xm:.2f} {y1 + h:.2f} {xm:.2f} {y0 + h:.2f} {x0:.2f} {y0 + h:.2f} Z")


def band_svg(data, words):
    total = float(data["total"]["figure"]["amount"])
    scale = BAND / total
    left, lh = column(data.get("money_in", []), total, scale)
    right, rh = column(data.get("money_out", []), total, scale)
    inner = max(BAND, lh, rh)
    ty = TOP + (inner - BAND) / 2
    ly = TOP + (inner - lh) / 2
    ry = TOP + (inner - rh) / 2
    height = TOP + inner + 24
    width = WIDTH if right else TX + TW + 24
    out = [f'<svg class="band" viewBox="0 0 {width} {height:.0f}" width="{width}" height="{height:.0f}" '
           f'data-scale="{scale:.10g}" role="img" aria-label="{esc(words["came_from"])}, {esc(words["went"])}">']
    if left:
        out.append(f'<text x="{LBX}" y="28" class="side">{esc(words["came_from"])}</text>')
    out.append(f'<text x="{TX + TW / 2}" y="28" class="side" text-anchor="middle">{esc(words["total"])}</text>')
    if right:
        out.append(f'<text x="{RBX}" y="28" class="side">{esc(words["went"])}</text>')

    # The ribbons sit behind the boxes.
    for side, placed, top in (("in", left, ly), ("out", right, ry)):
        cursor = ty
        for b in placed:
            band_y = top + b["y"] + (b["slot"] - b["h"]) / 2
            if side == "in":
                d = ribbon(LBX + BOXW, band_y, TX, cursor, b["h"])
                fill = IN_FILL
            else:
                d = ribbon(TX + TW, cursor, RBX, band_y, b["h"])
                fill = OUT_FILL
            out.append(f'<path d="{d}" fill="{fill}" fill-opacity="0.55" class="ribbon" '
                       f'data-figure="{side}:{b["i"]}"/>')
            cursor += b["h"]

    # The total
    tf = data["total"]["figure"]
    out.append(f'<rect x="{TX}" y="{ty:.2f}" width="{TW}" height="{BAND}" fill="{TOTAL_FILL}" '
               f'data-figure="total" data-h="{BAND}"/>')
    tl = wrap(data["total"]["label"], TW - 16)
    cy = ty + BAND / 2 - (len(tl) * 18 + 22) / 2 + 14
    for k, line in enumerate(tl):
        out.append(f'<text x="{TX + TW / 2}" y="{cy + 18 * k:.1f}" class="lab" text-anchor="middle">{esc(line)}</text>')
    out.append(f'<text x="{TX + TW / 2}" y="{cy + 18 * len(tl) + 6:.1f}" class="fig" text-anchor="middle">'
               f'{esc(printed(tf, data))}</text>')

    # The boxes
    for side, placed, top, x, box in (("in", left, ly, LBX, IN_BOX), ("out", right, ry, RBX, OUT_BOX)):
        for b in placed:
            y = top + b["y"]
            out.append(f'<rect x="{x}" y="{y:.2f}" width="{BOXW}" height="{b["slot"]:.2f}" fill="{box}" rx="3"/>')
            cy = y + b["slot"] / 2 - (18 * len(b["lines"]) + 22) / 2 + 14
            for k, line in enumerate(b["lines"]):
                out.append(f'<text x="{x + 14}" y="{cy + 18 * k:.1f}" class="lab">{esc(line)}</text>')
            out.append(f'<text x="{x + 14}" y="{cy + 18 * len(b["lines"]) + 6:.1f}" class="fig">'
                       f'{esc(printed(b["part"]["figure"], data))}</text>')
    out.append("</svg>")
    return "\n".join(out)


def units_svg(data, words):
    units = sorted(enumerate(data.get("units", [])), key=lambda t: -float(t[1]["sales"]["amount"]))
    if not units:
        return ""
    biggest = max(abs(float(u["sales"]["amount"])) for _, u in units)
    for _, u in units:
        if u.get("result"):
            biggest = max(biggest, abs(float(u["result"]["amount"])))
    scale = BARMAX / biggest
    worst = min([0.0] + [float(u["result"]["amount"]) for _, u in units if u.get("result")])
    zero = NAMEW + 24 + (-worst * scale + 70 if worst < 0 else 0)
    width = int(zero + BARMAX + 120)
    height = 40 + ROWH * len(units) + 10
    out = [f'<svg class="units" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
           f'data-scale="{scale:.10g}" data-zero="{zero:.2f}" role="img" aria-label="{esc(words["units"])}">',
           f'<rect x="{zero + 2}" y="8" width="12" height="12" fill="{INK}"/>'
           f'<text x="{zero + 20}" y="19" class="small">{esc(words["sales"])}</text>'
           f'<rect x="{zero + 110}" y="8" width="12" height="12" fill="{MUTED}"/>'
           f'<text x="{zero + 128}" y="19" class="small">{esc(words["result"])}</text>'
           f'<rect x="{zero + 280}" y="8" width="12" height="12" fill="{LOSS}"/>'
           f'<text x="{zero + 298}" y="19" class="small">{esc(words["loss"])}</text>',
           f'<line x1="{zero:.2f}" y1="30" x2="{zero:.2f}" y2="{height - 6}" stroke="{INK}" stroke-width="1"/>']
    for row, (i, u) in enumerate(units):
        y = 40 + ROWH * row
        out.append(f'<text x="0" y="{y + 20}" class="lab">{esc(u["name"])}</text>')
        s = float(u["sales"]["amount"])
        w = max(s * scale, 0.0)
        out.append(f'<rect x="{zero:.2f}" y="{y + 6}" width="{w:.2f}" height="18" fill="{INK}" '
                   f'data-figure="unit:{i}:sales"/>')
        out.append(f'<text x="{zero + w + 8:.2f}" y="{y + 20}" class="fig">{esc(money(s, data))}</text>')
        if u.get("result"):
            r = float(u["result"]["amount"])
            w = abs(r) * scale
            x = zero - w if r < 0 else zero
            fill = LOSS if r < 0 else MUTED
            out.append(f'<rect x="{x:.2f}" y="{y + 28}" width="{w:.2f}" height="14" fill="{fill}" '
                       f'data-figure="unit:{i}:result"/>')
            if r < 0:
                out.append(f'<text x="{x - 8:.2f}" y="{y + 40}" class="fig" text-anchor="end" fill="{LOSS}">'
                           f'{esc(money(r, data))}</text>')
            else:
                out.append(f'<text x="{zero + w + 8:.2f}" y="{y + 40}" class="fig">{esc(money(r, data))}</text>')
    out.append("</svg>")
    return "\n".join(out)


def all_figures(data):
    """Every figure of the page, in page order, with its mark."""
    rows = [("total", data["total"]["label"], data["total"]["figure"])]
    for i, p in enumerate(data.get("money_in", [])):
        rows.append((f"in:{i}", p["label"], p["figure"]))
    for i, p in enumerate(data.get("money_out", [])):
        rows.append((f"out:{i}", p["label"], p["figure"]))
    for i, u in enumerate(data.get("units", [])):
        rows.append((f"unit:{i}:sales", f'{u["name"]}, sales', u["sales"]))
        if u.get("result"):
            rows.append((f"unit:{i}:result", f'{u["name"]}, operating result', u["result"]))
    for i, s in enumerate(data.get("other_sums", [])):
        rows.append((f"sum:{i}", s["label"], s["figure"]))
    return rows


SOURCE_BRACKET = re.compile(r"\[[^\]]*\d[^\]]*\]")


def clean(text):
    """The one clean-up both a quote and a chapter get: no bold or italic marks, straight quotes,
    single spaces."""
    t = str(text).replace("**", "").replace("__", "").replace("*", "")
    t = t.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t).strip()


def is_row(line):
    return line.lstrip().startswith("|")


def table_context(lines, i):
    """For a table row at index i: the header row and the one line above the table (a blank allowed)."""
    j = i
    while j > 0 and is_row(lines[j - 1]):
        j -= 1
    header = lines[j]
    k = j - 1
    if k >= 0 and not lines[k].strip():
        k -= 1
    above = lines[k] if k >= 0 else ""
    return header, above


def source_of(company, fig):
    """The source bracket of a figure: the first one after the quote on its line, else the last one
    before it; for a table row with none, the header row or the one line above the table."""
    path = Path(company) / "chapters" / str(fig.get("chapter", ""))
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    quote = clean(fig.get("quote", ""))
    for i, line in enumerate(lines):
        c = clean(line)
        if not quote or quote not in c:
            continue
        at = c.index(quote) + len(quote)
        after = SOURCE_BRACKET.findall(c[at:])
        before = SOURCE_BRACKET.findall(c[:at])
        if after or before:
            return after[0] if after else before[-1]
        if is_row(line):
            for p in table_context(lines, i):
                found = SOURCE_BRACKET.findall(p)
                if found:
                    return found[-1]
    return ""


def shown_quote(quote):
    """A table row reads as its cells with a dot between them, without the pipes."""
    q = str(quote).strip()
    if q.startswith("|"):
        cells = [c.strip() for c in q.strip("|").split("|")]
        return " · ".join(c for c in cells if c)
    return q


def is_draft(status):
    return str(status).strip().lower().startswith("draft")


def build(company):
    company = Path(company)
    data = json.loads((company / "money_flow.json").read_text(encoding="utf-8"))
    words = dict(WORDS)
    words.update(data.get("page_words") or {})
    total_text = printed(data["total"]["figure"], data)

    sums = ""
    if data.get("other_sums"):
        items = "\n".join(
            f'<li data-figure="sum:{i}"><b>{esc(printed(s["figure"], data))}</b> {esc(s["label"])}</li>'
            for i, s in enumerate(data["other_sums"]))
        sums = (f'<section><h2>{esc(data.get("other_sums_title") or words["other_sums"])}</h2><p class="note">{esc(words["other_sums_note"])}</p>'
                f'<ul class="sums">{items}</ul></section>')

    units = units_svg(data, words)
    units_title = data.get("units_title") or words["units"]
    units_html = (f'<section><h2>{esc(units_title)}</h2><p class="note">{esc(words["units_note"])}</p>'
                  f'{units}</section>') if units else ""

    rows, last = [], None
    for _mark, label, f in all_figures(data):
        here = (f["chapter"], clean(f["quote"]))
        quote = words["same_line"] if here == last else shown_quote(f["quote"])
        last = here
        rows.append(f'<tr><td class="num">{esc(printed(f, data))}</td><td>{esc(label)}</td>'
                    f'<td class="quote">{esc(quote)}</td><td>{esc(source_of(company, f))}</td>'
                    f'<td>{esc(f["chapter"])}</td></tr>')
    src_rows = "\n".join(rows)

    status = data.get("status", "draft, not checked by a person")
    hashes = build_hashes(company)
    page = f"""<!DOCTYPE html>
<html lang="{esc(data.get('language', 'en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(data['company'])} · {esc(data['period'])}</title>
<style>
body {{ margin: 0; background: #fff; color: {INK}; font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; }}
main {{ max-width: {WIDTH}px; margin: 0 auto; padding: 32px 20px 48px; }}
h1 {{ font-size: 26px; line-height: 1.25; margin: 0 0 6px; font-weight: 650; }}
h2 {{ font-size: 18px; margin: 40px 0 10px; font-weight: 650; }}
.meta, .note, .key {{ color: {MUTED}; margin: 0; }}
.key {{ margin: 18px 0 4px; font-size: 13px; }}
svg {{ display: block; max-width: 100%; height: auto; overflow: visible; }}
svg text {{ fill: {INK}; font-family: inherit; }}
svg .side {{ font-size: 15px; font-weight: 650; }}
svg .lab {{ font-size: 14px; font-weight: 600; }}
svg .fig {{ font-size: 14px; }}
svg .small {{ font-size: 12px; fill: {MUTED}; }}
.sums {{ padding-left: 20px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
th, td {{ text-align: left; vertical-align: top; padding: 6px 8px; border-bottom: 1px solid #e3e5e8; }}
td.num {{ white-space: nowrap; font-weight: 600; }}
td.quote {{ color: {MUTED}; }}
.status {{ margin-top: 28px; font-size: 13px; color: {MUTED}; }}
.status.draft {{ color: {LOSS}; }}
</style>
</head>
<body data-company="{esc(data['company'])}">
<main>
<h1>{esc(data['title'])}</h1>
<p class="meta">{esc(data['company'])} · {esc(data['period'])} · {esc(data['currency'])}, {esc(words['total'].lower())} {esc(total_text)}</p>
<p class="key">{esc(words['key'])}</p>
{band_svg(data, words)}
{units_html}
{sums}
<section><h2>{esc(words['sources'])}</h2>
<table><thead><tr><th>{esc(words['figure'])}</th><th></th><th>{esc(words['line'])}</th><th>{esc(words['source'])}</th><th>{esc(words['chapter'])}</th></tr></thead>
<tbody>
{src_rows}
</tbody></table></section>
<p class="status{' draft' if is_draft(status) else ''}">{esc(words['status'])}: {esc(status)}</p>
</main>
<!-- build: {json.dumps(hashes, sort_keys=True)} -->
</body>
</html>
"""
    out = company / "money_flow.html"
    out.write_text(page, encoding="utf-8", newline="\n")
    return out


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip())
        return 1
    company = Path(sys.argv[1])
    if not (company / "money_flow.json").exists():
        print(f"no money_flow.json in {company}")
        return 1
    try:
        out = build(company)
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as e:
        print(f"cannot draw: the data file has a fault ({type(e).__name__}: {e}). Run check_money_flow.py first.")
        return 1
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
