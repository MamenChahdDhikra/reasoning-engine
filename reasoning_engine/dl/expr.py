"""Description Logic (ALC + number restrictions) concept expressions.

Expression AST (tuples):

    "ConceptName"                    atomic concept (bare string)
    ("and", C, D) ("or", C, D) ("not", C)
    ("some", role, C)   =  ∃role.C
    ("all",  role, C)   =  ∀role.C
    ("min",  n, role, C)=  ≥n role.C
    ("max",  n, role, C)=  ≤n role.C

Roles and concept names are strings; individuals are strings.
"""

from __future__ import annotations


def AND(*cs):
    out = cs[0]
    for c in cs[1:]:
        out = ("and", out, c)
    return out


def OR(*cs):
    out = cs[0]
    for c in cs[1:]:
        out = ("or", out, c)
    return out


def NOT(c):
    return ("not", c)


def SOME(role: str, c):
    return ("some", role, c)


def ALL(role: str, c):
    return ("all", role, c)


def MIN(n: int, role: str, c):
    return ("min", n, role, c)


def MAX(n: int, role: str, c):
    return ("max", n, role, c)


def expr_to_str(e) -> str:
    if isinstance(e, str):
        return e
    op = e[0]
    if op == "and":
        return f"({expr_to_str(e[1])} ⊓ {expr_to_str(e[2])})"
    if op == "or":
        return f"({expr_to_str(e[1])} ⊔ {expr_to_str(e[2])})"
    if op == "not":
        return f"¬{expr_to_str(e[1])}"
    if op == "some":
        return f"∃{e[1]}.{expr_to_str(e[2])}"
    if op == "all":
        return f"∀{e[1]}.{expr_to_str(e[2])}"
    if op == "min":
        return f"≥{e[1]} {e[2]}.{expr_to_str(e[3])}"
    if op == "max":
        return f"≤{e[1]} {e[2]}.{expr_to_str(e[3])}"
    return "<?>"


def concept_names_in(e) -> set[str]:
    """All atomic concept names referenced in an expression."""
    if isinstance(e, str):
        return {e}
    op = e[0]
    if op in ("and", "or"):
        return concept_names_in(e[1]) | concept_names_in(e[2])
    if op == "not":
        return concept_names_in(e[1])
    if op in ("some", "all"):
        return concept_names_in(e[2])
    if op in ("min", "max"):
        return concept_names_in(e[3])
    return set()


def roles_in(e) -> set[str]:
    if isinstance(e, str):
        return set()
    op = e[0]
    if op in ("and", "or"):
        return roles_in(e[1]) | roles_in(e[2])
    if op == "not":
        return roles_in(e[1])
    if op in ("some", "all"):
        return {e[1]} | roles_in(e[2])
    if op in ("min", "max"):
        return {e[2]} | roles_in(e[3])
    return set()
