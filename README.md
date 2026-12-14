# Mold-Constrained Scheduling on Two Parallel Machines

**P2 | mold | C<sub>max</sub>** — heuristics, metaheuristics and an exact Branch & Bound
for scheduling jobs on two identical machines when jobs that share a mold can never run at
the same time.

> Master's research project, *Optimisation Combinatoire* module, ISIMM (Université de Monastir), 2025-2026.
> Subject by Dr. A. Ben Hmida Sakly (Département d'Informatique, Université de Monastir).
> The full illustrated report is [`docs/report/report.pdf`](docs/report/report.pdf).

| | |
|---|---|
| Benchmark | 2,100 instances A (N = 50…400 jobs, M = 2…20 molds, 6 classes of processing times) |
| Proved optimal | **2,100 / 2,100** instances (100 %) |
| Total time | **67 s** for the whole benchmark (10 CPU cores, 10 s B&B limit never reached) |
| Best heuristic | Simulated annealing reaches the optimum on **99.95 %** of the instances |
| Extension | Instances B (mold unavailability after each use) supported, sample set included |

---

## 1. The problem

A factory has **two identical machines** (for example two injection presses) and a list of
**n jobs**. Job *j* takes *p<sub>j</sub>* time units and needs a specific **mold** *m<sub>j</sub>*.
Each mold exists **in a single copy**, so:

* a machine processes one job at a time, without interruption;
* two jobs that use the same mold can never overlap in time, even on different machines;
* (instances B) after each use, mold *k* is unavailable for *d<sub>k</sub>* time units (cooling, cleaning).

**Goal:** minimise the makespan C<sub>max</sub>, the time at which the last job finishes.
The problem is NP-hard (it contains P2||C<sub>max</sub>, i.e. PARTITION).

### Lower bound
```
LB = max( ceil(Σ p_j / 2),          the two machines share the work
          max p_j,                  a job cannot be split
          max_k  load(mold k) )     jobs of one mold run one after the other
                                    (+ d_k between two uses for instances B)
```
Whenever a method finds a schedule with C<sub>max</sub> = LB, that schedule is **proved optimal**.

---

## 2. Architecture

```mermaid
flowchart LR
    F[/"📄 instance file<br/>(A or B format)"/] --> P(["🔍 parser<br/>instance.py"])
    G[/"🎲 random generator<br/>generator.py"/] --> P
    P --> LB{{"📏 lower bound<br/>bounds.py"}}
    LB --> H(["⚡ greedy heuristics<br/>LPT · Dispatch · GRASP"])
    H --> SA(["🔥 simulated annealing<br/>metaheuristics.py"])
    SA --> BB{"🌳 Branch & Bound<br/>branch_bound.py"}
    LB -. "stop early when UB = LB" .-> BB
    BB --> S[("🗓️ schedule<br/>schedule.py")]
    S --> O1[/"📊 CSV + figures"/]
    S --> O2[/"📈 Gantt chart"/]
```

| Module | Role |
|---|---|
| `moldsched/instance.py` | `Job` / `Instance` data classes, parser for files A and B |
| `moldsched/schedule.py` | `Schedule`: decoder (machine sequences → start times), serial generation, independent feasibility checker |
| `moldsched/bounds.py` | lower bound (work, longest job, mold load + unavailability) |
| `moldsched/heuristics.py` | LPT list scheduling, mold-aware dispatching rule, GRASP randomised greedy |
| `moldsched/metaheuristics.py` | simulated annealing and swap local search on job priority lists |
| `moldsched/branch_bound.py` | exact depth-first Branch & Bound with symmetry breaking and mold bounds |
| `moldsched/solver.py` | the full pipeline used by the CLI and the experiments |
| `moldsched/generator.py` | random instances following the benchmark classes (with optional unavailability) |
| `moldsched/visualization.py` | Gantt chart, one colour per mold |
| `scripts/run_experiments.py` | parallel benchmark runner → CSV |
| `scripts/analyze_results.py` | figures + `results/summary.md` |
| `tests/` | pytest suite (B&B checked against brute force, feasibility, parser) |

### The methods

1. **LPT** — sort jobs by decreasing duration, put each one where it can start earliest.
2. **Mold dispatching rule** — at each step choose, among the jobs that can start the earliest,
   the one whose mold still has the most work left. It keeps the bottleneck mold busy all the time.
3. **GRASP** — the dispatching rule with a random choice in the best 30 % of the candidates, 20 restarts.
4. **Simulated annealing** — a solution is a priority list of the jobs, decoded by list scheduling
   (always feasible); moves are swap or re-insertion; geometric cooling; stops at the lower bound.
5. **Branch & Bound (exact)** — builds schedules job by job in non-decreasing start time order.
   Every left-justified schedule (and therefore an optimal one) is generated exactly once.
   Pruning uses the machine-load bound and, for every mold, *ready time + remaining work*.
   Identical jobs are branched once and the first job is fixed on machine 1.
   Its exactness is checked in the tests against full enumeration on 40 small instances.

---

## 3. Installation

Python ≥ 3.9. The solver itself uses only the standard library; the extra packages are for
figures, analysis and tests.

```bash
git clone <this repository>
cd mold-scheduling
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## 4. Usage

```bash
# solve one instance of the benchmark and draw its Gantt chart
python -m moldsched data/instances_A.txt --index 61 --gantt gantt.png

# solve the first 20 instances (B&B limited to 5 s each)
python -m moldsched data/instances_A.txt --first 20 -t 5

# instances B (mold unavailability) and random instances
python -m moldsched data/instances_B_sample.txt --index 9 --gantt gantt_B.png
python -m moldsched --random 40 5 3 --cooldown 4

# full benchmark (parallel), then figures and summary tables
python scripts/run_experiments.py data/instances_A.txt -o results/results_A.csv -t 10 \
       --reference data/reference_P2_relaxation_A.txt
python scripts/analyze_results.py results/results_A.csv -o results

# tests
python -m pytest -q
```

Example output:
```
instance              LB       LPT  Dispatch     GRASP        SA       BnB   status
N50_M2_C1_I1         145       147       145       145       145       145   optimal
N50_M2_C1_I6         137       141       137       137       137       137   optimal
```

---

## 5. Results (instances A, 2,100 instances)

| Method | Reaches the optimum | Mean gap to LB | Mean time (N = 400) |
|---|---:|---:|---:|
| LPT | 19.5 % | 1.34 % | 0.002 s |
| Mold dispatching rule | 79.4 % | 0.045 % | 0.26 s |
| GRASP | 97.9 % | 0.001 % | 0.58 s |
| Simulated annealing | 99.95 % | ≈ 0 % | 0.04 s |
| Branch & Bound | **100 % (proved)** | 0 % | < 0.01 s |

* Every instance is solved to proven optimality. On instances A the lower bound is almost always
  reached by a heuristic, so B&B only had to search on one instance (444 nodes).
* About the file `data/reference_P2_relaxation_A.txt` (given with the assignment as
  `res_B&B2_instancesA.txt`): all its values equal ⌈Σp/2⌉, the optimum **without** molds.
  It is a valid lower bound, not the mold optimum. For M ≥ 5 our optimum equals it on every instance.
  For M = 2 the mold load is larger on 416 / 420 instances, so the reference value cannot be reached.
* On the harder instances B sample (mold unavailability), B&B does real work: one 30-job instance
  needs 38,000 nodes to prove optimality, and one 60-job instance is left with a 1.8 % gap after 30 s.

Figures are in [`results/figures/`](results/figures/), tables in [`results/summary.md`](results/summary.md).

### What changed compared with the first version
The first version (kept outside the repository) had a Branch & Bound that only tried one fixed job
order and ignored the mold bound. It could not prove optimality (41 % proved on the 929 instances it
had time to run, in more than an hour of B&B time). The simulated annealing always moved jobs from machine 1, and the instance metadata (molds, class)
was not stored. All of this is fixed, tested and documented here.

---

## 6. Industry impact

Mold constraints appear wherever an expensive tool is shared between machines:

* **Plastic injection and die casting** — a mold costs tens of thousands of euros, so a plant owns
  one copy and two presses compete for it. A shorter makespan means more parts per shift with the
  same equipment.
* **Tyre and rubber vulcanisation, glass and metal forming** — the same shared-tool structure, with
  cooling or cleaning time after each use (the *unavailability intervals* of instances B).
* **Semiconductor fabrication** — photolithography masks (reticles) are shared between steppers;
  two machines cannot use the same reticle at the same time.
* **Hospitals and labs** — shared surgical kits or instruments that need sterilisation between uses.

Practical value of this tool:

* **Fast and near-optimal:** the dispatching rule and SA give optimal plans in a fraction of a
  second, fast enough for re-planning during a shift when a job is added or a machine stops.
* **Certified quality:** the lower bound tells the planner how far a plan can be from the best
  possible one; on the benchmark the certificate is "optimal" for every instance.
* **Readable output:** a Gantt chart per machine coloured by mold, ready for the shop floor.

---

## 7. Repository layout

```
mold-scheduling/
├── moldsched/            # the Python package (solver)
├── scripts/              # experiments and analysis
├── tests/                # pytest suite
├── data/
│   ├── instances_A.txt                  # 2,100 benchmark instances A
│   ├── instances_B_sample.txt           # 18 generated instances with mold unavailability
│   └── reference_P2_relaxation_A.txt    # reference values given with the assignment
├── results/              # results CSV, summary.md, figures/
└── docs/
    └── report/           # report.pdf and its HTML source
```

## 8. References

1. A. Ben Hmida, M. Jemmali, "Near-Optimal Solutions for Mold Constraints on Two Parallel Machines",
   *Studies in Informatics and Control*, 31(1), 71-78, 2022.
2. T. Chung et al., "Minimizing the makespan on two identical parallel machines with mold constraints",
   *Computers & Operations Research*, 105, 141-155, 2019.
3. L. C. R. Soares et al., "Application of a hybrid evolutionary algorithm to resource-constrained
   parallel machine scheduling with setup times", *Computers & Operations Research*, 139, 2022.

## Author

Saif Eddin — Master's student, ISIMM.

## License

Released under the [MIT License](LICENSE). The benchmark instances come from the course material.
