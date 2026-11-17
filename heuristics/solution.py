import sys
from dataclasses import dataclass, field
from instance import Instance, read_instance

@dataclass 
class Solution:
    inst: Instance
    runs: list[tuple[int,int]] = field(default_factory=list) #sorted list of (start, end) tuples

    def profit(self) -> int:
        return sum(self.inst.run_profit(start,end) for start, end in self.runs)
    
    def energy(self) -> int:
        return sum(self.inst.run_energy(start, end) for start, end in self.runs)

    def check(self) -> str | None:
        N, L, U, T = self.inst.N, self.inst.L, self.inst.U, self.inst.T

        for start, end in self.runs:
            if not (1 <= start <= end <= N):
                return f"Run ({start}, {end}) is out of range [1, {N}]"
            if not (L <= end - start + 1 <= U):
                return f"Run length {end - start + 1} is not in [{L}, {U}]"

        for i in range(len(self.runs) - 1): #i = 0..NumRuns-2
            start1, end1 = self.runs[i]
            start2, end2 = self.runs[i + 1]
            if start2 < end1 + 2: #overlap or adjacent
                return f"Runs ({start1}, {end1}) and ({start2}, {end2}) overlap or are adjacent"
        
        if self.profit() < T:
            return f"Total profit {self.profit()} is less than T = {T}" 
                
        return None #no errors

    def is_feasible(self) -> bool:
        return self.check() is None

    def copy(self) -> 'Solution':
        return Solution(self.inst, list(self.runs))

    def write(self, path:str) -> None:
        with open(path, 'w') as f:
            for start, end in self.runs:
                f.write(f"{start} {end}\n")

def read_solution(inst:Instance, path:str) -> Solution:
    runs = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) != 2:
                raise ValueError(f"Invalid run format: {line}")
            start, end = map(int, parts)
            runs.append((start, end))

    runs.sort() #sort by start time
    return Solution(inst, runs)

if __name__ == "__main__":
    inst = read_instance(sys.argv[1])
    sol = read_solution(inst, sys.argv[2])
    print("Runs:", sol.runs)
    print("Energy:", sol.energy(), "; Profit:", sol.profit())
    print("Check:", sol.check())