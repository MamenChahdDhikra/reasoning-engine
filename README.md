# Reasoning Engine — Moteur de Raisonnement Unifié

[![CI](https://github.com/MamenChahdDhikra/reasoning-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/MamenChahdDhikra/reasoning-engine/actions/workflows/ci.yml)

Moteur de raisonnement multi-paradigmes en **Python pur** (aucune dépendance
externe), developed from the original TP exercises of the course
*Représentation et Raisonnement* (USTHB, Master 1 SII, 2025/2026).

It unifies six reasoning paradigms behind one clean API and one CLI:

| Module | Paradigm | Replaces (original TP file) |
|--------|----------|------------------------------|
| `prop` | Logique propositionnelle — CNF (DIMACS), solveur **DPLL** (unit propagation, pure literals), raisonnement par réfutation | `TP1_SATReasoner.java`, `ubcsat.exe`, `*.cnf` |
| `fol`  | Logique des prédicats — parseur (syntaxe Tweety), clausification (NNF → prénexe → Skolem → CNF), **forward chaining** sur domaine fini | `TP1_MedicalFOL.java` (TweetyProject) |
| `modal`| Logique modale **K** — modèles de Kripke `<W,R,V>`, évaluation `[]`/`<>`, propriétés de cadres | `model_modal_graph.py` |
| `defaults` | Logique des défauts — théories `<W,D>`, calcul des **extensions** (Reiter) par backtracking | `tp4_default_logic.py` |
| `semnet`| Réseaux sémantiques — propagation de marqueurs, héritage de propriétés, inhibition des exceptions, saturation | `reseau_semantique_medical.py` |
| `dl`   | Logiques de description — **ALC + restrictions de nombre** (≥n, ≤n), raisonnement par forward chaining sur ABox fini | `Logiques_Description.py` (owlready2/HermiT) |

The original TP files are kept at the repository root for reference.

---

## Installation

```bash
pip install -r requirements.txt   # no runtime dependencies (stdlib only)
```

## Quick start — run all demos

```bash
python -m reasoning_engine demo
```

## CLI

```bash
# SAT — solve a DIMACS CNF file
python -m reasoning_engine sat cephalopodes.cnf

# FOL — query the medical knowledge base
python -m reasoning_engine fol "aGrippe(alice)"
python -m reasoning_engine fol "forall X: (aGrippe(X) => estMalade(X))" --closed-world

# Modal — evaluate a formula on the IoT warehouse model
python -m reasoning_engine modal "<>f && <>m"
python -m reasoning_engine modal "[] (f -> m)"

# Default logic — compute all extensions of the robot fleet theory
python -m reasoning_engine defaults

# Semantic network — queries on the medical network
python -m reasoning_engine semnet report COVID-19
python -m reasoning_engine semnet types COVID-19
python -m reasoning_engine semnet treats meningite_bacterienne
python -m reasoning_engine semnet treated-by antibiotique
python -m reasoning_engine semnet propagate maladie_vectorielle is-a backward

# Description logic — queries on the restaurant ontology
python -m reasoning_engine dl instances RESTAURANT_ETOILE
python -m reasoning_engine dl types le-jules-verne
python -m reasoning_engine dl instance-of le-jules-verne RESTAURANT_GASTRONOMIQUE
python -m reasoning_engine dl subsumes RESTAURANT_ETOILE RESTAURANT_GASTRONOMIQUE
python -m reasoning_engine dl fillers le-jules-verne propose
python -m reasoning_engine dl summary
```

## Library usage

```python
from reasoning_engine import demos
from reasoning_engine.engine import ReasoningEngine

# --- SAT: reasoning by refutation (KB |= phi  iff  KB & ~phi UNSAT) ---
kb = demos.cephalopod_kb()
assert kb.entails_literal("v1")            # cephalopode -> mollusque
assert not kb.entails_literal("v5")        # vertebre NOT entailed
assert kb.entails_literal("v5", positive=False)

# --- FOL: forward chaining over the finite domain {alice, bob, sara} ---
fol = demos.medical_fol_kb()
assert fol.query(ReasoningEngine.fol_parse("aGrippe(alice)")) is True
assert fol.query(ReasoningEngine.fol_parse("estMalade(sara)")) is True
# open-world: unknown stays unknown unless --closed-world
assert fol.query(ReasoningEngine.fol_parse("aGrippe(bob)")) is None

# --- Modal: Kripke model of the IoT warehouse ---
m = demos.iot_modal_model()
assert m.frame_properties()["serial"] is True
assert m.evaluate(ReasoningEngine.modal_parse("<>f && <>m"), "w1") is True
# <>f & <>m does NOT imply <>(f & m) — exercise 5 of the TD
assert m.evaluate(ReasoningEngine.modal_parse("<>(f && m)"), "w1") is False

# --- Default logic: non-monotonic reasoning ---
theory = demos.robot_fleet_theory()
exts = ReasoningEngine.default_extensions(theory)
assert len(exts) == 8                      # multiple extensions!

# --- Semantic network ---
net = ReasoningEngine.semnet()
qa = ReasoningEngine.semnet_qa(net)
assert "antibiotique" in qa.treatments_for("meningite_bacterienne")
assert "bacterie_BMR" not in qa.diseases_treated_by("antibiotique")  # exception

# --- Description logic ---
dlr = ReasoningEngine.dl_kb()
assert dlr.concept_instances("RESTAURANT_ETOILE") == ["le-jules-verne"]
assert dlr.instance_of("le-jules-verne", "RESTAURANT_GASTRONOMIQUE")  # inferred
assert dlr.subsumes("RESTAURANT_ETOILE", "RESTAURANT_GASTRONOMIQUE")
assert dlr.inconsistencies == []
```

## Tests

```bash
python -m unittest discover -s tests -v
```

31 tests covering every module.

## Architecture

```
reasoning_engine/
├── formulas.py          shared formula AST (atom/not/and/or/imp/box/dia)
├── prop/                cnf.py (DIMACS + Tseitin), solver.py (DPLL + entailment)
├── fol/                 fol.py (parser, NNF/prenex/skolem/clausify, forward chaining)
├── modal/               logic.py (KripkeModel), parser.py
├── defaults/            engine.py (DefaultTheory, extensions, <W,D>)
├── semnet/              network.py (Node, SemanticNetwork, NetworkQA)
│                        medical.py (infectious-diseases KB)
├── dl/                  expr.py (concept expressions), reasoner.py (DLR)
│                        restaurant.py (restaurant ontology)
├── demos.py             built-in knowledge bases reproducing the TP examples
├── engine.py            ReasoningEngine facade
└── cli.py               argparse CLI
```

## Design notes & limitations

* **prop** — complete for propositional logic (DPLL is sound & complete).
* **fol** — function-free FOL over a *finite* domain (the constants of the
  KB). Forward chaining derives positive ground atoms; existential
  quantifiers are Skolemized. Queries return `True` / `False` / `None`
  (unknown); `closed_world=True` applies negation-as-failure.
* **modal** — modal logic **K** on a finite Kripke model; frame properties
  (serial, reflexive, symmetric, transitive, euclidean) are checked
  directly on `R`.
* **defaults** — computes all *grounded* extensions by backtracking;
  demonstrates non-monotonicity (adding facts can shrink extensions).
* **semnet** — marker propagation, BFS property inheritance with
  exception inhibition, network saturation.
* **dl** — ALC + number restrictions evaluated over the finite ABox by
  monotone fixpoint iteration; `subsumes` is decided by extension
  inclusion. GCIs `C ⊑ expr` are checked as constraints; complex
  right-hand sides are validated and reported in `inconsistencies`.
