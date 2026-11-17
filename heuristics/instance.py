import re
import sys
from dataclasses import dataclass, field


@dataclass
class Instance:
    # input data
    N: int
    L: int
    U: int
    T: int
    P: list[int] #P[0] dummy, P[1..N] contains data
    E: list[int] #E[0] dummy, E[1..N] contains data

    cumP: list[int] = field(init=False, repr=False)
    cumE: list[int] = field(init=False, repr=False)

    def __post_init__(self):
        if len(self.P) != self.N + 1:
            raise ValueError(f"P has {len(self.P) - 1} values but N = {self.N}")
        if len(self.E) != self.N + 1:
            raise ValueError(f"E has {len(self.E) - 1} values but N = {self.N}")

        if not (1 <= self.L <= self.U <= self.N):
            raise ValueError(f"It is required 1 <= L <= U <= N, but got L = {self.L}, U = {self.U}, N = {self.N}")

        if self.T < 0:
            raise ValueError(f"T must be non-negative, but got T = {self.T}")
        if any(p < 0 for p in self.P[1:]):
            raise ValueError(f"All P[i] must be non-negative")
        if any(e < 0 for e in self.E[1:]):
            raise ValueError(f"All E[i] must be non-negative")

        self.cumP = [0]
        self.cumE = [0]
        for i in range (1, self.N + 1):
            self.cumP.append(self.cumP[i - 1] + self.P[i])
            self.cumE.append(self.cumE[i - 1] + self.E[i])

    def run_profit(self, start:int, end:int) -> int:
        return self.cumP[end] - self.cumP[start - 1]

    def run_energy(self, start:int, end:int) -> int:
        return self.cumE[end] - self.cumE[start - 1]


def read_instance(path:str) -> Instance:
    with open(path) as f:
        content = f.read()
    scalars = {}
    for param in ['N', 'L', 'U', 'T']:
        pattern = r'^\s*' + param + r'\s*=\s*(\d+)' 
        match = re.search(pattern, content, re.MULTILINE)
        if not match:
            raise ValueError(f"Parameter {param} not found in the instance file")
        scalars[param] = int(match.group(1))

    arrays = {}
    for param in ['P', 'E']:
        pattern = r'^\s*' + param + r'\s*=\s*\[(.*?)\]'
        match = re.search(pattern, content, re.MULTILINE | re.DOTALL)
        if not match:
            raise ValueError(f"Parameter {param} not found in the instance file")
        arrays[param] = [int(x) for x in re.findall(r'\d+', match.group(1))]

    return Instance(
        N=scalars['N'], L=scalars['L'], U=scalars['U'], T=scalars['T'],
        P=[0] + arrays['P'],
        E=[0] + arrays['E'],
    )

if __name__ == "__main__":
    inst = read_instance(sys.argv[1])
    print(f"N={inst.N} L={inst.L} U={inst.U} T={inst.T}")
    print("Total profit:", inst.run_profit(1, inst.N))
    print("Total energy:", inst.run_energy(1, inst.N))