---
name: prioric-money-flow
description: "Draws one HTML page that shows where a company's money came from in one period, how big the total was, and where it went, with every band as wide as its amount. Every amount is quoted from a sourced line of the ten chapters the prioric-system-analysis skill writes, and a check refuses any amount it cannot find there. Use when the user asks for the money flow, the money page, where the money comes from and goes, or a revenue and cost picture for {company}."
license: Apache-2.0
metadata:
  author: prioric
  version: "1.0"
---

# The money flow

## Where things are

- `{skill}` is this skill's own folder, the one this file sits in.
- The **working folder** is the folder the agent runs in. `setup.md`, when the system analysis made one, sits in it.
- `{company}/` is the company's folder inside the working folder. It holds `chapters/` from the system analysis. This skill adds `money_flow.json` and `money_flow.html` to it.

`{skill}/examples/alder-pipes/` is a finished company folder: the ten chapters, the data file and the page. Read it before the first run.

## What it makes

One HTML file, `{company}/money_flow.html`. It opens in any browser, offline. It uses the computer's own fonts and loads nothing from the web.

- **The band.** Where the money came from on the left, the total in the middle, where it went on the right. Each band is as wide as its amount.
- **Business units**, when the chapters give sales by unit: sales and operating result as bars on one scale, a loss in red.
- **Other sums of the period**, such as a purchase price or the cost of a plant. They stand on their own and are never added into the band.
- **Every amount and its source**: each figure, the chapter line it was copied from, the source on that line, and the chapter file.

The page shows only what the chapters hold. A side, a section or a part with no figure is left off. When the parts of one side add up to less than the total, the rest of the total stays bare, with no label and no number.

The agent writes figures and labels only, into `money_flow.json`. The script draws the page.

## What it needs

- The ten chapters in `{company}/chapters/`, made by the `prioric-system-analysis` skill. With no chapters, say that the system analysis runs first, and stop.
- Python 3. The scripts use its standard library only. Without Python the agent can write `money_flow.json` and run the checks by hand from [references/checks.md](references/checks.md), but it cannot draw the page.

## The flow

### 1. Read

Read the ten chapters whole. Money sits mostly in the customers, competition, assets, capital moves and sector rules chapters, but any chapter can hold a figure. Read the example's `money_flow.json` beside its chapters.

### 2. Pick the period and the total

Pick one period: the latest full year for which a chapter gives the total with a source and with the year on the same line or in the table header. The total is revenue, or total income for a body that has no sales. Every figure on the page must be of that same period. When no chapter gives a total for any period, tell the person in one line which figure is missing, and stop. Never use a part, such as one revenue line, as the total.

### 3. Pick the parts

- **Where it came from**: one split of the total, such as by buyer group, business unit, region or channel. Pick the split that covers the most of the total.
- **Where it went**: what was paid out (to suppliers, staff, the state, lenders, owners) and what was left (operating profit). Write what was left as what was left, for example "Left as operating profit", never as a payment. A loss is not part of the band; put it in other sums.
- **Business units**: each unit's sales and operating result, when the chapters give both for the period. Each figure stands once on the page, so when the units are drawn, split "Where it came from" another way, such as by region or channel. When the units are the only split there is, draw them as the units and leave "Where it came from" empty.
- **Other sums**: single sums of the period that do not split the total, such as a purchase price.

Draw flows of one period only. A balance at a date (cash, debt, the value of a plant, receivables) stays off the page. A running total over several years (money invested since a fund began) stays off the page. A share of the total is written as a share; never work it out into an amount.

### 4. Write the data file

Copy `{skill}/assets/money_flow_template.json` to `{company}/money_flow.json` and fill it in as [references/money_flow_data.md](references/money_flow_data.md) says. Delete every part you leave empty. For each figure, copy the figure as the chapter writes it into `written`, and copy the piece of the chapter line that holds it into `quote`. When you draw units or other sums, write `units_title` and `other_sums_title` as one sentence each that names the plainest contrast in those figures, such as the unit with the largest result and the unit with a loss. A sentence that only says what the chart is, such as "The units show their sales", is too weak.

### 5. Check the data file

```
python {skill}/scripts/check_money_flow.py {company}
```

Fix every fault and run it again until it is clean. When a figure fails because no chapter line dates it or gives its source, take the figure off the page. Never write a figure the chapters do not hold. When a fault stays that no edit of the data file can clear, stop and give the person that fault in one line.

### 6. Draw the page

```
python {skill}/scripts/build_money_flow.py {company}
```

It writes `{company}/money_flow.html`. Run the check again; it now also checks the page.

### 7. Look at the page

When you can open a browser, open the page and look at it. [references/page.md](references/page.md) says what each part should look like.

### 8. Hand over

Give the person the path of the page and one question: "Are these the right amounts for {period}?"

The page shows `Status: draft, not checked by a person`. When a person has checked every amount against its source, they change `status` in `money_flow.json` to `checked by {name} on {YYYY-MM-DD}`, or tell you to. Never change it on your own. Then draw the page again and run:

```
python {skill}/scripts/check_money_flow.py {company} --final
```

`--final` fails until the status names the person and the date.

## The rules

1. Every amount stands, as written, in a chapter line with a source in square brackets.
2. The chapter line or its table header dates the amount to the page's period. The year of a report is not the year of a figure.
3. Estimates and inferences stay off the page: a line marked `[ESTIMATE]` or `[INFERRED]` is refused.
4. The parts of each side add up to no more than the total.
5. The page describes the money and scores nothing. No grades, no advice.
6. A person checks the page before it reaches anyone outside the run.

## What the check tests

`scripts/check_money_flow.py` tests the form of the data file; that every quote sits in its chapter; that the line carries a source and dates the figure to the period; that the figure as written equals the amount; that the parts fit inside the total; that the title's numbers are figures of the page; that the page was drawn from the current files, loads nothing, and draws every figure at its own size. It exits 2 on a fault. It cannot tell a balance from a flow, or whether a figure belongs in the band or in other sums. The agent judges that and the person checks it. [references/checks.md](references/checks.md) lists every test.

## What this output is

A draft written by a language model from the chapters, which come from public sources. Figures can be copied from the wrong line or the wrong year. A person checks every amount against its source before the page reaches anyone. The authors of this skill take no responsibility for what is made with it.
