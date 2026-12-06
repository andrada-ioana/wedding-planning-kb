# Benchmark results: OWL 2 DL (HermiT) vs Datalog with NAF (Nemo)

Knowledge base: `wedding_planning.owl` (76 individuals, 7 test plans) and `datalog/facts.rls` + `datalog/rules.rls` (same 76 individuals, 166 facts).

## 1. Answers per competency question

| CQ | Question (short) | OWL 2 DL / HermiT | Datalog / Nemo | Same? |
|---|---|---|---|---|
| CQ1 | Suitable venue (capacity + ceremony space + reception hall) | grandHallVenue *(venue only; per-wedding capacity matching cannot be expressed as one class query)* | grandHallVenue for all 7 weddings *(wedding–venue pairs)* | Partly |
| CQ2 | Outdoor space with indoor backup | grandHallVenue | grandHallVenue: gardenLawn → mainHall | Yes (Datalog also names the spaces) |
| CQ3 | Dietary conflict / safe menus | planIrisJay; gardenMenu is Vegetarian, GlutenFree, NutFree | planIrisJay; gardenMenu is vegetarian, gluten-free, nut-free | Yes |
| CQ4 | Self-equipped DJ/band playing the couple's preferred genre | djMax *(query has to name the couple's genre, jazz: one couple at a time)* | (planAnnaBen, djMax) *(joined across all plans in one rule)* | Yes |
| CQ5 | Missing mandatory elements | **no answers** (open world: "no officiant asserted" ≠ "no officiant") | 19 missing elements across 6 plans, e.g. planGinaHugo: caterer, officiant, photographer, parking_facility, two_security_staff | **No** (OWL cannot answer) |
| CQ6 | Capacity / accessibility / alcohol conflicts | planGinaHugo / planCarlaDan / planEvaFaisal | planGinaHugo / planCarlaDan / planEvaFaisal | Yes |
| CQ7 | On-site caterer at venue without kitchen | planKimLeo | planKimLeo | Yes |
| CQ8 | ≥ 2 distinct security staff | planAnnaBen *(needs DifferentIndividuals guard1 ≠ guard2)* | planAnnaBen *(UNA built in, `?Staff1 != ?Staff2`)* | Yes |
| CQ9 | DJ/band + evening reception at venue banning late music | planMiaNoah | planMiaNoah | Yes |
| CQ10 | Verified plan (complete and no conflict) | planAnnaBen | planAnnaBen | Yes |

Both systems also agree on the derived sets: **complete** = {planAnnaBen}, **conflicting** = {planCarlaDan, planEvaFaisal, planGinaHugo, planIrisJay, planKimLeo, planMiaNoah}.

**Property chain check (OWL):** `playsGenre ∘ subGenreOf → playsGenre` infers `theEchoBand playsGenre rock` from the asserted `theEchoBand playsGenre indieRock` (DL query `:playsGenre value :rock` returns theEchoBand). Datalog gets the same result from Andrada's recursive rule for CQ4.

**What OWL needed that Datalog did not:** closure axioms on dishes, menus and venue policies (`only {…}`), a negative type assertion on hilltopCastleVenue (no wheelchair access), `hasHardRequirement only owl:Nothing` on coupleAnnaBen, and `DifferentIndividuals(guard1, guard2)`. The Datalog program uses none of these; negation as failure and the unique name assumption cover them.

## 2. Runtime (5 runs, whole knowledge base)

| Engine | Mode | Mean (ms) | Std. dev. (ms) | Runs (s) |
|---|---|---|---|---|
| HermiT (OWL 2 DL) | cold | 810.2 | 155.7 | 1.082, 0.710, 0.727, 0.731, 0.802 |
| HermiT (OWL 2 DL) | warm | 715.9 | 69.0 | 0.713, 0.827, 0.694, 0.637, 0.709 |
| Nemo (Datalog + NAF) | cold | 65.0 | 7.9 | 0.059, 0.078, 0.067, 0.061, 0.060 |
| Nemo (Datalog + NAF) | warm | 50.1 | 0.4 | 0.050, 0.050, 0.051, 0.050, 0.050 |

Nemo answers all 10 CQs in one evaluation about **12× faster** than HermiT classifies and realises the ontology (cold), and about 14× faster warm.

**How it was measured:** HermiT = load ontology + full classification and realisation through Owlready2, which answers all CQ classes at once. Nemo = parse facts + rules and evaluate the whole program. *Cold* = each run in a fresh process. *Warm* = repeated runs in one process after one uncounted warm-up run.

**Caveat for the report:** Owlready2 starts a new Java VM for every HermiT call, so a large share of HermiT's time is JVM start-up and serialisation rather than reasoning itself. This is also why its warm runs are barely faster. Nemo runs in-process (Rust). The numbers compare the two end-to-end toolchains on this small KB, not pure reasoning-algorithm speed.

**Setup:** 2 vCPU Intel Xeon @ 2.30 GHz, Linux, OpenJDK 21.0.13, Owlready2 0.51 (bundled HermiT), nemo-python 0.10.1 (same Nemo version as the web app, v0.10.1). Raw numbers are in `benchmark_runs.csv`; to reproduce, run `benchmark.py`.
