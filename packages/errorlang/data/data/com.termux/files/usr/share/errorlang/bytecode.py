"""Bytecode: the instruction set, a function prototype, and a disassembler.

The VM is a stack machine. `code` is a flat list of ints; operands follow their
opcode. `lines` and `cols` run parallel to `code` so an error can still point at
the exact character even though the AST is long gone.
"""

from enum import IntEnum


class Op(IntEnum):
    CONST = 1
    NONE = 2
    TRUE = 3
    FALSE = 4
    POP = 5

    GET_LOCAL = 10
    SET_LOCAL = 11
    GET_GLOBAL = 12
    DEFINE_GLOBAL = 13
    SET_GLOBAL = 14
    GET_UPVAL = 15
    SET_UPVAL = 16

    ADD = 20
    SUB = 21
    MUL = 22
    DIV = 23
    MOD = 24
    NEG = 25
    NOT = 26
    EQ = 27
    NE = 28
    LT = 29
    GT = 30
    LE = 31
    GE = 32

    PRINT = 40

    JUMP = 50
    JUMP_IF_FALSE = 51
    JUMP_IF_TRUE_KEEP = 52
    JUMP_IF_FALSE_KEEP = 53
    LOOP = 54

    CALL = 60
    CLOSURE = 61
    RETURN = 62

    BUILD_LIST = 70
    BUILD_MAP = 71

    GET_INDEX = 80
    SET_INDEX = 81
    GET_PROP = 82
    SET_PROP = 83

    ITER_INIT = 90
    ITER_NEXT = 91

    TRY = 100
    END_TRY = 101
    RAISE = 102

    HALT = 110


# how many operand ints follow each opcode
OPERANDS = {
    Op.CONST: 1, Op.GET_LOCAL: 1, Op.SET_LOCAL: 1, Op.GET_GLOBAL: 1,
    Op.DEFINE_GLOBAL: 1, Op.SET_GLOBAL: 1, Op.GET_UPVAL: 1, Op.SET_UPVAL: 1,
    Op.PRINT: 1, Op.JUMP: 1, Op.JUMP_IF_FALSE: 1, Op.JUMP_IF_TRUE_KEEP: 1,
    Op.JUMP_IF_FALSE_KEEP: 1, Op.LOOP: 1, Op.CALL: 1, Op.CLOSURE: 1,
    Op.BUILD_LIST: 1, Op.BUILD_MAP: 1, Op.GET_PROP: 1, Op.SET_PROP: 1,
    Op.ITER_NEXT: 1, Op.TRY: 1,
}


class Proto:
    """One compiled function: code, constants, and how to build its closure."""

    __slots__ = ("name", "arity", "code", "lines", "cols", "constants",
                 "slot_count", "upvalues", "filename")

    def __init__(self, name, arity, filename="<input>"):
        self.name = name
        self.arity = arity
        self.code = []
        self.lines = []
        self.cols = []
        self.constants = []
        self.slot_count = 0
        self.upvalues = []          # [(is_local, index)]
        self.filename = filename

    def __repr__(self):
        return "<proto %s/%d>" % (self.name, self.arity)


OP_NAMES = {int(op): op.name for op in Op}


def disassemble(proto, out=None):
    """A readable dump of one function — used by --bytecode."""
    lines = out if out is not None else []
    lines.append("== %s (arity %d, slots %d, constants %d) =="
                 % (proto.name, proto.arity, proto.slot_count, len(proto.constants)))
    for index, const in enumerate(proto.constants):
        lines.append("  const %-3d %r" % (index, const))
    ip = 0
    code = proto.code
    while ip < len(code):
        start = ip
        op = code[ip]
        ip += 1
        name = OP_NAMES.get(op, "?%d" % op)
        operands = []
        for _ in range(OPERANDS.get(op, 0)):
            operands.append(code[ip])
            ip += 1
        extra = ""
        if op == Op.CONST:
            extra = "   ; %r" % (proto.constants[operands[0]],)
        elif op in (Op.GET_GLOBAL, Op.DEFINE_GLOBAL, Op.SET_GLOBAL,
                    Op.GET_PROP, Op.SET_PROP):
            extra = "   ; %s" % (proto.constants[operands[0]],)
        elif op == Op.CLOSURE:
            inner = proto.constants[operands[0]]
            if isinstance(inner, Proto):
                extra = "   ; %s" % inner.name
        line = proto.lines[start] if start < len(proto.lines) else 0
        lines.append("  %4d  L%-4d %-18s %s%s"
                     % (start, line, name,
                        " ".join(str(o) for o in operands), extra))
    return lines
