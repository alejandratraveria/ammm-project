import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path

from instance import read_instance

REPO = Path(__file__).resolve().parent.parent
MAIN = REPO / "heuristics" / "main.py"
CHECKER = REPO / "checker.py"

FIELDS = ["instance", "family", "N", "algo", "alpha", "seed", "time_limit",
          "energy", "profit", "iterations", "time", "feasible", "checker_ok"]

LINE = re.compile(r'energy=(\d+)\s+profit=(\d+).*?time=([\d.]+)s\s+feasible=(\w+)\s+iterations=(\d+)')


def family(name: str) -> str:
    return "hard" if "_k" in name else "scalable"


def already_done(csv_path: Path) -> set:
    done = set()
    if csv_path.exists():
        with open(csv_path, newline="") as f:
            for row in csv.DictReader(f):
                done.add((row["instance"], row["algo"], row["seed"]))
    return done


def append_row(csv_path: Path, row: dict) -> None:
    new = not csv_path.exists()
    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(row)


def run_checker(dat: str, sol: str) -> bool:
    result = subprocess.run([sys.executable, str(CHECKER), dat, sol],
                            capture_output=True, text=True)
    return result.returncode == 0


def run_main(dat: str, algo: str, sol: Path, alpha=None, seed=None, time_limit=None) -> dict:
    cmd = [sys.executable, str(MAIN), dat, "--algo", algo, "-o", str(sol)]
    if algo == "grasp":
        cmd += ["--alpha", str(alpha), "--seed", str(seed), "--time", str(time_limit)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    m = LINE.search(result.stdout)
    if m is None:        
        sol.with_suffix(".log").write_text(result.stdout + result.stderr)
        return {"energy": None, "profit": None, "time": None, "feasible": False, "iterations": None}
    return {"energy": int(m.group(1)), "profit": int(m.group(2)), "time": float(m.group(3)),
            "feasible": m.group(4) == "True", "iterations": int(m.group(5))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the meta-heuristics on a set of instances")
    ap.add_argument("instances", nargs="+", help=".dat files")
    ap.add_argument("--csv", default="results/heuristics.csv")
    ap.add_argument("--sol-dir", default="solutions")
    ap.add_argument("--alpha", type=float, default=0.01)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--time-hard", type=float, default=30.0,
                    help="GRASP time limit (s) for the hard family")
    ap.add_argument("--time-per-period", type=float, default=0.001,
                    help="GRASP time limit for the scalable family = N * this value (s)")
    args = ap.parse_args()

    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    done = already_done(csv_path)

    for dat in args.instances:
        name = Path(dat).stem
        fam = family(name)
        N = read_instance(dat).N
        t_grasp = args.time_hard if fam == "hard" else round(N * args.time_per_period, 1)

        runs = [("greedy", None), ("ls", None)] + [("grasp", s) for s in args.seeds]
        for algo, seed in runs:
            seed_str = "" if seed is None else str(seed)
            if (name, algo, seed_str) in done:
                continue

            sol_dir = Path(args.sol_dir) / algo
            sol_dir.mkdir(parents=True, exist_ok=True)
            sol = sol_dir / (name + (f"_s{seed}" if seed is not None else "") + ".sol")

            r = run_main(dat, algo, sol, args.alpha, seed, t_grasp)
            ok = r["energy"] is not None and run_checker(dat, str(sol))

            append_row(csv_path, {
                "instance": name, "family": fam, "N": N, "algo": algo,
                "alpha": args.alpha if algo == "grasp" else "",
                "seed": seed_str,
                "time_limit": t_grasp if algo == "grasp" else "",
                "energy": r["energy"], "profit": r["profit"],
                "iterations": r["iterations"], "time": r["time"],
                "feasible": r["feasible"], "checker_ok": ok,
            })
            print(f"{name:24s} {algo:6s} seed={seed_str or '-':2s} energy={r['energy']} "
                  f"time={r['time']}s iters={r['iterations']} checker={'OK' if ok else 'FAIL'}",
                  flush=True)