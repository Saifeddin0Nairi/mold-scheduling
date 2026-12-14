"""Problem data: jobs, instances and the benchmark file parser.

Problem P2 | mold | Cmax
    n jobs must be processed without preemption on 2 identical machines.
    Every job j has a processing time p_j and needs one mold m_j.
    A mold exists in a single copy, so two jobs that share a mold can never
    run at the same time (not even on different machines).
    Instances B add an unavailability interval d_k: after each use of mold k
    the mold is unavailable for d_k time units before it can be used again.
    Objective: minimise the makespan Cmax.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Job:
    id: int          # 0-based index inside its instance
    p: int           # processing time
    mold: int        # mold identifier (1-based, as in the files)


@dataclass
class Instance:
    jobs: List[Job]
    num_molds: int
    num_machines: int = 2
    cls: int = 0                     # generation class (1..6)
    index: int = 0                   # instance number inside its group
    cooldowns: Dict[int, int] = field(default_factory=dict)  # mold -> d_k (instances B)

    @property
    def n(self) -> int:
        return len(self.jobs)

    @property
    def name(self) -> str:
        return f"N{self.n}_M{self.num_molds}_C{self.cls}_I{self.index}"

    def cooldown(self, mold: int) -> int:
        return self.cooldowns.get(mold, 0)

    # ------------------------------------------------------------------ parsing
    @staticmethod
    def parse(file_path: str) -> List["Instance"]:
        """Parse a benchmark file containing instances A or B.

        Layout (blank lines are ignored, an optional first line gives the count)::

            n M class index          <- header
            p_1 ... p_n              <- processing times
            m_1 ... m_n              <- mold of each job
            d_1 ... d_M              <- (instances B only) unavailability per mold

        The cooldown line is recognised because it holds exactly M values and
        is not followed by the job-time line of the same instance.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            rows = [line.split() for line in f if line.strip()]

        pos = 0
        if rows and len(rows[0]) == 1:          # optional "number of instances" line
            pos = 1

        instances: List[Instance] = []
        while pos < len(rows):
            header = rows[pos]
            if len(header) < 2:
                raise ValueError(f"{file_path}: bad header at data row {pos + 1}: {header}")
            n, num_molds = int(header[0]), int(header[1])
            cls = int(header[2]) if len(header) > 2 else 0
            index = int(header[3]) if len(header) > 3 else len(instances) + 1
            times = list(map(int, rows[pos + 1]))
            molds = list(map(int, rows[pos + 2]))
            if len(times) != n or len(molds) != n:
                raise ValueError(f"{file_path}: instance {header} expects {n} jobs, "
                                 f"got {len(times)} times / {len(molds)} molds")
            pos += 3

            cooldowns: Dict[int, int] = {}
            if pos < len(rows) and _is_cooldown_line(rows, pos, num_molds):
                values = list(map(int, rows[pos]))
                cooldowns = {k + 1: d for k, d in enumerate(values)}
                pos += 1

            jobs = [Job(i, times[i], molds[i]) for i in range(n)]
            instances.append(Instance(jobs, num_molds, 2, cls, index, cooldowns))
        return instances


def _is_cooldown_line(rows, pos, num_molds) -> bool:
    """A cooldown line has exactly M values. A header line also has 4 values,
    so when M == 4 we check that the next row looks like a job-time row
    (length == first value of the candidate header)."""
    row = rows[pos]
    if len(row) != num_molds:
        return False
    if len(row) != 4:
        return True
    # ambiguous case: is `row` the header of the next instance?
    nxt = rows[pos + 1] if pos + 1 < len(rows) else None
    return not (nxt is not None and len(nxt) == int(row[0]))
