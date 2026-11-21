import argparse
import csv
import re
import subprocess
import sys
import time
from pathlib import Path

from instance import read_instance
from solution import Solution

REPO = Path(__file__).resolve().parent.parent    
CHECKER = REPO / "checker.py"

OPTIMAL = {1, 101, 102}                            
FIELDS = ["instance", "N", "L", "U", "T", "status", "optimal", "objective",
          "gap", "cplex_time", "ticks", "wall_time", "checker_ok"]


def run_oplrun(oplrun: str, mod: str, dat: str) -> tuple[str, float]:
    start = time.time()
    try:
        result = subprocess.run([oplrun, mod, dat], capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit(f"Could not run '{oplrun}'. Pass the full path with --oplrun.")
    wall = time.time() - start
    return result.stdout + result.stderr, wall


def parse_output(out: str) -> dict:
    m = re.search(r'OBJECTIVE:\s*(\S+)', out)
    objective = float(m.group(1)) if m else None

    m = re.search(r'STATUS:\s*(\d+)\s*GAP:\s*(\S+)', out)
    status = int(m.group(1)) if m else None
    gap = float(m.group(2)) if m else None

    m = re.search(r'Total \(root\+branch&cut\)\s*=\s*([\d.]+) sec\. \(([\d.]+) ticks\)', out)
    cplex_time = float(m.group(1)) if m else None
    ticks = float(m.group(2)) if m else None 

    runs = []
    for line in out.splitlines():
        m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s*', line)
        if m:
            runs.append((int(m.group(1)), int(m.group(2))))

    return {"objective": objective, "status": status, "gap": gap,
            "cplex_time": cplex_time, "ticks": ticks, "runs": runs}


def run_checker(dat: str, sol: str) -> bool:
    result = subprocess.run([sys.executable, str(CHECKER), dat, sol],
                            capture_output=True, text=True)
    return result.returncode == 0


def append_row(csv_path: Path, row: dict) -> None:
    new = not csv_path.exists()
    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run CPLEX on a set of instances")
    parser.add_argument("instances", nargs="+", help=".dat files")
    parser.add_argument("--mod", default="opl/project.mod")
    parser.add_argument("--oplrun", default="oplrun")
    parser.add_argument("--sol-dir", default="solutions/cplex")
    parser.add_argument("--csv", default="results/cplex.csv")
    args = parser.parse_args()

    sol_dir = Path(args.sol_dir)
    sol_dir.mkdir(parents=True, exist_ok=True)
    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    for dat in args.instances:
        name = Path(dat).stem
        print(f"== {name}", flush=True)

        inst = read_instance(dat)
        out, wall = run_oplrun(args.oplrun, args.mod, dat)
        r = parse_output(out)

        (sol_dir / (name + ".log")).write_text(out)

        if r["status"] is None:
            print("   no solution found (see the .log)", flush=True)
            ok = False
        else:
            sol_path = sol_dir / (name + ".sol")
            Solution(inst, r["runs"]).write(str(sol_path))
            ok = run_checker(dat, str(sol_path))

        row = {
            "instance": name, "N": inst.N, "L": inst.L, "U": inst.U, "T": inst.T,
            "status": r["status"], "optimal": r["status"] in OPTIMAL,
            "objective": r["objective"], "gap": r["gap"],
            "cplex_time": r["cplex_time"], "ticks": r["ticks"], "wall_time": round(wall, 2),
            "checker_ok": ok,
        }
        append_row(csv_path, row)

        print(f"   obj={r['objective']} status={r['status']} gap={r['gap']} "
              f"cplex={r['cplex_time']}s wall={wall:.1f}s checker={'OK' if ok else 'FAIL'}",
              flush=True)