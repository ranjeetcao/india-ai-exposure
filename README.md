# India AI exposure: an exploratory transfer of US occupation scores

An India version of the "theoretical capability versus observed exposure" chart from Anthropic's
[Labor market impacts of AI](https://www.anthropic.com/research/labor-market-impacts) research.
It maps published US occupation-level scores onto Indian employment weights to construct
exploratory exposure indicators by job group. It does not measure actual AI use in India.

![India employment-weighted theoretical and Claude-derived exposure scores](output/india_ai_exposure_chart.png)

<!-- STATUS:START -->
**Exploratory result (2025 labour force survey, 477 million workers):** The India employment-weighted theoretical exposure score is about **32%**, and the Claude-derived proxy is about **5%**. These transfer US occupation scores to Indian employment weights; they do not measure Indian AI adoption, the share of all work performed by AI, or productivity gains.

Selected one-at-a-time scenarios range from 25% to 39% (theoretical) and 4% to 6% (Claude-derived). These are not confidence intervals or bounds on combined uncertainty. See [Sensitivity](#sensitivity).

Sources last checked on 2026-12-09. Checksums of every source file are in [`output/status.json`](output/status.json).
<!-- STATUS:END -->

This is an independent estimate. It is not an Anthropic chart and is not endorsed by Anthropic,
OpenAI or the ILO.

## What the two bars mean

- **Theoretical exposure** is the share of a job's tasks that a language model with tools could
  make at least twice as fast, from Eloundou et al. (2023), "GPTs are GPTs". It is the average of
  the human rating and the GPT-4 rating of their widest measure (gamma). Gamma is used because
  Anthropic's appendix counts a task as feasible whenever Eloundou's beta score is above zero,
  which is what gamma measures.
- **Claude-derived proxy** is Anthropic's observed exposure score for the matching US occupations.
  The source measure filters for feasible tasks and work-related Claude use, adjusts automation
  versus augmentation, and weights tasks by time spent. Reweighting these US occupation scores
  does not reconstruct Indian task patterns or measure Indian adoption.

Both indicators aggregate occupation task scores, first using US projected openings within
ISCO groups, then Indian worker counts across groups. They are not estimates of
the fraction of all Indian task hours exposed. Theoretical ratings date from 2023 and do not
constitute a fresh assessment of current model capabilities.

## What stands out

- About 41% of workers are farmers and farm labourers, whose Claude-derived proxy is close to
  zero. With that many workers, this one group largely sets the overall figures.
- Clerks, business and finance professionals and IT workers are the most exposed groups on both
  measures, but together they are about 5% of the workforce.
- Shop and market sales is the least reliable row. It shows about 20% on the Claude-derived proxy
  across about 45 million workers, which makes it more than a third of the overall proxy figure.
  The score comes from US cashiers and retail salespeople, and most Indian sales workers run or
  staff small shops and market stalls, so it is likely overstated. The
  [sensitivity table](#sensitivity) shows how far the overall figure moves with it.

### The same figures as a radar chart

![India exposure scores by job group, as a radar chart](output/india_ai_exposure_radar.png)

This is the layout Anthropic uses for its own chart. Every spoke is one job group whatever its
size, so the shape is set by small professional groups. The worker counts in brackets, and the
bar chart at the top, show how few workers those are.

The full table is in [`output/india_ai_exposure_by_job_group.csv`](output/india_ai_exposure_by_job_group.csv),
and the detail for all ISCO-08 two-digit groups is in
[`output/india_ai_exposure_by_isco2.csv`](output/india_ai_exposure_by_isco2.csv).

## Sensitivity

The published estimate rests on choices that could reasonably be made differently. Each row below
changes one of them and keeps the rest. The figures cover all workers in the survey. These
scenarios are not confidence intervals, do not test combined changes, and leave out the
occupation mapping.

<!-- SENSITIVITY:START -->
| One assumption changed | Theoretical exposure | Claude-derived proxy |
|---|---|---|
| Published estimate | 32.0% | 4.9% |
| Farmers scored as US farm managers only | 39.1% | 4.8% |
| Farmers scored as US farmworkers only | 24.9% | 5.0% |
| Shop and market sales scored as US cashiers only | 30.9% | 3.8% |
| Shop and market sales scored as US retail salespersons only | 32.2% | 6.1% |
| Theoretical exposure from human ratings only | 28.1% | 4.9% |
| Theoretical exposure from GPT-4 ratings only | 35.9% | 4.9% |
| US occupations weighted equally inside each job group | 29.1% | 3.6% |
<!-- SENSITIVITY:END -->

- **Farmers.** Cultivators are about a third of all workers, so how they are scored largely
  decides the theoretical figure. The published estimate treats them as half US farm managers and
  half US farmworkers. The two rows show each extreme.
- **Shop and market sales.** There is no Indian task data to score this group with. US cashiers
  and US retail salespersons are the two largest US occupations mapped to it, and they bracket
  the result.
- **Ratings.** Eloundou et al. publish a human rating and a GPT-4 rating. The published estimate
  averages them.
- **Weights.** Inside each job group, US occupations are weighted by projected US job openings.
  The last row weights them equally.

One assumption is not in the table: the occupation mapping. Replacing it with the official BLS
crosswalk has not been tested yet.

The table is rebuilt on every run and is also in [`output/sensitivity.csv`](output/sensitivity.csv).

## Method

1. Take observed exposure for 756 US occupations (SOC 2018) from Anthropic and theoretical
   exposure for 798 from Eloundou et al. The 42 occupations with no observed score count towards
   the theoretical figure only.
2. Map each US occupation to an ISCO-08 two-digit group using the mapping in
   [`src/soc_to_isco.py`](src/soc_to_isco.py).
3. Average within each ISCO group, weighting US occupations by O*NET projected job openings.
   113 occupations have no openings figure and take the median of their group.
4. Score Indian cultivators as half US farm managers and half US farmworkers (see Caveats).
5. Weight the ISCO groups by India's employment from ILOSTAT (latest year available) and roll
   them up into 18 job groups.

The United States figure is a rough comparison, not a like-for-like one. It averages US
occupations within the 22 SOC major groups and weights the groups by BLS employment, so it does
not pass through the ISCO mapping.

As a check against the source, Anthropic reports theoretical capability of 94% for computer and
mathematical occupations and 90% for office and administrative support, and observed exposure of
33% for computer and mathematical occupations. This method gives 93%, 82% and 38% for the same US
groups. Anthropic works from task-level data and time spent on each task, which this repository
does not have.

## Caveats

- **The tasks are American.** The scores describe what a US worker in each occupation does. An
  Indian shopkeeper or clerk may do different tasks under the same job title.
- **The usage is global Claude usage**, not Indian usage and not all AI tools. Other AI tools are
  excluded, and the proxy is not an established lower bound on Indian adoption.
- **The occupation mapping is hand-built** and approximate. It was written by an AI model from
  the published structure of both classifications, and it has not been validated against the
  official BLS ISCO-08 to SOC crosswalk. A few groups rest on very few US occupations: street
  vendors on one, and chief executives and legislators on two.
- **Farmers are an assumption.** Indian cultivators are treated as half US farm managers and half
  US farmworkers, because the US "farmers, ranchers and agricultural managers" occupation
  describes a much more managerial job than smallholder farming.
- **Shop and market sales has no such adjustment**, because there is no obvious US occupation to
  blend it with. It is reported as scored, and flagged above.
- Exposure is not job loss. It measures tasks, not jobs.

## Validation needed before making national claims

The 476.6 million workers come from ILOSTAT's occupation series for India. In the 2025 data,
ILOSTAT gives the source as India's Periodic Labour Force Survey, processed by the ILO from the
survey microdata. The 40 occupation groups add up to the published total, so no workers are left
unclassified. The loader takes the latest year and checks for duplicate groups and that the
groups add up to the total.

What has not been checked is the survey's reference period, who it covers, and how the ILO's
definition of employment differs from India's official one. Until that is done, read the total
as the survey's estimate of employment, not as a count of all Indian workers.

The hand-built mapping still needs comparison with the official SOC–ISCO crosswalk, including
review of high-employment groups and quantification of mapping sensitivity. Projected openings
measure hiring flows, not employment stocks; occupation employment weights would be preferable
where available. The equal-weight scenario illustrates sensitivity to this choice.

US figures remain in the machine-readable outputs for reproducibility, but use a different
aggregation route and are excluded from the headline. A defensible country comparison needs
a common aggregation method and aligned population coverage.

## Run it yourself

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHON=.venv/bin/python ./run.sh
```

`run.sh` downloads the source files into `data/`, rebuilds the tables, redraws both charts and
updates the numbers on this page. Nothing needs an account or an API key.

To run the tests, which need no network access:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## Refreshing the data

Nothing refreshes on a timer. A refresh happens only when someone decides to run it.

```bash
./check.sh   # reports which source files have changed since the last refresh; changes nothing
./run.sh     # downloads the sources and rebuilds the tables, the charts and the numbers above
```

`check.sh` compares a fresh download of each source with the checksums in
[`output/status.json`](output/status.json). If nothing has changed, a refresh would produce the
same numbers. The sources change rarely: ILOSTAT adds an employment year about once a year, and
Anthropic or OpenAI may revise their files.

`run.sh` ends by printing which sources and headline numbers changed. The same text is saved to
`data/refresh_summary.txt`, worded as a commit message:

```bash
git add README.md output
git commit -F data/refresh_summary.txt
```

If a download fails or a sanity check in `src/build.py` does not hold, the run stops before
anything on this page is updated.

## How this was built

The first version of this repository, including the code, the occupation mapping and this page,
was written by Claude, Anthropic's AI model, in Claude Cowork, working to the repository owner's
brief. It was then reviewed in Claude Code, which re-ran the pipeline on fresh downloads,
reproduced the published numbers, and added the tests, the sensitivity table and the check script.
A later pass in OpenAI Codex reworded this page and the charts to make clear that the figures are
US occupation scores applied to India's workforce, not measured AI use in India.

The repository owner has verified parts of it by hand, not all of it.

## Sources

| Data | Source | Licence |
|---|---|---|
| Observed exposure, projected openings, SOC structure, BLS employment shares | [Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex) on Hugging Face | CC-BY |
| Theoretical exposure | [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs), Eloundou, Manning, Mishkin and Rock (2023) | MIT |
| India employment by occupation | [ILOSTAT](https://ilostat.ilo.org/), indicator `EMP_TEMP_SEX_OC2_NB_A` | ILO open data terms |

Source files are downloaded at run time and are not stored in this repository.

## Related work

- [apejiyossi-commits/uk-ai-exposure](https://github.com/apejiyossi-commits/uk-ai-exposure): a UK replication of the Anthropic paper.
- [niraj8/india-jobs-ai-exposure](https://github.com/niraj8/india-jobs-ai-exposure): a treemap of Indian occupations with LLM-rated exposure scores.
- [ILO Working Paper 140](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure): a global exposure index built directly on ISCO-08.

## Licence

Code in this repository is under the MIT licence. See [LICENSE](LICENSE).

## Independent provider usage datasets

These datasets describe platform usage in India. They remain separate from the
employment-weighted exposure estimates above, and from each other: message shares,
occupation usage shares and exposure scores have different denominators.

| Provider | India output | Meaning and coverage |
|---|---|---|
| OpenAI Signals v3.0 | [Work-activity usage](output/providers/openai/india_usage.csv), [provenance](output/providers/openai/manifest.json) | Quarterly shares of work-related consumer ChatGPT messages by O*NET intermediate work activity. Fractions, not percentages. Excludes enterprise and Codex. |
| Google ATLAS v1.0 | [Top occupation usage](output/providers/google/india_usage.csv), [provenance](output/providers/google/manifest.json) | Country top-jobs export: only three India occupation rows are published in this asset. Percent units. Missing occupations are not zero; do not renormalize the rows to 100%. April 6–19, 2026 observations. |

Refresh each provider independently, without changing the other provider or the
original exposure outputs:

```bash
.venv/bin/python src/refresh_provider.py openai
.venv/bin/python src/refresh_provider.py google
```

Use `--source-file /absolute/path/to/download` for an offline rebuild from an official
download (OpenAI ZIP, Google CSV). Each refresh validates source columns, India rows,
unique category keys and share ranges before replacing outputs. Raw downloads are
stored in ignored `data/providers/<provider>/source.bin`. Each provider's manifest
records retrieval time, source URL, source and output SHA-256, units and limitations.
`run.sh` continues to refresh the original exposure study only.

To add a provider, add `src/providers/<name>.py` following the existing modules:
source URL, optional ZIP member, country column, required columns, unique keys,
value column and range, and metadata describing units, denominator, period,
licence and limitations. The generic refresh command discovers the module by name;
no changes to other provider modules are needed. A structurally different source
requires extending the parser and adding a representative fixture test.

Sources: [OpenAI Signals data and CC-BY-4.0 attribution](https://openai.com/signals/data-download/)
and [Google ATLAS methodology](https://ai.google/economy/atlas/methodology/).
OpenAI attribution: OpenAI Economic Research, *OpenAI Signals v3.0* (2026),
India rows extracted without changing values. Google attribution: Google,
*AI & Economy ATLAS v1.0* (2026), India rows extracted without changing values.
A dataset-specific Google reuse licence has not been verified; the repository's
MIT code licence does not grant rights to provider data. Consult the source terms
before redistributing Google-derived outputs. Both sources use privacy-protected
aggregates and automated classifications; neither measures national worker adoption.
