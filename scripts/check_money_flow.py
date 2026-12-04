#!/usr/bin/env python3
"""Check a money flow: the data file money_flow.json against the chapters, then the page money_flow.html.

    python check_money_flow.py {company}           check money_flow.json, and the page when it exists
    python check_money_flow.py {company} --final   also refuse a status that is not a dated check by a person

The checks, in words, are in references/checks.md. The short form:
  1. money_flow.json has every part, in the right form and within the length limits.
  2. Every figure is quoted from one chapter line that carries a source, that dates it to the page's
     period, and that marks it neither an estimate nor an inference.
  3. The figure as written in the chapter equals the amount on the page.
  4. The parts of each side add up to no more than the total.
  5. The page was drawn from the current data file and chapters, loads nothing, and draws every figure
     in its own section at its own size.

Python 3 and its standard library only. Prints one line per fault and exits 2 when there is any.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_money_flow as bm  # noqa: E402

LABEL_MAX, TITLE_MAX = 40, 160
TOLERANCE = 0.005
SOURCE = re.compile(r"\[[^\]]*\d[^\]]*\]")
MARKED = re.compile(r"\[\s*(?:ESTIMATE|INFERRED)\b", re.I)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")
WRITTEN = re.compile(r"([-−]?\d[\d,]*(?:\.\d+)?)\s*(%|bn|billion|million|mn|m|k|thousand)?(?![A-Za-z])", re.I)
SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9}
UNIT = {"": 1.0, "k": 1e3, "m": 1e6, "bn": 1e9}
STATUS_DRAFT = "draft, not checked by a person"
STATUS_DONE = re.compile(r"^checked by \S.{0,78} on (\d{4})-(\d{2})-(\d{2})$")
SCORE = re.compile(r"\b(out of (?:5|10)|world[- ]class|best[- ]in[- ]class|strengths|weaknesses|SWOT)\b", re.I)
ADVICE = re.compile(r"\b(should|ought to|recommend(?:s|ed|ation)?|we suggest|it is advisable)\b", re.I)
REQUEST = [
    (re.compile(r"https?:", re.I), "an http address"),
    (re.compile(r"""["'(\s=]//[\w-]"""), "an address that starts with //"),
    (re.compile(r"\b(?:src|srcset)\s*=", re.I), "a src attribute"),
    (re.compile(r"""\bhref\s*=\s*["']?(?!#)""", re.I), "a link"),
    (re.compile(r"url\s*\(", re.I), "a CSS url()"),
    (re.compile(r"@import", re.I), "a CSS @import"),
    (re.compile(r"<\s*(?:link|iframe|object|embed|base|img|video|audio|source|script)\b", re.I), "a tag that loads a file or runs a script"),
    (re.compile(r"\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts)\b"), "a script request"),
]


clean, is_row, table_context = bm.clean, bm.is_row, bm.table_context


def has_period(text, period):
    p = re.escape(clean(period))
    return re.search(rf"(?<!\d){p}(?!\d)", clean(text)) is not None


def parse_written(written):
    """The figure as written, as (number, scale word). None when it holds no number."""
    m = WRITTEN.search(clean(written))
    if not m:
        return None
    return float(m.group(1).replace(",", "").replace("−", "-")), (m.group(2) or "").lower()


def close(a, b):
    return abs(a - b) <= TOLERANCE * max(abs(a), abs(b)) + 1e-9


