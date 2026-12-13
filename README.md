# Dispute Evidence Desk

[Download the full source and test suite](dispute-evidence-desk-source.zip). The archive preserves the folder layout used by the commands below; extract it before running them. The browser demo runs directly from this repository.


**Which merchant disputes can an analyst review today, and which are still waiting for evidence?** A payment-operations portfolio project using entirely fictional cases, timelines, and requirements.

[Open the interactive demo](https://rpate2000.github.io/dispute-evidence-desk/) · [Read the SQLite audit](review.sql)

## The decision

A clean historical snapshot matters more than the largest disputed amount: evidence logged after the selected day cannot make a case ready as of that day. An unexpired case requires the evidence types listed for its synthetic reason. On the final day it is still eligible; on the next day it is classified as expired, even if evidence eventually arrives.

In the **4,800-case browser sample** on day 74, a 24-day intake window and a 15-day deadline ceiling produce **1,235 cases**. Of those, **81** are ready, **560** await evidence, and **594** are expired. With **480 minutes** and earliest deadline first, **19** ready cases fit in **476 minutes** and total **$13,675.53 in disputed value**, not recovered money.

Try day 64, 14 intake days, Cancellation, Web, 3 deadline days, a USD 500 minimum, 240 minutes, and highest value first. The scope narrows to 10 cases, with 1 scheduled for 25 minutes and USD 1,038.09 in disputed value. The live **What changed?** panel distinguishes a scope change from a planning change, compares against the preceding view, and the CSV records the exact inputs used.

## Model and controls

- **Scope:** snapshot day, intake lookback, reason, channel, upper deadline horizon (includes expired cases), minimum disputed amount.
- **Planning:** available analyst minutes and either earliest deadline or highest disputed value first. The heuristic allocates all eligible cases that fit the remaining minutes in order, skipping oversized cases; it is not an optimizer.
- **Workday strip:** a proportional block for each scheduled case, hatched unused time, and a keyboard-accessible exact interval list. Relative minutes run from the start of the block; colors identify reasons, not priority. It redraws once with a short animation after a material change and stays still with reduced motion.
- **Evidence contact sheet:** per reason and evidence type, show missing / required. No inference of authenticity, validity, actual representment deadlines, or recoveries.
- **Decision register:** scheduled/ready/gap/expired, exact cents, IDs, deadlines, and inputs. The CSV exports every scoped row while the page previews up to 12. Values use a fictional USD-only book; there is no FX, PII, external feed, or claimed employer result.

## Reproduce the evidence

```sh
python generate.py --out data --demo docs/cases.js
node --test tests/engine.test.cjs
python tests/audit.py
python tests/audit.py 120000
python tests/audit_scale.py data
python -m http.server 8000 --directory docs
```

Default seed **1277** creates **1,850,000 disputes** and **4,313,567 timestamped evidence receipts** (**6,163,567 meaningful linked records**). This is the full reproducible corpus, not the browser sample. The repository excludes the generated raw CSVs; the commands above recreate both complete relations locally. `data/disputes.csv` has one row per case; `data/evidence.csv` has one row per logged evidence type and relates by case ID. The static app ships a 4,800-case slice with 11,214 receipts flattened into arrival-day fields, for a sub-250 KB dataset. The Python generator and SQLite audit use standard-library dependencies only. Each of five parity scenarios compares outcomes, all cells of the evidence matrix, the time budget and the actual allocation sequence against the browser engine. The separate full-scale audit streams the exported CSVs and independently reloads them into SQLite; it checks primary keys, case-to-evidence linkage, chronological consistency, allowed evidence kinds, and baseline scope/status parity. In the full corpus, the identical day-74 scope yields **470,696** cases: **27,497** evidence-ready, **217,234** gaps, and **225,965** expired. Counts match exactly in both independent audit paths. The optional browser test requires Playwright and Chromium: `python tests/browser.py`.

| Skill | Working evidence |
| :-- | :-- |
| Payments workflows and controls | [Evidence cutover, reason requirements, and priority](engine.js), [deadline and no-lookahead tests](engine.test.cjs) |
| SQL and audit reconciliation | [SQLite joins and window conditions](review.sql), [independent parity tests](audit.py) |
| Python synthetic-data modeling | [Seeded case and evidence generator](generate.py) |
| Dashboard UX and UAT | [Evidence sheet and eight controls](index.html), [live comparison and export](app.js), [real browser scenarios](browser.py) |

**Visual fingerprint:** warm paper `#f8f1e8`, vermilion `#ac3728`, dark oxblood `#381c1a`; oversized serif masthead, stamped dossier mark, full-width ruled contact sheet, proportional workday strip, and labeled status bands. The design uses native form controls and preserves numeric labels on the evidence bars. Browser QA checked 1,440, 390, and 320 px, including keyboard filtering, a combined scenario, CSV consistency, empty results, and reset.
