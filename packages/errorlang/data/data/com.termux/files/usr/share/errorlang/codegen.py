"""Stage 4b — the fast engine: AST -> Python source -> CPython.

A bytecode VM written in Python pays a Python-level dispatch for every
instruction. Generating Python instead hands the same work to CPython's own
bytecode, which is written in C. Every operator goes through a helper in
runtime.py so both engines agree on the details (string + number, exact
division, empty list is false).

Variable scoping is preserved by renaming: each `let` gets its own Python name,
so a block-local `x` cannot overwrite an outer `x`. A name that an inner function
assigns becomes `nonlocal`.
"""

from ast_nodes import (
    Assign, Binary, Block, Call, ExprStmt, Fn, FnExpr, ForEach, Give, If, Index,
    Let, ListLit, Literal, Loop, MapLit, Member, Raise, Show, Skip, Stop, Try,
    Unary, Variable, While,
)
from errors import ErrorReport


def _py_name(name):
    clean = "".join(ch if ch.isalnum() else "_" for ch in name)
    if not clean or clean[0].isdigit():
        clean = "v" + clean
    return clean


class Gen:
    def __init__(self, filename="<input>", known=None):
        self.filename = filename
        self.known = known or set()
        self.lines = []
        self.map = []                 # generated line -> (source line, col)
        self.indent = 0
        self.scopes = [{}]            # index 0 is the module scope (_G)
        self.buffers = []
        self.nonlocals = []
        self.globals_needed = []
        self.fn_base = []
        self.counter = 0
        self.fn_depth = 0
        self.loop_depth = 0

    # -- emitting ----------------------------------------------------------
    def emit(self, text, line=0, col=0):
        self.lines.append("    " * self.indent + text)
        self.map.append((line, col))

    def here(self):
        return len(self.lines)

    def push_buffer(self, indent):
        self.buffers.append((self.lines, self.map, self.indent))
        self.lines, self.map, self.indent = [], [], indent

    def pop_buffer(self):
        lines, mapping, indent = self.lines, self.map, self.indent
        self.lines, self.map, self.indent = self.buffers.pop()
        return lines, mapping

    def temp(self, hint="t"):
        self.counter += 1
        return "_%s%d" % (hint, self.counter)

    # -- scopes ------------------------------------------------------------
    def begin_block(self):
        self.scopes.append({})

    def end_block(self):
        self.scopes.pop()

    def declare(self, name):
        self.counter += 1
        py = "v_%s_%d" % (_py_name(name), self.counter)
        self.scopes[-1][name] = py
        return py

    def resolve(self, name):
        """('local'|'module'|'missing', python name, scope depth)."""
        for depth in range(len(self.scopes) - 1, -1, -1):
            if name in self.scopes[depth]:
                return ("module" if depth == 0 else "local"), \
                    self.scopes[depth][name], depth
        return "missing", name, -1

    def read(self, name):
        kind, py, _depth = self.resolve(name)
        if kind == "missing":
            if name in self.known:               # a builtin we know exists
                return '_G["%s"]' % name
            return '_get_global(_G, "%s")' % name
        return py

    def write_target(self, name):
        kind, py, depth = self.resolve(name)
        if kind == "missing":
            return None
        if kind == "module":
            if self.fn_depth > 0:             # a module name assigned in a function
                self.globals_needed[-1].add(py)
            return py
        # a local: it belongs to an enclosing function only if it sits below
        # this function's own scope
        if self.fn_depth > 0 and self.fn_base and depth < self.fn_base[-1]:
            self.nonlocals[-1].add(py)
        return py

    # -- program -----------------------------------------------------------
    def generate(self, statements):
        for stmt in statements:
            self.stmt(stmt)
        return "\n".join(self.lines) + "\n", self.map

    # -- statements --------------------------------------------------------
    def stmt(self, node):
        t = type(node)
        line, col = getattr(node, "line", 0), getattr(node, "col", 0)

        if t is Let:
            value = self.expr(node.value)
            py = self.declare(node.name)
            self.emit("%s = %s" % (py, value), line, col)

        elif t is Show:
            values = ", ".join(self.expr(v) for v in node.values)
            self.emit("_print_values(%s)" % values, line, col)

        elif t is Fn:
            self.function(node, node.name, node.params, node.body, line, col)

        elif t is Give:
            if node.value is None:
                self.emit("return None", line, col)
            else:
                self.emit("return %s" % self.expr(node.value), line, col)

        elif t is If:
            self.emit("if _truthy(%s):" % self.expr(node.cond), line, col)
            self.body(node.then_b)
            if node.else_b is not None:
                self.emit("else:", line, col)
                if isinstance(node.else_b, If):
                    self.indent += 1
                    self.stmt(node.else_b)
                    self.indent -= 1
                else:
                    self.body(node.else_b)

        elif t is While:
            self.emit("while _truthy(%s):" % self.expr(node.cond), line, col)
            self.loop_depth += 1
            self.body(node.body)
            self.loop_depth -= 1

        elif t is Loop:
            start = self.expr(node.start)
            end = self.expr(node.end)
            iterator = self.temp("i")
            self.emit("for %s in _loop_range(%s, %s):" % (iterator, start, end),
                      line, col)
            self.begin_block()
            self.indent += 1
            mark = self.here()
            py = self.declare(node.var)
            self.emit("%s = %s" % (py, iterator), line, col)
            self.loop_depth += 1
            for inner in node.body.stmts:
                self.stmt(inner)
            self.loop_depth -= 1
            if self.here() == mark:
                self.emit("pass", line, col)
            self.indent -= 1
            self.end_block()

        elif t is ForEach:
            source = self.expr(node.iterable)
            self.begin_block()
            py = self.declare(node.var)
            self.emit("for %s in _iter_of(%s):" % (py, source), line, col)
            self.indent += 1
            mark = self.here()
            self.loop_depth += 1
            for inner in node.body.stmts:
                self.stmt(inner)
            self.loop_depth -= 1
            if self.here() == mark:
                self.emit("pass", line, col)
            self.indent -= 1
            self.end_block()

        elif t is Stop:
            if self.loop_depth == 0:
                raise ErrorReport("E203", line, col,
                                  "'break' is only allowed inside a loop.", None,
                                  self.filename)
            self.emit("break", line, col)

        elif t is Skip:
            if self.loop_depth == 0:
                raise ErrorReport("E203", line, col,
                                  "'continue' is only allowed inside a loop.", None,
                                  self.filename)
            self.emit("continue", line, col)

        elif t is Try:
            marker = self.temp("e")
            self.emit("try:", line, col)
            self.body(node.body)
            self.emit("except _FAULTS as %s:" % marker, line, col)
            self.begin_block()
            self.indent += 1
            mark = self.here()
            py = self.declare(node.err_name)
            self.emit("%s = _err_map(%s)" % (py, marker), line, col)
            for inner in node.catch_body.stmts:
                self.stmt(inner)
            if self.here() == mark:
                self.emit("pass", line, col)
            self.indent -= 1
            self.end_block()

        elif t is Raise:
            self.emit("raise _make_fault(%s)" % self.expr(node.value), line, col)

        elif t is Block:
            # a standalone block adds no indentation; destructuring also keeps
            # its names in the enclosing scope
            if getattr(node, "scoped", True):
                self.begin_block()
            for inner in node.stmts:
                self.stmt(inner)
            if getattr(node, "scoped", True):
                self.end_block()

        elif t is Assign:
            self.assign(node)

        elif t is ExprStmt:
            self.emit(self.expr(node.expr), line, col)

        else:                                          # pragma: no cover
            raise ErrorReport("E999", line, col,
                              "The code generator does not know %r." % t, None,
                              self.filename)

    def body(self, block):
        self.begin_block()
        self.indent += 1
        mark = self.here()
        for inner in block.stmts:
            self.stmt(inner)
        if self.here() == mark:
            self.emit("pass", 0, 0)
        self.indent -= 1
        self.end_block()

    def assign(self, node):
        target = node.target
        line, col = node.line, node.col
        value = self.expr(node.value)

        if isinstance(target, Variable):
            slot = self.write_target(target.name)
            if slot is None:
                self.emit('_set_global(_G, "%s", %s)' % (target.name, value),
                          line, col)
            else:
                self.emit("%s = %s" % (slot, value), line, col)
            return
        if isinstance(target, Index):
            self.emit("_set_index(%s, %s, %s)"
                      % (self.expr(target.obj), self.expr(target.index), value),
                      line, col)
            return
        if isinstance(target, Member):
            self.emit("_set_prop(%s, %r, %s)"
                      % (self.expr(target.obj), target.name, value), line, col)
            return
        raise ErrorReport("E108", line, col, "This cannot be assigned to.", None,
                          self.filename)

    def function(self, node, name, params, body, line, col, assign=True):
        def_indent = self.indent
        self.counter += 1
        if assign:
            py_name = self.declare(name)
        else:
            py_name = "f_%s_%d" % (_py_name(name or "anonymous"), self.counter)

        self.push_buffer(def_indent + 1)
        self.begin_block()
        self.nonlocals.append(set())
        self.globals_needed.append(set())
        self.fn_base.append(len(self.scopes) - 1)
        self.fn_depth += 1
        param_names = [self.declare(p) for p in params]
        for inner in body.stmts:
            self.stmt(inner)
        self.emit("return None", line, col)
        captured = self.nonlocals.pop()
        declared_global = self.globals_needed.pop()
        self.fn_base.pop()
        self.fn_depth -= 1
        self.end_block()
        body_lines, body_map = self.pop_buffer()

        self.emit("def %s(%s):" % (py_name, ", ".join(param_names)), line, col)
        self.indent += 1
        if declared_global:
            self.emit("global %s" % ", ".join(sorted(declared_global)), line, col)
        for free in sorted(captured):
            self.emit("nonlocal %s" % free, line, col)
        self.lines.extend(body_lines)
        self.map.extend(body_map)
        self.indent -= 1

        return py_name

    # -- expressions -------------------------------------------------------
    def expr(self, node):
        t = type(node)
        line, col = getattr(node, "line", 0), getattr(node, "col", 0)

        if t is Literal:
            return repr(node.value)

        if t is Variable:
            return self.read(node.name)

        if t is ListLit:
            return "[%s]" % ", ".join(self.expr(item) for item in node.items)

        if t is MapLit:
            parts = []
            for key, value in node.pairs:
                parts.append(self.expr(key))
                parts.append(self.expr(value))
            return "_mk_map(%s)" % ", ".join(parts)

        if t is Binary:
            left = self.expr(node.left)
            right = self.expr(node.right)
            if node.op == "and":
                return "(%s and %s)" % (left, right)
            if node.op == "or":
                return "(%s or %s)" % (left, right)
            helper = {
                "+": "_add", "-": "_sub", "*": "_mul", "/": "_div", "%": "_mod",
                "==": "_eq", "!=": "_ne", "<": "_lt", ">": "_gt",
                "<=": "_le", ">=": "_ge",
            }[node.op]
            return "%s(%s, %s)" % (helper, left, right)

        if t is Unary:
            inner = self.expr(node.operand)
            if node.op == "-":
                return "_neg(%s)" % inner
            return "(not %s)" % inner

        if t is Call:
            callee = self.expr(node.callee)
            args = ", ".join(self.expr(a) for a in node.args)
            return "_call(%s, [%s])" % (callee, args)

        if t is Index:
            return "_get_index(%s, %s)" % (self.expr(node.obj), self.expr(node.index))

        if t is Member:
            return "_get_prop(%s, %r)" % (self.expr(node.obj), node.name)

        if t is FnExpr:
            return self.function(node, None, node.params, node.body, line, col,
                                 assign=False)

        raise ErrorReport("E999", line, col,
                          "The code generator does not know %r." % t, None,
                          self.filename)


def generate(statements, filename="<input>", known=None):
    return Gen(filename, known).generate(statements)
