# Investigating Evolutionary Genetic Algorithms

**Maksym Chepa · Master's research in Software Engineering · 2026**

How should a genetic algorithm respond when successive generations fail to improve the best solution? This project studies how the initial configuration and rules for changing parameters affect two outcomes in binary knapsack search. The first is the number of objective evaluations required to reach a target. The second is the value of the best feasible solution at the end of a fixed budget.

**Principal finding.** With 15 individuals, 90% crossover and 1% bit mutation, reducing the stagnation threshold for tournament selection from 145 to 28 saved an average of **99.5 evaluations** to reach 93% of the optimum on independent KPLIB instances. The corresponding saving on synthetic parcel manifests was **96.7 evaluations**. The KPLIB comparisons did not establish a final-quality advantage over the fixed controls.

[Run the program](#run-the-program) · [Research sequence](#research-sequence) · [Results](#independent-results) · [Evidence](#verify-the-results) · [Related studies](#related-studies)

## Run the program

**Windows x64.** Download **GA-Windows-x64.zip** from [Releases](https://github.com/ChepaMaksym/GA-article-test/releases/latest). Extract the entire archive to a short path, open PowerShell in the folder containing this README and run the following commands. The distribution includes Python and its dependencies.

```powershell
.\runtime\python\python.exe -B -X utf8 verify.py
.\runtime\python\python.exe -B -X utf8 studies\knapsack\check.py
```

**From source.** Use Python 3.12 in a virtual environment. From the repository root, install the pinned numerical and plotting packages and run the checks.

```sh
python -m pip install -r requirements.txt
python verify.py
python studies/knapsack/check.py
```

The first command after installation starts two searches from stored initial populations and random streams. Each search evaluates 5,000 new candidates **after initialization**. Independent code replays both logs and compares them with reference runs, excluding machine timing. Expected output includes these two lines.

```text
UC-s020 fixed: VERIFIED | 5000 | 36464
UC-s040 adaptive: VERIFIED | 5000 | 41193
```

Each invocation creates a separate directory under `results/` with compressed logs, candidate tables, plots and a verification record. The second check recomputes the published final comparisons from stored observations. The two examples demonstrate the operators and logging procedure used in the early study.

### Run a single configuration

```sh
python program/run.py tournament --case UC-s040 --profile k3 --budget 5000 --output results/trial
python processing/export.py results/trial/tournament/UC-s040-k3-q5000.json.gz results/plot
```

| Comparison | Available instances | Choices for `--profile` |
|---|---|---|
| `parameters` | `UC-s020`, `SC-s020` | `fixed`, `mutation`, `crossover`, `population`, `tournament`, `elitism`, `all` |
| `tournament` | `UC-s040`, `SC-s040` | `k2`, `k3`, `adaptive`, `replay` |

Omit `--profile` to run all choices for an instance. Budgets range from 1 to 5,000 new evaluations. Use a fresh output directory for each trial. The input files provide the seeds. [Python example](program/api_example.py) · [Search core](program/ga_core/engine.py) · [Parameter rules](program/ga_core/controllers.py)

## Research sequence

A chromosome contains one bit per item. A feasible set outranks an overweight set. Within the feasible group, a larger total value wins. Among overweight sets, a smaller capacity violation wins. The algorithm selects parents by tournament, combines their bits through uniform crossover and applies independent bit mutation. It retains elite individuals across generations. Exact optima enter the external analysis only.

| Stage | Design | Decision |
|---|---|---|
| 1. Parameter control | Seven configurations, 900 runs each, starting at 30 individuals, 90% crossover and 1% bit mutation | Changing elite count gave a 2.163% mean final gap. Joint control of all five parameters gave 4.658%, compared with 2.493% for fixed settings. This motivated separate comparisons. |
| 2. Fixed settings | 31 configurations on 30 KPLIB instances, three repetitions each, 2,790 distinct results | Select candidates separately for early attainment and final quality. The 10- and 15-individual populations at 90% crossover differed by only 0.067 evaluations on average in tuning. |
| 3. Independent validation | Four fixed configurations on families s060–s069, ten paired repetitions per instance, 1,200 runs | Retain two 15-individual starting configurations for the next experiment. |
| 4. Timing of changes | Seven control mechanisms and two fixed controls on each starting configuration, 3,780 screening results and 1,710 follow-up runs | Select tournament size at 90% crossover and elite count at 100%. Freeze the candidate and the controls for each endpoint before independent evaluation. |
| 5. Confirmation | Families s080–s089, 30 fresh KPLIB instances, ten paired repetitions, 4,200 recipient runs and 1,200 donor runs | Compare each rule with fixed alternatives, the historical threshold and an independent schedule. |
| 6. Transfer | 30 new synthetic manifests, ten repetitions each, 100 parcels per manifest, capacity 500 kg | Reuse the frozen comparisons. Add a historical fixed configuration and an exact capacity-based solver as separate references. |

The fixed-configuration and final validation studies allow **100,000 evaluations per run, including initialization**. An earlier 500-item investigation used three different instances and 0.2% mutation. Its small sample and different inputs preclude estimating the effect of item count alone.

## Independent results

### Fixed settings

Each row summarizes 300 runs with 1% bit mutation. A smaller value is preferable in both numeric columns. The [full fixed-setting table](studies/knapsack/fixed.csv) preserves the precision reported in the thesis.

| Population | Crossover | Mean evaluations to 93% | Mean final gap |
|---:|---:|---:|---:|
| 15 | 100% | **543** | 0.429% |
| 15 | 90% | 586 | **0.422%** |
| 10 | 90% | 579 | 0.433% |
| 20 | 90% | 590 | 0.461% |

The observed leaders changed after tuning. Of four distinct primary comparisons, one supported an advantage. The 15 / 100% / 1% configuration reduced the mean final gap by 0.0321 percentage points relative to 20 / 90% / 1% (99.1667% interval 0.0033 to 0.0694). Both population size and crossover differed between those configurations.

### Changing tournament size during the search

The candidate uses its own search progress. The tournament grows after an improvement and shrinks after stagnation, within a range of two to five individuals. With 15 individuals and one elite, the algorithm evaluates 14 offspring per complete generation. Starting from a reset counter with no subsequent improvement, the first threshold check that can trigger a change occurs after two generations for 28 and eleven for 145 (154 offspring). The experiment compares the rules throughout the run.

![Four estimates and 99.75% confidence intervals for the reduction in evaluations to 93% of the optimum. The interval for the KPLIB donor comparison crosses zero.](studies/knapsack/threshold.svg)

**Reading the figure.** Each row compares the candidate at threshold 28 with the control named on the left. A positive difference means that the candidate reached the target earlier on average. A donor schedule replays parameter values recorded in another run. Its changes are independent of the receiving run's progress. The feedback advantage over this schedule was supported for parcels only.

At 100% crossover, changing the elite count with threshold 28 saved 69.4 evaluations on KPLIB and 208.3 on parcels against the fixed tournament of size two with one elite. The advantage over a fixed five-elite configuration was supported only on KPLIB. For final quality on parcels, the dynamic elite threshold increased the mean gap by 0.0277 percentage points relative to the historical threshold of 145.

### Interpretation

- **Effort to target** is the first evaluation where the best feasible value reaches at least 93% of the exact optimum. A miss contributes 100,000. The target is identified retrospectively in the log. It does not stop the search.
- **Final gap** is 100 × (optimum − best feasible value) / optimum. Differences between gaps are reported in percentage points.
- **Uncertainty** is estimated from paired differences. The final analyses resample ten whole KPLIB families or thirty whole manifests, using 50,000 bias-corrected and accelerated bootstrap samples and seed 196031. Each dataset has 20 registered comparisons with nominal 99.75% intervals. An interval spanning zero leaves the direction uncertain. Identical configurations are marked separately.
- **Transfer** uses simulated data. A parcel receives 10, 25 or 50 points by service priority plus two points per day of waiting. The exact solver provides a reference for this single capacity constraint. The experiment makes no claim about a commercial delivery service.

## Verify the results

[Source instances](studies/knapsack/kplib.csv) · [Frozen roles](studies/knapsack/roles.json) · [Run outcomes](studies/knapsack/outcomes.csv.gz) · [All comparisons](studies/knapsack/comparisons.csv) · [Analysis code](studies/knapsack/check.py)

The compact CSV contains 8,700 recipient outcomes. The analysis uses 4,200 in each dataset and checks the coverage of 300 historical parcel controls separately. Donor generation and exact solutions are excluded from the paired sample. The comparison table gives **control minus candidate**. A configuration vector specifies crossover percentage, mechanism, population size, tournament size, elite count, threshold and dynamic multiplier. A4 changes tournament size and A5 changes elite count. A leading `donor` denotes replay. Fixed configurations ignore the threshold field.

KPLIB provides uncorrelated (UC), weakly correlated (WC) and strongly correlated (SC) instances. Each family shares a numeric suffix. Repetitions are averaged within an instance, then instances within a family. Each family receives equal weight.

| Record | Source |
|---|---|
| Benchmark inputs | [KPLIB at the pinned revision](https://github.com/likr/kplib/tree/c5bea0df8169749caaba5ce7dfcf21437aa1ca5c) |
| Fixed-configuration validation | [Original code](https://github.com/ChepaMaksym/GA-article-test/tree/0d3075813b18758bda39409800edd58ba7f19e56/studies/knapsack_parameters/independent_validation_100) · [Run 45124250370](https://github.com/ChepaMaksym/GA-article-test/actions/runs/45124250370) |
| Final KPLIB experiment | [Search, verification and statistical analysis](https://github.com/ChepaMaksym/GA-article-test/tree/f67b38f5fac440bde96010e7b4a22e296a87f78f/studies/knapsack_parameters/adaptive_threshold_validation) · [Run 46023771761](https://github.com/ChepaMaksym/GA-article-test/actions/runs/46023771761) |
| Parcel experiment | [Manifest generator](https://github.com/ChepaMaksym/GA-article-test/blob/93d37f25edb3866e7bee2469e6203ee5f429ad7b/studies/knapsack_parameters/parcel_transfer/study.py) · [Final aggregation](https://github.com/ChepaMaksym/GA-article-test/actions/runs/46134381556) |

The archived research workflows used specific branches, input certificates and run artifacts. The current checks reproduce the two local searches and the statistical analysis of stored endpoints. A complete repeat of the historical search series requires the original execution environment and inputs. Links to past Actions runs document their provenance. GitHub may expire the downloadable artifacts.

## Related studies

| Area | Scope |
|---|---|
| [Knapsack research history](studies/knapsack/history.csv) | Population size, crossover, mutation, selection, independent validation and transfer. |
| [Applied optimization](studies/applications/index.csv) | Eight earlier applications, including network design, source localization, scheduling and pavement assessment. Each entry links to its original directory. |
| [Replication studies](studies/replication/history.csv) | Published algorithm checks, transfer experiments and their original pull requests. The [initial audit](https://github.com/ChepaMaksym/GA-article-test/blob/97b3e0a38afe89cfee665da2258a6a58584067e9/registry/attempt_outcomes.md) records two unsuccessful numerical replications. |
| [Feature selection](https://github.com/ChepaMaksym/GA-article-test/blob/7a030f303ffa0f80ac742f7cc3e9947c8f47329d/candidates/EU26-21/corrected_applied/RESULTS.md) | The corrected 30-seed transfer experiment failed its noninferiority criterion. |
| [Multi-objective search](https://github.com/ChepaMaksym/GA-article-test/blob/d505ec09dee0cad079757786e6e95adae5b5eb60/candidates/EU26-27/final/FINAL_RESEARCH_REPORT.md) | The TwoRate GSEMO baseline was reproduced. Three offspring-count rules failed to establish an independent improvement. |

The history tables use permanent commit identifiers. Archived files retain their original language, execution conditions and recorded outcomes.
