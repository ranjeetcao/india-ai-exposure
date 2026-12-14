# Methods

How the exposure estimate is built, what each figure means, and what has not been validated.
The front page is [README.md](../README.md).

## Terms

- **SOC** is the US Standard Occupational Classification. The scores come at its six-digit
  level (2018 edition), such as `41-2011` for cashiers.
- **O\*NET** is the US Department of Labor's database of occupations and their tasks, built on
  SOC.
- **ISCO-08** is the ILO's international classification of occupations. India's employment data
  is published at its two-digit level: 40 groups, such as `52` for sales workers.
- **PLFS** is India's Periodic Labour Force Survey.

## The two measures

**Theoretical exposure** comes from Eloundou, Manning, Mishkin and Rock (2023), "GPTs are GPTs".
They rated each O\*NET task for whether a language model could make it at least twice as fast.
The ratings were done once by people and once by GPT-4. They publish three occupation-level
measures:

- **alpha**: the share of tasks a language model can speed up with no extra tools;
- **beta**: the same, with tasks that need extra tools built on the model counted as half;
- **gamma**: the same, with those tasks counted in full. The paper calls this measure zeta;
  gamma is its column name in the data file.

The published estimate uses gamma and averages the human and GPT-4 ratings. Gamma is used
because Anthropic's appendix counts a task as feasible whenever Eloundou's beta score is above
zero, which is what gamma measures. Anthropic's own chart appears to use the GPT-4 ratings
alone: its published task scores are zero for almost every task GPT-4 rated as not feasible,
which is not true of the human ratings. The row "GPT-4 ratings only" in the sensitivity table
is therefore the closest like-for-like figure.

**Claude-derived proxy** is Anthropic's observed exposure score, from its research
[Labor market impacts of AI](https://www.anthropic.com/research/labor-market-impacts).
Anthropic counts a task once it has been seen at least 100 times in two of its usage samples
(about four million conversations: work-related Claude.ai use and all API traffic), and only
if Eloundou's ratings say a language model could do it. A task Claude only assists with counts
half; a task handed over entirely counts in full. Tasks are weighted by the time they take.
Anthropic says the score can be read loosely as "the share of a job being performed or
accelerated by an LLM", but is "not a pure percentage of task coverage". It is not a measure
of how much Claude is used: a task seen 100 times counts the same as one seen a million times.
Anthropic's samples are not limited to one country, and its appendix does not say how they are
spread across countries.

Both measures are scores for US occupations. Reweighting them to India's occupations does not
reconstruct Indian task patterns or measure Indian adoption.

## Steps

1. Take observed exposure for 756 US occupations from Anthropic and theoretical exposure for 798
   from Eloundou et al. Where one SOC code has several O\*NET variants, their ratings are
   averaged. The 42 occupations with no observed score count towards the theoretical figure
   only.
2. Map each US occupation to an ISCO-08 two-digit group using the mapping in
   [`src/soc_to_isco.py`](../src/soc_to_isco.py).
3. Average within each ISCO group, weighting US occupations by US employment in 2022 from the
   BLS Employment Projections, which count all workers including the self-employed. The BLS
   reports 25 of the occupations in 12 combined rows; each combined row is split equally among
   its occupations.
4. Score the three farming groups from hand-picked US occupations instead: cultivators and
   subsistence farmers as half US farm managers (`11-9013`) and half US farmworkers (`45-2092`
   and `45-2093`), and farm labourers as US farmworkers.
5. Weight the ISCO groups by India's employment by occupation from ILOSTAT (latest year
   available) and roll them up into 18 job groups.
6. Scale the worker counts to the ILO's modelled estimate of India's total employment for the
   same year. Every group keeps its share of workers, so this changes the counts on the chart
   and none of the exposure figures.

The US occupations that stand in for each ISCO group, with their weights, are listed in
[`output/india_ai_exposure_by_us_occupation.csv`](../output/india_ai_exposure_by_us_occupation.csv).

## Sensitivity

The table on the front page changes one assumption per row.

- **Farmers.** Cultivators are about 30% of all workers, so how they are scored largely
  decides the theoretical figure. The published estimate treats them as half US farm managers
  and half US farmworkers, because the US "farmers, ranchers and agricultural managers"
  occupation describes a much more managerial job than smallholder farming. The first two rows
  show each extreme, and the third applies the farmworker score to the 21 million subsistence
  farmers only.
- **Farm labourers.** The published estimate scores them as US farmworkers. The US occupations
  that the mapping puts in their group are 61% landscaping and groundskeeping workers by
  employment, who score lower. The fourth row uses that mix.
- **Shop and market sales.** There is no Indian task data to score this group with, and no
  obvious US occupation to blend it with. US retail salespersons and US cashiers are two of the
  three largest US occupations mapped to it. The two rows show the result if the whole group
  were scored as one or the other.
- **Ratings.** Eloundou et al. publish a human rating and a GPT-4 rating. The published estimate
  averages them.
- **Which tasks count.** The published estimate uses gamma. The beta and alpha rows move the
  theoretical figure more than any other row, from about 34% down to 21% or 8%.
- **Weights.** Inside each job group, US occupations are weighted by US employment, so a job
  group's score reflects the mix of occupations in the United States, not in India. The last
  row weights them equally.

