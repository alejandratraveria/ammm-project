import argparse
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TIME_LIMIT = 1800

STYLE = {
    "cplex":  {"color": "#1F4E79", "marker": "o", "label": "CPLEX"},
    "greedy": {"color": "#FF7651", "marker": "s", "label": "Greedy"},
    "ls":     {"color": "#6B56A0", "marker": "^", "label": "Greedy + LS"},
    "grasp":  {"color": "#D2528D", "marker": "D", "label": "GRASP"},
}
FAMILIES = [("scalable", "Scalable family"), ("hard", "Hard family")]
INK, MUTED, GRID = "#222222", "#6B7280", "#E5E7EB"

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "legend.fontsize": 7.5,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 1.6, "lines.markersize": 4.5, "pdf.fonttype": 42,
})


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def num(x):
    return float(x) if x not in ("", None) else None


def load(results):
    cplex = {"scalable": {}, "hard": {}}
    for fam, fname in [("scalable", "cplex_scalable.csv"), ("hard", "cplex_hard.csv")]:
        for r in read_csv(results / fname):
            cplex[fam][r["instance"]] = r
    heur = {"scalable": defaultdict(lambda: defaultdict(list)), "hard": defaultdict(lambda: defaultdict(list))}
    for r in read_csv(results / "heuristics.csv"):
        heur[r["family"]][r["instance"]][r["algo"]].append(r)
    return cplex, heur


def sizes(rows_by_instance):
    return sorted({int(r["N"]) for r in rows_by_instance.values()})


def xlabel(ax, fam):
    ax.set_xlabel("$N$ (thousands of periods)" if fam == "scalable" else "$N$ (periods)")


def xvals(Ns, fam):
    return [n / 1000 for n in Ns] if fam == "scalable" else Ns


def shared_legend(fig, axes):
    handles, labels = {}, []
    for ax in axes:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in handles:
                handles[l] = h
                labels.append(l)
    fig.legend([handles[l] for l in labels], labels, loc="upper center", ncol=len(labels),
               frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9))


# figure 1
def fig_cplex_time(cplex, out):
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5))
    for ax, (fam, title) in zip(axes, FAMILIES):
        rows = cplex[fam]
        Ns = sizes(rows)
        solved_x, solved_y, tl_x = [], [], []
        med = []
        for n in Ns:
            times = []
            for r in rows.values():
                if int(r["N"]) != n:
                    continue
                t = min(float(r["cplex_time"]), TIME_LIMIT)
                times.append(t)
                x = n / 1000 if fam == "scalable" else n
                if r["optimal"] == "True":
                    solved_x.append(x); solved_y.append(max(t, 0.01))
                else:
                    tl_x.append(x)
            med.append(max(st.median(times), 0.01))
        c = STYLE["cplex"]["color"]
        if fam == "scalable": 
            ax.plot(xvals(Ns, fam), med, color=c, alpha=0.5, zorder=2, label="median (scalable)")
        ax.scatter(solved_x, solved_y, s=22, color=c, edgecolors="white", linewidths=0.8,
                   zorder=3, label="optimal")
        ax.scatter(tl_x, [TIME_LIMIT] * len(tl_x), s=30, marker="x", color=INK, linewidths=1.2,
                   zorder=4, label="time limit reached")
        ax.axhline(TIME_LIMIT, color=MUTED, linestyle="--", linewidth=0.8, zorder=1)
        ax.set_yscale("log")
        ax.set_title(title, color=INK)
        xlabel(ax, fam)
        ax.set_ylabel("CPLEX time (s)")
    shared_legend(fig, axes)
    fig.savefig(out / "cplex_time.pdf")
    fig.savefig(out / "cplex_time.png", dpi=150)
    plt.close(fig)


def gaps(cplex, heur):
    g = {f: {a: defaultdict(list) for a in ("greedy", "ls", "grasp")} for f, _ in FAMILIES}
    best = {f: {a: defaultdict(list) for a in ("grasp",)} for f, _ in FAMILIES}
    for fam, _ in FAMILIES:
        for inst, algos in heur[fam].items():
            ref = num(cplex[fam][inst]["objective"]) if inst in cplex[fam] else None
            if ref is None:
                continue
            n = int(cplex[fam][inst]["N"])
            for a, rows in algos.items():
                energies = [float(r["energy"]) for r in rows]
                g[fam][a][n].append(100 * (st.mean(energies) - ref) / ref)
                if a == "grasp":
                    best[fam][a][n].append(100 * (min(energies) - ref) / ref)
    return g, best


