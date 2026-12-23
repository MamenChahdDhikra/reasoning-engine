"""CNF handling: DIMACS parsing/serialization and formula -> CNF conversion."""

from __future__ import annotations


class CNF:
    """A CNF formula: a list of clauses, each a list of signed ints.

    Variable indices are 1-based; negative literal = negated variable.
    """

    def __init__(self, clauses: list[list[int]], nvars: int | None = None):
        self.clauses = [list(c) for c in clauses if c]
        if nvars is None:
            nvars = max((abs(l) for c in self.clauses for l in c), default=0)
        self.nvars = nvars

    def copy(self) -> "CNF":
        return CNF([list(c) for c in self.clauses], self.nvars)

    def __len__(self) -> int:
        return len(self.clauses)

    def __iter__(self):
        return iter(self.clauses)

    # ------------------------------------------------------------------
    # DIMACS I/O
    # ------------------------------------------------------------------

    @staticmethod
    def parse_dimacs(text: str) -> "CNF":
        """Parse DIMACS CNF text ('c' comments, 'p cnf n m' header)."""
        clauses: list[list[int]] = []
        nvars = 0
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("c"):
                continue
            if line.startswith("p"):
                parts = line.split()
                if len(parts) >= 4 and parts[1] == "cnf":
                    nvars = int(parts[2])
                continue
            if line.startswith("%"):
                break
            lits = [int(x) for x in line.split()]
            if 0 in lits:
                lits = lits[: lits.index(0)]
            if lits:
                clauses.append(lits)
        if not nvars:
            nvars = max((abs(l) for c in clauses for l in c), default=0)
        return CNF(clauses, nvars)

    @staticmethod
    def from_file(path: str) -> "CNF":
        with open(path, encoding="utf-8", errors="replace") as fh:
            return CNF.parse_dimacs(fh.read())

    def to_dimacs(self, header: bool = True) -> str:
        lines = []
        if header:
            lines.append(f"p cnf {self.nvars} {len(self.clauses)}")
        for clause in self.clauses:
            lines.append(" ".join(map(str, clause)) + " 0")
        return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------
#  Formula AST -> CNF (Tseitin encoding)
# ----------------------------------------------------------------------

def cnf_of_formula(formula: tuple) -> tuple[list[list[int]], dict[str, int]]:
    """Convert a propositional formula AST to CNF clauses.

    Returns (clauses, name_to_var): clauses are lists of signed ints where
    atom names map to 1-based vars via name_to_var and auxiliary Tseitin
    vars occupy indices len(name_to_var)+1 .. .  The formula itself is
    asserted true (unit clause on the top literal).
    """
    name_to_var: dict[str, int] = {}
    clauses: list[list[int]] = []
    aux = [0]

    # pre-assign atom variables so aux vars can never collide with them
    from ..formulas import all_atoms
    for name in sorted(all_atoms(formula)):
        name_to_var[name] = len(name_to_var) + 1

    def var_of(name: str) -> int:
        return name_to_var[name]

    def fresh() -> int:
        aux[0] += 1
        return len(name_to_var) + aux[0]

    def tseitin(f: tuple) -> int:
        """Return a literal (signed int) equivalent to formula f."""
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
            lit = tseitin(sub)          # lit == sub
            v = fresh()
            # v <-> ~lit :  (v | lit) & (~v | ~lit)
            clauses.append([v, lit])
            clauses.append([-v, -lit])
            return v
        if op in ("and", "or", "imp", "iff"):
            l1 = tseitin(f[1])
            l2 = tseitin(f[2])
            v = fresh()
            if op == "and":      # v <-> (L1 & L2)
                clauses.extend([[-v, l1], [-v, l2], [v, -l1, -l2]])
            elif op == "or":     # v <-> (L1 | L2)
                clauses.extend([[-l1, v], [-l2, v], [l1, l2, -v]])
            elif op == "imp":    # v <-> (~L1 | L2)
                clauses.extend([[l1, v], [-l2, v], [-l1, l2, -v]])
            elif op == "iff":    # v <-> (L1 <-> L2)
                clauses.extend([
                    [-l1, -l2, v], [-l1, l2, -v],
                    [l1, -l2, -v], [l1, l2, v],
                ])
            return v
        raise ValueError(f"unsupported operator in CNF conversion: {op}")

    top = tseitin(formula)
    clauses.append([top])

    nvars = len(name_to_var) + aux[0]
    return clauses, name_to_var
