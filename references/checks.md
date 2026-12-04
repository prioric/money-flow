# The checks

`scripts/check_money_flow.py {company}` runs every test below and prints one line per fault. It exits 2 on any fault and 0 when the files are clean. Without Python, go through the list by hand and write the result to `{company}/checks.md`. The page itself needs Python to be drawn.

## The data file

1. `money_flow.json` is valid JSON with `company`, `title`, `period`, `currency`, `unit`, `status` and `total`. `unit` is `""`, `k`, `m` or `bn`.
2. The title is one sentence of at most 160 characters that ends with a full stop. Every number in it is a figure of the page or the period. The same holds for `units_title` and `other_sums_title` when they are written.
3. `status` is `draft, not checked by a person` or `checked by {name} on {YYYY-MM-DD}`. With `--final`, only the second form passes.
4. Every figure has `written`, `period`, `chapter`, `quote`, and exactly one of `amount` and `share`. The total, the units and the other sums take `amount` only. Every label and unit name has at most 40 characters.
5. The quote sits in the named chapter file, inside one line. Before the comparison both texts lose their bold and italic marks (`**`, `__`, `*`), curly quotes become straight, and each run of spaces becomes one space. Nothing else is forgiven.
6. The figure has a source: a square bracket with a digit in it, such as `[Alder annual report 2025, p. 22, April 2026]`. It sits on the quoted line. For a table row it may sit instead in the row, in the table's header row, or on the one line just above the table, with at most one blank line between.
7. The quoted line carries no `[ESTIMATE]` and no `[INFERRED]` mark.
8. The figure's `period` equals the page's `period`, and the chapter dates it: the period text sits on the quoted line outside its source brackets, or in the table's header row. The year in a source's name does not count, because a report of one year also prints other years and balances.
9. `written` sits in the quote. Read as a number with its scale word (`k`, `thousand`, `m`, `million`, `bn`, `billion`, `%`), it equals `amount` in the page's unit, or `share`, within 0.5%. A share must be written with `%`.
10. Shares become amounts (total × share ÷ 100). The parts of `money_in` add up to no more than the total, within 0.5%, and the same for `money_out`. Every part of the band is above zero. The sales of the units add up to no more than the total.
11. Each figure stands once on the page: the same figure from the same chapter line may not appear in two places, such as a unit's sales in the band and again in the unit bars.
12. No title or label scores the company ("out of 10", "world-class", "strengths", "weaknesses") or gives advice ("should", "recommend").

## The page

These run once the data file is clean and the page exists.

13. The page carries a record of the files it was drawn from, and the record matches the current `money_flow.json` and every chapter. When it does not, the page is older than its inputs and must be drawn again.
14. The page loads nothing: no `http:` or `https:` address, no address that starts with `//`, no `src` or `srcset`, no link other than one to a place on the page, no CSS `url()` or `@import`, no tag that loads a file, no script.
15. Every figure of the data file is drawn once, in its own section, with its `data-figure` mark, and every mark on the page is a figure of the data file. Each band is as tall as its figure on the page's one scale, at both ends, within 1 pixel. Each unit bar is as long as its figure on the bars' one scale, within 1 pixel. A figure that shows only in the source list fails.

## What the checks cannot see

The checks prove the form, the quotes, the sources, the dates, the sums and the drawing. They cannot tell a balance from a flow, a running total from a year's figure, or whether a figure belongs in the band or in other sums. They cannot tell whether a label names the right thing. The person who checks the page does that.
