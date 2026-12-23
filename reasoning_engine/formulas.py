"""Shared propositional/modal formula AST used across engines.

Formula representation (tuples, JSON-serializable):

    ("atom", name)              propositional atom
    ("not",  sub)               negation
    ("and",  left, right)       conjunction
    ("or",   left, right)       disjunction
    ("imp",  left, right)       implication
    ("iff",  left, right)       equivalence          (prop / DL helpers)
    ("box",  sub)               necessity  [] phi    (modal only)
    ("dia",  sub)               possibility <> phi   (modal only)
    ("true",) / ("false",)      constants
"""

from __future__ import annotations

from typing import Iterator

TRUE: tuple = ("true",)
FALSE: tuple = ("false",)


def atom(name: str) -> tuple:
    return ("atom", name)


def neg(f: tuple) -> tuple:
    return ("not", f)


def AND(f: tuple, g: tuple) -> tuple:
    return ("and", f, g)


def OR(f: tuple, g: tuple) -> tuple:
    return ("or", f, g)


def IMP(f: tuple, g: tuple) -> tuple:
    return ("imp", f, g)


def IFF(f: tuple, g: tuple) -> tuple:
    return ("iff", f, g)


def BOX(f: tuple) -> tuple:
    return ("box", f)


def DIA(f: tuple) -> tuple:
    return ("dia", f)


def formula_to_str(f: tuple) -> str:
    """Render a formula in a compact infix/prefix notation."""
    if not isinstance(f, tuple) or not f:
        return "<?>"
    op = f[0]
    if op == "atom":
        return str(f[1])
    if op == "true":
        return "⊤"
    if op == "false":
        return "⊥"
    if op == "not":
        return f"~{formula_to_str(f[1])}"
    if op == "and":
        return f"({formula_to_str(f[1])} & {formula_to_str(f[2])})"
    if op == "or":
        return f"({formula_to_str(f[1])} | {formula_to_str(f[2])})"
    if op == "imp":
        return f"({formula_to_str(f[1])} -> {formula_to_str(f[2])})"
    if op == "iff":
        return f"({formula_to_str(f[1])} <-> {formula_to_str(f[2])})"
    if op == "box":
        return f"[] {formula_to_str(f[1])}"
    if op == "dia":
        return f"<> {formula_to_str(f[1])}"
    return "<?>"


def atoms_in(f: tuple) -> Iterator[str]:
    """Yield every atom name occurring in the formula."""
    op = f[0]
    if op == "atom":
        yield f[1]
    elif op in ("not", "box", "dia"):
        yield from atoms_in(f[1])
    elif op in ("and", "or", "imp", "iff"):
        yield from atoms_in(f[1])
        yield from atoms_in(f[2])


def all_atoms(f: tuple) -> set[str]:
    return set(atoms_in(f))


def negate(f: tuple) -> tuple:
    """Push negation inward (NNF) and return the negated formula."""
    op = f[0]
    if op == "atom":
        return ("not", f)
    if op == "not":
        return f[1]
    if op == "true":
        return FALSE
    if op == "false":
        return TRUE
    if op == "and":
        return OR(negate(f[1]), negate(f[2]))
    if op == "or":
        return AND(negate(f[1]), negate(f[2]))
    if op == "imp":
        return AND(f[1], negate(f[2]))
    if op == "iff":
        return OR(AND(f[1], negate(f[2])), AND(negate(f[1]), f[2]))
    raise ValueError(f"cannot negate operator {op}")
