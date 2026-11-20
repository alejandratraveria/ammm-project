import argparse
import random
from instance import Instance

L_RANGE = (2, 6)
U_EXTRA = (2, 10)
VALUE_RANGE = (1, 20)
NOISE = 5
RHO_RANGE = (0.3, 0.7)

def ref_profit(N: int, L: int, U: int, P: list[int]) -> int:
    total = 0
    start = 1
    while start <= N:
        end = min(start + U - 1, N)
        length = end - start + 1
        if length >= L:
            total += sum(P[start - 1:end])      
        start = start + U + 1
    return total

def generate(N: int, seed: int, correlated: bool = False, strong: int | None = None) -> Instance:
    rng = random.Random(seed)

    L = min(rng.randint(*L_RANGE), N)
    U = min(L + rng.randint(*U_EXTRA), N)

    P = [rng.randint(*VALUE_RANGE) for _ in range(N)]

    if strong is not None:
        E = [p + strong for p in P]
    elif correlated:
        E = [max(1, p + rng.randint(-NOISE, NOISE)) for p in P]
    else:
        E = [rng.randint(*VALUE_RANGE) for _ in range(N)]

    rho = rng.uniform(*RHO_RANGE)
    T = round(rho * ref_profit(N, L, U, P))

    return Instance(N, L, U, T, [0] + P, [0] + E)

def write_data(inst: Instance, path: str) -> None:
    with open(path, 'w') as f:
        f.write(f"N = {inst.N};\n")
        f.write(f"L = {inst.L};\n")
        f.write(f"U = {inst.U};\n")
        f.write(f"T = {inst.T};\n")
        f.write(f"P = [ {' '.join(map(str, inst.P[1:]))} ];\n")
        f.write(f"E = [ {' '.join(map(str, inst.E[1:]))} ];\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Random instance generator")
    parser.add_argument("N", type=int, help="number of periods")
    parser.add_argument("--seed", type=int, default=0)

    group = parser.add_mutually_exclusive_group()
    group.add_argument("--correlated", action="store_true",
                       help="E = P + random noise (harder instances)")
    group.add_argument("--strong", type=int, default=None, metavar="K",
                       help="E = P + K, strongly correlated (hardest instances)")

    parser.add_argument("-o", "--output", required=True, help="output .dat file")
    args = parser.parse_args()

    if args.strong is not None and args.strong < 0:
        parser.error("K must be >= 0")

    inst = generate(args.N, args.seed, args.correlated, args.strong)
    write_data(inst, args.output)
    print(f"Generated instance with N={inst.N}, L={inst.L}, U={inst.U}, T={inst.T}")