# AMMM Course Project – Machine ON/OFF Scheduling

Group: Nuria Rodríguez Pardo, Sarah Marcos, Alejandra Traveria Martí
Course: AMMM, MIRI – FIB/UPC, 2026/2027 Q1

## Problem
A machine is scheduled over N periods. Each ON run must last between L and U
consecutive periods; the machine is OFF before period 1 and after period N.
Minimise total energy Σ E_i subject to total profit Σ P_i ≥ T.
Full formulation: [docs/model.md](docs/model.md).

## Repository structure
```
opl/                 ILP model (project.mod) and original template
heuristics/          Python code: parser, solution, greedy, local search, GRASP
instances/           .dat files (given + generated)
solutions/
  reference/         reference solutions given with the statement
  cplex/ greedy/ ls/ grasp/   our solutions
results/             experiment CSVs and plots
docs/                model and notes
checker.py           official checker
```

## Requirements
- IBM ILOG CPLEX Optimization Studio 22.x (`oplrun`)
- Python ≥ 3.10 (standard library only)

## How to run

### ILP (CPLEX)
```
oplrun opl/project.mod instances/project.1.dat
```
The solution lines (`a b`) are printed after `OBJECTIVE:`.

### Heuristics *(to do)*
```
python3 heuristics/main.py <instance.dat> --algo {greedy,ls,grasp} [--alpha A] [--time S] [--seed K] -o <out.sol>
```

### Instance generator *(to do)*

### Experiments *(to do)*

### Checking solutions
```
python3 checker.py instances/project.1.dat solutions/cplex/project.1.sol
```
All solutions (CPLEX and heuristics) are checked with `checker.py`.

## Code conventions (everyone, please follow)
- **Periods are 1-based**: periods 1..N. `inst.P[i]` and `inst.E[i]` are
  period i; index 0 is a dummy 0.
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
- Algorithms must **always keep run rules 1–3 satisfied**; profit ≥ T is reached
  by the constructive phase and preserved by local search.
- Use `sol.copy()` before trying a move; never modify a solution you might keep.
- All randomness goes through a seed passed on the command line (reproducibility).

## Task split
| Who | Task |
| Alejandra Traveria Marti | shared code base, instance generator, CPLEX runs on large instances |
| Sarah Marcos | greedy constructive + local search |
| Nuria Rodriguez Pardo | GRASP + α tuning |