def check_figure(where, fig, data, chapters, faults, share_ok=True):
    if not isinstance(fig, dict):
        faults.append(f"{where}: a figure must be an object with written, amount or share, period, chapter and quote")
        return
    need = ["written", "period", "chapter", "quote"]
    miss = [k for k in need if not str(fig.get(k, "")).strip()]
    if miss:
        faults.append(f"{where}: missing {', '.join(miss)}")
        return
    has_amount, has_share = "amount" in fig, "share" in fig
    if has_amount == has_share:
        faults.append(f"{where}: give exactly one of amount and share")
        return
    if has_share and not share_ok:
        faults.append(f"{where}: a share is allowed only for a part of the band; write the amount")
        return
    try:
        num = float(fig["share"] if has_share else fig["amount"])
    except (TypeError, ValueError):
        faults.append(f"{where}: the amount or share is not a number")
        return
    if str(fig["period"]).strip() != str(data.get("period", "")).strip():
        faults.append(f"{where}: period {fig['period']!r} is not the page's period {data.get('period')!r}")

    name = str(fig["chapter"]).strip()
    path = chapters.get(name) or chapters.get(name + ".md")
    if path is None:
        faults.append(f"{where}: no chapter file {name!r} in chapters/")
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    quote = clean(fig["quote"])
    hits = [i for i, line in enumerate(lines) if quote and quote in clean(line)]
    if not hits:
        faults.append(f"{where}: the quote is not in {path.name}, letter for letter: {fig['quote'][:80]!r}")
        return

    reasons = []
    for i in hits:
        line = lines[i]
        places = [line]
        if is_row(line):
            header, above = table_context(lines, i)
            places += [header, above]
        brackets = [b for p in places for b in SOURCE.findall(p)]
        if not brackets:
            reasons.append("no source in square brackets with a year or page on that line or its table")
            continue
        if MARKED.search(line):
            reasons.append("the line is marked as an estimate or an inference")
            continue
        # The date of a report is not the date of a figure: a 2025 report also prints 2024 figures and
        # balances. So only the text of the line, or the table's header row, dates the figure.
        period_places = [SOURCE.sub("", line)] + ([places[1]] if is_row(line) else [])
        if not any(has_period(p, fig["period"]) for p in period_places):
            reasons.append(f"the chapter does not date the figure to {fig['period']} on that line "
                           "or in its table header (a source's year does not count)")
            continue
        reasons = None
        break
    if reasons is not None:
        faults.append(f"{where}: {reasons[0]} ({path.name})")
        return

    written = clean(fig["written"])
    if not re.search(r"(?<![\d.,])" + re.escape(written) + r"(?![\d])(?![.,]\d)", quote):
        faults.append(f"{where}: written {fig['written']!r} is not in the quote")
        return
    parsed = parse_written(written)
    if parsed is None:
        faults.append(f"{where}: written {fig['written']!r} holds no number")
        return
    n, word = parsed
    if has_share:
        if word != "%":
            faults.append(f"{where}: a share must be written with % in the chapter")
        elif not close(n, num):
            faults.append(f"{where}: written {fig['written']!r} is {n}%, the share says {num}")
        return
    if word == "%":
        faults.append(f"{where}: written {fig['written']!r} is a percentage; use share, not amount")
        return
    unit = str(data.get("unit", "")).lower()
    in_unit = n * SCALE[word] / UNIT.get(unit, 1.0) if word else n
    if not close(in_unit, num):
        faults.append(f"{where}: written {fig['written']!r} is {in_unit:g} {unit}, the amount says {num:g}")


def check_text(where, text, faults):
    if SCORE.search(str(text)):
        faults.append(f"{where}: scores the company: {SCORE.search(str(text)).group(0)!r}")
    if ADVICE.search(str(text)):
        faults.append(f"{where}: gives advice: {ADVICE.search(str(text)).group(0)!r}")


