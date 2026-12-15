"""Stage 4 — the interpreter: AST in, execution out.

A tree-walking interpreter. Statements are executed, expressions are evaluated.
Control flow that has to escape a nested block (give / stop / skip) is carried by
tiny exception signals, which keeps execute() free of return-value plumbing.
"""

from errors import ErrorReport, closest
from ast_nodes import (
    Assign, Binary, Block, Call, ExprStmt, Fn, ForEach, Give, If, Index, Let,
    ListLit, Literal, Loop, MapLit, Member, Show, Skip, Stop, Unary, Variable,
    While,
)
from values import (
    Function, Module, NativeFn, is_num, to_text, truthy, type_name,
    values_equal,
)


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class StopSignal(Exception):
    pass


class SkipSignal(Exception):
    pass


class Environment:
    """A scope: a name table with a parent link."""

    __slots__ = ("values", "parent")

    def __init__(self, parent=None):
        self.values = {}
        self.parent = parent

    def define(self, name, value):
        self.values[name] = value

    def names(self):
        out = []
        env = self
        while env is not None:
            out.extend(env.values.keys())
            env = env.parent
        return out

    def get(self, name, line, col, filename):
        env = self
        while env is not None:
            if name in env.values:
                return env.values[name]
            env = env.parent
        near = closest(name, self.names())
        raise ErrorReport("E201", line, col,
                          "'%s' was never declared." % name,
                          ("did you mean '%s'?" % near) if near else
                          "declare it first with: let %s = ..." % name,
                          filename)

    def assign(self, name, value, line, col, filename):
        env = self
        while env is not None:
            if name in env.values:
                env.values[name] = value
                return
            env = env.parent
        near = closest(name, self.names())
        raise ErrorReport("E201", line, col,
                          "Cannot assign to '%s' because it was never declared." % name,
                          ("did you mean '%s'?" % near) if near else
                          "declare it first with: let %s = ..." % name,
                          filename)


