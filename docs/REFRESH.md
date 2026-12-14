# Refreshing the data

Nothing refreshes on a timer. A refresh happens only when someone decides to run it.

## The exposure estimate

```bash
./check.sh                           # reports which source files have changed; changes nothing
PYTHON=.venv/bin/python ./run.sh     # downloads the sources and rebuilds tables, chart and README
```

`check.sh` compares a fresh download of each source with the checksums in
[`output/status.json`](../output/status.json). If nothing has changed, a refresh would produce
the same numbers. The sources change rarely: ILOSTAT adds an employment year about once a year,
and Anthropic or OpenAI may revise their files.

`run.sh` downloads the source files into `sources/`, rebuilds the tables, redraws the chart and
updates the numbers in the README. It ends by printing which sources and headline numbers
changed, and saves the same text to `sources/refresh_summary.txt`. Commit the sources with the
results, because the tests rebuild the tables from `sources/` and compare:

```bash
.venv/bin/python -m pytest
git add README.md output sources
git commit -F sources/refresh_summary.txt
```

If a download fails, nothing is written. If a sanity check in `src/build.py` does not hold, the
run stops before any table is written. The figures written by hand in the README are checked by
`tests/test_outputs.py`, which says which sentence needs updating.

## The usage data

```bash
PYTHON=.venv/bin/python ./usage.sh
```

`usage.sh` downloads each provider's file, keeps the India rows, rebuilds the two usage tables,
redraws the usage chart and updates the usage figures in the README. The Anthropic file is about
220 MB. One provider can be refreshed without touching the others:

```bash
.venv/bin/python src/refresh_provider.py openai
```

- **Offline rebuild.** Add `--source-file /absolute/path/to/download` to rebuild from a file
  downloaded earlier. The manifest then records when the extract was rebuilt, not when the file
  was downloaded.
- **Checks.** Each refresh checks the source columns, that the India rows exist, that row keys
  are unique and that shares are in range, before it replaces anything. A failed refresh leaves
  the previous extract and every other provider untouched.
- **Raw downloads** are kept in ignored `data/providers/<provider>/source.bin`.
- **New releases.** The Anthropic and O\*NET URLs name a specific release. To move to a newer
  one, change the URL and the dataset name in `src/providers/`. The OpenAI and Google URLs have
  no version in them, so the script warns when those files change and the version named in the
  provider module needs checking. `check.sh` does not cover the provider files.
- **Adding a provider.** Add `src/providers/<name>.py` following the existing modules. The
  settings a module can define are listed at the top of `src/refresh_provider.py`. A provider
  only appears on the front page once `src/usage.py` and `src/chart.py` are taught to read it.

## Charts

The charts are drawn in Inter, which is in `assets/fonts/`, so they come out the same on any
machine with the same version of matplotlib.
