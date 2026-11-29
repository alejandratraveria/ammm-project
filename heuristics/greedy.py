"""
Ground set: all runs (a,b) with L <= b-a+1 <= U 
Greedy function: maximise q(c, S) = min(P(c), T - P(S)) / E(c)
Feasibility: run c may be added to S iff
                1) it lies completely inside a "free segment" (no overlap with a run of S and at least one OFF period to every run of S), and
                2) after adding c, T is still reachable, i.e. P(S) + P(c) + sum of the best possible profit of every free segment  >= T
            Condition 2) is an invariant, so the construction can never get stuck: if the instance is feasible, the result is feasible
Solution function: P(S) >= T
"""
from instance import Instance
from solution import Solution
from collections import deque
import heapq
from array import array

class FreeSegments:
    def __init__(self, inst: Instance):
        self.inst = inst
        N = inst.N
        self.cumP = inst.cumP
        # At the start everything is one free segment [1, N]
        self.seg_s = [0] + [1] * N + [0,0]
        self.seg_e = [0] + [N] * N + [0,0]
        self.F = [0] * (N+3)
        self.B = [0] * (N+3)
        self.computeF(1,N)
        self.computeB(1,N)
        # F[N] is the best profit of the whole horizon. If it is below T the instance has no feasible solution at all
        self.potential = self.F[N]

    """Prefix table F for segment [s, e]
    F[j] = max profit using runs inside periods s..j
    Two possible cases, take the maximum:
        1) period j is not the end of a run -> F[j-1]
        2) run ends in j and starts in st -> profit of run st..j + F[st-2]
    """
    def computeF(self, s : int, e: int) -> None:
        L, U, cumP, F = self.inst.L, self.inst.U, self.cumP, self.F
        window = deque()
        for j in range(s, e + 1):
            start = j - L + 1
            if start >= s:
                prev = F[start - 2] if start - 2 >= s else 0
                value = prev - cumP[start - 1]
                while window and window[-1][1] <= value:
                    window.pop()
                window.append((start, value))

            first = j - U + 1
            while window and window[0][0] < first:
                window.popleft()

            best = F[j-1] if j > s else 0
            if window:
                v = cumP[j] + window[0][1]
                if v > best:
                    best = v
            F[j] = best

    """Suffix table B for segment [s, e]
    B[j] = max profit using runs inside periods j..e
    Two possible cases, take the maximum:
        1) period j is not the start of a run -> B[j+1]
        2) run starts in j and ends in en -> profit of run j..en + B[en+2]
    """
    def computeB(self, s : int, e: int) -> None:
        L, U, cumP, B = self.inst.L, self.inst.U, self.cumP, self.B
        window = deque()
        for j in range(e, s - 1, -1):
            end = j + L - 1
            if end <= e:
                nxt = B[end + 2] if end + 2 <= e else 0
                value = cumP[end] + nxt
                while window and window[-1][1] <= value:
                    window.pop()
                window.append((end, value))

            last = j + U - 1
            while window and window[0][0] > last:
                window.popleft()

            best = B[j+1] if j < e else 0
            if window:
                v = window[0][1] - cumP[j - 1]
                if v > best:
                    best = v
            B[j] = best

    """Potential after adding run (a,b) or None if (a,b) is not allowed

    the old best value of the segment [s,e] containing (a,b) replaced by P(a..b) + best profit left (F[a-2]) + best profit right (B[b+2])
    new potential = potential - F[e] + P(a..b) + F[a-2] + B[b+2]

    caller accepts run (a, b) only if new potential >= T
    """
    def potential_after(self, a: int, b: int):
        s = self.seg_s[a]
        if s == 0:
            return None
        e = self.seg_e[a]
        if b > e:
            return None
        left = self.F[a-2] if a-2 >= s else 0
        right = self.B[b+2] if b+2 <= e else 0
        return self.potential - self.F[e] + (self.cumP[b] - self.cumP[a-1]) + left + right

    def add(self, a: int, b: int) -> None:
        L = self.inst.L
        s, e = self.seg_s[a], self.seg_e[a]
        self.potential = self.potential_after(a, b)
        seg_s, seg_e = self.seg_s, self.seg_e

        lo, hi = max(a-1, s), min(b+1, e)
        seg_s[lo:hi +1] = [0] * (hi - lo + 1)

        if a - 2 >= s:
            if a - 1 - s >= L:
                seg_e[s:a-1] = [a-2] * (a - 1 -s)
                self.computeB(s, a-2)
            else:
                seg_s[s: a-1] = [0] * (a - 1- s)

        if b +2 <= e:
            if e - b - 1 >= L:
                seg_s[b + 2: e + 1] = [b+2] * (e- b- 1)
                self.computeF(b+2, e)
            else:
                seg_s[b +2:e+1] = [0] * (e-b-1)