class Interpreter:
    def __init__(self, filename="<input>", out=None, args=None):
        self.filename = filename
        self.out = out if out is not None else (lambda text: print(text))
        self.args = list(args or [])
        self.globals = Environment()
        self.env = self.globals
        self.steps = 0
        self.step_limit = 50_000_000
        self.depth = 0
        self.max_depth = 400

        from stdlib import install
        install(self)

    # -- entry points ------------------------------------------------------
    def run(self, statements):
        try:
            for stmt in statements:
                self.execute(stmt)
        except ReturnSignal:
            raise ErrorReport("E103", 1, 1,
                              "'give' ran outside a function.", None, self.filename)
        except RecursionError:
            raise ErrorReport("E999", 1, 1,
                              "This program recursed too deeply and was stopped.",
                              "a recursive function needs a stop condition",
                              self.filename)
        except (StopSignal, SkipSignal):
            raise ErrorReport("E104", 1, 1,
                              "'stop' / 'skip' used outside a loop.", None, self.filename)

    def define_global(self, name, value):
        self.globals.define(name, value)

    def define_module(self, name, members):
        self.globals.define(name, Module(name, dict(members)))

    def tick(self, line, col):
        self.steps += 1
        if self.steps > self.step_limit:
            raise ErrorReport("E999", line, col,
                              "This program ran for too long and was stopped.",
                              "check for a loop that never ends", self.filename)

    # -- statements --------------------------------------------------------
    def execute(self, stmt):
        t = type(stmt)

        if t is Let:
            self.env.define(stmt.name, self.evaluate(stmt.value))

        elif t is Show:
            self.out(" ".join(to_text(self.evaluate(v)) for v in stmt.values))

        elif t is Fn:
            self.env.define(stmt.name,
                            Function(stmt.name, stmt.params, stmt.body, self.env))

        elif t is Give:
            value = None if stmt.value is None else self.evaluate(stmt.value)
            raise ReturnSignal(value)

        elif t is If:
            if truthy(self.evaluate(stmt.cond)):
                self.execute(stmt.then_b)
            elif stmt.else_b is not None:
                self.execute(stmt.else_b)

        elif t is While:
            guard = 0
            while truthy(self.evaluate(stmt.cond)):
                try:
                    self.execute(stmt.body)
                except StopSignal:
                    break
                except SkipSignal:
                    pass
                guard += 1
                if guard % 2048 == 0:
                    self.tick(stmt.line, stmt.col)

        elif t is Loop:
            start = self.evaluate(stmt.start)
            end = self.evaluate(stmt.end)
            if not is_num(start) or not is_num(end):
                raise ErrorReport("E202", stmt.line, stmt.col,
                                  "'loop ... from ... to ...' needs numbers on both sides.",
                                  "got %s and %s" % (type_name(start), type_name(end)),
                                  self.filename)
            step = 1 if start <= end else -1
            i = start
            stop_at = end
            while (i < stop_at) if step > 0 else (i > stop_at):
                self.env.define(stmt.var, i)
                try:
                    self.execute(stmt.body)
                except StopSignal:
                    break
                except SkipSignal:
                    pass
                i += step
                self.tick(stmt.line, stmt.col)

        elif t is ForEach:
            items = self.evaluate(stmt.iterable)
            if isinstance(items, dict):
                items = list(items.keys())
            elif isinstance(items, str):
                items = list(items)
            elif not isinstance(items, list):
                raise ErrorReport("E202", stmt.line, stmt.col,
                                  "'for ... in ...' needs a list, map or string, not a %s."
                                  % type_name(items), None, self.filename)
            for item in items:
                self.env.define(stmt.var, item)
                try:
                    self.execute(stmt.body)
                except StopSignal:
                    break
                except SkipSignal:
                    continue
                self.tick(stmt.line, stmt.col)

        elif t is Block:
            for inner in stmt.stmts:
                self.execute(inner)

        elif t is Assign:
            value = self.evaluate(stmt.value)
            self.assign_to(stmt.target, value)

        elif t is ExprStmt:
            self.evaluate(stmt.expr)

        elif t is Stop:
            raise StopSignal()

        elif t is Skip:
            raise SkipSignal()

        else:                                          # pragma: no cover
            raise ErrorReport("E999", 1, 1,
                              "The interpreter does not know the statement %r." % t,
                              None, self.filename)

    def assign_to(self, target, value):
        if isinstance(target, Variable):
            self.env.assign(target.name, value, target.line, target.col, self.filename)
            return

        if isinstance(target, Index):
            obj = self.evaluate(target.obj)
            key = self.evaluate(target.index)
            if isinstance(obj, list):
                idx = self.list_index(obj, key, target.line, target.col)
                obj[idx] = value
                return
            if isinstance(obj, dict):
                obj[self.map_key(key)] = value
                return
            raise ErrorReport("E208", target.line, target.col,
                              "Cannot assign into a %s." % type_name(obj),
                              "only lists and maps hold items you can set",
                              self.filename)

        if isinstance(target, Member):
            obj = self.evaluate(target.obj)
            if isinstance(obj, dict):
                obj[target.name] = value
                return
            if isinstance(obj, Module):
                raise ErrorReport("E208", target.line, target.col,
                                  "Cannot change the builtin module '%s'." % obj.name,
                                  None, self.filename)
            raise ErrorReport("E208", target.line, target.col,
                              "Cannot set '.%s' on a %s." % (target.name, type_name(obj)),
                              "only maps have settable fields, e.g. m.%s = 1" % target.name,
                              self.filename)

        raise ErrorReport("E208", 1, 1, "This cannot be assigned to.", None, self.filename)

    # -- expressions -------------------------------------------------------
    def evaluate(self, expr):
        t = type(expr)

        if t is Literal:
            return expr.value

        if t is Variable:
            return self.env.get(expr.name, expr.line, expr.col, self.filename)

        if t is ListLit:
            return [self.evaluate(item) for item in expr.items]

        if t is MapLit:
            out = {}
            for key_expr, value_expr in expr.pairs:
                out[self.map_key(self.evaluate(key_expr))] = self.evaluate(value_expr)
            return out

        if t is Binary:
            return self.eval_binary(expr)

        if t is Unary:
            operand = self.evaluate(expr.operand)
            if expr.op == "-":
                if not is_num(operand):
                    raise ErrorReport("E202", expr.line, expr.col,
                                      "Cannot negate a %s." % type_name(operand),
                                      None, self.filename)
                return -operand
            return not truthy(operand)

        if t is Call:
            callee = self.evaluate(expr.callee)
            args = [self.evaluate(a) for a in expr.args]
            return self.call_value(callee, args, expr.line, expr.col)

        if t is Index:
            obj = self.evaluate(expr.obj)
            key = self.evaluate(expr.index)
            return self.index_value(obj, key, expr.line, expr.col)

        if t is Member:
            obj = self.evaluate(expr.obj)
            return self.member_value(obj, expr.name, expr.line, expr.col)

        raise ErrorReport("E999", 1, 1,
                          "The interpreter does not know the expression %r." % t,
                          None, self.filename)

    # -- operators ---------------------------------------------------------
    def eval_binary(self, expr):
        op = expr.op

        if op == "and":
            left = self.evaluate(expr.left)
            return self.evaluate(expr.right) if truthy(left) else left
        if op == "or":
            left = self.evaluate(expr.left)
            return left if truthy(left) else self.evaluate(expr.right)

        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)
        line, col = expr.line, expr.col

        if op == "==":
            return values_equal(left, right)
        if op == "!=":
            return not values_equal(left, right)

        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return to_text(left) + to_text(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            if isinstance(left, dict) and isinstance(right, dict):
                merged = dict(left)
                merged.update(right)
                return merged
            if is_num(left) and is_num(right):
                return left + right
            self.type_error(op, left, right, line, col)

        if op in ("-", "*", "/", "%"):
            if not (is_num(left) and is_num(right)):
                self.type_error(op, left, right, line, col)
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if right == 0:
                raise ErrorReport("E203", line, col,
                                  "Division by zero.",
                                  "check the value on the right of '%s'" % op,
                                  self.filename)
            if op == "/":
                if isinstance(left, int) and isinstance(right, int) and left % right == 0:
                    return left // right
                return left / right
            return left % right

        if op in ("<", ">", "<=", ">="):
            if is_num(left) and is_num(right):
                pass
            elif isinstance(left, str) and isinstance(right, str):
                pass
            else:
                self.type_error(op, left, right, line, col)
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            return left >= right

        raise ErrorReport("E999", line, col, "Unknown operator '%s'." % op,
                          None, self.filename)

    def type_error(self, op, left, right, line, col):
        raise ErrorReport("E202", line, col,
                          "Cannot use '%s' between a %s and a %s."
                          % (op, type_name(left), type_name(right)),
                          "convert first, e.g. num(\"...\") or str(...)",
                          self.filename)

    # -- calls, indexing, members -----------------------------------------
    def call_value(self, callee, args, line, col):
        if isinstance(callee, Function):
            if len(args) != len(callee.params):
                raise ErrorReport(
                    "E204", line, col,
                    "%s() takes %d value%s but got %d."
                    % (callee.name, len(callee.params),
                       "" if len(callee.params) == 1 else "s", len(args)),
                    None, self.filename)
            local = Environment(callee.closure)
            for name, value in zip(callee.params, args):
                local.define(name, value)
            saved = self.env
            self.env = local
            self.depth += 1
            if self.depth > self.max_depth:
                self.env = saved
                self.depth -= 1
                raise ErrorReport("E999", line, col,
                                  "Too many nested calls — %s() went too deep."
                                  % callee.name,
                                  "a recursive function needs a stop condition",
                                  self.filename)
            try:
                for stmt in callee.body.stmts:
                    self.execute(stmt)
                return None
            except ReturnSignal as ret:
                return ret.value
            finally:
                self.env = saved
                self.depth -= 1

        if isinstance(callee, NativeFn):
            return callee.call(args, line, col, self.filename)

        if isinstance(callee, Module):
            raise ErrorReport("E205", line, col,
                              "'%s' is a module, not a function." % callee.name,
                              "call one of its members, like %s.%s()"
                              % (callee.name, next(iter(callee.members), "member")),
                              self.filename)

        raise ErrorReport("E205", line, col,
                          "Cannot call a %s — it is not a function." % type_name(callee),
                          None, self.filename)

    def map_key(self, key):
        if isinstance(key, bool):
            return "yes" if key else "no"
        if isinstance(key, (int, float)):
            return str(int(key)) if float(key).is_integer() else str(key)
        return key

    def list_index(self, items, key, line, col):
        if not is_num(key):
            raise ErrorReport("E206", line, col,
                              "A list index must be a number, not a %s." % type_name(key),
                              None, self.filename)
        idx = int(key)
        if idx < 0:
            idx += len(items)
        if idx < 0 or idx >= len(items):
            raise ErrorReport("E206", line, col,
                              "Index %s is outside this list (it has %d item%s)."
                              % (to_text(key), len(items), "" if len(items) == 1 else "s"),
                              "valid indexes are 0 to %d" % (len(items) - 1)
                              if items else "the list is empty",
                              self.filename)
        return idx

    def index_value(self, obj, key, line, col):
        if isinstance(obj, list):
            return obj[self.list_index(obj, key, line, col)]
        if isinstance(obj, dict):
            k = self.map_key(key)
            if k in obj:
                return obj[k]
            near = closest(str(k), [str(x) for x in obj.keys()])
            raise ErrorReport("E207", line, col,
                              "This map has no key '%s'." % to_text(key),
                              ("did you mean '%s'?" % near) if near else
                              "keys here: " + ", ".join(str(x) for x in obj.keys())
                              if obj else "the map is empty",
                              self.filename)
        if isinstance(obj, str):
            idx = self.list_index(list(obj), key, line, col)
            return obj[idx]
        raise ErrorReport("E202", line, col,
                          "Cannot index into a %s." % type_name(obj),
                          "only lists, maps and strings have items",
                          self.filename)

    def member_value(self, obj, name, line, col):
        if isinstance(obj, Module):
            return obj.get(name, line, col, self.filename)
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
            near = closest(name, list(obj.keys()))
            raise ErrorReport("E207", line, col,
                              "This map has no field '%s'." % name,
                              ("did you mean '%s'?" % near) if near else
                              ("fields here: " + ", ".join(str(x) for x in obj.keys()))
                              if obj else "the map is empty",
                              self.filename)
        if isinstance(obj, str):
            raise ErrorReport("E202", line, col,
                              "A string has no fields, so '.%s' does not work." % name,
                              "use a builtin instead, e.g. upper(s), len(s), substr(s, 0, 3)",
                              self.filename)
        raise ErrorReport("E202", line, col,
                          "A %s has no field '%s'." % (type_name(obj), name),
                          None, self.filename)
