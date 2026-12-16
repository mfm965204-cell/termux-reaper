"""Stage 4 — compiler: AST in, bytecode out.

One pass over the tree. Locals become numbered slots in the frame (that is where
most of the speed comes from — no dictionary lookup per variable), closures
capture upvalues by index, and control flow becomes jumps.

Scope rules:
  * a function's parameters sit in slots 0..n-1 and are never released
  * every block gets its own scope; leaving a scope frees its slots for reuse
  * a slot captured by a closure is reserved for good, so a later local can
    never quietly overwrite a value a closure still points at
"""

from ast_nodes import (
    Assign, Binary, Block, Call, ExprStmt, Fn, FnExpr, ForEach, Give, If, Index, Let,
    ListLit, Literal, Loop, MapLit, Member, Raise, Show, Skip, Stop, Try,
    Unary, Variable, While,
)
from bytecode import Op, Proto
from errors import ErrorReport

MAX_SLOTS = 250
MAX_CONSTANTS = 65535


class LoopContext:
    __slots__ = ("continue_target", "continue_fixups", "breaks", "try_depth")

    def __init__(self, continue_target, try_depth):
        self.continue_target = continue_target      # None until it is known
        self.continue_fixups = []
        self.breaks = []
        self.try_depth = try_depth


class Compiler:
    def __init__(self, filename="<input>", parent=None, name="<main>", arity=0):
        self.filename = filename
        self.parent = parent
        self.proto = Proto(name, arity, filename)
        self.locals = []            # [{"name","depth","slot","captured"}]
        self.used = set()
        self.reserved = set()
        self.scope_depth = 0
        self.upvalues = []          # [(is_local, index, name)]
        self.loops = []
        self.try_depth = 0
        self.const_index = {}
        self.hidden = 0

    # -- emitting ----------------------------------------------------------
    def emit(self, op, line, col, *operands):
        code = self.proto.code
        code.append(int(op))
        self.proto.lines.append(line)
        self.proto.cols.append(col)
        for operand in operands:
            code.append(int(operand))
            self.proto.lines.append(line)
            self.proto.cols.append(col)
        return len(code)

    def here(self):
        return len(self.proto.code)

    def emit_jump(self, op, line, col):
        self.emit(op, line, col, 0)
        return len(self.proto.code) - 1        # index of the operand

    def patch(self, operand_index):
        self.proto.code[operand_index] = self.here()

    def patch_to(self, operand_index, target):
        self.proto.code[operand_index] = target

    def constant(self, value):
        if isinstance(value, Proto):
            self.proto.constants.append(value)
            if len(self.proto.constants) > MAX_CONSTANTS:
                raise ErrorReport("E202", 1, 1, "This function has too many constants.")
            return len(self.proto.constants) - 1
        key = (type(value).__name__, value)
        found = self.const_index.get(key)
        if found is not None:
            return found
        self.proto.constants.append(value)
        index = len(self.proto.constants) - 1
        self.const_index[key] = index
        if index > MAX_CONSTANTS:
            raise ErrorReport("E202", 1, 1, "This function has too many constants.")
        return index

    def name_constant(self, text):
        return self.constant(text)

    # -- scopes and slots --------------------------------------------------
    def begin_scope(self):
        self.scope_depth += 1

    def end_scope(self):
        while self.locals and self.locals[-1]["depth"] == self.scope_depth:
            local = self.locals.pop()
            if local["captured"]:
                self.reserved.add(local["slot"])
            else:
                self.used.discard(local["slot"])
        self.scope_depth -= 1

    def alloc_slot(self):
        slot = 0
        while slot in self.used or slot in self.reserved:
            slot += 1
        if slot >= MAX_SLOTS:
            raise ErrorReport("E201", 1, 1,
                              "This function needs more than %d local variables."
                              % MAX_SLOTS,
                              "split the work into smaller functions")
        self.used.add(slot)
        if slot + 1 > self.proto.slot_count:
            self.proto.slot_count = slot + 1
        return slot

    def declare_local(self, name):
        slot = self.alloc_slot()
        self.locals.append({"name": name, "depth": self.scope_depth,
                            "slot": slot, "captured": False})
        return slot

    def resolve_local(self, name):
        for index in range(len(self.locals) - 1, -1, -1):
            if self.locals[index]["name"] == name:
                return self.locals[index]
        return None

    def resolve_upvalue(self, name):
        if self.parent is None:
            return None
        local = self.parent.resolve_local(name)
        if local is not None:
            local["captured"] = True
            return self.add_upvalue(True, local["slot"], name)
        outer = self.parent.resolve_upvalue(name)
        if outer is not None:
            return self.add_upvalue(False, outer, name)
        return None

    def add_upvalue(self, is_local, index, name):
        for i, (flag, idx, existing) in enumerate(self.upvalues):
            if flag == is_local and idx == index:
                return i
        self.upvalues.append((is_local, index, name))
        return len(self.upvalues) - 1

    def hidden_name(self, hint):
        self.hidden += 1
        return "#%s%d" % (hint, self.hidden)

    # -- statements --------------------------------------------------------
    def compile_program(self, statements):
        for stmt in statements:
            self.compile_stmt(stmt)
        self.emit(Op.HALT, 0, 0)
        return self.finish()

    def finish(self):
        self.proto.upvalues = [(flag, index) for flag, index, _ in self.upvalues]
        return self.proto

    def compile_stmt(self, stmt):
        t = type(stmt)
        line, col = getattr(stmt, "line", 0), getattr(stmt, "col", 0)

        if t is Let:
            self.compile_expr(stmt.value)
            if self.scope_depth == 0:
                self.emit(Op.DEFINE_GLOBAL, line, col, self.name_constant(stmt.name))
            else:
                slot = self.declare_local(stmt.name)
                self.emit(Op.SET_LOCAL, line, col, slot)

        elif t is Show:
            for value in stmt.values:
                self.compile_expr(value)
            self.emit(Op.PRINT, line, col, len(stmt.values))

        elif t is Fn:
            self.compile_function_decl(stmt)

        elif t is Give:
            if stmt.value is None:
                self.emit(Op.NONE, line, col)
            else:
                self.compile_expr(stmt.value)
            for _ in range(self.try_depth):
                self.emit(Op.END_TRY, line, col)
            self.emit(Op.RETURN, line, col)

        elif t is If:
            self.compile_expr(stmt.cond)
            to_else = self.emit_jump(Op.JUMP_IF_FALSE, line, col)
            self.compile_block(stmt.then_b)
            if stmt.else_b is not None:
                to_end = self.emit_jump(Op.JUMP, line, col)
                self.patch(to_else)
                if isinstance(stmt.else_b, If):
                    self.compile_stmt(stmt.else_b)
                else:
                    self.compile_block(stmt.else_b)
                self.patch(to_end)
            else:
                self.patch(to_else)

        elif t is While:
            start = self.here()
            self.compile_expr(stmt.cond)
            to_end = self.emit_jump(Op.JUMP_IF_FALSE, line, col)
            self.loops.append(LoopContext(start, self.try_depth))
            self.compile_block(stmt.body)
            context = self.loops.pop()
            self.emit(Op.LOOP, line, col, start)
            self.patch(to_end)
            for jump in context.breaks:
                self.patch(jump)

        elif t is Loop:
            self.compile_loop(stmt)

        elif t is ForEach:
            self.compile_expr(stmt.iterable)
            self.emit(Op.ITER_INIT, line, col)
            self.begin_scope()
            slot = self.declare_local(stmt.var)
            start = self.here()
            to_end = self.emit_jump(Op.ITER_NEXT, line, col)
            self.emit(Op.SET_LOCAL, line, col, slot)
            self.loops.append(LoopContext(start, self.try_depth))
            self.compile_block(stmt.body)
            context = self.loops.pop()
            self.emit(Op.LOOP, line, col, start)
            self.patch(to_end)
            for jump in context.breaks:
                self.patch(jump)
            self.emit(Op.POP, line, col)          # the iterator
            self.end_scope()

        elif t is Stop:
            if not self.loops:
                raise ErrorReport("E203", line, col,
                                  "'break' is only allowed inside a loop.", None,
                                  self.filename)
            context = self.loops[-1]
            for _ in range(self.try_depth - context.try_depth):
                self.emit(Op.END_TRY, line, col)
            context.breaks.append(self.emit_jump(Op.JUMP, line, col))

        elif t is Skip:
            if not self.loops:
                raise ErrorReport("E203", line, col,
                                  "'continue' is only allowed inside a loop.", None,
                                  self.filename)
            context = self.loops[-1]
            for _ in range(self.try_depth - context.try_depth):
                self.emit(Op.END_TRY, line, col)
            if context.continue_target is None:
                context.continue_fixups.append(self.emit_jump(Op.JUMP, line, col))
            else:
                self.emit(Op.JUMP, line, col, context.continue_target)

        elif t is Try:
            to_catch = self.emit_jump(Op.TRY, line, col)
            self.try_depth += 1
            self.compile_block(stmt.body)
            self.try_depth -= 1
            self.emit(Op.END_TRY, line, col)
            to_end = self.emit_jump(Op.JUMP, line, col)
            self.patch(to_catch)
            self.begin_scope()
            slot = self.declare_local(stmt.err_name)
            self.emit(Op.SET_LOCAL, line, col, slot)
            for inner in stmt.catch_body.stmts:
                self.compile_stmt(inner)
            self.end_scope()
            self.patch(to_end)

        elif t is Raise:
            self.compile_expr(stmt.value)
            self.emit(Op.RAISE, line, col)

        elif t is Block:
            if getattr(stmt, "scoped", True):
                self.compile_block(stmt)
            else:                       # destructuring: names stay visible
                for inner in stmt.stmts:
                    self.compile_stmt(inner)

        elif t is Assign:
            self.compile_assign(stmt)

        elif t is ExprStmt:
            self.compile_expr(stmt.expr)
            self.emit(Op.POP, line, col)

        else:                                      # pragma: no cover
            raise ErrorReport("E999", line, col,
                              "The compiler does not know %r." % t, None,
                              self.filename)

    def compile_block(self, block):
        self.begin_scope()
        for stmt in block.stmts:
            self.compile_stmt(stmt)
        self.end_scope()

    def make_proto(self, name, params, body, line, col):
        child = Compiler(self.filename, parent=self, name=name, arity=len(params))
        for param in params:
            child.declare_local(param)
        for stmt in body.stmts:
            child.compile_stmt(stmt)
        child.emit(Op.NONE, line, col)
        child.emit(Op.RETURN, line, col)
        return child.finish()

    def compile_function_decl(self, node):
        proto = self.make_proto(node.name, node.params, node.body,
                                node.line, node.col)
        index = self.constant(proto)
        if self.scope_depth == 0:
            self.emit(Op.CLOSURE, node.line, node.col, index)
            self.emit(Op.DEFINE_GLOBAL, node.line, node.col,
                      self.name_constant(node.name))
        else:
            slot = self.declare_local(node.name)
            self.emit(Op.CLOSURE, node.line, node.col, index)
            self.emit(Op.SET_LOCAL, node.line, node.col, slot)

    def compile_loop(self, stmt):
        """loop i from A to B { }  ->  i = A; step = 1 or -1; while ... """
        line, col = stmt.line, stmt.col
        self.begin_scope()
        i_slot = self.declare_local(stmt.var)
        end_slot = self.declare_local(self.hidden_name("loop_end"))
        step_slot = self.declare_local(self.hidden_name("loop_step"))

        self.compile_expr(stmt.start)
        self.emit(Op.SET_LOCAL, line, col, i_slot)
        self.compile_expr(stmt.end)
        self.emit(Op.SET_LOCAL, line, col, end_slot)

        # step = 1 if i <= end else -1
        self.emit(Op.GET_LOCAL, line, col, i_slot)
        self.emit(Op.GET_LOCAL, line, col, end_slot)
        self.emit(Op.LE, line, col)
        to_negative = self.emit_jump(Op.JUMP_IF_FALSE, line, col)
        self.emit(Op.CONST, line, col, self.constant(1))
        to_store = self.emit_jump(Op.JUMP, line, col)
        self.patch(to_negative)
        self.emit(Op.CONST, line, col, self.constant(-1))
        self.patch(to_store)
        self.emit(Op.SET_LOCAL, line, col, step_slot)

        # while (i - end) * step < 0
        start = self.here()
        self.emit(Op.GET_LOCAL, line, col, i_slot)
        self.emit(Op.GET_LOCAL, line, col, end_slot)
        self.emit(Op.SUB, line, col)
        self.emit(Op.GET_LOCAL, line, col, step_slot)
        self.emit(Op.MUL, line, col)
        self.emit(Op.CONST, line, col, self.constant(0))
        self.emit(Op.LT, line, col)
        to_end = self.emit_jump(Op.JUMP_IF_FALSE, line, col)

        self.loops.append(LoopContext(None, self.try_depth))
        self.compile_block(stmt.body)
        context = self.loops.pop()

        increment = self.here()
        self.emit(Op.GET_LOCAL, line, col, i_slot)
        self.emit(Op.GET_LOCAL, line, col, step_slot)
        self.emit(Op.ADD, line, col)
        self.emit(Op.SET_LOCAL, line, col, i_slot)
        self.emit(Op.LOOP, line, col, start)
        self.patch(to_end)
        for jump in context.breaks:
            self.patch(jump)

        # `continue` must land on the increment, not on the body start
        for index in context.continue_fixups:
            self.patch_to(index, increment)
        self.end_scope()

    def compile_assign(self, stmt):
        target = stmt.target
        line, col = stmt.line, stmt.col

        if isinstance(target, Variable):
            self.compile_expr(stmt.value)
            self.store_name(target.name, line, col)
            return

        if isinstance(target, Index):
            self.compile_expr(target.obj)
            self.compile_expr(target.index)
            self.compile_expr(stmt.value)
            self.emit(Op.SET_INDEX, line, col)
            return

        if isinstance(target, Member):
            self.compile_expr(target.obj)
            self.compile_expr(stmt.value)
            self.emit(Op.SET_PROP, line, col, self.name_constant(target.name))
            return

        raise ErrorReport("E108", line, col, "This cannot be assigned to.", None,
                          self.filename)

    def store_name(self, name, line, col):
        local = self.resolve_local(name)
        if local is not None:
            self.emit(Op.SET_LOCAL, line, col, local["slot"])
            return
        upvalue = self.resolve_upvalue(name)
        if upvalue is not None:
            self.emit(Op.SET_UPVAL, line, col, upvalue)
            return
        self.emit(Op.SET_GLOBAL, line, col, self.name_constant(name))

    # -- expressions -------------------------------------------------------
    def compile_expr(self, expr):
        t = type(expr)
        line, col = getattr(expr, "line", 0), getattr(expr, "col", 0)

        if t is Literal:
            value = expr.value
            if value is None:
                self.emit(Op.NONE, line, col)
            elif value is True:
                self.emit(Op.TRUE, line, col)
            elif value is False:
                self.emit(Op.FALSE, line, col)
            else:
                self.emit(Op.CONST, line, col, self.constant(value))
            return

        if t is Variable:
            local = self.resolve_local(expr.name)
            if local is not None:
                self.emit(Op.GET_LOCAL, line, col, local["slot"])
                return
            upvalue = self.resolve_upvalue(expr.name)
            if upvalue is not None:
                self.emit(Op.GET_UPVAL, line, col, upvalue)
                return
            self.emit(Op.GET_GLOBAL, line, col, self.name_constant(expr.name))
            return

        if t is ListLit:
            for item in expr.items:
                self.compile_expr(item)
            self.emit(Op.BUILD_LIST, line, col, len(expr.items))
            return

        if t is MapLit:
            for key_expr, value_expr in expr.pairs:
                self.compile_expr(key_expr)
                self.compile_expr(value_expr)
            self.emit(Op.BUILD_MAP, line, col, len(expr.pairs))
            return

        if t is Binary:
            self.compile_binary(expr)
            return

        if t is Unary:
            self.compile_expr(expr.operand)
            self.emit(Op.NEG if expr.op == "-" else Op.NOT, line, col)
            return

        if t is Call:
            self.compile_expr(expr.callee)
            for arg in expr.args:
                self.compile_expr(arg)
            self.emit(Op.CALL, line, col, len(expr.args))
            return

        if t is FnExpr:
            proto = self.make_proto("<anonymous>", expr.params, expr.body,
                                    line, col)
            self.emit(Op.CLOSURE, line, col, self.constant(proto))
            return

        if t is Index:
            self.compile_expr(expr.obj)
            self.compile_expr(expr.index)
            self.emit(Op.GET_INDEX, line, col)
            return

        if t is Member:
            self.compile_expr(expr.obj)
            self.emit(Op.GET_PROP, line, col, self.name_constant(expr.name))
            return

        raise ErrorReport("E999", line, col,
                          "The compiler does not know %r." % t, None, self.filename)

    def compile_binary(self, expr):
        line, col = expr.line, expr.col
        op = expr.op

        if op == "and":
            self.compile_expr(expr.left)
            skip = self.emit_jump(Op.JUMP_IF_FALSE_KEEP, line, col)
            self.emit(Op.POP, line, col)
            self.compile_expr(expr.right)
            self.patch(skip)
            return

        if op == "or":
            self.compile_expr(expr.left)
            skip = self.emit_jump(Op.JUMP_IF_TRUE_KEEP, line, col)
            self.emit(Op.POP, line, col)
            self.compile_expr(expr.right)
            self.patch(skip)
            return

        self.compile_expr(expr.left)
        self.compile_expr(expr.right)
        table = {
            "+": Op.ADD, "-": Op.SUB, "*": Op.MUL, "/": Op.DIV, "%": Op.MOD,
            "==": Op.EQ, "!=": Op.NE, "<": Op.LT, ">": Op.GT,
            "<=": Op.LE, ">=": Op.GE,
        }
        self.emit(table[op], line, col)


def compile_program(statements, filename="<input>"):
    return Compiler(filename).compile_program(statements)
