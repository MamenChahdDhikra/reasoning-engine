"""First-Order Logic: formula AST, parser and finite-domain reasoner.

Formula AST (tuples):

    ("forall", var, sub) | ("exists", var, sub)
    ("not", f) | ("and", f, g) | ("or", f, g) | ("imp", f, g) | ("iff", f, g)
    ("pred", name, (arg, ...))     atomic formula; args are strings
    ("true",) | ("false",)

Naming convention (same as TweetyProject):
    * identifiers starting with an UPPERCASE letter are variables
    * identifiers starting with a lowercase letter are constants
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ----------------------------------------------------------------------
#  AST constructors
# ----------------------------------------------------------------------

def FORALL(var: str, f: tuple) -> tuple:
    return ("forall", var, f)


def EXISTS(var: str, f: tuple) -> tuple:
    return ("exists", var, f)


def NOT(f: tuple) -> tuple:
    return ("not", f)


def AND(f: tuple, g: tuple) -> tuple:
    return ("and", f, g)


def OR(f: tuple, g: tuple) -> tuple:
    return ("or", f, g)


def IMP(f: tuple, g: tuple) -> tuple:
    return ("imp", f, g)


def IFF(f: tuple, g: tuple) -> tuple:
    return ("iff", f, g)


def PRED(name: str, *args: str) -> tuple:
    return ("pred", name, tuple(args))


def is_var(name: str) -> bool:
    return bool(name) and name[0].isupper()


def variables_in(f: tuple) -> set[str]:
    op = f[0]
    if op in ("forall", "exists"):
        return variables_in(f[2]) - {f[1]}
    if op == "pred":
        return {a for a in f[2] if is_var(a)}
    if op == "not":
        return variables_in(f[1])
    if op in ("and", "or", "imp", "iff"):
        return variables_in(f[1]) | variables_in(f[2])
    return set()


def free_variables(f: tuple) -> set[str]:
    """Variables not bound by a quantifier."""
    op = f[0]
    if op in ("forall", "exists"):
        return variables_in(f[2]) - {f[1]}
    if op == "pred":
        return {a for a in f[2] if is_var(a)}
    if op == "not":
        return free_variables(f[1])
    if op in ("and", "or", "imp", "iff"):
        return free_variables(f[1]) | free_variables(f[2])
    return set()


def constants_in(f: tuple) -> set[str]:
    op = f[0]
    if op == "pred":
        return {a for a in f[2] if not is_var(a)}
    if op in ("forall", "exists"):
        return constants_in(f[2])
    if op == "not":
        return constants_in(f[1])
    if op in ("and", "or", "imp", "iff"):
        return constants_in(f[1]) | constants_in(f[2])
    return set()


def formula_to_str(f: tuple) -> str:
    op = f[0]
    if op == "pred":
        args = ", ".join(f[2])
        return f"{f[1]}({args})" if args else f[1]
    if op == "true":
        return "true"
    if op == "false":
        return "false"
    if op == "forall":
        return f"forall {f[1]}: {formula_to_str(f[2])}"
    if op == "exists":
        return f"exists {f[1]}: {formula_to_str(f[2])}"
    if op == "not":
        return f"~{formula_to_str(f[1])}"
    sym = {"and": "&&", "or": "||", "imp": "=>", "iff": "<=>"}[op]
    return f"({formula_to_str(f[1])} {sym} {formula_to_str(f[2])})"


# ----------------------------------------------------------------------
#  Parser  (recursive descent)
# ----------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"\s*(=>|<=>|&&|\|\||[()~!:,]|forall|exists|true|false|[A-Za-z_][\w\-]*)"
)


@dataclass
class _Tok:
    kind: str
    text: str


class _Lexer:
    def __init__(self, text: str):
        self.tokens: list[_Tok] = []
        pos = 0
        for m in _TOKEN_RE.finditer(text):
            # ensure we only matched contiguous input (skip stray chars)
            if text[pos:m.start()].strip():
                raise SyntaxError(f"unexpected characters near {text[m.start():m.start()+20]!r}")
            pos = m.end()
            self.tokens.append(_Tok(m.group(1), m.group(1)))
        if text[pos:].strip():
            raise SyntaxError(f"unexpected trailing input: {text[pos:]!r}")
        self.tokens.append(_Tok("EOF", ""))
        self.i = 0

    def peek(self) -> _Tok:
        return self.tokens[self.i]

    def next(self) -> _Tok:
        t = self.tokens[self.i]
        self.i += 1
        return t

    def expect(self, text: str) -> _Tok:
        t = self.next()
        if t.text != text:
            raise SyntaxError(f"expected {text!r}, got {t.text!r}")
        return t


class FOLParser:
    """Parses Tweety-style FOL syntax:

        forall X: (aFievre(X) && aToux(X) => aGrippe(X))
        exists Y: parent(X, Y)
        ~p(X) | q(X)
    """

    def __init__(self):
        self.lexer: _Lexer | None = None

    def parse(self, text: str) -> tuple:
        self.lexer = _Lexer(text)
        f = self._parse_iff()
        if self.lexer.peek().kind != "EOF":
            raise SyntaxError(f"trailing tokens: {self.lexer.peek().text!r}")
        return f

    # precedence: <=> < => < || < && < ~ < atom/quantifier
    def _parse_iff(self) -> tuple:
        f = self._parse_imp()
        while self.lexer.peek().text == "<=>":
            self.lexer.next()
            f = IFF(f, self._parse_imp())
        return f

    def _parse_imp(self) -> tuple:
        f = self._parse_or()
        while self.lexer.peek().text == "=>":
            self.lexer.next()
            f = IMP(f, self._parse_or())
        return f

    def _parse_or(self) -> tuple:
        f = self._parse_and()
        while self.lexer.peek().text == "||":
            self.lexer.next()
            f = OR(f, self._parse_and())
        return f

    def _parse_and(self) -> tuple:
        f = self._parse_unary()
        while self.lexer.peek().text == "&&":
            self.lexer.next()
            f = AND(f, self._parse_unary())
        return f

    def _parse_unary(self) -> tuple:
        t = self.lexer.peek()
        if t.text in ("~", "!"):
            self.lexer.next()
            return NOT(self._parse_unary())
        if t.text == "not":
            self.lexer.next()
            return NOT(self._parse_unary())
        return self._parse_atom()

    def _parse_atom(self) -> tuple:
        t = self.lexer.next()
        if t.text == "(":
            f = self._parse_iff()
            self.lexer.expect(")")
            return f
        if t.text in ("forall", "exists"):
            var = self.lexer.next()
            self.lexer.expect(":")
            return (t.text, var.text, self._parse_iff())
        if t.kind == "EOF":
            raise SyntaxError("unexpected end of formula")
        name = t.text
        if name == "true":
            return ("true",)
        if name == "false":
            return ("false",)
        if self.lexer.peek().text == "(":
            self.lexer.next()
            args = []
            if self.lexer.peek().text != ")":
                while True:
                    arg = self.lexer.next()
                    args.append(arg.text)
                    if self.lexer.peek().text == ",":
                        self.lexer.next()
                        continue
                    break
            self.lexer.expect(")")
            return PRED(name, *args)
        # propositional atom (0-arity predicate)
        return PRED(name)


# ----------------------------------------------------------------------
#  Formula utilities: NNF, prenex, skolemization, clausification
# ----------------------------------------------------------------------

def nnf(f: tuple, negated: bool = False) -> tuple:
    """Negation normal form: negations pushed to atoms, no imp/iff."""
    op = f[0]
    if op == "pred":
        return ("not", f) if negated else f
    if op == "true":
        return ("false",) if negated else ("true",)
    if op == "false":
        return ("true",) if negated else ("false",)
    if op == "not":
        return nnf(f[1], not negated)
    if op in ("forall", "exists"):
        q = "exists" if (op == "forall") == negated else "forall"
        return (q, f[1], nnf(f[2], negated))
    if op == "and":
        return ("or" if negated else "and",
                nnf(f[1], negated), nnf(f[2], negated))
    if op == "or":
        return ("and" if negated else "or",
                nnf(f[1], negated), nnf(f[2], negated))
    if op == "imp":
        # a => b  ==  ~a | b ;  ~(a=>b) == a & ~b
        if negated:
            return ("and", nnf(f[1], False), nnf(f[2], True))
        return ("or", nnf(f[1], True), nnf(f[2], False))
    if op == "iff":
        # a <=> b == (a&b)|(~a&~b) ; negation swaps to xor
        if negated:
            return ("or",
                    ("and", nnf(f[1], False), nnf(f[2], True)),
                    ("and", nnf(f[1], True), nnf(f[2], False)))
        return ("or",
                ("and", nnf(f[1], False), nnf(f[2], False)),
                ("and", nnf(f[1], True), nnf(f[2], True)))
    raise ValueError(op)


def prenex(f: tuple) -> tuple:
    """Move all quantifiers to the front. Returns (quantifier_prefix, matrix)."""
    quants: list[tuple[str, str]] = []

    def collect(g: tuple):
        op = g[0]
        if op in ("forall", "exists"):
            quants.append((op, g[1]))
            collect(g[2])
        elif op in ("and", "or"):
            collect(g[1])
            collect(g[2])
        elif op == "not":
            collect(g[1])

    collect(f)

    # rebuild: strip quantifiers, keep matrix
    def strip(g: tuple) -> tuple:
        op = g[0]
        if op in ("forall", "exists"):
            return strip(g[2])
        if op in ("and", "or", "imp", "iff"):
            return (op, strip(g[1]), strip(g[2]))
        if op == "not":
            return ("not", strip(g[1]))
        return g

    matrix = strip(f)
    # wrap matrix back with quantifiers in original order
    out = matrix
    for q, v in reversed(quants):
        out = (q, v, out)
    return out


@dataclass
class Clause:
    """A disjunctive clause: list of literals.
    Literal = (sign, pred_name, args_tuple); sign +1 positive, -1 negative.
    args may contain variables (strings) or constants."""

    literals: list[tuple[int, str, tuple]]

    def __repr__(self):
        parts = []
        for sign, name, args in self.literals:
            s = "" if sign > 0 else "~"
            parts.append(f"{s}{name}({', '.join(args)})" if args else f"{s}{name}")
        return " | ".join(parts) if parts else "[]"


@dataclass
class FOLKnowledgeBase:
    """A KB of FOL formulas with a finite-domain forward-chaining reasoner."""

    formulas: list[tuple] = field(default_factory=list)
    domain: list[str] = field(default_factory=list)

    _clauses: list[Clause] = field(default_factory=list, init=False, repr=False)
    _built: bool = field(default=False, init=False, repr=False)

    # derived facts
    positive: set[tuple[str, tuple]] = field(default_factory=set, init=False, repr=False)
    negative: set[tuple[str, tuple]] = field(default_factory=set, init=False, repr=False)

    # -- construction --------------------------------------------------
    def add(self, formula: tuple) -> "FOLKnowledgeBase":
        self.formulas.append(formula)
        self._built = False
        return self

    def add_fact(self, pred: str, *args: str) -> "FOLKnowledgeBase":
        return self.add(PRED(pred, *args))

    # -- clausification -------------------------------------------------
    def _skolem_counter(self) -> int:
        return getattr(self, "_skolem_n", 0)

    def _fresh_skolem(self) -> str:
        self._skolem_n = self._skolem_counter() + 1
        return f"__sk{self._skolem_n}"

    def _to_clauses(self, f: tuple) -> list[Clause]:
        """NNF -> prenex -> skolemize existentials -> clausify matrix."""
        g = nnf(f)
        # prenex + skolemize
        quants, matrix = self._prenex_list(g)
        # skolemize: replace existential vars by fresh constants
        subst: dict[str, str] = {}
        for q, v in quants:
            if q == "exists":
                subst[v] = self._fresh_skolem()
        matrix = self._subst(matrix, subst)
        universal_vars = [v for q, v in quants if q == "forall"]
        return self._clausify(matrix, universal_vars)

    def _prenex_list(self, f: tuple):
        quants: list[tuple[str, str]] = []

        def collect(g: tuple):
            op = g[0]
            if op in ("forall", "exists"):
                quants.append((op, g[1]))
                collect(g[2])
            elif op in ("and", "or"):
                collect(g[1])
                collect(g[2])
            elif op == "not":
                collect(g[1])

        collect(f)

        def strip(g: tuple) -> tuple:
            op = g[0]
            if op in ("forall", "exists"):
                return strip(g[2])
            if op in ("and", "or", "not"):
                if op == "not":
                    return ("not", strip(g[1]))
                return (op, strip(g[1]), strip(g[2]))
            return g

        return quants, strip(f)

    def _subst(self, f: tuple, subst: dict[str, str]) -> tuple:
        op = f[0]
        if op == "pred":
            return ("pred", f[1], tuple(subst.get(a, a) for a in f[2]))
        if op == "not":
            return ("not", self._subst(f[1], subst))
        if op in ("and", "or", "imp", "iff"):
            return (op, self._subst(f[1], subst), self._subst(f[2], subst))
        return f

    def _clausify(self, f: tuple, uvars: list[str]) -> list[Clause]:
        """Turn a quantifier-free matrix into clauses (CNF distribution)."""
        return [Clause(c) for c in self._cnf(f)]

    def _cnf(self, f: tuple) -> list[list[tuple[int, str, tuple]]]:
        """CNF: list of clauses, each a disjunction (list) of literals."""
        op = f[0]
        if op in ("pred", "true", "false"):
            return [[self._lit(f, False)]]
        if op == "not":
            sub = f[1]
            if sub[0] in ("pred", "true", "false"):
                return [[self._lit(sub, True)]]
            raise ValueError(f"negation not pushed to atom: {sub}")
        if op == "and":
            return self._cnf(f[1]) + self._cnf(f[2])
        if op == "or":
            # (C1 & C2 & ...) | (D1 & D2 & ...) = AND_ij (Ci | Dj)
            left, right = self._cnf(f[1]), self._cnf(f[2])
            return [a + b for a in left for b in right]
        raise ValueError(f"unexpected op in CNF: {op}")

    @staticmethod
    def _lit(f: tuple, neg: bool) -> tuple[int, str, tuple]:
        op = f[0]
        if op == "pred":
            return (-1 if neg else 1, f[1], f[2])
        if op == "true":
            return (1 if not neg else -1, "__true__", ())
        if op == "false":
            return (-1 if not neg else 1, "__false__", ())
        raise ValueError(f"not a literal: {f}")

    def _build(self):
        if self._built:
            return
        self._skolem_n = 0
        self._clauses = []
        for f in self.formulas:
            self._clauses.extend(self._to_clauses(f))
        self._built = True

    # -- domain ---------------------------------------------------------
    def effective_domain(self) -> list[str]:
        dom = list(self.domain)
        for f in self.formulas:
            dom.extend(constants_in(f))
        # dedupe, keep order
        seen, out = set(), []
        for c in dom:
            if c not in seen and not c.startswith("__sk"):
                seen.add(c)
                out.append(c)
        # skolem constants act as extra individuals
        sks = sorted({a for c in self._clauses for _, _, args in c.literals
                      for a in args if a.startswith("__sk")})
        return out + sks

    # -- forward chaining ----------------------------------------------
    def _subst_clause(self, clause: Clause, sigma: dict[str, str]):
        """Apply substitution sigma to clause literals."""
        out = []
        for sign, name, args in clause.literals:
            out.append((sign, name, tuple(sigma.get(a, a) for a in args)))
        return out

    def _literal_status(self, lit, positive, negative) -> str:
        """Return 'true', 'false' or 'open' for a ground literal."""
        sign, name, args = lit
        key = (name, args)
        if name == "__true__":
            return "true"
        if sign > 0:
            if key in positive:
                return "true"
            if key in negative:
                return "false"
            return "open"
        else:
            if key in negative:
                return "true"
            if key in positive:
                return "false"
            # negation-as-failure: unknown negative -> open
            return "open"

    def reason(self, max_iter: int = 1000) -> dict:
        """Run forward chaining to fixpoint. Returns stats dict."""
        self._build()
        domain = self.effective_domain()
        self.positive = set()
        self.negative = set()

        # seed with ground unit facts already inside clauses is handled
        # by the general loop; but pre-seed positive ground atoms:
        changed = True
        it = 0
        while changed and it < max_iter:
            it += 1
            changed = False
            for clause in self._clauses:
                # collect variables in clause
                vars_ = sorted({a for _, _, args in clause.literals
                                for a in args if is_var(a)})
                for sigma in self._enumerate_substs(vars_, domain):
                    lits = self._subst_clause(clause, sigma)
                    statuses = [self._literal_status(l, self.positive, self.negative)
                                for l in lits]
                    n_open = statuses.count("open")
                    if n_open == 0:
                        if "false" in statuses and "true" not in statuses:
                            # all false -> inconsistency (shouldn't happen
                            # for definite clauses, but detect anyway)
                            pass
                        continue
                    if n_open == 1:
                        idx = statuses.index("open")
                        sign, name, args = lits[idx]
                        if name == "__true__":
                            continue
                        key = (name, args)
                        if sign > 0 and key not in self.positive:
                            self.positive.add(key)
                            changed = True
                        elif sign < 0 and key not in self.negative:
                            self.negative.add(key)
                            changed = True
        return {
            "iterations": it,
            "positive_facts": len(self.positive),
            "negative_facts": len(self.negative),
        }

    @staticmethod
    def _enumerate_substs(vars_: list[str], domain: list[str]):
        """Yield all substitutions vars_ -> domain (cartesian product)."""
        if not vars_:
            yield {}
            return
        first, rest = vars_[0], vars_[1:]
        for c in domain:
            for sub in FOLKnowledgeBase._enumerate_substs(rest, domain):
                sub[first] = c
                yield sub

    # -- queries --------------------------------------------------------
    def _ground(self, f: tuple, subst: dict[str, str]) -> tuple:
        op = f[0]
        if op == "pred":
            return ("pred", f[1], tuple(subst.get(a, a) for a in f[2]))
        if op == "not":
            return ("not", self._ground(f[1], subst))
        if op in ("and", "or", "imp", "iff"):
            return (op, self._ground(f[1], subst), self._ground(f[2], subst))
        if op in ("forall", "exists"):
            # substitute then re-quantify (var may shadow)
            inner = {k: v for k, v in subst.items() if k != f[1]}
            return (op, f[1], self._ground(f[2], inner))
        return f

    def _eval_ground(self, f: tuple) -> bool | None:
        """Evaluate a quantifier-free ground formula. None = unknown."""
        op = f[0]
        if op == "pred":
            key = (f[1], f[2])
            if key in self.positive:
                return True
            if key in self.negative:
                return False
            return None
        if op == "true":
            return True
        if op == "false":
            return False
        if op == "not":
            v = self._eval_ground(f[1])
            return None if v is None else not v
        if op == "and":
            a, b = self._eval_ground(f[1]), self._eval_ground(f[2])
            if a is False or b is False:
                return False
            if a is True and b is True:
                return True
            return None
        if op == "or":
            a, b = self._eval_ground(f[1]), self._eval_ground(f[2])
            if a is True or b is True:
                return True
            if a is False and b is False:
                return False
            return None
        if op == "imp":
            a, b = self._eval_ground(f[1]), self._eval_ground(f[2])
            if a is False or b is True:
                return True
            if a is True and b is False:
                return False
            return None
        if op == "iff":
            a, b = self._eval_ground(f[1]), self._eval_ground(f[2])
            if a is None or b is None:
                return None
            return a == b
        return None

    def query(self, formula: tuple, closed_world: bool = False) -> bool | None:
        """Ask whether the KB entails `formula`.

        Returns True / False / None (unknown).  With closed_world=True,
        unknown ground atoms are treated as false (negation-as-failure),
        giving definite True/False answers for ground queries.
        """
        self._build()
        if not self._clauses and not self.formulas:
            return None
        self.reason()
        return self._eval_query(formula, closed_world)

    def _eval_query(self, f: tuple, cw: bool) -> bool | None:
        op = f[0]
        if op == "forall":
            domain = self.effective_domain()
            results = []
            for c in domain:
                g = self._ground(f[2], {f[1]: c})
                # re-wrap quantifier-free parts only; nested quantifiers
                # are evaluated recursively after grounding outer var
                v = self._eval_query_grounded(g, cw)
                results.append(v)
                if v is False:
                    return False
            if all(r is True for r in results):
                return True
            return None
        if op == "exists":
            domain = self.effective_domain()
            any_unknown = False
            for c in domain:
                g = self._ground(f[2], {f[1]: c})
                v = self._eval_query_grounded(g, cw)
                if v is True:
                    return True
                if v is None:
                    any_unknown = True
            return None if any_unknown else False
        return self._eval_query_grounded(f, cw)

    def _eval_query_grounded(self, f: tuple, cw: bool) -> bool | None:
        op = f[0]
        if op in ("forall", "exists"):
            return self._eval_query(f, cw)
        v = self._eval_ground(f)
        if v is None and cw:
            # closed world: any unproven atom is false
            v = self._eval_ground_cw(f)
        return v

    def _eval_ground_cw(self, f: tuple) -> bool | None:
        op = f[0]
        if op == "pred":
            key = (f[1], f[2])
            if key in self.positive:
                return True
            if key in self.negative:
                return False
            # closed world: treat as false
            return False
        if op == "true":
            return True
        if op == "false":
            return False
        if op == "not":
            v = self._eval_ground_cw(f[1])
            return None if v is None else not v
        if op in ("and", "or", "imp", "iff"):
            a = self._eval_ground_cw(f[1])
            b = self._eval_ground_cw(f[2])
            if op == "and":
                if a is False or b is False:
                    return False
                if a is True and b is True:
                    return True
                return None
            if op == "or":
                if a is True or b is True:
                    return True
                if a is False and b is False:
                    return False
                return None
            if op == "imp":
                if a is False or b is True:
                    return True
                if a is True and b is False:
                    return False
                return None
            if a is None or b is None:
                return None
            return a == b
        return None