def check_data(company, data, final):
    faults = []
    for k in ("company", "title", "period", "currency", "unit", "status", "total"):
        if k not in data or data[k] in (None, ""):
            if k != "unit":
                faults.append(f"money_flow.json: missing {k}")
    if faults:
        return faults
    for k in ("company", "title", "period", "currency", "unit", "status"):
        if not isinstance(data.get(k, ""), str):
            faults.append(f"{k}: write it as text in quotes, such as \"2025\"")
    for k in ("money_in", "money_out", "units", "other_sums"):
        if k in data and not isinstance(data[k], list):
            faults.append(f"{k}: write it as a list in square brackets")
    for k in ("total",):
        if not isinstance(data.get(k), dict):
            faults.append(f"{k}: write it as an object with label and figure")
    if faults:
        return faults
    if str(data["unit"]).lower() not in UNIT:
        faults.append(f"unit: {data['unit']!r} is not one of '', 'k', 'm', 'bn'")
    title = str(data["title"]).strip()
    if len(title) > TITLE_MAX:
        faults.append(f"title: {len(title)} characters, at most {TITLE_MAX}")
    if not title.endswith((".", "?")) or re.search(r"[.!?]\s+\S", title[:-1]):
        faults.append("title: write one sentence that ends with a full stop")
    status = str(data["status"]).strip()
    if status != STATUS_DRAFT and not STATUS_DONE.match(status):
        faults.append(f"status: write {STATUS_DRAFT!r} or 'checked by {{name}} on {{YYYY-MM-DD}}'")
    if final and not STATUS_DONE.match(status):
        faults.append("status: --final needs 'checked by {name} on {YYYY-MM-DD}', written after a person checked the page")

    chapters = {p.name: p for p in sorted((company / "chapters").glob("*.md"))}
    if not chapters:
        faults.append(f"no chapters in {company / 'chapters'}")
        return faults

    total = data["total"]
    if not isinstance(total, dict) or not str(total.get("label", "")).strip() or "figure" not in total:
        faults.append("total: needs label and figure")
        return faults
    if len(str(total["label"])) > LABEL_MAX:
        faults.append(f"total: label has {len(str(total['label']))} characters, at most {LABEL_MAX}")
    if "amount" not in total["figure"]:
        faults.append("total: the total needs an amount, not a share")
        return faults
    check_figure("total", total["figure"], data, chapters, faults, share_ok=False)
    try:
        tv = float(total["figure"]["amount"])
    except (TypeError, ValueError):
        return faults
    if tv <= 0:
        faults.append("total: the amount must be above zero")
        return faults

    for side in ("money_in", "money_out"):
        parts = data.get(side) or []
        s = 0.0
        for i, p in enumerate(parts):
            where = f"{side}[{i}]"
            label = str(p.get("label", "")).strip()
            if not label:
                faults.append(f"{where}: needs a label")
            elif len(label) > LABEL_MAX:
                faults.append(f"{where}: label has {len(label)} characters, at most {LABEL_MAX}")
            if "figure" not in p:
                faults.append(f"{where}: needs a figure")
                continue
            check_figure(where, p["figure"], data, chapters, faults)
            try:
                v = bm.value(p["figure"], tv)
            except (KeyError, TypeError, ValueError):
                continue
            if v <= 0:
                faults.append(f"{where}: a part of the band must be above zero; put a loss in other_sums")
            s += v
        if s > tv * (1 + TOLERANCE):
            faults.append(f"{side}: the parts add up to {s:g}, more than the total {tv:g}")

    sales = 0.0
    for i, u in enumerate(data.get("units") or []):
        where = f"units[{i}]"
        name = str(u.get("name", "")).strip()
        if not name or len(name) > LABEL_MAX:
            faults.append(f"{where}: needs a name of at most {LABEL_MAX} characters")
        if "sales" not in u:
            faults.append(f"{where}: needs sales")
            continue
        check_figure(f"{where}.sales", u["sales"], data, chapters, faults, share_ok=False)
        if u.get("result"):
            check_figure(f"{where}.result", u["result"], data, chapters, faults, share_ok=False)
        try:
            sv = float(u["sales"]["amount"])
        except (KeyError, TypeError, ValueError):
            continue
        if sv <= 0:
            faults.append(f"{where}: sales must be above zero")
        sales += sv
    if sales > tv * (1 + TOLERANCE):
        faults.append(f"units: sales add up to {sales:g}, more than the total {tv:g}")

    for i, s in enumerate(data.get("other_sums") or []):
        where = f"other_sums[{i}]"
        label = str(s.get("label", "")).strip()
        if not label or len(label) > LABEL_MAX:
            faults.append(f"{where}: needs a label of at most {LABEL_MAX} characters")
        if "figure" not in s:
            faults.append(f"{where}: needs a figure")
            continue
        check_figure(where, s["figure"], data, chapters, faults, share_ok=False)

    # A figure has one home: the same figure from the same line may not stand twice on the page.
    seen = {}
    try:
        for mark, _label, f in bm.all_figures(data):
            key = (str(f.get("chapter", "")), clean(f.get("quote", "")), clean(f.get("written", "")))
            if key in seen:
                faults.append(f"{mark}: the same figure stands already as {seen[key]}; give each figure one place "
                              "(when the units are drawn, split money in another way, such as by region)")
            else:
                seen[key] = mark
    except (KeyError, TypeError, AttributeError):
        pass

    # Every number in the title is a figure of the page or the period.
    allowed = {re.sub(r"[^\d.]", "", data["period"])} | set(re.findall(r"\d{4}", str(data["period"])))
    try:
        for _mark, _label, f in bm.all_figures(data):
            allowed |= {n.replace(",", "") for n in NUMBER.findall(bm.printed(f, data))}
            allowed |= {n.replace(",", "") for n in NUMBER.findall(clean(f.get("written", "")))}
    except (KeyError, TypeError, ValueError):
        pass
    for n in NUMBER.findall(title):
        if n.replace(",", "") not in allowed:
            faults.append(f"title: the number {n} is not a figure of the page")

    for key in ("units_title", "other_sums_title"):
        sub = str(data.get(key) or "").strip()
        if not sub:
            continue
        if len(sub) > TITLE_MAX or not sub.endswith(".") or re.search(r"[.!?]\s+\S", sub[:-1]):
            faults.append(f"{key}: write one sentence of at most {TITLE_MAX} characters that ends with a full stop")
        for n in NUMBER.findall(sub):
            if n.replace(",", "") not in allowed:
                faults.append(f"{key}: the number {n} is not a figure of the page")
    texts = [("title", title), ("units_title", data.get("units_title", "")),
             ("other_sums_title", data.get("other_sums_title", ""))]
    texts += [(f"{side}[{i}].label", p.get("label", "")) for side in ("money_in", "money_out")
              for i, p in enumerate(data.get(side) or [])]
    texts += [(f"other_sums[{i}].label", s.get("label", "")) for i, s in enumerate(data.get("other_sums") or [])]
    for where, t in texts:
        check_text(where, t, faults)
    return faults