def greedy(inst: Instance) -> Solution | None:
    N, L, U, T = inst.N, inst.L, inst.U, inst.T
    cumP, cumE = inst.cumP, inst.cumE

    if T == 0:
        return Solution(inst, [])

    fs = FreeSegments(inst)
    if fs.potential < T:
        return None

    """ranking candidates, kept per start period

    k: length offset = length - L
    run given by start a und its k -> b = a + L + k -1

    W: number of allowed length = U - L +1 (k=0..W-1)

    ordk[a*W+1]: k of the i-th best run that starts in a
    cnt[a]: number of runs starting in a, only runs that don't end after period N -> cnt[a] <= W

    main: min-heap holds negative static ratio P/E, contains only the best not-yet-popped candidate of every start period
    """
    W = U - L + 1
    INF = float('inf')
    ordk = array('H', [0]) * ((N + 1) *W)
    cnt = array('H', [0]) * (N +1)

    main = []
    ks = range(W)
    for a in range(1, N+1):
        maxk = min(W-1, N - a +1-L)
        if maxk < 0:
            continue
        pb, eb = cumP[a-1], cumE[a-1]
        items = []                          # (-ratio, k) for all runs starting in a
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

    # redo: holds candidates that were re-evaluated (new P/E) and put back with code = a*W +k, not a*W+i
    redo = []
    profit = 0
    runs = []
    while profit < T:
        # Take run with largest ratio from redo or main
        mk = -main[0][0] if main else -1.0
        if redo and -redo[0][0] > mk:
            sk, code = heapq.heappop(redo)
            sk = -sk
            a, k = divmod(code, W)
        elif main:
            nsk, code = heapq.heappop(main)
            sk = -nsk
            a, pos = divmod(code, W)
            k = ordk[code]
            if pos +1 < cnt[a] and fs.seg_s[a] != 0:
                k2 = ordk[code +1]
                b2 = a + L + k2 - 1
                p2 = cumP[b2] - cumP[a-1]
                e2 = cumE[b2] - cumE[a-1]
                heapq.heappush(main, (-(p2/e2) if e2 > 0 else -INF, code +1))

        b = a + L + k - 1

        # check if still feasible after adding run
        pot = fs.potential_after(a, b)
        if pot is None or pot < T:
            continue

        # current greedy value min(P, T-P(S)) / E
        p = cumP[b] - cumP[a-1]
        e = cumE[b] - cumE[a-1]
        need = T - profit
        pc = p if p < need else need
        tk = pc / e if e > 0 else INF

        # tk < sk: stored ratio was too optimistic
        # Accept the candidate only if it still beats the best remaining upper bound 'nk', else put it back with its true ratio and continue
        if tk < sk:
            nk = -main[0][0] if main else -1.0
            if redo and -redo[0][0] > nk:
                nk = -redo[0][0]
            if tk < nk:
                heapq.heappush(redo, (-tk, a*W + k))
                continue

        fs.add(a, b)
        runs.append((a, b))
        profit += p

    runs.sort()
    return Solution(inst, runs)
        