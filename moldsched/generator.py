"""Random instance generator following the benchmark description.

Classes of processing times:
    1: U(1,10)   2: U(1,20)   3: U(1,50)
    4: B(1,10)   5: B(1,20)   6: B(1,50)
The binomial classes are read as  p = 1 + Binomial(hi - 1, 0.5)  (values in [1, hi]).
Molds are drawn uniformly in 1..M. With `cooldown_max` > 0 an unavailability
interval U(1, cooldown_max) is drawn for every mold (instances B).
"""
from __future__ import annotations

import random
from typing import List, Optional

from .instance import Instance, Job

CLASS_RANGE = {1: 10, 2: 20, 3: 50, 4: 10, 5: 20, 6: 50}


def random_instance(n: int, num_molds: int, cls: int = 1, index: int = 1,
                    cooldown_max: int = 0, seed: Optional[int] = None) -> Instance:
    rng = random.Random(seed)
    hi = CLASS_RANGE[cls]
    if cls <= 3:
        times = [rng.randint(1, hi) for _ in range(n)]
    else:
        times = [1 + sum(rng.random() < 0.5 for _ in range(hi - 1)) for _ in range(n)]
    molds = [rng.randint(1, num_molds) for _ in range(n)]
    cooldowns = {k: rng.randint(1, cooldown_max) for k in range(1, num_molds + 1)} if cooldown_max else {}
    jobs = [Job(i, times[i], molds[i]) for i in range(n)]
    return Instance(jobs, num_molds, 2, cls, index, cooldowns)


def write_instances(instances: List[Instance], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{len(instances)}\n\n")
        for inst in instances:
            f.write(f"{inst.n} {inst.num_molds} {inst.cls} {inst.index}\n")
            f.write(" ".join(str(j.p) for j in inst.jobs) + "\n")
            f.write(" ".join(str(j.mold) for j in inst.jobs) + "\n")
            if inst.cooldowns:
                f.write(" ".join(str(inst.cooldown(k)) for k in range(1, inst.num_molds + 1)) + "\n")
            f.write("\n")