# figure 2
def fig_gap(g, out):
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5))
    for ax, (fam, title) in zip(axes, FAMILIES):
        for a in ("greedy", "ls", "grasp"):
            Ns = sorted(g[fam][a])
            means = [st.mean(g[fam][a][n]) for n in Ns]
            s = STYLE[a]
            ax.plot(xvals(Ns, fam), means, color=s["color"], marker=s["marker"],
                    markeredgecolor="white", markeredgewidth=0.6, label=s["label"], zorder=3)
            for n in Ns:
                xs = [n / 1000 if fam == "scalable" else n] * len(g[fam][a][n])
                ax.scatter(xs, g[fam][a][n], s=8, color=s["color"], alpha=0.35, linewidths=0, zorder=2)
        ax.set_ylim(bottom=0)
        ax.set_title(title, color=INK)
        xlabel(ax, fam)
        ax.set_ylabel("Gap w.r.t. CPLEX (%)")
    shared_legend(fig, axes)
    fig.savefig(out / "gap.pdf")
    fig.savefig(out / "gap.png", dpi=150)
    plt.close(fig)


# figure 3
def fig_time(cplex, heur, out):
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5))
    for ax, (fam, title) in zip(axes, FAMILIES):
        Ns = sizes(cplex[fam])
        series = {"cplex": [], "greedy": [], "ls": [], "grasp": []}
        for n in Ns:
            insts = [i for i, r in cplex[fam].items() if int(r["N"]) == n]
            series["cplex"].append(st.median(min(float(cplex[fam][i]["cplex_time"]), TIME_LIMIT) for i in insts))
            for a in ("greedy", "ls", "grasp"):
                ts = [float(r["time"]) for i in insts for r in heur[fam][i][a]]
                series[a].append(st.median(ts))
        for a in ("cplex", "greedy", "ls", "grasp"):
            s = STYLE[a]
            ax.plot(xvals(Ns, fam), [max(t, 1e-3) for t in series[a]], color=s["color"], marker=s["marker"],
                    markeredgecolor="white", markeredgewidth=0.6, label=s["label"], zorder=3)
        ax.set_yscale("log")
        ax.set_title(title, color=INK)
        xlabel(ax, fam)
        ax.set_ylabel("Median time (s)")
    shared_legend(fig, axes)
    fig.savefig(out / "time.pdf")
    fig.savefig(out / "time.png", dpi=150)
    plt.close(fig)


# figure 4
def tuning_stats(path):
    rows = read_csv(path)
    best = {}
    for r in rows:
        best[r["instance"]] = min(best.get(r["instance"], float("inf")), float(r["energy"]))
    dev = {f: defaultdict(list) for f, _ in FAMILIES}
    for r in rows:
        e, b = float(r["energy"]), best[r["instance"]]
        dev[r["family"]][float(r["alpha"])].append(100 * (e - b) / b)
    return dev


def fig_tuning(path, out):
    dev = tuning_stats(path)
    fig, ax = plt.subplots(figsize=(4.4, 2.6))
    colors = {"scalable": STYLE["cplex"]["color"], "hard": STYLE["greedy"]["color"]}
    markers = {"scalable": "o", "hard": "s"}
    for fam, _ in FAMILIES:
        alphas = sorted(dev[fam])
        means = [st.mean(dev[fam][a]) for a in alphas]
        stds = [st.stdev(dev[fam][a]) for a in alphas]
        ax.errorbar(alphas, means, yerr=stds, color=colors[fam], marker=markers[fam],
                    markeredgecolor="white", markeredgewidth=0.6, ecolor=colors[fam],
                    elinewidth=0.8, capsize=2, zorder=3, label=fam)
    ax.set_xscale("symlog", linthresh=0.01)   # alpha = 0 is part of the grid, so no pure log axis
    ax.set_ylim(bottom=0)
    ax.set_xlabel(r"$\alpha$")
    ax.set_ylabel("mean deviation from best known (%)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "tuning_alpha.pdf")
    fig.savefig(out / "tuning_alpha.png", dpi=150)
    plt.close(fig)


def summary(g, best, heur):
    print("Gap w.r.t. CPLEX (%)  [GRASP: mean over seeds; best = best seed]")
    for fam, title in FAMILIES:
        print(f"  {title}")
        for a in ("greedy", "ls", "grasp"):
            allg = [x for n in g[fam][a] for x in g[fam][a][n]]
            print(f"    {a:7s} mean {st.mean(allg):5.2f}   max {max(allg):5.2f}")
        allb = [x for n in best[fam]["grasp"] for x in best[fam]["grasp"][n]]
        print(f"    grasp*  mean {st.mean(allb):5.2f}   max {max(allb):5.2f}   (best seed)")
    rows = [r for fam, _ in FAMILIES for i in heur[fam].values() for a in i.values() for r in a]
    ok = sum(r["checker_ok"] == "True" for r in rows)
    print(f"Heuristic runs validated by the checker: {ok}/{len(rows)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Figures for the report")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="docs/report/figures")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cplex, heur = load(Path(args.results))
    g, best = gaps(cplex, heur)

    fig_cplex_time(cplex, out)
    fig_gap(g, out)
    fig_time(cplex, heur, out)
    tuning = Path(args.results) / "tuning_alpha.csv"
    if tuning.exists():
        fig_tuning(tuning, out)
    else:
        print(f"{tuning} not found: tuning figure skipped")
    summary(g, best, heur)
    print(f"Figures written to {out}/")