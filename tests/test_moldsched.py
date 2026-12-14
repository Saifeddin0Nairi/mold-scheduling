import itertools
import os

import pytest

from moldsched import (Instance, Schedule, branch_and_bound, greedy_lpt, greedy_mold_dispatch,
                       local_search, lower_bound, randomized_greedy, simulated_annealing, solve)
from moldsched.generator import random_instance, write_instances

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "instances_A.txt")


def brute_force(inst):
    """Optimum by full enumeration of job orders x machine choices (tiny n only)."""
    best = None
    for perm in itertools.permutations(inst.jobs):
        for machines in itertools.product(range(2), repeat=len(perm)):
            s = Schedule.from_sequence(inst, list(zip(perm, machines)))
            if best is None or s.makespan < best:
                best = s.makespan
    return best


def tiny_instances():
    for seed in range(40):
        n = 3 + seed % 4                     # 3..6 jobs
        yield random_instance(n, 1 + seed % 3, cls=1 + seed % 6, seed=seed,
                              cooldown_max=(seed % 2) * 4)


@pytest.mark.parametrize("inst", list(tiny_instances()), ids=lambda i: i.name)
def test_branch_and_bound_is_exact(inst):
    opt = brute_force(inst)
    sched, val, optimal = branch_and_bound(inst, time_limit=None)
    assert optimal and val == opt and sched.makespan == opt and sched.is_feasible()
    assert lower_bound(inst) <= opt


@pytest.mark.parametrize("seed", range(10))
def test_heuristics_feasible_and_above_bound(seed):
    inst = random_instance(40, 1 + seed % 5, cls=1 + seed % 6, seed=seed, cooldown_max=(seed % 2) * 5)
    lb = lower_bound(inst)
    g = greedy_lpt(inst)
    for s in [g, greedy_mold_dispatch(inst), randomized_greedy(inst, seed=1),
              simulated_annealing(inst, g, max_iter=300, seed=1), local_search(inst, g, max_rounds=2)]:
        assert s.is_feasible() and s.makespan >= lb


def test_decoder_respects_molds():
    inst = random_instance(10, 2, seed=3, cooldown_max=3)
    half = len(inst.jobs) // 2
    s = Schedule(inst, [inst.jobs[:half], inst.jobs[half:]])
    assert s.is_feasible()


def test_parse_benchmark_file():
    insts = Instance.parse(DATA)
    assert len(insts) == 2100
    first = insts[0]
    assert (first.n, first.num_molds, first.cls, first.index) == (50, 2, 1, 1)
    assert {i.n for i in insts} == {50, 100, 150, 200, 250, 300, 400}


def test_parse_roundtrip_with_cooldowns(tmp_path):
    insts = [random_instance(12, 4, cls=2, index=k, cooldown_max=6, seed=k) for k in range(3)]
    path = tmp_path / "b.txt"
    write_instances(insts, str(path))
    back = Instance.parse(str(path))
    assert [(j.p, j.mold) for j in back[2].jobs] == [(j.p, j.mold) for j in insts[2].jobs]
    assert back[1].cooldowns == insts[1].cooldowns


def test_solver_pipeline_on_first_instance():
    r = solve(Instance.parse(DATA)[0], time_limit=2)
    assert r["Optimal"] and r["BnB"] == r["LB"] and r["schedule"].is_feasible()