def ribbon_heights(d):
    """The heights at both ends of a ribbon drawn by build_money_flow.ribbon()."""
    n = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", d)]
    if len(n) != 16:
        return None
    y0, y1, y1h, y0h = n[1], n[7], n[9], n[15]
    return y0h - y0, y1h - y1


def attr(tag, name):
    m = re.search(rf'\b{name}="([^"]*)"', tag)
    return m.group(1) if m else None


def check_page(company, data):
    faults = []
    page = company / "money_flow.html"
    text = page.read_text(encoding="utf-8")
    m = re.search(r"<!-- build: (\{.*?\}) -->", text)
    if not m:
        faults.append("page: no record of the files it was drawn from; draw it again")
    elif json.loads(m.group(1)) != bm.build_hashes(company):
        faults.append("page: drawn from an older data file or older chapters; draw it again")
    for rx, what in REQUEST:
        hit = rx.search(text)
        if hit:
            faults.append(f"page: loads something: {what} ({hit.group(0)!r})")

    try:
        figures = bm.all_figures(data)
        tv = float(data["total"]["figure"]["amount"])
    except (KeyError, TypeError, ValueError):
        return faults + ["page: the data file must pass before the page is checked"]
    want = {mark: f for mark, _l, f in figures}

    svgs = {cls: tag for tag, cls in re.findall(r'(<svg class="(\w+)"[^>]*>)', text)}
    band_scale = float(attr(svgs.get("band", ""), "data-scale") or 0)
    unit_scale = float(attr(svgs.get("units", ""), "data-scale") or 0)
    seen = {}
    for tag in re.findall(r"<(?:path|rect|li)\b[^>]*\bdata-figure=\"[^\"]+\"[^>]*>", text):
        seen.setdefault(attr(tag, "data-figure"), []).append(tag)
    for mark in sorted(set(want) - set(seen)):
        faults.append(f"page: {mark} is in the data file and is not drawn")
    for mark in sorted(set(seen) - set(want)):
        faults.append(f"page: {mark} is drawn and is not in the data file")
    for mark, tags in seen.items():
        if mark not in want:
            continue
        if len(tags) != 1:
            faults.append(f"page: {mark} is drawn {len(tags)} times")
            continue
        tag, f = tags[0], want[mark]
        if mark == "total":
            h = float(attr(tag, "height") or 0)
            if abs(h - tv * band_scale) > 1:
                faults.append(f"page: the total is drawn {h:.1f} px tall, its amount needs {tv * band_scale:.1f}")
        elif mark.startswith(("in:", "out:")):
            hh = ribbon_heights(attr(tag, "d") or "")
            need = max(bm.value(f, tv) * band_scale, 1.0)
            if hh is None or any(abs(x - need) > 1 for x in hh):
                faults.append(f"page: {mark} is not drawn as wide as its figure ({need:.1f} px)")
        elif mark.startswith("unit:"):
            w = float(attr(tag, "width") or 0)
            need = abs(float(f["amount"])) * unit_scale
            if abs(w - need) > 1:
                faults.append(f"page: {mark} is drawn {w:.1f} px long, its figure needs {need:.1f}")
    return faults


def main():
    ap = argparse.ArgumentParser(description="Check a money flow data file and page.")
    ap.add_argument("company")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    company = Path(a.company)
    src = company / "money_flow.json"
    if not src.exists():
        print(f"no money_flow.json in {company}")
        return 2
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"money_flow.json is not valid JSON: {e}")
        return 2
    if not isinstance(data, dict):
        print("money_flow.json: the file must hold one object")
        print("1 fault(s)")
        return 2
    try:
        faults = check_data(company, data, a.final)
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        faults = [f"money_flow.json: a part has the wrong form ({type(e).__name__}: {e}); compare it with the template"]
    if (company / "money_flow.html").exists():
        if not faults:
            faults += check_page(company, data)
    elif a.final:
        faults.append("page: money_flow.html is not drawn yet")
    for f in faults:
        print(f)
    if faults:
        print(f"{len(faults)} fault(s)")
        return 2
    print("clean" + ("" if (company / "money_flow.html").exists() else " (the page is not drawn yet)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
