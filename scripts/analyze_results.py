"""Build the figures and summary tables from a results CSV.

    python scripts/analyze_results.py results/results_A.csv -o results
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from moldsched import Instance, solve  # noqa: E402
from moldsched.visualization import plot_gantt  # noqa: E402

METHODS = ["LPT", "Dispatch", "GRASP", "SA", "BnB"]
COLORS = {"LPT": "#E07A5F", "Dispatch": "#3D85C6", "GRASP": "#81B29A", "SA": "#9B72CF", "BnB": "#2B2D42"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})


def save(fig, out, name):
    fig.tight_layout()
    fig.savefig(os.path.join(out, name), dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--out", default="results")
    ap.add_argument("--instances", default="data/instances_A.txt")
    a = ap.parse_args()
    figs = os.path.join(a.out, "figures")
    os.makedirs(figs, exist_ok=True)

    df = pd.read_csv(a.csv)
    df["Optimal"] = df["Optimal"].astype(str) == "True"
    for m in METHODS:
        df[f"gap_{m}"] = 100 * (df[m] - df["LB"]) / df["LB"]
        df[f"hit_{m}"] = df[m] == df["BnB"]          # reaches the best known value

    # 1) share of instances where each method reaches the best known value, by N
    g = df.groupby("N")[[f"hit_{m}" for m in METHODS]].mean() * 100
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    for m in METHODS[:-1]:
        ax.plot(g.index, g[f"hit_{m}"], marker="o", lw=2.2, color=COLORS[m], label=m)
    ax.plot(g.index, df.groupby("N")["Optimal"].mean() * 100, marker="s", lw=2.2, ls="--",
            color=COLORS["BnB"], label="proved optimal (B&B)")
    ax.set_xlabel("number of jobs N"); ax.set_ylabel("% of instances")
    ax.set_ylim(0, 102); ax.legend(ncol=3, fontsize=8, frameon=False, loc="lower left")
    ax.set_title("How often each method reaches the best known makespan")
    save(fig, figs, "best_rate_by_N.png")

    # 2) mean gap to the lower bound by number of molds
    gm = df.groupby("Molds")[[f"gap_{m}" for m in METHODS]].mean()
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    w = 0.16
    for i, m in enumerate(METHODS):
        ax.bar([x + (i - 2) * w for x in range(len(gm))], gm[f"gap_{m}"], w, color=COLORS[m], label=m)
    ax.set_xticks(range(len(gm))); ax.set_xticklabels([f"M = {k}" for k in gm.index])
    ax.set_ylabel("mean gap to LB (%)"); ax.legend(ncol=5, fontsize=8, frameon=False)
    ax.set_title("Average distance to the lower bound, by number of molds")
    save(fig, figs, "gap_by_molds.png")

    # 3) runtime by N (log scale)
    gt = df.groupby("N")[[f"T_{m}" for m in METHODS]].mean()
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    for m in METHODS:
        ax.plot(gt.index, gt[f"T_{m}"].clip(lower=1e-5), marker="o", lw=2, color=COLORS[m], label=m)
    ax.set_yscale("log"); ax.set_xlabel("number of jobs N"); ax.set_ylabel("mean time (s, log)")
    ax.legend(ncol=5, fontsize=8, frameon=False); ax.set_title("Computation time")
    save(fig, figs, "runtime_by_N.png")

    # 4) which term of the lower bound is binding: mold bound vs P2 relaxation
    if "RefP2" in df and df["RefP2"].notna().all():
        df["mold_binding"] = df["LB"] > df["RefP2"]
        gb = df.groupby("Molds")["mold_binding"].mean() * 100
        fig, ax = plt.subplots(figsize=(7.5, 2.8))
        ax.bar([f"M = {k}" for k in gb.index], gb.values, color="#F2CC8F", edgecolor="#E07A5F", lw=1.5)
        for i, v in enumerate(gb.values):
            ax.text(i, v + 2, f"{v:.0f}%", ha="center", fontweight="bold")
        ax.set_ylim(0, 110); ax.set_ylabel("% of instances")
        ax.set_title("Instances where the mold bound beats the P2||Cmax reference value")
        save(fig, figs, "mold_bound_vs_reference.png")

    # 5) Gantt chart of one representative instance
    insts = Instance.parse(a.instances)
    inst = insts[60]           # N=50, M=5 molds, class 1, instance 1
    plot_gantt(solve(inst, time_limit=5)["schedule"], save_path=os.path.join(figs, "gantt_example.png"))

    # summary tables
    summ = pd.DataFrame({
        "instances": df.groupby("N").size(),
        "proved optimal %": df.groupby("N")["Optimal"].mean() * 100,
        **{f"{m} gap %": df.groupby("N")[f"gap_{m}"].mean() for m in METHODS},
        **{f"{m} time s": df.groupby("N")[f"T_{m}"].mean() for m in METHODS},
    }).round(3)
    overall = {
        "instances": len(df), "proved optimal": int(df["Optimal"].sum()),
        **{f"{m} reaches best %": round(100 * df[f"hit_{m}"].mean(), 2) for m in METHODS},
        **{f"{m} mean gap %": round(df[f"gap_{m}"].mean(), 4) for m in METHODS},
        "max final gap %": round(df["Gap%"].max(), 3),
    }
    with open(os.path.join(a.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("# Results summary\n\n## Overall\n\n")
        for k, v in overall.items():
            f.write(f"- **{k}**: {v}\n")
        f.write("\n## By number of jobs\n\n" + summ.to_markdown() + "\n")
        f.write("\n## By number of molds\n\n" + df.groupby("Molds").agg(
            proved_optimal_pct=("Optimal", lambda s: 100 * s.mean()),
            **{f"{m}_gap_pct": (f"gap_{m}", "mean") for m in METHODS}).round(3).to_markdown() + "\n")
        open_ = df[~df["Optimal"]]
        f.write(f"\n## Instances not proved optimal ({len(open_)})\n\n")
        if len(open_):
            f.write(open_[["Instance", "LB", "BnB", "Gap%"]].to_markdown(index=False) + "\n")
    print(open(os.path.join(a.out, "summary.md"), encoding="utf-8").read()[:3000])


if __name__ == "__main__":
    main()
