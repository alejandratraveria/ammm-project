# Machine ON/OFF Scheduling
Group: Núria Rodríguez Pardo, Sarah Marcos Garcés, Alejandra Traveria Martí.
AMMM Course Project, MIRI - FIB, 2026/2027 Q1

## Problem
A machine is scheduled over N periods. Each ON run must last between L and U
consecutive periods. The machine is OFF before period 1 and after period N.
Minimise total energy Σ E_i subject to total profit Σ P_i ≥ T.
Full formulation: see the report, Section 2.

## Repository structure
```
opl/                 ILP model (project.mod) and original template
heuristics/          Python code: algorithms, instance generator and experiment scripts
scripts/             plots.py (figures of the report)
instances/           .dat files (given + generated, tuning set in instances/tuning/)
solutions/
  reference/         reference solutions given with the statement
  cplex/ greedy/ ls/ grasp/   our solutions
  tuning/            GRASP solutions of the α tuning
results/             experiment CSVs
checker.py           official checker
```

## Requirements
- IBM ILOG CPLEX Optimization Studio 22.x (`oplrun`)
- Python ≥ 3.10. The algorithms use only the standard library.
- `matplotlib` only for the figures (`scripts/plots.py`). With a Homebrew Python, install it in a virtual environment:
  ```
  python3 -m venv .venv
  source .venv/bin/activate
  pip install matplotlib
  ```

## How to run

### ILP (CPLEX)
```
oplrun opl/project.mod instances/project.1.dat
```
After `OBJECTIVE:`, the model prints `STATUS: <code> GAP: <gap>` followed by the
solution lines (`a b`). Status 1/101/102 = optimal, 11 = time limit reached.

CPLEX settings (first `execute` block of `project.mod`):
- `threads = 1` (fair comparison with single-threaded heuristics, machine-independent)
- `tilim = 1800` (30 min time limit)
- `workmem = 2048`, `nodefileind = 3` (search tree goes to disk above 2 GB)
- default relative MIP gap tolerance (10^-4)

### Heuristics

```
python3 heuristics/main.py <instance.dat> --algo {greedy,ls,grasp} [--strategy {first,best}] [--alpha A] [--time S] [--seed K] -o <out.sol>
```


#### Command-line options

| Option | Values | Description |
|---|---|---|
| `instance` | `.dat` path | Instance to solve. |
| `--algo` | `greedy`, `ls`, `grasp` | Required. Selects the constructive heuristic, constructive heuristic plus local search, or GRASP. |
| `--strategy` | `first`, `best` | Local-search candidate policy. Default: `best`. Ignored by `greedy`. |
| `--alpha` | float in `[0, 1]` | GRASP restricted-candidate-list parameter. Default: `0.01`. |
| `--time` | seconds | Time limit passed to local search in `ls` mode or to the complete GRASP search. Default: `None` (GRASP uses 60 seconds). |
| `--seed` | integer | Seed used by GRASP's random generator. Default: `0`. |
| `-o`, `--output` | `.sol` path | Required output file. Parent directories are created automatically. |


`main.py` exits with:
- `0`: the solution is feasible.
- `1`: the algorithm returned a structurally invalid or profit-deficient solution.
- `2`: the instance is infeasible (no schedule can reach `T`) or `T` cannot be reached.

#### Greedy constructive heuristic

[heuristics/greedy.py](heuristics/greedy.py) constructs a feasible schedule by adding one ON run at a time. At each step it prefers the run with the largest ratio
`min(run profit, remaining target profit) / run energy`. A run is considered only if it does not overlap or touch an existing run and the remaining free periods can still provide enough profit to reach `T`. The construction stops once the schedule reaches `T`.

Greedy is deterministic. For the same instance it always produces the same result.

#### Local search

[heuristics/local_search.py](heuristics/local_search.py) starts from the greedy solution and tries to reduce its total energy. It accepts only moves that strictly reduce energy and keep the schedule feasible, including profit of at least `T`. A move may increase the schedule's profit.

The search considers these neighborhoods in order:

| Neighborhood | Move |
|---|---|
| `N1` | Remove a run. |
| `N2` | Replace a run with another run that fits between its neighboring runs. This includes shrinking, extending, or shifting the run. |
| `N3` | Merge two consecutive runs into one run. |
| `N4` | Split a run by switching OFF a block of at least one period in its interior. |

For each run, the search uses the first neighborhood (`N1` to `N4`) where it finds an improving move. `--strategy best` chooses the best improving move found within that neighborhood, and `--strategy first` takes the first improving move found. The search ends when no improving move remains or when `--time` is reached. If the time limit is reached, it returns the feasible solution found so far.

Local search is deterministic for the same instance and strategy.

### Instance generator
```
python3 heuristics/generator.py N [--seed S] [--correlated | --strong K] -o <out.dat>
```
- `L` ∈ [2, 6], `U` = L + [2, 10], `P_i` ∈ [1, 20]
- `E_i`: independent in [1, 20] (default), `P_i` ± 5 (`--correlated`),
  or `P_i + K` (`--strong K`, strongly correlated → hard for CPLEX)
