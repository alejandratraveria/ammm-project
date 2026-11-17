# ILP Model – Machine ON/OFF Scheduling

## Problem statement

A machine is scheduled over $N$ discrete time periods $i \in \{1,\dots,N\}$. In each period it is either ON (production) or OFF (maintenance).

- **Minimum run length:** once switched ON, the machine stays ON for at least $L$ consecutive periods.
- **Maximum run length:** the machine cannot stay ON for more than $U$ consecutive periods.
- **Boundary conditions:** the machine is OFF before period 1 and right after period $N$.
- Running in period $i$ consumes energy $E_i$ and yields profit $P_i$.
- The total profit must reach at least $T$.

**Goal:** minimise the total energy consumption.

Inputs are integers with $1 \le L \le U \le N$ and $E_i, P_i, T \ge 0$.

A *run* is a maximal block of consecutive ON periods $[a, b]$. The run-length rules require $L \le b - a + 1 \le U$ for every run.

## Parameters

| Symbol | Meaning |
|---|---|
| $N$ | number of time periods |
| $L$ | minimum run length |
| $U$ | maximum run length |
| $T$ | minimum profit threshold |
| $E_i$ | energy consumed if ON in period $i$ |
| $P_i$ | profit obtained if ON in period $i$ |

## Decision variables

$$
x_i \in \{0,1\} \quad i = 1,\dots,N \qquad x_i = 1 \iff \text{the machine is ON in period } i
$$

$$
s_i \in \{0,1\} \quad i = 1,\dots,N \qquad s_i = 1 \iff \text{a run starts in period } i \text{ (OFF in } i-1\text{, ON in } i\text{)}
$$

By convention $x_0 = 0$, since the machine is OFF before period 1.

**Intended values.** The $x_i$ describe the schedule. The $s_i$ are auxiliary variables that mark run starts: in an optimal solution with exact values,

$$
s_i = \max(0,\; x_i - x_{i-1}),
$$

i.e. $s_i = 1$ exactly when $x_{i-1} = 0$ and $x_i = 1$.

*Example:* $x = (1,1,1,1,0,0)$ gives $s = (1,0,0,0,0,0)$.

Only $x$ appears in the objective. $s$ is needed because the minimum-run-length rule depends on *where a run starts*, and that cannot be expressed linearly through $x_i$ alone without many more constraints.

## Objective function

Minimise the total energy consumed:

$$
\min \; \sum_{i=1}^{N} E_i \, x_i
$$

Only ON periods consume energy, so the objective is the sum of $E_i$ over the periods where $x_i = 1$.

## Constraints

### (1) Start detection

$$
s_i \ge x_i - x_{i-1} \qquad i = 1,\dots,N \quad (x_0 = 0)
$$

| $x_{i-1}$ | $x_i$ | $x_i - x_{i-1}$ | effect on $s_i$ |
|---|---|---|---|
| 0 | 1 | 1 | $s_i = 1$ forced (a run starts) |
| 0 | 0 | 0 | none |
| 1 | 1 | 0 | none |
| 1 | 0 | −1 | none |

Every real start is therefore marked. Because $x_0 = 0$, a run that begins in period 1 is also detected, which enforces the condition "OFF before period 1".

### (2) Minimum run length

$$
\sum_{k=\max(1,\, i-L+1)}^{i} s_k \le x_i \qquad i = 1,\dots,N
$$

The left-hand side counts the run starts in the last $L$ periods (window $i-L+1,\dots,i$).

- If a run started at $a$, the window of every $i \in \{a,\dots,a+L-1\}$ contains $a$, so $x_i \ge 1$. The machine therefore stays ON for at least $L$ periods: $a, a+1, \dots, a+L-1$.
- If the run were shorter, ending at $b < a + L - 1$, then $x_{b+1} = 0$ while $s_a$ lies in the window of $b+1$, giving $1 \le 0$, which is infeasible.
- Since the right-hand side is at most 1, there is at most one start in any $L$ consecutive periods. This is consistent with any feasible schedule, where two starts are at least $L+1$ periods apart (a run of at least $L$ plus at least one OFF period).

### (3) OFF after period $N$

$$
s_i = 0 \qquad i = N-L+2,\dots,N
$$

