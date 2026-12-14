# India AI exposure: who does the work AI can do, and what AI is used for

[![Tests](https://github.com/ranjeetcao/india-ai-exposure/actions/workflows/tests.yml/badge.svg)](https://github.com/ranjeetcao/india-ai-exposure/actions/workflows/tests.yml)

India's most AI-exposed job groups (clerks, business and finance professionals, IT workers) are
about 30 million people, 5% of the workforce. About 41% of workers farm. The usage data that AI
companies publish for India points the same way: computer and mathematical work is 26% of
Claude's usage in India, and farm work is 0.02%.

This repository does two things with published data. It applies US occupation-level AI exposure
scores to India's workforce, and it sets the India usage data from Anthropic, OpenAI and Google
beside the result. It does not measure how many Indian workers use AI. It is an independent
analysis, written largely by AI models;
[what has been checked](#who-made-this-and-what-has-been-checked) is listed below.

## Exposure estimate

![Bar chart of India's 18 job groups by number of workers, with theoretical exposure and Claude-derived proxy scores for each](output/india_ai_exposure_chart.png)

<!-- STATUS:START -->
**Exploratory result (2025 employment, 596 million workers).** US occupation scores, reweighted to India's occupations, give:

- **Theoretical exposure: 26% to 44%** on Eloundou's widest measure, depending on how farmers, shop workers, the two sets of ratings and the weights are treated. The choices published here give 34%. Eloundou's two narrower measures give 21% and 8%.
- **Claude-derived proxy: 3% to 6%** over the same choices, and 5% on the published ones.
- **Outside farming** (349 million workers) the published choices give 36% and 7.5%. Farming is shown separately because its score rests on an assumption about how to score Indian farmers from US occupations.

These figures transfer US occupation scores to Indian employment. They do not measure Indian AI adoption, the share of all work performed by AI, or productivity gains. The ranges are not confidence intervals. See [Sensitivity](#sensitivity).

Worker counts are the labour force survey's occupation shares, scaled to the ILO's modelled employment total. The survey's own weights add up to 477 million workers, which is too few for India's population. See [docs/METHODS.md](docs/METHODS.md#indias-worker-counts).

Sources last checked on 2026-12-10. Checksums of every source file are in [`output/status.json`](output/status.json).
<!-- STATUS:END -->

### What the two bars mean

- **Theoretical exposure** is the share of a job's tasks that a language model with tools could
  make at least twice as fast, as rated in Eloundou et al. (2023), "GPTs are GPTs". The ratings
  date from 2023.
- **Claude-derived proxy** is Anthropic's observed exposure score. A task counts once it has been
  seen at least 100 times in Anthropic's samples of Claude usage, which are not specific to
  India. It is not a measure of how much Claude is used.

Both are scores for US occupations. Each Indian job group gets the scores of the US occupations
matched to it. Full definitions are in [docs/METHODS.md](docs/METHODS.md).

### What stands out

- **Few workers are in the most exposed jobs.** Clerks, business and finance professionals and
  IT workers are the only groups that score high on both measures, and together they are about
  30 million people, 5% of the workforce. Managers match clerks on the theoretical score but
  are far lower on the proxy.
- **Farming decides the overall figure, and it is the least certain part.** About 41% of workers
  are farmers and farm labourers. Their theoretical score of 32% supplies 13 of the 34 points in
  the overall figure. About two thirds of that comes from one US occupation: farmers, ranchers
  and agricultural managers, which human raters put at 39% and GPT-4 at 69%. The ILO's index,
  which scores occupations directly, treats farm occupations as not exposed. Outside farming the
  figures are 36% and 7.5%.
- **A handful of US occupations carry the result.** Ten US occupations supply 56% of the
  theoretical figure. Each occupation's contribution is in
  [`output/india_ai_exposure_by_us_occupation.csv`](output/india_ai_exposure_by_us_occupation.csv).
- **Shop and market sales is the least reliable row outside farming.** It shows about 16% on the
  Claude-derived proxy across about 56 million workers, which makes it nearly a third of the
  overall proxy figure. More than half of the score comes from one US occupation, retail
  salespersons. Most Indian sales workers run or staff small shops and market stalls, so it is
  likely overstated.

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

### Sensitivity

Each row changes one assumption and keeps the rest. The reasoning behind each row is in
[docs/METHODS.md](docs/METHODS.md#sensitivity).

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

The ranges quoted above come from varying five of these together: the farmers' split, the
scoring of shop and market sales, the choice of ratings, the weights and the scoring of farm
labourers. None of this is a confidence interval.

## Measured usage in India

![Two bar charts of the ten largest work activities in India on Claude and on ChatGPT](output/india_ai_usage_chart.png)

<!-- USAGE:START -->
**Measured usage in India** (Claude: May 2026. ChatGPT: April to June 2026. Google: 6 to 19 April 2026.)

- **ChatGPT** (share of work-related consumer ChatGPT messages in India): the largest work activities are edit written materials or documents (13.9%), create visual designs or displays (7.1%) and program computer systems or production equipment (6.2%).
- **Claude** (share of all Claude usage in India, including personal and coursework use): the largest work activities are gather information from physical or electronic sources (9.1%), advise others on the design or use of technologies (6.4%) and prepare informational or instructional materials (5.6%). By occupation group, the largest are Computer and Mathematical (26.2%), Educational Instruction and Library (14.9%) and Arts, Design, Entertainment, Sports, and Media (11.8%). About 44% of Claude's India usage is for work, 36% is personal and 20% is coursework.
- **Google** (Gemini app and AI Mode) publishes only India's top 3 occupation groups, which are narrower groups than Claude's: Business Operations Specialists (11.4%), Computer Occupations (11.0%) and Art and Design Workers (10.2%). It classes about 11% of its India conversations as work.

Claude and ChatGPT both publish 120 of the same work activities for India. The rank correlation between the two lists is 0.50, where 1 would be the same order and 0 no relation.

These are shares of each platform's own usage. They are not on a common scale, and none of them counts how many Indian workers use AI.
<!-- USAGE:END -->

How to read it:

- **Compare the order, not the percentages.** Claude's shares are of all its usage, including
  personal and coursework use. ChatGPT's are of work-related consumer messages only.
- **Missing is not zero.** Each company leaves out activities and groups below its privacy
  thresholds. Google publishes only its top three occupation groups for India, and they are
  narrower groups than Claude's.
- **Each company classifies its own usage with its own model.** Some of the difference between
  platforms will be a difference between classifiers.
- **The periods differ.** ChatGPT's quarter is the one that contains Claude's month, although
  OpenAI has since published July to September 2026.

### A cross-check against the exposure estimate

The Claude-derived proxy and the usage data disagree about where Claude is used, and the usage
data is the one that was measured in India. US sales occupations supply 36% of the proxy
figure, but sales is 8% of India's Claude usage. Computer and mathematical occupations supply 7%
of the proxy and 26% of the usage. Farm occupations supply 8% of the proxy and 0.02% of the
usage. The reason is the workforce weights: the proxy gives each occupation's score to every
Indian worker in that job group, whether or not they use Claude.

## Limits

- **The scores are American.** They describe what a US worker in each occupation does. Nothing
  Indian enters the exposure estimate except the number of workers in 40 occupation groups.
- **Most Indian workers are self-employed**: 56% in the labour force survey's own report for
  2025, and 73% in ILOSTAT's series from the same survey. The US task lists mostly describe
  wage jobs.
- **Farming is an assumption.** Cultivators are scored as half US farm managers and half US
  farmworkers. The half is a judgement, not a measurement.
- **The occupation mapping is hand-built.** It was written by an AI model and then audited by
  one against the ILO's ISCO-08 definitions, which corrected 40 of 798 assignments. It has not
  been checked by a person or against the official BLS crosswalk.
- **Many groups rest on very few US occupations.** In nine ISCO groups, holding 45% of Indian
  workers, either three or fewer US occupations supply the score or one occupation carries more
  than 60% of the weight.
- **Worker counts follow the ILO's definition of employment**, which gives 596 million workers.
  India's official count for 2025 is 616 million.
- **Exposure is not job loss.** It scores tasks, not jobs, and says nothing about adoption.

## Who made this and what has been checked

The code, the occupation mapping and this page were written by AI models (Claude and OpenAI
Codex) to the repository owner's brief. The repository owner has verified parts of it by hand,
not all of it.

| Check | Done by | Result |
|---|---|---|
| Published tables rebuilt from the source files in [`sources/`](sources) | Automated test, on every change | Must match byte for byte |
| Every published exposure figure recomputed with independently written code | AI review, 14 December 2026 | All matched |
| All 798 occupation assignments read against the ILO's ISCO-08 definitions | AI review, 14 December 2026 | 40 corrected; 24 doubtful and 9 split occupations left as they were. Each is listed in [docs/mapping_audit.csv](docs/mapping_audit.csv) |
| Each source's description and licence compared with the provider's own documentation | AI review, 14 December 2026 | Corrected where wrong; see [CHANGELOG.md](CHANGELOG.md) |
| Occupation mapping compared with the official BLS ISCO-08 to SOC crosswalk | Not done | |
| Job-group shares compared with the PLFS annual report's occupation tables | Not done | |
| Five occupations traced by hand from source file to chart | Not done | |

A review by an AI model is weaker evidence than a check by a person. To report an error, open an
issue on this repository.

## Use the data

| File | What it holds |
|---|---|
| [`india_ai_exposure_by_job_group.csv`](output/india_ai_exposure_by_job_group.csv) | The 18 job groups on the chart: workers and both scores |
| [`india_ai_exposure_by_isco2.csv`](output/india_ai_exposure_by_isco2.csv) | The same for all 40 ISCO-08 two-digit groups |
| [`india_ai_exposure_by_us_occupation.csv`](output/india_ai_exposure_by_us_occupation.csv) | Which US occupations stand in for each group, and what each adds to the overall figures |
| [`sensitivity.csv`](output/sensitivity.csv), [`headline.json`](output/headline.json) | The sensitivity table and the overall figures |
| [`india_usage_by_work_activity.csv`](output/india_usage_by_work_activity.csv) | Claude and ChatGPT usage shares in India by work activity |
| [`india_usage_by_occupation_group.csv`](output/india_usage_by_occupation_group.csv) | Claude and Google usage shares in India by occupation group |

Every column is described in [docs/DATA.md](docs/DATA.md), with the sources and their licences.
To cite this repository, use [CITATION.cff](CITATION.cff). Changes to the published numbers are
recorded in [CHANGELOG.md](CHANGELOG.md).

## Run it yourself

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m pytest                         # rebuilds the tables from sources/ and compares
.venv/bin/python -I src/build.py sources output    # the same rebuild, by hand
```

It needs Python 3.9 or newer (the automated tests run on 3.11 and 3.13), and no account, API key
or network access. Refreshing from new
downloads is described in [docs/REFRESH.md](docs/REFRESH.md).

## Related work

- [ILO Working Paper 140](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure): a global exposure index built directly on ISCO-08.
- [Mishra (2026), "The Privilege of Exposure"](https://arxiv.org/abs/2606.13314): three exposure indices mapped to PLFS 2025, on caste and exposure among graduates.
- [niraj8/india-jobs-ai-exposure](https://github.com/niraj8/india-jobs-ai-exposure): LLM-rated exposure scores for 127 Indian occupation groups.
- [apejiyossi-commits/uk-ai-exposure](https://github.com/apejiyossi-commits/uk-ai-exposure): began as a UK replication of the Anthropic paper and is now a working paper on young workers.

## Licence

Code is under the MIT licence; see [LICENSE](LICENSE). The data in `sources/` and
`output/providers/` stays under each provider's own terms, listed in
[docs/DATA.md](docs/DATA.md#sources-and-licences). The Inter typeface in `assets/fonts/` is under
the SIL Open Font License.
