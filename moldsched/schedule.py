"""Schedule representation, decoding and feasibility checking."""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from .instance import Instance, Job


class Schedule:
    """A complete schedule: start time and machine of every job.

    Two ways to build one:

    * ``Schedule(instance, machine_assignments)`` - give the *sequence* of jobs on
      each machine; the decoder below computes the earliest feasible start
      times (mold-aware list scheduling).
    * ``Schedule.from_sequence(instance, [(job, machine), ...])`` - serial
      schedule generation: jobs are placed one after the other, each at the
      earliest time when both its machine and its mold are free.
    """

    def __init__(self, instance: Instance, machine_assignments: Sequence[Sequence[Job]] | None = None):
        self.instance = instance
        self.job_start: Dict[int, int] = {}
        self.job_finish: Dict[int, int] = {}
        self.job_machine: Dict[int, int] = {}
        self.makespan = 0
        if machine_assignments is not None:
            self.machine_assignments = [list(q) for q in machine_assignments]
            self._decode()

    # ---------------------------------------------------------------- builders
    @classmethod
    def from_sequence(cls, instance: Instance, sequence: Sequence[Tuple[Job, int]]) -> "Schedule":
        s = cls(instance)
        machine_time = [0] * instance.num_machines
        mold_free: Dict[int, int] = {}
        queues: List[List[Job]] = [[] for _ in range(instance.num_machines)]
        for job, m in sequence:
            start = max(machine_time[m], mold_free.get(job.mold, 0))
            s._place(job, m, start)
            machine_time[m] = start + job.p
            mold_free[job.mold] = start + job.p + instance.cooldown(job.mold)
            queues[m].append(job)
        s.machine_assignments = queues
        s.makespan = max(machine_time) if s.job_finish else 0
        return s

    def _place(self, job: Job, machine: int, start: int) -> None:
        self.job_start[job.id] = start
        self.job_finish[job.id] = start + job.p
        self.job_machine[job.id] = machine

    # ----------------------------------------------------------------- decoder
    def _decode(self) -> None:
        """Merge the machine queues in time order.

        At every step the head job that can start earliest (machine free and
        mold free, cooldown included) is scheduled. Ties go to the lowest
        machine index. The result is always feasible.
        """
        inst = self.instance
        queues = self.machine_assignments
        heads = [0] * inst.num_machines
        machine_time = [0] * inst.num_machines
        mold_free: Dict[int, int] = {}
        remaining = sum(len(q) for q in queues)
        while remaining:
            best = None
            for m, q in enumerate(queues):
                if heads[m] < len(q):
                    job = q[heads[m]]
                    start = max(machine_time[m], mold_free.get(job.mold, 0))
                    if best is None or start < best[0]:
                        best = (start, m, job)
            start, m, job = best
            self._place(job, m, start)
            machine_time[m] = start + job.p
            mold_free[job.mold] = start + job.p + inst.cooldown(job.mold)
            heads[m] += 1
            remaining -= 1
        self.makespan = max(self.job_finish.values()) if self.job_finish else 0

    # ------------------------------------------------------------- validation
    def is_feasible(self) -> bool:
        """Independent check of all constraints (used by the tests)."""
        inst = self.instance
        if set(self.job_start) != {j.id for j in inst.jobs}:
            return False
        jobs = inst.jobs
        # 1) one job at a time per machine, 2) one job at a time per mold (+ cooldown)
        by_machine: Dict[int, List[Job]] = {}
        by_mold: Dict[int, List[Job]] = {}
        for j in jobs:
            by_machine.setdefault(self.job_machine[j.id], []).append(j)
            by_mold.setdefault(j.mold, []).append(j)
        for group, gap in [(g, lambda j: 0) for g in by_machine.values()] + \
                          [(g, lambda j: inst.cooldown(j.mold)) for g in by_mold.values()]:
            group = sorted(group, key=lambda j: self.job_start[j.id])
            for a, b in zip(group, group[1:]):
                if self.job_finish[a.id] + gap(a) > self.job_start[b.id]:
                    return False
        return all(self.job_start[j.id] >= 0 for j in jobs)

    def __repr__(self) -> str:
        return f"Schedule(makespan={self.makespan}, jobs={len(self.job_start)})"
