"""
Structure inspired by the course template (Heuristics/Main.py, solver.py, logger.py)
and by run_cplex.py of this repository.

For every instance, alpha and seed:
    run GRASP with a fixed time limit, save the solution, validate it with checker.py
    and append one row to the CSV file.
Rows already in the CSV are skipped, so an interrupted run can be resumed.

Usage (from the repository root):
    python heuristics/tune_alpha.py instances/tuning/*.dat --time 30 --csv results/tuning_alpha.csv
"""
import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

from instance import read_instance
from grasp import grasp

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "checker.py"

ALPHAS = [0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]
SEEDS = [1, 2, 3]
FIELDS = ["instance", "family", "N", "alpha", "seed", "energy", "profit",
          "iterations", "time", "feasible", "checker_ok"]


class Logger(object):
    """Simplified version of Heuristics/logger.py: fixed-width columns, one line per run"""
    def __init__(self, fields):
        self.fields = fields

    def printHeaders(self):
        print("   ".join(f["headerformat"].format(f["name"]) for f in self.fields), flush=True)

    def printValues(self, values):
        print("   ".join(f["valueformat"].format(values[f["id"]]) for f in self.fields), flush=True)


class TuneAlpha(object):
    def __init__(self, config):
        self.config = config
        logFields = [
            {"id": "instance", "name": "Instance", "headerformat": "{:<24s}", "valueformat": "{:<24s}"},
            {"id": "alpha", "name": "Alpha", "headerformat": "{:>6s}", "valueformat": "{:>6s}"},
            {"id": "seed", "name": "Seed", "headerformat": "{:>4s}", "valueformat": "{:>4d}"},
            {"id": "energy", "name": "Energy", "headerformat": "{:>10s}", "valueformat": "{:>10d}"},
            {"id": "iterations", "name": "Iterations", "headerformat": "{:>10s}", "valueformat": "{:>10d}"},
            {"id": "time", "name": "Time (s)", "headerformat": "{:>9s}", "valueformat": "{:>9.2f}"},
            {"id": "checker_ok", "name": "Checker", "headerformat": "{:>7s}", "valueformat": "{:>7s}"},
        ]
        self.logger = Logger(logFields)

    @staticmethod
    def family(name):
        """_k10 -> hard (E = P + 10), otherwise scalable (independent E)"""
        return "hard" if "_k" in name else "scalable"

    @staticmethod
    def alphaStr(alpha):
        return f"{alpha:g}"     # 0.10 -> '0.1', 0.0 -> '0': same text in the CSV and in file names

    def runChecker(self, dat, sol):
        result = subprocess.run([sys.executable, str(CHECKER), dat, sol],
                                capture_output=True, text=True)
        return result.returncode == 0

    def alreadyDone(self, csvPath):
        """Set of (instance, alpha, seed) already in the CSV"""
        done = set()
        if csvPath.exists():
            with open(csvPath, newline="") as f:
                for row in csv.DictReader(f):
                    done.add((row["instance"], row["alpha"], row["seed"]))
        return done

    def appendRow(self, csvPath, row):
        new = not csvPath.exists()
        with open(csvPath, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                writer.writeheader()
            writer.writerow(row)

    def run(self):
        cfg = self.config
        solDir = Path(cfg.sol_dir)
        solDir.mkdir(parents=True, exist_ok=True)
        csvPath = Path(cfg.csv)
        csvPath.parent.mkdir(parents=True, exist_ok=True)
        done = self.alreadyDone(csvPath)

        total = len(cfg.instances) * len(cfg.alphas) * len(cfg.seeds)
        print(f"Tuning alpha: {len(cfg.instances)} instances x {len(cfg.alphas)} alphas x "
              f"{len(cfg.seeds)} seeds = {total} runs of {cfg.time:g} s "
              f"({len(done)} already in {csvPath})", flush=True)
        self.logger.printHeaders()

        for dat in cfg.instances:
            name = Path(dat).stem
            inst = read_instance(dat)
            for alpha in cfg.alphas:
                a = self.alphaStr(alpha)
                for seed in cfg.seeds:
                    if (name, a, str(seed)) in done:
                        continue

                    t0 = time.perf_counter()
                    sol = grasp(inst, alpha, cfg.time, seed, cfg.strategy)
                    elapsed = time.perf_counter() - t0
                    if sol is None:
                        raise SystemExit(f"{name}: infeasible instance, remove it from the tuning set")

                    solPath = solDir / f"{name}_a{a}_s{seed}.sol"
                    sol.write(str(solPath))
                    ok = self.runChecker(dat, str(solPath))

                    row = {"instance": name, "family": self.family(name), "N": inst.N,
                           "alpha": a, "seed": seed, "energy": sol.energy(),
                           "profit": sol.profit(), "iterations": getattr(sol, "iterations", 1),
                           "time": round(elapsed, 2), "feasible": sol.check() is None,
                           "checker_ok": ok}
                    self.appendRow(csvPath, row)
                    self.logger.printValues({**row, "checker_ok": "OK" if ok else "FAIL"})
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tuning of the GRASP parameter alpha")
    parser.add_argument("instances", nargs="+", help=".dat files of the tuning set")
    parser.add_argument("--alphas", type=float, nargs="+", default=ALPHAS)
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    parser.add_argument("--time", type=float, default=30, help="time limit per GRASP run (s)")
    parser.add_argument("--strategy", choices=["best", "first"], default="best")
    parser.add_argument("--sol-dir", default="solutions/tuning")
    parser.add_argument("--csv", default="results/tuning_alpha.csv")
    config = parser.parse_args()

    sys.exit(TuneAlpha(config).run())