A run that starts in $i \ge N-L+2$ would have to last until period $i + L - 1 \ge N+1$, which is outside the horizon. Since the machine must be OFF after $N$, such starts are forbidden. Combined with (1), the last run, which ends at $N$, also satisfies the minimum length. If $L = 1$, the index set is empty and the constraint disappears.

### (4) Maximum run length

$$
\sum_{j=i}^{i+U} x_j \le U \qquad i = 1,\dots,N-U
$$

Any $U+1$ consecutive periods must include at least one OFF period. A run of length $U+1$ or more would contain such a window with all $x_j = 1$, giving a sum of $U+1 > U$. Conversely, if every run has length at most $U$, no window of $U+1$ periods is entirely ON. If $U = N$, there are no such windows and the constraint disappears. A run ending at $N$ is covered by the last window $N-U,\dots,N$.

### (5) Minimum profit

$$
\sum_{i=1}^{N} P_i \, x_i \ge T
$$

The profit collected over the ON periods must reach the threshold $T$.

## Why $s_i$ needs no upper-bound constraints

Constraint (1) only bounds $s_i$ from **below**. It is natural to ask whether we also need

$$
s_i \le x_i \qquad \text{and} \qquad s_i \le 1 - x_{i-1}
$$

to forbid "phantom" starts, i.e. $s_i = 1$ where no run starts. These constraints are **not needed**. The reason is **not** the objective function: $s$ does not appear in it, so minimising energy exerts no pressure on $s$, whatever the sign of $E_i$. The reasons are the following.

1. **$s_i \le x_i$ is already implied by (2).** The window of constraint (2) at period $i$ always contains $s_i$ itself, so $s_i \le \sum_{k} s_k \le x_i$.

2. **A phantom start with $x_{i-1} = 1$ can only make the model more restrictive, never less.** Constraints (2) and (3) are upper bounds on $s$: setting some $s_i$ to 1 can only tighten them. Feasibility of the schedule is guaranteed by the real starts, which (1) always forces to 1. Hence for *any* feasible $(x, s)$, the vector $x$ is a valid schedule.

3. **No valid schedule is lost.** For every valid schedule $x$, choosing the exact values $s_i = \max(0, x_i - x_{i-1})$ satisfies (1)–(3), as shown above.

By 2 and 3, the set of schedules $x$ allowed by the model is **exactly** the set of valid schedules. Since the objective depends only on $x$, the optimal value is the same as with the extra bounds, which would only add $2N$ redundant constraints. A solver may return phantom $s_i = 1$ values, but they are harmless: the output is built from $x$ only.

*Verification:* for all instances with $N \le 7$ and all valid $(L, U)$, enumerating every $(x, s) \in \{0,1\}^{2N}$ confirms that the schedules accepted by the model coincide with those accepted by `checker.py`.

## Further remarks

- **Tightness.** Constraint (2) is the aggregated "minimum up-time" formulation used in unit commitment (Rajan–Takriti). It needs only $N$ constraints, compared with $O(N \cdot L)$ for the pairwise version $x_i - x_{i-1} \le x_j$ ($j = i,\dots,i+L-1$), and its LP relaxation is tighter.
- **Relaxing $s$.** Once $x$ is integer, (1) forces $s_i = 1$ at every real start, and argument 2 above shows that fractional values elsewhere do not affect validity. Therefore $s$ can be declared continuous in $[0,1]$ without changing the optimum, which halves the number of binary variables.
- **Size.** The model has $2N$ variables and at most $3N + 1$ constraints.
- **Output.** The solution is written as the maximal runs of $x$. Adjacent pairs such as `1 2` and `3 4` must be merged into `1 4`, because the checker does not detect that two touching pairs form a single run longer than $U$.

## Example

$N=6,\ L=2,\ U=5,\ T=14,\ P = (1,9,1,3,4,5),\ E = (1,2,2,3,3,3)$.

Optimal solution: $x = (1,1,1,1,0,0)$, $s = (1,0,0,0,0,0)$, i.e. ON from period 1 to 4.

- (2): periods 1 and 2 are covered by the start at 1, and both are ON.
- (3): $s_6 = 0$.
- (4): two windows of length 6 would be needed, but only one exists ($i = 1$): $\sum_{j=1}^{6} x_j = 4 \le 5$.
- (5): profit $= 1 + 9 + 1 + 3 = 14 \ge 14$.

Energy $= 1 + 2 + 2 + 3 = 8$, which is optimal.
