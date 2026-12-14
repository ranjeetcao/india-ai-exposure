# Changelog

Changes to the published numbers and to what the page claims. Newest first.

## 1.0.0, 14 December 2026

Five reviews by AI models looked at reproducibility, the method, the occupation mapping, outside
sources and the page itself. Their findings led to the changes below.

**Numbers**

- Farm labourers, 44 million workers, were scored from every US occupation mapped to their
  group, and 60% of that weight was US landscaping and groundskeeping workers. The three farming
  groups are now scored from US farm managers and US farmworkers only.
- 40 of the 798 occupation assignments put a US occupation in the wrong ISCO-08 group. They are
  corrected.
- Together these moved the theoretical figure from 32.3% to 34.0% and the Claude-derived proxy
  from 4.5% to 4.7%. Building trades moved most, from 21% to 11%, because US construction
  supervisors had been counted as tradespeople.
- The page now leads with ranges (26% to 44%, and 3% to 6%) and with the figures outside
  farming, not with one figure.

**Corrections of fact**

- Google's ATLAS data is released under CC BY 4.0 through an official download. The page had
  said no licence was stated. The extract now comes from the official file.
- The Claude-derived proxy was described as "tasks seen in Claude use" on a "share of tasks"
  axis. Anthropic says its score is "not a pure percentage of task coverage".
- India's official PLFS figures (616 million workers) are now set beside ILOSTAT's (596
  million).

**The repository**

- The source files are committed in `sources/`, and a test rebuilds the published tables from
  them and compares byte for byte.
- The radar chart is removed. Every job group had the same spoke whatever its size, so the
  picture suggested the opposite of the finding.
- The usage chart shows each platform's largest activities in its own panel, because the two
  are not on a common scale.
- Methods, data descriptions and refresh instructions moved from the README into `docs/`.

**Found by a further AI review of these changes, before they were merged**

- The page said farming's theoretical score comes "almost entirely" from US farmers and ranchers.
  They supply about two thirds of it.
- The page said the shop and market sales score comes mostly from US cashiers, retail salespeople
  and fast food counter workers. More than half comes from retail salespersons alone, and fast
  food counter workers have a proxy score of zero.
- The proxy figure outside farming is 7.47%. It was published as 7.5% and then shown as 8%.
  A figure that sits on a half is now shown as it is, on the page and on the chart.
- India's self-employment share is given from both the labour force survey's report (56%) and
  ILOSTAT (73%), not from ILOSTAT alone.
- The 73 occupation assignments the mapping audit flagged are published in
  `docs/mapping_audit.csv`.

## 10 December 2026

- **Occupation weights.** US occupations inside each group were weighted by projected job
  openings, read from a file that used an older version of the US occupation codes. 113 of the
  798 occupations had no usable figure there and were given a placeholder weight. Fast food and
  counter workers, one of the largest US occupations, was among them. The weights are now 2022
  US employment from a table that uses the same codes as the scores. This moved the theoretical
  figure from 32.0% to 32.3% and the Claude-derived proxy from 4.9% to 4.5%.
- **Worker counts.** The survey's own weights add up to 477 million workers, too few for India's
  population. Counts are now scaled to the ILO's modelled total of 596 million. Shares and
  scores did not change.
- **Sensitivity.** Rows added for Eloundou's two narrower measures.
- **Measured usage.** A chart of Claude, ChatGPT and Google usage data for India added.

## 9 December 2026

- First version: US occupation scores applied to India's employment by job group, with a
  sensitivity table, tests and a script that reports whether any source has changed.
- Wording changed throughout to say that the figures are US occupation scores applied to India's
  workforce, not measured AI use in India.
