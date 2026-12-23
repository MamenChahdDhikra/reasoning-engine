"""Description Logic reasoner — forward-chaining style.

Supports ALC + number restrictions (≥n, ≤n) over a finite ABox:

TBox axioms:
    equivalent(name, expr)   defined concept  C ≡ expr
    subclass(c1, c2)        atomic inclusion C ⊑ D
    disjoint(c1, c2)        C ⊓ D ≡ ⊥
    implies(c1, expr)       GCI  C ⊑ expr

ABox assertions:
    instance(individual, concept)
    related(ind1, ind2, role)

Reasoning computes the extension of every named concept by fixpoint
iteration (forward chaining over individuals), then answers:
    instance_of, subsumes, concept_instances, individual_types, fillers.

Semantics notes:
  * ∀r.C holds vacuously when an individual has no r-fillers.
  * ¬C is evaluated as complement over the individual domain.
  * subsumes(C,D) is decided by extension inclusion (sound for the
    finite ABox; complete for the constructors handled here in the
    common cases).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import expr as E


@dataclass
class DLR:
    """A Description Logic knowledge base."""

    name: str = "DL-KB"
    definitions: dict[str, object] = field(default_factory=dict)   # name -> expr
    subclasses: list[tuple[str, str]] = field(default_factory=list)
    disjoints: list[tuple[str, str]] = field(default_factory=list)
    gcis: list[tuple[str, object]] = field(default_factory=list)   # C -> expr
    types: dict[str, set[str]] = field(default_factory=dict)       # ind -> concepts
    roles: dict[str, dict[str, set[str]]] = field(default_factory=dict)  # ind -> role -> fillers

    _ext: dict[str, set[str]] = field(default_factory=dict, init=False, repr=False)
    _domain: list[str] = field(default_factory=list, init=False, repr=False)
    _reasoned: bool = field(default=False, init=False, repr=False)
    inconsistencies: list[str] = field(default_factory=list, init=False, repr=False)

    # -- construction -----------------------------------------------------
    def define(self, name: str, expr) -> "DLR":
        self.definitions[name] = expr
        return self

    def subclass(self, c1: str, c2: str) -> "DLR":
        self.subclasses.append((c1, c2))
        return self

    def disjoint(self, c1: str, c2: str) -> "DLR":
        self.disjoints.append((c1, c2))
        return self

    def implies(self, c: str, expr) -> "DLR":
        self.gcis.append((c, expr))
        return self

    def instance(self, ind: str, concept: str) -> "DLR":
        self.types.setdefault(ind, set()).add(concept)
        return self

    def related(self, ind1: str, ind2: str, role: str) -> "DLR":
        self.roles.setdefault(ind1, {}).setdefault(role, set()).add(ind2)
        # ensure ind2 exists in domain
        self.types.setdefault(ind2, set())
        return self

    # -- internals ----------------------------------------------------------
    def _collect_domain(self):
        dom = set(self.types.keys())
        for fillers in self.roles.values():
            for fs in fillers.values():
                dom |= fs
        self._domain = sorted(dom)

    def _concept_names(self) -> set[str]:
        names = set(self.definitions.keys())
        for c1, c2 in self.subclasses:
            names |= {c1, c2}
        for c1, c2 in self.disjoints:
            names |= {c1, c2}
        for c, _ in self.gcis:
            names.add(c)
        for concepts in self.types.values():
            names |= concepts
        for expr in self.definitions.values():
            names |= E.concept_names_in(expr)
        for _, expr in self.gcis:
            names |= E.concept_names_in(expr)
        return names

    def _holds(self, ind: str, e, ext: dict[str, set[str]]) -> bool:
        """Does individual `ind` satisfy concept expression `e`?
        `ext` maps concept names to their current extensions."""
        if isinstance(e, str):
            return ind in ext.get(e, set())
        op = e[0]
        if op == "and":
            return self._holds(ind, e[1], ext) and self._holds(ind, e[2], ext)
        if op == "or":
            return self._holds(ind, e[1], ext) or self._holds(ind, e[2], ext)
        if op == "not":
            return not self._holds(ind, e[1], ext)
        if op == "some":
            role, c = e[1], e[2]
            fillers = self.roles.get(ind, {}).get(role, set())
            return any(self._holds(f, c, ext) for f in fillers)
        if op == "all":
            role, c = e[1], e[2]
            fillers = self.roles.get(ind, {}).get(role, set())
            return all(self._holds(f, c, ext) for f in fillers)
        if op == "min":
            n, role, c = e[1], e[2], e[3]
            fillers = self.roles.get(ind, {}).get(role, set())
            return sum(1 for f in fillers if self._holds(f, c, ext)) >= n
        if op == "max":
            n, role, c = e[1], e[2], e[3]
            fillers = self.roles.get(ind, {}).get(role, set())
            return sum(1 for f in fillers if self._holds(f, c, ext)) <= n
        raise ValueError(f"bad expression: {e}")

    @staticmethod
    def _superconcepts_of(expr) -> set[str]:
        """Atomic/defined names on the top-level AND-spine of a definition.
        C ≡ A ⊓ B ⊓ ...  implies  C ⊑ A, C ⊑ B, ..."""
        if isinstance(expr, str):
            return {expr}
        op = expr[0]
        if op == "and":
            return (DLR._superconcepts_of(expr[1])
                    | DLR._superconcepts_of(expr[2]))
        return set()

    def _effective_subclasses(self) -> list[tuple[str, str]]:
        """Explicit subclass axioms + conjuncts of definitions (C ⊑ D)."""
        pairs = list(self.subclasses)
        for name, definition in self.definitions.items():
            for sup in self._superconcepts_of(definition):
                if sup != name:
                    pairs.append((name, sup))
        return pairs

    def reason(self, max_rounds: int = 100) -> "DLR":
        """Compute concept extensions by fixpoint iteration."""
        if self._reasoned:
            return self
        self._collect_domain()
        self._ext = {}
        domain_set = set(self._domain)

        # initialize extensions: asserted types for atomic concepts
        for ind, concepts in self.types.items():
            for c in concepts:
                self._ext.setdefault(c, set()).add(ind)

        for _ in range(max_rounds):
            changed = False
            ext = self._ext

            # 1) definitions: C ≡ expr  ->  ext(C) grows with every
            #    individual satisfying expr (monotone accumulation so the
            #    iteration reaches a fixpoint even with cyclic subsumptions)
            for name, definition in self.definitions.items():
                new = {ind for ind in self._domain
                       if self._holds(ind, definition, ext)}
                # also keep explicitly asserted members
                new |= ext.get(name, set()) & {
                    i for i in self._domain
                    if name in self.types.get(i, set())
                }
                added = new - ext.get(name, set())
                if added:
                    ext.setdefault(name, set()).update(added)
                    changed = True

            # 2) subclasses C ⊑ D : copy members
            for c1, c2 in self._effective_subclasses():
                add = ext.get(c1, set()) - ext.get(c2, set())
                if add:
                    ext.setdefault(c2, set()).update(add)
                    changed = True

            # 3) GCIs C ⊑ expr : individuals in C must satisfy expr;
            #    when expr is a concept name, propagate membership.
            for c, rexpr in self.gcis:
                for ind in list(ext.get(c, set())):
                    if isinstance(rexpr, str):
                        if ind not in ext.setdefault(rexpr, set()):
                            ext[rexpr].add(ind)
                            changed = True
                    # complex exprs act as constraints (checked below)

            if not changed:
                break

        # ensure every concept name has an extension entry
        for name in self._concept_names():
            self._ext.setdefault(name, set())

        # 4) disjointness check -> inconsistencies
        self.inconsistencies = []
        for c1, c2 in self.disjoints:
            inter = self._ext.get(c1, set()) & self._ext.get(c2, set())
            if inter:
                self.inconsistencies.append(
                    f"disjoint({c1},{c2}) violated by {sorted(inter)}")

        # 5) GCI constraint check
        for c, rexpr in self.gcis:
            if isinstance(rexpr, str):
                continue
            for ind in self._ext.get(c, set()):
                if not self._holds(ind, rexpr, self._ext):
                    self.inconsistencies.append(
                        f"GCI {c} ⊑ {E.expr_to_str(rexpr)} violated by '{ind}'")

        self._reasoned = True
        return self

    # -- queries --------------------------------------------------------------
    def extension(self, concept: str) -> set[str]:
        self.reason()
        return set(self._ext.get(concept, set()))

    def concept_instances(self, concept: str) -> list[str]:
        return sorted(self.extension(concept))

    def instance_of(self, ind: str, concept: str) -> bool:
        self.reason()
        if isinstance(concept, str) and concept in self.definitions:
            return ind in self._ext.get(concept, set())
        # arbitrary expression
        return self._holds(ind, concept, self._ext)

    def subsumes(self, sub, sup) -> bool:
        """True iff `sub` ⊑ `sup` (extension of sub inside extension of sup)."""
        self.reason()
        return self._extension_of_expr(sub) <= self._extension_of_expr(sup)

    def _extension_of_expr(self, e) -> set[str]:
        if isinstance(e, str):
            return self.extension(e)
        return {ind for ind in self._domain if self._holds(ind, e, self._ext)}

    def individual_types(self, ind: str) -> list[str]:
        """All concept names whose extension contains `ind`."""
        self.reason()
        return sorted(c for c, ext in self._ext.items() if ind in ext)

    def fillers(self, ind: str, role: str) -> list[str]:
        self.reason()
        return sorted(self.roles.get(ind, {}).get(role, set()))

    def ancestors(self, concept: str) -> list[str]:
        """Concepts that subsume `concept` (parents)."""
        self.reason()
        ext_c = self.extension(concept)
        return sorted(c for c in self._concept_names()
                      if c != concept and ext_c <= self._ext.get(c, set()))

    def descendants(self, concept: str) -> list[str]:
        """Defined concepts whose extension is strictly inside `concept`."""
        self.reason()
        ext_c = self.extension(concept)
        return sorted(c for c in self.definitions
                      if c != concept
                      and self._ext.get(c, set()) < ext_c)

    def summary(self) -> dict:
        self.reason()
        return {
            "name": self.name,
            "individuals": len(self._domain),
            "concepts": {c: sorted(e) for c, e in sorted(self._ext.items())},
            "inconsistencies": list(self.inconsistencies),
        }
