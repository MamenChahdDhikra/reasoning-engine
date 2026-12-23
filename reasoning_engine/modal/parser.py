"""Parser for modal formulas.

Syntax:
    []f        or  [] f     necessity
    <>f        or  <> f     possibility
    ~f  !f  not f
    f && g  f || g  f -> g  f <-> g
    atoms: lowercase identifiers optionally followed by nothing
    parentheses for grouping

Example:  [] (f -> m)  &&  <> (f & e)
"""

from __future__ import annotations

import re

from .. import formulas as F


_TOKEN_RE = re.compile(
    r"\s*(<>|\[\]|->|<->|&&|\|\||[()~!,]|[A-Za-z_][\w\-]*)"
)


class _Lexer:
    def __init__(self, text: str):
        self.tokens = []
        pos = 0
        for m in _TOKEN_RE.finditer(text):
            if text[pos:m.start()].strip():
                raise SyntaxError(
                    f"unexpected characters near {text[m.start():m.start()+20]!r}")
            pos = m.end()
            self.tokens.append(m.group(1))
        if text[pos:].strip():
            raise SyntaxError(f"unexpected trailing input: {text[pos:]!r}")
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def next(self):
        t = self.peek()
        self.i += 1
        return t


class ModalParser:
    def parse(self, text: str) -> tuple:
        self.lex = _Lexer(text)
        f = self._parse_iff()
        if self.lex.peek() is not None:
            raise SyntaxError(f"trailing input: {self.lex.peek()!r}")
        return f

    def _parse_iff(self):
        f = self._parse_imp()
        while self.lex.peek() == "<->":
            self.lex.next()
            f = F.IFF(f, self._parse_imp())
        return f

    def _parse_imp(self):
        f = self._parse_or()
        while self.lex.peek() == "->":
            self.lex.next()
            f = F.IMP(f, self._parse_or())
        return f

    def _parse_or(self):
        f = self._parse_and()
        while self.lex.peek() == "||":
            self.lex.next()
            f = F.OR(f, self._parse_and())
        return f

    def _parse_and(self):
        f = self._parse_unary()
        while self.lex.peek() == "&&":
            self.lex.next()
            f = F.AND(f, self._parse_unary())
        return f

    def _parse_unary(self):
        t = self.lex.peek()
        if t in ("~", "!", "not"):
            self.lex.next()
            return F.neg(self._parse_unary())
        if t == "[]":
            self.lex.next()
            return F.BOX(self._parse_unary())
        if t == "<>":
            self.lex.next()
            return F.DIA(self._parse_unary())
        if t == "(":
            self.lex.next()
            f = self._parse_iff()
            if self.lex.next() != ")":
                raise SyntaxError("missing )")
            return f
        if t in ("true", "⊤"):
            self.lex.next()
            return F.TRUE
        if t in ("false", "⊥"):
            self.lex.next()
            return F.FALSE
        if t is None:
            raise SyntaxError("unexpected end of formula")
        self.lex.next()
        return F.atom(t)
