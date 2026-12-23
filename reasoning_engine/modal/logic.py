"""Modal logic K: Kripke models, formula evaluation, frame properties.

Uses the shared formula AST from reasoning_engine.formulas:
    ("atom", name) ("not", f) ("and", f, g) ("or", f, g) ("imp", f, g)
    ("box", f)  = [] f   (necessity)
    ("dia", f)  = <> f   (possibility)
    ("true",) ("false",)
"""

from __future__ import annotations

from ..formulas import formula_to_str


class KripkeModel:
    """M = <W, R, V> : worlds, accessibility relation, valuation."""

    def __init__(self, worlds: set[str] | list[str],
                 relation: dict[str, set[str]] | None = None,
                 valuation: dict[str, set[str]] | None = None,
                 name: str = "M"):
        self.worlds = set(worlds)
        self.R = {w: set(relation.get(w, set())) if relation else set()
                  for w in self.worlds}
        # ensure every world key exists
        for w in self.worlds:
            self.R.setdefault(w, set())
        self.V = {p: set(vs) for p, vs in (valuation or {}).items()}
        self.name = name

    # -- evaluation ----------------------------------------------------
    def evaluate(self, formula: tuple, world: str) -> bool:
        op = formula[0]
        if op == "atom":
            return world in self.V.get(formula[1], set())
        if op == "true":
            return True
        if op == "false":
            return False
        if op == "not":
            return not self.evaluate(formula[1], world)
        if op == "and":
            return (self.evaluate(formula[1], world)
                    and self.evaluate(formula[2], world))
        if op == "or":
            return (self.evaluate(formula[1], world)
                    or self.evaluate(formula[2], world))
        if op == "imp":
            return ((not self.evaluate(formula[1], world))
                    or self.evaluate(formula[2], world))
        if op == "iff":
            return (self.evaluate(formula[1], world)
                    == self.evaluate(formula[2], world))
        if op == "box":
            acc = self.R.get(world, set())
            return all(self.evaluate(formula[1], w2) for w2 in acc)
        if op == "dia":
            acc = self.R.get(world, set())
            return any(self.evaluate(formula[1], w2) for w2 in acc)
        raise ValueError(f"unsupported operator: {op}")

    def satisfying_worlds(self, formula: tuple) -> set[str]:
        return {w for w in self.worlds if self.evaluate(formula, w)}

    def is_valid(self, formula: tuple) -> bool:
        return self.satisfying_worlds(formula) == self.worlds

    # -- frame properties ----------------------------------------------
    def is_reflexive(self) -> bool:
        return all(w in self.R[w] for w in self.worlds)

    def is_symmetric(self) -> bool:
        return all(w in self.R[v]
                   for w in self.worlds for v in self.R[w])

    def is_transitive(self) -> bool:
        return all(u in self.R[w]
                   for w in self.worlds for v in self.R[w]
                   for u in self.R[v])

    def is_serial(self) -> bool:
        return all(len(self.R[w]) > 0 for w in self.worlds)

    def is_euclidean(self) -> bool:
        for w in self.worlds:
            acc = self.R[w]
            for v in acc:
                for u in acc:
                    if u not in self.R[v]:
                        return False
        return True

    def frame_properties(self) -> dict[str, bool]:
        return {
            "reflexive": self.is_reflexive(),
            "symmetric": self.is_symmetric(),
            "transitive": self.is_transitive(),
            "serial": self.is_serial(),
            "euclidean": self.is_euclidean(),
        }

    # -- display ---------------------------------------------------------
    def evaluation_table(self, formulas: list[tuple]) -> str:
        worlds = sorted(self.worlds)
        lines = [f"  {'formula':<34}" + "".join(f"{w:>6}" for w in worlds)]
        lines.append("  " + "-" * (len(lines[0]) - 2))
        for f in formulas:
            row = f"  {formula_to_str(f):<34}"
            for w in worlds:
                row += "   V  " if self.evaluate(f, w) else "   F  "
            lines.append(row)
        return "\n".join(lines)

    def describe(self) -> str:
        props = self.frame_properties()
        active = [k for k, v in props.items() if v]
        return (f"Model {self.name}: {len(self.worlds)} worlds, "
                f"{sum(len(v) for v in self.R.values())} edges, "
                f"frame properties: {', '.join(active) or 'none'}")
