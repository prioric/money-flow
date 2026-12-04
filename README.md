# Money flow

An AI agent skill that draws where one company's money came from in one period, how big the total was, and where it went. It reads the ten chapters that the [prioric-system-analysis](https://github.com/prioric/system-analysis) skill writes, and makes one HTML file:

1. **The band.** Where the money came from on the left, the total in the middle, where it went on the right. Every band is as wide as its amount.
2. **Business units**, when the chapters give them: sales and operating result as bars on one scale, a loss in red.
3. **Other sums of the period**, such as a purchase price, each standing on its own.
4. **Every amount and its source**: the chapter line each figure was copied from, and the source on that line.

Every amount on the page is copied from a chapter line that carries a source and the year. A check refuses any amount it cannot find there, any line marked as an estimate or an inference, and any parts that add up to more than the total. The page shows only what the chapters hold: a part with no figure is left off.

The page opens in any browser, offline. It uses the computer's own fonts and loads nothing from the web. The agent writes figures and labels only, into one data file; a Python script draws the page. The scripts use Python 3 and its standard library only.

The skill follows the open [Agent Skills](https://agentskills.io) format: a `SKILL.md` with the instructions, reference files the agent reads, and two Python scripts, one that draws and one that checks.

## Install

Install the system analysis skill first. Then copy this folder into the folder your agent reads skills from, under the name `prioric-money-flow`. For Claude Code:

```
git clone https://github.com/prioric/money-flow.git ~/.claude/skills/prioric-money-flow
```

For another agent, copy the folder where that agent finds its skills, or point the agent at `SKILL.md`.

## First run

Run the system analysis for a company first, so its ten chapters exist. Then ask your agent: "Draw the money flow for {company}."

The agent reads the chapters, picks one period, writes `{company}/money_flow.json`, checks it against the chapters, draws `{company}/money_flow.html`, and checks the page.

## What you get

```
{company}/
  chapters/          from the system analysis
  money_flow.json    every figure, with the chapter line it was copied from
  money_flow.html    the page
```

## What is here

| Path | What is in it |
|---|---|
| `SKILL.md` | The instructions the agent follows. |
| `references/money_flow_data.md` | The data file, field by field, and what stays off the page. |
| `references/page.md` | What the page shows, part by part. |
| `references/checks.md` | Every check, in words. |
| `assets/money_flow_template.json` | The empty data file. |
| `scripts/build_money_flow.py` | Draws the page from the data file. |
| `scripts/check_money_flow.py` | Checks the data file against the chapters, and the page. Exits 2 on a fault. |
| `examples/alder-pipes/` | Alder Pipes, an invented pipeline builder: the ten chapters, the data file and the page. |

To draw and check the example:

```
python scripts/build_money_flow.py examples/alder-pipes
python scripts/check_money_flow.py examples/alder-pipes
```

## What this output is

A draft written by a language model from the chapters, which come from public sources. A figure can be copied from the wrong line or the wrong year, and the check cannot tell a balance from a flow. A person checks every amount against its source before the page reaches anyone. The page's status line records that check. The authors take no responsibility for what is made with it.

## License

Apache License 2.0. See `LICENSE`.
