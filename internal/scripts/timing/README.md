# METplus use case timing harness

Times every CI-enabled METplus use case in two released `dtcenter/metplus`
Docker images and compares them, use case by use case and MET tool by MET tool.
It was written for dtcenter/METplus#3436 (6.2.1 vs 13.0.0-rc1) and can compare
any two releases. The host needs only Python 3.10+ (standard library) and the
`docker` CLI.

## Files

| file | purpose |
|---|---|
| `metplus_timing.py` | `prepare` (pull images and data, build run images), `run` (paired, resumable timing runs), `report` (quick CSV) |
| `list_use_cases.py` | runs inside a METplus image; lists that version's use cases with its own `.github/jobs` CI helpers, including CI enabled/disabled status |
| `timer.py` | mounted into each run container; times `run_metplus.py` and records CPU, cgroup memory/swap peaks, per-MET-tool call times, and the first METplus error lines |
| `build_met_O2.sh` | rebuilds MET at `-O2` inside a released image with MET's own `build_met_docker.sh`, committing `metplus-o2:<tag>` |
| `analyze.py` | aggregates results into `<work>/report/*.csv` and `summary.json` |
| `config_diff.py` | per use case: config lines changed between the two git tags, and input data changes |
| `make_report.py` | builds `<work>/report/index.html` from the above plus an optional hand-written `<work>/report/findings.html` |
| `ci_job_durations.py` | compares median GitHub Actions `Use Case Tests` job durations between two sets of runs |

All scripts read and write a work directory, `--work`, which defaults to
`$METPLUS_TIMING_WORK` or `./work`. Run them from a scratch directory outside
the repository, or set `METPLUS_TIMING_WORK`.

## How a run works

1. `prepare` pulls `dtcenter/metplus:<tag>` for both versions, every
   `dtcenter/metplus-data:<X.Y>-<category>` image (as data containers), and
   builds one run image per (version, conda env, setup) from that version's own
   `.github/actions/run_tests/Dockerfile.run*` with BuildKit, baking in the CI
   setup commands and `/timing/shim/<tool>` wrappers around every MET
   executable.
2. `run` appends `config.MET_BIN_DIR=/timing/shim` so every MET call is timed
   (`--no-shim` turns it off). For `--threads N > 1` it sets both the
   `OMP_NUM_THREADS` environment variable and `config.OMP_NUM_THREADS`, since
   METplus 13.0 fails under `EXIT_IF_WARN` when they disagree.
3. Each task runs one use case in both versions at the same moment (a pair) in
   fresh containers. A dispatcher starts the longest pending task whose cores
   and memory fit (`--cores`, `--mem-gb`, `--max-pairs`); pairs too large to run
   together run one version after the other. Memory estimates come from earlier
   successful runs (`--seed-results` borrows them from another results file).
   Results append to a JSONL file; rerunning skips finished runs, and
   `--retry-failed` reruns failed pairs.
4. Use cases disabled or ungrouped in CI and those needing a database are
   skipped by default. Use cases match across versions by `category:name`
   (`land_surface` = `land`).

## Reproduce

The commands below compare the default pair, 6.2.1 and 13.0.0-rc1. Add
`--base <tag> --test <tag>` to every command to compare other releases; the
data image tag is derived as `X.Y` from each METplus tag, and the git tags for
`config_diff.py` as `v<tag>`.

```bash
T=<METplus clone>/internal/scripts/timing
export METPLUS_TIMING_WORK=$PWD/work

# released images, serial (~2 h and ~250 GB of images for prepare)
$T/metplus_timing.py prepare
$T/metplus_timing.py run --repeats 3 --threads 1 --max-pairs 5 --mem-gb 6.5 --retry-failed

# the same suite with MET rebuilt at -O2
$T/build_met_O2.sh 6.2.1 v12.2.2 3
$T/build_met_O2.sh 13.0.0-rc1 v13.0.0-rc1 3
O2="--base 6.2.1-O2 --base-image metplus-o2:6.2.1 --test 13.0.0-rc1-O2 --test-image metplus-o2:13.0.0-rc1"
$T/metplus_timing.py $O2 prepare --skip-pull
$T/metplus_timing.py $O2 run --results $METPLUS_TIMING_WORK/results_O2.jsonl \
  --seed-results $METPLUS_TIMING_WORK/results.jsonl --repeats 2

# OpenMP scaling (keys files list one category:name per line)
$T/metplus_timing.py run --keys-file omp_keys.txt --repeats 1 --threads 2,4,8
# serial baseline for the OpenMP comparison, one pair at a time on a quiet machine
$T/metplus_timing.py run --results $METPLUS_TIMING_WORK/results_omp_t1.jsonl \
  --seed-results $METPLUS_TIMING_WORK/results.jsonl --keys-file omp_keys.txt \
  --repeats 1 --threads 1 --max-pairs 1

# report
$T/config_diff.py --repo <METplus clone with tags>
$T/analyze.py
$T/make_report.py
```

`analyze.py` and `make_report.py` use whichever of `results.jsonl`,
`results_O2.jsonl` and `results_omp_t1.jsonl` exist, and leave out the sections
whose data is missing.

To compare CI job durations, save the jobs of a few `testing.yml` runs per
branch as TSV (`name`, `started_at`, `completed_at`, `conclusion`) with
`gh api repos/dtcenter/METplus/actions/runs/<id>/jobs --paginate --jq '.jobs[] | [.name, .started_at, .completed_at, .conclusion] | @tsv'`,
then run `ci_job_durations.py base1.tsv,base2.tsv test1.tsv,test2.tsv`.

## Caveats

* The released images built before this harness compile MET at `-O0`
  (`development.docker` sets `CFLAGS` without `-O`, which suppresses autoconf's
  `-g -O2`). Check apparent MET regressions against the `-O2` rebuilds before
  reporting them.
* The `dtcenter/metplus` images are amd64 only; on Apple Silicon they run under
  emulation (roughly 2x), equally for both versions.
* Check the Docker memory limit first (`docker info --format
  '{{.MemTotal}}'`). With 7.7 GB, PointStat NDBC and UserScript MJO-ENSO could
  not run, and memory-heavy use cases serialize the schedule. Give Docker
  16 GB or more if you can.
* Absolute times vary about 12% run to run with machine load; the paired
  ratios are far more stable, which is the point of running pairs.
