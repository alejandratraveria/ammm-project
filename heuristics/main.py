"""Command line entry point for the heuristics.

Note for grasp.py:
    def grasp(inst: Instance, alpha: float, time_limit: float | None,
      seed: int, strategy: str) -> Solution | None

Exit code: 0 ok, 1 solution not feasible (bug), 2 instance infeasible
"""
import time
import argparse
import os
import sys

from instance import read_instance
from greedy import greedy
from local_search import local_search
# TODO uncomment
# from grasp import grasp

def run_algorithms(inst, args):
    info = {'greedy_energy': '', 'greedy_time_s': ''}
    if args.algo == 'greedy':
        sol = greedy(inst)
    elif args.algo == "ls":
        t0 = time.perf_counter()
        sol = greedy(inst)
        if sol is not None:
            info["greedy_time_s"] = time.perf_counter() - t0
            info["greedy_energy"] = sol.energy()
            sol = local_search(sol, args.strategy, time_limit=args.time)
    else:
        # TODO uncomment and delete None line
        #sol = grasp(inst, alpha=args.alpha, time_limit=args.time,
        #            seed=args.seed, strategy=args.strategy)
        sol = None
    return sol, info

def main():
    ap = argparse.ArgumentParser(description="Heuristics for the machine ON/OFF problem")
    ap.add_argument('instance', help='instance .dat file of the problem')
    ap.add_argument('--algo', choices=['greedy', 'ls', 'grasp'], required=True, help='')
    ap.add_argument('--strategy', choices=['first', 'best'], default='best', 
                    help ='local search strategy: best-improving or first-improving')
    
    # TODO: change the default alpha to a proper value
    ap.add_argument('--alpha', type=float, default=0.3, help='GRASP RCL parameter in [0,1]')
    ap.add_argument('--time', type=float, default=None, help='time limit in seconds')
    ap.add_argument('--seed', type=int, default=0, help='random seed (grasp)')
    ap.add_argument('-o', '--output', help='write the solution here (format: a b per line)', required=True)
    args = ap.parse_args()

    inst = read_instance(args.instance)
    t0 = time.perf_counter()
    sol, info = run_algorithms(inst, args)
    elapsed = time.perf_counter() - t0

    name = os.path.basename(args.instance)
    if sol is None:
        print(f'{name}: INFEASIBLE instance (no solution reaches T = {inst.T})')
        return 2

    error = sol.check()
    energy, profit = sol.energy(), sol.profit()
    print(f'{name}: algo={args.algo} N={inst.N} T={inst.T} energy={energy} profit={profit}'
          f'runs={len(sol.runs)} time={elapsed:.2f}s feasible={error is None}')
    if error:
        print("ERROR:", error, file=sys.stderr)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    sol.write(args.output)

    return 0 if error is None else 1

if __name__ == "__main__":
    sys.exit(main())
