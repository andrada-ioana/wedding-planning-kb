"""Benchmark HermiT (OWL 2 DL) vs Nemo (Datalog with NAF) on the wedding-planning KB.

Usage:
  python3 -I benchmark.py <wedding_planning.owl> <facts.rls> <rules.rls> <out_dir>

What is measured (5 runs each):
  * HermiT: load ontology + full classification/realisation via Owlready2 (includes JVM start-up).
  * Nemo:   parse facts + rules and evaluate the whole program (in-process, nemo-python).
  'cold' = each run in a fresh Python process; 'warm' = repeated runs in one process after a warm-up.
For the OWL side, CQs without a named class in the ontology are asked as defined query classes
(Q_CQ1, Q_CQ2, Q_CQ4, Q_CQ5, Q_CQ8) added to an in-memory copy only - the ontology file is not changed.
"""
import json, os, statistics, subprocess, sys, time

OWL, FACTS, RULES, OUT = (os.path.abspath(p) for p in sys.argv[1:5])
HERE = os.path.abspath(__file__)
NS = "http://www.semanticweb.org/vu/ontologies/2026/wedding-planning#"
RUNS = 5


# ---------------------------------------------------------------- one run of each engine
def run_owl():
    from owlready2 import World, sync_reasoner, Not, OneOf
    t0 = time.perf_counter()
    w = World()
    onto = w.get_ontology("file://" + OWL).load()
    n = onto.get_namespace(NS)
    with onto:  # query classes for CQs that have no named class in the TBox
        class Q_CQ1(n.Venue): equivalent_to = [n.Venue & n.hasSpace.some(n.CeremonySpace) & n.hasSpace.some(n.ReceptionHall)]
        class Q_CQ2(n.Venue): equivalent_to = [n.Venue & n.hasSpace.some(n.OutdoorSpace & n.hasBackupSpace.some(n.IndoorSpace))]
        class Q_CQ4(n.EntertainmentProvider): equivalent_to = [n.SelfEquippedProvider & n.playsGenre.some(OneOf([n.jazz]))]
        class Q_CQ5(n.WeddingPlan): equivalent_to = [n.WeddingPlan & Not(n.assignedService.some(n.Officiant))]
        class Q_CQ8(n.WeddingPlan): equivalent_to = [n.WeddingPlan & n.assignedService.min(2, n.SecurityStaff)]
        sync_reasoner(w, infer_property_values=True, debug=0)
    elapsed = time.perf_counter() - t0
    inst = lambda c: sorted(i.name for i in c.instances())
    answers = {
        "CQ1": inst(Q_CQ1), "CQ2": inst(Q_CQ2),
        "CQ3": inst(n.DietaryConflictPlan) + ["menus: " + "/".join(inst(n.VegetarianMenu))],
        "CQ4": inst(Q_CQ4), "CQ5": inst(Q_CQ5),
        "CQ6": inst(n.CapacityConflictPlan) + inst(n.AccessibilityConflictPlan) + inst(n.AlcoholConflictPlan),
        "CQ7": inst(n.KitchenConflictPlan), "CQ8": inst(Q_CQ8), "CQ9": inst(n.MusicConflictPlan),
        "CQ10": inst(n.VerifiedWeddingPlan),
        "conflicting": inst(n.ConflictingWeddingPlan), "complete": inst(n.CompleteWeddingPlan),
        "chain_theEchoBand": sorted(g.name for g in n.theEchoBand.playsGenre),
    }
    return elapsed, answers


def run_nemo():
    import nmo_python as nmo
    t0 = time.perf_counter()
    src = open(FACTS).read() + "\n" + open(RULES).read()
    eng = nmo.NemoEngine(nmo.load_string(src))
    eng.reason()
    elapsed = time.perf_counter() - t0
    def res(p, col=0):
        return sorted({str(r[col]).strip('<>"') for r in eng.result(p)})
    def rows(p):
        return sorted(" ".join(str(t).strip('<>"') for t in r) for r in eng.result(p))
    answers = {
        "CQ1": rows("suitable_venue"), "CQ2": rows("outdoor_backup"),
        "CQ3": res("dietary_conflict_plan") + ["menus: " + "/".join(res("vegetarian_menu"))],
        "CQ4": rows("matching_provider_cq4"), "CQ5": rows("missing_element_cq5"),
        "CQ6": res("capacity_conflict_plan") + res("accessibility_conflict_plan") + res("alcohol_conflict_plan"),
        "CQ7": res("kitchen_conflict_plan"), "CQ8": res("has_two_security_cq8"),
        "CQ9": res("music_conflict_plan"), "CQ10": res("verified_plan"),
        "conflicting": res("conflicting_plan"), "complete": res("complete_plan"),
    }
    return elapsed, answers


# ---------------------------------------------------------------- driver
if len(sys.argv) > 5:  # child process: one cold run
    t, a = {"owl": run_owl, "nemo": run_nemo}[sys.argv[5]]()
    print(json.dumps({"t": t, "a": a}))
    sys.exit()

def cold(engine):
    out = []
    for _ in range(RUNS):
        r = subprocess.run([sys.executable, "-I", HERE, OWL, FACTS, RULES, OUT, engine],
                           capture_output=True, text=True, check=True)
        out.append(json.loads(r.stdout.strip().splitlines()[-1]))
    return [o["t"] for o in out], out[0]["a"]

def warm(fn):
    fn()  # warm-up, not counted
    return [fn()[0] for _ in range(RUNS)]

res = {}
res["owl_cold"], owl_ans = cold("owl")
res["nemo_cold"], nemo_ans = cold("nemo")
res["owl_warm"] = warm(run_owl)
res["nemo_warm"] = warm(run_nemo)

os.makedirs(OUT, exist_ok=True)
ms = lambda xs: (statistics.mean(xs) * 1000, statistics.stdev(xs) * 1000)

with open(os.path.join(OUT, "benchmark_runs.csv"), "w") as f:
    f.write("engine,mode,run,seconds\n")
    for k, xs in res.items():
        eng, mode = k.split("_")
        for i, x in enumerate(xs, 1):
            f.write(f"{'HermiT' if eng == 'owl' else 'Nemo'},{mode},{i},{x:.4f}\n")

summary = {k: ms(v) for k, v in res.items()}
json.dump({"timings_ms": summary, "owl_answers": owl_ans, "nemo_answers": nemo_ans},
          open(os.path.join(OUT, "benchmark_results.json"), "w"), indent=2)
print(json.dumps(summary, indent=2))
for cq in owl_ans:
    print(f"{cq:18s} OWL={owl_ans[cq]}\n{'':18s} DL ={nemo_ans.get(cq)}")