- `T = ρ · P_ref`, ρ ∈ [0.3, 0.7], where `P_ref` is the profit of the always-feasible
  schedule "ON × U, OFF × 1, …" → every instance is **feasible by construction**
- Same `N` and `--seed` always produce the same file.

### Experiments - CPLEX

**Scalable family** (independent E, CPLEX time grows with N, 1–30 min):
```
for N in 100000 150000 200000 300000 400000; do
  for S in 1 2 3; do
    python3 heuristics/generator.py $N --seed $S -o instances/gen_N${N}_s${S}_ind.dat
  done
done
python3 heuristics/run_cplex.py instances/gen_N*_ind.dat --csv results/cplex_scalable.csv
```

**Hard family** (strongly correlated, CPLEX often cannot prove optimality in 30 min):
```
for N in 250 500 750 1000 1500 2000; do
  for S in 1 2 3; do
    python3 heuristics/generator.py $N --seed $S --strong 10 -o instances/gen_N${N}_s${S}_k10.dat
  done
done
python3 heuristics/run_cplex.py instances/gen_N*_k10.dat --csv results/cplex_hard.csv
```

`run_cplex.py` runs `oplrun` on each instance, writes `solutions/cplex/<name>.sol`
(and the full log as `.log`), runs `checker.py`, and appends a row to the CSV:
`instance, N, L, U, T, status, optimal, objective, gap, cplex_time, ticks, wall_time, checker_ok`.
Use `--oplrun <path>` if `oplrun` is not in the PATH.

Machine: Apple MacBook Pro, M3 Pro (11 cores), 18 GB RAM, CPLEX 22.2, Python 3.13.1.

### Experiments - heuristics

**Tuning of α** (see the report, Section 6). The tuning set has 5 instances per family
with N = 2000 and seeds 101-105, disjoint from the test set:
```
mkdir -p instances/tuning
for S in 101 102 103 104 105; do
  python3 heuristics/generator.py 2000 --seed $S -o instances/tuning/tune_N2000_s${S}_ind.dat
  python3 heuristics/generator.py 2000 --seed $S --strong 10 -o instances/tuning/tune_N2000_s${S}_k10.dat
done
python3 heuristics/tune_alpha.py instances/tuning/*.dat --time 30 --csv results/tuning_alpha.csv
```

**Comparison with CPLEX** (same instances as the CPLEX experiments):
```
python3 heuristics/run_heuristics.py instances/gen_*.dat --csv results/heuristics.csv
```
For every instance it runs greedy, greedy + local search and GRASP (α = 0.01, seeds 1, 2, 3)
through `main.py`, validates every solution with `checker.py`, writes it to
`solutions/{greedy,ls,grasp}/` and appends a row to the CSV. GRASP time limit: 30 s for the hard
family (`--time-hard`) and N/1000 s for the scalable family (`--time-per-period 0.001`).
Rows already in the CSV are skipped, so an interrupted run can be resumed.

### Figures
```
python3 scripts/plots.py
```
Reads the CSVs in `results/` and writes the figures of the report to `docs/report/figures/`
(PDF for the report, PNG for the slides). It also prints the summary of the gaps.

### Checking solutions
```
python3 checker.py instances/project.1.dat solutions/cplex/project.1.sol
```
All solutions (CPLEX and heuristics) are checked with `checker.py`.

## Code conventions
- **Periods are 1-based**: periods 1..N. `inst.P[i]` and `inst.E[i]` are
  period i. Index 0 is a dummy 0.
- **Instance** (`heuristics/instance.py`): `read_instance(path)`.
  `inst.run_profit(a, b)` and `inst.run_energy(a, b)` give a run's totals in O(1).
- **Solution** (`heuristics/solution.py`): `Solution(inst, runs)` where `runs` is
  a **sorted list of tuples (a, b)**, meaning ON from a to b, both included.
- A solution is **valid** iff:
  1. 1 ≤ a ≤ b ≤ N for every run
  2. L ≤ b − a + 1 ≤ U for every run
  3. consecutive runs have **at least one OFF period between them**: a₂ ≥ b₁ + 2
     (stricter than the checker, which would accept `1 2` + `3 4`)
  4. total profit ≥ T
  Use `sol.check()` (returns None or the reason) / `sol.is_feasible()`.
- Algorithms must **always keep run rules 1–3 satisfied**. Profit ≥ T is reached
  by the constructive phase and preserved by local search.
- Use `sol.copy()` before trying a move, and never modify a solution you might keep.
- All randomness goes through a seed passed on the command line (reproducibility).

## Task split
| Who | Task |
|---|---|
| Alejandra Traveria Martí | shared code base, ILP model, instance generator, CPLEX runs, experiments and figures |
| Sarah Marcos Garcés | greedy constructive + local search |
| Núria Rodríguez Pardo | GRASP + α tuning |