**Several changed together.** Varying five assumptions together gives the ranges quoted on the
front page: the farmers' split between a quarter and three quarters farm managers, the three
ways of scoring shop and market sales, the three choices of ratings, employment or equal
weights, and the two ways of scoring farm labourers. All 108 combinations use gamma. The ranges
are the lowest and highest results. They are not confidence intervals.

One assumption is not in the table: the occupation mapping. Correcting the 40 assignments an
audit found wrong moved the two figures by less than half a point each. Replacing the mapping
with the official BLS crosswalk has not been tested.

## The occupation mapping

The mapping was written by an AI model from the published structure of both classifications. In
December 2026 every assignment was read, by an AI model, against the ILO's "ISCO-08 Structure
and definitions".

- 40 of 798 assignments were in the wrong two-digit group. They are corrected in the
  `CORRECTED` table in `src/soc_to_isco.py`, each with the ISCO-08 unit group that names the
  occupation or describes its tasks. One of them, supervisors of landscaping workers, moves to
  the cultivators' group, which is scored only from the farm occupations above, so it no
  longer enters the estimate.
- 24 are doubtful: the audit could not settle the right group. In some of them it judged the
  present group wrong but had more than one candidate to replace it. They are unchanged.
- 9 are occupations that ISCO-08 itself splits between two groups, such as fast food and
  counter workers. They are unchanged.

All 73 are listed in [mapping_audit.csv](mapping_audit.csv), with the ISCO-08 unit group and the
reason for each. For two of them the audit did not check its reasoning against the text of the
ISCO-08 definition, and the file says which. The audit was done by an AI model and has not been
checked by a person.

Comparison with the official BLS ISCO-08 to SOC crosswalk can settle the doubtful and split
cases. It cannot settle whether the US mix of occupations inside a group resembles the Indian
one.

In nine ISCO groups, holding 45% of Indian workers, either three or fewer US occupations supply
the score or one occupation carries more than 60% of the weight. Street vendors rest on one US
occupation and chief executives and legislators on two.

## India's worker counts

The occupation shares come from ILOSTAT's occupation series for India. In the 2025 data,
ILOSTAT gives the source as the Periodic Labour Force Survey, processed by the ILO from the
survey microdata. The 40 occupation groups add up to the survey's total, so no workers are left
unclassified.

The survey's weights add up to too few people. In the 2025 data they give 903 million people
aged 15 and over and 477 million workers, while India has about 1.1 billion people of that age.
The share of adults in work is almost the same on both measures: 53% in the survey and 54% in
the ILO's modelled estimates, which use United Nations population figures. So the survey's
occupation shares are kept and only the total is replaced, which gives 596 million workers.
This assumes the survey undercounts every occupation by the same proportion, which has not been
checked.

India's official figures from the same survey are higher. The
[PLFS annual report for 2025](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1774607827733_3e8964a9-268b-4cc9-ad65-cfc8a9e32f08_Press_note_AR_PLFS_2025_23032025_V2.1_26032026_final.pdf)
counts 616 million workers (61.6 crore) and puts 57.4% of adults in work, on its "usual status"
definition. ILOSTAT applies its own definition of employment to the survey and gets 53%. Most of
the gap is among women: 38.8% in the official report against 32.5% in ILOSTAT. So the 596
million used here is below the official count, and women's work, much of it in farming, is
likely under-represented. Exactly how the two definitions differ has not been checked.

The farming share is consistent across sources. The official report puts 43.0% of workers in
agriculture by industry, ILOSTAT's industry series gives 41.5%, and the occupation groups here
give 41%.

## The United States figures

`output/headline.json` also holds two figures for the United States. They are a rough
comparison, not a like-for-like one: they average US occupations within the 22 SOC major groups
and weight the groups by BLS employment, so they do not pass through the ISCO mapping. They are
not shown on the front page.

As a check against the source, Anthropic reports theoretical capability of 94% for computer and
mathematical occupations and 90% for office and administrative support, and observed exposure of
33% for computer and mathematical occupations. This method gives 90%, 81% and 36% for the same
US groups. Most of the gap in the first two is the choice of ratings: with GPT-4 ratings alone
this method gives 93% and 88%. Anthropic works from task-level scores and the time spent on each
task. It publishes the task scores but not the time weights, so this repository starts from its
occupation scores.

## Measured usage

Each provider's India rows are copied into `output/providers/<provider>/` without changing any
value, with a manifest recording the source URL, checksums, units, licence and limitations.

| Provider | What the extract holds |
|---|---|
| Anthropic Economic Index, release 2026-06-26 | Monthly percentage of India's Claude usage (chat and Cowork on Free, Pro and Max plans) by O\*NET work activity and by occupation, plus India's split between work, personal and coursework use. |
| OpenAI Signals v3.0 | Quarterly shares of work-related consumer ChatGPT messages by O\*NET intermediate work activity, as fractions. Excludes enterprise messages and Codex. |
| Google AI & Economy ATLAS v1.0 | India's row in Google's geography file, for the Gemini app and AI Mode, 6 to 19 April 2026: the share of conversations classed as work, the top three languages and the top three occupation groups. |
| O\*NET 30.2 | Names of the work activities. Not usage data. |

Nothing is added up across providers. Claude's latest published month is set beside the ChatGPT
quarter that contains it. Google's data file calls each occupation figure a percentage share;
its methodology page calls it relative volume per capita. Google's groups are SOC minor groups,
narrower than the major groups Claude's usage is published by.
