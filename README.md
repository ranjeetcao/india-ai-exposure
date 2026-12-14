# India AI exposure and usage: what the published data shows

Two views of AI and work in India, built only from data the AI companies and statistical
agencies publish:

1. **Measured usage.** What Claude, ChatGPT and Google's AI are used for in India, from the usage
   data each company publishes, side by side.
2. **Exposure estimate.** An India version of the "theoretical capability versus observed
   exposure" chart from Anthropic's
   [Labor market impacts of AI](https://www.anthropic.com/research/labor-market-impacts)
   research. It applies published US occupation-level scores to Indian employment by job group.

Neither view counts how many Indian workers use AI. This is an independent analysis. It is not
endorsed by Anthropic, OpenAI, Google or the ILO.

## Measured usage: what Claude, ChatGPT and Google's AI are used for in India

![Bar chart of India usage shares by work activity for Claude and ChatGPT, and by occupation group for Claude and Google](output/india_ai_usage_chart.png)

<!-- USAGE:START -->
**Measured usage in India** (Claude: May 2026. ChatGPT: April to June 2026. Google: 6 to 19 April 2026.)

- **ChatGPT** (share of work-related consumer ChatGPT messages in India): the largest work activities are edit written materials or documents (13.9%), create visual designs or displays (7.1%) and program computer systems or production equipment (6.2%).
- **Claude** (share of all Claude usage in India, including personal and coursework use): the largest work activities are gather information from physical or electronic sources (9.1%), advise others on the design or use of technologies (6.4%) and prepare informational or instructional materials (5.6%). By occupation group, the largest are Computer and Mathematical (26.2%), Educational Instruction and Library (14.9%) and Arts, Design, Entertainment, Sports, and Media (11.8%). About 44% of Claude's India usage is for work, 36% is personal and 20% is coursework.
- **Google** (Gemini app and AI Mode) publishes only India's top 3 occupation groups, which are narrower groups than Claude's: Business Operations Specialists (11.4%), Computer Occupations (11.0%) and Art and Design Workers (10.2%). It classes about 11% of its India conversations as work.

Claude and ChatGPT both publish 120 of the same work activities for India. The rank correlation between the two lists is 0.50, where 1 would be the same order and 0 no relation.

These are shares of each platform's own usage. They are not on a common scale, and none of them counts how many Indian workers use AI.
<!-- USAGE:END -->

### How to read the usage chart

- **Each bar is a share of that platform's own usage in India.** Claude's shares are of all its
  usage, including personal and coursework use. ChatGPT's are of work-related consumer messages
  only. A Claude bar and a ChatGPT bar for the same activity are therefore not on the same scale.
  Compare which activities lead on each platform, not the two percentages.
- **Missing is not zero.** Each company leaves out activities and groups that fall below its
  privacy thresholds. The chart says "not published" where that happens.
- **Google publishes only its top three occupation groups for India**, and they are narrower
  groups than Claude's: Google's "Computer Occupations" is one part of Claude's "Computer and
  Mathematical". Google's data file calls each figure a percentage share; its methodology page
  calls it relative volume per capita. Either way it is not the same measure as Claude's share
  of usage, so it is drawn on its own scale.
- **The periods differ.** Claude's figures are for the latest month Anthropic has published.
  ChatGPT's are for the quarter that contains that month, although OpenAI has since published
  July to September 2026. Google's are for two weeks in April 2026.
- **Each company classifies its own usage with its own model.** Claude and ChatGPT both use the
  O*NET list of work activities, and Claude and Google both use US occupation groups. Some of the
  difference between platforms will be a difference between classifiers.
- **Nothing is added up across providers.** There is no combined score.

The tables behind the chart are
[`output/india_usage_by_work_activity.csv`](output/india_usage_by_work_activity.csv) and
[`output/india_usage_by_occupation_group.csv`](output/india_usage_by_occupation_group.csv). They
are built from one extract per provider:

| Provider | India extract | What it is |
|---|---|---|
| Anthropic Economic Index, release 2026-06-26 | [Usage by activity and occupation](output/providers/anthropic/india_usage.csv), [provenance](output/providers/anthropic/manifest.json) | Monthly percentage of India's Claude usage (chat and Cowork on Free, Pro and Max plans) by O*NET work activity and by occupation, plus India's split between work, personal and coursework use. |
| OpenAI Signals v3.0 | [Work-activity usage](output/providers/openai/india_usage.csv), [provenance](output/providers/openai/manifest.json) | Quarterly shares of work-related consumer ChatGPT messages by O*NET intermediate work activity. Fractions, not percentages. Excludes enterprise and Codex. |
| Google ATLAS v1.0 | [India's row](output/providers/google/india_usage.csv), [provenance](output/providers/google/manifest.json) | India's row in Google's published geography file, for the Gemini app and AI Mode, 6 to 19 April 2026: the share of conversations classed as work, the top three languages and the top three occupation groups. Other occupation groups are not published, so they are missing, not zero. |
| O*NET 30.2 | [Activity names](output/providers/onet/iwa_reference.csv), [provenance](output/providers/onet/manifest.json) | Names of the work activities. Not usage data. |

Each extract copies the provider's rows for India without changing any value. Each manifest
records the source URL, the SHA-256 of the source file and of the extract, the units, the licence
and the limitations.

## Exposure estimate: US occupation scores applied to India's workforce

The rest of this page, down to "Run it yourself", is about this estimate.

![India employment-weighted theoretical and Claude-derived exposure scores](output/india_ai_exposure_chart.png)

<!-- STATUS:START -->
**Exploratory result (2025 employment, 596 million workers).** US occupation scores, reweighted to India's occupations, give:

- **Theoretical exposure: 26% to 44%** on Eloundou's widest measure, depending on how farmers, shop workers, the two sets of ratings and the weights are treated. The choices published here give 34%. Eloundou's two narrower measures give 21% and 8%.
- **Claude-derived proxy: 3% to 6%** over the same choices, and 5% on the published ones.
- **Outside farming** (349 million workers) the published choices give 36% and 8%. Farming is shown separately because its score rests on an assumption about how to score Indian farmers from US occupations.

These figures transfer US occupation scores to Indian employment. They do not measure Indian AI adoption, the share of all work performed by AI, or productivity gains. The ranges are not confidence intervals. See [Sensitivity](#sensitivity).

Worker counts are the labour force survey's occupation shares, scaled to the ILO's modelled employment total. The survey's own weights add up to 477 million workers, which is too few for India's population. See [Method](#method).

Sources last checked on 2026-12-10. Checksums of every source file are in [`output/status.json`](output/status.json).
<!-- STATUS:END -->

This is an independent estimate. It is not an Anthropic chart.

## What the two bars mean

- **Theoretical exposure** is the share of a job's tasks that a language model with tools could
  make at least twice as fast, from Eloundou et al. (2023), "GPTs are GPTs". It is the average of
  the human rating and the GPT-4 rating of their widest measure (gamma). Gamma is used because
  Anthropic's appendix counts a task as feasible whenever Eloundou's beta score is above zero,
  which is what gamma measures. Their two narrower measures give much lower figures, shown in
  the [sensitivity table](#sensitivity). Anthropic's own chart appears to use the GPT-4 ratings
  alone: its published task scores are zero for almost every task GPT-4 rated as not feasible,
  which is not true of the human ratings. The row "GPT-4 ratings only" in the sensitivity table
  is therefore the closest like-for-like figure.
- **Claude-derived proxy** is Anthropic's observed exposure score for the matching US occupations.
  Anthropic counts a task once it has been seen at least 100 times in two of its usage samples
  (about four million conversations: work-related Claude.ai use and all API traffic), and only
  if Eloundou's ratings say a language model could do it. A task Claude only assists with counts
  half; a task handed over entirely counts in full. Tasks are weighted by the time they take.
  Anthropic says the score can be read loosely as "the share of a job being performed or
  accelerated by an LLM", but is "not a pure percentage of task coverage". It is not a measure
  of how much Claude is used: a task seen 100 times counts the same as one seen a million times.
  Reweighting these US occupation scores does not reconstruct Indian task patterns or measure
  Indian adoption.

Both indicators aggregate occupation task scores, first using US employment within ISCO
groups, then Indian worker counts across groups. They are not estimates of
the fraction of all Indian task hours exposed. Theoretical ratings date from 2023 and do not
constitute a fresh assessment of current model capabilities.

## What stands out

- **Few workers are in the most exposed jobs.** Clerks, business and finance professionals and
  IT workers score highest on both measures, and together they are about 30 million people, 5%
  of the workforce.
- **Farming decides the overall figure, and it is the least certain part.** About 41% of workers
  are farmers and farm labourers. Their theoretical score of 32% supplies 13 of the 34 points in
  the overall figure, and it comes almost entirely from one US occupation: farmers, ranchers
  and agricultural managers, which human raters put at 39% and GPT-4 at 69%. The ILO's index,
  which scores occupations directly, treats farm occupations as not exposed. Outside farming the
  figures are 36% and 8%.
- **A handful of US occupations carry the result.** Ten US occupations supply 56% of the
  theoretical figure. Each occupation's contribution is in
  [`output/india_ai_exposure_by_us_occupation.csv`](output/india_ai_exposure_by_us_occupation.csv).
- **Shop and market sales is the least reliable row outside farming.** It shows about 16% on the
  Claude-derived proxy across about 56 million workers, which makes it nearly a third of the
  overall proxy figure. The score comes mostly from US cashiers, retail salespeople and fast
  food counter workers. Most Indian sales workers run or staff small shops and market stalls, so
  it is likely overstated. The [sensitivity table](#sensitivity) shows how far the overall
  figure moves with it.

### How this compares with other estimates

No published figure is directly comparable. Other studies count the share of workers whose
occupation is exposed; this estimate averages a task score over all workers. The pattern across
job groups agrees: clerical, finance and IT work is most exposed and farm work least.

| Source | Figure | What it counts |
|---|---|---|
| [ILO Working Paper 140](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure) (2025) | One in four workers worldwide, 3.3% in the highest category. No India figure in the text. | Workers in occupations with some exposure to generative AI, scored directly on ISCO-08. Farm occupations are "not exposed". |
| [World Bank, South Asia Development Update](https://thedocs.worldbank.org/en/doc/e59d0c80ed5c4a928630c9d2295ea0ad-0360012025/original/SADU25b-Full-Version-10-3-2025.pdf) (October 2025) | 22% of jobs in South Asia; 7% exposed with low complementarity. | Jobs whose skills overlap with what generative AI can do. |
| This repository | 26% to 44% theoretical, 3% to 6% Claude-derived proxy | The average, over all workers, of a US occupation score. Not a share of workers. |

The ILO paper argues against the approach used here. It says crosswalks from US occupation data
involve "tenuous assumptions about the similarity of detailed occupations in the technologically
advanced context of the USA to other countries".

### A cross-check against measured Claude usage in India

The proxy and the usage data at the top of this page disagree about where Claude is used, and the
usage data is the one that was measured in India. US sales occupations supply 36% of the proxy
figure, but sales is 8% of India's Claude usage. Computer and mathematical occupations supply 7%
of the proxy and 26% of the usage. Farm occupations supply 8% of the proxy and 0.02% of the
usage. The reason is the workforce weights: the proxy gives each occupation's score to every
Indian worker in that job group, whether or not they use Claude.

### The same figures as a radar chart

![India exposure scores by job group, as a radar chart](output/india_ai_exposure_radar.png)

This is the layout Anthropic uses for its own chart. Every spoke is one job group whatever its
size, so the shape is set by small professional groups. The worker counts in brackets, and the
bar chart above, show how few workers those are.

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
| Published estimate | 34.0% | 4.7% |
| Farmers scored as US farm managers only | 40.3% | 4.5% |
| Farmers scored as US farmworkers only | 27.8% | 5.0% |
| Subsistence farmers scored as US farmworkers only | 33.4% | 4.8% |
| Farm labourers scored from every US occupation mapped to their group, mostly landscaping workers | 33.5% | 4.7% |
| Shop and market sales scored as US cashiers only | 33.6% | 4.1% |
| Shop and market sales scored as US retail salespersons only | 34.9% | 6.3% |
| Theoretical exposure from human ratings only | 29.5% | 4.7% |
| Theoretical exposure from GPT-4 ratings only | 38.5% | 4.7% |
| Theoretical exposure with tasks that need extra tools counted as half | 21.2% | 4.7% |
| Theoretical exposure from a language model with no extra tools | 8.3% | 4.7% |
| US occupations weighted equally inside each job group | 33.2% | 3.8% |
<!-- SENSITIVITY:END -->

- **Farmers.** Cultivators are about a third of all workers, so how they are scored largely
  decides the theoretical figure. The published estimate treats them as half US farm managers and
  half US farmworkers. The first two rows show each extreme, and the third applies the
  farmworker score to the 21 million subsistence farmers only.
- **Farm labourers.** The published estimate scores them as US farmworkers. The US occupations
  that the mapping puts in their group are 61% landscaping and groundskeeping workers by
  employment, who score lower. The fourth row uses that mix.
- **Shop and market sales.** There is no Indian task data to score this group with. US retail
  salespersons and US cashiers are two of the three largest US occupations mapped to it. The two
  rows show the result if the whole group were scored as one or the other.
- **Ratings.** Eloundou et al. publish a human rating and a GPT-4 rating. The published estimate
  averages them.
- **Which tasks count.** The published estimate uses Eloundou's widest measure (gamma): a task
  counts in full whether a language model can speed it up alone or only with extra tools built
  on it. Their middle measure (beta) counts tasks that need extra tools as half. Their narrowest
  (alpha) leaves those tasks out. This choice moves the theoretical figure more than any other
  row, from about 34% down to 21% or 8%.
- **Weights.** Inside each job group, US occupations are weighted by US employment. The last row
  weights them equally.

**Several changed together.** The table changes one assumption at a time. Varying five of them
together gives the ranges quoted at the top: the farmers' split between a quarter and three
quarters farm managers, the three ways of scoring shop and market sales, the three choices of
ratings, employment or equal weights, and the two ways of scoring farm labourers. All 108
combinations use Eloundou's widest measure.

One assumption is not in the table: the occupation mapping. Correcting the 40 assignments an
audit found wrong moved the two figures by less than half a point each (see Caveats). Replacing
the mapping with the official BLS crosswalk has not been tested yet.

The table is rebuilt on every run and is also in [`output/sensitivity.csv`](output/sensitivity.csv).

## Method

1. Take observed exposure for 756 US occupations (SOC 2018) from Anthropic and theoretical
   exposure for 798 from Eloundou et al. The 42 occupations with no observed score count towards
   the theoretical figure only.
2. Map each US occupation to an ISCO-08 two-digit group using the mapping in
   [`src/soc_to_isco.py`](src/soc_to_isco.py).
3. Average within each ISCO group, weighting US occupations by US employment in 2022 from the
   BLS Employment Projections, which count all workers including the self-employed. The BLS
   reports 25 of the occupations in 12 combined rows; each combined row is split equally among
   its occupations.
4. Score the three farming groups from hand-picked US occupations instead: cultivators and
   subsistence farmers as half US farm managers and half US farmworkers, and farm labourers as
   US farmworkers (see Caveats).
5. Weight the ISCO groups by India's employment by occupation from ILOSTAT (latest year
   available) and roll them up into 18 job groups.
6. Scale the worker counts to the ILO's modelled estimate of India's total employment for the
   same year. Every group keeps its share of workers, so this changes the counts on the charts
   and none of the exposure figures.

Step 6 is there because the labour force survey's weights add up to too few people. In the 2025
data they give 903 million people aged 15 and over and 477 million workers, while India has
about 1.1 billion people of that age. The share of adults in work is almost the same on both
measures: 53% in the survey and 54% in the ILO's modelled estimates, which use United Nations
population figures. So the survey's occupation shares are kept and only the total is replaced,
which gives 596 million workers.

The US occupations that stand in for each ISCO group, with their weights, are listed in
[`output/india_ai_exposure_by_us_occupation.csv`](output/india_ai_exposure_by_us_occupation.csv).

**Correction, 10 December 2026.** Until this date, step 3 weighted US occupations by projected job
openings, read from a file that used an older version of the US occupation codes. 113 of the 798
occupations had no usable figure there and were given a placeholder weight. Fast food and
counter workers, one of the largest US occupations, was among them. The weights now come from a
table that uses the same codes as the scores, and all 798 occupations have a figure. This moved
the theoretical figure from 32.0% to 32.3% and the Claude-derived proxy from 4.9% to 4.5%.

**Correction, 14 December 2026.** A review found two more problems. Farm labourers, 44 million
workers, were scored from every US occupation mapped to their group, and 60% of that weight was
US landscaping and groundskeeping workers. They are now scored as US farmworkers. And 40 of the
798 occupation assignments put a US occupation in the wrong ISCO group; they are corrected.
Together these moved the theoretical figure from 32.3% to 34.0% and the Claude-derived proxy from
4.5% to 4.7%. Building trades moved most, from 21% to 11%, because US construction supervisors
had been counted as tradespeople.

The United States figure (in [`output/headline.json`](output/headline.json), not shown on this
page) is a rough comparison, not a like-for-like one. It averages US
occupations within the 22 SOC major groups and weights the groups by BLS employment, so it does
not pass through the ISCO mapping.

As a check against the source, Anthropic reports theoretical capability of 94% for computer and
mathematical occupations and 90% for office and administrative support, and observed exposure of
33% for computer and mathematical occupations. This method gives 90%, 81% and 36% for the same US
groups. Anthropic works from task-level scores and the time spent on each task. It publishes
the task scores but not the time weights, so this repository starts from its occupation scores.

## Caveats

- **The tasks are American.** The scores describe what a US worker in each occupation does. An
  Indian shopkeeper or clerk may do different tasks under the same job title.
- **The usage behind the proxy is not Indian usage.** Anthropic's samples are not limited to one
  country, and its appendix does not say how they are spread across countries. Other AI tools
  are excluded, and the proxy is not an established lower bound on Indian adoption.
- **The occupation mapping is hand-built** and approximate. It was written by an AI model from
  the published structure of both classifications. In December 2026 every assignment was checked
  against the ILO's ISCO-08 definitions. 40 of 798 were wrong and are corrected, each with the
  ISCO-08 unit group that names the occupation. Another 24 are doubtful, and 9 are occupations
  that ISCO-08 itself splits between two groups; these are unchanged. The audit was also done by
  an AI model and has not been checked by a person or against the official BLS ISCO-08 to SOC
  crosswalk.
- **Many groups rest on very few US occupations.** In nine ISCO groups, holding 45% of Indian
  workers, either three or fewer US occupations supply the score or one occupation carries more
  than 60% of the weight. Street vendors rest on one US occupation and chief executives and
  legislators on two.
- **Farmers are an assumption.** Indian cultivators are treated as half US farm managers and half
  US farmworkers, because the US "farmers, ranchers and agricultural managers" occupation
  describes a much more managerial job than smallholder farming. The half is a judgement, not
  a measurement.
- **Shop and market sales has no such adjustment**, because there is no obvious US occupation to
  blend it with. It is reported as scored, and flagged above.
- Exposure is not job loss. It measures tasks, not jobs.

## Validation needed before making national claims

The occupation shares come from ILOSTAT's occupation series for India. In the 2025 data,
ILOSTAT gives the source as India's Periodic Labour Force Survey, processed by the ILO from the
survey microdata. The 40 occupation groups add up to the survey's total, so no workers are left
unclassified. The loader takes the latest year and checks for duplicate groups and that the
groups add up to the total.

The worker counts are scaled to the ILO's modelled total (see [Method](#method)). That assumes
the survey undercounts every occupation by the same proportion, which has not been checked. If
it misses some kinds of worker more than others, the shares would shift, and the exposure
figures with them.

India's official figures from the same survey are higher. The
[PLFS annual report for 2025](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1774607827733_3e8964a9-268b-4cc9-ad65-cfc8a9e32f08_Press_note_AR_PLFS_2025_23032025_V2.1_26032026_final.pdf)
counts 616 million workers (61.6 crore) and puts 57.4% of adults in work, on its "usual status"
definition. ILOSTAT applies its own definition of employment to the survey and gets 53%. Most of
the gap is among women: 38.8% in the official report against 32.5% in ILOSTAT. So the 596 million
used here is below the official count, and women's work, much of it in farming, is likely
under-represented. Exactly how the two definitions differ has not been checked.

The farming share is consistent across sources. The official report puts 43.0% of workers in
agriculture by industry, ILOSTAT's industry series gives 41.5%, and the occupation groups here
give 41%.

The hand-built mapping still needs comparison with the official SOC–ISCO crosswalk. That
comparison can settle the 24 doubtful assignments and the 9 split occupations. It cannot settle
whether the US mix of occupations inside a group resembles the Indian one.

Inside each job group, the weights are US employment, so a job group's score reflects the mix of
occupations in the United States, not in India. The equal-weight scenario illustrates
sensitivity to this choice.

US figures remain in the machine-readable outputs for reproducibility, but use a different
aggregation route and are excluded from the headline. A defensible country comparison needs
a common aggregation method and aligned population coverage.

## Run it yourself

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHON=.venv/bin/python ./run.sh
```

`run.sh` downloads the source files into `data/`, rebuilds the exposure tables, redraws both
exposure charts and updates the exposure numbers on this page. `./usage.sh` does the same for the
measured-usage section. Nothing needs an account or an API key.

To run the tests, which need no network access:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## Refreshing the data

Nothing refreshes on a timer. A refresh happens only when someone decides to run it.

```bash
./check.sh                           # reports which source files have changed; changes nothing
PYTHON=.venv/bin/python ./run.sh     # downloads the sources and rebuilds tables, charts and numbers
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

### Refreshing the usage data

```bash
PYTHON=.venv/bin/python ./usage.sh
```

`usage.sh` downloads each provider's file, keeps the India rows, rebuilds the two usage tables,
redraws the usage chart and updates the usage figures at the top of this page. The Anthropic file
is about 220 MB. One provider can be refreshed without touching the others:

```bash
.venv/bin/python src/refresh_provider.py openai
```

- **Offline rebuild.** Add `--source-file /absolute/path/to/download` to rebuild from a file
  downloaded earlier (Anthropic CSV, OpenAI ZIP, Google CSV, O*NET text file). The manifest then
  records when the extract was rebuilt, not when the file was downloaded.
- **Checks.** Each refresh checks the source columns, that the India rows exist, that row keys
  are unique and that shares are in range, before it replaces anything. A failed refresh leaves
  the previous extract and every other provider untouched.
- **Raw downloads** are kept in ignored `data/providers/<provider>/source.bin`.
- **New releases.** The Anthropic and O*NET URLs name a specific release. To move to a newer one,
  change the URL and the dataset name in `src/providers/`. OpenAI's URL has no version in it, so
  the script warns when that file changes and the version named in `src/providers/openai.py`
  needs checking.
- **Adding a provider.** Add `src/providers/<name>.py` following the existing modules. The
  settings a module can define are listed at the top of `src/refresh_provider.py`. A provider
  only appears in the chart once `src/usage.py` and `src/chart.py` are taught how to read it.

## How this was built

The first version of this repository, including the code, the occupation mapping and this page,
was written by Claude, Anthropic's AI model, in Claude Cowork, working to the repository owner's
brief. It was then reviewed in Claude Code, which re-ran the pipeline on fresh downloads,
reproduced the published numbers, and added the tests, the sensitivity table and the check script.
A later pass in OpenAI Codex reworded this page and the charts to make clear that the figures are
US occupation scores applied to India's workforce, not measured AI use in India. Codex also added
the OpenAI and Google extracts. Putting the providers side by side in one chart was the
repository owner's idea; the Anthropic extract, the usage tables and the usage chart were then
built in Claude Code.

The repository owner has verified parts of it by hand, not all of it.

## Sources

| Data | Source | Licence |
|---|---|---|
| Observed exposure, SOC structure, BLS employment shares by major group | [Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex) on Hugging Face | CC-BY |
| Theoretical exposure | [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs), Eloundou, Manning, Mishkin and Rock (2023) | MIT |
| US employment by occupation | US Bureau of Labor Statistics, Employment Projections 2022–32, Table 1.2. Downloaded from the copy in [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs) (`data/occupation_2023_final.xlsx`) | Public domain (US government) |
| India employment by occupation | [ILOSTAT](https://ilostat.ilo.org/), indicator `EMP_TEMP_SEX_OC2_NB_A` | ILO open data terms |
| India total employment | [ILOSTAT](https://ilostat.ilo.org/), ILO modelled estimates, indicator `EMP_2EMP_SEX_AGE_NB_A` | ILO open data terms |
| Claude usage in India | [Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex), release 2026-06-26, report "Cadences" | CC-BY |
| ChatGPT usage in India | [OpenAI Signals v3.0](https://openai.com/signals/data-download/), OpenAI Economic Research (2026) | CC BY 4.0 |
| Google AI usage in India | [Google AI & Economy ATLAS v1.0](https://ai.google/economy/atlas/), Iscenko et al. (2026), [methodology](https://ai.google/economy/atlas/methodology/) | CC BY 4.0 |
| Work activity names | [O*NET 30.2 Database](https://www.onetcenter.org/database.html), U.S. Department of Labor, Employment and Training Administration | CC BY 4.0 |

Source files for the exposure estimate are downloaded at run time and are not stored in this
repository. The usage extracts in `output/providers/` are stored here: they hold the providers'
India rows, unchanged, with the attribution each licence asks for in the manifest beside them.

All three usage sources are privacy-protected aggregates classified by automated models.

## Related work

- [apejiyossi-commits/uk-ai-exposure](https://github.com/apejiyossi-commits/uk-ai-exposure): began as a UK replication of the Anthropic paper and is now a working paper on young workers.
- [niraj8/india-jobs-ai-exposure](https://github.com/niraj8/india-jobs-ai-exposure): LLM-rated exposure scores for 127 Indian occupation groups.
- [ILO Working Paper 140](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure): a global exposure index built directly on ISCO-08.

## Licence

Code in this repository is under the MIT licence. See [LICENSE](LICENSE). The MIT licence does
not cover the data in `output/providers/`, which stays under each provider's own terms, listed
under [Sources](#sources).
