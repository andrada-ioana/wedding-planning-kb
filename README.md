# Wedding Planning Knowledge Base

A knowledge-based system that checks wedding plans for completeness and conflicts. It does this twice, in two formalisms, so the two can be compared:

1. **OWL 2 DL** (open-world reasoning with HermiT)
2. **Datalog with negation as failure** (closed-world reasoning with Nemo)

Both versions contain the same 76 individuals and 7 test plans, and answer the same 10 competency questions (CQ1–CQ10).

## Repository layout

| Path | What it is |
|---|---|
| `wedding_planning.owl` | OWL 2 DL ontology: TBox (classes, properties, defined conflict classes) and ABox (76 individuals). Open it in Protégé desktop. |
| `datalog/facts.rls` | Datalog facts (EDB): the same 76 individuals as the ontology, with identical names, one block per individual. |
| `datalog/rules.rls` | Datalog rules (IDB) for CQ1–CQ10, including the conflict predicates and `verified_plan`. |
| `benchmarks/benchmark_results.md` | Answers of both systems per CQ and the 5-run runtime comparison. |
| `benchmarks/benchmark_runs.csv` | Raw timing data. |
| `benchmarks/benchmark.py` | Script that reproduces the benchmark. |

## Test plans

| Plan | Expected result |
|---|---|
| planAnnaBen | Complete and verified (large wedding, 2 guards, no conflicts) |
| planCarlaDan | Accessibility conflict (wheelchair needed, castle has no access) |
| planEvaFaisal | Alcohol conflict (alcohol-free couple, venue allows alcohol) |
| planGinaHugo | Capacity conflict (large wedding in a small barn) |
| planIrisJay | Dietary conflict (gluten-free guest, bread on the menu) |
| planKimLeo | Kitchen conflict (on-site caterer, beach club has no kitchen) |
| planMiaNoah | Music conflict (band + evening reception, castle bans late music) |

## How to run

**OWL:** open `wedding_planning.owl` in Protégé desktop and choose Reasoner → HermiT → Start reasoner. In the DL Query tab, query a class with a leading colon, e.g. `:VerifiedWeddingPlan` or `:ConflictingWeddingPlan`, and tick *Instances*.

**Datalog:** open https://tools.iccl.inf.tu-dresden.de/nemo, paste `datalog/facts.rls` followed by `datalog/rules.rls` into the editor and press ▶. The results are listed per predicate, e.g. `verified_plan`, `conflicting_plan`, `missing_element_cq5`.

**Benchmark:** with Python 3, Java and the packages `owlready2` and `nemo-python` installed, run

```
python benchmarks/benchmark.py wedding_planning.owl datalog/facts.rls datalog/rules.rls benchmarks/
```

## Conventions

* Datalog predicates use snake_case versions of the OWL names (`selectedVenue` → `selected_venue`, `OnSiteKitchen` → `on_site_kitchen`). Individuals keep their exact OWL names (`planAnnaBen`, `grandHallVenue`).
* `facts.rls` also lists each individual's named superclasses (e.g. `mainHall` is both `reception_hall` and `indoor_space`), so the rules need no subclass rules.
