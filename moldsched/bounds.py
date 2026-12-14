"""Lower bounds on the optimal makespan."""
from __future__ import annotations

import math
from typing import Dict

from .instance import Instance


def mold_loads(instance: Instance) -> Dict[int, int]:
    """Time a mold is busy: its jobs run one after the other, with the
    cooldown d_k between two consecutive uses (instances B)."""
    load: Dict[int, int] = {}
    count: Dict[int, int] = {}
    for j in instance.jobs:
        load[j.mold] = load.get(j.mold, 0) + j.p
        count[j.mold] = count.get(j.mold, 0) + 1
    return {k: load[k] + (count[k] - 1) * instance.cooldown(k) for k in load}


def lower_bound(instance: Instance) -> int:
    """LB = max( ceil(sum p / 2),  max p,  max_k load(mold k) ).

    * the two machines share the total work            -> ceil(sum p / 2)
    * a job cannot be split                            -> max p
    * jobs that share a mold are processed one by one  -> mold load
    The first two terms are the optimum of the P2||Cmax relaxation used in the
    reference file ``reference_P2_relaxation_A.txt``; the mold term makes the
    bound much tighter when few molds are used.
    """
    if not instance.jobs:
        return 0
    total = sum(j.p for j in instance.jobs)
    return max(math.ceil(total / instance.num_machines),
               max(j.p for j in instance.jobs),
               max(mold_loads(instance).values()))
