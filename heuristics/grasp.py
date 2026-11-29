"""
GRASP for the machine ON/OFF problem.
Structure adapted from the course template Heuristics/solvers/solver_GRASP.py (L. Velasco).

Each iteration: randomized greedy construction (RCL controlled by alpha) + local search.
The best solution over all iterations is returned. Stops when the time limit is reached.
First iteration uses alpha = 0 (pure greedy), so GRASP is never worse than greedy + LS.
"""

import random
import time

from instance import Instance
from solution import Solution
from greedy import FreeSegments
from local_search import local_search

import heapq
from array import array

class Solver_GRASP:
    """GRASP solver

    inst: problem instance
    alpha: RCL parameter in [0, 1]; 0 = pure greedy, 1 = pure random
    time_limit: maximum execution time in seconds (all iterations together)
    rng: random generator initialised with the seed -> same seed, same result
    strategy: local search strategy, 'best' or 'first'
    iterations: number of GRASP iterations done (used in the alpha tuning)
    """
    def __init__(self, inst: Instance, alpha: float, time_limit: float, seed: int,
                 strategy: str, verbose: bool = False):
        self.inst = inst
        self.alpha = alpha
        self.time_limit = time_limit
        self.rng = random.Random(seed)  
        self.strategy = strategy
        self.verbose = verbose
        self.iterations = 0
        self.startTime = 0.0

    def _selectCandidate(self, candidates, alpha):
        """Restricted candidate list (RCL) and random choice

        candidates: list of (q, a, k) feasible runs with their greedy value q
        q is maximised -> RCL = {c : q(c) >= q_max - alpha * (q_max - q_min)}
        q_min = 0 is used (lower bound, q >= 0), so the threshold is (1 - alpha) * q_max
            alpha = 0 -> only the best run(s); alpha = 1 -> every candidate
        q_max = INF (runs with zero energy): RCL = runs with q = INF

        Same rule as the course template, with the inequality reversed (there the cost is minimised)
        Returns one element of the RCL chosen with self.rng
        """
        INF = float('inf')
        q_max = max(c[0] for c in candidates)
        if q_max == INF:
            rcl = [c for c in candidates if c[0] == INF]
        else:
            boundary = q_max - alpha * (q_max - 0.0)
            rcl = [c for c in candidates if c[0] >= boundary]
        return self.rng.choice(rcl)
    
    def _pop(self, main, redo, fs):
        """Take the candidate with the highest stored key from redo or main

        main: static ratio P/E, code = a*W + pos (pos = position in the sorted list of start a)
        redo: true greedy value q of runs put back, code = a*W + k
        Keys are stored negative (heapq is a min-heap)

        If the candidate comes from main, the next best run with the same start
        (pos + 1) is pushed to main, as long as period a is still free

        Returns (a, k): start period and length offset, run = [a, a + L + k - 1]
        """
        W, ordk, cnt = self.W, self.ordk, self.cnt
        cumP, cumE, L = self.inst.cumP, self.inst.cumE, self.inst.L
        INF = float('inf')
        mk = -main[0][0] if main else -1.0
        if redo and -redo[0][0] > mk:
            _, code = heapq.heappop(redo)
            a, k = divmod(code, W)
        else:
            _, code = heapq.heappop(main)
            a, pos = divmod(code, W)
            k = ordk[code]
            if pos + 1 < cnt[a] and fs.seg_s[a] != 0:
                k2 = ordk[code + 1]
                b2 = a + L + k2 - 1
                p2 = cumP[b2] - cumP[a-1]
                e2 = cumE[b2] - cumE[a-1]
                heapq.heappush(main, (-(p2/e2) if e2 > 0 else -INF, code + 1))
        return a, k

    def _greedyRandomizedConstruction(self, alpha) -> Solution | None:
        """Randomized greedy construction (one GRASP iteration)

        Same ground set, greedy function and feasibility rule as greedy() in greedy.py:
            ground set: all runs (a, b) with L <= b - a + 1 <= U
            greedy function (maximise): q(c, S) = min(P(c), T - P(S)) / E(c)
            feasibility: FreeSegments -> run fits in a free segment and T stays reachable

        Each step, until P(S) >= T:
            1) pop candidates while their stored key >= (1 - alpha) * q_max
               (stored P/E >= true q, so no remaining candidate can enter the RCL after that)
               infeasible candidates are discarded for good (free space only shrinks)
            2) choose one run from the RCL with _selectCandidate
            3) put the other candidates back in redo with their true q
            4) add the chosen run: fs.add, runs, profit

        alpha = 0 gives the same energy as greedy() (ties may change the runs)
        Returns a feasible Solution with sorted runs, or None if T cannot be reached
        """

        inst = self.inst
        N, L, U, T = inst.N, inst.L, inst.U, inst.T
        cumP, cumE = inst.cumP, inst.cumE

        if T == 0:
            return Solution(inst, []) 

        fs = FreeSegments(inst)
        if fs.potential < T:
            return None

        W, ordk, cnt = self.W, self.ordk, self.cnt
        INF = float('inf')
        main = self.main0.copy() 

        # redo: holds candidates that were re-evaluated (new P/E) and put back with code = a*W +k, not a*W+i
        redo = []
        profit = 0
        runs = []
        while profit < T:
            need = T - profit
            cands = [] 
            q_max = -1.0

            while main or redo:
                top = -main[0][0] if main else -1.0
                if redo and -redo[0][0] > top:
                    top = -redo[0][0]
                if cands and top <= (1 - alpha) * q_max:
                    break
                a, k = self._pop(main, redo, fs)
                b = a + L + k - 1
                pot = fs.potential_after(a, b)               
                if pot is None or pot < T:
                    continue
                p = cumP[b] - cumP[a-1]
                e = cumE[b] - cumE[a-1]
                pc = p if p < need else need
                q = pc / e if e > 0 else INF
                cands.append((q, a, k))
                if q > q_max:
                    q_max = q

            chosen = self._selectCandidate(cands, alpha)
            
            for c in cands:
                if c is not chosen:
                    heapq.heappush(redo, (-c[0], c[1] * W + c[2]))

            _, a, k = chosen
            b = a + L + k - 1
            fs.add(a, b)
            runs.append((a, b))
            profit += cumP[b] - cumP[a-1]

        runs.sort()
        return Solution(self.inst, runs)
    
    def _precompute(self):
        """Candidate lists, computed once and reused by every GRASP iteration

        k: length offset = length - L
        run given by start a and its k -> b = a + L + k - 1
        W: number of allowed lengths = U - L + 1 (k = 0..W-1)

        ordk[a*W + i]: k of the i-th best run (by P/E) that starts in a
        cnt[a]: number of runs starting in a with P > 0, only runs that don't end after N -> cnt[a] <= W
        main0: heapified min-heap with negative static ratio P/E,
               contains only the best run of every start period

        Does not depend on alpha nor on the iteration -> each construction uses a copy of main0
        Saves self.W, self.ordk, self.cnt, self.main0
        """
        inst = self.inst
        N, L, U = inst.N, inst.L, inst.U
        cumP, cumE = inst.cumP, inst.cumE
        W = U - L + 1
        INF = float('inf')
        ordk = array('H', [0]) * ((N + 1) * W)
        cnt = array('H', [0]) * (N + 1)
        main = []
        
        ks = range(W)

        for a in range(1, N+1):
            maxk = min(W-1, N - a +1-L)
            if maxk < 0:
                continue
            pb, eb = cumP[a-1], cumE[a-1]
            items = []  # (-ratio, k) for all runs starting in a
            for k in ks[:maxk +1]:
                b = a + L + k -1
                p = cumP[b] - pb
                if p > 0:
                    e = cumE[b] - eb
                    items.append((-(p/e) if e > 0 else -INF, k))
            if items:
                if len(items) > 1:
                    items.sort()
                base = a*W
                cnt[a] = len(items)
                ordk[base:base+len(items)] = array('H', [it[1] for it in items])
                main.append((items[0][0], base)) 

        heapq.heapify(main)
        self.W, self.ordk, self.cnt, self.main0 = W, ordk, cnt, main


    def stopCriteria(self) -> bool:
        """True when the elapsed time since startTime exceeds time_limit (as in the course template)"""
        return time.perf_counter() - self.startTime > self.time_limit

    def writeLogLine(self, energy):
        """Print elapsed time, energy and iteration when a better solution is found (only if verbose)"""
        if self.verbose:
            print(f'{time.perf_counter() - self.startTime:10.2f}s  energy={energy}  it={self.iterations}')

    def solve(self) -> Solution:
        """GRASP main loop

        _precompute once, then repeat until the time limit:
            alpha' = 0 in the first iteration (pure greedy), self.alpha afterwards
            S = randomized greedy construction with alpha'
            S = local search on S with the remaining time
            keep S if its energy is lower than the incumbent
        At least one iteration is always done, so a feasible solution is always returned
        """
        self.startTime = time.perf_counter()
        incumbent = None

        self._precompute()

        while True:                                   
            self.iterations += 1
            alpha = 0 if self.iterations == 1 else self.alpha 
            sol = self._greedyRandomizedConstruction(alpha)
            remaining = max(0.0, self.time_limit - (time.perf_counter() - self.startTime))
            sol = local_search(sol, self.strategy, time_limit=remaining)
            if incumbent is None or sol.energy() < incumbent.energy():
                incumbent = sol
                self.writeLogLine(incumbent.energy())
            if self.stopCriteria():
                break
        return incumbent


def grasp(inst: Instance, alpha: float, time_limit: float | None, seed: int,
          strategy: str) -> Solution | None:
    """Entry point called from main.py

    T = 0 -> empty solution (nothing has to be switched ON)
    maximum achievable profit < T -> None (infeasible instance)
    time_limit None -> 60 s (maxExecTime of the course config file)
    Returns the best Solution, with the attribute .iterations (number of GRASP iterations)
    """
    if inst.T == 0:
        return Solution(inst, [])
    if FreeSegments(inst).potential < inst.T:
        return None
    if time_limit is None:
        time_limit = 60.0    
    
    solver = Solver_GRASP(inst, alpha, time_limit, seed, strategy)
    best = solver.solve()
    best.iterations = solver.iterations      
    return best