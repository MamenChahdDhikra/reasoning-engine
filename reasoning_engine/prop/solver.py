"""DPLL SAT solver with unit propagation, pure-literal elimination,
and reasoning-by-refutation (entailment) on top of CNF."""

from __future__ import annotations

from .cnf import CNF


class SATResult:
    def __init__(self, sat: bool, model: dict[int, bool] | None = None):
        self.sat = sat
        self.model = model or {}

    def __bool__(self) -> bool:
        return self.sat


def _lit_value(lit: int, model: dict[int, bool]) -> bool | None:
    v = model.get(abs(lit))
    if v is None:
        return None
    return v if lit > 0 else not v


def _simplify(clauses: list[list[int]], model: dict[int, bool]) -> list[list[int]] | None:
    """Return simplified clause set, or None on contradiction."""
    out = []
    for clause in clauses:
        new = []
        satisfied = False
        for lit in clause:
            val = _lit_value(lit, model)
            if val is True:
                satisfied = True
                break
            if val is None:
                new.append(lit)
        if satisfied:
            continue
        if not new:
            return None
        out.append(new)
    return out


def _unit_propagate(clauses: list[list[int]], model: dict[int, bool]) -> bool:
    """Repeatedly assign unit clauses. Returns False on contradiction."""
    changed = True
    while changed:
        changed = False
        for clause in clauses:
            if any(_lit_value(l, model) is True for l in clause):
                continue  # clause already satisfied
            unassigned = [l for l in clause if _lit_value(l, model) is None]
            if not unassigned:
                return False  # all false -> contradiction
            if len(unassigned) == 1:
                lit = unassigned[0]
                var, val = abs(lit), lit > 0
                cur = model.get(var)
                if cur is not None and cur != val:
                    return False
                if cur is None:
                    model[var] = val
                    changed = True
    return True


def _pure_literals(clauses: list[list[int]], model: dict[int, bool]) -> bool:
    """Assign vars that appear with a single polarity. Returns False if
    a contradiction is detected while scanning (never happens)."""
    pos, neg = set(), set()
    for clause in clauses:
        for lit in clause:
            if _lit_value(lit, model) is None:
                (pos if lit > 0 else neg).add(abs(lit))
    for var in pos - neg:
        model.setdefault(var, True)
    for var in neg - pos:
        model.setdefault(var, False)
    return True


def dpll(clauses: list[list[int]], model: dict[int, bool] | None = None,
         use_pure: bool = True) -> dict[int, bool] | None:
    """Solve CNF. Returns satisfying assignment {var: bool} or None."""
    model = dict(model or {})
    clauses = [list(c) for c in clauses]

    while True:
        simp = _simplify(clauses, model)
        if simp is None:
            return None
        clauses = simp
        if not clauses:
            return model
        if not _unit_propagate(clauses, model):
            return None
        if use_pure:
            before = len(model)
            _pure_literals(clauses, model)
            if len(model) == before:
                break
            continue
        break

    # pick branching variable: most frequent unassigned
    counts: dict[int, int] = {}
    for clause in clauses:
        for lit in clause:
            if _lit_value(lit, model) is None:
                counts[abs(lit)] = counts.get(abs(lit), 0) + 1
    if not counts:
        return model
    var = max(counts, key=counts.get)

    for value in (True, False):
        trial = dict(model)
        trial[var] = value
        result = dpll(clauses, trial, use_pure=use_pure)
        if result is not None:
            return result
    return None


def solve(cnf: CNF) -> SATResult:
    model = dpll(cnf.clauses)
    if model is None:
        return SATResult(False)
    # restrict model to declared vars, fill unassigned with False
    full = {v: model.get(v, False) for v in range(1, cnf.nvars + 1)}
    return SATResult(True, full)


def is_sat(cnf: CNF) -> bool:
    return solve(cnf).sat


def _formula_to_clauses_named(formula: tuple,
                              name_to_var: dict[str, int],
                              next_var: list[int]) -> list[list[int]]:
    """Tseitin-encode `formula` reusing an existing atom->var map.

    next_var[0] must be the first free variable index; it is advanced
    for each auxiliary variable created.
    """
    clauses: list[list[int]] = []

    def var_of(name: str) -> int:
        if name not in name_to_var:
            name_to_var[name] = next_var[0]
            next_var[0] += 1
        return name_to_var[name]

    def fresh() -> int:
        v = next_var[0]
        next_var[0] += 1
        return v

    def tseitin(f: tuple) -> int:
        op = f[0]
        if op == "atom":
            return var_of(f[1])
        if op == "true":
            v = fresh()
            clauses.append([v])
            return v
        if op == "false":
            v = fresh()
            clauses.append([-v])
            return v
        if op == "not":
            sub = f[1]
            if sub[0] == "atom":
                return -var_of(sub[1])
            lit = tseitin(sub)
            v = fresh()
            clauses.append([v, lit])
            clauses.append([-v, -lit])
            return v
        if op in ("and", "or", "imp", "iff"):
            l1 = tseitin(f[1])
            l2 = tseitin(f[2])
            v = fresh()
            if op == "and":
                clauses.extend([[-v, l1], [-v, l2], [v, -l1, -l2]])
            elif op == "or":
                clauses.extend([[-l1, v], [-l2, v], [l1, l2, -v]])
            elif op == "imp":
                clauses.extend([[l1, v], [-l2, v], [-l1, l2, -v]])
            elif op == "iff":
                clauses.extend([
                    [-l1, -l2, v], [-l1, l2, -v],
                    [l1, -l2, -v], [l1, l2, v],
                ])
            return v
        raise ValueError(f"unsupported operator: {op}")

    return clauses + [[tseitin(formula)]]


