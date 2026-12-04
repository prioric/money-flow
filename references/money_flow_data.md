# The data file

`{company}/money_flow.json` holds every figure and label of the page. Start from `assets/money_flow_template.json`. `examples/alder-pipes/money_flow.json` is a filled one.

## The top fields

| Field | What to write |
|---|---|
| `company` | The company's name as the chapters write it. |
| `title` | One sentence of at most 160 characters with a verb, ending in a full stop. Every number in it must be a figure of the page or the period. Example: "Alder Pipes took in €84m in 2025, and Westland paid 46% of it." |
| `period` | The period every figure belongs to, as the chapters write it: `2025`, `FY2025`, `H1 2026`. |
| `currency` | `EUR`, `USD`, `GBP` or another three-letter code. |
| `unit` | The unit of every `amount`: `m` for millions, `bn` for billions, `k` for thousands, or `""` for whole units. |
| `status` | `draft, not checked by a person`. A person changes it to `checked by {name} on {YYYY-MM-DD}`. |
| `units_title` | Optional. One sentence that says what the unit bars show, such as "Specialised Nutrition earned €337m on sales of €1,349m." Every number in it must be a figure of the page. Without it the heading reads "Business units". |
| `other_sums_title` | Optional. One sentence that says what the other sums show, in the same form. Without it the heading reads "Other sums of the period". |
| `language` | Optional. The page's language code, such as `nl`. Default `en`. |
| `page_words` | Optional. Replaces the page's fixed English words, for a page in another language. The keys are in `WORDS` at the top of `scripts/build_money_flow.py`. |

## A figure

Every amount on the page is one figure object:

```json
{"written": "€84m", "amount": 84, "period": "2025",
 "chapter": "03_competition.md", "quote": "| Alder Pipes | €84m | 65% | 5.6% |"}
```

| Field | What to write |
|---|---|
| `written` | The figure exactly as the chapter writes it, with its scale word: `€84m`, `EUR 13,393m`, `$498.2 million`, `1,349`, `−70`. |
| `amount` | The same figure as a number in the page's `unit`. `EUR 1.1 billion` with unit `m` is `1100`. A loss is negative. |
| `share` | In place of `amount`, for a part written as a percentage of the total: `"written": "46%", "share": 46`. Only parts of the band may be shares. |
| `period` | The period of this figure. It must equal the page's `period`. |
| `chapter` | The chapter file name, such as `02_customers.md`. |
| `quote` | A piece of one line of that chapter that holds `written`, copied letter for letter. Bold marks, curly quotes and extra spaces may differ; nothing else may. For a table row, quote the row. |

A table cell with no scale word, such as `3,229` under a header "Revenue 2025, EUR m", is read in the page's `unit`.

## The parts

| Part | What it holds |
|---|---|
| `total` | `label` and `figure`. The figure needs an `amount`. Usually revenue. |
| `money_in` | A list of parts, each with `label` (at most 40 characters) and `figure`. One split of the total: by buyer group, unit, region or channel. |
| `money_out` | A list of parts in the same form. What was paid out and what was left, such as "Paid to member farmers for milk" and "Left as operating profit". Every amount above zero. |
| `units` | A list of units, each with `name` (at most 40 characters), `sales` and optionally `result`, both figures with `amount`. A loss is a negative `result`. |
| `other_sums` | A list of single sums of the period, each with `label` and `figure`, such as a purchase price. |

Leave out any part the chapters give no figure for, or write it as an empty list. The page leaves it off.

## What stays off the page

- A balance at a date: cash, debt, equity, receivables, the book value of a plant.
- A running total over several years.
- An estimate or an inference, including any line marked `[ESTIMATE]` or `[INFERRED]`.
- A figure the chapter does not date to the period on its own line or in its table header.
- An amount you worked out yourself, including the rest of a total.
