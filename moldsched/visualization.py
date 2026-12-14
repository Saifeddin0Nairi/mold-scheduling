"""Gantt chart of a schedule (one row per machine, one colour per mold)."""
from __future__ import annotations

from typing import Optional

from .schedule import Schedule


def plot_gantt(schedule: Schedule, title: Optional[str] = None, save_path: Optional[str] = None,
               show_labels: Optional[bool] = None):
    import matplotlib
    if save_path:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    inst = schedule.instance
    molds = sorted({j.mold for j in inst.jobs})
    cmap = plt.get_cmap("tab20" if len(molds) > 10 else "tab10")
    color = {k: cmap(i % cmap.N) for i, k in enumerate(molds)}
    if show_labels is None:
        show_labels = inst.n <= 60

    fig, ax = plt.subplots(figsize=(12, 1.2 + 1.1 * inst.num_machines))
    for j in inst.jobs:
        m, s = schedule.job_machine[j.id], schedule.job_start[j.id]
        ax.broken_barh([(s, j.p)], (m * 10 + 1, 8), facecolors=color[j.mold],
                       edgecolor="white", linewidth=0.6)
        if show_labels and j.p >= schedule.makespan / 80:
            ax.text(s + j.p / 2, m * 10 + 5, str(j.id), ha="center", va="center",
                    fontsize=6, color="white")
    ax.set_yticks([m * 10 + 5 for m in range(inst.num_machines)])
    ax.set_yticklabels([f"Machine {m + 1}" for m in range(inst.num_machines)])
    ax.set_xlim(0, schedule.makespan * 1.01)
    ax.set_xlabel("time")
    ax.axvline(schedule.makespan, color="black", lw=1, ls="--")
    ax.set_title(title or f"{inst.name}  -  Cmax = {schedule.makespan}")
    if len(molds) <= 20:
        ax.legend(handles=[Patch(color=color[k], label=f"mold {k}") for k in molds],
                  loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=min(10, len(molds)),
                  fontsize=8, frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    else:
        plt.show()
    return fig
