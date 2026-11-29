"""
Neighbourhoods:
    N1  remove run
    N2  replace a run c by any run c' that fits between its (covers shrinking, extending, shifting)
    N3  merge two consecutive runs into one run c'
    N4  split a run by switching off a block of >=1 periods in its interior

Search strategies (parameter 'strategy'):
    'first': inside a neighborhood, the first improving move found is applied
    'best': inside a neighbothood, the bets improving move of this run is applied

* after a move only the runs whose window or content changed are queued again
* moves that raise the profit can make infeasible moves feasible -> full list re-queued
"""
from solution import Solution
import time
from collections import deque

class LocalSearch:
    def __init__(self, sol: Solution, strategy: str):
        inst = sol.inst
        self.inst = inst
        self.first = strategy == 'first'
        self.N, self.L, self.U = inst.N, inst.L, inst.U
        self.cumP, self.cumE = inst.cumP, inst.cumE
        runs = sol.runs
        k = len(runs)
        self.A = [a for a, _ in runs]
        self.B = [b for _, b in runs]
        self.prv = list(range(-1, k -1))
        self.nxt = list(range(1, k +1))
        if k:
            self.nxt[-1] = -1
        self.alive = [True] *k
        self.head = 0 if k else -1
        self.slack = sol.profit() - inst.T
        self.slack_up = False
        self.moves = {'N1': 0, 'N2': 0, 'N3': 0, 'N4': 0}

    def lo(self, i):
        p = self.prv[i]
        return self.B[p] +2 if p>=0 else 1

    def hi(self, j):
        n = self.nxt[j]
        return self.A[n] -2 if n>=0 else self.N

    def n1(self, i):
        a, b = self.A[i], self.B[i]
        ec = self.cumE[b] - self.cumE[a-1]
        if ec > 0 and self.cumP[b] - self.cumP[a-1] <= self.slack:
            return (ec, 'N1', None)
        return None

    def best_run_in_window(self, lo, hi, ec, pc):
        L, U, cumP, cumE = self.L, self.U, self.cumP, self.cumE
        need = pc - self.slack
        best_g, best = 0, None
        first = self.first
        for a2 in range(lo, hi -L +2):
            ce, cp = cumE[a2 - 1], cumP[a2 - 1]
            top = min(U, hi - a2 + 1)
            for ln in range(L, top + 1):
                b2 = a2 + ln - 1
                g = ec - (cumE[b2] - ce)
                if g > best_g and cumP[b2] - cp >= need:
                    best_g, best = g, (a2, b2)
                    if first:
                        return best_g, best
        return best_g, best

    def n2(self, i):
        a, b = self.A[i], self.B[i]
        ec = self.cumE[b] - self.cumE[a - 1]
        pc = self.cumP[b] - self.cumP[a - 1]
        g, run = self.best_run_in_window(self.lo(i), self.hi(i), ec, pc)
        return (g, 'N2', run) if run else None

    def n3(self, i):
        j = self.nxt[i]
        if j < 0:
            return None
        a1, b1, a2, b2 = self.A[i], self.B[i], self.A[j], self.B[j]
        ec = self.cumE[b1] - self.cumE[a1 - 1] + self.cumE[b2] - self.cumE[a2 - 1]
        pc = self.cumP[b1] - self.cumP[a1 - 1] + self.cumP[b2] - self.cumP[a2 - 1]
        g, run = self.best_run_in_window(self.lo(i), self.hi(j), ec, pc)
        return (g, 'N3', run) if run else None

    def n4(self, i):
        a, b = self.A[i], self.B[i]
        L, cumP, cumE, slack = self.L, self.cumP, self.cumE, self.slack
        if b - a + 1 < 2 * L + 1:
            return None
        best_g, best = 0, None
        for x in range(a + L, b - L + 1):      
            for y in range(x, b - L + 1):            
                g = cumE[y] - cumE[x - 1]
                if g > best_g and cumP[y] - cumP[x - 1] <= slack:
                    best_g, best = g, (x, y)
                    if self.first:
                        return best_g, 'N4', best
        return (best_g, 'N4', best) if best else None 

    def find(self, i):
        for nb in (self.n1, self.n2, self.n3, self.n4):
            mv = nb(i)
            if mv is not None:
                return mv
        return None

    def unlink(self, j):
        p, n = self.prv[j], self.nxt[j]
        if p >= 0:
            self.nxt[p] = n
        else:
            self.head = n
        if n >= 0:
            self.prv[n] = p
        self.alive[j] = False
        return p, n

    def around(self, y, out):
        prv, nxt = self.prv, self.nxt
        if y < 0:
            return 
        out.add(y)
        p = prv[y]
        if p >= 0:
            out.add(p)
            if prv[p] >= 0:
                out.add(prv[p])
        if nxt[y] >= 0:
            out.add(nxt[y])

    def profit(self, a, b):
        return self.cumP[b] - self.cumP[a-1]

    def apply(self, i, mv):
        gain, kind, par = mv
        self.moves[kind] += 1
        a, b = self.A[i], self.B[i]
        touched = set()
        if kind == 'N1':
            dP = -self.profit(a, b)
            p, n = self.unlink(i)
            self.around(p, touched)
            self.around(n, touched)
        elif kind == 'N2':
            a2, b2 = par
            dP = self.profit(a2, b2) - self.profit(a, b)
            self.A[i], self.B[i] = a2, b2
            self.around(i, touched)
        elif kind == 'N3':
            j = self.nxt[i]
            a2, b2 = par
            dP = self.profit(a2, b2) - self.profit(a, b) - self.profit(self.A[j], self.B[j])
            self.unlink(j)
            self.A[i], self.B[i] = a2, b2
            self.around(i, touched)
        else: 
            x, y = par
            dP = -self.profit(x, y)
            r = len(self.A)
            self.A.append(y + 1); self.B.append(b)
            n = self.nxt[i]
            self.prv.append(i); self.nxt.append(n)
            self.alive.append(True)
            if n >= 0:
                self.prv[n] = r
            self.nxt[i] = r
            self.B[i] = x - 1
            self.around(i, touched)
            self.around(r, touched)
        if dP > 0:
            self.slack_up = True
        self.slack += dP
        return touched

    def run(self, deadline):
        alive = self.alive
        q = deque(range(len(alive)))
        inq = [True] * len(alive)
        while True:
            while q:
                if deadline is not None and time.perf_counter() > deadline:
                    return False
                i = q.popleft()
                inq[i] = False
                if not alive[i]:
                    continue
                mv = self.find(i)
                if mv is None:
                    continue
                for t in self.apply(i, mv):
                    if not alive[t]:
                        continue
                    if t >= len(inq):
                        inq.extend([False] * (t + 1 - len(inq)))
                    if not inq[t]:
                        inq[t] = True
                        q.append(t)
            if not self.slack_up:
                return True
            self.slack_up = False                   
            for i in range(len(alive)):
                if alive[i]:
                    if i >= len(inq):
                        inq.extend([False] * (i + 1 - len(inq)))
                    if not inq[i]:
                        inq[i] = True
                        q.append(i)

    def runs(self):
        out, i = [], self.head
        while i >= 0:
            out.append((self.A[i], self.B[i]))
            i = self.nxt[i]
        return out

def local_search(sol: Solution, strategy:str ='best', time_limit: float | None = None, stats: dict | None = None) -> Solution:
    ls = LocalSearch(sol, strategy)
    deadline = None if time_limit is None else time.perf_counter()+ time_limit
    ls.run(deadline)
    return Solution(sol.inst, ls.runs())