"""Avaliador de fórmula em lista branca. Sem eval/exec."""

from __future__ import annotations

import re
from decimal import Decimal, DivisionByZero, InvalidOperation

from gov_artifact_mcp.money import parse_amount

_TOKEN = re.compile(
    r"\s*(?:(?P<acct>\d+(?:\.\d{2})+)|(?P<num>\d+(?:\.\d+)?)|(?P<ref>[A-Za-z_][A-Za-z0-9_.]*)|(?P<op>[+\-*/()]))"
)
_MAX_DEPTH = 16
_MAX_TOKENS = 64


class FormulaError(ValueError):
    pass


def evaluate(expr: str, cells: dict[str, Decimal]) -> Decimal:
    tokens = _tokenize(expr)
    parser = _Parser(tokens, cells)
    value = parser.parse_expr(0)
    if parser.pos != len(tokens):
        raise FormulaError("entrada residual inesperada")
    return value


def refs(expr: str) -> list[str]:
    return [tok[1] for tok in _tokenize(expr) if tok[0] == "ref"]


def _tokenize(expr: str) -> list[tuple[str, str]]:
    if not expr or len(expr) > 256:
        raise FormulaError("fórmula vazia ou longa demais")
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(expr):
        match = _TOKEN.match(expr, pos)
        if not match:
            raise FormulaError("token ilegal")
        pos = match.end()
        if match.group("acct") is not None:
            tokens.append(("ref", match.group("acct")))
        elif match.group("num") is not None:
            tokens.append(("num", match.group("num")))
        elif match.group("ref") is not None:
            tokens.append(("ref", match.group("ref")))
        else:
            tokens.append(("op", match.group("op")))
        if len(tokens) > _MAX_TOKENS:
            raise FormulaError("fórmula complexa demais")
    if not tokens:
        raise FormulaError("fórmula vazia")
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]], cells: dict[str, Decimal]):
        self.tokens = tokens
        self.cells = cells
        self.pos = 0

    def parse_expr(self, depth: int) -> Decimal:
        if depth > _MAX_DEPTH:
            raise FormulaError("fórmula profunda demais")
        value = self.parse_term(depth)
        while self._peek_op("+") or self._peek_op("-"):
            op = self._take()[1]
            rhs = self.parse_term(depth)
            value = value + rhs if op == "+" else value - rhs
        return value

    def parse_term(self, depth: int) -> Decimal:
        value = self.parse_factor(depth)
        while self._peek_op("*") or self._peek_op("/"):
            op = self._take()[1]
            rhs = self.parse_factor(depth)
            if op == "*":
                value = value * rhs
            else:
                if rhs == 0:
                    raise FormulaError("divisão por zero")
                try:
                    value = value / rhs
                except (DivisionByZero, InvalidOperation) as exc:
                    raise FormulaError("divisão falhou") from exc
        return value

    def parse_factor(self, depth: int) -> Decimal:
        if self._peek_op("-"):
            self._take()
            return -self.parse_factor(depth)
        if self._peek_op("("):
            self._take()
            value = self.parse_expr(depth + 1)
            if not self._peek_op(")"):
                raise FormulaError("falta parêntese de fechamento")
            self._take()
            return value
        kind, text = self._take()
        if kind == "num":
            return parse_amount(text)
        if kind == "ref":
            if text not in self.cells:
                raise FormulaError(f"referência de célula desconhecida: {text}")
            return self.cells[text]
        raise FormulaError("valor esperado")

    def _peek_op(self, op: str) -> bool:
        return self.pos < len(self.tokens) and self.tokens[self.pos] == ("op", op)

    def _take(self) -> tuple[str, str]:
        if self.pos >= len(self.tokens):
            raise FormulaError("fim inesperado da fórmula")
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok
