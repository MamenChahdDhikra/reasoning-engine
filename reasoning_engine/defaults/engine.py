"""Default logic (Reiter): theories <W, D>, extensions via backtracking.

Ported and cleaned from the original ``tp4_default_logic.py`` TP file.
Formula AST is shared with reasoning_engine.formulas
(atom/not/and/or/imp tuples).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..formulas import all_atoms, atom as _atom, formula_to_str, neg as _neg, IMP as _imp
from .. import formulas as F


# ----------------------------------------------------------------------
#  Constructors mirroring the original TP helpers
# ----------------------------------------------------------------------

def atom(name: str) -> tuple:
    return _atom(name)


def neg(f: tuple) -> tuple:
    return _neg(f)


def AND(f: tuple, g: tuple) -> tuple:
    return F.AND(f, g)


def OR(f: tuple, g: tuple) -> tuple:
    return F.OR(f, g)


def imp(f: tuple, g: tuple) -> tuple:
    return _imp(f, g)


def literals_in_formula(f: tuple) -> set[str]:
    return all_atoms(f)


# ----------------------------------------------------------------------
#  Theory structures
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class Default:
    """Default rule:  prereq : justification / conclusion.

    prereq=None means the rule has no prerequisite (always 'true').
    """

    name: str
    prereq: Optional[tuple]
    justification: tuple[tuple, ...]
    conclusion: tuple

    def signature(self) -> str:
        pre = formula_to_str(self.prereq) if self.prereq else "T"
        just = " & ".join(formula_to_str(j) for j in self.justification)
        return (f"{self.name}: {pre} : {just} / "
                f"{formula_to_str(self.conclusion)}")


@dataclass
class DefaultTheory:
    """A default theory Delta = <W, D>."""

    name: str
    W: tuple[tuple, ...]
    D: tuple[Default, ...]
    description: str = ""


# ----------------------------------------------------------------------
#  Knowledge base used during extension computation
# ----------------------------------------------------------------------

class ExtensionKB:
    """Set of literals plus implications closed by unit propagation."""

    def __init__(self, atoms: set[str]):
        self.atoms = atoms
        self.positive: set[str] = set()
        self.negative: set[str] = set()
        self.implications: list[tuple[tuple, tuple]] = []

    def copy(self) -> "ExtensionKB":
        kb = ExtensionKB(self.atoms)
        kb.positive = set(self.positive)
        kb.negative = set(self.negative)
        kb.implications = list(self.implications)
        return kb

    def set_literal(self, name: str, value: bool) -> bool:
        if value:
            if name in self.negative:
                return False
            self.positive.add(name)
        else:
            if name in self.positive:
                return False
            self.negative.add(name)
        return True

    def has_atom(self, name: str) -> Optional[bool]:
        if name in self.positive:
            return True
        if name in self.negative:
            return False
        return None

    def add_formula(self, f: tuple) -> bool:
        op = f[0]
        if op == "atom":
            return self.set_literal(f[1], True)
        if op == "not":
            inner = f[1]
            if inner[0] != "atom":
                # non-literal negation: keep as implication to false
                self.implications.append((f, ("false",)))
                return True
            return self.set_literal(inner[1], False)
        if op == "imp":
            self.implications.append((f[1], f[2]))
            return True
        if op == "and":
            return self.add_formula(f[1]) and self.add_formula(f[2])
        if op == "or":
            ok1 = self.add_formula(f[1])
            ok2 = self.add_formula(f[2])
            return ok1 or ok2
        if op == "true":
            return True
        if op == "false":
            return False
        return True

    def eval_formula(self, f: tuple) -> Optional[bool]:
        op = f[0]
        if op == "atom":
            return self.has_atom(f[1])
        if op == "true":
            return True
        if op == "false":
            return False
        if op == "not":
            v = self.eval_formula(f[1])
            return None if v is None else not v
        if op == "and":
            v1, v2 = self.eval_formula(f[1]), self.eval_formula(f[2])
            if v1 is False or v2 is False:
                return False
            if v1 is True and v2 is True:
                return True
            return None
        if op == "or":
            v1, v2 = self.eval_formula(f[1]), self.eval_formula(f[2])
            if v1 is True or v2 is True:
                return True
            if v1 is False and v2 is False:
                return False
            return None
        if op == "imp":
            v1, v2 = self.eval_formula(f[1]), self.eval_formula(f[2])
            if v1 is False:
                return True
            if v1 is True and v2 is False:
                return False
            if v1 is True and v2 is True:
                return True
            return None
        return None

    def close(self) -> bool:
        changed = True
        while changed:
            changed = False
            for ant, cons in self.implications:
                va = self.eval_formula(ant)
                if va is True:
                    vc = self.eval_formula(cons)
                    if vc is False:
                        return False
                    if vc is None:
                        if cons[0] == "atom":
                            if not self.set_literal(cons[1], True):
                                return False
                            changed = True
                        elif cons[0] == "not" and cons[1][0] == "atom":
                            if not self.set_literal(cons[1][1], False):
                                return False
                            changed = True
        return True

    def is_consistent(self) -> bool:
        return self.copy().close()

    def literals(self) -> frozenset[str]:
        out = set()
        for a in self.positive:
            out.add(a)
        for a in self.negative:
            out.add(f"~{a}")
        return frozenset(out)

    def __eq__(self, other):
        return isinstance(other, ExtensionKB) and self.literals() == other.literals()

    def __hash__(self):
        return hash(self.literals())


def kb_from_theory(W, atoms: set[str]) -> ExtensionKB:
    kb = ExtensionKB(atoms)
    for f in W:
        if not kb.add_formula(f):
            break
    kb.close()
    return kb


def default_applicable(d: Default, kb: ExtensionKB) -> bool:
    if d.prereq is not None:
        if kb.eval_formula(d.prereq) is not True:
            return False
    for j in d.justification:
        if kb.eval_formula(j) is False:
            return False
    test = kb.copy()
    for j in d.justification:
        if not test.add_formula(j):
            return False
    if not test.add_formula(d.conclusion):
        return False
    return test.close()


def apply_default(d: Default, kb: ExtensionKB) -> Optional[ExtensionKB]:
    if not default_applicable(d, kb):
        return None
    new_kb = kb.copy()
    for j in d.justification:
        new_kb.add_formula(j)
    if not new_kb.add_formula(d.conclusion):
        return None
    if not new_kb.close():
        return None
    return new_kb


def kb_entails(kb: ExtensionKB, f: tuple) -> bool:
    v = kb.eval_formula(f)
    if v is True:
        return True
    if v is False:
        return False
    test = kb.copy()
    if f[0] == "atom":
        test.set_literal(f[1], False)
    elif f[0] == "not" and f[1][0] == "atom":
        test.set_literal(f[1][1], True)
    else:
        return False
    return not test.close()


# ----------------------------------------------------------------------
#  Extension computation (Reiter / Lukaszewicz-style backtracking)
# ----------------------------------------------------------------------

def theory_atoms(theory: DefaultTheory) -> set[str]:
    atoms: set[str] = set()
    for f in theory.W:
        atoms |= literals_in_formula(f)
    for d in theory.D:
        for part in (d.prereq, d.conclusion, *d.justification):
            if part:
                atoms |= literals_in_formula(part)
    return atoms


def compute_extension_raw(theory: DefaultTheory, atoms: set[str],
                          applied: tuple[int, ...] = ()) -> Optional[ExtensionKB]:
    kb = kb_from_theory(theory.W, atoms)
    for idx in applied:
        nkb = apply_default(theory.D[idx], kb)
        if nkb is None:
            return None
        kb = nkb
    return kb if kb.is_consistent() else None


def is_maximal_extension(theory: DefaultTheory, kb: ExtensionKB,
                         applied: tuple[int, ...]) -> bool:
    applied_set = set(applied)
    for i, d in enumerate(theory.D):
        if i in applied_set:
            continue
        if default_applicable(d, kb):
            return False
    return True


def find_all_extensions(theory: DefaultTheory) -> list[tuple[ExtensionKB, tuple[int, ...]]]:
    """Backtracking search for all maximal (grounded) extensions."""
    atoms = theory_atoms(theory)
    n = len(theory.D)
    extensions: dict[frozenset, tuple[int, ...]] = {}

    def backtrack(applied: tuple[int, ...]):
        kb = compute_extension_raw(theory, atoms, applied)
        if kb is None:
            return
        lit = kb.literals()
        applied_set = set(applied)
        applicable = [
            i for i in range(n)
            if i not in applied_set and default_applicable(theory.D[i], kb)
        ]
        if not applicable:
            if is_maximal_extension(theory, kb, applied):
                extensions.setdefault(lit, applied)
            return
        for i in applicable:
            backtrack(applied + (i,))

    backtrack(())
    # rebuild KBs from literal sets for a clean API
    result = []
    for lit, ext in extensions.items():
        kb = ExtensionKB(atoms)
        for key in lit:
            name, pos = (key[1:], False) if key.startswith("~") else (key, True)
            kb.set_literal(name, pos)
        kb.close()
        result.append((kb, ext))
    return result


def extensions_to_dict(theory: DefaultTheory,
                       exts=None) -> dict:
    """Serialize extensions to a JSON-friendly dict."""
    if exts is None:
        exts = find_all_extensions(theory)
    out = []
    for i, (kb, applied) in enumerate(exts, 1):
        out.append({
            "id": i,
            "applied": [theory.D[j].name for j in applied],
            "positive": sorted(kb.positive),
            "negative": sorted(f"~{x}" for x in kb.negative),
        })
    return {
        "theory": theory.name,
        "description": theory.description,
        "W": [formula_to_str(f) for f in theory.W],
        "defaults": [d.signature() for d in theory.D],
        "extensions": out,
    }
