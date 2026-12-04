# The page

`scripts/build_money_flow.py {company}` draws `{company}/money_flow.html` from `money_flow.json`. The page is one HTML file with the drawings inline. It opens offline in any browser and uses the computer's own fonts.

## From top to bottom

1. **The title** from the data file, and under it the company, the period, the currency and the total.
2. **The key**: "A band is as wide as its amount. A share is drawn as that part of the total. Where the parts of one side add up to less than the total, the rest of the total has no band."
3. **The band.**
   - The total stands in the middle as a grey block, 420 pixels tall. That height sets the page's one scale.
   - "Where it came from" stands on the left, one box per part, top to bottom in the order of the data file. A blue-green ribbon joins each box to the total, as tall as the part's amount at both ends.
   - "Where it went" stands on the right in the same way, with orange ribbons.
   - The ribbons fill the total from the top down. When the parts of one side add up to less than the total, the rest of the total has no ribbon on that side, no label and no number.
   - A box is at least as tall as its ribbon and its two lines of text: the label in bold and the figure under it. A share prints as its percentage.
   - A side with no parts is not drawn, and the band gets narrower.
4. **Business units**, when the data file has units, under `units_title` when it is written. A note says the page does not add the units up. One row per unit, largest sales first. The sales bar is dark, the operating result bar under it is grey, and both start from one zero line on one scale. A loss is red, runs left of the zero line and prints with a minus sign.
5. **Other sums of the period**, when the data file has them: one line each, the figure in bold, then the label. The note says each sum stands on its own.
6. **Every amount and its source**: one row per figure, with the figure as printed, its label, the quoted chapter line (a table row reads as its cells with a dot between them; a line already shown in the row above reads "Same line as above."), the source bracket that closes the quoted sentence, or for a table row the bracket of its row, header or the line above, and the chapter file.
7. **The status line.** In red while it says draft.

## Amounts as printed

The page prints each amount from `amount`, with the currency sign and the unit: `€2,410m`, `$61.5m`, `−€12m`. It keeps as many decimals as `amount` has and puts a comma between thousands. The chapter's own wording stands in the source list.

## Looking at it

- Every label fits inside its box. A label wraps to two lines inside the box; a label of more than about 70 characters cannot fit, and the data file limits labels to 40.
- No ribbon crosses a box other than its own.
- On a narrow window the drawings shrink with the page. Open it at full width to read the figures.