class KnowledgeBase:
    """A propositional KB made of formula ASTs, with entailment queries.

    Internally converted once to CNF with a stable atom->var mapping.
    """

    def __init__(self, formulas: list[tuple] | None = None):
        self.formulas = list(formulas or [])
        self._cnf: CNF | None = None
        self._name_to_var: dict[str, int] = {}
        self._var_to_name: dict[int, str] = {}

    # -- construction -------------------------------------------------
    @staticmethod
    def from_dimacs(text: str) -> "tuple[KnowledgeBase, dict[int, str]]":
        """Build a KB from DIMACS text. Returns (kb, var->name) where
        names are 'v1', 'v2', ... for each variable."""
        cnf = CNF.parse_dimacs(text)
        kb = KnowledgeBase.__new__(KnowledgeBase)
        kb.formulas = []
        kb._cnf = cnf
        kb._name_to_var = {f"v{i}": i for i in range(1, cnf.nvars + 1)}
        kb._var_to_name = {i: f"v{i}" for i in range(1, cnf.nvars + 1)}
        return kb, kb._var_to_name

    def add(self, formula: tuple) -> "KnowledgeBase":
        self.formulas.append(formula)
        self._cnf = None
        return self

    def _build(self) -> CNF:
        if self._cnf is not None:
            return self._cnf
        clauses: list[list[int]] = []
        name_to_var: dict[str, int] = {}
        next_var = [1]
        # cnf_of_formula doesn't share maps; use our own encoder:
        for f in self.formulas:
            clauses.extend(
                _formula_to_clauses_named(f, name_to_var, next_var)
            )
        self._name_to_var = name_to_var
        self._var_to_name = {v: k for k, v in name_to_var.items()}
        nvars = next_var[0] - 1
        self._cnf = CNF(clauses, nvars)
        return self._cnf

    # -- queries ------------------------------------------------------
    def models(self, limit: int = 1) -> list[dict[str, bool]]:
        """Enumerate up to `limit` satisfying assignments over named atoms."""
        cnf = self._build()
        results = []
        seen = set()

        def rec(clauses, model):
            if len(results) >= limit:
                return
            simp = _simplify(clauses, model)
            if simp is None:
                return
            if not _unit_propagate(simp, model):
                return
            simp = _simplify(simp, model)
            if simp is None:
                return
            if not simp:
                key = tuple(sorted(model.items()))
                if key not in seen:
                    seen.add(key)
                    results.append(
                        {self._var_to_name.get(v, f"?{v}"): val
                         for v, val in sorted(model.items())
                         if v in self._var_to_name}
                    )
                return
            counts: dict[int, int] = {}
            for clause in simp:
                for lit in clause:
                    if _lit_value(lit, model) is None:
                        counts[abs(lit)] = counts.get(abs(lit), 0) + 1
            if not counts:
                return
            var = max(counts, key=counts.get)
            for value in (True, False):
                trial = dict(model)
                trial[var] = value
                rec(simp, trial)
                if len(results) >= limit:
                    return

        rec(cnf.clauses, {})
        return results

    def entails(self, formula: tuple) -> bool:
        """KB |= formula ?  Refutation: KB ∧ ¬formula must be UNSAT."""
        from ..formulas import negate

        cnf = self._build()
        name_to_var = dict(self._name_to_var)
        next_var = [cnf.nvars + 1]
        extra = _formula_to_clauses_named(negate(formula), name_to_var, next_var)
        test = CNF(cnf.clauses + extra, next_var[0] - 1)
        return not is_sat(test)

    def entails_literal(self, name: str, positive: bool = True) -> bool:
        """Convenience: does the KB entail atom `name` (or its negation)?"""
        from ..formulas import atom as _atom
        return self.entails(_atom(name) if positive else ("not", _atom(name)))

    def is_consistent(self) -> bool:
        return is_sat(self._build())
