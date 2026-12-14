# Data

Every published table, column by column, then the sources and their licences. All files are in
[`output/`](../output). Percentages are on a 0 to 100 scale unless stated.

## Exposure estimate

**`india_ai_exposure_by_job_group.csv`**: one row per job group on the chart (18 rows).

| Column | Meaning |
|---|---|
| `job_group` | Name of the job group. Each is one or more ISCO-08 two-digit groups; the list is `JOB_GROUPS` in `src/build.py`. |
| `workers_millions` | Workers in 2025, after scaling to the ILO's modelled total. |
| `share_of_workers_pct` | The group's share of all workers. |
| `theoretical_capability_pct` | Theoretical exposure: the worker-weighted average of the group's ISCO scores. |
| `observed_exposure_pct` | Claude-derived proxy, averaged the same way. |

**`india_ai_exposure_by_isco2.csv`**: one row per ISCO-08 two-digit group (40 rows).

| Column | Meaning |
|---|---|
| `isco2` | ISCO-08 two-digit code. Read it as text: `11`, not 11. |
| `workers_thousands` | Workers in 2025, scaled to the ILO's modelled total. |
| `survey_workers_thousands` | Workers as the survey's own weights give them, before scaling. |
| `us_occupations` | Number of US occupations whose scores stand in for this group. |
| `theoretical_capability_pct`, `observed_exposure_pct` | The group's two scores. |

**`india_ai_exposure_by_us_occupation.csv`**: one row per US occupation standing in for an ISCO
group. A US occupation used for several groups has several rows.

| Column | Meaning |
|---|---|
| `isco2` | The ISCO-08 group it stands in for. |
| `soc6`, `title` | The US occupation: SOC 2018 code and title. |
| `weight_in_group_pct` | Its weight inside the group. Weights add up to 100 in each group. |
| `theoretical_capability_pct`, `observed_exposure_pct` | The occupation's own scores. Empty where Anthropic publishes no observed score. |
| `theory_points`, `observed_points` | Percentage points it adds to the two all-India figures. Each column adds up to the all-India figure. |

**`sensitivity.csv`**: one row per scenario, with the two all-India figures under it.

**`headline.json`**

| Key | Meaning |
|---|---|
| `employment_year` | Year of the India employment data. |
| `workers_millions`, `survey_workers_millions` | Total workers after and before scaling. |
| `india_theoretical_pct`, `india_observed_pct` | All-India figures on the published choices. |
| `india_theoretical_range_pct`, `india_observed_range_pct` | Lowest and highest figures when five assumptions vary together. |
| `india_theoretical_tools_at_half_pct`, `india_theoretical_no_tools_pct` | Theoretical figure on Eloundou's beta and alpha measures. |
| `outside_farming_workers_millions`, `outside_farming_theoretical_pct`, `outside_farming_observed_pct` | The same figures without the farming job group. |
| `us_theoretical_pct`, `us_observed_pct` | United States figures, by a different route. See [METHODS.md](METHODS.md#the-united-states-figures). |

**`status.json`**: when the sources were last downloaded, the headline figures, and the URL and
SHA-256 of every source file.

**`docs/mapping_audit.csv`**: the 73 occupation assignments an AI review flagged in December 2026.
It is a record of that review, not an output of the build. See
[METHODS.md](METHODS.md#the-occupation-mapping).

| Column | Meaning |
|---|---|
| `soc6`, `title` | The US occupation. |
| `isco2_before_audit` | The ISCO-08 group the mapping gave it before the audit. |
| `isco2_alternative` | For a corrected row, the group it is in now. For the others, the other candidate group; they stay in `isco2_before_audit`. |
| `finding` | `corrected`, `doubtful` or `split`. |
| `isco08_unit_group` | The ISCO-08 four-digit unit group or groups the reason rests on. |
| `reason` | The reviewer's reason, as written. "The file" means `src/soc_to_isco.py`. Some reasons were written before the farming groups were scored from named farm occupations. |
| `definition_text_checked` | `yes` if the reviewer checked the reason against the text of the ISCO-08 definition. |

## Measured usage

**`india_usage_by_work_activity.csv`**: one row per O\*NET intermediate work activity that
either company publishes for India.

| Column | Meaning |
|---|---|
| `activity_id`, `work_activity` | O\*NET activity code and name. `Other IWA` is OpenAI's grouped category for activities too small to publish. |
| `claude_pct` | Share of all Claude usage in India in the latest published month. Empty if not published. |
| `chatgpt_pct` | Share of work-related consumer ChatGPT messages in India in the matching quarter. Empty if not published. |

The two columns have different bases and are not on a common scale. Empty means not published,
not zero.

**`india_usage_by_occupation_group.csv`**: one row per occupation group a provider publishes.

| Column | Meaning |
|---|---|
| `provider` | `anthropic` or `google`. |
| `soc_code` | SOC major group code for Anthropic's rows. Empty for Google, which names its groups without codes. |
| `occupation_group` | Name of the group. Google's are SOC minor groups, narrower than Anthropic's. |
| `pct` | The provider's published share. |
| `basis` | What the share is a share of. |

**`usage_summary.json`**: periods, definitions and the figures quoted on the front page.

**`providers/<provider>/`**: the provider's India rows, unchanged, and a `manifest.json` with
the source URL, checksums, units, licence and limitations.

## Sources and licences

The files behind the exposure estimate are in [`sources/`](../sources), with their URLs and
checksums in `sources/manifest.json`.

| Data | Source | Licence |
|---|---|---|
| Observed exposure, SOC structure, BLS employment shares by major group | [Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex) on Hugging Face | CC-BY |
| Theoretical exposure | [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs), Eloundou, Manning, Mishkin and Rock (2023) | MIT |
| US employment by occupation | US Bureau of Labor Statistics, Employment Projections 2022–32, Table 1.2. The copy in [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs) (`data/occupation_2023_final.xlsx`) | Public domain (US government) |
| India employment by occupation | [ILOSTAT](https://ilostat.ilo.org/), indicator `EMP_TEMP_SEX_OC2_NB_A` | ILO open data terms |
| India total employment | [ILOSTAT](https://ilostat.ilo.org/), ILO modelled estimates, indicator `EMP_2EMP_SEX_AGE_NB_A` | ILO open data terms |
| Claude usage in India | [Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex), release 2026-06-26 | CC-BY |
| ChatGPT usage in India | [OpenAI Signals v3.0](https://openai.com/signals/data-download/), OpenAI Economic Research (2026) | CC BY 4.0 |
| Google AI usage in India | [Google AI & Economy ATLAS v1.0](https://ai.google/economy/atlas/), Iscenko et al. (2026) | CC BY 4.0 |
| Work activity names | [O\*NET 30.2 Database](https://www.onetcenter.org/database.html), U.S. Department of Labor, Employment and Training Administration | CC BY 4.0 |

The copy of the BLS table has not been compared with the file on bls.gov. All three usage
sources are privacy-protected aggregates classified by automated models.
