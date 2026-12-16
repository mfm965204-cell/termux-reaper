"""Stage 3a — AST node definitions. Plain dataclasses, no behaviour."""

from dataclasses import dataclass
from typing import Any, List, Optional


@dataclass
class Literal:
    value: Any
    line: int
    col: int


@dataclass
class ListLit:
    items: List[Any]
    line: int
    col: int


@dataclass
class MapLit:
    pairs: List[Any]              # [(key_expr, value_expr)]
    line: int
    col: int


@dataclass
class Variable:
    name: str
    line: int
    col: int


@dataclass
class Binary:
    left: Any
    op: str
    right: Any
    line: int
    col: int


@dataclass
class Unary:
    op: str
    operand: Any
    line: int
    col: int


@dataclass
class Call:
    callee: Any
    args: List[Any]
    line: int
    col: int


@dataclass
class Index:
    obj: Any
    index: Any
    line: int
    col: int


@dataclass
class Member:
    obj: Any
    name: str
    line: int
    col: int


@dataclass
class Let:
    name: str
    value: Any
    line: int
    col: int


@dataclass
class FnExpr:
    params: List[str]
    body: Any
    line: int
    col: int


@dataclass
class Fn:
    name: str
    params: List[str]
    body: Any
    line: int
    col: int
    exported: bool = False
    param_types: Any = None
    return_type: Any = None


@dataclass
class Import:
    path: str
    line: int
    col: int
    names: Any = None       # shamil { a, b } from "mod"
    alias: Any = None       # shamil "mod" as m


@dataclass
class Give:
    value: Optional[Any]
    line: int
    col: int


@dataclass
class Show:
    values: List[Any]
    line: int
    col: int


@dataclass
class If:
    cond: Any
    then_b: Any
    else_b: Optional[Any]
    line: int
    col: int


@dataclass
class While:
    cond: Any
    body: Any
    line: int
    col: int


@dataclass
class Loop:
    var: str
    start: Any
    end: Any
    body: Any
    line: int
    col: int


@dataclass
class ForEach:
    var: str
    iterable: Any
    body: Any
    line: int
    col: int


@dataclass
class Stop:
    line: int
    col: int


@dataclass
class Skip:
    line: int
    col: int


@dataclass
class Try:
    body: Any
    err_name: str
    catch_body: Any
    line: int
    col: int


@dataclass
class Raise:
    value: Any
    line: int
    col: int


@dataclass
class ExprStmt:
    expr: Any
    line: int
    col: int


@dataclass
class Assign:
    target: Any
    value: Any
    line: int
    col: int


@dataclass
class Block:
    stmts: List[Any]
    line: int
    col: int
    scoped: bool = True      # False: names stay in the enclosing scope
